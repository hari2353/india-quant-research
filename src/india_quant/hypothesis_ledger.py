"""Append-only ledger of tested ideas.

The self-improving loop must never pay twice for the same failed hypothesis.
This module is storage only: it records an idea's verdict and lets the caller
ask whether the idea has already been tested. Nothing here trades or promotes.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

_VALID = {"accepted", "rejected"}


def hypothesis_hash(idea: str) -> str:
    """Return a stable id for an idea regardless of case or extra whitespace."""
    normalized = " ".join(idea.strip().lower().split())
    if not normalized:
        raise ValueError("idea must be non-empty")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class HypothesisLedger:
    """JSONL ledger keyed by idea hash; writing the same idea twice is a no-op."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def _entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        entries = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            entries.append(entry)
        return entries

    def record(self, idea: str, *, verdict: str, reason: str, rule: str | None = None) -> dict:
        if verdict not in _VALID:
            raise ValueError(f"verdict must be one of {sorted(_VALID)}")
        idea_hash = hypothesis_hash(idea)
        for entry in self._entries():
            if entry["hash"] == idea_hash:
                return entry
        entry = {
            "hash": idea_hash,
            "idea": " ".join(idea.split()),
            "verdict": verdict,
            "reason": reason,
            "rule": rule,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def can_test(self, idea: str) -> bool:
        """False once an idea has a recorded verdict, in either direction."""
        target = hypothesis_hash(idea)
        return all(entry["hash"] != target for entry in self._entries())

    def rejections(self) -> list[dict]:
        return [entry for entry in self._entries() if entry["verdict"] == "rejected"]
