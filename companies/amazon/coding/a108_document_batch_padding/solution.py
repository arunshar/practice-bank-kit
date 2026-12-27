"""a108: split documents into GPU batches with the least padding."""

from __future__ import annotations

from collections import deque
from typing import Iterator, Optional, Sequence


def _check_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless value is a plain int of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _check_lengths(lengths: Sequence[int]) -> None:
    for length in lengths:
        _check_int("each length", length, 0)


def _group(lengths: Sequence[int]) -> tuple[list[int], list[int]]:
    """Return the distinct lengths in rising order and the prefix counts.

    count[i] is the number of documents that have one of the first i
    distinct lengths, so count has one more entry than values.
    """
    values: list[int] = []
    count = [0]
    for length in sorted(lengths):
        if values and values[-1] == length:
            count[-1] += 1
        else:
            values.append(length)
            count.append(count[-1] + 1)
    return values, count


def _layers(
    values: list[int], count: list[int]
) -> Iterator[tuple[list[int], list[int]]]:
    """Yield (cost, start) for a limit of 1 batch, then 2 batches, and so on.

    cost[j] is the least padded size of the first j distinct lengths.
    start[j] is where the last batch begins in a split with that size.
    The recurrence is
        cost_g[j] = min over i < j of
                    cost_{g-1}[i] + values[j-1] * (count[j] - count[i]).
    For a fixed i, the part that depends on i is a line in x = values[j-1]
    with slope -count[i] and intercept cost_{g-1}[i]. Slopes fall as i grows
    and x rises with j, so a deque holds the lower envelope of the lines.
    """
    n = len(values)
    cost = [0] + [values[j - 1] * count[j] for j in range(1, n + 1)]
    yield cost, [0] * (n + 1)

    while True:
        previous, cost, start = cost, [0] * (n + 1), [0] * (n + 1)
        hull: deque[int] = deque()  # split points i, slopes falling
        for j in range(1, n + 1):
            # Split point j - 1 becomes legal now. Drop lines it makes useless.
            c = j - 1
            while len(hull) >= 2:
                a, b = hull[-2], hull[-1]
                # b is useless when line c crosses line a no later than b does.
                # Cross-multiplying keeps the comparison in exact integers.
                left = (previous[c] - previous[a]) * (count[b] - count[a])
                right = (previous[b] - previous[a]) * (count[c] - count[a])
                if left > right:
                    break
                hull.pop()
            hull.append(c)

            x = values[j - 1]
            while len(hull) >= 2 and (
                previous[hull[1]] - count[hull[1]] * x
                <= previous[hull[0]] - count[hull[0]] * x
            ):
                hull.popleft()  # x only rises, so this line never wins again
            i = hull[0]
            cost[j] = previous[i] + x * (count[j] - count[i])
            start[j] = i
        yield cost, start


def min_total_padding(lengths: Sequence[int], num_batches: int) -> int:
    """Return the least total padding with at most num_batches batches.

    Raise ValueError for a negative or non-integer length, or when
    num_batches is not an integer of at least 1.
    """
    _check_lengths(lengths)
    _check_int("num_batches", num_batches, 1)
    values, count = _group(lengths)
    if num_batches >= len(values):
        return 0  # one batch per distinct length needs no padding
    for used, (cost, _) in enumerate(_layers(values, count), start=1):
        if used == num_batches:
            return cost[-1] - sum(lengths)
    raise AssertionError("unreachable: the layers never run out")


def plan_batches(lengths: Sequence[int], num_batches: int) -> list[list[int]]:
    """Return batches of document indices that have the least total padding.

    Every index appears exactly once and no batch is empty. The plan uses the
    smallest number of batches that reaches the minimum. Return [] when there
    are no documents. Raise ValueError as min_total_padding does.
    """
    _check_lengths(lengths)
    _check_int("num_batches", num_batches, 1)
    if not lengths:
        return []
    values, count = _group(lengths)
    used = min(num_batches, len(values))
    starts = [start for _, (_, start) in zip(range(used), _layers(values, count))]

    order = sorted(range(len(lengths)), key=lambda index: lengths[index])
    plan: list[list[int]] = []
    end = len(values)
    for start in reversed(starts):
        begin = start[end]
        plan.append(order[count[begin]:count[end]])
        end = begin
    plan.reverse()
    return plan


def min_padding_with_limits(
    lengths: Sequence[int],
    num_batches: int,
    max_batch_size: Optional[int] = None,
    max_batch_tokens: Optional[int] = None,
) -> Optional[int]:
    """Return the least total padding when every batch obeys the limits.

    max_batch_size limits the number of documents in a batch.
    max_batch_tokens limits the padded size of a batch, which is its document
    count times its longest length. Both limits are inclusive, and None means
    no limit. Return None when no split into at most num_batches batches obeys
    them. Raise ValueError for an invalid argument.
    """
    _check_lengths(lengths)
    _check_int("num_batches", num_batches, 1)
    if max_batch_size is not None:
        _check_int("max_batch_size", max_batch_size, 1)
    if max_batch_tokens is not None:
        _check_int("max_batch_tokens", max_batch_tokens, 0)

    # A limit may split equal lengths, so this works on single documents.
    docs = sorted(lengths)
    n = len(docs)
    size_limit = n if max_batch_size is None else max_batch_size
    best: list[Optional[int]] = [0] + [None] * n
    for _ in range(min(num_batches, n)):
        previous, best = best, [0] + [None] * n
        for j in range(1, n + 1):
            longest = docs[j - 1]
            for size in range(1, min(j, size_limit) + 1):
                padded = longest * size
                if max_batch_tokens is not None and padded > max_batch_tokens:
                    break  # a larger batch has at least this padded size
                before = previous[j - size]
                if before is None:
                    continue
                current = best[j]
                if current is None or before + padded < current:
                    best[j] = before + padded
    total = best[n]
    return None if total is None else total - sum(docs)


def min_padding_fixed_order(lengths: Sequence[int], num_batches: int) -> int:
    """Return the least total padding when each batch is a run of neighbors.

    The documents keep their input order, and at most num_batches batches are
    used. Raise ValueError as min_total_padding does.
    """
    _check_lengths(lengths)
    _check_int("num_batches", num_batches, 1)
    n = len(lengths)
    if n == 0:
        return 0
    # One batch: the padded size of a prefix is its maximum times its size.
    best = [0] * (n + 1)
    longest = 0
    for j in range(1, n + 1):
        longest = max(longest, lengths[j - 1])
        best[j] = longest * j
    for _ in range(min(num_batches, n) - 1):
        previous, best = best, [0] * (n + 1)
        for j in range(1, n + 1):
            longest = 0
            smallest: Optional[int] = None
            for i in range(j - 1, -1, -1):  # the last batch is lengths[i:j]
                longest = max(longest, lengths[i])
                candidate = previous[i] + longest * (j - i)
                if smallest is None or candidate < smallest:
                    smallest = candidate
            assert smallest is not None
            best[j] = smallest
    return best[n] - sum(lengths)


def min_batches_for_padding(lengths: Sequence[int], max_padding: int) -> int:
    """Return the fewest batches whose total padding is at most max_padding.

    Return 0 when there are no documents. Raise ValueError for an invalid
    length, or when max_padding is not an integer of at least 0.
    """
    _check_lengths(lengths)
    _check_int("max_padding", max_padding, 0)
    if not lengths:
        return 0
    values, count = _group(lengths)
    target = sum(lengths) + max_padding
    for used, (cost, _) in enumerate(_layers(values, count), start=1):
        # This stops by used == len(values), where the padding is 0.
        if cost[-1] <= target:
            return used
    raise AssertionError("unreachable: the layers never run out")
