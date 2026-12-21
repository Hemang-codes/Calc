"""Calculation engine. Pure Python: no GTK / LibAdwaita imports.

Two layers:

* ``evaluate`` / ``calculate``: a safe recursive-descent expression evaluator
  (no ``eval``) working on ``Decimal`` so ``0.1 + 0.2`` is exactly ``0.3``.
* ``Calculator``: the keypad state machine the UI drives with ``press()``.

Percent semantics (like a pocket calculator):

* ``1250 * 18%``  -> 225    (the percent is just value / 100)
* ``200 + 10%``   -> 220    (percent of the left operand when added/subtracted)
* ``200 - 10%``   -> 180
* ``50%``         -> 0.5
"""

from __future__ import annotations

import re
from decimal import (
    ROUND_HALF_UP,
    Context,
    Decimal,
    DecimalException,
    localcontext,
)

DIV_ZERO_MESSAGE = "Cannot divide by zero"

# Accepted operator spellings -> the symbol shown in the expression.
OPERATOR_SYMBOLS = {
    "+": "+",
    "-": "−",
    "−": "−",
    "*": "×",
    "×": "×",
    "/": "÷",
    "÷": "÷",
}
_DISPLAY_OPERATORS = "+−×÷"
_TO_ASCII = {"−": "-", "×": "*", "÷": "/"}

MAX_NUMBER_DIGITS = 15
MAX_EXPRESSION_LENGTH = 80
_RESULT_PRECISION = 12


class CalcError(Exception):
    """Base class for evaluation errors; ``str(err)`` is user-presentable."""


class DivisionByZeroError(CalcError):
    def __init__(self) -> None:
        super().__init__(DIV_ZERO_MESSAGE)


class InvalidExpressionError(CalcError):
    def __init__(self, message: str = "Invalid expression") -> None:
        super().__init__(message)


# --------------------------------------------------------------------------
# Evaluator
# --------------------------------------------------------------------------

_TOKEN_RE = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|(.))")


def _tokenize(expression: str) -> list[tuple[str, object]]:
    tokens: list[tuple[str, object]] = []
    pos = 0
    text = expression.strip()
    while pos < len(text):
        match = _TOKEN_RE.match(text, pos)
        if match is None:  # only trailing whitespace left
            break
        number, other = match.groups()
        if number is not None:
            tokens.append(("num", Decimal(number)))
        else:
            ch = _TO_ASCII.get(other, other)
            if ch not in "+-*/%":
                raise InvalidExpressionError(f"Unexpected {other!r}")
            tokens.append(("op", ch))
        pos = match.end()
    return tokens


class _Parser:
    """expr    := term (('+'|'-') term)*
    term    := unary (('*'|'/') unary)*
    unary   := ('-'|'+') unary | postfix
    postfix := NUMBER '%'*

    Every rule returns ``(value, is_percent)``; ``is_percent`` lets ``+``/``-``
    treat a percent right operand as a percentage of the left operand.
    """

    def __init__(self, tokens: list[tuple[str, object]]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _peek_op(self) -> str | None:
        if self.pos < len(self.tokens):
            kind, value = self.tokens[self.pos]
            if kind == "op":
                return str(value)
        return None

    def parse(self) -> Decimal:
        if not self.tokens:
            raise InvalidExpressionError("Empty expression")
        value, _ = self._expr()
        if self.pos != len(self.tokens):
            raise InvalidExpressionError()
        return value

    def _expr(self) -> tuple[Decimal, bool]:
        value, is_pct = self._term()
        while self._peek_op() in ("+", "-"):
            op = self._peek_op()
            self.pos += 1
            right, right_pct = self._term()
            if right_pct:
                right = value * right
            value = value + right if op == "+" else value - right
            is_pct = False
        return value, is_pct

    def _term(self) -> tuple[Decimal, bool]:
        value, is_pct = self._unary()
        while self._peek_op() in ("*", "/"):
            op = self._peek_op()
            self.pos += 1
            right, _ = self._unary()
            if op == "*":
                value = value * right
            else:
                if right == 0:
                    raise DivisionByZeroError()
                value = value / right
            is_pct = False
        return value, is_pct

    def _unary(self) -> tuple[Decimal, bool]:
        op = self._peek_op()
        if op in ("-", "+"):
            self.pos += 1
            value, is_pct = self._unary()
            return (-value if op == "-" else value), is_pct
        return self._postfix()

    def _postfix(self) -> tuple[Decimal, bool]:
        if self.pos >= len(self.tokens):
            raise InvalidExpressionError()
        kind, value = self.tokens[self.pos]
        if kind != "num":
            raise InvalidExpressionError()
        self.pos += 1
        result = value  # type: ignore[assignment]
        is_pct = False
        while self._peek_op() == "%":
            self.pos += 1
            result = result / Decimal(100)
            is_pct = True
        return result, is_pct


def evaluate(expression: str) -> Decimal:
    """Evaluate ``expression`` and return an exact ``Decimal``.

    Raises ``DivisionByZeroError`` or ``InvalidExpressionError`` (both
    ``CalcError``). Accepts ASCII (``* / -``) and display (``× ÷ −``) operators.
    """
    try:
        with localcontext() as ctx:
            ctx.prec = 40
            return _Parser(_tokenize(expression)).parse()
    except DecimalException as exc:  # overflow and friends
        raise InvalidExpressionError("Result out of range") from exc


def format_number(value: Decimal) -> str:
    """Round to 12 significant digits and print without exponent/trailing zeros."""
    try:
        rounded = Context(prec=_RESULT_PRECISION, rounding=ROUND_HALF_UP).create_decimal(value)
        text = format(rounded.normalize(), "f")
    except DecimalException as exc:
        raise InvalidExpressionError("Result out of range") from exc
    return "0" if text in ("-0", "") else text


def calculate(expression: str) -> str:
    """Evaluate and format in one step."""
    return format_number(evaluate(expression))


# --------------------------------------------------------------------------
# Keypad state machine
# --------------------------------------------------------------------------

_TRAILING_NUMBER_RE = re.compile(r"[0-9.]+$")


class Calculator:
    """Keypad-driven calculator state. Drive it with :meth:`press`.

    Tokens understood by ``press``: ``0``-``9``, ``.``, ``+ - * / × ÷ −``,
    ``%``, ``=``, ``backspace`` and ``clear``.
    """

    def __init__(self) -> None:
        self.reset()

    # -- state -------------------------------------------------------------
    def reset(self) -> None:
        self._expr = ""
        self._error: str | None = None
        self._just_evaluated = False
        self.previous = ""

    @property
    def expression(self) -> str:
        return self._expr

    @property
    def error(self) -> str | None:
        return self._error

    @property
    def display(self) -> str:
        """The text for the main display line."""
        return self._error or self._expr or "0"

    # -- helpers -----------------------------------------------------------
    def _begin(self) -> None:
        """Any input after an error starts fresh."""
        if self._error:
            self.reset()

    def _start_new_if_evaluated(self) -> None:
        if self._just_evaluated:
            self._expr = ""
            self.previous = ""
            self._just_evaluated = False

    def _current_number(self) -> str:
        match = _TRAILING_NUMBER_RE.search(self._expr)
        return match.group(0) if match else ""

    def _last(self) -> str:
        return self._expr[-1:] if self._expr else ""

    # -- inputs ------------------------------------------------------------
    def input_digit(self, digit: str) -> None:
        self._begin()
        self._start_new_if_evaluated()
        if self._last() == "%" or len(self._expr) >= MAX_EXPRESSION_LENGTH:
            return
        current = self._current_number()
        if current == "0":
            self._expr = self._expr[:-1] + digit
        elif len(current.replace(".", "")) < MAX_NUMBER_DIGITS:
            self._expr += digit

    def input_dot(self) -> None:
        self._begin()
        self._start_new_if_evaluated()
        if self._last() == "%" or len(self._expr) >= MAX_EXPRESSION_LENGTH:
            return
        current = self._current_number()
        if "." in current:
            return
        self._expr += "." if current else "0."

    def input_operator(self, op: str) -> None:
        self._begin()
        symbol = OPERATOR_SYMBOLS[op]
        if self._just_evaluated:  # keep chaining from the result
            self._just_evaluated = False
            self.previous = ""
        if not self._expr:
            if symbol == "−":  # leading minus = negative number
                self._expr = "−"
            return
        if self._expr == "−":
            return
        self._expr = self._expr.rstrip(".")
        if self._last() in _DISPLAY_OPERATORS:
            self._expr = self._expr[:-1] + symbol
        elif len(self._expr) < MAX_EXPRESSION_LENGTH:
            self._expr += symbol

    def input_percent(self) -> None:
        self._begin()
        if self._just_evaluated:
            self._just_evaluated = False
            self.previous = ""
        if self._last().isdigit() and len(self._expr) < MAX_EXPRESSION_LENGTH:
            self._expr += "%"

    def backspace(self) -> None:
        if self._error:
            self.reset()
            return
        if self._just_evaluated:
            self._just_evaluated = False
            self.previous = ""
        self._expr = self._expr[:-1]

    def clear(self) -> None:
        self.reset()

    def equals(self) -> dict[str, str] | None:
        """Evaluate. Returns ``{"expression", "result"}`` on success, else None."""
        if self._error:
            self.reset()
            return None
        if self._just_evaluated or not self._expr:
            return None
        body = self._expr.rstrip(_DISPLAY_OPERATORS + ".")
        if not body or body == "−":
            return None
        try:
            result = calculate(body)
        except CalcError as exc:
            self._error = str(exc)
            self.previous = f"{body} ="
            return None
        self.previous = f"{body} ="
        self._expr = result.replace("-", "−")
        self._just_evaluated = True
        return {"expression": body, "result": result}

    def load(self, text: str) -> None:
        """Replace the expression with ``text`` (e.g. a history result)."""
        self.reset()
        self._expr = text.replace("-", "−")
        self._just_evaluated = bool(self._expr)

    # -- single entry point for UI / keyboard -------------------------------
    def press(self, key: str) -> dict[str, str] | None:
        """Handle one keypad token. Returns a history entry after a good ``=``."""
        if len(key) == 1 and key in "0123456789":
            self.input_digit(key)
        elif key in (".", ","):
            self.input_dot()
        elif key in OPERATOR_SYMBOLS:
            self.input_operator(key)
        elif key == "%":
            self.input_percent()
        elif key in ("=", "enter"):
            return self.equals()
        elif key == "backspace":
            self.backspace()
        elif key in ("clear", "ac"):
            self.clear()
        else:
            raise ValueError(f"Unknown key: {key!r}")
        return None
