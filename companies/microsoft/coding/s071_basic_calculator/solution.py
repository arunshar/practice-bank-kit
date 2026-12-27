"""s071: Evaluate an expression with four operators and parentheses."""

from __future__ import annotations

from typing import List, Tuple


def _divide_toward_zero(a: int, b: int) -> int:
    """Whole part of a / b. Python's // rounds down, so work on absolute values."""
    if b == 0:
        raise ZeroDivisionError("division by zero")
    quotient = abs(a) // abs(b)
    return quotient if (a < 0) == (b < 0) else -quotient


def _fold(total: int, term: int, op: str, value: int) -> Tuple[int, int]:
    """Combine a finished operand with the current level.

    A level is worth total + term. Only term can still change, because a
    later * or / binds to it. A + or - closes term and starts a new one.
    """
    if op == "+":
        return total + term, value
    if op == "-":
        return total + term, -value
    if op == "*":
        return total, term * value
    return total, _divide_toward_zero(term, value)


def calculate(s: str, allow_unary: bool = False) -> int:
    """Return the integer value of the arithmetic expression s.

    s may hold non-negative integers, + - * /, round brackets and spaces.
    Division rounds toward zero. With allow_unary=True, a + or - may also
    stand in front of a number or a bracket.

    Raises ValueError for an invalid expression and ZeroDivisionError for a
    division by zero.
    """
    # One entry per open bracket: the outer (total, term, op, sign).
    outer_levels: List[Tuple[int, int, str, int]] = []
    total, term = 0, 0      # the current level is worth total + term
    op = "+"                # operator that waits for its right operand
    sign = 1                # sign written in front of that operand
    value = 0               # the operand itself
    need_operand = True     # true at the start, after "(" and after an operator
    in_number = False       # true while the previous character was a digit

    for ch in s:
        if "0" <= ch <= "9":            # str.isdigit accepts non-ASCII digits
            if not need_operand and not in_number:
                raise ValueError("two operands with no operator between them")
            value = value * 10 + int(ch) if in_number else int(ch)
            need_operand, in_number = False, True
            continue
        in_number = False

        if ch == " ":
            continue
        if ch == "(":
            if not need_operand:
                raise ValueError("'(' right after an operand")
            outer_levels.append((total, term, op, sign))
            total, term, op, sign = 0, 0, "+", 1
        elif ch == ")":
            if need_operand:
                raise ValueError("')' where an operand is needed")
            if not outer_levels:
                raise ValueError("')' without a matching '('")
            total, term = _fold(total, term, op, sign * value)
            value = total + term        # the whole bracket is now one operand
            total, term, op, sign = outer_levels.pop()
        elif ch in "+-*/":
            if need_operand:
                if not allow_unary or ch in "*/":
                    raise ValueError(f"operator {ch!r} without a left operand")
                if ch == "-":
                    sign = -sign
                continue
            total, term = _fold(total, term, op, sign * value)
            op, sign = ch, 1
            need_operand = True
        else:
            raise ValueError(f"unknown character {ch!r}")

    if need_operand:
        raise ValueError("the expression is empty or stops before an operand")
    if outer_levels:
        raise ValueError("'(' without a matching ')'")
    total, term = _fold(total, term, op, sign * value)
    return total + term
