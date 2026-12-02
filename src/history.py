"""Persistent topic and publish history to prevent duplicate videos."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _token_set(text: str) -> set[str]:
    stop = {"the", "a", "an", "to", "of", "in", "for", "and", "on", "is", "are", "with", "how", "why"}
    return {t for t in _normalize(text).split() if len(t) > 2 and t not in stop}


class PublishHistory:
    def __init__(self, history_path: Path) -> None:
        self.path = history_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps({"published": []}, indent=2), encoding="utf-8")

    def load(self) -> list[dict[str, Any]]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return data.get("published", [])

    def is_recent_duplicate(self, title: str, lookback_days: int = 45) -> bool:
        cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)
        cand_tokens = _token_set(title)
        if not cand_tokens:
            return False

        for entry in self.load():
            ts = entry.get("timestamp_utc")
            if ts:
                try:
                    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    if dt < cutoff:
                        continue
                except ValueError:
                    pass
            prev_tokens = _token_set(
                f"{entry.get('source_topic', '')} {entry.get('video_title', '')}"
            )
            if not prev_tokens:
                continue
            overlap = len(cand_tokens & prev_tokens) / max(1, min(len(cand_tokens), len(prev_tokens)))
            if overlap >= 0.55:
                return True
        return False

    def recent_topics(self, limit: int = 15) -> list[str]:
        items = self.load()
        return [x.get("video_title") or x.get("source_topic", "") for x in items[-limit:]]

    def record(self, entry: dict[str, Any]) -> None:
        items = self.load()
        entry.setdefault("timestamp_utc", datetime.now(timezone.utc).isoformat())
        items.append(entry)
        self.path.write_text(json.dumps({"published": items}, indent=2), encoding="utf-8")
