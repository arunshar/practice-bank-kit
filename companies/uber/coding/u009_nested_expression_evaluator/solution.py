"""u009: Evaluate nested add and sub expressions."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

# One table entry per named operator. A new two-argument operator needs one line.
_OPERATORS: Dict[str, Callable[[int, int], int]] = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
}

_DIGITS = "0123456789"  # str.isdigit() would also accept non-ASCII digits


def _skip_spaces(s: str, i: int) -> int:
    """Return the first index at or after i that does not hold a space."""
    while i < len(s) and s[i] == " ":
        i += 1
    return i


def _read_digits(s: str, i: int) -> Tuple[int, int]:
    """Read the digits that start at i. Return (value, index after them)."""
    j = i
    while j < len(s) and s[j] in _DIGITS:
        j += 1
    if j == i:
        raise ValueError(f"expected a digit at index {i}")
    # int() refuses text above 4,300 digits by default, and leading zeros are legal here.
    return int(s[i:j].lstrip("0") or "0"), j


def _expect(s: str, i: int, wanted: str) -> int:
    """Check that s[i] is the wanted character and return the next index."""
    if i >= len(s) or s[i] != wanted:
        raise ValueError(f"expected {wanted!r} at index {i}")
    return i + 1


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def evaluate(expression: str) -> int:
    """Return the integer value of a nested add(a, b) and sub(a, b) expression.

    Each argument is an integer or another expression. A bare integer is legal.
    Raise ValueError when the text is malformed.
    """
    # One frame per open call: (operator name, first argument or None).
    frames: List[Tuple[str, Optional[int]]] = []
    value: Optional[int] = None  # the operand that was just completed, if any
    i = 0

    while True:
        i = _skip_spaces(expression, i)

        if value is None:
            # An operand must start here: an integer or a call.
            if i == len(expression):
                raise ValueError("the expression ends where an operand is needed")
            ch = expression[i]
            if ch == "-":
                magnitude, i = _read_digits(expression, i + 1)
                value = -magnitude
            elif ch in _DIGITS:
                value, i = _read_digits(expression, i)
            elif ch.isalpha():
                j = i
                while j < len(expression) and expression[j].isalpha():
                    j += 1
                name = expression[i:j]
                if name not in _OPERATORS:
                    raise ValueError(f"unknown operator {name!r} at index {i}")
                i = _expect(expression, _skip_spaces(expression, j), "(")
                frames.append((name, None))
            else:
                raise ValueError(f"unexpected character {ch!r} at index {i}")
        elif not frames:
            # The outermost value is complete, so nothing may follow it.
            if i != len(expression):
                raise ValueError(f"unexpected text at index {i}")
            return value
        else:
            name, first = frames[-1]
            if first is None:
                # This comma belongs to the innermost open call.
                i = _expect(expression, i, ",")
                frames[-1] = (name, value)
                value = None
            else:
                i = _expect(expression, i, ")")
                frames.pop()
                value = _OPERATORS[name](first, value)


# ---------------------------------------------------------------------------
# Follow-up: the other error model
# ---------------------------------------------------------------------------

def evaluate_or_none(expression: str) -> Optional[int]:
    """Return the same value as evaluate, or None when the text is malformed."""
    try:
        return evaluate(expression)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Variant: infix text with + and -
# ---------------------------------------------------------------------------

def calculate(s: str) -> int:
    """Return the value of infix text with digits, +, -, brackets and spaces.

    A minus sign may also stand at the start of the text or right after "(".
    A plus sign is only a binary operator.
    Raise ValueError when the text is malformed.
    """
    saved: List[Tuple[int, int]] = []  # (result, sign) outside each open bracket
    result = 0
    sign = 1
    previous = "("  # kind of the last token: "(", "operand" or "operator"
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == " ":
            i += 1
            continue
        if ch in _DIGITS:
            if previous == "operand":
                raise ValueError(f"missing operator before index {i}")
            number, i = _read_digits(s, i)
            result += sign * number
            previous = "operand"
            continue
        if ch == "(":
            if previous == "operand":
                raise ValueError(f"missing operator before index {i}")
            saved.append((result, sign))
            result, sign = 0, 1
            previous = "("
        elif ch == ")":
            if previous != "operand" or not saved:
                raise ValueError(f"unexpected ')' at index {i}")
            outer_result, outer_sign = saved.pop()
            result = outer_result + outer_sign * result
            previous = "operand"
        elif ch in "+-":
            leading_minus = ch == "-" and previous == "("
            if previous != "operand" and not leading_minus:
                raise ValueError(f"operator {ch!r} has no left operand at index {i}")
            sign = 1 if ch == "+" else -1
            previous = "operator"
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")
        i += 1
    if previous != "operand":
        raise ValueError("the expression ends where an operand is needed")
    if saved:
        raise ValueError("a '(' is never closed")
    return result


# ---------------------------------------------------------------------------
# Follow-up: infix text with + - * / and brackets
# ---------------------------------------------------------------------------

def _divide_toward_zero(a: int, b: int) -> int:
    """Integer division that drops the fraction, using integers only."""
    if b == 0:
        raise ZeroDivisionError("division by zero")
    quotient = abs(a) // abs(b)
    return quotient if (a >= 0) == (b >= 0) else -quotient


def _fold(total: int, last: int, op: str, value: int) -> Tuple[int, int]:
    """Apply op to a finished operand and return the new (total, last term)."""
    if op == "+":
        return total + last, value
    if op == "-":
        return total + last, -value
    if op == "*":
        return total, last * value
    return total, _divide_toward_zero(last, value)


def calculate_four_operators(s: str) -> int:
    """Return the value of infix text with +, -, *, /, brackets and spaces.

    * and / bind tighter than + and -. Division drops the fraction.
    The sign rules are the same as in calculate.
    Raise ValueError when the text is malformed and ZeroDivisionError for x/0.
    """
    # The value of a level is total + last. Only the last term can still change.
    saved: List[Tuple[int, int, str]] = []
    total, last, op = 0, 0, "+"
    previous = "("
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == " ":
            i += 1
            continue
        if ch in _DIGITS:
            if previous == "operand":
                raise ValueError(f"missing operator before index {i}")
            number, i = _read_digits(s, i)
            total, last = _fold(total, last, op, number)
            previous = "operand"
            continue
        if ch == "(":
            if previous == "operand":
                raise ValueError(f"missing operator before index {i}")
            saved.append((total, last, op))
            total, last, op = 0, 0, "+"
            previous = "("
        elif ch == ")":
            if previous != "operand" or not saved:
                raise ValueError(f"unexpected ')' at index {i}")
            inner = total + last
            total, last, op = saved.pop()
            total, last = _fold(total, last, op, inner)
            previous = "operand"
        elif ch in "+-*/":
            leading_minus = ch == "-" and previous == "("
            if previous != "operand" and not leading_minus:
                raise ValueError(f"operator {ch!r} has no left operand at index {i}")
            op = ch
            previous = "operator"
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")
        i += 1
    if previous != "operand":
        raise ValueError("the expression ends where an operand is needed")
    if saved:
        raise ValueError("a '(' is never closed")
    return total + last
