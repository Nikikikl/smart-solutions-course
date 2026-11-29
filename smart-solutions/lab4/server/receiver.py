"""Lab 4 local receiver and authenticated file ingress."""

from contextlib import contextmanager
import csv
from datetime import datetime, timedelta, timezone
from hmac import compare_digest
import io
import json
import os
from pathlib import Path
import secrets
import stat
from zoneinfo import ZoneInfo

from flask import Flask, abort, request

from ..src.outbox import database
from ..src.record import (
    FIELDS, MAX_FILE, canonical, digest, key, strict_json, topic, utc_text,
    valid_file_path, validate, validate_manifest,
)


class FileConflict(ValueError):
    pass


class Files:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)

    @contextmanager
    def parent(self, path, identity, *, create=False):
        valid_file_path(path, *identity)
        parts = path.split("/")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        directory = os.open(self.root, flags)
        try:
            for part in parts[:-1]:
                if create:
                    try:
                        os.mkdir(part, mode=0o700, dir_fd=directory)
                        os.fsync(directory)
                    except FileExistsError:
                        pass
                child = os.open(part, flags, dir_fd=directory)
                os.close(directory)
                directory = child
            yield directory, parts[-1]
        finally:
            os.close(directory)

    @staticmethod
    def _check(directory, name, meta):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as source:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise FileConflict("Lubatud on tavaline fail.")
            data = source.read(MAX_FILE + 1)
            if len(data) != meta["size"] or digest(data) != meta["sha256"]:
                raise FileConflict("Failiviitel on teine sisu.")
            return data

    def put(self, path, identity, data, meta):
        if not 0 < len(data) <= MAX_FILE or len(data) != meta["size"] or digest(data) != meta["sha256"]:
            raise ValueError("Faili pikkus või räsi ei klapi.")
        with self.parent(path, identity, create=True) as (directory, name):
            temp = ".upload-" + secrets.token_hex(16)
            try:
                fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
                with os.fdopen(fd, "wb") as dest:
                    dest.write(data)
                    dest.flush()
                    os.fsync(dest.fileno())
                try:
                    os.link(temp, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
                except FileExistsError:
                    self._check(directory, name, meta)
                os.fsync(directory)
            finally:
                try:
                    os.unlink(temp, dir_fd=directory)
                except FileNotFoundError:
                    pass

    def verified(self, path, identity, meta):
        with self.parent(path, identity) as (directory, name):
            return self._check(directory, name, meta)


class Receiver:
    def __init__(self, db_path, files, identities):
        self.path, self.files = db_path, files
        self.identities = frozenset(identities)
        with database(db_path) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS cycles (
                    team TEXT NOT NULL, station_id TEXT NOT NULL, cycle INTEGER NOT NULL,
                    record BLOB NOT NULL, sha TEXT NOT NULL, manifest TEXT NOT NULL,
                    received_at TEXT NOT NULL, stored_at TEXT NOT NULL,
                    PRIMARY KEY(team, station_id, cycle)
                );
                CREATE TABLE IF NOT EXISTS conflicts (
                    team TEXT, station_id TEXT, cycle INTEGER, original_sha TEXT,
                    incoming_sha TEXT, reason TEXT, incoming_manifest TEXT, at TEXT
                );
                CREATE TABLE IF NOT EXISTS deliveries (
                    team TEXT, station_id TEXT, cycle INTEGER, sha TEXT, status TEXT, at TEXT
                );
            """)

    def insert(self, subject, payload):
        arrival = utc_text()
        message = strict_json(payload)
        if type(message) is not dict or set(message) != {"record", "files"}:
            raise ValueError("Vigane transpordiümbris.")
        record = validate(message["record"])
        team, station, cycle = identity = key(record)
        if (team, station) not in self.identities or subject != topic(team, station, "cycles"):
            raise ValueError("Teema ja jaama õigus ei klapi.")
        manifest = message["files"]
        validate_manifest(record, manifest)
        raw = canonical(record)
        sha = digest(raw)
        manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        status = "stored"
        with database(self.path, write=True) as db:
            previous = db.execute("SELECT sha,manifest,record FROM cycles WHERE "
                                  "team=? AND station_id=? AND cycle=?", identity).fetchone()
            if previous and (previous["record"] != raw or previous["manifest"] != manifest_json):
                status = "conflict"
                db.execute("INSERT INTO conflicts VALUES (?,?,?,?,?,?,?,?)", (
                    *identity, previous["sha"], sha, "changed_record_or_files", manifest_json, arrival,
                ))
            else:
                for name, meta in manifest.items():
                    self.files.verified(name, identity, meta)
                if previous:
                    status = "duplicate"
                else:
                    db.execute("INSERT INTO cycles VALUES (?,?,?,?,?,?,?,?)",
                               (*identity, raw, sha, manifest_json, arrival, utc_text()))
            db.execute("INSERT INTO deliveries VALUES (?,?,?,?,?,?)", (*identity, sha, status, arrival))
        return dict(team=team, station_id=station, cycle=cycle, record_sha256=sha,
                    status="conflict" if status == "conflict" else "stored")

    def rows(self):
        with database(self.path) as db:
            return [dict(row) for row in db.execute("SELECT * FROM cycles ORDER BY team,station_id,cycle")]

    def export(self):
        output = io.StringIO()
        writer = csv.DictWriter(output, FIELDS)
        writer.writeheader()
        for row in self.rows():
            writer.writerow(json.loads(row["record"]))
        return output.getvalue()

    def summary(self, now=None):
        now = now or datetime.now(timezone.utc)
        local = now.astimezone(ZoneInfo("Europe/Tallinn"))
        start = local.replace(hour=0, minute=0, second=0, microsecond=0)
        limits = [utc_text(t.astimezone(timezone.utc)) for t in (start, start + timedelta(days=1))]
        with database(self.path) as db:
            today = db.execute("""
                SELECT COUNT(*),COALESCE(SUM(json_extract(CAST(record AS TEXT),'$.label')='blocked'),0),
                    COALESCE(SUM(json_extract(CAST(record AS TEXT),'$.cycle_status')='aborted'),0)
                FROM cycles WHERE json_extract(CAST(record AS TEXT),'$.t')>=? AND json_extract(CAST(record AS TEXT),'$.t')<?
            """, limits).fetchone()
            last = db.execute("SELECT record,received_at,stored_at FROM cycles ORDER BY received_at DESC,"
                              "team DESC,station_id DESC,cycle DESC LIMIT 1").fetchone()
        # Free-text notes and filesystem references are not exposed in MCP.
        result = None
        if last:
            record = json.loads(last["record"])
            result = {field: record[field] for field in (
                "team", "station_id", "cycle", "t", "label", "measurement_status", "cycle_status"
            )}
            result.update(received_at=last["received_at"], stored_at=last["stored_at"],
                          synthetic=record["run_id"] == "synthetic")
        return dict(today=today[0], blocked=today[1], aborted=today[2], latest=result)


def file_app(files, accounts):
    """Separate loopback ingress. Accounts map user to (password, team, station)."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_FILE

    @app.put("/files/<path:path>")
    def upload(path):
        if request.remote_addr != "127.0.0.1" or request.host.partition(":")[0] not in {"127.0.0.1", "localhost"}:
            abort(403)
        auth = request.authorization
        account = accounts.get(auth.username) if auth and auth.type == "basic" else None
        if not account or not compare_digest(account[0].encode(), (auth.password or "").encode()):
            abort(401)
        try:
            data = request.get_data()
            files.put(path, account[1:], data, dict(size=request.content_length,
                                                  sha256=request.headers.get("X-SHA256")))
        except FileConflict:
            abort(409)
        except ValueError:
            abort(400)
        except OSError:
            abort(503)
        return "", 204

    return app
