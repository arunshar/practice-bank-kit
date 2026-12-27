"""m009: evaluate an arithmetic expression string."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple, Union

INVALID = "Invalid"
MAX_DECIMAL_PLACES = 12
_UNARY_MINUS_PRECEDENCE = 3
_MAX_POWER_BITS = 100_000

Number = Union[int, Fraction]

_ASCII_DIGITS = "0123456789"
_NEGATE = "negate"  # Longer than one character, so no operator symbol can equal it.


class Operator(NamedTuple):
    """One binary operator: its precedence, its function and its grouping direction.

    A higher precedence binds tighter. The function takes the left and right values.
    """

    precedence: int
    apply: Callable[[int, int], int]
    right_associative: bool = False


def _divide_toward_zero(numerator: int, denominator: int) -> int:
    """Return numerator / denominator with the fraction dropped, so -7 / 2 is
    -3. Raise ValueError when the denominator is zero."""
    if denominator == 0:
        raise ValueError("division by zero")
    # Integer arithmetic stays exact, while int(a / b) goes through a float.
    quotient = abs(numerator) // abs(denominator)
    return quotient if (numerator < 0) == (denominator < 0) else -quotient


def calculate(expression: str) -> int:
    """Return the integer value of an expression made of non-negative integers,
    spaces and + - * /, with the usual precedence and no parentheses. Division
    truncates toward zero. Raise ValueError when the expression is invalid."""
    return _evaluate_flat(expression, _divide_toward_zero)


def evaluate_line(line: str) -> str:
    """Return the text to print for one expression without parentheses, where
    division is real division. A whole result has no decimal point. Any other
    result is rounded half to even at MAX_DECIMAL_PLACES places and has no
    trailing zeros. Return INVALID when the expression is invalid."""
    try:
        value = _evaluate_flat(line, _divide_exactly)
    except ValueError:
        return INVALID
    return _format_number(value)


def calculate_with_parentheses(expression: str) -> int:
    """Return the integer value of an expression with + - * /, parentheses and
    unary minus. Division truncates toward zero. Raise ValueError when the
    expression is invalid."""
    return evaluate_with_operators(expression, _BASIC_OPERATORS)


def calculate_with_power(expression: str) -> int:
    """Return the value under the rules of calculate_with_parentheses, plus ^
    for powers. ^ groups from the right and binds tighter than unary minus.
    Raise ValueError for an invalid expression, a negative exponent, or a power
    where exponent * bit_length(|base|) is above _MAX_POWER_BITS while |base| is
    at least 2."""
    return evaluate_with_operators(expression, _POWER_OPERATORS)


def evaluate_with_operators(
    expression: str, operators: Mapping[str, Operator]
) -> int:
    """Return the value of an expression with non-negative integers, spaces,
    parentheses and the given binary operators, keyed by one-character symbol.
    When "-" is a key, it also works as unary minus, and only operators with a
    precedence above _UNARY_MINUS_PRECEDENCE are applied before that minus.
    Raise ValueError for an invalid expression, a division by zero, a precedence
    below 1, equal precedences with different grouping, or a symbol that is not
    one character or is a digit, a parenthesis or whitespace."""
    _check_operators(operators)
    values: list[int] = []
    pending: list[str] = []  # Operators, "(" and _NEGATE that still wait.

    def apply_top() -> None:
        symbol = pending.pop()
        if symbol == _NEGATE:
            values[-1] = -values[-1]
            return
        right = values.pop()
        left = values.pop()
        try:
            values.append(operators[symbol].apply(left, right))
        except ZeroDivisionError as error:
            raise ValueError("division by zero") from error

    def must_run_before(waiting: str, incoming: Operator) -> bool:
        if waiting == "(":
            return False
        if waiting == _NEGATE:
            return _UNARY_MINUS_PRECEDENCE >= incoming.precedence
        precedence = operators[waiting].precedence
        if precedence == incoming.precedence:
            return not incoming.right_associative
        return precedence > incoming.precedence

    expect_operand = True
    for token in _tokenize(expression, "()" + "".join(operators)):
        if expect_operand:
            if isinstance(token, int):
                values.append(token)
                expect_operand = False
            elif token == "(":
                pending.append(token)
            elif token == "-":
                pending.append(_NEGATE)
            else:
                raise ValueError(f"expected a number, found {token!r}")
        elif token == ")":
            while pending and pending[-1] != "(":
                apply_top()
            if not pending:
                raise ValueError("unmatched )")
            pending.pop()
        elif isinstance(token, str) and token != "(":
            incoming = operators[token]
            while pending and must_run_before(pending[-1], incoming):
                apply_top()
            pending.append(token)
            expect_operand = True
        else:
            raise ValueError(f"expected an operator, found {token!r}")

    if expect_operand:
        raise ValueError("the expression is empty or ends too early")
    while pending:
        if pending[-1] == "(":
            raise ValueError("unmatched (")
        apply_top()
    return values[0]


def _evaluate_flat(
    expression: str, divide: Callable[[Number, int], Number]
) -> Number:
    """Evaluate without parentheses, keeping only a finished sum and one open
    product."""
    finished: Number = 0  # Sum of the terms that can no longer change.
    term: Number = 0  # Signed product that a later * or / may still change.
    operator = "+"
    expect_number = True
    for token in _tokenize(expression, "+-*/"):
        if isinstance(token, int) != expect_number:
            raise ValueError(f"unexpected {token!r}")
        if isinstance(token, str):
            operator = token
        elif operator == "*":
            term *= token
        elif operator == "/":
            term = divide(term, token)
        else:
            finished += term
            term = token if operator == "+" else -token
        expect_number = not expect_number
    if expect_number:
        raise ValueError("the expression is empty or ends with an operator")
    return finished + term


def _tokenize(expression: str, symbols: str) -> Iterator[Union[int, str]]:
    """Yield each number as an int and each allowed symbol as a str."""
    position = 0
    while position < len(expression):
        character = expression[position]
        if character in _ASCII_DIGITS:
            number = 0
            while (
                position < len(expression)
                and expression[position] in _ASCII_DIGITS
            ):
                number = number * 10 + ord(expression[position]) - ord("0")
                position += 1
            yield number
            continue
        if character in symbols:
            yield character
        elif character != " ":
            raise ValueError(f"unexpected character {character!r}")
        position += 1


def _divide_exactly(numerator: Number, denominator: int) -> Fraction:
    if denominator == 0:
        raise ValueError("division by zero")
    return Fraction(numerator) / denominator


def _format_number(value: Number) -> str:
    scale = 10**MAX_DECIMAL_PLACES
    scaled = round(value * scale)
    whole, fraction = divmod(abs(scaled), scale)
    # str(int) refuses more than 4300 digits by default. Decimal does not.
    text = str(Decimal(whole))
    if fraction:
        text += "." + str(fraction).zfill(MAX_DECIMAL_PLACES).rstrip("0")
    return "-" + text if scaled < 0 else text


def _power(base: int, exponent: int) -> int:
    if exponent < 0:
        raise ValueError("a negative exponent has no integer result")
    if abs(base) > 1 and exponent * base.bit_length() > _MAX_POWER_BITS:
        raise ValueError("the power is too large")
    return base**exponent


def _check_operators(operators: Mapping[str, Operator]) -> None:
    grouping: dict[int, bool] = {}
    for symbol, operator in operators.items():
        if (
            len(symbol) != 1
            or symbol in _ASCII_DIGITS
            or symbol in "()"
            or symbol.isspace()
        ):
            raise ValueError(f"bad operator symbol {symbol!r}")
        if operator.precedence < 1:
            raise ValueError(f"bad precedence for {symbol!r}")
        direction = operator.right_associative
        if grouping.setdefault(operator.precedence, direction) != direction:
            raise ValueError(f"mixed grouping at the level of {symbol!r}")


_BASIC_OPERATORS: dict[str, Operator] = {
    "+": Operator(1, lambda left, right: left + right),
    "-": Operator(1, lambda left, right: left - right),
    "*": Operator(2, lambda left, right: left * right),
    "/": Operator(2, _divide_toward_zero),
}
_POWER_OPERATORS: dict[str, Operator] = {
    **_BASIC_OPERATORS,
    "^": Operator(4, _power, right_associative=True),
}
