# history.py
from __future__ import annotations

import builtins
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Dict, List

MAX_ENTRIES = 100
HISTORY_PATH = Path.home() / ".local" / "share" / "calc-hypr" / "history.json"


def _load() -> List[Dict]:
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, builtins.list):
        return []
    return [
        e for e in data
        if isinstance(e, dict) and "expr" in e and "result" in e
    ][-MAX_ENTRIES:]


def _save(entries: List[Dict]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=HISTORY_PATH.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(entries[-MAX_ENTRIES:], f, ensure_ascii=False, indent=2)
        os.replace(tmp, HISTORY_PATH)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def add(expr: str, result: str) -> None:
    """Append an entry; oldest entries are dropped beyond 100."""
    entries = _load()
    entries.append({"expr": expr, "result": result, "ts": int(time.time())})
    _save(entries)


def list() -> List[Dict]:  # noqa: A001 - name required by spec
    """Return entries, newest first."""
    return _load()[::-1]


def clear() -> None:
    """Delete all history."""
    _save([])
