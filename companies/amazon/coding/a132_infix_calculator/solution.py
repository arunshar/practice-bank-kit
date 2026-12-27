"""Reference solution for a132: evaluate an arithmetic expression in ordinary notation."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from fractions import Fraction
from itertools import chain
from typing import Any

# str.isdigit() also accepts characters such as a superscript two.
_DIGITS = "0123456789"


@dataclass(frozen=True)
class Operator:
    """A two-operand operator.

    A larger precedence is applied first. When right_associative is True,
    a run of operators with this precedence groups from the right.
    """

    precedence: int
    function: Callable[[Any, Any], Any]
    right_associative: bool = False


def _tokens(characters: Iterable[str]) -> Iterator[int | str]:
    """Yield each number as an int and every other non-space character as itself."""
    number: int | None = None  # None means that no number is being read.
    for char in characters:
        if char in _DIGITS:
            number = (number or 0) * 10 + _DIGITS.index(char)
            continue
        if number is not None:
            yield number
            number = None
        if char != " ":
            yield char
    if number is not None:
        yield number


def _check_text(expression: object) -> None:
    if not isinstance(expression, str):
        raise ValueError("the expression must be a string")


def _truncating_divide(left: int, right: int) -> int:
    # Integer arithmetic stays exact. int(left / right) goes through a float.
    quotient = abs(left) // abs(right)
    return quotient if (left < 0) == (right < 0) else -quotient


def _apply(total: Any, term: Any, operator: str, value: Any, divide: Callable) -> tuple[Any, Any]:
    """Fold one more value into (total, term). The sum of the pair is the result so far."""
    if operator == "+":
        return total + term, value
    if operator == "-":
        return total + term, -value
    if operator == "*":
        return total, term * value
    return total, divide(term, value)


def _evaluate_flat(characters: Iterable[str], divide: Callable) -> Any:
    total, term = 0, 0  # term is the signed product that * and / can still change.
    operator: str | None = "+"  # None means that an operator must come next.
    for token in _tokens(characters):
        if isinstance(token, int):
            if operator is None:
                raise ValueError("two numbers have no operator between them")
            total, term = _apply(total, term, operator, token, divide)
            operator = None
        else:
            if token not in "+-*/":
                raise ValueError(f"unknown character {token!r}")
            if operator is not None:
                raise ValueError(f"a number must come before {token!r}")
            operator = token
    if operator is not None:
        raise ValueError("the expression ends where a number is expected")
    return total + term


def calculate(expression: str) -> int:
    """Return the integer value of the expression.

    The expression holds non-negative integers, spaces and + - * /.
    Each division drops the fractional part. Raise ValueError for an invalid
    expression and ZeroDivisionError for a division by zero.
    """
    _check_text(expression)
    return _evaluate_flat(expression, _truncating_divide)


def calculate_stream(chunks: Iterable[str]) -> int:
    """Return the value of the expression made by joining the chunks in order.

    The rules and the errors are those of calculate. A number may be cut
    between two chunks. Raise ValueError if a chunk is not a string.
    """

    def checked() -> Iterator[str]:
        for chunk in chunks:
            _check_text(chunk)
            yield chunk

    return _evaluate_flat(chain.from_iterable(checked()), _truncating_divide)


def calculate_exact(expression: str) -> Fraction:
    """Return the exact value of the expression as a Fraction.

    The grammar and the errors are those of calculate, but no division rounds.
    """
    _check_text(expression)
    return Fraction(_evaluate_flat(expression, Fraction))


def calculate_with_parentheses(expression: str) -> int:
    """Return the integer value of an expression that may hold parentheses and signs.

    Any run of + and - signs may stand in front of a number or a parenthesis.
    The other rules and the errors are those of calculate.
    """
    _check_text(expression)
    outer: list[tuple[int, int, str, int]] = []  # One saved state per open parenthesis.
    total, term, operator, sign = 0, 0, "+", 1
    need_value = True
    for token in _tokens(expression):
        if need_value:
            if token == "-":
                sign = -sign
            elif token == "(":
                outer.append((total, term, operator, sign))
                total, term, operator, sign = 0, 0, "+", 1
            elif isinstance(token, int):
                total, term = _apply(total, term, operator, sign * token, _truncating_divide)
                need_value = False
            elif token != "+":
                raise ValueError(f"a value is expected before {token!r}")
        elif token == ")":
            if not outer:
                raise ValueError("a closing parenthesis has no partner")
            value = total + term
            total, term, operator, sign = outer.pop()
            total, term = _apply(total, term, operator, sign * value, _truncating_divide)
        elif isinstance(token, str) and token in "+-*/":
            operator, sign, need_value = token, 1, True
        else:
            raise ValueError(f"an operator is expected before {token!r}")
    if need_value:
        raise ValueError("the expression ends where a value is expected")
    if outer:
        raise ValueError("a parenthesis is never closed")
    return total + term


def _check_operators(operators: Mapping[str, Operator]) -> None:
    grouping: dict[int, bool] = {}
    for symbol, operator in operators.items():
        if not isinstance(symbol, str) or len(symbol) != 1 or symbol in _DIGITS + " ":
            raise ValueError(f"bad operator symbol {symbol!r}")
        if not isinstance(operator, Operator) or not callable(operator.function):
            raise ValueError(f"bad operator for {symbol!r}")
        level = operator.precedence
        if isinstance(level, bool) or not isinstance(level, int):
            raise ValueError(f"the precedence of {symbol!r} must be an integer")
        if grouping.setdefault(level, operator.right_associative) != operator.right_associative:
            raise ValueError("operators with equal precedence must group from the same side")


def calculate_with_operators(expression: str, operators: Mapping[str, Operator]) -> Any:
    """Return the value of an expression that uses the caller's operators.

    operators maps a one-character symbol to its Operator. The expression
    holds non-negative integers, spaces and those symbols. Raise ValueError
    for an invalid expression or an invalid table. An exception from an
    operator's function passes through.
    """
    _check_text(expression)
    _check_operators(operators)
    values: list[Any] = []
    waiting: list[Operator] = []

    def reduce_once() -> None:
        right = values.pop()
        left = values.pop()
        values.append(waiting.pop().function(left, right))

    need_value = True
    for token in _tokens(expression):
        if isinstance(token, int):
            if not need_value:
                raise ValueError("two numbers have no operator between them")
            values.append(token)
            need_value = False
            continue
        if token not in operators:
            raise ValueError(f"unknown character {token!r}")
        if need_value:
            raise ValueError(f"a number must come before {token!r}")
        current = operators[token]
        while waiting and (
            waiting[-1].precedence > current.precedence
            or (waiting[-1].precedence == current.precedence and not current.right_associative)
        ):
            reduce_once()
        waiting.append(current)
        need_value = True
    if need_value:
        raise ValueError("the expression ends where a number is expected")
    while waiting:
        reduce_once()
    return values[0]
