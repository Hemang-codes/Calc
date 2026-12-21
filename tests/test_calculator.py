import pytest

from calc.engine import MAX_NUMBER_DIGITS, Calculator


def press(calc: Calculator, keys: str):
    """Press a sequence of single-character keys; returns the last result."""
    out = None
    for key in keys:
        out = calc.press(key)
    return out


@pytest.fixture
def calc():
    return Calculator()


def test_starts_empty(calc):
    assert calc.expression == ""
    assert calc.display == "0"
    assert calc.error is None


def test_simple_sum_returns_history_entry(calc):
    entry = press(calc, "12+30=")
    assert entry == {"expression": "12+30", "result": "42"}
    assert calc.display == "42"
    assert calc.previous == "12+30 ="


def test_percentage_example(calc):
    entry = press(calc, "1250*18%=")
    assert entry["result"] == "225"
    assert calc.display == "225"
    assert entry["expression"] == "1250×18%"


def test_chained_operations_continue_from_result(calc):
    press(calc, "2+3=")
    entry = press(calc, "*4=")
    assert entry == {"expression": "5×4", "result": "20"}


def test_digit_after_result_starts_new_calculation(calc):
    press(calc, "2+3=")
    press(calc, "7")
    assert calc.expression == "7"
    assert calc.previous == ""


def test_negative_result_can_be_chained(calc):
    press(calc, "3-8=")
    assert calc.display == "−5"
    entry = press(calc, "*2=")
    assert entry["result"] == "-10"


def test_division_by_zero_sets_error(calc):
    assert press(calc, "5/0=") is None
    assert calc.error == "Cannot divide by zero"
    assert calc.display == "Cannot divide by zero"


def test_input_after_error_starts_fresh(calc):
    press(calc, "5/0=")
    press(calc, "7")
    assert calc.error is None
    assert calc.expression == "7"


def test_backspace_after_error_clears(calc):
    press(calc, "5/0=")
    calc.press("backspace")
    assert calc.error is None
    assert calc.display == "0"


def test_equals_after_error_only_resets(calc):
    press(calc, "5/0=")
    assert calc.press("=") is None
    assert calc.display == "0"


# --- decimals ---------------------------------------------------------------

def test_leading_dot_becomes_zero_dot(calc):
    press(calc, ".")
    assert calc.expression == "0."


def test_dot_after_operator_becomes_zero_dot(calc):
    press(calc, "5+.")
    assert calc.expression == "5+0."


def test_second_dot_in_same_number_ignored(calc):
    press(calc, "1.2.3")
    assert calc.expression == "1.23"


def test_dot_allowed_again_in_next_number(calc):
    press(calc, "1.5+2.5=")
    assert calc.display == "4"


def test_comma_acts_as_dot(calc):
    press(calc, "1,5")
    assert calc.expression == "1.5"


def test_decimal_arithmetic(calc):
    assert press(calc, "0.1+0.2=")["result"] == "0.3"


def test_dot_after_result_starts_new_number(calc):
    press(calc, "2+3=")
    press(calc, ".")
    assert calc.expression == "0."


# --- digits -----------------------------------------------------------------

def test_leading_zeros_collapse(calc):
    press(calc, "007")
    assert calc.expression == "7"


def test_zero_stays_zero(calc):
    press(calc, "000")
    assert calc.expression == "0"


def test_zero_dot_zero_kept(calc):
    press(calc, "0.05")
    assert calc.expression == "0.05"


def test_number_length_is_capped(calc):
    press(calc, "1" * (MAX_NUMBER_DIGITS + 5))
    assert len(calc.expression) == MAX_NUMBER_DIGITS


def test_digit_after_percent_ignored(calc):
    press(calc, "5%7")
    assert calc.expression == "5%"


# --- operators --------------------------------------------------------------

def test_operator_on_empty_ignored(calc):
    press(calc, "+")
    press(calc, "*")
    assert calc.expression == ""


def test_leading_minus_allows_negative_number(calc):
    press(calc, "-5+8=")
    assert calc.display == "3"


def test_lone_minus_ignores_other_operators(calc):
    press(calc, "-*")
    assert calc.expression == "−"
    assert calc.press("=") is None


def test_consecutive_operators_replace_each_other(calc):
    press(calc, "5+*")
    assert calc.expression == "5×"
    press(calc, "-")
    assert calc.expression == "5−"


def test_trailing_operator_dropped_on_equals(calc):
    entry = press(calc, "5+3+=")
    assert entry == {"expression": "5+3", "result": "8"}


def test_trailing_dot_dropped_on_equals(calc):
    entry = press(calc, "5.+2.=")
    assert entry["result"] == "7"


def test_operator_strips_dangling_dot(calc):
    press(calc, "5.+")
    assert calc.expression == "5+"


def test_equals_on_empty_does_nothing(calc):
    assert calc.press("=") is None
    assert calc.display == "0"


def test_equals_twice_does_not_duplicate(calc):
    assert press(calc, "2+2=") is not None
    assert calc.press("=") is None
    assert calc.display == "4"


# --- percent ----------------------------------------------------------------

def test_percent_requires_a_digit(calc):
    press(calc, "%")
    assert calc.expression == ""
    press(calc, "5+%")
    assert calc.expression == "5+"


def test_percent_not_stackable(calc):
    press(calc, "5%%")
    assert calc.expression == "5%"


def test_percent_of_previous_result(calc):
    press(calc, "200=")  # no-op evaluate of a plain number
    press(calc, "+10%=")
    assert calc.display == "220"


# --- backspace / clear --------------------------------------------------------

def test_backspace_removes_last_char(calc):
    press(calc, "123")
    calc.press("backspace")
    assert calc.expression == "12"


def test_backspace_removes_operator(calc):
    press(calc, "5+")
    calc.press("backspace")
    assert calc.expression == "5"


def test_backspace_on_empty_is_safe(calc):
    calc.press("backspace")
    calc.press("backspace")
    assert calc.display == "0"


def test_backspace_down_to_empty(calc):
    press(calc, "7")
    calc.press("backspace")
    assert calc.expression == ""
    assert calc.display == "0"


def test_backspace_after_result_edits_result(calc):
    press(calc, "10+5=")
    calc.press("backspace")
    assert calc.expression == "1"
    assert calc.previous == ""
    press(calc, "2")
    assert calc.expression == "12"  # continues editing, not a fresh start


def test_clear_resets_everything(calc):
    press(calc, "12+3=")
    calc.press("clear")
    assert calc.expression == ""
    assert calc.previous == ""
    assert calc.error is None


def test_clear_on_empty_is_safe(calc):
    calc.press("clear")
    assert calc.display == "0"


def test_clear_after_error(calc):
    press(calc, "1/0=")
    calc.press("clear")
    assert calc.error is None and calc.display == "0"


# --- load / press -----------------------------------------------------------

def test_load_sets_result_for_chaining(calc):
    calc.load("-12")
    assert calc.display == "−12"
    press(calc, "+2=")
    assert calc.display == "−10"


def test_load_then_digit_starts_new(calc):
    calc.load("42")
    press(calc, "5")
    assert calc.expression == "5"


def test_press_unknown_key_raises(calc):
    with pytest.raises(ValueError):
        calc.press("q")


def test_press_accepts_display_operators(calc):
    press(calc, "6")
    calc.press("×")
    press(calc, "7")
    assert calc.press("=")["result"] == "42"
