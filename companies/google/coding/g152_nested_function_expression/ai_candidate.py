"""Evaluate nested calls such as add(2, mul(3, pow(4, 5))).

The text is turned into tokens, and one loop keeps the open calls on a list, so
deep nesting does not use Python's call stack.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1


def _fit(value: Any) -> Any:
    """Raise OverflowError when a numerator or denominator leaves 64 bits."""
    if not INT64_MIN <= value.numerator <= INT64_MAX or value.denominator > INT64_MAX:
        raise OverflowError("value outside the signed 64-bit range")
    return value


def _tokens(text: str) -> Iterator[Tuple[str, Any]]:
    """Yield ("int", value), ("name", text) and (symbol, None) tokens."""
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == " ":
            i += 1
        elif ch in "(),":
            yield ch, None
            i += 1
        elif ch.isalpha():
            j = i
            while j < n and text[j].isalpha():
                j += 1
            yield "name", text[i:j]
            i = j
        elif ch == "-" or ch.isdigit():
            start = i + (ch == "-")
            j = start
            while j < n and text[j].isdigit():
                j += 1
            if j == start:
                raise ValueError(f"expected a digit at index {start}")
            digits = text[start:j].lstrip("0") or "0"
            if len(digits) > 19:
                raise OverflowError("integer outside the signed 64-bit range")
            number = int(digits)
            yield "int", _fit(-number if ch == "-" else number)
            i = j
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")


def _int_div(a: int, b: int) -> int:
    """Divide two integers and drop the fraction."""
    if b == 0:
        raise ZeroDivisionError("division by zero")
    return a // b


def _int_pow(a: int, b: int) -> int:
    if b < 0:
        raise ValueError("negative exponent")
    if b > 63 and a not in (-1, 0, 1):
        raise OverflowError("power outside the signed 64-bit range")
    return a ** b


def _exact_pow(a: Fraction, b: Fraction) -> Fraction:
    if b.denominator != 1:
        raise ValueError("the exponent must be an integer")
    if abs(b) > 63 and a not in (-1, 0, 1):
        raise OverflowError("power outside the signed 64-bit range")
    return a ** b.numerator


# name -> (function, fewest arguments, most arguments or None)
Table = Dict[str, Tuple[Callable[[Any, Any], Any], int, Optional[int]]]

_PAIR: Table = {
    "add": (lambda a, b: a + b, 2, 2),
    "sub": (lambda a, b: a - b, 2, 2),
    "mul": (lambda a, b: a * b, 2, 2),
    "div": (_int_div, 2, 2),
    "pow": (_int_pow, 2, 2),
}
_MANY: Table = {
    "add": (lambda a, b: a + b, 1, None),
    "sub": (lambda a, b: a - b, 2, None),
    "mul": (lambda a, b: a * b, 1, None),
    "div": (_int_div, 2, None),
    "pow": (_int_pow, 2, 2),
}
_FRACTION: Table = dict(_PAIR, div=(lambda a, b: a / b, 2, 2), pow=(_exact_pow, 2, 2))


def _evaluate(text: str, table: Table, number: Callable[[int], Any]) -> Any:
    tokens = _tokens(text)
    calls: List[list] = []  # [name, argument count, combined value]
    value: Any = None
    for kind, payload in tokens:
        if value is None:
            if kind == "int":
                value = number(payload)
            elif kind == "name":
                if payload not in table:
                    raise ValueError(f"unknown operator {payload!r}")
                if next(tokens, ("end", None))[0] != "(":
                    raise ValueError(f"expected '(' after {payload!r}")
                calls.append([payload, 0, None])
            else:
                raise ValueError(f"expected an operand, found {kind!r}")
            continue

        if not calls:
            raise ValueError("unexpected text after the expression")
        if kind not in (",", ")"):
            raise ValueError(f"expected ',' or ')', found {kind!r}")
        call = calls[-1]
        function, least, most = table[call[0]]
        call[1] += 1
        if kind == "," and call[1] == most:
            raise ValueError(f"too many arguments for {call[0]!r}")
        if kind == ")" and call[1] < least:
            raise ValueError(f"too few arguments for {call[0]!r}")
        call[2] = _fit(function(call[2], value)) if call[2] else value
        value = None
        if kind == ")":
            value = calls.pop()[2]

    if value is None or calls:
        raise ValueError("the expression is incomplete")
    return value


def evaluate(expression: str) -> int:
    """Return the value when every call takes exactly two arguments."""
    return _evaluate(expression, _PAIR, int)


def evaluate_variadic(expression: str) -> int:
    """Return the value when calls may take longer argument lists."""
    return _evaluate(expression, _MANY, int)


def evaluate_exact(expression: str) -> Fraction:
    """Return the exact value, so a division keeps its fraction."""
    return _evaluate(expression, _FRACTION, Fraction)
