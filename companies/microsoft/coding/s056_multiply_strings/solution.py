"""Multiply two integers that are given as decimal strings."""

from typing import List

_ASCII_DIGITS = frozenset("0123456789")
_ZERO = ord("0")

# multiply_large works on groups of six digits, stored lowest group first.
_GROUP_DIGITS = 6
_GROUP_BASE = 10 ** _GROUP_DIGITS
# At or below this many groups the direct method is used.
_DIRECT_LIMIT = 32


def _check_digits(text: str) -> None:
    """Raise ValueError unless text is a non-empty string of ASCII digits."""
    if not isinstance(text, str) or not text:
        raise ValueError("expected a non-empty string of digits")
    if any(ch not in _ASCII_DIGITS for ch in text):
        raise ValueError(f"not a string of ASCII digits: {text[:20]!r}")


def multiply_strings(a: str, b: str) -> str:
    """Return the product of two non-negative decimal strings.

    The result has no leading zeros, and zero is "0". Raise ValueError when
    an input is empty or holds anything except the digits 0 to 9.
    """
    _check_digits(a)
    _check_digits(b)

    # An m-digit number times an n-digit number has at most m + n digits.
    # cells[0] is the highest place, so a[i] * b[j] lands on cells[i + j + 1].
    cells = [0] * (len(a) + len(b))
    for i in range(len(a) - 1, -1, -1):
        digit_a = ord(a[i]) - _ZERO
        if digit_a == 0:
            continue  # This row adds nothing.
        carry = 0
        for j in range(len(b) - 1, -1, -1):
            # At most 9 * 9 + 9 + 9 = 99, so the new carry is at most 9.
            total = digit_a * (ord(b[j]) - _ZERO) + cells[i + j + 1] + carry
            carry, cells[i + j + 1] = divmod(total, 10)
        # No earlier row reached cells[i], so it is still 0 here.
        cells[i] = carry

    return "".join(map(str, cells)).lstrip("0") or "0"


def multiply_signed(a: str, b: str) -> str:
    """Return the product of two decimal strings that may start with one "-".

    The result starts with "-" only when it is below zero, so "-0" is never
    returned. Raise ValueError for any other sign or character, for an empty
    string, and for a "-" with no digits after it.
    """
    if not isinstance(a, str) or not isinstance(b, str):
        raise ValueError("expected two strings")
    negative_a, negative_b = a.startswith("-"), b.startswith("-")
    product = multiply_strings(a[negative_a:], b[negative_b:])
    if negative_a != negative_b and product != "0":
        return "-" + product
    return product


def multiply_large(a: str, b: str) -> str:
    """Return the same result as multiply_strings, for very long inputs.

    The input rules, the output format and the errors are the same.
    """
    _check_digits(a)
    _check_digits(b)
    groups = _multiply_groups(_to_groups(a), _to_groups(b))
    if not groups:
        return "0"
    # The highest group is printed as it is. The others keep their zeros.
    parts = [str(groups[-1])]
    parts.extend(str(g).zfill(_GROUP_DIGITS) for g in reversed(groups[:-1]))
    return "".join(parts)


def _to_groups(text: str) -> List[int]:
    """Split digits into base 10**6 groups, lowest first, zero as []."""
    groups = [
        int(text[max(0, end - _GROUP_DIGITS):end])
        for end in range(len(text), 0, -_GROUP_DIGITS)
    ]
    return _trim(groups)


def _trim(groups: List[int]) -> List[int]:
    """Drop zero groups from the high end, in place, and return the list."""
    while groups and groups[-1] == 0:
        groups.pop()
    return groups


def _add_groups(x: List[int], y: List[int]) -> List[int]:
    """Return x + y as groups."""
    if len(x) < len(y):
        x, y = y, x
    result = []
    carry = 0
    for i, value in enumerate(x):
        total = value + carry + (y[i] if i < len(y) else 0)
        carry, low = divmod(total, _GROUP_BASE)
        result.append(low)
    if carry:
        result.append(carry)
    return result


def _multiply_direct(x: List[int], y: List[int]) -> List[int]:
    """Return x * y with one step for each pair of groups."""
    result = [0] * (len(x) + len(y))
    for i, value in enumerate(x):
        carry = 0
        for j, other in enumerate(y):
            total = value * other + result[i + j] + carry
            carry, result[i + j] = divmod(total, _GROUP_BASE)
        result[i + len(y)] = carry
    return _trim(result)


def _multiply_groups(x: List[int], y: List[int]) -> List[int]:
    """Return x * y by Karatsuba's method. The depth is logarithmic."""
    if len(x) < len(y):
        x, y = y, x
    if len(y) <= _DIRECT_LIMIT:
        return _multiply_direct(x, y)

    if len(x) >= 2 * len(y):
        # Very uneven lengths: cut x into pieces as long as y.
        result = [0] * (len(x) + len(y))
        for start in range(0, len(x), len(y)):
            piece = _trim(x[start:start + len(y)])
            _add_at(result, _multiply_groups(piece, y), start, 1)
        return _settle(result)

    half = (len(x) + 1) // 2
    x_low, x_high = _trim(x[:half]), x[half:]
    y_low, y_high = _trim(y[:half]), y[half:]
    low = _multiply_groups(x_low, y_low)
    high = _multiply_groups(x_high, y_high)
    both = _multiply_groups(_add_groups(x_low, x_high),
                            _add_groups(y_low, y_high))

    # both = low + high + the two cross products, so subtract low and high.
    # The spare cells hold the top of `both` until the subtraction cancels it.
    result = [0] * max(len(x) + len(y), half + len(both))
    _add_at(result, low, 0, 1)
    _add_at(result, high, 2 * half, 1)
    _add_at(result, both, half, 1)
    _add_at(result, low, half, -1)
    _add_at(result, high, half, -1)
    return _settle(result)


def _add_at(cells: List[int], groups: List[int], shift: int, sign: int) -> None:
    """Add sign * groups into cells from position shift, with no carrying."""
    for i, value in enumerate(groups, shift):
        cells[i] += sign * value


def _settle(cells: List[int]) -> List[int]:
    """Carry once through cells so that each lies in 0..base-1, then trim.

    Cells may be negative. divmod rounds down, so a negative cell borrows.
    """
    carry = 0
    for i, value in enumerate(cells):
        carry, cells[i] = divmod(value + carry, _GROUP_BASE)
    return _trim(cells)
