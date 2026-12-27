"""c017: smallest missing values (MEX) reachable with at most one increment."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

_ASCII_DIGITS = frozenset("0123456789")


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _count_values(blocks: Sequence[int]) -> List[int]:
    """Validate the blocks and count the copies of each value.

    The list has n + 1 slots. Slot n stays 0, so every scan for a missing
    value stops inside the list.
    """
    n = len(blocks)
    if n == 0:
        raise ValueError("at least one block is needed")
    counts = [0] * (n + 1)
    for value in blocks:
        # A negative value would index from the end of the list.
        if not _is_plain_int(value) or not 0 <= value < n:
            raise ValueError(f"block value {value!r} is not an integer in [0, {n})")
        counts[value] += 1
    return counts


def _first_missing(counts: Sequence[int], start: int) -> int:
    """Return the smallest value >= start that has no copies."""
    value = start
    while counts[value] > 0:
        value += 1
    return value


def _raised_mex(counts: Sequence[int], mex: int) -> Optional[int]:
    """Return the MEX after filling the hole at mex, or None if it cannot be filled.

    Only a spare copy of mex - 1 can fill the hole. The cap needs no check:
    a spare copy means at least mex + 1 blocks, so mex - 1 < n - 1.
    """
    if mex >= 1 and counts[mex - 1] >= 2:
        return _first_missing(counts, mex + 1)
    return None


def findValidSizes(memoryBlocks: Sequence[int]) -> List[int]:  # noqa: N802
    """Return, in ascending order, every MEX that zero or one change can produce.

    A change raises one block by 1, and only a block below n - 1 may be raised.
    Raise ValueError for an empty input or a value outside [0, n).
    """
    counts = _count_values(memoryBlocks)
    n = len(memoryBlocks)
    mex = _first_missing(counts, 0)

    # Raising the only copy of x < mex leaves x as the new smallest hole.
    # The value n - 1 is at the cap, so it is skipped.
    answer = [x for x in range(min(mex, n - 1)) if counts[x] == 1]
    answer.append(mex)
    higher = _raised_mex(counts, mex)
    if higher is not None:
        answer.append(higher)
    return answer


def valid_sizes_by_presence(blocks: Sequence[int]) -> List[int]:
    """Return, in ascending order, every size k for which the values
    0, 1, ..., k - 1 can all be present after zero or one change.

    Raise ValueError for an empty input or a value outside [0, n).
    """
    counts = _count_values(blocks)
    mex = _first_missing(counts, 0)
    higher = _raised_mex(counts, mex)
    largest = mex if higher is None else higher
    return list(range(largest + 1))


def _parse_number(token: str) -> int:
    # int() also accepts signs, underscores and non-ASCII digits.
    if not token or any(char not in _ASCII_DIGITS for char in token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def solve(text: str, by_presence: bool = False) -> str:
    """Read n and then n block values, and return the answers one per line.

    Use the definition of findValidSizes, or the definition of
    valid_sizes_by_presence when by_presence is true. The returned text has no
    newline at the end. Raise ValueError for malformed input.
    """
    numbers = [_parse_number(token) for token in text.split()]
    if not numbers:
        raise ValueError("the input is empty")
    n, blocks = numbers[0], numbers[1:]
    if len(blocks) != n:
        raise ValueError(f"expected {n} block values, got {len(blocks)}")
    answer = valid_sizes_by_presence(blocks) if by_presence else findValidSizes(blocks)
    return "\n".join(map(str, answer))


def change_for_each_value(blocks: Sequence[int]) -> Dict[int, Optional[int]]:
    """Map each reachable MEX to a choice that produces it.

    The choice is None for doing nothing, or the index of the block to raise.
    The original MEX maps to None, and every other MEX maps to the smallest
    index that works. Raise ValueError as findValidSizes does.
    """
    counts = _count_values(blocks)
    mex = _first_missing(counts, 0)
    higher = _raised_mex(counts, mex)

    first_index: Dict[int, int] = {}
    for index, value in enumerate(blocks):
        first_index.setdefault(value, index)

    changes: Dict[int, Optional[int]] = {}
    for value in findValidSizes(blocks):
        if value == mex:
            changes[value] = None
        elif value == higher:
            changes[value] = first_index[mex - 1]
        else:
            changes[value] = first_index[value]
    return changes


def choices_per_value(blocks: Sequence[int]) -> Dict[int, int]:
    """Map each reachable MEX to the number of choices that produce it.

    Doing nothing is one choice, and each block that may be raised is one more.
    Raise ValueError as findValidSizes does.
    """
    counts = _count_values(blocks)
    n = len(blocks)
    mex = _first_missing(counts, 0)
    higher = _raised_mex(counts, mex)

    total = 1 + n - counts[n - 1]  # blocks at n - 1 cannot be raised
    result = {value: 1 for value in findValidSizes(blocks)}
    if higher is not None:
        result[higher] = counts[mex - 1]
    # Every remaining choice leaves the MEX as it was.
    result[mex] = total - sum(c for value, c in result.items() if value != mex)
    return result


def largest_value_with_budget(blocks: Sequence[int], budget: int) -> int:
    """Return the largest MEX reachable with at most budget changes.

    Each change raises one block below n - 1 by 1, and a block may be raised
    more than once. Raise ValueError for bad blocks or a budget that is not a
    non-negative integer.
    """
    counts = _count_values(blocks)
    if not _is_plain_int(budget) or budget < 0:
        raise ValueError("budget must be a non-negative integer")

    spare: List[int] = []  # spare copies, with the largest value on top
    for value in range(len(blocks)):
        if counts[value] == 0:
            if not spare:
                return value
            budget -= value - spare.pop()
            if budget < 0:
                return value
        else:
            spare.extend([value] * (counts[value] - 1))
    return len(blocks)


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
