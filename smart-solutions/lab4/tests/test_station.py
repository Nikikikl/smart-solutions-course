from time import monotonic

import pytest

from private_station import create_app
from src.ownership_model import State
from lab4.src.mcp import VERSION
from lab4.src.workflow import Scene, demo, direction

from .probe import probe_mcp


@pytest.fixture
def station(tmp_path):
    clock = [100.0]
    offset = [0.0]
    credentials = {"operator": "synthetic-operator", "viewer": "synthetic-viewer"}
    config = {"workflows": tmp_path / "workflows"}
    app = create_app(tmp_path / "ownership", credentials, lambda: clock[0],
                     camera_clock=lambda: monotonic() + offset[0], lab4=config)
    app.extensions["lab4_probe_credentials"] = credentials
    try:
        assert app.extensions["camera_registry"].sources["table"].get_frame(timeout=2)
        session = Session(app, credentials)
        yield session, clock, offset
    finally:
        runner = app.extensions["lab4_workflow"]
        if runner.thread:
            runner.thread.join(2)
        app.extensions["camera_registry"].stop_all()


class Session:
    headers = {"X-Lab3-Request": "1"}

    def __init__(self, app, credentials):
        self.app, self.credentials = app, credentials
        self.gateway = app.extensions["lab3_simulation"]
        self.runner = app.extensions["lab4_workflow"]
        self.client = app.test_client()

    def control(self, client=None, role="operator"):
        return (client or self.client).get("/api/control", auth=(role, self.credentials[role])).json

    def call(self, action, job=None, value=None, *, control=False, client=None, role="operator", ticket=None):
        client = client or self.client
        fresh = self.control(client, role)["ticket"] if ticket is None else ticket
        body = dict(job=job, ticket=fresh)
        if not control:
            body["value"] = value
        prefix = "/api/control/" if control else "/lab4/workflow/"
        return client.post(prefix + action, auth=(role, self.credentials[role]), headers=self.headers, json=body)

    def recover(self):
        self.gateway.console("recover", str(self.gateway.model.snapshot().token))

    def reserve(self):
        result = self.call("reserve", control=True)
        assert result.status_code == 200
        return result.json["job"]

    def permit(self, job):
        self.gateway.console("permit", job)

    def join(self):
        self.runner.thread.join(2)
        assert not self.runner.thread.is_alive()


def test_twenty_independent_repetitions(station):
    s, _, _ = station
    s.recover()
    snapshots = []
    for _ in range(20):
        job = s.reserve()
        s.permit(job)
        with s.gateway.lock:
            s.runner.start(s.gateway.grant, demo(), reset=True)
        s.join()
        assert s.runner.result == {"state": "done"}
        assert s.gateway.model.read_snapshot().state is State.FREE
        snapshots.append(s.runner.scene.snapshot())
    expected = snapshots[0]
    assert all(s == expected for s in snapshots)
    assert expected["position"] == [100, 0, 50, 0]
    assert expected["holders"] == [[2, 3, 4, 5], [1]]
    assert expected["trace"] == [step["action"] for step in demo()["steps"]]
    assert not expected["held"] and not expected["suction"]


def test_five_glasses_both_directions():
    scene = Scene()
    for _ in range(10):
        workflow = direction(demo(), scene.source)
        positions = scene.preflight(workflow)
        for step in workflow["steps"]:
            scene.apply(step, positions)
    assert scene.holders == [list(range(1, 6)), []] and scene.source == 0


@pytest.mark.parametrize(("field", "bad"), [
    ("cad_config_id", "unapproved"), ("calibration_id", "old"),
    ("poses", {"bad": [0, 0, 0, 0]}), ("speed_pct", 21),
    ("steps", [{"action": "dispense", "s": 1}]), ("steps", [{"action": "cure", "s": 4}]),
    ("steps", [{"action": "move", "pose": "missing"}]),
    ("steps", [{"action": "move", "pose": "source"}, {"action": "move", "pose": "target"}]),
])
def test_workflow_validation(field, bad):
    value = demo()
    value[field] = bad
    with pytest.raises(ValueError):
        Scene().preflight(value)


def test_competing_viewers_tickets_and_release(station):
    s, clock, _ = station
    s.recover()
    old = s.control()["ticket"]
    job = s.call("reserve", control=True, ticket=old).json["job"]
    assert s.call("teach", job, ticket=old).status_code == 409
    other = s.app.test_client()
    assert s.call("reserve", control=True, client=other).status_code == 409
    assert s.call("play", job, demo(), client=other).status_code == 409
    assert s.call("play", job, demo(), role="viewer", client=s.app.test_client()).status_code == 403
    assert s.client.post("/lab4/workflow/play", auth=("operator", s.credentials["operator"]), json={}).status_code == 403
    assert s.call("teach", job).json["position"] == [60, 0, 50, 0]
    assert s.call("save", job, demo()).status_code == 200
    assert s.call("save", job, demo()).status_code == 400
    assert s.app.test_client().get("/lab4/workflow/saved/sim-transfer-v1.json",
                        auth=("viewer", s.credentials["viewer"])).json == demo()
    assert s.call("release", job).status_code == 200
    job = s.reserve()
    ticket = s.control()["ticket"]
    clock[0] += 11
    assert s.call("play", job, demo(), ticket=ticket).status_code == 409
    assert s.gateway.model.read_snapshot().state is State.UNCERTAIN
    assert s.call("reserve", control=True).status_code == 409


@pytest.mark.parametrize("fault", ["stop", "expired", "camera"])
def test_interruption_and_replay_exclusion(station, fault):
    s, clock, offset = station
    s.recover()
    job = s.reserve()
    value = demo()
    value["steps"].insert(0, {"action": "wait", "ms": 300})
    assert s.call("play", job, value).status_code == 409
    s.permit(job)
    assert s.call("play", job, value).status_code == 200
    assert s.call("finish", job, control=True).status_code == 409
    assert s.call("play", job, value).status_code == 409
    replay = s.gateway.offer_postkontor(
        '{"job":"letter","letter":"B","session":"mock-atom","seq":1,"job_id":"lab4-test"}'
    )
    assert replay.status == "refused" and replay.reason == "executor_busy"
    if fault == "stop":
        assert s.call("heartbeat", job, control=True).status_code == 200
        assert s.call("stop", job, control=True).status_code == 200
    elif fault == "expired":
        clock[0] += 11
    else:
        offset[0] += 2
    s.join()
    assert s.runner.result["state"] == "interrupted"
    assert s.gateway.model.read_snapshot().state is State.UNCERTAIN
    assert s.call("reserve", control=True).status_code == 409


def test_restart_has_no_motion_permission(tmp_path):
    credentials = {"operator": "synthetic-operator", "viewer": "synthetic-viewer"}
    state = tmp_path / "station"
    config = {"workflows": tmp_path / "workflows"}
    app = create_app(state, credentials, lab4=config)
    try:
        assert app.extensions["camera_registry"].sources["table"].get_frame(timeout=2)
        browser = Session(app, credentials)
        browser.recover()
        job = browser.reserve()
        path = browser.call("mcp-open").json["path"]
        other = create_app(state, credentials, lab4=config)
        try:
            session = Session(other, credentials)
            assert session.gateway.model.read_snapshot().state is State.UNCERTAIN
            assert session.call("play", job, demo(), ticket="x").status_code == 409
            assert other.test_client().post(path, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 403
        finally:
            other.extensions["camera_registry"].stop_all()
    finally:
        app.extensions["camera_registry"].stop_all()


def test_mcp_loopback_lifecycle_and_read_only(station):
    s, clock, _ = station
    assert probe_mcp(s.app)["tool_calls"] == 8
    audit = s.client.get("/lab4/mcp-audit", auth=("operator", s.credentials["operator"])).json
    assert any(row["tool"] == "api" and row["result"] == "denied" and not row["arguments"] for row in audit)
    assert s.app.test_client().get("/lab4/mcp-audit", auth=("viewer", s.credentials["viewer"])).status_code == 403
    old = s.call("mcp-open").json["path"]
    newer = s.call("mcp-open").json["path"]
    assert old != newer
    probe = s.app.test_client()
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": VERSION, "capabilities": {}, "clientInfo": {"name": "probe"}}}
    assert probe.post(old, json=init).status_code == 403
    assert probe.post(newer, json=init, headers={"Origin": "https://invalid.example"}).status_code == 403
    assert probe.post(newer, json=init, base_url="http://invalid.example").status_code == 400
    clock[0] += 301
    reply = probe.post(newer, json=init)
    assert reply.status_code == 403 and "suletud" in reply.json["error"]["message"]


def test_vpn_mode_cannot_enable_lab4(tmp_path):
    from private_station import VpnAccess

    with pytest.raises(ValueError, match="loopback"):
        create_app(tmp_path / "state", {}, vpn_access=VpnAccess("10.0.0.1", "10.0.0.2"), lab4={})


def test_web_jog_play_and_mcp_snapshot_does_not_issue_tickets(station):
    s, clock, _ = station
    s.recover()
    page = s.client.get("/", auth=("operator", s.credentials["operator"]))
    assert b'data-workflow="jog"' in page.data and b"/stream/table.mjpg" in page.data
    assert s.client.get("/lab4/workflow.js", auth=("operator", s.credentials["operator"])).status_code == 200
    job = s.reserve()
    s.permit(job)
    ticket = s.control()["ticket"]
    issued = dict(s.gateway.tickets)
    clock[0] += 1
    snapshot = s.client.get("/lab4/status", auth=("operator", s.credentials["operator"]))
    assert snapshot.json["state"] == "RESERVED"
    assert s.gateway.tickets == issued
    assert s.call("jog", job, [65, 0, 50, 0], ticket=ticket).status_code == 200
    s.join()
    job = s.reserve()
    s.permit(job)
    assert s.call("play", job, demo()).status_code == 200
    s.join()
    assert s.runner.result == {"state": "done"} and s.runner.scene.holders == [[2, 3, 4, 5], [1]]
