# engine.py
from __future__ import annotations

from decimal import Decimal, InvalidOperation, DivisionByZero, getcontext
from typing import List, Optional, Tuple, Union

getcontext().prec = 28

MAX_LEN = 200
MAX_DEPTH = 50
_OPS = set("+-*/%()")
_ALIASES = {"×": "*", "x": "*", "X": "*", "÷": "/", "−": "-", ",": "."}


class CalcError(Exception):
    pass


# ---------- tokenizer ----------
def _tokenize(src: str) -> List[Tuple[str, str]]:
    tokens: List[Tuple[str, str]] = []
    i, n = 0, len(src)
    while i < n:
        ch = _ALIASES.get(src[i], src[i])
        if ch.isspace():
            i += 1
        elif ch.isdigit() or ch == ".":
            j, dots = i, 0
            while j < n and (src[j].isdigit() or src[j] in ".,"):
                if src[j] in ".,":
                    dots += 1
                j += 1
            text = src[i:j].replace(",", ".")
            if dots > 1 or text == ".":
                raise CalcError("Error: invalid number")
            tokens.append(("NUM", text))
            i = j
        elif ch in _OPS:
            tokens.append(("OP", ch))
            i += 1
        else:
            raise CalcError(f"Error: invalid character '{src[i]}'")
    return tokens


# ---------- parser / evaluator ----------
class _Parser:
    def __init__(self, tokens: List[Tuple[str, str]]):
        self.t = tokens
        self.i = 0
        self.depth = 0

    def peek(self, off: int = 0) -> Optional[Tuple[str, str]]:
        k = self.i + off
        return self.t[k] if k < len(self.t) else None

    def is_op(self, tok, *ops) -> bool:
        return tok is not None and tok[0] == "OP" and tok[1] in ops

    def starts_operand(self, tok) -> bool:
        return tok is not None and (tok[0] == "NUM" or self.is_op(tok, "("))

    def parse(self) -> Decimal:
        if not self.t:
            raise CalcError("Error: empty expression")
        val, _ = self.expr()
        if self.peek() is not None:
            raise CalcError("Error: unexpected token")
        return val

    # expr := term (('+'|'-') term)*   ; "a + b%" means a + a*b/100
    def expr(self) -> Tuple[Decimal, bool]:
        left, pct = self.term()
        while self.is_op(self.peek(), "+", "-"):
            op = self.peek()[1]
            self.i += 1
            right, right_pct = self.term()
            if right_pct:
                right = left * right
            left = left + right if op == "+" else left - right
            pct = False
        return left, pct

    # term := unary (('*'|'/'|'%') unary)*   ; '%' here is modulo
    def term(self) -> Tuple[Decimal, bool]:
        left, pct = self.unary()
        while self.is_op(self.peek(), "*", "/", "%"):
            op = self.peek()[1]
            self.i += 1
            right, _ = self.unary()
            try:
                if op == "*":
                    left = left * right
                elif op == "/":
                    left = left / right
                else:
                    left = left % right
            except (DivisionByZero, InvalidOperation):
                raise CalcError("Error: division by zero")
            pct = False
        return left, pct

    def unary(self) -> Tuple[Decimal, bool]:
        if self.is_op(self.peek(), "+", "-"):
            sign = self.peek()[1]
            self.i += 1
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise CalcError("Error: expression too deep")
            val, pct = self.unary()
            self.depth -= 1
            return (-val if sign == "-" else val), pct
        return self.postfix()

    # postfix := primary ('%')*   ; '%' is percent unless an operand follows
    def postfix(self) -> Tuple[Decimal, bool]:
        val = self.primary()
        pct = False
        while self.is_op(self.peek(), "%") and not self.starts_operand(self.peek(1)):
            self.i += 1
            val = val / Decimal(100)
            pct = True
        return val, pct

    def primary(self) -> Decimal:
        tok = self.peek()
        if tok is None:
            raise CalcError("Error: incomplete expression")
        if tok[0] == "NUM":
            self.i += 1
            try:
                return Decimal(tok[1])
            except InvalidOperation:
                raise CalcError("Error: invalid number")
        if self.is_op(tok, "("):
            self.i += 1
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise CalcError("Error: expression too deep")
            val, _ = self.expr()
            if not self.is_op(self.peek(), ")"):
                raise CalcError("Error: missing ')'")
            self.i += 1
            self.depth -= 1
            return val
        raise CalcError("Error: unexpected token")


def _format(d: Decimal) -> str:
    if d.is_nan() or d.is_infinite():
        raise CalcError("Error: invalid result")
    d = d.quantize(Decimal("1e-12")) if d.adjusted() > -12 else Decimal(0)
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------- public API ----------
def evaluate(expr: str) -> Union[Tuple[str, str], str]:
    """Return (expr, result_str) on success, or an 'Error: ...' string."""
    expr = (expr or "").strip()
    if len(expr) > MAX_LEN:
        return "Error: expression too long"
    try:
        value = _Parser(_tokenize(expr)).parse()
        return expr, _format(value)
    except CalcError as e:
        return str(e)
    except Exception:
        return "Error: invalid expression"


def clear() -> str:
    """AC: reset the display expression."""
    return ""


def backspace(expr: str) -> str:
    """Remove the last character."""
    return expr[:-1]


def press(expr: str, key: str) -> Union[str, Tuple[str, str]]:
    """Handle a key. Returns the new expression, or evaluate()'s result for '='."""
    if key == "AC":
        return clear()
    if key in ("BACKSPACE", "⌫"):
        return backspace(expr)
    if key == "=":
        return evaluate(expr)
    if len(expr) >= MAX_LEN:
        return expr
    return expr + key


if __name__ == "__main__":
    for e in ["1250*18%", "10%3", "200+10%", "0.1+0.2", "5/0", "2*(3+4)", "abc"]:
        print(e, "->", evaluate(e))
