"""Run the Lab 4 prototype and integration checks on loopback only."""

import argparse
from contextlib import ExitStack
from dataclasses import dataclass
from getpass import getpass
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
from threading import Event, Thread
import time

from werkzeug.serving import WSGIRequestHandler, make_server

from private_station import create_app, serve_console
from src.station_process_lock import StationProcessLock

from ..src.fixtures import SyntheticCycles
from ..src.outbox import Outbox, database
from ..src.record import digest, topic
from ..src.workflow import Scene, demo, direction
from .mqtt import Sender, Writer
from .receiver import Files, Receiver, file_app


class QuietHandler(WSGIRequestHandler):
    # Secret MCP URL paths must never reach HTTP access logs.
    def log_request(self, code="-", size="-"):
        pass


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def wait_for(predicate, description, timeout=10):
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() >= deadline:
            raise TimeoutError(description)
        time.sleep(0.02)


@dataclass
class Broker:
    binary: str
    config: Path
    port: int
    process: object = None

    def start(self):
        self.process = subprocess.Popen([self.binary, "-c", str(self.config)],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        def listening():
            if self.process.poll() is not None:
                raise RuntimeError("Mosquitto lõpetas töö. Kontrolli kohalikku seadistust.")
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.1):
                    return True
            except OSError:
                return False
        wait_for(listening, "Mosquitto ei käivitunud.")

    def close(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()


def prepare_broker(directory, binary, accounts, writer_password, plaintext):
    directory.mkdir(mode=0o700)
    passwords = directory / "passwords"
    credentials = {"writer": writer_password, **{user: item[0] for user, item in accounts.items()}}
    passwords.write_text("".join(f"{user}:{password}\n" for user, password in credentials.items()))
    if not plaintext:
        command = shutil.which("mosquitto_passwd")
        if command is None:
            raise RuntimeError("mosquitto_passwd puudub.")
        subprocess.run([command, "-U", str(passwords)], check=True, stdout=subprocess.DEVNULL)
    acl = directory / "acl"
    rules = ["user writer"]
    for _, team, station in accounts.values():
        rules += [f"topic read {topic(team, station, 'cycles')}", f"topic write {topic(team, station, 'stored')}"]
    for user, (_, team, station) in accounts.items():
        rules += [f"user {user}", f"topic write {topic(team, station, 'cycles')}",
                  f"topic write {topic(team, station, 'telemetry')}", f"topic read {topic(team, station, 'stored')}"]
    acl.write_text("\n".join(rules) + "\n")
    port = free_port()
    config = directory / "mosquitto.conf"
    # The generated directory name must be safe for Mosquitto's config syntax.
    if any(char.isspace() for char in str(directory)):
        raise ValueError("Vali töökataloog, mille tees puuduvad tühikud.")
    config.write_text(f"listener {port} 127.0.0.1\nallow_anonymous false\n"
                      "retain_available false\n"
                      f"password_file {passwords}\nacl_file {acl}\n"
                      "persistence false\nmessage_size_limit 65536\n"
                      "log_type error\n")
    return Broker(binary, config, port)


def serve_http(stack, app, port=0):
    server = stack.enter_context(make_server("127.0.0.1", port, app, threaded=True,
                                              request_handler=QuietHandler))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    stack.callback(thread.join)
    stack.callback(server.shutdown)
    return server.server_port


def pump(senders):
    for sender in senders:
        sender.tick()


def acl_checks(broker, accounts, receiver):
    import paho.mqtt.client as mqtt

    baseline = len(receiver.rows())

    def probe(user=None, password=None, publish=()):
        closed, connected = Event(), Event()
        reasons, publishes = [], []
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)

        def on_connect(_client, _data, _flags, reason, _props):
            reasons.append(reason.is_failure)
            if reason.is_failure:
                closed.set()
            else:
                connected.set()

        def on_publish(_client, _data, _mid, reason, _props):
            publishes.append(reason.is_failure)

        client.on_connect = on_connect
        client.on_publish = on_publish
        if user is not None:
            client.username_pw_set(user, password)
        client.connect("127.0.0.1", broker.port)
        client.loop_start()
        try:
            if user is None:
                assert closed.wait(3) and reasons == [True]
            else:
                assert connected.wait(3)
                for index, subject in enumerate(publish, 1):
                    client.publish(subject, b"{}", qos=1)
                    wait_for(lambda: len(publishes) == index, "ACL PUBACK puudub.")
                    assert publishes[-1], subject
        finally:
            client.disconnect()
            client.loop_stop()

    probe()
    a, b = sorted(accounts)
    probe(a, accounts[a][0], [topic(*accounts[b][1:], "cycles"), topic(*accounts[a][1:], "stored")])
    probe(b, accounts[b][0], [topic(*accounts[a][1:], "cycles"), topic(*accounts[b][1:], "stored")])
    assert len(receiver.rows()) == baseline


def integration(workspace, broker, receiver, files, senders, start_writer, app):
    from ..tests.probe import probe_mcp

    fixtures = [SyntheticCycles(s.outbox) for s in senders]
    scenes = [Scene() for _ in fixtures]
    expected = set()
    writer = start_writer()
    writer.drop_next_ack = True
    for i in range(500):
        index = i % len(fixtures)
        scene, fixture = scenes[index], fixtures[index]
        workflow = direction(demo(), scene.source)
        finalize = fixture.prepare(workflow)
        positions = scene.preflight(workflow)
        scene.trace.clear()
        for step in workflow["steps"]:
            scene.apply(step, positions)
        finalize(scene.snapshot(), workflow)
        journal = fixture.outbox.journal()
        last = journal[-1]
        expected.add((fixture.outbox.team, fixture.outbox.station, last["cycle"], last["sha"]))
        if i == 0:
            wait_for(lambda: senders[0].tick(), "Esimene saatmine ebaõnnestus.")
            wait_for(lambda: len(receiver.rows()) == 1, "SQLite'i esimene rida puudub.")
            assert fixture.outbox.journal()[0]["state"] == "pending"
            broker.close()
        elif i == 11:
            # No broker and no receiver. Records built during the outage stay pending.
            writer.link.close()
            for sender in senders:
                sender.link.close()
                queue = sender.outbox
                sender.outbox = Outbox(queue.path, queue.team, queue.station)
            assert sum(len(s.outbox.journal()) for s in senders) == 12
            assert sum(row["state"] == "pending" for s in senders for row in s.outbox.journal()) == 12
            broker.start()
            writer = start_writer()
            for sender in senders:
                sender.link.start(broker.port)
                assert sender.link.ready.wait(5)
        if i >= 11:
            pump(senders)

    def drained():
        pump(senders)
        return all(row["state"] == "stored" for s in senders for row in s.outbox.journal())

    wait_for(drained, "Püsipuhver ei tühjenenud.", timeout=40)
    rows = receiver.rows()
    actual = {(r["team"], r["station_id"], r["cycle"], r["sha"]) for r in rows}
    file_count = sum(len(json.loads(row["manifest"])) for row in rows)
    assert len(expected) == len(rows) == len(actual) == 500 and actual == expected
    archived = {}
    for sender in senders:
        with database(sender.outbox.path) as queue_db:
            archived.update(dict(queue_db.execute("SELECT path,data FROM source_files")))
    assert len(archived) == file_count
    for row in rows:
        identity = row["team"], row["station_id"], row["cycle"]
        assert digest(row["record"]) == row["sha"]
        for path, meta in json.loads(row["manifest"]).items():
            assert files.verified(path, identity, meta) == archived[path]
    with database(receiver.path) as db:
        duplicate_deliveries = db.execute("SELECT COUNT(*) FROM deliveries WHERE status='duplicate'").fetchone()[0]
    assert duplicate_deliveries >= 1
    workspace.joinpath("synthetic-manifest.json").write_text(
        json.dumps({"source_kind": "synthetic", "rows": [
            {k: row[k] if k != "manifest" else json.loads(row[k])
             for k in ("team", "station_id", "cycle", "sha", "manifest")} for row in rows
        ]}, indent=2) + "\n")
    workspace.joinpath("synthetic-cycles.csv").write_text(receiver.export())
    report = dict(source_kind="synthetic", original_keys=len(expected), unique_rows=len(actual),
                  attempts=sum(r["attempts"] for s in senders for r in s.outbox.journal()),
                  duplicate_deliveries=duplicate_deliveries, duplicate_rows=len(rows)-len(actual),
                  lost_keys=len(expected-actual), unexpected_keys=len(actual-expected),
                  pending=0, files_verified=file_count)
    report["mcp"] = probe_mcp(app)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    workspace.joinpath("synthetic-report.json").write_text(rendered + "\n")
    print(rendered)


def prepare_workspace(workspace, mode):
    workspace.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor = workspace / ".lab4-simulation"
    if not any(workspace.iterdir()):
        with descriptor.open("x") as stream:
            stream.write(mode + "\n")
    elif mode != "serve" or descriptor.is_symlink() or not descriptor.is_file() or (
            descriptor.read_text() != "serve\n"):
        raise ValueError("Vali tühi kataloog või varasem Lab 4 serve-kataloog.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "serve"))
    parser.add_argument("--workdir", type=Path, required=True)
    parser.add_argument("--mosquitto", default=shutil.which("mosquitto"))
    parser.add_argument("--plaintext-test-passwords", action="store_true")
    parser.add_argument("--port", type=int, default=5003)
    args = parser.parse_args()
    if args.mosquitto is None or not os.access(args.mosquitto, os.X_OK):
        parser.error("Mosquitto binaar puudub.")
    if args.mode == "serve" and not sys.stdin.isatty():
        parser.error("Jaam vajab kohalikku terminali.")
    os.umask(0o077)
    workspace = args.workdir.resolve()
    try:
        prepare_workspace(workspace, args.mode)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    accounts = {team: (secrets.token_hex(24), team, "sim") for team in ("test-a", "test-b")}
    writer_password = secrets.token_hex(24)
    credentials = ({role: getpass(f"{role}: ") for role in ("operator", "viewer")}
                   if args.mode == "serve" else
                   {role: secrets.token_hex(24) for role in ("operator", "viewer")})
    files = Files(workspace / "files")
    identities = [account[1:] for account in accounts.values()]
    receiver = Receiver(workspace / "receiver.sqlite", files, identities)
    with ExitStack() as stack:
        from tempfile import TemporaryDirectory
        secrets_dir = Path(stack.enter_context(TemporaryDirectory(prefix="lab4-broker-")))
        broker = prepare_broker(secrets_dir / "settings", args.mosquitto, accounts,
                                writer_password, args.plaintext_test_passwords)
        stack.callback(broker.close)
        broker.start()
        acl_checks(broker, accounts, receiver)
        port = serve_http(stack, file_app(files, accounts))
        senders = [Sender(Outbox(workspace / f"{team}.sqlite", team, station), user, password, port)
                   for user, (password, team, station) in accounts.items()]
        for sender in senders:
            stack.callback(sender.link.close)
            sender.link.start(broker.port)
            assert sender.link.ready.wait(5)

        def start_writer():
            writer = Writer(receiver, "writer", writer_password)
            stack.callback(writer.link.close)
            writer.link.start(broker.port)
            assert writer.link.ready.wait(5)
            return writer

        ownership = stack.enter_context(StationProcessLock(workspace / "station.sqlite"))
        app = create_app(ownership.database_path, credentials, lab4={
            "receiver": receiver, "workflows": workspace / "workflows",
            "fixture_prepare": SyntheticCycles(senders[0].outbox).prepare,
            "outbox": senders[0].outbox,
        })
        app.extensions["lab4_probe_credentials"] = credentials if args.mode == "verify" else None
        stack.callback(app.extensions["camera_registry"].stop_all)
        if args.mode == "verify":
            integration(workspace, broker, receiver, files, senders, start_writer, app)
        else:
            start_writer()
            stopped = Event()
            def send_pending():
                while not stopped.wait(0.1):
                    pump(senders)
            thread = Thread(target=send_pending, daemon=True)
            thread.start()
            stack.callback(thread.join)
            stack.callback(stopped.set)
            with make_server("127.0.0.1", args.port, app, threaded=True,
                             request_handler=QuietHandler) as server:
                print(f"Lab 4 SIM http://127.0.0.1:{args.port}")
                serve_console(server, app.extensions["lab3_simulation"])


if __name__ == "__main__":
    main()
