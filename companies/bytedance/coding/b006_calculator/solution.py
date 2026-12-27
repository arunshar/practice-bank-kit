"""b006: evaluate an integer expression, with and without parentheses.

Public functions
    calculate(s)                 + - * / with nested parentheses and signs (base problem)
    calculate_no_parentheses(s)  the warm-up version, one scan and O(1) extra space
    calculate_with_power(s)      adds ^ as a right-associative exponent

Rules shared by all three
    * Division drops the fraction, so it rounds toward zero.
    * A + or - where an operand is expected is a sign, so "3+ -2" is 1.
    * The space character is ignored between tokens and is illegal inside a number.
    * Malformed text raises ValueError. A zero divisor raises ZeroDivisionError.
    * No function recurses, so nesting depth is not bound by Python's recursion limit.
"""

from typing import List, Tuple

DIGITS = "0123456789"  # str.isdigit also accepts non-ASCII digits, so it is not used.
MAX_POWER_BITS = 100_000  # Limit for one power, so "9^9^9" fails fast. Products are not limited.


def divide_toward_zero(a: int, b: int) -> int:
    """Return a / b without its fraction. Python's // rounds down, so fix the sign by hand."""
    if b == 0:
        raise ZeroDivisionError("division by zero in the expression")
    quotient = abs(a) // abs(b)
    return quotient if (a < 0) == (b < 0) else -quotient


def _read_number(s: str, start: int) -> Tuple[int, int]:
    """Read the digits that begin at start. Return (value, index just after them)."""
    value = 0
    i = start
    while i < len(s) and s[i] in DIGITS:
        value = value * 10 + ord(s[i]) - ord("0")
        i += 1
    return value, i


def _absorb(total: int, term: int, op: str, value: int) -> Tuple[int, int]:
    """Attach one operand to the running pair (total, term) through the waiting operator.

    The expression read so far is worth total + term. Only term can still change,
    because a later * or / binds to the most recent term and to nothing before it.
    """
    if op == "+":
        return total + term, value
    if op == "-":
        return total + term, -value
    if op == "*":
        return total, term * value
    return total, divide_toward_zero(term, value)


def calculate(s: str) -> int:
    """Evaluate + - * / with nested parentheses and signs.

    Time is O(n) and extra space is O(d) for nesting depth d, counting each
    arithmetic operation as one step.
    """
    # Each frame holds what was unfinished at a "(": total, term, operator, sign.
    frames: List[Tuple[int, int, str, bool]] = []
    total, term, op = 0, 0, "+"
    negative = False  # Sign waiting for the next operand.
    need_operand = True  # True at the start, after an operator, and after "(".
    i = 0

    while i < len(s):
        ch = s[i]
        if ch == " ":
            i += 1
            continue

        if need_operand:
            if ch in DIGITS:
                value, i = _read_number(s, i)
                total, term = _absorb(total, term, op, -value if negative else value)
                negative = False
                need_operand = False
                continue  # _read_number already moved i.
            if ch == "-":
                negative = not negative
            elif ch == "(":
                frames.append((total, term, op, negative))
                total, term, op, negative = 0, 0, "+", False
            elif ch != "+":  # A leading + changes nothing.
                raise ValueError(f"expected a number at index {i}, found {ch!r}")
        elif ch in "+-*/":
            op = ch
            need_operand = True
        elif ch == ")":
            if not frames:
                raise ValueError(f"unmatched ')' at index {i}")
            value = total + term
            total, term, op, negative = frames.pop()
            total, term = _absorb(total, term, op, -value if negative else value)
            negative = False
        else:
            raise ValueError(f"expected an operator at index {i}, found {ch!r}")
        i += 1

    if need_operand:
        raise ValueError("the expression ends where a number is expected")
    if frames:
        raise ValueError("unmatched '('")
    return total + term


def calculate_no_parentheses(s: str) -> int:
    """Evaluate + - * / with signs and no parentheses in O(n) time and O(1) extra space."""
    total, term, op = 0, 0, "+"
    negative = False
    need_operand = True
    i = 0

    while i < len(s):
        ch = s[i]
        if ch == " ":
            i += 1
        elif need_operand and ch in DIGITS:
            value, i = _read_number(s, i)
            total, term = _absorb(total, term, op, -value if negative else value)
            negative = False
            need_operand = False
        elif need_operand and ch in "+-":
            negative ^= ch == "-"
            i += 1
        elif not need_operand and ch in "+-*/":
            op = ch
            need_operand = True
            i += 1
        else:
            raise ValueError(f"unexpected {ch!r} at index {i}")

    if need_operand:
        raise ValueError("the expression ends where a number is expected")
    return total + term


# "neg" is the unary minus. It sits between * and ^, so -2^2 is -(2^2) = -4.
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3, "^": 4}


def _power(base: int, exponent: int) -> int:
    """Return base ^ exponent for an exponent of at least zero, with a size limit."""
    if exponent < 0:
        raise ValueError("a negative exponent does not give an integer in general")
    if abs(base) > 1 and base.bit_length() * exponent > MAX_POWER_BITS:
        raise OverflowError("the power is too large")
    return base**exponent


def _apply_top(values: List[int], operators: List[str]) -> None:
    """Pop one operator and replace its operands by the result."""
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
        values.append(divide_toward_zero(left, right))
    else:
        values.append(_power(left, right))


def calculate_with_power(s: str) -> int:
    """Evaluate + - * / ^ with parentheses and signs, using two stacks (shunting-yard).

    ^ is right-associative, so 2^3^2 is 2^(3^2) = 512. Space is O(n).
    """
    values: List[int] = []
    operators: List[str] = []  # Holds "(", "neg" and the binary operators.
    need_operand = True
    i = 0

    while i < len(s):
        ch = s[i]
        if ch == " ":
            i += 1
            continue

        if need_operand:
            if ch in DIGITS:
                value, i = _read_number(s, i)
                values.append(value)
                need_operand = False
                continue
            if ch == "-":
                operators.append("neg")  # A prefix operator never forces work to its left.
            elif ch == "(":
                operators.append("(")
            elif ch != "+":
                raise ValueError(f"expected a number at index {i}, found {ch!r}")
        elif ch in "+-*/^":
            while operators and operators[-1] != "(":
                waiting = PRECEDENCE[operators[-1]]
                # On a tie the left operator goes first, except for ^.
                if waiting > PRECEDENCE[ch] or (waiting == PRECEDENCE[ch] and ch != "^"):
                    _apply_top(values, operators)
                else:
                    break
            operators.append(ch)
            need_operand = True
        elif ch == ")":
            while operators and operators[-1] != "(":
                _apply_top(values, operators)
            if not operators:
                raise ValueError(f"unmatched ')' at index {i}")
            operators.pop()
        else:
            raise ValueError(f"expected an operator at index {i}, found {ch!r}")
        i += 1

    if need_operand:
        raise ValueError("the expression ends where a number is expected")
    while operators:
        if operators[-1] == "(":
            raise ValueError("unmatched '('")
        _apply_top(values, operators)
    return values[0]
