"""Postfix calculator: the base problem and five variants."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction

_DIGITS = frozenset("0123456789")
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2}


# ---------------------------------------------------------------- helpers

def _is_number(token: str) -> bool:
    """Accept an optional minus sign followed by ASCII digits only."""
    digits = token[1:] if token.startswith("-") else token
    return bool(digits) and all(char in _DIGITS for char in digits)


def _split(expression: str) -> list[str]:
    if not isinstance(expression, str):
        raise ValueError("the expression must be a string")
    return expression.split()


def _checked(tokens: Iterable[str]) -> Iterable[str]:
    """Yield the tokens, and reject a bare string or a token of another type."""
    if isinstance(tokens, str):
        raise ValueError("pass a list of tokens, not one string")
    for position, token in enumerate(tokens, start=1):
        if not isinstance(token, str):
            raise ValueError(f"token {position} is not a string")
        yield token


def _divide(left: int, right: int, division: str) -> int:
    if right == 0:
        raise ZeroDivisionError("division by zero in the expression")
    if division == "floor":
        return left // right
    # Integer arithmetic only: int(left / right) would lose digits.
    quotient = abs(left) // abs(right)
    return quotient if (left < 0) == (right < 0) else -quotient


def _apply(operator: str, left: int, right: int, division: str) -> int:
    if operator == "+":
        return left + right
    if operator == "-":
        return left - right
    if operator == "*":
        return left * right
    return _divide(left, right, division)


def _only_value(stack: list) -> object:
    if len(stack) != 1:
        raise ValueError(f"expected one value at the end, found {len(stack)}")
    return stack[0]


# ----------------------------------------------------------- base problem

def evaluate_postfix(expression: str, division: str = "truncate") -> int:
    """Return the integer value of a whitespace-separated postfix expression.

    division is "truncate" (round toward zero) or "floor" (round down).
    Raise ValueError for an invalid expression or division rule, and
    ZeroDivisionError for a division by zero.
    """
    return evaluate_tokens(_split(expression), division)


# ---------------------------------------- variant 1: tokens and rounding

def evaluate_tokens(tokens: Iterable[str], division: str = "truncate") -> int:
    """Return the integer value of a postfix expression given as tokens.

    The rules and the errors are those of evaluate_postfix.
    """
    if division not in ("truncate", "floor"):
        raise ValueError(f"unknown division rule: {division!r}")
    stack: list[int] = []  # values that no operator has used yet
    for position, token in enumerate(_checked(tokens), start=1):
        if _is_number(token):
            stack.append(int(token))
        elif token in _PRECEDENCE:
            if len(stack) < 2:
                raise ValueError(f"token {position} ({token}) needs two values")
            right = stack.pop()  # the later value comes off first
            left = stack.pop()
            stack.append(_apply(token, left, right, division))
        else:
            raise ValueError(f"token {position} is unknown: {token!r}")
    return _only_value(stack)


# ------------------------------------------------ variant 2: exact values

def evaluate_exact(expression: str) -> Fraction:
    """Return the exact value of a postfix expression, with no rounding.

    The grammar and the errors are those of evaluate_postfix.
    """
    stack: list[Fraction] = []
    for position, token in enumerate(_split(expression), start=1):
        if _is_number(token):
            stack.append(Fraction(int(token)))
            continue
        if token not in _PRECEDENCE:
            raise ValueError(f"token {position} is unknown: {token!r}")
        if len(stack) < 2:
            raise ValueError(f"token {position} ({token}) needs two values")
        right = stack.pop()
        left = stack.pop()
        if token == "+":
            stack.append(left + right)
        elif token == "-":
            stack.append(left - right)
        elif token == "*":
            stack.append(left * right)
        elif right == 0:
            raise ZeroDivisionError("division by zero in the expression")
        else:
            stack.append(left / right)
    return _only_value(stack)


# -------------------------------------------- variant 3: operator table

def evaluate_with_operators(
    tokens: Iterable[str],
    operators: Mapping[str, tuple[int, Callable[..., int]]],
) -> int:
    """Return the value of a postfix expression with caller-defined operators.

    operators maps a name to (operand count, function). The function gets its
    operands in the order in which they appear in the expression. Only the
    operators in the table exist. Raise ValueError for an invalid expression or
    table. An error raised by an operator's function reaches the caller.
    """
    for name, (count, function) in operators.items():
        if not isinstance(name, str) or name.split() != [name] or _is_number(name):
            raise ValueError(f"bad operator name: {name!r}")
        # A count of 0 would make stack[-0:] take the whole list.
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError(f"bad operand count for {name!r}: {count!r}")
        if not callable(function):
            raise ValueError(f"the function for {name!r} is not callable")
    stack: list[int] = []
    for position, token in enumerate(_checked(tokens), start=1):
        if _is_number(token):
            stack.append(int(token))
        elif token in operators:
            count, function = operators[token]
            if len(stack) < count:
                raise ValueError(f"token {position} ({token}) needs {count} values")
            operands = stack[-count:]
            del stack[-count:]
            stack.append(function(*operands))
        else:
            raise ValueError(f"token {position} is unknown: {token!r}")
    return _only_value(stack)


# ------------------------------------- variant 4: interactive calculator

class PostfixCalculator:
    """A calculator that reads one postfix token at a time."""

    def __init__(self) -> None:
        self._stack: list[int] = []

    def enter(self, token: str) -> int:
        """Apply one number or operator and return the most recent value.

        Raise ValueError for a bad token or too few values, and
        ZeroDivisionError for a zero divisor. An error changes nothing.
        """
        if not isinstance(token, str):
            raise ValueError("the token must be a string")
        if _is_number(token):
            self._stack.append(int(token))
        elif token in _PRECEDENCE:
            if len(self._stack) < 2:
                raise ValueError(f"{token} needs two values")
            # Compute first and change the state last, so an error is harmless.
            left, right = self._stack[-2:]
            value = _apply(token, left, right, "truncate")
            self._stack[-2:] = [value]
        else:
            raise ValueError(f"unknown token: {token!r}")
        return self._stack[-1]

    def pending(self) -> list[int]:
        """Return a new list of the values not used yet, oldest first."""
        return list(self._stack)

    def result(self) -> int:
        """Return the value if exactly one is waiting, else raise ValueError."""
        return _only_value(self._stack)

    def clear(self) -> None:
        """Forget every waiting value."""
        self._stack.clear()


# ----------------------------------------- variant 5: ordinary notation

def infix_to_postfix(tokens: Iterable[str]) -> list[str]:
    """Return the postfix tokens of an ordinary expression given as tokens.

    The tokens are numbers, + - * / and parentheses. * and / bind tighter than
    + and -, and equal operators group from the left. Raise ValueError for an
    invalid expression.
    """
    output: list[str] = []
    waiting: list[str] = []  # operators and "(" that are not written yet
    need_value = True  # True when a number or "(" must come next
    for position, token in enumerate(_checked(tokens), start=1):
        if _is_number(token) or token == "(":
            if not need_value:
                raise ValueError(f"token {position} ({token}) needs an operator before it")
            if token == "(":
                waiting.append(token)
            else:
                output.append(token)
                need_value = False
        elif token in _PRECEDENCE or token == ")":
            if need_value:
                raise ValueError(f"token {position} ({token}) needs a value before it")
            if token == ")":
                while waiting and waiting[-1] != "(":
                    output.append(waiting.pop())
                if not waiting:
                    raise ValueError(f"token {position} closes nothing")
                waiting.pop()  # drop the matching "("
            else:
                # >= (not >) makes equal operators group from the left.
                while (
                    waiting
                    and waiting[-1] != "("
                    and _PRECEDENCE[waiting[-1]] >= _PRECEDENCE[token]
                ):
                    output.append(waiting.pop())
                waiting.append(token)
                need_value = True
        else:
            raise ValueError(f"token {position} is unknown: {token!r}")
    if need_value:
        raise ValueError("the expression ends where a value is needed")
    while waiting:
        operator = waiting.pop()
        if operator == "(":
            raise ValueError("a parenthesis is never closed")
        output.append(operator)
    return output
