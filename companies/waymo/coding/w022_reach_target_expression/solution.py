"""w022: build an arithmetic expression that equals a target."""

from typing import Dict, List, Optional, Sequence, Tuple

# Maps each value that a group of numbers can make to one expression for it.
_Reachable = Dict[int, str]


def _check_input(numbers: Sequence[int], target: int) -> None:
    """Reject an empty list and any value that is not a plain integer."""
    if len(numbers) == 0:
        raise ValueError("numbers must hold at least one integer")
    for value in [*numbers, target]:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"expected an integer, got {value!r}")


def _leaf(value: int) -> str:
    """Write one input number, with parentheses around a negative one."""
    return f"({value})" if value < 0 else str(value)


def _merge(left: _Reachable, right: _Reachable, into: _Reachable) -> None:
    """Add every value of (left op right) to `into`, keeping the first expression."""
    for x, x_text in left.items():
        for y, y_text in right.items():
            for value, op in ((x + y, "+"), (x - y, "-"), (x * y, "*")):
                if value not in into:
                    into[value] = f"({x_text} {op} {y_text})"


def _close(left: _Reachable, right: _Reachable, target: int) -> Optional[str]:
    """Find x in left and y in right with (x op y) == target.

    For a known x, each operator fixes the y that is needed, so one lookup per
    operator replaces the scan over all of `right`.
    """
    for x, x_text in left.items():
        if target - x in right:  # x + y == target
            return f"{x_text} + {right[target - x]}"
        if x - target in right:  # x - y == target
            return f"{x_text} - {right[x - target]}"
        if x == 0:
            if target == 0:  # 0 * y == 0 holds for any y
                return f"{x_text} * {next(iter(right.values()))}"
        elif target % x == 0 and target // x in right:  # x * y == target
            return f"{x_text} * {right[target // x]}"
    return None


def find_expression(numbers: Sequence[int], target: int) -> Optional[str]:
    """Return an expression that equals target and keeps the numbers in order.

    The expression uses every number exactly once, in the given order, joined by
    the binary operators +, - and *, with parentheses where needed. A negative
    input appears as (-3). Return None when no such expression exists.
    Raise ValueError for an empty input or for a value that is not an integer.
    """
    _check_input(numbers, target)
    n = len(numbers)
    if n == 1:
        return _leaf(numbers[0]) if numbers[0] == target else None

    # table[i, j] covers numbers[i:j]. Shorter ranges are filled first.
    table: Dict[Tuple[int, int], _Reachable] = {
        (i, i + 1): {numbers[i]: _leaf(numbers[i])} for i in range(n)
    }
    for length in range(2, n):
        for i in range(n - length + 1):
            j = i + length
            reachable: _Reachable = {}
            for k in range(i + 1, j):
                _merge(table[i, k], table[k, j], reachable)
            table[i, j] = reachable

    # The full range needs one witness for the target, not all of its values.
    for k in range(1, n):
        found = _close(table[0, k], table[k, n], target)
        if found is not None:
            return found
    return None


def find_expression_any_order(numbers: Sequence[int], target: int) -> Optional[str]:
    """Return an expression that equals target, with the numbers in any order.

    The expression uses every number exactly once, so a value that is given twice
    appears twice. The other rules match find_expression. Return None when no
    such expression exists. Raise ValueError for an empty input or for a value
    that is not an integer.
    """
    _check_input(numbers, target)
    n = len(numbers)
    if n == 1:
        return _leaf(numbers[0]) if numbers[0] == target else None

    # Sorting makes equal groups of values share one key, even when they come
    # from different positions.
    ordered: List[int] = sorted(numbers)
    full = (1 << n) - 1
    keys = [
        tuple(ordered[i] for i in range(n) if mask >> i & 1)
        for mask in range(full + 1)
    ]
    table: Dict[Tuple[int, ...], _Reachable] = {
        (value,): {value: _leaf(value)} for value in ordered
    }

    # Every proper part of a mask is a smaller integer, so it is ready in time.
    for mask in range(1, full):
        if keys[mask] in table:
            continue
        reachable: _Reachable = {}
        part = (mask - 1) & mask
        while part:
            # Each split comes up twice with its sides swapped, which covers
            # both x - y and y - x.
            _merge(table[keys[part]], table[keys[mask ^ part]], reachable)
            part = (part - 1) & mask
        table[keys[mask]] = reachable

    for part in range(1, full):
        found = _close(table[keys[part]], table[keys[full ^ part]], target)
        if found is not None:
            return found
    return None
