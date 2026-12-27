"""Integer expression calculator.

calculate(s)                 + - * / with nested parentheses and signs
calculate_no_parentheses(s)  the same grammar without parentheses, in O(1) extra space
calculate_with_power(s)      adds ^ as a right-associative exponent

All three functions read the text once from left to right through a shared tokenizer.
Division rounds toward zero. Malformed text raises ValueError, and a zero divisor
raises ZeroDivisionError. Nesting is handled with explicit stacks, not recursion.
"""

from typing import Iterator, List, Tuple, Union

Token = Union[int, str]

DIGITS = frozenset("0123456789")
MAX_POWER_BITS = 100_000
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3, "^": 4}


def _tokenize(s: str, symbols: str) -> Iterator[Token]:
    """Yield each number as an int and each symbol as a one-character string."""
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch in DIGITS:
            value = 0
            while i < n and s[i] in DIGITS:
                value = value * 10 + ord(s[i]) - ord("0")
                i += 1
            yield value
            continue
        if ch != " ":
            if ch not in symbols:
                raise ValueError(f"unexpected character {ch!r} at index {i}")
            yield ch
        i += 1


def _divide(a: int, b: int) -> int:
    """Divide and round toward zero."""
    if b == 0:
        raise ZeroDivisionError("division by zero in the expression")
    return int(a / b)


def _combine(total: int, term: int, op: str, value: int) -> Tuple[int, int]:
    """Fold one operand into (total, term), where the running value is total + term."""
    if op == "+":
        return total + term, value
    if op == "-":
        return total + term, -value
    if op == "*":
        return total, term * value
    return total, _divide(term, value)


def calculate(s: str) -> int:
    """Evaluate + - * / with nested parentheses and signs in O(n) time."""
    stack: List[Tuple[int, int, str, bool]] = []
    total, term, op = 0, 0, "+"
    negative = False
    expect_operand = True

    for token in _tokenize(s, "+-*/()"):
        if expect_operand:
            if isinstance(token, int):
                total, term = _combine(total, term, op, -token if negative else token)
                negative = False
                expect_operand = False
            elif token == "(":
                stack.append((total, term, op, negative))
                total, term, op, negative = 0, 0, "+", False
            elif token == "-":
                negative = not negative
            elif token != "+":
                raise ValueError(f"expected an operand, found {token!r}")
        elif token == ")":
            if not stack:
                raise ValueError("unmatched ')'")
            value = total + term
            total, term, op, negative = stack.pop()
            total, term = _combine(total, term, op, -value if negative else value)
        elif isinstance(token, int) or token == "(":
            raise ValueError(f"expected an operator, found {token!r}")
        else:
            op = token
            expect_operand = True

    if expect_operand:
        raise ValueError("the expression ends where an operand is expected")
    if stack:
        raise ValueError("unmatched '('")
    return total + term


def calculate_no_parentheses(s: str) -> int:
    """Evaluate + - * / with signs in O(n) time and O(1) extra space."""
    total, term, op = 0, 0, "+"
    negative = False
    expect_operand = True

    for token in _tokenize(s, "+-*/"):
        if isinstance(token, int):
            if not expect_operand:
                raise ValueError(f"expected an operator, found {token!r}")
            total, term = _combine(total, term, op, -token if negative else token)
            negative = False
            expect_operand = False
        elif not expect_operand:
            op = token
            expect_operand = True
        elif token == "-":
            negative = not negative
        elif token != "+":
            raise ValueError(f"expected an operand, found {token!r}")

    if expect_operand:
        raise ValueError("the expression ends where an operand is expected")
    return total + term


def _power(base: int, exponent: int) -> int:
    """Return base ^ exponent, refusing results that would be too large to build."""
    if exponent < 0:
        raise ValueError("negative exponents are not supported")
    if exponent == 0:
        return 1
    if base in (-1, 0, 1):  # These bases never grow, so the size limit does not apply.
        return base
    if base.bit_length() * exponent > MAX_POWER_BITS:
        raise OverflowError("the power is too large")
    return base**exponent


def _reduce(values: List[int], operators: List[str]) -> None:
    """Apply the operator on top of the stack to the values it needs."""
    op = operators.pop()
    right = values.pop()
    if op == "neg":
        values.append(-right)
        return
    left = values.pop()
    if op == "+":
        values.append(left + right)
    elif op == "-":
        values.append(left - right)
    elif op == "*":
        values.append(left * right)
    elif op == "/":
        values.append(_divide(left, right))
    else:
        values.append(_power(left, right))


def _goes_first(waiting: str, incoming: str) -> bool:
    """Return True if the waiting operator must be applied before the incoming one."""
    if waiting == "(":
        return False
    if incoming == "^":
        return PRECEDENCE[waiting] > PRECEDENCE[incoming]
    return PRECEDENCE[waiting] >= PRECEDENCE[incoming]


def calculate_with_power(s: str) -> int:
    """Evaluate + - * / ^ with parentheses and signs, using the shunting-yard method."""
    values: List[int] = []
    operators: List[str] = []
    expect_operand = True

    for token in _tokenize(s, "+-*/^()"):
        if expect_operand:
            if isinstance(token, int):
                values.append(token)
                expect_operand = False
            elif token == "(":
                operators.append("(")
            elif token == "-":
                operators.append("neg")
            elif token != "+":
                raise ValueError(f"expected an operand, found {token!r}")
        elif token == ")":
            while operators and operators[-1] != "(":
                _reduce(values, operators)
            if not operators:
                raise ValueError("unmatched ')'")
            operators.pop()
        elif isinstance(token, int) or token == "(":
            raise ValueError(f"expected an operator, found {token!r}")
        else:
            while operators and _goes_first(operators[-1], token):
                _reduce(values, operators)
            operators.append(token)
            expect_operand = True

    if expect_operand:
        raise ValueError("the expression ends where an operand is expected")
    while operators:
        if operators[-1] == "(":
            raise ValueError("unmatched '('")
        _reduce(values, operators)
    return values[0]
