import pytest

from calc.engine import Calculator
from calc.keymap import token_for_key


@pytest.mark.parametrize("name, char, token", [
    ("1", "1", "1"),
    ("KP_7", "7", "7"),
    ("plus", "+", "+"),
    ("minus", "-", "-"),
    ("asterisk", "*", "*"),
    ("x", "x", "*"),
    ("slash", "/", "/"),
    ("period", ".", "."),
    ("comma", ",", "."),
    ("percent", "%", "%"),
    ("equal", "=", "="),
    ("Return", "\r", "="),
    ("KP_Enter", "\r", "="),
    ("BackSpace", "\x08", "backspace"),
    ("Escape", "\x1b", "clear"),
    ("KP_Add", "+", "+"),
    ("KP_Subtract", "-", "-"),
    ("KP_Multiply", "*", "*"),
    ("KP_Divide", "/", "/"),
    ("KP_Decimal", ".", "."),
])
def test_mapped_keys(name, char, token):
    assert token_for_key(name, char) == token


@pytest.mark.parametrize("name, char", [("a", "a"), ("F1", ""), ("Tab", "\t"), (None, "")])
def test_unmapped_keys(name, char):
    assert token_for_key(name, char) is None


def test_every_mapped_token_is_accepted_by_calculator():
    tokens = {token_for_key(n, c) for n, c in [
        ("1", "1"), ("plus", "+"), ("minus", "-"), ("asterisk", "*"), ("slash", "/"),
        ("period", "."), ("percent", "%"), ("Return", "\r"), ("BackSpace", ""), ("Escape", ""),
    ]}
    calc = Calculator()
    for token in tokens:
        calc.press(token)  # must not raise ValueError
