"""Arithmetic expression evaluator.

The flat functions scan the tokens once and keep a running sum and one open
product. The variants with parentheses, unary minus, powers and custom operators
share one shunting-yard evaluator that is driven by an operator table.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple, Union

INVALID = "Invalid"
MAX_DECIMAL_PLACES = 12

Number = Union[int, Fraction]
Token = Union[int, str]

_DIGITS = frozenset("0123456789")
_UNARY_MINUS = "unary-"
_UNARY_MINUS_PRECEDENCE = 3
_MAX_POWER_BITS = 100_000


class Operator(NamedTuple):
    """One binary operator: its precedence, its function and its grouping direction.

    A higher precedence binds tighter. The function takes the left and right values.
    """

    precedence: int
    apply: Callable[[int, int], int]
    right_associative: bool = False


def calculate(expression: str) -> int:
    """Evaluate non-negative integers with + - * / and truncating division.

    Raises ValueError when the expression is invalid.
    """
    return _evaluate_flat(expression, _truncating_divide)


def evaluate_line(line: str) -> str:
    """Evaluate one line with real division and return the text to print."""
    try:
        return _format_number(_evaluate_flat(line, _exact_divide))
    except ValueError:
        return INVALID


def calculate_with_parentheses(expression: str) -> int:
    """Evaluate + - * /, parentheses and unary minus with truncating division."""
    return evaluate_with_operators(expression, _BASIC_OPERATORS)


def calculate_with_power(expression: str) -> int:
    """Evaluate like calculate_with_parentheses, with ^ as a right-grouping power."""
    return evaluate_with_operators(expression, _POWER_OPERATORS)


def evaluate_with_operators(
    expression: str, operators: Mapping[str, Operator]
) -> int:
    """Evaluate an expression whose binary operators come from a table.

    The table maps a one-character symbol to its Operator. Parentheses are always
    available, and unary minus is available when "-" is in the table. Raises
    ValueError for an invalid expression or an invalid table.
    """
    _validate_operators(operators)
    values: list[int] = []
    stack: list[str] = []

    def reduce_top() -> None:
        symbol = stack.pop()
        if symbol == _UNARY_MINUS:
            values.append(-values.pop())
            return
        right = values.pop()
        left = values.pop()
        try:
            values.append(operators[symbol].apply(left, right))
        except ZeroDivisionError as error:
            raise ValueError("division by zero") from error

    def should_reduce(top: str, incoming: Operator) -> bool:
        if top == "(":
            return False
        if top == _UNARY_MINUS:
            precedence = _UNARY_MINUS_PRECEDENCE
        else:
            precedence = operators[top].precedence
        if incoming.right_associative:
            return precedence > incoming.precedence
        return precedence >= incoming.precedence

    expect_operand = True
    for token in _tokenize(expression, frozenset(operators) | {"(", ")"}):
        if expect_operand:
            if isinstance(token, int):
                values.append(token)
                expect_operand = False
            elif token == "(":
                stack.append(token)
            elif token == "-":
                stack.append(_UNARY_MINUS)
            else:
                raise ValueError(f"expected a number, found {token!r}")
            continue

        if isinstance(token, int) or token == "(":
            raise ValueError(f"expected an operator, found {token!r}")
        if token == ")":
            while stack and stack[-1] != "(":
                reduce_top()
            if not stack:
                raise ValueError("unmatched closing parenthesis")
            stack.pop()
            continue
        incoming = operators[token]
        while stack and should_reduce(stack[-1], incoming):
            reduce_top()
        stack.append(token)
        expect_operand = True

    if expect_operand:
        raise ValueError("the expression is empty or incomplete")
    while stack:
        if stack[-1] == "(":
            raise ValueError("unmatched opening parenthesis")
        reduce_top()
    return values[0]


def _evaluate_flat(
    expression: str, divide: Callable[[Number, int], Number]
) -> Number:
    """Evaluate an expression without parentheses in one pass."""
    total: Number = 0
    term: Number = 0
    operator = "+"
    expect_number = True
    for token in _tokenize(expression, frozenset("+-*/")):
        if isinstance(token, int) != expect_number:
            raise ValueError(f"unexpected token {token!r}")
        expect_number = not expect_number
        if isinstance(token, str):
            operator = token
        elif operator == "*":
            term *= token
        elif operator == "/":
            term = divide(term, token)
        else:
            total += term
            term = token if operator == "+" else -token
    if expect_number:
        raise ValueError("the expression is empty or incomplete")
    return total + term


def _tokenize(expression: str, symbols: frozenset[str]) -> list[Token]:
    """Split an expression into integers and one-character symbols."""
    text = expression.replace(" ", "")
    tokens: list[Token] = []
    position = 0
    while position < len(text):
        character = text[position]
        if character in _DIGITS:
            number = 0
            while position < len(text) and text[position] in _DIGITS:
                number = number * 10 + int(text[position])
                position += 1
            tokens.append(number)
        elif character in symbols:
            tokens.append(character)
            position += 1
        else:
            raise ValueError(f"unexpected character {character!r}")
    return tokens


def _truncating_divide(numerator: int, denominator: int) -> int:
    """Divide and truncate toward zero."""
    if denominator == 0:
        raise ValueError("division by zero")
    return int(numerator / denominator)


def _exact_divide(numerator: Number, denominator: int) -> Fraction:
    """Divide without rounding."""
    if denominator == 0:
        raise ValueError("division by zero")
    return Fraction(numerator) / denominator


def _format_number(value: Number) -> str:
    """Format a value with at most MAX_DECIMAL_PLACES places after the point."""
    scale = 10**MAX_DECIMAL_PLACES
    scaled = round(value * scale)
    whole, fraction = divmod(abs(scaled), scale)
    text = str(Decimal(whole))
    if fraction:
        text += "." + str(fraction).zfill(MAX_DECIMAL_PLACES).rstrip("0")
    return "-" + text if scaled < 0 else text


def _power(base: int, exponent: int) -> int:
    """Raise base to a non-negative exponent, with a limit on the result size."""
    if exponent < 0:
        raise ValueError("negative exponent")
    if abs(base) >= 2 and exponent * base.bit_length() > _MAX_POWER_BITS:
        raise ValueError("the power is too large")
    return base**exponent


def _validate_operators(operators: Mapping[str, Operator]) -> None:
    """Reject bad symbols, bad precedences and mixed grouping at one level."""
    grouping: dict[int, bool] = {}
    for symbol, operator in operators.items():
        if len(symbol) != 1 or symbol in _DIGITS or symbol in "()" or symbol.isspace():
            raise ValueError(f"invalid operator symbol {symbol!r}")
        if operator.precedence < 1:
            raise ValueError(f"invalid precedence for {symbol!r}")
        known = grouping.setdefault(operator.precedence, operator.right_associative)
        if known != operator.right_associative:
            raise ValueError(f"mixed grouping at precedence {operator.precedence}")


_BASIC_OPERATORS: dict[str, Operator] = {
    "+": Operator(1, lambda left, right: left + right),
    "-": Operator(1, lambda left, right: left - right),
    "*": Operator(2, lambda left, right: left * right),
    "/": Operator(2, _truncating_divide),
}
_POWER_OPERATORS: dict[str, Operator] = {
    **_BASIC_OPERATORS,
    "^": Operator(4, _power, right_associative=True),
}
