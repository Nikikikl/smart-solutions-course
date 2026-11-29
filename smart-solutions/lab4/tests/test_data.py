from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from lab4.server.mqtt import envelope
from lab4.server.receiver import FileConflict, Files, Receiver, file_app
from lab4.src.fixtures import SyntheticCycles
from lab4.src.outbox import Outbox
from lab4.src.record import FIELDS, canonical, digest, manifest_for, strict_json, topic
from lab4.src.workflow import demo


@pytest.fixture
def pipeline(tmp_path):
    clock = [0.0]
    queue = Outbox(tmp_path / "outbox", "a", "one", clock=lambda: clock[0], max_count=1)
    fixture = SyntheticCycles(queue)
    fixture.prepare(demo())(None, None)
    record, files, sha = queue.next_delivery()
    data = Files(tmp_path / "data")
    db = Receiver(tmp_path / "receiver", data, [("a", "one"), ("b", "one")])
    return queue, record, files, sha, clock, data, db


def test_canonical_shared_field_order(pipeline):
    _, record, _, sha, _, _, _ = pipeline
    source = Path(__file__).resolve().parents[4] / "data-acquisition-course/data-acquisition/lab4/data/cycles.csv"
    if source.exists():
        assert tuple(source.read_text().splitlines()[0].split(",")) == FIELDS
    assert len(record) == 27 and list(json.loads(canonical(record))) == list(FIELDS)
    equivalent = dict(reversed(list(record.items())))
    equivalent["pressure_kpa"] = int(equivalent["pressure_kpa"])
    assert digest(canonical(equivalent)) == sha


@pytest.mark.parametrize(("field", "value"), [
    ("cycle", True), ("cycle", 0), ("cycle", 2**63), ("t", "2026-11-29T04:00:00+02:00"),
    ("t", "2026-11-31T04:00:00Z"), ("tip", "0.6"), ("pressure_kpa", float("inf")),
    ("drop_area_mm2", float("nan")), ("label_source", []), ("cycle_status", None),
    ("pressure_setpoint_kpa", True), ("image", "images/../one/1.jpg"),
    ("curve", "curves/a/two/1.csv"), ("drop_area_mm2", 0),
])
def test_record_rejects_bad_fields(pipeline, field, value):
    record = pipeline[1]
    with pytest.raises(ValueError):
        canonical({**record, field: value})


@pytest.mark.parametrize("raw", [b'{"cycle":1,"cycle":2}', b'{"a": {"b":1,"b":2}}', b'[NaN]', b'[Infinity]', b'[1e999]', '[0]'.encode('utf-16')])
def test_strict_json(raw):
    with pytest.raises(ValueError):
        strict_json(raw)


def put(data, record, files):
    meta = manifest_for(files)
    for path, content in files.items():
        data.put(path, (record["team"], record["station_id"], record["cycle"]), content, meta[path])


def test_recovery_conflict_ack_and_archive(pipeline):
    queue, record, files, sha, clock, data, db = pipeline
    subject = topic("a", "one", "cycles")
    with pytest.raises(BufferError):
        SyntheticCycles(queue).prepare(demo())
    with pytest.raises(FileNotFoundError):
        db.insert(subject, envelope(record, files))
    put(data, record, files)
    ack = db.insert(subject, envelope(record, files))
    assert ack["status"] == "stored"
    queue = Outbox(queue.path, "a", "one", clock=lambda: clock[0], max_count=1)
    db = Receiver(db.path, data, [("a", "one"), ("b", "one")])
    assert queue.journal()[0]["state"] == "pending"
    assert not queue.acknowledge({**ack, "team": "b"})
    assert not queue.acknowledge({**ack, "record_sha256": "0" * len(sha)})
    assert not queue.acknowledge({**ack, "cycle": 2})
    # Accelerated 10-minute outage. This is independent of physical VPN.
    assert queue.next_delivery() is None
    clock[0] += 600
    assert queue.next_delivery()[0] == record
    assert db.insert(subject, envelope(record, files)) == ack
    conflict = db.insert(subject, envelope({**record, "note": "SYNTHETIC conflict."}, files))
    assert conflict["status"] == "conflict" and not queue.acknowledge(conflict)
    assert len(db.rows()) == 1 and db.rows()[0]["sha"] == sha
    assert queue.acknowledge(ack) and not queue.acknowledge(ack)
    assert queue.journal()[0]["state"] == "stored"
    assert queue.reserve(record["t"], 100) == 2
    assert queue.journal()[1]["state"] == "started"
    assert db.export().splitlines()[0].split(",") == list(FIELDS)


def test_forged_ack_cannot_clear_unattempted_or_blocked_record(pipeline):
    queue, record, files, sha, _, data, db = pipeline
    put(data, record, files)
    ack = db.insert(topic("a", "one", "cycles"), envelope(record, files))
    assert not queue.acknowledge({**ack, "status": "conflict"})
    assert queue.journal()[0]["state"] == "blocked"
    assert not queue.acknowledge(ack)


def test_file_identity_integrity_and_symlinks(pipeline, tmp_path):
    _, record, files, _, _, data, db = pipeline
    path = record["curve"]
    account = {"a": ("synthetic-example-a", "a", "one"), "b": ("synthetic-example-b", "b", "one")}
    client = file_app(data, account).test_client()
    headers = {"X-SHA256": digest(files[path])}
    assert client.put("/files/" + path, data=files[path], headers=headers).status_code == 401
    assert client.put("/files/" + path, data=files[path], auth=("b", account["b"][0]), headers=headers).status_code == 400
    assert client.put("/files/" + path, data=files[path][:-1], auth=("a", account["a"][0]), headers=headers).status_code == 400
    assert client.put("/files/" + path, data=files[path], auth=("a", account["a"][0]), headers=headers).status_code == 204
    with pytest.raises(FileConflict):
        data.put(path, ("a", "one"), b"different", {"size": 9, "sha256": digest(b"different")})
    assert data.verified(path, ("a", "one"), manifest_for(files)[path]) == files[path]
    (data.root / "images").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(OSError):
        data.put(record["image"], ("a", "one"), files[record["image"]], manifest_for(files)[record["image"]])
    # A fully processed record cannot be published on the other team's topic.
    with pytest.raises(ValueError):
        db.insert(topic("b", "one", "cycles"), envelope(record, files))


def test_atom_event_identity_restart_and_capacity(tmp_path):
    queue = Outbox(tmp_path / "station", "a", "one", max_count=4, max_bytes=300)
    cycle = queue.reserve("2026-11-29T22:00:00Z", 250)
    event = dict(event_id="boot-1", team="a", station_id="one", cycle=cycle, boot_id="boot",
                 operation_id="1", result="completed", source_kind="synthetic")
    ack = queue.accept_atom(event)
    assert ack == dict(cmd="lab4_ack", event_id="boot-1", team="a", station_id="one", cycle=cycle)
    restarted = Outbox(queue.path, "a", "one", max_count=4, max_bytes=300)
    assert restarted.accept_atom(event) == ack
    with pytest.raises(ValueError):
        restarted.accept_atom({**event, "result": "aborted"})
    with pytest.raises(ValueError):
        restarted.accept_atom({**event, "station_id": "elsewhere"})
    with pytest.raises(BufferError):
        restarted.reserve("2026-11-29T22:00:00Z", 100)
    assert restarted.journal()[0]["state"] == "started"


def test_tallinn_day(pipeline):
    _, record, files, _, _, data, db = pipeline
    record["t"] = "2026-11-29T22:00:00Z"
    put(data, record, files)
    db.insert(topic("a", "one", "cycles"), envelope(record, files))
    assert db.summary(datetime(2026, 11, 29, 21, 59, tzinfo=timezone.utc))["today"] == 0
    assert db.summary(datetime(2026, 11, 29, 22, 0, tzinfo=timezone.utc))["today"] == 1

def test_interrupted_upload_can_retry(pipeline, monkeypatch):
    import os

    _, record, files, _, _, data, db = pipeline
    path = record["curve"]
    meta = manifest_for(files)
    with monkeypatch.context() as patch:
        def interrupted(*args, **kwargs):
            raise OSError("injected interruption before publish")
        patch.setattr(os, "link", interrupted)
        with pytest.raises(OSError):
            data.put(path, ("a", "one", 1), files[path], meta[path])
    assert not list(data.root.rglob(".upload-*"))
    assert not (data.root / path).exists()
    put(data, record, files)
    assert db.insert(topic("a", "one", "cycles"), envelope(record, files))["status"] == "stored"


def test_serve_reopens_only_its_own_workspace(tmp_path):
    from lab4.server.local import prepare_workspace

    workspace = tmp_path / "serve"
    prepare_workspace(workspace, "serve")
    store = Outbox(workspace / "queue", "a", "one")
    store.reserve("2026-11-29T01:02:03Z", 250)
    prepare_workspace(workspace, "serve")
    assert Outbox(store.path, "a", "one").journal()[0]["state"] == "started"
    with pytest.raises(ValueError):
        prepare_workspace(workspace, "verify")
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()
    (unrelated / "untouched").write_text("fixture")
    with pytest.raises(ValueError):
        prepare_workspace(unrelated, "serve")
