"""Evaluate nested add/sub calls and ordinary infix arithmetic.

Every function reads its text once, from left to right, and keeps open calls or
brackets on an explicit stack, so deep nesting cannot exhaust the call stack.
"""

from __future__ import annotations

import operator
from typing import Callable, Dict, Iterator, List, Optional, Tuple

_OPERATORS: Dict[str, Callable[[int, int], int]] = {
    "add": operator.add,
    "sub": operator.sub,
}

_DIGITS = frozenset("0123456789")


def _read_number(text: str, start: int) -> Tuple[int, int]:
    """Read the digits that begin at start and return (value, next index)."""
    end = start
    while end < len(text) and text[end] in _DIGITS:
        end += 1
    if end == start:
        raise ValueError(f"expected a digit at index {start}")
    # Leading zeros are dropped so that int() never sees an oversized literal.
    return int(text[start:end].lstrip("0") or "0"), end


def _call_tokens(text: str) -> Iterator[Tuple[str, object]]:
    """Yield ("int", value), ("name", name) and (punctuation, None) tokens."""
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == " ":
            i += 1
        elif ch in _DIGITS:
            value, i = _read_number(text, i)
            yield "int", value
        elif ch == "-":
            value, i = _read_number(text, i + 1)
            yield "int", -value
        elif ch.isalpha():
            start = i
            while i < len(text) and text[i].isalpha():
                i += 1
            yield "name", text[start:i]
        elif ch in "(),":
            yield ch, None
            i += 1
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")


def evaluate(expression: str) -> int:
    """Return the value of a nested add(a, b) / sub(a, b) expression.

    Raise ValueError when the text is malformed.
    """
    tokens = _call_tokens(expression)
    # Each open call is [operator name, first argument].
    calls: List[list] = []
    value: Optional[int] = None

    for kind, payload in tokens:
        if value is None:
            if kind == "int":
                value = payload
            elif kind == "name":
                if payload not in _OPERATORS:
                    raise ValueError(f"unknown operator {payload!r}")
                if next(tokens, ("end", None))[0] != "(":
                    raise ValueError(f"expected '(' after {payload!r}")
                calls.append([payload, None])
            else:
                raise ValueError(f"expected an operand, found {kind!r}")
            continue

        if not calls:
            raise ValueError("unexpected text after the expression")
        name, first = calls[-1]
        if not first:
            if kind != ",":
                raise ValueError(f"expected ',' in {name!r}, found {kind!r}")
            calls[-1][1] = value
            value = None
        else:
            if kind != ")":
                raise ValueError(f"expected ')' to close {name!r}, found {kind!r}")
            calls.pop()
            value = _OPERATORS[name](first, value)

    if value is None or calls:
        raise ValueError("the expression is incomplete")
    return value


def evaluate_or_none(expression: str) -> Optional[int]:
    """Return the value of the expression, or None when it is malformed."""
    try:
        return evaluate(expression)
    except ValueError:
        return None


def _infix_tokens(s: str, operators: str) -> Iterator[Tuple[str, int]]:
    """Yield (symbol, value) tokens and check the grammar on the way.

    The symbol is "num", a bracket or one of the operators. The value is only
    meaningful for "num".
    """
    s = s.strip()
    depth = 0
    after_operand = False
    minus_allowed = True  # a sign may open the text or a bracket
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == " ":
            i += 1
            continue
        if ch in _DIGITS or ch == "(":
            if after_operand:
                raise ValueError(f"missing operator before index {i}")
            if ch == "(":
                depth += 1
                minus_allowed = True
                yield ch, 0
                i += 1
            else:
                number, i = _read_number(s, i)
                after_operand, minus_allowed = True, False
                yield "num", number
        elif ch == ")":
            if not after_operand or depth == 0:
                raise ValueError(f"unexpected ')' at index {i}")
            depth -= 1
            yield ch, 0
            i += 1
        elif ch in operators:
            if not after_operand and not (ch == "-" and minus_allowed):
                raise ValueError(f"operator {ch!r} has no left operand at index {i}")
            after_operand, minus_allowed = False, False
            yield ch, 0
            i += 1
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")
    if not after_operand:
        raise ValueError("the expression ends where an operand is needed")
    if depth:
        raise ValueError("a '(' is never closed")


def calculate(s: str) -> int:
    """Return the value of infix text with +, -, brackets and spaces.

    A minus sign may also open the text or a bracket.
    Raise ValueError when the text is malformed.
    """
    outer: List[Tuple[int, int]] = []
    result, sign = 0, 1
    for symbol, number in _infix_tokens(s, "+-"):
        if symbol == "num":
            result += sign * number
        elif symbol == "(":
            outer.append((result, sign))
            result, sign = 0, 1
        elif symbol == ")":
            saved_result, saved_sign = outer.pop()
            result = saved_result + saved_sign * result
        else:
            sign = 1 if symbol == "+" else -1
    return result


def _apply(total: int, term: int, op: str, operand: int) -> Tuple[int, int]:
    """Fold one operand into a level and return its new (total, term)."""
    if op == "+":
        return total + term, operand
    if op == "-":
        return total + term, -operand
    if op == "*":
        return total, term * operand
    if operand == 0:
        raise ZeroDivisionError("division by zero")
    return total, term // operand


def calculate_four_operators(s: str) -> int:
    """Return the value of infix text with +, -, *, /, brackets and spaces.

    * and / bind tighter than + and -. Division yields an integer.
    Raise ValueError when the text is malformed and ZeroDivisionError for x/0.
    """
    # A level is worth total + term, and only term is still open to * and /.
    outer: List[Tuple[int, int, str]] = []
    total, term, op = 0, 0, "+"
    for symbol, number in _infix_tokens(s, "+-*/"):
        if symbol == "num":
            total, term = _apply(total, term, op, number)
        elif symbol == "(":
            outer.append((total, term, op))
            total, term, op = 0, 0, "+"
        elif symbol == ")":
            inner = total + term
            total, term, op = outer.pop()
            total, term = _apply(total, term, op, inner)
        else:
            op = symbol
    return total + term
