"""Expose the existing CAD Hub through the Station's authenticated listener."""

import importlib.util
import json
import secrets
import socket
import sys
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from urllib.parse import quote

from flask import Response, abort, jsonify, request, session

from src.ownership_model import Incident, Owner, OwnershipDenied, State


READ = {
    "/", "/picker", "/hub/state", "/hub/tests", "/hub/workspace",
    "/api/layout", "/api/state", "/api/photo",
}
READ_PREFIX = ("/static/", "/viewer/", "/frames/")
WRITE = {
    "/hub/arm", "/hub/stop", "/hub/heartbeat", "/hub/jog", "/hub/jog_hold",
    "/hub/enable", "/hub/disable", "/hub/clear_error", "/hub/tests/run",
    "/hub/layout3d", "/hub/workspace/point", "/hub/workspace/pen",
    "/hub/workspace/clear", "/hub/workspace/save", "/hub/glasses/reset",
    "/api/goto", "/api/stop", "/api/holders", "/api/view", "/api/cycle/roles",
    "/api/transfer", "/api/cycle/above", "/api/cycle/teach", "/api/jog",
    "/api/speed", "/api/pump", "/api/cycle/run", "/api/probe", "/api/refit",
}
LEASE_SECONDS = 10
JSON_LIMIT = 64 * 1024


class StationCamera:
    """Adapt Picker's snapshot/status calls to the existing shared worker."""

    def __init__(self, source):
        self.source = source

    @property
    def state(self):
        state = self.source.status()
        return dict(open=state["available"], fps=state["metrics"]["capture_fps"],
                    error=state["error"])

    def fresh(self, timeout=1.0):
        current = self.source.get_frame(timeout=0)
        frame = self.source.get_frame(after_counter=current.counter if current else None,
                                      timeout=timeout)
        if frame is None:
            raise RuntimeError("Station tool camera unavailable")
        return frame.jpeg


class EmbeddedHub:
    """Run the original HTTP handler over a private socket pair, without a listener."""

    def __init__(self, root, tool_camera):
        root = Path(root).resolve()
        source = root / "hub/hub.py"
        layout = root / "lab2/slot-picker/layout.json"
        if not source.is_file() or not layout.is_file():
            raise ValueError("use a private 3d-print working copy for the Hub")
        if any((parent / ".git").exists() for parent in (root, *root.parents)):
            raise ValueError("the Hub working copy must be outside Git")
        # Hub self-tests also load this layout. Never give them device ports.
        settings = json.loads(layout.read_text(encoding="utf-8"))
        if any(settings.get(key) is not None for key in ("camera_port", "pressure_port")):
            raise ValueError("set camera_port and pressure_port to null in the Hub working copy")
        sys.path.insert(0, str(source.parent))
        spec = importlib.util.spec_from_file_location("_station_cad_hub", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.handler, _ = module.build(root / "lab2", 8020,
                                       station_camera=StationCamera(tool_camera))

    def stop(self):
        self.handler.stop_simulation()

    def request(self, method, path, body=None):
        def handle(peer):
            with peer:
                self.handler(peer, ("127.0.0.1", 0), SimpleNamespace())

        client, peer = socket.socketpair()
        client.settimeout(4)
        Thread(target=handle, args=(peer,), daemon=True).start()
        connection = HTTPConnection("127.0.0.1", 8020)
        connection.auto_open = False
        connection.sock = client
        try:
            headers = {"Content-Type": "application/json"} if body is not None else {}
            connection.request(method, quote(path, safe="/"), body=body, headers=headers)
            response = connection.getresponse()
            return Response(response.read(), status=response.status,
                            content_type=response.getheader("Content-Type"))
        finally:
            connection.close()


def attach_hub(app, root, simulation, cameras):
    hub = EmbeddedHub(root, cameras["tool"])
    simulation.hub_stop = hub.stop

    def send(method, path, data=None):
        try:
            return hub.request(method, path, None if data is None else json.dumps(data))
        except (OSError, HTTPException):
            return jsonify(ok=False, error="Station simulation unavailable"), 502

    def owns():
        grant = simulation.grant
        return bool(grant and grant.owner.client_id == "cad-hub"
                    and grant.owner.session_id == session["id"])

    def read(path):
        if path != "/hub/state":
            return send("GET", path)
        with simulation.lock:
            snapshot = simulation.status()
            result = send("GET", path)
            if not isinstance(result, Response) or result.status_code != 200:
                return result
            data = result.json
            ours = owns()
            data["motion"]["armed"] = ours and data["motion"]["armed"]
            data["station"] = {
                "owns": ours, "can_arm": session["role"] == "operator"
                and (ours or snapshot.state is State.FREE),
            }
        return jsonify(data)

    def write(path):
        if request.headers.get("Origin") != request.host_url.rstrip("/") or session["role"] != "operator":
            abort(403)
        if not request.is_json:
            abort(415)
        request.max_content_length = JSON_LIMIT
        data = request.get_json()
        if not isinstance(data, dict):
            abort(400)
        with simulation.lock:
            simulation.status()
            if path == "/hub/arm" and data == {"armed": True} and type(data["armed"]) is bool:
                if not owns():
                    simulation._require_camera()
                    grant = simulation.model.reserve(
                        Owner("cad-hub", session["id"], secrets.token_hex(16)),
                        lease_seconds=LEASE_SECONDS, sequence_seconds=300,
                    )
                    simulation.grant = grant
                    simulation.model.activate(grant)
                    simulation.model.admit_step(grant, "hub-simulation")
            elif not owns():
                raise OwnershipDenied("Station simulation is not held by this session")
            if path == "/hub/heartbeat":
                simulation.model.heartbeat(simulation.grant, lease_seconds=LEASE_SECONDS)
                return jsonify(ok=True)
            if path in {"/hub/stop", "/api/stop"} or (
                    path == "/hub/arm" and type(data.get("armed")) is bool and not data["armed"]):
                hub.stop()
                simulation._finish(simulation.grant, step="hub-simulation")
                return jsonify(ok=True, armed=False)
            result = send("POST", path, data)
            if not isinstance(result, Response) or (
                    result.status_code >= 400 and path == "/hub/arm"):
                simulation.model.report_incident(simulation.grant, Incident.COMMAND_FAILED)
                simulation.status()
            return result

    app.view_functions["index"] = lambda: read("/")
    app.add_url_rule("/picker", "hub_picker", lambda: read("/picker"))

    @app.route("/<path:route>", methods=["GET", "POST"])
    def hub_route(route):
        path = "/" + route
        if request.method == "POST" and path in WRITE:
            return write(path)
        if request.method in {"GET", "HEAD"} and (path in READ or path.startswith(READ_PREFIX)):
            return read(path)
        abort(404)
