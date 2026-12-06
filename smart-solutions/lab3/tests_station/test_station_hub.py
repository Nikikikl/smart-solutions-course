import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from private_station import MockGateway, VpnAccess, create_app
from src.ownership_model import Owner, OwnershipDenied, State
from src.serial_transport import process_lines
from src.station_adapter import StationAdapter
from station_hub import WRITE


@unittest.skipUnless(os.environ.get("LAB3_HUB_ROOT"), "requires a private CAD fixture")
class StationHubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.now = 100
        cls.camera_offset = 0
        cls.credentials = {"operator": "test-operator-only", "viewer": "test-viewer-only"}
        with patch("serial.Serial", side_effect=AssertionError("Hub opened a serial port")) as serial_port:
            cls.app = create_app(
                Path(temp.name) / "station.sqlite", cls.credentials, lambda: cls.now,
                camera_clock=lambda: time.monotonic() + cls.camera_offset,
                vpn_access=VpnAccess("192.168.1.20", "10.77.31.3"), operator_station=True,
                hub_root=os.environ["LAB3_HUB_ROOT"],
            )
            cls.addClassCleanup(cls.app.extensions["camera_registry"].stop_all)
            assert cls.app.extensions["camera_registry"].sources["table"].get_frame() is not None
            serial_port.assert_not_called()
        cls.gateway = cls.app.extensions["lab3_simulation"]

    def setUp(self):
        self.base = "https://192.168.1.20:8443"
        self.operator = self.app.test_client()
        self.second = self.app.test_client()
        self.viewer = self.app.test_client()

    def get(self, path, *, client=None, role="operator", address="10.77.31.3"):
        auth = (role, self.credentials[role]) if role else None
        return (client or self.operator).get(path, auth=auth, base_url=self.base,
                                            environ_overrides={"REMOTE_ADDR": address})

    def post(self, path, payload, *, client=None, role="operator", origin=True):
        return (client or self.operator).post(
            path, json=payload, base_url=self.base, auth=(role, self.credentials[role]),
            environ_overrides={"REMOTE_ADDR": "10.77.31.3"},
            headers={"Origin": self.base if origin is True else origin} if origin else {},
        )

    def test_existing_hub_ui_and_routes_are_protected(self):
        for path in ("/", "/picker", "/hub/state", "/hub/tests", "/api/layout",
                     "/static/hub.js", "/viewer/anim.json", "/viewer/scene.glb", "/cameras/"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path, role=None).status_code, 401)
                self.assertEqual(self.get(path, address="192.168.1.1").status_code, 403)
                with self.get(path, role="viewer") as value:
                    self.assertEqual(value.status_code, 200)
        self.assertIn(b"MG400 Station Hub", self.get("/").data)
        self.assertEqual(self.get("/picker").headers["X-Frame-Options"], "SAMEORIGIN")
        self.assertEqual(self.get("/unrecognized").status_code, 404)
        for path in WRITE:
            with self.subTest(post=path):
                self.assertEqual(self.post(path, {}, role="viewer").status_code, 403)
                self.assertEqual(self.post(path, {}, origin="https://elsewhere.invalid").status_code, 403)
                self.assertEqual(self.post(path, {}, origin=False).status_code, 403)
        self.assertEqual(self.post("/api/speed", {"padding": "x" * (65 * 1024)}).status_code, 413)
        for path in ("/hub/mode", "/hub/connect", "/api/letter", "/lab4/workflow/start"):
            self.assertEqual(self.post(path, {"mode": "real"}).status_code, 404)
        self.assertIs(self.get("/hub/state").json["real_available"], False)

    def test_single_owner_atom_conflict_and_no_resume(self):
        self.assertEqual(self.post("/hub/arm", {"armed": True}).status_code, 409)
        self.gateway.console("recover", str(self.gateway.status().token))
        self.assertEqual(self.post("/hub/arm", {"armed": True}).status_code, 200)
        self.assertEqual(self.post("/hub/arm", {"armed": True}, client=self.second).status_code, 409)
        self.assertEqual(self.post("/api/speed", {"ratio": 10}, client=self.second).status_code, 409)
        self.assertFalse(self.get("/hub/state", client=self.second).json["motion"]["armed"])
        self.assertTrue(self.get("/hub/state").json["motion"]["armed"])
        self.assertEqual(self.post("/hub/jog", {"space": "cart", "axis": "x", "delta": 1}).status_code, 200)
        self.assertEqual(self.post("/api/pump", {"mode": "suck"}).status_code, 200)
        line = '{"job":"letter","letter":"A","session":"atom","seq":1,"job_id":"hub-conflict"}'
        self.assertEqual(self.gateway.offer_postkontor(line).reason, "executor_busy")
        self.assertEqual(self.post("/api/text/draw", {"text": "A", "area": "sheet"}).status_code, 409)
        self.assertEqual(self.post("/hub/heartbeat", {}, client=self.second).status_code, 409)
        self.assertEqual(self.post("/hub/heartbeat", {}).status_code, 200)
        type(self).camera_offset = 2
        try:
            state = self.get("/hub/state").json
            self.assertFalse(state["motion"]["armed"])
            self.assertEqual(state["robot"]["pump_mode"], "off")
            self.assertIsNone(state["robot"]["target"])
            self.assertIs(self.gateway.status().state, State.UNCERTAIN)
        finally:
            type(self).camera_offset = 0
        self.assertEqual(self.post("/hub/heartbeat", {}).status_code, 409)
        self.assertEqual(self.post("/hub/arm", {"armed": True}).status_code, 409)
        self.gateway.console("recover", str(self.gateway.status().token))
        self.assertEqual(self.post("/hub/arm", {"armed": True}).status_code, 200)
        self.assertEqual(self.post("/hub/enable", {}).status_code, 200)
        self.assertEqual(self.post("/hub/jog_hold", {"axis": "x", "dir": 1}).status_code, 200)
        type(self).now += 11
        self.assertEqual(self.post("/hub/heartbeat", {}).status_code, 409)
        self.assertFalse(self.get("/hub/state").json["robot"]["enabled"])
        self.assertIs(self.gateway.status().state, State.UNCERTAIN)


@unittest.skipUnless(os.environ.get("LAB3_HUB_ROOT"), "requires a private CAD fixture")
class StationRealTests(StationHubTests):
    """Real MG400 path with a recording stand-in robot: no TCP to the arm."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.now = 100
        cls.camera_offset = 0
        cls.credentials = {"operator": "test-operator-only", "viewer": "test-viewer-only"}
        cls.app = create_app(
            Path(temp.name) / "station.sqlite", cls.credentials, lambda: cls.now,
            camera_clock=lambda: time.monotonic() + cls.camera_offset,
            vpn_access=VpnAccess("192.168.1.20", "10.77.31.3"), operator_station=True,
            hub_root=os.environ["LAB3_HUB_ROOT"], real_z_floor=-100.0,
        )
        cls.addClassCleanup(cls.app.extensions["camera_registry"].stop_all)
        cls.gateway = cls.app.extensions["lab3_simulation"]
        hub = cls.gateway.hub_approve.__self__
        stand_in, cls.calls = type(hub.robots.sim)(speed_ratio=20), []

        class Recorder:
            def call(self, path, body=None):
                cls.calls.append(path)
                return {"ok": True} if path == "/disconnect" else stand_in.call(path, body)

        hub.robots.real, cls.hub = Recorder(), hub

    test_existing_hub_ui_and_routes_are_protected = None
    test_single_owner_atom_conflict_and_no_resume = None

    def test_local_approval_bounded_commands_and_hold_loss(self):
        self.gateway.console("recover", str(self.gateway.status().token))
        self.assertEqual(self.post("/hub/mode", {"mode": "real"}).status_code, 404)
        with patch("station_hub.OTHER_MG400_PORTS", ()):
            self.gateway.console("real", str(self.gateway.status().token))
        self.assertTrue(self.hub.real_mode())
        self.assertIn("/enable", self.calls)
        self.assertEqual(self.post("/hub/arm", {"armed": True}).status_code, 200)
        for path in ("/hub/enable", "/api/pump", "/api/speed", "/api/goto", "/hub/clear_error"):
            self.assertEqual(self.post(path, {}).status_code, 403, path)
        self.assertEqual(self.post("/hub/jog_hold", {"axis": "x", "dir": "1"}).status_code, 400)
        self.assertEqual(self.post("/hub/jog_hold", {"axis": "x", "dir": 1}).status_code, 200)
        type(self).now += 0.2
        self.assertEqual(self.post("/hub/jog_hold", {"axis": "x", "dir": 1}).status_code, 200)
        type(self).now += 1            # renewals stopped: lost link
        self.assertIs(self.gateway.status().state, State.UNCERTAIN)
        self.assertEqual(self.calls[-2:], ["/stop", "/disconnect"])
        self.assertFalse(self.hub.real_mode())
        self.assertEqual(self.post("/hub/jog_hold", {"axis": "x", "dir": 1}).status_code, 409)
        self.gateway.console("recover", str(self.gateway.status().token))
        self.assertFalse(self.hub.real_mode())     # recovery alone never resumes Real


class StationAtomAlarmTests(unittest.TestCase):
    def test_usb_alarm_stops_real_and_requires_local_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            gateway = MockGateway(Path(tmp) / "station.sqlite", lambda: 100, lambda: True)
            gateway.atom_required = True
            gateway.console("recover", str(gateway.status().token))
            stops = []
            gateway.hub_real = lambda: not stops
            gateway.hub_stop = lambda: stops.append("stop")
            active = {"ev": "actuator_state", "alarm": False, "ready": True}
            gateway.atom_event(active)
            grant = gateway.model.reserve(Owner("cad-hub", "test", "cad-job"),
                                          lease_seconds=10, sequence_seconds=30)
            gateway.model.activate(grant)
            gateway.grant = grant
            alarm = {"ev": "alarm", "alarm": True, "ready": False, "boot": 12, "alarm_id": 1}
            sample = {"t": 10, "adc": 1234, "valve": 0, "seq": 0, "missed": 0}
            job = {"letter": "A", "session": "post-office", "seq": 1, "job_id": "job-1"}
            emitted = []
            process_lines(map(json.dumps, [alarm, sample, job]), StationAdapter(gateway.post_store),
                          emit=lambda line: emitted.append(json.loads(line)),
                          on_actuator=gateway.atom_event)
            self.assertEqual(stops, ["stop"])
            self.assertEqual(gateway.status().reason, "actuator_alarm")
            self.assertEqual(emitted[0], {"cmd": "alarm_ack", "boot": 12, "alarm_id": 1})
            self.assertEqual(emitted[1], {"station_ack": {"id": "job-1"}})
            self.assertEqual(emitted[2]["post_office_result"]["reason"], "robot_not_enabled")
            self.assertEqual(len(emitted), 3)
            with self.assertRaisesRegex(OwnershipDenied, "clear_alarm_locally_at_atom"):
                gateway.console("recover", str(gateway.status().token))
            gateway.atom_event(active)
            self.assertIs(gateway.status().state, State.UNCERTAIN)
            gateway.console("recover", str(gateway.status().token))
            self.assertIs(gateway.status().state, State.FREE)
            self.assertFalse(gateway.hub_real())

    def test_usb_status_timeout_stops_real_and_blocks_new_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            now = [100]
            gateway = MockGateway(Path(tmp) / "station.sqlite", lambda: now[0], lambda: True)
            gateway.atom_required = True
            gateway.console("recover", str(gateway.status().token))
            approvals = []
            gateway.hub_approve = lambda: approvals.append("real")
            gateway.hub_real = lambda: bool(approvals)
            gateway.hub_stop = approvals.clear
            with self.assertRaisesRegex(OwnershipDenied, "local_atom_not_ready"):
                gateway.console("real", str(gateway.status().token))
            gateway.atom_event({"ev": "actuator_state", "alarm": False, "ready": True})
            gateway.console("real", str(gateway.status().token))
            self.assertTrue(gateway.hub_real())
            now[0] += 3
            self.assertIs(gateway.status().state, State.BLOCKED)
            self.assertFalse(gateway.hub_real())
