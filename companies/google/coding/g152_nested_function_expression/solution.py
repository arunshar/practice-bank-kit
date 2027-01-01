"""g152: evaluate nested calls such as add(2, mul(3, pow(4, 5)))."""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

_DIGITS = "0123456789"  # str.isdigit() would also accept non-ASCII digits
_LOWEST, _HIGHEST = -(2 ** 63), 2 ** 63 - 1


class _Operator(NamedTuple):
    apply: Callable[[Any, Any], Any]  # combines the value so far with one more argument
    least: int  # fewest arguments
    most: Optional[int]  # most arguments, or None for no limit


# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------


def _checked(value: Any) -> Any:
    """Return value, or raise OverflowError when it leaves the 64-bit range."""
    # An int has numerator and denominator too, so this covers both number types.
    if not _LOWEST <= value.numerator <= _HIGHEST or value.denominator > _HIGHEST:
        raise OverflowError("a value does not fit in a signed 64-bit integer")
    return value


def _divide_toward_zero(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError("division by zero")
    quotient = abs(a) // abs(b)  # integers only, because a float loses digits
    return quotient if (a < 0) == (b < 0) else -quotient


def _integer_power(base: int, exponent: int) -> int:
    if exponent < 0:
        raise ValueError("a negative exponent has no integer result here")
    if exponent > 63 and abs(base) > 1:  # at least 2 ** 64, so do not compute it
        raise OverflowError("a power does not fit in a signed 64-bit integer")
    return base ** exponent


def _exact_power(base: Fraction, exponent: Fraction) -> Fraction:
    if exponent.denominator != 1:
        raise ValueError("an exponent must be an integer")
    if abs(exponent) > 63 and base not in (-1, 0, 1):
        raise OverflowError("a power does not fit in a signed 64-bit integer")
    return base ** exponent.numerator


_TWO_ARGUMENTS: Dict[str, _Operator] = {
    "add": _Operator(lambda a, b: a + b, 2, 2),
    "sub": _Operator(lambda a, b: a - b, 2, 2),
    "mul": _Operator(lambda a, b: a * b, 2, 2),
    "div": _Operator(_divide_toward_zero, 2, 2),
    "pow": _Operator(_integer_power, 2, 2),
}

_ANY_COUNT: Dict[str, _Operator] = {
    "add": _Operator(lambda a, b: a + b, 1, None),
    "sub": _Operator(lambda a, b: a - b, 2, None),
    "mul": _Operator(lambda a, b: a * b, 1, None),
    "div": _Operator(_divide_toward_zero, 2, None),
    "pow": _Operator(_integer_power, 2, 2),
}

_EXACT: Dict[str, _Operator] = {
    **_TWO_ARGUMENTS,
    "div": _Operator(lambda a, b: a / b, 2, 2),
    "pow": _Operator(_exact_power, 2, 2),
}


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def _skip_spaces(s: str, i: int) -> int:
    while i < len(s) and s[i] == " ":
        i += 1
    return i


def _read_integer(s: str, i: int) -> Tuple[int, int]:
    """Read an integer that starts at i. Return (value, index after it)."""
    start = i + 1 if s[i] == "-" else i
    end = start
    while end < len(s) and s[end] in _DIGITS:
        end += 1
    if end == start:
        raise ValueError(f"expected a digit at index {start}")
    digits = s[start:end].lstrip("0") or "0"
    if len(digits) > 19:  # 2 ** 63 has 19 digits
        raise OverflowError("an integer does not fit in a signed 64-bit integer")
    magnitude = int(digits)
    return _checked(-magnitude if start > i else magnitude), end


def _run(s: str, operators: Dict[str, _Operator], convert: Callable[[int], Any]) -> Any:
    # One frame per open call: (operator, arguments so far, their combined value).
    frames: List[Tuple[_Operator, int, Any]] = []
    value: Any = None  # the operand that was just completed, if any
    i = 0
    while True:
        i = _skip_spaces(s, i)

        if value is None:
            # An operand must start here: an integer or a call.
            if i == len(s):
                raise ValueError("the expression ends where an operand is needed")
            if s[i] == "-" or s[i] in _DIGITS:
                number, i = _read_integer(s, i)
                value = convert(number)
                continue
            end = i
            while end < len(s) and s[end].isalpha():
                end += 1
            if s[i:end] not in operators:
                raise ValueError(f"expected an integer or an operator at index {i}")
            bracket = _skip_spaces(s, end)
            if bracket == len(s) or s[bracket] != "(":
                raise ValueError(f"expected '(' at index {bracket}")
            frames.append((operators[s[i:end]], 0, None))
            i = bracket + 1
            continue

        if not frames:
            # The outermost value is complete, so nothing may follow it.
            if i != len(s):
                raise ValueError(f"unexpected text at index {i}")
            return value

        # This comma or bracket belongs to the innermost open call.
        if i == len(s) or s[i] not in ",)":
            raise ValueError(f"expected ',' or ')' at index {i}")
        operator, count, combined = frames.pop()
        count += 1
        if s[i] == "," and count == operator.most:
            raise ValueError(f"too many arguments at index {i}")
        if s[i] == ")" and count < operator.least:
            raise ValueError(f"too few arguments at index {i}")
        combined = value if count == 1 else _checked(operator.apply(combined, value))
        if s[i] == ",":
            frames.append((operator, count, combined))
            value = None
        else:
            value = combined
        i += 1


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------


def evaluate(expression: str) -> int:
    """Return the value of an expression whose calls take exactly two arguments.

    Raise ValueError for malformed text or a negative exponent, ZeroDivisionError
    for a zero divisor, and OverflowError for a value outside signed 64 bits.
    """
    return _run(expression, _TWO_ARGUMENTS, int)


def evaluate_variadic(expression: str) -> int:
    """Follow-up 1: return the value when calls take argument lists of any length.

    add and mul take one or more arguments, sub and div two or more, pow exactly two.
    The errors are the same as for evaluate.
    """
    return _run(expression, _ANY_COUNT, int)


def evaluate_exact(expression: str) -> Fraction:
    """Variant 1: return the exact value, so div keeps the fraction.

    Raise ValueError for malformed text or an exponent that is not an integer,
    ZeroDivisionError for a division by zero, and OverflowError for a numerator or
    denominator outside signed 64 bits.
    """
    return _run(expression, _EXACT, Fraction)
