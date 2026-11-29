"""Durable station-side journal, event handoff and retry queue."""

from contextlib import contextmanager
import json
import sqlite3
import time

from .record import canonical, digest, identifier, key, manifest_for, parse_utc, positive_int, utc_text, validate_manifest


@contextmanager
def database(path, *, write=False):
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA synchronous=FULL")
        if write:
            connection.execute("BEGIN IMMEDIATE")
        with connection:
            yield connection
    finally:
        connection.close()


class Outbox:
    def __init__(self, path, team, station, *, max_count=64, max_bytes=64*1024*1024, clock=time.time):
        self.path, self.clock = path, clock
        self.team, self.station = identifier(team), identifier(station)
        self.max_count, self.max_bytes = max_count, max_bytes
        with database(path) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS station (
                    team TEXT, station TEXT, PRIMARY KEY(team, station)
                );
                CREATE TABLE IF NOT EXISTS journal (
                    cycle INTEGER PRIMARY KEY AUTOINCREMENT, t TEXT NOT NULL,
                    reservation INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'started',
                    record BLOB, sha TEXT, attempts INTEGER NOT NULL DEFAULT 0,
                    next_attempt REAL NOT NULL DEFAULT 0, error TEXT
                );
                CREATE TABLE IF NOT EXISTS source_files (
                    cycle INTEGER REFERENCES journal, path TEXT, data BLOB NOT NULL,
                    PRIMARY KEY(cycle, path)
                );
                CREATE TABLE IF NOT EXISTS atom_events (
                    event_id TEXT PRIMARY KEY, cycle INTEGER NOT NULL UNIQUE REFERENCES journal,
                    boot_id TEXT NOT NULL, operation_id TEXT NOT NULL, result TEXT NOT NULL
                );
            """)
        with database(path, write=True) as db:
            identities = [tuple(row) for row in db.execute("SELECT team,station FROM station")]
            if not identities:
                db.execute("INSERT INTO station VALUES (?,?)", (self.team, self.station))
            elif identities != [(self.team, self.station)]:
                raise ValueError("Jaamapuhvri tunnus ei klapi.")

    def reserve(self, t, size):
        t = utc_text(parse_utc(t))
        if type(size) is not int or size < 1:
            raise ValueError("Vigane broneering.")
        with database(self.path, write=True) as db:
            count, used = db.execute(
                "SELECT COUNT(*),COALESCE(SUM(reservation),0) FROM journal WHERE state!='stored'"
            ).fetchone()
            if count >= self.max_count or used + size > self.max_bytes:
                raise BufferError("Jaama püsipuhver on täis.")
            return db.execute("INSERT INTO journal(t,reservation) VALUES (?,?)", (t,size)).lastrowid

    def accept_atom(self, message):
        expected = {"event_id", "team", "station_id", "cycle", "boot_id", "operation_id",
                    "result", "source_kind"}
        if (type(message) is not dict or set(message) != expected
                or (message["team"], message["station_id"]) != (self.team, self.station)
                or message["source_kind"] != "synthetic" or message["result"] not in ("completed", "aborted")):
            raise ValueError("Atomi sündmus ei kuulu sellele virtuaalsele jaamale.")
        event_id = identifier(message["event_id"])
        boot_id = identifier(message["boot_id"])
        operation_id = identifier(message["operation_id"])
        cycle = positive_int(message["cycle"])
        if event_id != f"{boot_id}-{operation_id}":
            raise ValueError("Atomi sündmuse tunnus ei klapi.")
        fields = event_id, cycle, boot_id, operation_id, message["result"]
        with database(self.path, write=True) as db:
            old = db.execute("SELECT * FROM atom_events WHERE event_id=? OR cycle=?",
                             (event_id, cycle)).fetchone()
            if old:
                if tuple(old) != fields:
                    raise ValueError("Atomi sündmus on vastuolus varasema kirjega.")
            else:
                row = db.execute("SELECT state FROM journal WHERE cycle=?", (cycle,)).fetchone()
                if not row or row["state"] != "started":
                    raise ValueError("Tsükkel ei oota Atomi sündmust.")
                db.execute("INSERT INTO atom_events VALUES (?,?,?,?,?)", fields)
        return {"cmd": "lab4_ack", "event_id": event_id, "team": self.team,
                "station_id": self.station, "cycle": cycle}

    def finish(self, record, files):
        raw = canonical(record)
        record = json.loads(raw)
        team, station, cycle = key(record)
        if (team, station) != (self.team, self.station):
            raise ValueError("Vale jaam.")
        validate_manifest(record, manifest_for(files))
        with database(self.path, write=True) as db:
            row = db.execute("SELECT * FROM journal WHERE cycle=?", (cycle,)).fetchone()
            event = db.execute("SELECT result FROM atom_events WHERE cycle=?", (cycle,)).fetchone()
            if (not row or row["state"] != "started" or row["t"] != record["t"]
                    or record["cycle_status"] == "completed" and (not event or event[0] != "completed")):
                raise ValueError("Tsükkel ei ole lõpetatav.")
            if sum(map(len, files.values())) + len(raw) > row["reservation"]:
                raise BufferError("Tsükli lähtefailid ületavad broneeringut.")
            db.executemany("INSERT INTO source_files VALUES (?,?,?)",
                           ((cycle, name, data) for name, data in files.items()))
            db.execute("UPDATE journal SET state='pending',record=?,sha=? WHERE cycle=?",
                       (raw, digest(raw), cycle))

    def next_delivery(self):
        with database(self.path, write=True) as db:
            now = self.clock()
            row = db.execute(
                "SELECT * FROM journal WHERE state='pending' AND next_attempt<=? ORDER BY cycle LIMIT 1",
                (now,),
            ).fetchone()
            if row is None:
                return None
            cycle = row["cycle"]
            files = dict(db.execute("SELECT path,data FROM source_files WHERE cycle=?", (cycle,)))
            delay = min(30, 0.25 * 2**min(row["attempts"], 7))
            db.execute("UPDATE journal SET attempts=attempts+1,next_attempt=? WHERE cycle=?",
                       (now + delay, cycle))
            return json.loads(row["record"]), files, row["sha"]

    def acknowledge(self, message):
        if (type(message) is not dict or set(message) != {
            "team", "station_id", "cycle", "record_sha256", "status"
        } or message["team"] != self.team or message["station_id"] != self.station
                or type(message["cycle"]) is not int or not 0 < message["cycle"] < 2**63
                or message["status"] not in ("stored", "conflict", "invalid")):
            return False
        with database(self.path, write=True) as db:
            row = db.execute("SELECT * FROM journal WHERE cycle=?", (message["cycle"],)).fetchone()
            if not row or row["sha"] != message["record_sha256"] or row["state"] != "pending" or not row["attempts"]:
                return False
            state = "stored" if message["status"] == "stored" else "blocked"
            db.execute("UPDATE journal SET state=?,error=? WHERE cycle=?",
                       (state, None if state == "stored" else message["status"], message["cycle"]))
            return state == "stored"

    def journal(self):
        with database(self.path) as db:
            return [dict(row) for row in db.execute(
                "SELECT cycle,t,state,sha,attempts,error FROM journal ORDER BY cycle"
            )]
