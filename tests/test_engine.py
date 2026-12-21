from decimal import Decimal

import pytest

from calc.engine import (
    CalcError,
    DivisionByZeroError,
    InvalidExpressionError,
    calculate,
    evaluate,
    format_number,
)


@pytest.mark.parametrize("expr, expected", [
    ("1+2", "3"),
    ("10-4", "6"),
    ("6*7", "42"),
    ("9/3", "3"),
    ("7/2", "3.5"),
    ("5", "5"),
    ("0", "0"),
])
def test_basic_arithmetic(expr, expected):
    assert calculate(expr) == expected


def test_display_symbols_are_accepted():
    assert calculate("6×7") == "42"
    assert calculate("8÷2") == "4"
    assert calculate("9−4") == "5"


def test_whitespace_is_ignored():
    assert calculate(" 2 + 3 * 4 ") == "14"


@pytest.mark.parametrize("expr, expected", [
    ("2+3*4", "14"),          # precedence
    ("20-6/2", "17"),
    ("2*3+4*5", "26"),
    ("100/4/5", "5"),         # left associative
    ("10-3-2", "5"),
    ("1+2+3+4", "10"),
])
def test_chained_operations_and_precedence(expr, expected):
    assert calculate(expr) == expected


def test_unary_minus():
    assert calculate("-5+2") == "-3"
    assert calculate("3*-2") == "-6"
    assert calculate("−5×2") == "-10"


@pytest.mark.parametrize("expr, expected", [
    ("0.1+0.2", "0.3"),       # exact, unlike floats
    ("1.5*2", "3"),
    ("0.5+0.25", "0.75"),
    (".5+.5", "1"),
    ("3.14*2", "6.28"),
    ("1/3", "0.333333333333"),
    ("2/3", "0.666666666667"),
])
def test_decimals(expr, expected):
    assert calculate(expr) == expected


def test_percentage_of_a_number():
    assert calculate("1250*18%") == "225"
    assert calculate("1250×18%") == "225"
    assert calculate("200*50%") == "100"


def test_standalone_percent():
    assert calculate("50%") == "0.5"
    assert calculate("5%") == "0.05"


def test_percent_add_subtract_is_relative_to_left_operand():
    assert calculate("200+10%") == "220"
    assert calculate("200-10%") == "180"
    assert calculate("1000+15%") == "1150"


def test_percent_division():
    assert calculate("50/50%") == "100"


@pytest.mark.parametrize("expr", ["1/0", "5÷0", "0/0", "4/0.0", "1/0-0"])
def test_division_by_zero(expr):
    with pytest.raises(DivisionByZeroError) as info:
        evaluate(expr)
    assert str(info.value) == "Cannot divide by zero"


def test_division_by_zero_percent():
    with pytest.raises(DivisionByZeroError):
        evaluate("5/0%")


@pytest.mark.parametrize("expr", ["", "   ", "+", "*5", "5**2", "5+", "1..2", "abc", "2(3)", "%", "5%%%x"])
def test_invalid_expressions_raise_calcerror(expr):
    with pytest.raises(CalcError):
        evaluate(expr)


def test_no_code_execution():
    # The evaluator is a tokenizer/parser, never eval().
    with pytest.raises(InvalidExpressionError):
        evaluate("__import__('os').system('true')")


def test_evaluate_returns_decimal():
    assert evaluate("1250*18%") == Decimal("225")


@pytest.mark.parametrize("value, expected", [
    (Decimal("225.00"), "225"),
    (Decimal("100"), "100"),
    (Decimal("1E+2"), "100"),
    (Decimal("-0"), "0"),
    (Decimal("0.10"), "0.1"),
    (Decimal("1") / Decimal("3"), "0.333333333333"),
    (Decimal("123456789012345"), "123456789012000"),  # 12 significant digits
    (Decimal("-2.50"), "-2.5"),
])
def test_format_number(value, expected):
    assert format_number(value) == expected


def test_huge_result_does_not_crash():
    result = calculate("9" * 15 + "*" + "9" * 15)
    assert result.isdigit()
