"""Place rest stops on a trail so that the longest stretch is short."""

from __future__ import annotations

from typing import List, Sequence

_ASCII_DIGITS = frozenset("0123456789")


def minimize_longest_hike(times: Sequence[int], k: int) -> int:
    """Return the smallest possible value of the longest stretch when exactly
    k stops cut times into k + 1 non-empty stretches.

    Raise ValueError when times is empty or holds anything but integers of at
    least 1, or when k is not an integer with 0 <= k < len(times).
    """
    _check_positive(times)
    _check_exact_count(k, len(times))
    return _smallest_limit(times, k)


def solve_text(text: str) -> str:
    """Return the answer for text that holds n, k and then n times, all
    separated by whitespace. Raise ValueError when the text is malformed."""
    tokens = text.split()
    if any(not _ASCII_DIGITS.issuperset(token) for token in tokens):
        raise ValueError("every token must be a non-negative integer")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2 or len(numbers) != numbers[0] + 2:
        raise ValueError("expected n, k and then exactly n times")
    return str(minimize_longest_hike(numbers[2:], numbers[1]))


def place_rest_stops(times: Sequence[int], k: int) -> List[int]:
    """Return the k stop positions of one best plan in increasing order.

    Position i means a stop just before times[i]. Any best plan is accepted.
    Raise ValueError in the same cases as minimize_longest_hike.
    """
    limit = minimize_longest_hike(times, k)
    n = len(times)
    stops: List[int] = []
    current = times[0]
    for i in range(1, n):
        # Segments i..n-1 offer n - i gaps from here on. When that equals the
        # number of stops still owed, every remaining gap must take one.
        must_stop = n - i == k - len(stops)
        if must_stop or current + times[i] > limit:
            stops.append(i)
            current = times[i]
        else:
            current += times[i]
    return stops


def minimize_longest_hike_up_to(times: Sequence[int], k: int) -> int:
    """Return the smallest possible value of the longest stretch when at most
    k stops are placed. k may be len(times) or larger.

    Raise ValueError when times is empty or holds anything but integers of at
    least 1, or when k is not an integer of at least 0.
    """
    _check_positive(times)
    if not _is_int(k) or k < 0:
        raise ValueError("k must be an integer of at least 0")
    return _smallest_limit(times, k)


def minimize_largest_sum_any_sign(values: Sequence[int], k: int) -> int:
    """Return the smallest possible value of the largest part sum when exactly
    k cuts divide values into k + 1 non-empty contiguous parts.

    Values may be negative, zero or positive. Raise ValueError when values is
    empty or holds a non-integer, or unless 0 <= k < len(values).
    """
    if not values or not all(_is_int(value) for value in values):
        raise ValueError("values must be a non-empty list of integers")
    _check_exact_count(k, len(values))
    n = len(values)
    prefix = [0]
    for value in values:
        prefix.append(prefix[-1] + value)

    # best[i] is the answer for the first i values with the current cut count.
    best = prefix[:]
    for cuts in range(1, k + 1):
        # Going right to left keeps best[p] at the previous cut count.
        for i in range(n, cuts, -1):
            best[i] = min(
                max(best[p], prefix[i] - prefix[p]) for p in range(cuts, i)
            )
    return best[n]


def _smallest_limit(times: Sequence[int], k: int) -> int:
    """Binary search the smallest limit that needs at most k stops."""
    low, high = max(times), sum(times)  # high needs no stop, so it works.
    while low < high:
        middle = (low + high) // 2
        if _stops_needed(times, middle) <= k:
            high = middle
        else:
            low = middle + 1
    return low


def _stops_needed(times: Sequence[int], limit: int) -> int:
    """Count the fewest stops that keep every stretch within limit.

    The caller guarantees limit >= max(times).
    """
    stops = 0
    current = 0
    for time in times:
        if current + time > limit:
            stops += 1
            current = time
        else:
            current += time
    return stops


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_positive(times: Sequence[int]) -> None:
    if not times or not all(_is_int(time) and time >= 1 for time in times):
        raise ValueError("times must be a non-empty list of integers >= 1")


def _check_exact_count(k: int, n: int) -> None:
    if not _is_int(k) or not 0 <= k < n:
        raise ValueError("k must be an integer with 0 <= k < n")
