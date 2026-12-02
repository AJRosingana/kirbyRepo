"""Swappable Actor & Swarm Registry for MindMesh HUD v2."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_MANIFEST_DIR = Path(__file__).resolve().parent / "manifests"


class ActorRegistry:
    """Loads plug-and-play actor manifests and manages runtime actor & mask state."""

    def __init__(self, manifest_dir: Optional[Path] = None) -> None:
        self.manifest_dir = Path(manifest_dir) if manifest_dir else DEFAULT_MANIFEST_DIR
        self._lock = threading.Lock()
        self.manifests: Dict[str, Dict[str, Any]] = {}
        self.reload_manifests()

        env_actor = os.environ.get("HUD_ACTOR", "kirby")
        self.active_actor: str = env_actor if env_actor in self.manifests else "kirby"

        self.mask_state: Dict[str, Any] = {
            "scan_active": False,
            "scan_mode": "uiautomator/OCR",
            "redaction_boxes": [],
        }

    def reload_manifests(self) -> None:
        loaded: Dict[str, Dict[str, Any]] = {}
        if self.manifest_dir.is_dir():
            for path in sorted(self.manifest_dir.glob("*.json")):
                with path.open("r", encoding="utf-8") as fh:
                    data = json.load(fh)
                actor_id = data.get("id")
                if actor_id:
                    loaded[actor_id] = data
        with self._lock:
            self.manifests = loaded

    def list_actors(self) -> List[str]:
        with self._lock:
            return list(self.manifests.keys())

    def get_active_actor(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "active_actor": self.active_actor,
                "manifest": self.manifests.get(self.active_actor, {}),
                "available_actors": list(self.manifests.keys()),
            }

    def set_active_actor(self, actor_id: str) -> Dict[str, Any]:
        with self._lock:
            if actor_id not in self.manifests:
                raise KeyError(f"Unknown actor: {actor_id}")
            self.active_actor = actor_id
            return {
                "status": "ok",
                "active_actor": self.active_actor,
                "manifest": self.manifests[actor_id],
            }

    def set_mask_state(
        self,
        scan_active: Optional[bool] = None,
        scan_mode: Optional[str] = None,
        redaction_boxes: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if scan_active is not None:
                self.mask_state["scan_active"] = bool(scan_active)
            if scan_mode is not None:
                self.mask_state["scan_mode"] = str(scan_mode)
            if redaction_boxes is not None:
                self.mask_state["redaction_boxes"] = list(redaction_boxes)
            return dict(self.mask_state)

    def get_mask_state(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self.mask_state)
