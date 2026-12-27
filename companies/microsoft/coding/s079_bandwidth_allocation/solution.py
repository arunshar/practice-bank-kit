"""s079: serve the most requests within a bandwidth limit."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

MAX_WIDE_ENDPOINTS = 40

_ASCII_DIGITS = frozenset("0123456789")


def _check_int(value: object, name: str, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _validate(costs: Sequence[int], gains: Sequence[int], limit: int) -> None:
    """Raise ValueError unless the three inputs form a legal instance."""
    _check_int(limit, "the limit", 0)
    if len(costs) != len(gains):
        raise ValueError("the two lists must have the same length")
    for index, (cost, gain) in enumerate(zip(costs, gains)):
        # A cost of 0 or below would read the wrong table cell.
        _check_int(cost, f"cost {index}", 1)
        _check_int(gain, f"gain {index}", 0)


def get_max_requests(
    bandwidth: Sequence[int], request: Sequence[int], total_bandwidth: int
) -> int:
    """Return the most requests that fit in total_bandwidth units.

    Endpoint i needs bandwidth[i] units and then serves request[i] requests.
    Each endpoint is used at most once. Raise ValueError for lists of
    different lengths, a bandwidth below 1, or a negative or non-integer number.
    """
    return max_total_value(bandwidth, request, total_bandwidth)


def max_total_value(
    weights: Sequence[int], values: Sequence[int], capacity: int
) -> int:
    """Return the largest total value of items that weigh at most capacity.

    Each item can be taken at most once. Raise ValueError for lists of
    different lengths, a weight below 1, or a negative or non-integer number.
    """
    _validate(weights, values, capacity)
    # Capacity beyond the total weight cannot be used.
    capacity = min(capacity, sum(weights))

    # best[c] = largest value of the items processed so far within weight c.
    best = [0] * (capacity + 1)
    for weight, value in zip(weights, values):
        # Go down, so best[c - weight] still describes the earlier items only.
        # The range is empty when the item is heavier than the capacity.
        for c in range(capacity, weight - 1, -1):
            candidate = best[c - weight] + value
            if candidate > best[c]:
                best[c] = candidate
    return best[capacity]


def solve_text(text: str) -> str:
    """Return the answer to the generic form, given as text, as a string.

    The text holds "n capacity" and then n pairs "weight value". Raise
    ValueError when a number is missing, extra or not made of ASCII digits.
    """
    tokens = text.split()
    for token in tokens:
        # int() alone would accept "1_0", "+1" and non-ASCII digits.
        if not _ASCII_DIGITS.issuperset(token):
            raise ValueError(f"{token!r} is not a non-negative integer")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2 or len(numbers) != 2 + 2 * numbers[0]:
        raise ValueError("expected 'n capacity' and then n pairs of numbers")
    return str(max_total_value(numbers[2::2], numbers[3::2], numbers[1]))


def choose_endpoints(
    bandwidth: Sequence[int], request: Sequence[int], total_bandwidth: int
) -> list[int]:
    """Return the 0-based indices of one best choice, in increasing order.

    The chosen endpoints fit in total_bandwidth and serve the largest possible
    number of requests. Any best choice is acceptable. Raise ValueError for
    the same invalid input as get_max_requests.
    """
    _validate(bandwidth, request, total_bandwidth)
    limit = min(total_bandwidth, sum(bandwidth))
    best = [0] * (limit + 1)
    improved_by: list[bytearray] = []
    for need, served in zip(bandwidth, request):
        # improved[c] is 1 when this endpoint raised best[c].
        improved = bytearray(limit + 1)
        for c in range(limit, need - 1, -1):
            candidate = best[c - need] + served
            if candidate > best[c]:
                best[c] = candidate
                improved[c] = 1
        improved_by.append(improved)

    # Walk back from the full limit, from the last endpoint to the first.
    chosen = []
    left = limit
    for index in range(len(bandwidth) - 1, -1, -1):
        if improved_by[index][left]:
            chosen.append(index)
            left -= bandwidth[index]
    chosen.reverse()
    return chosen


def max_requests_partial(
    bandwidth: Sequence[int], request: Sequence[int], total_bandwidth: int
) -> Fraction:
    """Return the exact most requests when endpoints may run partly.

    An endpoint with a fraction of its bandwidth serves the same fraction of
    its requests. Raise ValueError for the same invalid input as
    get_max_requests.
    """
    _validate(bandwidth, request, total_bandwidth)
    pairs = sorted(
        zip(bandwidth, request),
        key=lambda pair: Fraction(pair[1], pair[0]),
        reverse=True,
    )
    total = Fraction(0)
    left = total_bandwidth
    for need, served in pairs:
        used = min(need, left)
        total += Fraction(served * used, need)
        left -= used
        if left == 0:
            break
    return total


def max_requests_with_copies(
    bandwidth: Sequence[int], request: Sequence[int], total_bandwidth: int
) -> int:
    """Return the most requests when every endpoint may run many times.

    Each copy needs the full bandwidth and serves request[i] more requests.
    Raise ValueError for the same invalid input as get_max_requests.
    """
    _validate(bandwidth, request, total_bandwidth)
    # The limit is not lowered here, because copies have no fixed total need.
    best = [0] * (total_bandwidth + 1)
    for need, served in zip(bandwidth, request):
        # Go up, so best[c - need] may already include this endpoint.
        for c in range(need, total_bandwidth + 1):
            candidate = best[c - need] + served
            if candidate > best[c]:
                best[c] = candidate
    return best[total_bandwidth]


def _useful_totals(
    pairs: Sequence[tuple[int, int]], limit: int
) -> list[tuple[int, int]]:
    """Return the (cost, gain) totals of subsets that no other subset beats.

    Both numbers strictly increase along the list, which starts at (0, 0).
    """
    totals = [(0, 0)]
    for cost, gain in pairs:
        added = [(c + cost, g + gain) for c, g in totals if c + cost <= limit]
        merged: list[tuple[int, int]] = []
        i = j = 0
        while i < len(totals) or j < len(added):
            # At equal cost the larger gain goes first, and the other is dropped.
            if j == len(added) or (
                i < len(totals)
                and (totals[i][0], -totals[i][1]) <= (added[j][0], -added[j][1])
            ):
                entry = totals[i]
                i += 1
            else:
                entry = added[j]
                j += 1
            if not merged or entry[1] > merged[-1][1]:
                merged.append(entry)
        totals = merged
    return totals


def get_max_requests_wide(
    bandwidth: Sequence[int], request: Sequence[int], total_bandwidth: int
) -> int:
    """Return the same number as get_max_requests, for very large bandwidths.

    Raise ValueError for more than MAX_WIDE_ENDPOINTS endpoints, and for the
    same invalid input as get_max_requests.
    """
    _validate(bandwidth, request, total_bandwidth)
    if len(bandwidth) > MAX_WIDE_ENDPOINTS:
        raise ValueError(f"at most {MAX_WIDE_ENDPOINTS} endpoints are accepted")
    pairs = list(zip(bandwidth, request))
    middle = len(pairs) // 2
    left = _useful_totals(pairs[:middle], total_bandwidth)
    right = _useful_totals(pairs[middle:], total_bandwidth)

    # As the left cost grows, the best right partner only moves down.
    answer = 0
    j = len(right) - 1
    for cost, gain in left:
        while cost + right[j][0] > total_bandwidth:
            j -= 1  # right[0] costs 0 and cost <= limit, so this stops
        answer = max(answer, gain + right[j][1])
    return answer
