"""JSON history storage. Pure Python: no GTK / LibAdwaita imports.

The file is a JSON array of ``{"expression", "result", "timestamp"}`` objects,
oldest first, capped at ``max_entries``. Loading never raises: a missing file
yields an empty history, and a corrupt file is moved aside to
``history.json.corrupt`` (so it is not silently overwritten) and ignored.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_MAX_ENTRIES = 100


def default_history_path() -> Path:
    """``$XDG_DATA_HOME/calc-hypr/history.json`` (default ``~/.local/share``)."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "calc-hypr" / "history.json"


def _clean(raw: object) -> dict[str, str] | None:
    if not isinstance(raw, dict):
        return None
    expression, result = raw.get("expression"), raw.get("result")
    if not isinstance(expression, str) or not isinstance(result, str):
        return None
    timestamp = raw.get("timestamp")
    return {
        "expression": expression,
        "result": result,
        "timestamp": timestamp if isinstance(timestamp, str) else "",
    }


class HistoryStore:
    def __init__(self, path: str | os.PathLike | None = None,
                 max_entries: int = DEFAULT_MAX_ENTRIES) -> None:
        self.path = Path(path) if path is not None else default_history_path()
        self.max_entries = max_entries
        self._entries: list[dict[str, str]] = []
        self.load()

    @property
    def entries(self) -> list[dict[str, str]]:
        """A copy of the entries, oldest first."""
        return [dict(entry) for entry in self._entries]

    def __len__(self) -> int:
        return len(self._entries)

    def load(self) -> None:
        self._entries = []
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        except (OSError, UnicodeDecodeError):
            self._quarantine()
            return
        try:
            data = json.loads(text)
        except ValueError:
            self._quarantine()
            return
        if not isinstance(data, list):
            self._quarantine()
            return
        cleaned = [entry for entry in map(_clean, data) if entry is not None]
        self._entries = cleaned[-self.max_entries:]

    def add(self, expression: str, result: str) -> None:
        self._entries.append({
            "expression": expression,
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        del self._entries[:-self.max_entries]
        self.save()

    def clear(self) -> None:
        self._entries = []
        self.save()

    def save(self) -> bool:
        """Atomically write the file. Returns False (never raises) on I/O errors."""
        tmp_name = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self._entries, handle, ensure_ascii=False, indent=2)
            os.replace(tmp_name, self.path)
            return True
        except OSError:
            if tmp_name:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            return False

    def _quarantine(self) -> None:
        """Move an unreadable history file aside so it isn't overwritten."""
        try:
            os.replace(self.path, self.path.with_name(self.path.name + ".corrupt"))
        except OSError:
            pass
