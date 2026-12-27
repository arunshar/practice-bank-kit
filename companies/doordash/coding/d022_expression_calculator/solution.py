"""d022: evaluate an arithmetic expression given as a string."""

from fractions import Fraction
from typing import Callable, Iterator, List, Optional, Union

Token = Union[int, str]
Number = Union[int, Fraction]

_DIGITS = frozenset("0123456789")  # str.isdigit would also accept other scripts
_OPERATORS = {
    "+": "+",
    "-": "-", "\u2212": "-",
    "*": "*", "\u00d7": "*",
    "/": "/", "\u00f7": "/",
}


def calculate(expression: str) -> int:
    """Return the integer value of an expression without parentheses.

    The operators are add, subtract, multiply and divide. Multiply and divide
    come first, and equal ranks run from left to right. Division drops the
    fraction. Numbers have no sign of their own. Raise ValueError for a
    malformed expression and ZeroDivisionError for a division by zero.
    """
    total = 0        # sum of the terms that are finished
    sign = 1         # sign of the term that is still open
    term = 0         # value of the term that is still open
    pending = ""     # "*" or "/" waiting for its right side, or "" at a term start
    need_number = True

    for token in _tokens(expression):
        if isinstance(token, int):
            if not need_number:
                raise ValueError("two numbers without an operator between them")
            if pending == "*":
                term *= token
            elif pending == "/":
                term = _divide_toward_zero(term, token)
            else:
                term = token
            need_number = False
        elif token in ("(", ")"):
            raise ValueError("parentheses are not supported")
        else:
            if need_number:
                raise ValueError(f"operator {token!r} has no number before it")
            if token in ("+", "-"):
                total += sign * term  # nothing later can change this term
                sign = 1 if token == "+" else -1
                pending = ""
            else:
                pending = token
            need_number = True

    if need_number:
        raise ValueError("the expression is empty or ends with an operator")
    return total + sign * term


def calculate_exact(expression: str) -> Fraction:
    """Return the exact value of an expression without parentheses.

    The accepted strings, the order of operations and the errors match
    calculate, but division keeps the fraction.
    """
    return Fraction(_evaluate(expression, divide=Fraction))


def calculate_signed(expression: str) -> int:
    """Return the integer value when each number may have one sign of its own.

    The sign is a "+" or a "-" in front of the number. Division drops the
    fraction, so it rounds toward zero. There are no parentheses. Raise
    ValueError for a malformed expression and ZeroDivisionError for a division
    by zero.
    """
    return int(_evaluate(expression, divide=_divide_toward_zero, signs=True))


def calculate_with_parentheses(expression: str) -> int:
    """Return the integer value of an expression that may hold parentheses.

    A group in parentheses can stand wherever a number can, to any depth.
    Division drops the fraction, so it rounds toward zero. Numbers have no sign
    of their own. Raise ValueError for a malformed expression and
    ZeroDivisionError for a division by zero.
    """
    return int(_evaluate(expression, divide=_divide_toward_zero, parentheses=True))


def _tokens(expression: str) -> Iterator[Token]:
    """Yield numbers as int, and operators and parentheses as one character."""
    index = 0
    while index < len(expression):
        char = expression[index]
        if char == " ":
            index += 1
        elif char in _DIGITS:
            end = index + 1
            while end < len(expression) and expression[end] in _DIGITS:
                end += 1
            yield int(expression[index:end])
            index = end
        elif char in _OPERATORS or char in "()":
            yield _OPERATORS.get(char, char)
            index += 1
        else:
            raise ValueError(f"unexpected character {char!r} at position {index}")


def _divide_toward_zero(left: int, right: int) -> int:
    """Divide and drop the fraction. Python's // would round down instead."""
    quotient = abs(left) // abs(right)
    return quotient if (left < 0) == (right < 0) else -quotient


class _Level:
    """The running state of calculate for one level of parentheses."""

    __slots__ = ("total", "sign", "term", "pending")

    def __init__(self) -> None:
        self.total: Number = 0
        self.sign = 1
        self.term: Number = 0
        self.pending = ""

    def add_value(self, value: Number, divide: Callable[..., Number]) -> None:
        if self.pending == "*":
            self.term *= value
        elif self.pending == "/":
            self.term = divide(self.term, value)
        else:
            self.term = value

    def add_operator(self, operator: str) -> None:
        if operator in ("+", "-"):
            self.total = self.result()
            self.sign = 1 if operator == "+" else -1
            self.pending = ""
        else:
            self.pending = operator

    def result(self) -> Number:
        return self.total + self.sign * self.term


def _evaluate(
    expression: str,
    divide: Callable[..., Number],
    signs: bool = False,
    parentheses: bool = False,
) -> Number:
    """Run the same scan as calculate, with the extra grammar switched on."""
    level = _Level()
    outer: List[_Level] = []          # levels that wait for a group to close
    own_sign: Optional[int] = None    # sign read for the next number, if any
    need_value = True

    for token in _tokens(expression):
        if isinstance(token, int):
            if not need_value:
                raise ValueError("two values without an operator between them")
            level.add_value(token if own_sign is None else own_sign * token, divide)
            own_sign = None
            need_value = False
        elif token == "(":
            if not parentheses or not need_value:
                raise ValueError("unexpected opening parenthesis")
            outer.append(level)
            level = _Level()
        elif token == ")":
            if need_value or not outer:
                raise ValueError("unexpected closing parenthesis")
            group = level.result()
            level = outer.pop()
            level.add_value(group, divide)  # a closed group acts as one number
        elif not need_value:
            level.add_operator(token)
            need_value = True
        elif signs and own_sign is None and token in ("+", "-"):
            own_sign = 1 if token == "+" else -1
        else:
            raise ValueError(f"operator {token!r} has no value before it")

    if need_value:
        raise ValueError("the expression is empty or ends too early")
    if outer:
        raise ValueError("an opening parenthesis is never closed")
    return level.result()
