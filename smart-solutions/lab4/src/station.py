"""Lab 4 additions to the existing loopback mock Station."""

import json
from pathlib import Path
from threading import Thread
import time

from flask import abort, jsonify, request, send_file, session
from werkzeug.exceptions import RequestEntityTooLarge

from src.ownership_model import CompletionEvidence, Incident, OwnershipDenied, State, StepEvidence

from .mcp import Mcp
from .record import MAX_JSON, strict_json
from .workflow import PROFILE, Scene, demo, pose, route


class WorkflowRunner:
    def __init__(self, gateway):
        self.gateway = gateway
        self.scene = Scene()
        self.result = None
        self.thread = None

    def snapshot(self):
        snap = self.gateway.model.read_snapshot()
        fresh = self.gateway.camera_fresh()
        state = snap.state.value
        if snap.state in (State.RESERVED, State.ACTIVE) and not fresh:
            state = State.UNCERTAIN.value
        return dict(mode="simulation", state=state, owner=snap.owner.client_id if snap.owner else None,
                    table_camera_fresh=fresh, result=self.result, simulation=self.scene.snapshot(),
                    physical_execution_allowed=False)

    def start(self, grant, workflow, *, reset=False, committed=lambda *_: None):
        gateway = self.gateway
        if gateway.workflow_job is not None:
            raise OwnershipDenied("workflow_active")
        gateway._require_camera()
        if gateway.permit_until is None or gateway.clock() >= gateway.permit_until:
            raise OwnershipDenied("fresh_local_permit_required")
        initial = Scene() if reset else self.scene
        positions = initial.preflight(workflow)
        gateway.model.activate(grant)
        gateway.permit_until = None
        gateway.workflow_job = grant.owner.job_id
        self.scene = initial
        self.scene.trace.clear()
        self.result = {"state": "running"}

        def run():
            try:
                for number, step in enumerate(workflow["steps"]):
                    step_id = f"workflow-{number}"
                    with gateway.lock:
                        gateway._require_camera()
                        gateway.model.admit_step(grant, step_id)
                    duration = step.get("s", step.get("ms", 0) / 1000)
                    if duration:
                        # Sleep without owning the common gateway lock.
                        until = time.monotonic() + duration
                        while (remaining := until - time.monotonic()) > 0:
                            time.sleep(min(remaining, 0.05))
                            with gateway.lock:
                                if gateway.status().state is not State.ACTIVE or gateway.grant != grant:
                                    raise OwnershipDenied("workflow_interrupted")
                    with gateway.lock:
                        gateway._require_camera()
                        gateway.model.check_active(grant)
                        self.scene.apply(step, positions)
                        gateway.model.confirm_step(grant, step_id, StepEvidence(True, True, True, True, True))
                with gateway.lock:
                    gateway._require_camera()
                    gateway.model.check_active(grant)
                    committed(self.scene.snapshot(), workflow)
                    gateway.model.complete(grant, CompletionEvidence(True, True, True, True, True))
                    self.result = {"state": "done"}
            except Exception as error:
                with gateway.lock:
                    try:
                        gateway.model.report_incident(grant, Incident.COMMAND_FAILED)
                    except OwnershipDenied:
                        pass
                    self.result = {"state": "interrupted", "reason": str(error)
                                   if isinstance(error, (ValueError, OwnershipDenied)) else "Töövoo viga."}
            finally:
                with gateway.lock:
                    gateway.workflow_job = None
                    gateway.status()

        self.thread = Thread(target=run, name="lab4-workflow", daemon=True)
        self.thread.start()


def attach(app, gateway, cameras, camera_clock, config):
    """Attach only when explicitly selected by the loopback Station factory."""
    runner = WorkflowRunner(gateway)
    app.extensions["lab4_workflow"] = runner
    folder = Path(config["workflows"])
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    fixture_prepare = config.get("fixture_prepare")
    outbox = config.get("outbox")
    mcp = Mcp(runner, config.get("receiver"), cameras, camera_clock, gateway.clock)
    app.extensions["lab4_mcp"] = mcp
    app.config["MAX_CONTENT_LENGTH"] = MAX_JSON
    app.add_url_rule("/lab4/mcp/<token>", "lab4_mcp", mcp.serve, methods=["GET", "POST", "DELETE"])

    @app.get("/health")
    def lab4_health():
        return jsonify(mode="simulation", physical_execution_allowed=False)

    @app.get("/lab4/status")
    def lab4_read_status():
        return jsonify(mcp.status())

    @app.get("/lab4/mcp-audit")
    def lab4_audit():
        if session["role"] != "operator":
            abort(403)
        with mcp.lock:
            return jsonify(list(mcp.audit))

    @app.get("/lab4/workflow.js")
    def lab4_script():
        return send_file(Path(__file__).with_name("workflow.js"), mimetype="text/javascript")

    @app.get("/lab4/workflow")
    def lab4_snapshot():
        with gateway.lock:
            state = runner.snapshot()
        pending = [{"cycle": row["cycle"], "state": row["state"]}
                   for row in outbox.journal() if row["state"] != "stored"] if outbox else []
        return jsonify(**state, example=demo(), pending=pending,
                       saved=sorted(path.name for path in folder.glob("*.json") if path.is_file()))

    @app.get("/lab4/workflow/saved/<name>")
    def lab4_saved(name):
        from .record import identifier
        try:
            identifier(name)
            if not name.endswith(".json"):
                abort(404)
            path = folder / name
            if path.is_symlink():
                abort(404)
            return jsonify(strict_json(path.read_bytes()))
        except (FileNotFoundError, ValueError):
            abort(404)

    @app.post("/lab4/workflow/<action>")
    def lab4_command(action):
        if (session["role"] != "operator" or request.headers.get("X-Lab3-Request") != "1"
                or request.headers.get("Origin") not in (None, request.host_url.rstrip("/"))):
            abort(403)
        try:
            data = strict_json(request.get_data())
            if type(data) is not dict or set(data) != {"job", "ticket", "value"}:
                raise ValueError("Vigane käsk.")
            value = data["value"]
            with gateway.lock:
                snap = gateway.status()
                gateway.consume_ticket(session["id"], data["ticket"], snap.token)
                if action in {"mcp-open", "mcp-close"}:
                    return jsonify(path=mcp.open() if action == "mcp-open" else mcp.close(),
                                   physical_execution_allowed=False)
                grant = gateway.grant
                if (not grant or grant.owner.session_id != session["id"] or grant.owner.job_id != data["job"]
                        or snap.state is not State.RESERVED or gateway.workflow_job is not None):
                    raise OwnershipDenied("wrong_owner_or_job")
                gateway._require_camera()
                if action == "validate":
                    runner.scene.preflight(value)
                elif action == "teach":
                    return jsonify(position=runner.scene.position, physical_execution_allowed=False)
                elif action == "save":
                    runner.scene.preflight(value)
                    target = folder / f'{value["name"]}-v{value["version"]}.json'
                    content = json.dumps(value, indent=2, ensure_ascii=True) + "\n"
                    try:
                        with target.open("x") as stream:
                            stream.write(content)
                    except FileExistsError as error:
                        raise ValueError("See versioon on juba salvestatud.") from error
                elif action == "release":
                    gateway.model.release_reserved(grant)
                    gateway.status()
                elif action == "play":
                    runner.scene.preflight(value)
                    if gateway.permit_until is None or gateway.clock() >= gateway.permit_until:
                        raise OwnershipDenied("fresh_local_permit_required")
                    if fixture_prepare and any(step["action"] == "dispense" for step in value["steps"]):
                        runner.start(grant, value, committed=fixture_prepare(value))
                    else:
                        runner.start(grant, value)
                elif action == "jog":
                    target = pose(value)
                    route(runner.scene.position, target)
                    runner.start(grant, dict(name="jog", version="1", speed_pct=20, **PROFILE,
                                             poses={"target": value}, steps=[dict(action="move", pose="target")]))
                else:
                    abort(404)
                return jsonify(physical_execution_allowed=False)
        except BufferError as error:
            return jsonify(error=str(error), physical_execution_allowed=False), 409
        except (ValueError, RequestEntityTooLarge) as error:
            return jsonify(error=str(error), physical_execution_allowed=False), 400
