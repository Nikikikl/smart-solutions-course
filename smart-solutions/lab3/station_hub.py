"""Expose the existing CAD Hub through the Station's authenticated listener."""

import csv
import importlib.util
import json
import secrets
import socket
import sys
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from threading import Lock, Thread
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
# Real MG400 (Lab 3): only a small, bounded set may be sent remotely. Enable, speed, pump,
# sequences and error clearing stay with the person in the room.
REAL_WRITE = {"/hub/arm", "/hub/heartbeat", "/hub/stop", "/api/stop",
              "/hub/jog", "/hub/jog_hold", "/hub/disable"}
REAL_SPEED = 20                  # Lab 1 rule: first run of a new sequence at 20 %
OTHER_MG400_PORTS = (8000, 8020)  # mg400-base server, standalone Hub: a second command source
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

    def __init__(self, root, tool_camera, z_floor=None):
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
        real = confirm = None
        self._proof = None
        self.jog_ttl = None
        if z_floor is not None:
            from mg400.driver import JOG_TTL, DobotMG400
            from real_robot import RealRobot

            self.jog_ttl = JOG_TTL
            real = RealRobot(z_floor=z_floor, speed_ratio=REAL_SPEED, driver_factory=DobotMG400)
            confirm = self._confirm
        self.handler, self.robots = module.build(root / "lab2", 8020, real=real, confirm_real=confirm,
                                                 station_camera=StationCamera(tool_camera))

    def _confirm(self, proof):
        expected, self._proof = self._proof, None
        return expected is not None and proof == expected

    def real_mode(self):
        return self.robots.mode == "real"

    def approve_real(self):
        """Station terminal only: connect to the MG400, enable it at REAL_SPEED and switch to Real."""
        if self.robots.real is None:
            raise OwnershipDenied("real_mg400_not_configured")
        for port in OTHER_MG400_PORTS:
            with socket.socket() as probe:
                probe.settimeout(0.2)
                if probe.connect_ex(("127.0.0.1", port)) == 0:
                    raise OwnershipDenied(f"other_mg400_program_on_port_{port}")
        with self.robots.lock:
            self._proof = secrets.token_hex(16)
            self.robots.select_mode("real", self._proof)
            try:
                reply = self.robots.real.call("/enable", {})
            except Exception as error:
                reply = {"error": f"{type(error).__name__}: {error}"}
            if reply.get("ok") is not True:
                self.robots.select_mode("sim")
                raise OwnershipDenied(f"mg400_enable_failed: {reply.get('error')}")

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


class LatencyLog:
    """One CSV row per new Real hold press: arrival at the Station -> first movement.

    Both times are this computer's wall clock. The first movement comes from Lab 2
    src.motion_watch, which must run alongside and append to motion_csv.
    """

    def __init__(self, out, motion_csv, connection):
        from src.latency_series import first_movement_after

        self.find, self.out, self.motion_csv, self.connection = (
            first_movement_after, Path(out), Path(motion_csv), connection)
        with self.out.open(encoding="utf-8", newline="") as handle:
            self.fields = next(csv.reader(handle))
        self.lock = Lock()

    def press(self, axis, sign):
        Thread(target=self._pair, args=(time.time() * 1000, f"{axis}{'+' if sign > 0 else '-'}"),
               daemon=True).start()

    def _pair(self, pressed_ms, jog):
        hit, deadline = None, time.monotonic() + 3
        while hit is None and time.monotonic() < deadline:
            time.sleep(0.1)
            hit = self.find(self.motion_csv, pressed_ms)
        notes = f"{jog}; vajutuse saabumine jaama -> motion_watch esimene liikumine"
        with self.lock, self.out.open("r+", encoding="utf-8", newline="") as handle:
            trial = sum(1 for line in handle if line.strip())
            csv.DictWriter(handle, self.fields, extrasaction="ignore", lineterminator="\n").writerow({
                "trial": trial, "button_ts": round(pressed_ms),
                "robot_motion_ts": "" if hit is None else round(hit[1]),
                "latency_ms": "" if hit is None else round(hit[1] - pressed_ms),
                "connection": self.connection,
                "notes": notes if hit else notes + "; liikumist 3 s jooksul ei tuvastatud",
            })


def attach_hub(app, root, simulation, cameras, z_floor=None, latency=None):
    hub = EmbeddedHub(root, cameras["tool"], z_floor)
    simulation.hub_stop = hub.stop
    simulation.hub_real = hub.real_mode
    simulation.hub_approve = hub.approve_real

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
            real = hub.real_mode()
            if real and path not in REAL_WRITE:
                abort(403)
            if path == "/hub/arm" and data == {"armed": True} and type(data["armed"]) is bool:
                if not owns():
                    simulation._require_camera()
                    grant = simulation.model.reserve(
                        Owner("cad-hub", session["id"], secrets.token_hex(16)),
                        lease_seconds=LEASE_SECONDS, sequence_seconds=300,
                    )
                    simulation.grant = grant
                    simulation.real_until = None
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
            press = None
            if real and path == "/hub/jog_hold":
                # Each renewal must arrive within the driver's dead-man time; a later one
                # is a lost connection (UNCERTAIN, local recovery), never a silent resume.
                sign = data.get("dir")
                if type(sign) is not int or sign not in (-1, 0, 1):
                    abort(400)
                if sign and simulation.hold_until is None:
                    press = (data.get("axis"), sign)
                simulation.hold_until = simulation.clock() + hub.jog_ttl if sign else None
            result = send("POST", path, data)
            ok = isinstance(result, Response) and result.status_code == 200
            if press and not ok:
                simulation.hold_until = None
            if press and ok and latency is not None:
                latency.press(*press)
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
