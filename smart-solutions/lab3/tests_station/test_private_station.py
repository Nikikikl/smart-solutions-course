import tempfile
import json
import time
import unittest
from pathlib import Path

from private_station import VpnAccess, create_app
from server.app import create_app as create_post_office
from src.ownership_model import OwnershipDenied


class PrivateStationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database = Path(temp.name) / "mock.sqlite3"
        self.now = 100
        self.camera_offset = 0
        self.credentials = {"operator": "test-operator-only", "viewer": "test-viewer-only"}
        self.app = create_app(self.database, self.credentials, lambda: self.now,
                              camera_clock=lambda: time.monotonic() + self.camera_offset)
        self.addCleanup(self.app.extensions["camera_registry"].stop_all)
        self.assertIsNotNone(self.app.extensions["camera_registry"].sources["table"].get_frame())
        self.sim = self.app.extensions["lab3_simulation"]
        self.operator = self.app.test_client()
        self.other = self.app.test_client()
        self.viewer = self.app.test_client()

    def auth(self, role):
        return role, self.credentials[role]

    def status(self, client=None, role="operator"):
        return (client or self.operator).get("/api/control", auth=self.auth(role)).json

    def post(self, action, job=None, *, client=None, role="operator", ticket=None, header=True):
        client = client or self.operator
        ticket = ticket if ticket is not None else self.status(client, role)["ticket"]
        return client.post("/api/control/" + action, auth=self.auth(role),
                           json={"job": job, "ticket": ticket},
                           headers={"X-Lab3-Request": "1"} if header else {})

    def recover(self):
        self.sim.console("recover", str(self.sim.model.snapshot().token))

    def reserve(self):
        self.recover()
        return self.post("reserve").json["job"]

    def test_private_page_and_both_synthetic_cameras(self):
        self.assertEqual(self.viewer.get("/").status_code, 401)
        self.assertEqual(self.viewer.get("/stream/table.mjpg").status_code, 401)
        page = self.viewer.get("/", auth=self.auth("viewer"))
        self.assertIn(b"/stream/table.mjpg", page.data)
        self.assertIn(b"/stream/tool.mjpg", page.data)
        self.assertNotIn(b'data-action="start"', page.data)
        for name in ("table", "tool"):
            stream = self.viewer.get(f"/stream/{name}.mjpg", auth=self.auth("viewer"), buffered=False)
            try:
                self.assertEqual(stream.status_code, 200)
                self.assertIn(f"LAB2 MOCK {name.upper()}".encode(), next(iter(stream.response)))
            finally:
                stream.close()
            frame = self.viewer.get(f"/snapshot/{name}.jpg", auth=self.auth("viewer"))
            self.assertEqual(frame.status_code, 200)
            self.assertIn(f"LAB2 MOCK {name.upper()}".encode(), frame.data)
        self.assertEqual(self.post("reserve", role="viewer", ticket="0" * 32).status_code, 403)
        self.assertEqual(self.post("reserve", header=False).status_code, 403)
        self.assertEqual(self.post("uv").status_code, 404)
        self.assertEqual(self.viewer.get("/", headers={"Host": "external.invalid"}).status_code, 400)

    def test_single_owner_local_permit_and_no_replay(self):
        self.assertEqual(self.post("reserve").status_code, 409)
        job = self.reserve()
        self.assertEqual(self.post("reserve", client=self.other).status_code, 409)
        self.assertEqual(self.post("start", job, client=self.other).status_code, 409)
        self.assertEqual(self.post("start", job).status_code, 409)
        self.sim.console("permit", job)
        ticket = self.status()["ticket"]
        self.assertEqual(self.post("start", job, ticket=ticket).status_code, 200)
        self.assertEqual(self.post("start", job, ticket=ticket).status_code, 409)
        self.assertFalse(self.status()["physical_execution_allowed"])
        self.assertEqual(self.post("finish", job).status_code, 200)
        self.assertEqual(self.post("finish", job).status_code, 409)

    def test_stale_ticket_and_local_permit(self):
        job = self.reserve()
        ticket = self.status()["ticket"]
        self.sim.console("permit", job)
        self.now += 5
        self.assertEqual(self.post("start", job, ticket=ticket).json["error"],
                         "expired_or_replayed_command")
        self.assertEqual(self.post("start", job).json["error"], "fresh_local_permit_required")
        self.assertEqual(self.status()["state"], "RESERVED")

    def test_connection_loss_and_restart_require_new_local_recovery(self):
        job = self.reserve()
        self.sim.console("permit", job)
        self.assertEqual(self.post("start", job).status_code, 200)
        self.now += 11
        self.assertEqual(self.post("heartbeat", job).status_code, 409)
        self.assertEqual(self.status()["state"], "UNCERTAIN")
        self.assertEqual(self.post("start", job).status_code, 409)
        self.assertEqual(self.post("reserve").status_code, 409)
        old_ticket = self.status()["ticket"]
        restarted = create_app(self.database, self.credentials, lambda: self.now)
        self.addCleanup(restarted.extensions["camera_registry"].stop_all)
        state = restarted.test_client().get("/api/control", auth=self.auth("operator")).json
        self.assertEqual(state["state"], "UNCERTAIN")
        self.assertIsNone(state["job"])
        self.assertEqual(self.post("start", job, ticket=old_ticket).status_code, 409)

    def post_line(self, job_id, seq=1):
        return json.dumps({"job": "letter", "letter": "B", "session": "mock-atom",
                           "seq": seq, "job_id": job_id})

    def test_postkontor_and_direct_commands_share_one_gate(self):
        direct = self.reserve()
        self.sim.console("permit", direct)
        self.assertEqual(self.post("start", direct).status_code, 200)
        line = self.post_line("letter-1")
        self.assertEqual(self.sim.offer_postkontor(line).reason, "executor_busy")
        self.assertEqual(self.post("finish", direct).status_code, 200)
        job = self.sim.offer_postkontor(line)
        self.assertEqual(job, "postkontor:letter-1")
        self.assertEqual(self.post("reserve").status_code, 409)
        self.assertEqual(self.sim.offer_postkontor(self.post_line("letter-2", 2)).reason, "executor_busy")
        with self.assertRaisesRegex(OwnershipDenied, "fresh_local_permit_required"):
            self.sim.console("dispatch", job)
        self.sim.console("permit", job)
        result = self.sim.console("dispatch", job)
        self.assertEqual(result.as_envelope(), {"post_office_result": {"id": "letter-1", "status": "done"}})
        self.assertEqual(self.sim.offer_postkontor(line).reason, "duplicate_conflict")
        self.assertEqual(self.status()["state"], "FREE")
        for path in ("/postkontor", "/api/postkontor", "/api/control/dispatch"):
            self.assertEqual(self.operator.post(path, auth=self.auth("operator")).status_code, 404)

    def test_stale_table_frame_interrupts_direct_and_drops_pending_post(self):
        job = self.reserve()
        self.sim.console("permit", job)
        self.assertEqual(self.post("start", job).status_code, 200)
        self.camera_offset = 2
        self.assertEqual(self.status()["reason"], "table_camera_lost")
        self.assertEqual(self.post("finish", job).status_code, 409)
        with self.assertRaisesRegex(OwnershipDenied, "table_camera_unavailable"):
            self.recover()
        self.camera_offset = 0
        self.assertEqual(self.status()["state"], "UNCERTAIN")
        self.recover()
        line = self.post_line("stale")
        pending = self.sim.offer_postkontor(line)
        self.sim.console("permit", pending)
        self.camera_offset = 2
        with self.assertRaises(OwnershipDenied):
            self.sim.console("dispatch", pending)
        self.assertIsNone(self.sim.post_line)
        self.camera_offset = 0
        self.recover()
        self.assertEqual(self.sim.offer_postkontor(line).reason, "duplicate_conflict")

    def test_restart_drops_unexpired_postkontor_permission(self):
        self.recover()
        line = self.post_line("before-restart")
        job = self.sim.offer_postkontor(line)
        self.sim.console("permit", job)
        restarted = create_app(self.database, self.credentials, lambda: self.now)
        registry = restarted.extensions["camera_registry"]
        self.addCleanup(registry.stop_all)
        self.assertIsNotNone(registry.sources["table"].get_frame())
        gateway = restarted.extensions["lab3_simulation"]
        self.assertEqual(gateway.status().state.value, "UNCERTAIN")
        with self.assertRaises(OwnershipDenied):
            gateway.console("dispatch", job)
        gateway.console("recover", str(gateway.status().token))
        self.assertEqual(gateway.offer_postkontor(line).reason, "duplicate_conflict")

    def test_vpn_policy_checks_transport_and_peer_before_credentials(self):
        for address in ("0.0.0.0", "127.0.0.1", "203.0.113.10", "::"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                VpnAccess(address, "10.77.31.3")
        policy = VpnAccess("192.168.1.20", "10.77.31.3")
        app = create_app(self.database.with_name("vpn.sqlite"), self.credentials, vpn_access=policy)
        self.addCleanup(app.extensions["camera_registry"].stop_all)
        client = app.test_client()
        base = "https://192.168.1.20:8443"
        peer = {"REMOTE_ADDR": policy.peer}
        self.assertEqual(client.get("/", base_url=base, environ_overrides=peer).status_code, 401)
        accepted = client.get("/", base_url=base, environ_overrides=peer, auth=self.auth("viewer"))
        self.assertEqual(accepted.status_code, 200)
        self.assertIn("Secure;", accepted.headers["Set-Cookie"])
        for url, address in ((base, "192.168.1.1"), (base, "127.0.0.1"),
                             ("http://192.168.1.20:8443", policy.peer),
                             ("https://external.invalid", policy.peer)):
            denied = client.get("/", base_url=url, auth=self.auth("viewer"),
                                environ_overrides={"REMOTE_ADDR": address},
                                headers={"X-Forwarded-For": policy.peer, "X-Forwarded-Proto": "https"})
            self.assertEqual(denied.status_code, 403)
        public = create_post_office({
            "DATABASE_PATH": str(self.database.with_name("postkontor.sqlite")),
            "ATOM_API_KEY": "test-atom-key",
            "USER_PASSWORD": "test-user-only",
        }).test_client()
        for path in ("/api/control", "/stream/table.mjpg", "/stream/tool.mjpg"):
            self.assertEqual(public.get(path, auth=("lab-user", "test-user-only")).status_code, 404)
