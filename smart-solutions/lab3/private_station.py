"""Lab 3 Station with a restricted VPN HTTPS listener and software-only gateway."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from getpass import getpass
from hmac import compare_digest
from ipaddress import IPv4Address, IPv4Network
import os
from pathlib import Path
import secrets
import ssl
import sys
from threading import Event, Lock, Thread
import time

from flask import Response, abort, jsonify, render_template, request, session
from werkzeug.serving import make_server

from src.camera_server import add_source_args, build_sources, create_camera_app
from src.cameras import MockCamera
from src.executor import Lab1LetterCatalog, MockLetterExecutor, MockPickPlaceExecutor
from src.models import MessageValidationError, StationResult, parse_atom_message, parse_json_line
from src.ownership_model import (
    CompletionEvidence, Incident, Owner, OwnershipDenied, OwnershipModel, State, StepEvidence,
)
from src.serial_transport import run_serial_forever
from src.station_adapter import StationAdapter
from src.station_process_lock import StationProcessLock
from src.station_store import StationJobStore


@dataclass(frozen=True)
class VpnAccess:
    bind: str
    peer: str

    def __post_init__(self):
        private_ranges = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
        if self.bind == self.peer or any(
            not any(IPv4Address(address) in network for network in private_ranges)
            for address in (self.bind, self.peer)
        ):
            raise ValueError("VPN mode requires distinct RFC1918 Station and phone IPv4 addresses")


def vpn_tls_context(cert, key, client_ca):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(cert, key)
    context.load_verify_locations(cafile=client_ca)
    context.verify_mode = ssl.CERT_REQUIRED
    return context


class MockGateway:
    def __init__(self, database, clock, camera_fresh):
        self.model = OwnershipModel(database, clock=clock)
        self.post_store = StationJobStore(database)
        self.clock = clock
        self.camera_fresh = camera_fresh
        self.lock = Lock()
        self.grant = None
        self.permit_until = None
        self.post_line = None
        self.tickets = {}
        self.workflow_job = None
        self.hub_stop = None
        self.hub_real = lambda: False
        self.hub_approve = None
        self.hold_until = None
        self.real_until = None
        self.atom_required = False
        self.atom_alarm = False
        self.atom_ready_at = None
        self.catalog = Lab1LetterCatalog()
        if not self.catalog.supports("A"):
            raise ValueError("the Lab 1 letter catalog must contain A")

    def atom_event(self, event):
        with self.lock:
            self.atom_alarm = event["alarm"]
            self.atom_ready_at = self.clock() if event["ready"] and not self.atom_alarm else None
            self.status()

    def atom_ready(self):
        return not self.atom_required or (
            not self.atom_alarm and self.atom_ready_at is not None
            and self.clock() - self.atom_ready_at < 3
        )

    def status(self):
        snap = self.model.snapshot()
        if (self.atom_alarm or (self.hub_real() and not self.atom_ready())) and snap.state in (
                State.FREE, State.RESERVED, State.ACTIVE):
            if self.grant and snap.state in (State.RESERVED, State.ACTIVE):
                incident = Incident.ACTUATOR_ALARM if self.atom_alarm else Incident.CONNECTION_LOST
                self.model.report_incident(self.grant, incident)
            else:
                self.model.block(expected_token=snap.token)
            snap = self.model.snapshot()
        if self.grant and snap.state in (State.RESERVED, State.ACTIVE) and not self.camera_fresh():
            self.model.report_incident(self.grant, Incident.TABLE_CAMERA_LOST)
            snap = self.model.snapshot()
        if (self.grant and snap.state is State.ACTIVE and self.hold_until is not None
                and self.clock() >= self.hold_until):
            self.model.report_incident(self.grant, Incident.CONNECTION_LOST)
            snap = self.model.snapshot()
        if (snap.state is State.FREE and self.real_until is not None
                and self.clock() >= self.real_until):
            self.real_until = None
            if self.hub_real():
                self.hub_stop()            # local approval unused: Real ends
        if snap.state not in (State.RESERVED, State.ACTIVE):
            if snap.state is not State.FREE and (
                    (self.grant and self.grant.owner.client_id == "cad-hub") or self.hub_real()):
                self.hub_stop()
            self.grant = self.permit_until = self.post_line = self.hold_until = None
        return snap

    def _require_camera(self):
        if not self.camera_fresh():
            raise OwnershipDenied("table_camera_unavailable")

    def offer_postkontor(self, line):
        """Accept one local simulation input using the Atom wire format."""
        try:
            if len(line) > 1024:
                raise MessageValidationError("invalid_message")
            job = parse_atom_message(parse_json_line(line)[0])
        except MessageValidationError as error:
            return StationResult(error.job_id, "refused", error.reason)
        with self.lock:
            snap = self.status()
            if snap.state is not State.FREE or not self.camera_fresh():
                busy = snap.state in (State.RESERVED, State.ACTIVE)
                return StationResult(job.job_id, "refused", "executor_busy" if busy else "robot_not_enabled")
            owner = Owner("postkontor", "local-replay", "postkontor:" + job.job_id)
            try:
                self.grant = self.model.reserve(owner, lease_seconds=30, sequence_seconds=30)
            except OwnershipDenied as error:
                if str(error) == "duplicate_job_id":
                    return StationResult(job.job_id, "refused", "duplicate_conflict")
                raise
            self.post_line = line
            return owner.job_id

    def plan_text(self, sid, plan):
        """Reserve the shared gate while Lab 1 builds a dry-run plan."""
        with self.lock:
            self.status()
            self._require_camera()
            grant = self.model.reserve(
                Owner("operator", sid, secrets.token_hex(16)),
                lease_seconds=10, sequence_seconds=10,
            )
            self.grant = grant
        try:
            return plan()
        finally:
            with self.lock:
                if self.status().state is State.RESERVED and self.grant == grant:
                    self.model.release_reserved(grant)
                    self.status()
                else:
                    raise OwnershipDenied("text_plan_requires_recovery")

    def _start(self, grant, dispatch):
        self._require_camera()
        if self.permit_until is None or self.clock() >= self.permit_until:
            raise OwnershipDenied("fresh_local_permit_required")
        self.permit_until = None
        self.model.activate(grant)
        self.model.admit_step(grant, "mock-work")
        try:
            result = dispatch()
            if result.status != "done":
                raise OwnershipDenied("mock_executor_refused")
            return result
        except Exception:
            self.model.report_incident(grant, Incident.COMMAND_FAILED)
            raise

    def _finish(self, grant, *, step="mock-work"):
        self.model.confirm_step(grant, step, StepEvidence(True, True, True, True, True))
        self.model.complete(grant, CompletionEvidence(True, True, True, True, True))
        self.status()

    def _dispatch_postkontor(self):
        adapter = StationAdapter(
            self.post_store, catalog=self.catalog, executor=MockLetterExecutor(),
            pick_place_executor=MockPickPlaceExecutor(), local_execution_enabled=True,
        )
        raw = adapter.handle_line(self.post_line)
        fields = parse_json_line(raw)[0]["post_office_result"]
        return StationResult(fields["id"], fields["status"], fields.get("reason"))

    def console(self, action, confirmation):
        with self.lock:
            snap = self.status()
            if action == "recover" and confirmation == str(snap.token):
                if self.atom_alarm:
                    raise OwnershipDenied("clear_alarm_locally_at_atom")
                self._require_camera()
                self.model.operator_clear(
                    expected_token=snap.token, operator_id="local-console",
                    local_confirmation=True, stopped_confirmed=True,
                    no_pending_commands=True, outputs_safe=True,
                )
            elif (action == "permit" and snap.state == State.RESERVED
                  and snap.owner.job_id == confirmation):
                self.permit_until = self.clock() + 5
            elif (action == "dispatch" and snap.state == State.RESERVED
                  and snap.owner.job_id == confirmation and self.post_line is not None):
                grant = self.grant
                result = self._start(grant, self._dispatch_postkontor)
                if self.status().state is not State.ACTIVE:
                    raise OwnershipDenied("mock_completion_requires_recovery")
                self._finish(grant)
                return result
            elif (action == "real" and confirmation == str(snap.token)
                  and snap.state is State.FREE and self.hub_approve is not None):
                if not self.atom_ready():
                    raise OwnershipDenied("local_atom_not_ready")
                self._require_camera()
                self.hub_approve()
                self.real_until = self.clock() + 60
            elif action == "block" and confirmation == str(snap.token):
                self.model.block(expected_token=snap.token)
                self.status()
            else:
                raise OwnershipDenied("local_confirmation_mismatch")

    def ticket(self, sid, fence):
        now = self.clock()
        self.tickets = {key: value for key, value in self.tickets.items() if value[2] > now}
        if sid not in self.tickets and len(self.tickets) >= 128:
            raise OwnershipDenied("too_many_command_sessions")
        value = secrets.token_hex(16)
        self.tickets[sid] = (value, fence, now + 5)
        return value

    def consume_ticket(self, sid, ticket, fence):
        issued = self.tickets.get(sid)
        if (issued is None or issued[:2] != (ticket, fence) or self.clock() >= issued[2]):
            raise OwnershipDenied("expired_or_replayed_command")
        del self.tickets[sid]

    def command(self, action, sid, job, ticket):
        with self.lock:
            snap = self.status()
            self.consume_ticket(sid, ticket, snap.token)
            if self.workflow_job is not None and action in {"start", "finish"}:
                raise OwnershipDenied("workflow_active")
            if action == "reserve":
                if job is not None:
                    raise OwnershipDenied("unexpected_job")
                self._require_camera()
                job = secrets.token_hex(16)
                self.grant = self.model.reserve(
                    Owner("operator", sid, job), lease_seconds=10, sequence_seconds=60,
                )
                return job
            grant = self.grant
            if (grant is None or grant.owner.session_id != sid
                    or grant.owner.job_id != job):
                raise OwnershipDenied("wrong_owner_or_job")
            if action == "heartbeat":
                self.model.heartbeat(grant, lease_seconds=10)
            elif action == "start":
                if snap.state != State.RESERVED:
                    raise OwnershipDenied("fresh_local_permit_required")
                self._start(grant, lambda: MockLetterExecutor().execute_letter(
                    "A", job, session=sid, seq=1, atom_sent_ms=None,
                ))
            elif action == "finish":
                self._finish(grant)
            elif action in {"stop", "camera-lost"}:
                incident = Incident.TABLE_CAMERA_LOST if action == "camera-lost" else Incident.CONNECTION_LOST
                self.model.report_incident(grant, incident)
            return job


def create_app(database, credentials, clock=time.monotonic, *, camera_clock=time.monotonic,
               vpn_access=None, lab4=None, operator_station=False, camera_sources=None,
               hub_root=None, real_z_floor=None, latency=None):
    if (real_z_floor is not None or latency is not None) and hub_root is None:
        raise ValueError("Real MG400 requires the Station Hub.")
    if hub_root is not None and not operator_station:
        raise ValueError("The Hub requires the protected operator Station.")
    if vpn_access is not None and lab4 is not None:
        raise ValueError("Lab 4 simulation requires loopback.")
    if operator_station and vpn_access is None:
        raise ValueError("The Lab 1 operator view requires VPN HTTPS mode.")
    if operator_station:
        import station as lab1
    if (set(credentials) != {"operator", "viewer"}
            or any(len(password) < 12 or not password.isascii() for password in credentials.values())
            or credentials["operator"] == credentials["viewer"]):
        raise ValueError("use distinct ASCII passwords of at least 12 characters")
    cameras = (camera_sources if camera_sources is not None
               else {name: MockCamera(name) for name in ("table", "tool")})

    def table_fresh():
        table = cameras["table"]
        frame = table.get_frame(timeout=0) if table.status()["available"] else None
        return frame is not None and 0 <= camera_clock() - frame.captured_monotonic <= 1.0

    simulation = MockGateway(database, clock, table_fresh)
    app = create_camera_app(cameras, start_sources=hub_root is None)
    app.secret_key = secrets.token_bytes(32)
    app.config.update(SESSION_COOKIE_SAMESITE="Strict",
                      SESSION_COOKIE_SECURE=vpn_access is not None, MAX_CONTENT_LENGTH=1024)
    app.extensions["lab3_simulation"] = simulation

    @app.before_request
    def authenticate():
        host = request.host.partition(":")[0]
        if vpn_access is not None:
            # Obtain both values directly from the TLS listener, never proxy headers.
            if host != vpn_access.bind or request.remote_addr != vpn_access.peer or not request.is_secure:
                abort(403)
        elif host not in {"127.0.0.1", "localhost"} or request.remote_addr != "127.0.0.1":
            abort(400)
        if lab4 is not None and request.endpoint == "lab4_mcp":
            return None
        auth = request.authorization
        expected = credentials.get(auth.username) if auth and auth.type == "basic" else None
        if expected is None or not compare_digest(expected.encode(), (auth.password or "").encode()):
            return Response(status=401, headers={"WWW-Authenticate": 'Basic realm="Lab 3 Station"'})
        if session.get("role") != auth.username:
            session.clear()
            session.update(role=auth.username, id=secrets.token_hex(16))

    @app.after_request
    def private(response):
        response.headers["Cache-Control"] = "no-store"
        if request.endpoint in {"camera_view", "hub_picker"} and response.status_code == 200:
            response.headers["X-Frame-Options"] = "SAMEORIGIN"
            response.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
        else:
            response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(OwnershipDenied)
    def denied(error):
        return jsonify(error=str(error)), 409

    if operator_station:
        # Keep the camera app's own page and only mount the required Lab 1 views.
        app.add_url_rule("/cameras/", "camera_view", app.view_functions["index"])
        app.view_functions["index"] = lab1.index
        app.add_url_rule("/api/fonts", view_func=lab1.fonts)
        app.add_url_rule("/api/text/preview", view_func=lab1.text_preview, methods=["POST"])

        @app.get("/health")
        def operator_health():
            response = lab1.health()
            return jsonify(response.json | {
                "execution_mode": "dry-run", "can_draw": session["role"] == "operator",
            })

        @app.post("/api/text/draw")
        def operator_draw():
            origin = request.headers.get("Origin")
            if session["role"] != "operator" or (
                    (origin or hub_root is not None) and origin != request.host_url.rstrip("/")):
                abort(403)
            if not request.is_json:
                abort(415)
            return simulation.plan_text(session["id"], lambda: lab1.text_draw(dry_run_only=True))

        if hub_root is not None:
            from station_hub import attach_hub

            attach_hub(app, hub_root, simulation, cameras, real_z_floor, latency)
            app.extensions["camera_registry"].start_all()
        return app

    app.view_functions["index"] = lambda: render_template(
        "index.html", station=True, operator=session["role"] == "operator",
        lab4=lab4 is not None,
    )

    @app.get("/api/control")
    def status():
        with simulation.lock:
            snap = simulation.status()
            ours = snap.owner and snap.owner.session_id == session["id"]
            return jsonify(state=snap.state.value, reason=snap.reason,
                           job=snap.owner.job_id if ours else None,
                           permit=bool(ours and simulation.permit_until is not None
                                       and clock() < simulation.permit_until),
                           ticket=simulation.ticket(session["id"], snap.token)
                           if session["role"] == "operator" else None,
                           table_camera_fresh=simulation.camera_fresh(),
                           physical_execution_allowed=False)

    @app.post("/api/control/<action>")
    def command(action):
        if action not in {"reserve", "heartbeat", "start", "finish", "stop", "camera-lost"}:
            abort(404)
        if session["role"] != "operator" or request.headers.get("X-Lab3-Request") != "1":
            abort(403)
        data = request.get_json()
        if not isinstance(data, dict) or set(data) != {"job", "ticket"}:
            abort(400)
        job, ticket = data["job"], data["ticket"]
        if (type(ticket) is not str or len(ticket) != 32
                or (job is not None and (type(job) is not str or len(job) != 32))):
            abort(400)
        return jsonify(job=simulation.command(action, session["id"], job, ticket))

    if lab4 is not None:
        from lab4.src.station import attach

        attach(app, simulation, cameras, camera_clock, lab4)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="private Lab 3 mock SQLite file")
    parser.add_argument("--port", type=int, default=5003)
    parser.add_argument("--vpn-bind", help="confirmed Station IPv4, with mTLS and source restriction")
    parser.add_argument("--vpn-peer", help="confirmed phone WireGuard IPv4 (single host)")
    parser.add_argument("--tls-cert", type=Path)
    parser.add_argument("--tls-key", type=Path)
    parser.add_argument("--client-ca", type=Path)
    parser.add_argument("--operator-station", action="store_true", help="serve the Lab 1 view in VPN mode")
    parser.add_argument("--atom-port", help="local NORMAL Atom USB port for actuator alarms and Lab 2 messages")
    parser.add_argument("--hub-root", type=Path, help="private copy of the CAD 3d-print directory")
    parser.add_argument("--real-cameras", action="store_true", help="open Lab 2 camera sources explicitly")
    parser.add_argument("--real-mg400-z-floor", type=float,
                        help="allow Real MG400 192.168.1.6 after 'real FENCE' here; lowest Z of the current tool")
    parser.add_argument("--latency-out", type=Path, help="data/latency_local.csv or data/latency_vpn.csv")
    parser.add_argument("--latency-connection", default="", help="connection column of latency_vpn.csv")
    parser.add_argument("--motion-csv", type=Path, default=Path("../lab2/data/motion_events.csv"),
                        help="Lab 2 src.motion_watch output on this computer")
    add_source_args(parser)
    args = parser.parse_args()
    if args.atom_port and args.xiao_port and (
            Path(args.atom_port).resolve() == Path(args.xiao_port).resolve()
            or Path(args.atom_port).name.removeprefix("cu.").removeprefix("tty.")
            == Path(args.xiao_port).name.removeprefix("cu.").removeprefix("tty.")):
        parser.error("--atom-port must differ from the XIAO port")
    if args.atom_port and "://" in args.atom_port:
        parser.error("--atom-port requires a local USB device")
    if args.real_mg400_z_floor is not None and args.hub_root is None:
        parser.error("--real-mg400-z-floor requires --hub-root")
    if args.latency_out is not None and args.real_mg400_z_floor is None:
        parser.error("--latency-out requires --real-mg400-z-floor")
    if args.hub_root is not None and not args.operator_station:
        parser.error("--hub-root requires --operator-station")
    if args.real_cameras and not (args.operator_station and (args.xiao_port or args.xiao_snapshot_url)):
        parser.error("--real-cameras requires --operator-station and a XIAO source")
    if args.operator_station and not args.vpn_bind:
        parser.error("--operator-station requires VPN HTTPS options")
    vpn_args = (args.vpn_bind, args.vpn_peer, args.tls_cert, args.tls_key, args.client_ca)
    vpn_access = tls = None
    if any(vpn_args):
        if not all(vpn_args):
            parser.error("VPN mode requires --vpn-bind, --vpn-peer, --tls-cert, --tls-key and --client-ca")
        try:
            vpn_access = VpnAccess(args.vpn_bind, args.vpn_peer)
            tls = vpn_tls_context(args.tls_cert, args.tls_key, args.client_ca)
        except (OSError, ValueError) as error:
            parser.error(str(error))
    if not sys.stdin.isatty():
        parser.error("a local interactive terminal is required")
    os.umask(0o077)
    credentials = {role: getpass(f"{role} password: ") for role in ("operator", "viewer")}
    bind = vpn_access.bind if vpn_access else "127.0.0.1"
    with StationProcessLock(args.db) as ownership:
        args.mock = not args.real_cameras
        cameras = build_sources(args) if args.operator_station else None
        latency = None
        if args.latency_out is not None:
            from station_hub import LatencyLog

            latency = LatencyLog(args.latency_out, args.motion_csv, args.latency_connection)
        app = create_app(ownership.database_path, credentials, vpn_access=vpn_access,
                         operator_station=args.operator_station, camera_sources=cameras,
                         hub_root=args.hub_root, real_z_floor=args.real_mg400_z_floor,
                         latency=latency)
        try:
            with make_server(bind, args.port, app, threaded=True, ssl_context=tls) as server:
                mode = ("STATION REAL AFTER 'real FENCE'" if args.real_mg400_z_floor is not None
                        else "STATION DRY-RUN" if args.operator_station else "MOCK")
                print(f"{mode} {'https' if tls else 'http'}://{bind}:{args.port}")
                serve_console(server, app.extensions["lab3_simulation"], atom_port=args.atom_port)
        finally:
            app.extensions["camera_registry"].stop_all()


def serve_console(server, simulation, *, atom_port=None):
    stopped = Event()
    atom = None
    if atom_port:
        simulation.atom_required = True
        adapter = StationAdapter(simulation.post_store)
        atom = Thread(target=run_serial_forever, args=(atom_port, 115200, adapter),
                      kwargs={"on_actuator": simulation.atom_event, "stop": stopped}, daemon=True)
        atom.start()

    def watch():
        while not stopped.wait(0.25):
            with simulation.lock:
                simulation.status()

    http = Thread(target=server.serve_forever, daemon=True)
    watchdog = Thread(target=watch, daemon=True)
    http.start()
    watchdog.start()
    try:
        while True:
            with simulation.lock:
                snap = simulation.status()
            job = snap.owner.job_id if snap.owner else "-"
            line = input(f"{snap.state.value}, fence={snap.token}, job={job} > ").strip()
            action, _, argument = line.partition(" ")
            if action == "quit":
                break
            if not action or action == "status":
                continue
            if not argument:
                print("status | recover FENCE | real FENCE | permit JOB | block FENCE | postkontor JSON | dispatch JOB | quit")
                continue
            try:
                if action == "postkontor" and argument:
                    result = simulation.offer_postkontor(argument)
                    print(result.to_json_line() if isinstance(result, StationResult) else result)
                else:
                    result = simulation.console(action, argument.strip())
                    if result is not None:
                        print(result.to_json_line())
            except OwnershipDenied as error:
                print(error)
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        stopped.set()
        server.shutdown()
        http.join()
        watchdog.join()
        if atom is not None:
            atom.join()


if __name__ == "__main__":
    main()
