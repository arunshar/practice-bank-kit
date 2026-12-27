"""b045: list every valid IPv4 address hidden in a digit string.

restore_ip_addresses is the base answer and the version to write in the interview.
split_into_segments answers the general-k follow-up, with an optional value limit.
iter_splits yields the same results one at a time, and count_splits only counts them.

The base function recurses at most 4 levels below its first call. The general
functions are iterative, so a large k cannot hit Python's recursion limit.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Optional

ASCII_DIGITS = frozenset("0123456789")
IPV4_SEGMENTS = 4
IPV4_MAX_VALUE = 255


def has_only_ascii_digits(text: str) -> bool:
    """str.isdigit also accepts digits of other scripts, so compare with the ten ASCII digits."""
    return all(ch in ASCII_DIGITS for ch in text)


# ---------------------------------------------------------------------------
# Base problem: exactly four segments, each from 0 to 255
# ---------------------------------------------------------------------------

def restore_ip_addresses(digits: str) -> list[str]:
    """Return every IPv4 address that uses all characters of digits once and in order.

    Addresses with a shorter first segment come first, then a shorter second one, and so on.
    """
    n = len(digits)
    if not IPV4_SEGMENTS <= n <= 3 * IPV4_SEGMENTS or not has_only_ascii_digits(digits):
        return []

    addresses: list[str] = []
    parts: list[str] = []  # the segments chosen so far

    def extend(start: int) -> None:
        segments_left = IPV4_SEGMENTS - len(parts)
        chars_left = n - start
        # Each segment takes 1 to 3 characters, so too few or too many cannot work.
        if not segments_left <= chars_left <= 3 * segments_left:
            return
        if segments_left == 0:  # the check above proves that no character is left
            addresses.append(".".join(parts))
            return
        for end in range(start + 1, min(start + 3, n) + 1):
            segment = digits[start:end]
            if (len(segment) > 1 and segment[0] == "0") or int(segment) > IPV4_MAX_VALUE:
                break  # a longer segment from the same start breaks the same rule
            parts.append(segment)
            extend(end)
            parts.pop()

    extend(0)
    return addresses


# ---------------------------------------------------------------------------
# Variants: k segments, with a value limit or without one
# ---------------------------------------------------------------------------

def _check_arguments(k: int, max_value: Optional[int]) -> None:
    if k < 1:
        raise ValueError("k must be at least 1")
    if max_value is not None and max_value < 0:
        raise ValueError("max_value must be None or at least 0")


def _longest_ends(digits: str, max_value: Optional[int]) -> list[int]:
    """For each start i, return the largest end such that digits[i:end] is a valid segment.

    Every shorter segment from i is valid too, so the valid ends are exactly
    i + 1 to longest[i]. The value i means that no segment can start there.
    """
    n = len(digits)
    if max_value is not None and max_value.bit_length() > 4 * n:
        max_value = None  # it is at least 16 ** n, so no text of n digits can exceed it
    limit = None if max_value is None else str(max_value)
    longest: list[int] = []
    for i, ch in enumerate(digits):
        if ch == "0":
            longest.append(i + 1)  # only the single character "0" is allowed
        elif limit is None:
            longest.append(n)
        else:
            width = len(limit)
            # Two numbers of equal length and no leading zero compare like strings.
            if i + width <= n and digits[i:i + width] <= limit:
                longest.append(i + width)
            else:
                longest.append(min(i + width - 1, n))
    return longest


def iter_splits(digits: str, k: int, max_value: Optional[int] = IPV4_MAX_VALUE) -> Iterator[str]:
    """Yield every split of digits into k valid segments, joined by dots, shorter first.

    max_value=None removes the value limit and keeps only the leading-zero rule.
    The arguments are checked at the call, before the first item is requested.
    """
    _check_arguments(k, max_value)
    n = len(digits)
    if k > n or not has_only_ascii_digits(digits):
        return iter(())
    return _generate(digits, k, _longest_ends(digits, max_value))


def _generate(digits: str, k: int, longest: list[int]) -> Iterator[str]:
    n = len(digits)
    none = n + 1  # larger than every real position, so it fails every "<= longest" test

    # next_ok[r][j] is the smallest position p >= j such that digits[p:] splits into
    # exactly r valid segments, or none. With it, the search never enters a dead end.
    next_ok: list[list[int]] = [[n] * (n + 1) + [none]]  # r = 0 works only at p = n
    for _ in range(1, k):
        shorter = next_ok[-1]
        row = [none] * (n + 2)
        for j in range(n - 1, -1, -1):
            row[j] = j if shorter[j + 1] <= longest[j] else row[j + 1]
        next_ok.append(row)

    starts = [0]   # the start of each open segment, and the last one is the current segment
    candidate = 1  # the smallest end that is still untried for the current segment
    while starts:
        segments_after = k - len(starts)
        end = next_ok[segments_after][candidate]
        if end > longest[starts[-1]]:
            candidate = starts.pop() + 1  # go back and move the end of the previous segment
        elif segments_after == 0:
            bounds = starts + [n]
            yield ".".join(digits[a:b] for a, b in zip(bounds, bounds[1:]))
            candidate = end + 1
        else:
            starts.append(end)
            candidate = end + 1


def split_into_segments(digits: str, k: int, max_value: Optional[int] = IPV4_MAX_VALUE) -> list[str]:
    """Return every split of digits into k valid segments as a list."""
    return list(iter_splits(digits, k, max_value))


def count_splits(digits: str, k: int, max_value: Optional[int] = IPV4_MAX_VALUE) -> int:
    """Return how many splits exist, without building them, in O(n * k) table steps."""
    _check_arguments(k, max_value)
    n = len(digits)
    if k > n or not has_only_ascii_digits(digits):
        return 0
    longest = _longest_ends(digits, max_value)
    ways = [0] * n + [1]  # ways[i] counts the splits of digits[i:] into r segments, r = 0 here
    for _ in range(k):
        # suffix[i] is the sum of ways[i:], so any range of ends is one subtraction.
        suffix = [0] * (n + 2)
        for i in range(n, -1, -1):
            suffix[i] = suffix[i + 1] + ways[i]
        ways = [suffix[i + 1] - suffix[longest[i] + 1] for i in range(n)] + [0]
    return ways[0]
