"""User settings storage. Pure Python: no GTK / LibAdwaita imports.

Stored as JSON at ``$XDG_DATA_HOME/calc-hypr/settings.json``. Currently one
key: ``theme`` = ``"system"`` (follow the desktop, the default), ``"light"``
or ``"dark"``. Loading never raises; unreadable or invalid data falls back to
the defaults.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

THEMES = ("system", "light", "dark")
DEFAULT_THEME = "system"


def default_settings_path() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "calc-hypr" / "settings.json"


class Settings:
    def __init__(self, path: str | os.PathLike | None = None) -> None:
        self.path = Path(path) if path is not None else default_settings_path()
        self._theme = DEFAULT_THEME
        self.load()

    @property
    def theme(self) -> str:
        return self._theme

    @theme.setter
    def theme(self, value: str) -> None:
        if value not in THEMES:
            raise ValueError(f"Unknown theme: {value!r}")
        self._theme = value

    def load(self) -> None:
        self._theme = DEFAULT_THEME
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            return
        if isinstance(data, dict) and data.get("theme") in THEMES:
            self._theme = data["theme"]

    def save(self) -> bool:
        """Atomically write the file. Returns False (never raises) on I/O errors."""
        tmp_name = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({"theme": self._theme}, handle, indent=2)
            os.replace(tmp_name, self.path)
            return True
        except OSError:
            if tmp_name:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            return False
