"""i011: Insert operators between numbers to hit a target.

Two input forms (a digit string and a list of numbers) and two evaluation
rules (strict left to right and normal precedence) give the four functions here.
"""

from __future__ import annotations

from typing import List, Sequence, Set

_ASCII_DIGITS = "0123456789"


def _check_target(target: int) -> None:
    if isinstance(target, bool) or not isinstance(target, int):
        raise ValueError("target must be an integer")


def _check_digit_string(num: str) -> None:
    # str.isdigit() would accept characters such as a superscript two.
    if not isinstance(num, str) or any(ch not in _ASCII_DIGITS for ch in num):
        raise ValueError("num must be a string of the digits 0 to 9")


def _check_numbers(numbers: Sequence[int]) -> None:
    for x in numbers:
        if isinstance(x, bool) or not isinstance(x, int):
            raise ValueError("every number must be an integer")


def left_to_right_expressions(num: str, target: int) -> List[str]:
    """Return every expression over the digits of num whose value is target.

    Between two neighboring digits, place +, - or *, or place nothing so that
    they join into one operand. A joined operand may not start with 0.
    Operators apply strictly left to right, so "2+3*2" is 10.
    The result has no spaces, no duplicates, and may be in any order.
    An empty num gives an empty list. Bad input raises ValueError.
    """
    _check_digit_string(num)
    _check_target(target)
    n = len(num)
    found: List[str] = []
    tokens: List[str] = []  # operands and operators chosen so far

    def extend(start: int, value: int) -> None:
        """tokens spells num[:start], and its value is `value`."""
        if start == n:
            if value == target:
                found.append("".join(tokens))
            return
        operand = 0
        for end in range(start, n):
            if end > start and num[start] == "0":
                break  # "0" is a legal operand, but "05" is not
            operand = operand * 10 + int(num[end])
            text = num[start : end + 1]
            if start == 0:  # the first operand has no operator before it
                choices = (("", operand),)
            else:
                choices = (
                    ("+", value + operand),
                    ("-", value - operand),
                    ("*", value * operand),
                )
            for op, new_value in choices:
                tokens.append(op + text)
                extend(end + 1, new_value)
                tokens.pop()

    if n:
        extend(0, 0)
    return found


def precedence_expressions(num: str, target: int) -> List[str]:
    """Return every expression over the digits of num whose value is target.

    The placement rules match left_to_right_expressions, but * binds tighter
    than + and -, so "2+3*2" is 8.
    The result has no spaces, no duplicates, and may be in any order.
    An empty num gives an empty list. Bad input raises ValueError.
    """
    _check_digit_string(num)
    _check_target(target)
    n = len(num)
    found: List[str] = []
    tokens: List[str] = []

    def extend(start: int, total: int, last_term: int) -> None:
        """total is the value so far, and last_term is its final signed product."""
        if start == n:
            if total == target:
                found.append("".join(tokens))
            return
        operand = 0
        for end in range(start, n):
            if end > start and num[start] == "0":
                break
            operand = operand * 10 + int(num[end])
            text = num[start : end + 1]
            if start == 0:
                choices = (("", operand, operand),)
            else:
                product = last_term * operand
                choices = (
                    ("+", total + operand, operand),
                    ("-", total - operand, -operand),
                    # Take the last term back out, then add it multiplied.
                    ("*", total - last_term + product, product),
                )
            for op, new_total, new_last in choices:
                tokens.append(op + text)
                extend(end + 1, new_total, new_last)
                tokens.pop()

    if n:
        extend(0, 0, 0)
    return found


def can_reach_left_to_right(numbers: Sequence[int], target: int) -> bool:
    """Return True when some choice of + and * between the numbers hits target.

    The numbers keep their order, all of them are used, and none are joined.
    Operators apply strictly left to right. An empty list gives False.
    A value that is not an integer raises ValueError.
    """
    _check_numbers(numbers)
    _check_target(target)
    if not numbers:
        return False
    # `needed` holds the values that the prefix ending just before the numbers
    # already handled must have for the whole expression to equal target.
    needed: Set[int] = {target}
    for i in range(len(numbers) - 1, 0, -1):
        x = numbers[i]
        earlier = {v - x for v in needed}  # the operator before x is +
        if x == 0:
            if 0 in needed:
                return True  # any prefix times 0 is 0
        else:  # the operator before x is *
            earlier.update(v // x for v in needed if v % x == 0)
        needed = earlier
    return numbers[0] in needed


def precedence_list_expressions(numbers: Sequence[int], target: int) -> List[str]:
    """Return every expression made with + and * whose value is target.

    The numbers keep their order, all of them are used, and none are joined.
    * binds tighter than +. A negative number is written in parentheses, as in
    "2*(-3)". The result has no spaces, no duplicates, and may be in any order.
    An empty list gives an empty list. A value that is not an integer raises
    ValueError.
    """
    _check_numbers(numbers)
    _check_target(target)
    n = len(numbers)
    if n == 0:
        return []
    texts = [str(x) if x >= 0 else f"({x})" for x in numbers]
    found: List[str] = []
    tokens: List[str] = [texts[0]]

    def extend(index: int, total: int, last_term: int) -> None:
        if index == n:
            if total == target:
                found.append("".join(tokens))
            return
        x = numbers[index]
        product = last_term * x
        for op, new_total, new_last in (
            ("+", total + x, x),
            ("*", total - last_term + product, product),
        ):
            tokens.append(op + texts[index])
            extend(index + 1, new_total, new_last)
            tokens.pop()

    extend(1, numbers[0], numbers[0])
    return found
