"""Tests for MindMesh HUD v2 (Peer Companion, Masking Reticle, Actor Registry)."""

import json
import threading
import unittest
import urllib.error
import urllib.request

from hud_v2.actor_registry import ActorRegistry
from hud_v2.hud_v2_server import create_server
from hud_v2.sse_relay_client import SSERelayClient


class TestHudV2(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = ActorRegistry()
        self.sse = SSERelayClient()
        self.server = create_server("127.0.0.1", 0, self.registry, self.sse)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def _req(self, path: str, method: str = "GET", body=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_manifests_loaded_and_generated_tags_present(self) -> None:
        actors = self.registry.list_actors()
        self.assertIn("kirby", actors)
        self.assertIn("car_fox", actors)
        self.assertIn("mynt_fox", actors)
        self.assertIn("bugdroid_core", actors)
        self.assertIn("bugdroid_worker_swarm", actors)

        snap = self.sse.snapshot()
        self.assertEqual(snap["kirby"]["source"], "[generated]")
        self.assertEqual(snap["bugdroid"]["source"], "[generated]")

    def test_sse_routing_kirby_and_bugdroid(self) -> None:
        self.sse.ingest_event_json(
            json.dumps({"actor": "kirby", "state": "SPIT_STAR", "vitals": {"tailscale_latency_ms": 9.5}})
        )
        self.sse.ingest_event_json(
            json.dumps({"actor": "bugdroid", "state": "ANTENNA_PING", "vitals": {"tpu_litert_load_pct": 42}})
        )
        snap = self.sse.snapshot()
        self.assertEqual(snap["kirby"]["state"], "SPIT_STAR")
        self.assertEqual(snap["kirby"]["source"], "sse:8765")
        self.assertEqual(snap["bugdroid"]["state"], "ANTENNA_PING")
        self.assertEqual(snap["bugdroid"]["vitals"]["tpu_litert_load_pct"], 42)

    def test_post_hud_actor_and_mask_endpoints(self) -> None:
        for actor_id in ("car_fox", "mynt_fox", "bugdroid_core"):
            code, raw = self._req("/hud/actor", method="POST", body={"actor": actor_id})
            self.assertEqual(code, 200)
            self.assertEqual(json.loads(raw)["active_actor"], actor_id)

        code, raw = self._req(
            "/hud/mask",
            method="POST",
            body={"scan_active": True, "redaction_boxes": [{"left": 0.1, "top": 0.1, "right": 0.4, "bottom": 0.2}]},
        )
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(raw)["mask"]["scan_active"])

        code, html = self._req("/hud")
        self.assertEqual(code, 200)
        self.assertIn("MindMesh HUD v2", html)
        self.assertIn("pointer-events: none", html)


if __name__ == "__main__":
    unittest.main()
