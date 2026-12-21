"""Keyboard -> keypad-token mapping. Pure Python: no GTK imports.

``token_for_key`` takes the GDK key *name* and the typed character so the UI
only has to forward ``Gdk.keyval_name(keyval)`` and ``chr(keyval_to_unicode)``.
"""

from __future__ import annotations

_NAMED = {
    "Return": "=",
    "KP_Enter": "=",
    "BackSpace": "backspace",
    "Escape": "clear",
    "KP_Add": "+",
    "KP_Subtract": "-",
    "KP_Multiply": "*",
    "KP_Divide": "/",
    "KP_Decimal": ".",
}

_CHARS = {
    **{d: d for d in "0123456789"},
    "+": "+",
    "-": "-",
    "*": "*",
    "x": "*",
    "X": "*",
    "/": "/",
    ".": ".",
    ",": ".",
    "%": "%",
    "=": "=",
}


def token_for_key(name: str | None, char: str = "") -> str | None:
    """Return the ``Calculator.press`` token for a key, or None if unmapped."""
    if name in _NAMED:
        return _NAMED[name]
    return _CHARS.get(char)
