"""Structured trace logging."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class TraceLogger:
    def __init__(self, logs_dir: Path, session_id: str):
        self.logs_dir = logs_dir
        self.session_id = session_id
        self.started_at = datetime.now(timezone.utc)
        self.steps: list[dict[str, Any]] = []

    def log_step(self, step: dict[str, Any]) -> None:
        self.steps.append(step)

    @property
    def trace_path(self) -> Path:
        ts = self.started_at.strftime("%Y%m%d_%H%M%S")
        return self.logs_dir / f"trace_{ts}_{self.session_id}.json"

    def save(self) -> Path:
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "session_id": self.session_id,
            "started_at": self.started_at.isoformat(),
            "steps": self.steps,
        }
        self.trace_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return self.trace_path
