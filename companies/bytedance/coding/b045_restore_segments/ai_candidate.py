"""Split a digit string into dotted segments, with IPv4 addresses as the main case.

restore_ip_addresses(digits)               every valid IPv4 address, by backtracking
split_into_segments(digits, k, max_value)  every split into k segments, as a list
iter_splits(digits, k, max_value)          the same splits, produced one at a time
count_splits(digits, k, max_value)         the number of splits, in O(n * k) table steps

Results are ordered by the length of the first segment, then the second, and so on,
with shorter segments first. The general functions use loops and tables, so a large k
does not depend on the recursion limit.
"""
from __future__ import annotations

from typing import Iterator, List, Optional

SEGMENTS = 4
MAX_OCTET = 255


def _is_valid_text(digits: str) -> bool:
    """Return True when digits is not empty and holds only decimal digits."""
    return digits.isdigit()


def restore_ip_addresses(digits: str) -> List[str]:
    """Return every valid IPv4 address that uses all of digits in the original order."""
    n = len(digits)
    if n < SEGMENTS or n > 3 * SEGMENTS or not _is_valid_text(digits):
        return []

    results: List[str] = []
    path: List[str] = []

    def backtrack(start: int) -> None:
        remaining = SEGMENTS - len(path)
        if remaining == 0:
            if start == n:
                results.append(".".join(path))
            return
        if not remaining <= n - start <= 3 * remaining:
            return
        for length in range(1, 4):
            segment = digits[start:start + length]
            if len(segment) < length:
                break
            if length > 1 and segment[0] == "0":
                break
            if int(segment) > MAX_OCTET:
                break
            path.append(segment)
            backtrack(start + length)
            path.pop()

    backtrack(0)
    return results


def _validate(k: int, max_value: Optional[int]) -> None:
    """Raise ValueError for a segment count or a value limit that makes no sense."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if max_value is not None and max_value < 0:
        raise ValueError("max_value must not be negative")


def _furthest_ends(digits: str, max_value: Optional[int]) -> List[int]:
    """Return, for each start i, the largest end for which digits[i:end] is a valid segment.

    Every end from i + 1 up to that value is valid too. An entry equal to i means that
    no segment can start at i.
    """
    n = len(digits)
    # A limit with more than n digits can never be exceeded, so it is dropped.
    limit = str(max_value) if max_value and max_value < 10 ** n else None
    furthest: List[int] = []
    for i in range(n):
        if digits[i] == "0":
            furthest.append(i + 1)
        elif limit is None:
            furthest.append(n)
        else:
            end = i + len(limit)
            # Strings of equal length without leading zeros compare like numbers.
            if end > n or digits[i:end] > limit:
                end -= 1
            furthest.append(min(end, n))
    return furthest


def iter_splits(digits: str, k: int, max_value: Optional[int] = MAX_OCTET) -> Iterator[str]:
    """Return an iterator over every split of digits into k valid segments.

    max_value=None removes the value limit. Bad arguments raise ValueError at the call.
    """
    _validate(k, max_value)
    if k > len(digits) or not _is_valid_text(digits):
        return iter(())
    return _walk(digits, k, _furthest_ends(digits, max_value))


def _walk(digits: str, k: int, furthest: List[int]) -> Iterator[str]:
    """Yield the splits in order and visit only prefixes that lead to a result."""
    n = len(digits)
    unreachable = n + 1

    # next_cut[r][p] is the first position q >= p where digits[q:] splits into r segments.
    next_cut: List[List[int]] = [[n] * (n + 1) + [unreachable]]
    for _ in range(k - 1):
        previous = next_cut[-1]
        row = [unreachable] * (n + 2)
        for p in range(n - 1, -1, -1):
            row[p] = p if previous[p + 1] <= furthest[p] else row[p + 1]
        next_cut.append(row)

    starts = [0]
    position = 1
    while starts:
        remaining = k - len(starts)
        cut = next_cut[remaining][position]
        if cut > furthest[starts[-1]]:
            position = starts.pop() + 1
            continue
        if remaining == 0:
            bounds = starts + [n]
            yield ".".join(digits[a:b] for a, b in zip(bounds, bounds[1:]))
        else:
            starts.append(cut)
        position = cut + 1


def split_into_segments(digits: str, k: int, max_value: Optional[int] = MAX_OCTET) -> List[str]:
    """Return every split of digits into k valid segments, joined by dots."""
    return list(iter_splits(digits, k, max_value))


def count_splits(digits: str, k: int, max_value: Optional[int] = MAX_OCTET) -> int:
    """Return the number of splits without building any of them."""
    _validate(k, max_value)
    n = len(digits)
    if k > n or not _is_valid_text(digits):
        return 0
    furthest = _furthest_ends(digits, max_value)

    # ways[i] is the number of splits of digits[i:] into the segments handled so far.
    ways = [0] * n + [1]
    for _ in range(k):
        ways = [sum(ways[i + 1:furthest[i] + 1]) for i in range(n)] + [0]
    return ways[0]
