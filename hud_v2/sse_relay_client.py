"""SSE Relay Hub (:8765) client & telemetry router for MindMesh HUD v2.

Subscribes to the SSE relay hub on port 8765 and routes:
- Node-B / mesh orchestration vitals -> `kirby`
- Node-A Android-native telemetry (Termux/AVF VM, ADB/scrcpy, battery/thermal, TPU load) -> `bugdroid`

Any mock telemetry bindings not yet wired to live SSE events are explicitly tagged `[generated]`.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ActorTelemetry:
    actor_id: str
    state: str
    vitals: Dict[str, Any] = field(default_factory=dict)
    last_updated: float = field(default_factory=time.time)
    source: str = "[generated]"


class SSERelayClient:
    """Non-blocking SSE subscriber for `:8765` with `[generated]` fallback telemetry."""

    def __init__(self, hub_url: str = "http://127.0.0.1:8765/events") -> None:
        self.hub_url = hub_url
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.connected = False

        self.kirby = ActorTelemetry(
            actor_id="kirby",
            state="IDLE",
            vitals={
                "node": "Node-B (Win11) [generated]",
                "mesh_status": "ONLINE [generated]",
                "tailscale_latency_ms": 14.2,
                "cpu_thermal_c": 52.0,
                "tag": "[generated]",
            },
            source="[generated]",
        )
        self.bugdroid = ActorTelemetry(
            actor_id="bugdroid_core",
            state="IDLE",
            vitals={
                "node": "Node-A (Pixel 9 Pro XL) [generated]",
                "avf_debian_vm": "RUNNING [generated]",
                "termux_sshd": "ACTIVE :8022 [generated]",
                "adb_scrcpy_bridge": "CONNECTED [generated]",
                "battery_thermal_c": 34.8,
                "tpu_litert_load_pct": 18,
                "tag": "[generated]",
            },
            source="[generated]",
        )
        self.swarm_workers: List[Dict[str, Any]] = [
            {"id": "worker-subagent-1", "role": "research", "state": "SWARM_IDLE", "tag": "[generated]"},
            {"id": "worker-peer-node-a", "role": "tailscale_peer", "state": "SWARM_SYNC", "tag": "[generated]"},
            {"id": "worker-peer-node-b", "role": "tailscale_peer", "state": "SWARM_IDLE", "tag": "[generated]"},
        ]

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="hud-v2-sse")
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    def _run_loop(self) -> None:
        while self._running:
            try:
                req = urllib.request.Request(self.hub_url, headers={"Accept": "text/event-stream"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    self.connected = True
                    for raw_line in resp:
                        if not self._running:
                            break
                        line = raw_line.decode("utf-8", errors="replace").strip()
                        if line.startswith("data:"):
                            payload = line[5:].strip()
                            self.ingest_event_json(payload)
            except (urllib.error.URLError, TimeoutError, OSError):
                self.connected = False
                time.sleep(2.0)

    def ingest_event_json(self, raw_json: str) -> None:
        """Parse an incoming SSE JSON payload and route to kirby or bugdroid."""
        try:
            event = json.loads(raw_json)
        except json.JSONDecodeError:
            return
        if not isinstance(event, dict):
            return

        target = event.get("actor") or event.get("target") or ""
        node = event.get("node", "")
        with self._lock:
            if target == "kirby" or node == "Node-B":
                self.kirby.state = event.get("state", self.kirby.state)
                if isinstance(event.get("vitals"), dict):
                    self.kirby.vitals.update(event["vitals"])
                self.kirby.last_updated = time.time()
                self.kirby.source = "sse:8765"
            elif target in ("bugdroid", "bugdroid_core") or node == "Node-A":
                self.bugdroid.state = event.get("state", self.bugdroid.state)
                if isinstance(event.get("vitals"), dict):
                    self.bugdroid.vitals.update(event["vitals"])
                self.bugdroid.last_updated = time.time()
                self.bugdroid.source = "sse:8765"
            elif target == "swarm" and isinstance(event.get("workers"), list):
                self.swarm_workers = event["workers"]

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "sse_connected": self.connected,
                "hub_url": self.hub_url,
                "kirby": {
                    "actor_id": self.kirby.actor_id,
                    "state": self.kirby.state,
                    "vitals": dict(self.kirby.vitals),
                    "source": self.kirby.source,
                    "last_updated": self.kirby.last_updated,
                },
                "bugdroid": {
                    "actor_id": self.bugdroid.actor_id,
                    "state": self.bugdroid.state,
                    "vitals": dict(self.bugdroid.vitals),
                    "source": self.bugdroid.source,
                    "last_updated": self.bugdroid.last_updated,
                },
                "swarm_workers": list(self.swarm_workers),
            }
