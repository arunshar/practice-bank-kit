"""m074: return the k largest values in descending order."""

import heapq
import random
import re
from collections import Counter
from itertools import islice
from typing import List, Sequence, Tuple, Union

Number = Union[int, float]

_INTEGER_TOKEN = re.compile(r"[+-]?[0-9]+")  # [0-9] keeps out non-ASCII digits


def _check_k(k: int, available: int) -> None:
    """Raise ValueError unless k is a plain integer in 0..available."""
    if type(k) is not int:
        raise ValueError("k must be an integer")
    if not 0 <= k <= available:
        raise ValueError(f"k must be between 0 and {available}")


def top_k_largest(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums, from largest to smallest.

    Equal values take separate places. nums is not changed.
    Raise ValueError when k is not an integer from 0 to len(nums).
    """
    _check_k(k, len(nums))
    if k == 0:
        return []  # kept[0] below needs at least one kept value

    # Invariant: kept is a min-heap with the k largest values read so far, so
    # kept[0] is the value that a newcomer has to beat.
    remaining = iter(nums)
    kept = list(islice(remaining, k))
    heapq.heapify(kept)
    for candidate in remaining:
        if candidate > kept[0]:
            heapq.heapreplace(kept, candidate)

    kept.sort(reverse=True)  # orders k values, never all n
    return kept


def solve_text(text: str) -> str:
    """Solve one input given as text and return the output line.

    text holds n and k, then n integers, all separated by whitespace.
    Return the k largest values from largest to smallest, joined by single
    spaces, with no newline at the end. Return "" when k is 0.
    Raise ValueError when the text does not follow the format.
    """
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("the input must start with n and k")
    for token in tokens:
        if _INTEGER_TOKEN.fullmatch(token) is None:
            raise ValueError(f"not an integer: {token!r}")
    n, k, *nums = map(int, tokens)
    if n != len(nums):  # this also rejects a negative n
        raise ValueError(f"expected {n} values, found {len(nums)}")
    return " ".join(map(str, top_k_largest(nums, k)))


def top_k_indices(scores: Sequence[Number], k: int) -> List[int]:
    """Return the positions of the k highest scores, best score first.

    When scores are equal, the smaller position comes first and is kept first.
    Raise ValueError when k is not an integer from 0 to len(scores), or when
    any score is NaN.
    """
    _check_k(k, len(scores))
    heap: List[Tuple[Number, int]] = []
    for index, score in enumerate(scores):
        if score != score:  # only NaN differs from itself
            raise ValueError(f"score at position {index} is NaN")
        # Negating the index makes a smaller index the stronger entry on a tie.
        entry = (score, -index)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif k > 0 and entry > heap[0]:
            heapq.heapreplace(heap, entry)
    heap.sort(reverse=True)
    return [-negative_index for _, negative_index in heap]


def top_k_frequent(nums: Sequence[int], k: int) -> List[int]:
    """Return the k different values that occur most often in nums.

    The most frequent value comes first. When counts are equal, the smaller
    value comes first and is kept first.
    Raise ValueError when k is not an integer from 0 to the number of
    different values.
    """
    counts = Counter(nums)
    _check_k(k, len(counts))
    heap: List[Tuple[int, int]] = []
    for value, count in counts.items():
        entry = (count, -value)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif k > 0 and entry > heap[0]:
            heapq.heapreplace(heap, entry)
    heap.sort(reverse=True)
    return [-negative_value for _, negative_value in heap]


def merge_top_k(shards: Sequence[Sequence[int]], k: int) -> List[int]:
    """Return the k largest values over all shards, from largest to smallest.

    Each shard must already be ordered from largest to smallest, and it may
    be empty. Equal values take separate places. The shards are not changed.
    Raise ValueError when k is not an integer from 0 to the total length.
    """
    _check_k(k, sum(len(shard) for shard in shards))
    # heapq is a min-heap, so store negated values to pop the largest first.
    heads = [(-shard[0], s, 0) for s, shard in enumerate(shards) if shard]
    heapq.heapify(heads)
    result: List[int] = []
    while len(result) < k:
        negative_value, s, position = heads[0]
        result.append(-negative_value)
        following = position + 1
        if following < len(shards[s]):
            heapq.heapreplace(heads, (-shards[s][following], s, following))
        else:
            heapq.heappop(heads)
    return result


def _move_largest_to_front(values: List[int], k: int) -> None:
    """Reorder values so values[:k] are the k largest and values[k-1] is
    the smallest of those. Requires 1 <= k <= len(values)."""
    target = k - 1
    low, high = 0, len(values) - 1
    while low < high:
        pivot = values[random.randint(low, high)]
        # Three-way partition: larger | equal | not seen yet | smaller.
        larger_end, scan, smaller_start = low, low, high
        while scan <= smaller_start:
            value = values[scan]
            if value > pivot:
                values[scan], values[larger_end] = values[larger_end], value
                larger_end += 1
                scan += 1
            elif value < pivot:
                values[scan], values[smaller_start] = values[smaller_start], value
                smaller_start -= 1
            else:
                scan += 1
        if target < larger_end:
            high = larger_end - 1
        elif target > smaller_start:
            low = smaller_start + 1
        else:
            return  # the target lies inside the block of equal values


def top_k_largest_tighter(nums: Sequence[int], k: int) -> List[int]:
    """Return the k largest values of nums, from largest to smallest.

    The contract is the same as for top_k_largest. nums is not changed.
    Raise ValueError when k is not an integer from 0 to len(nums).
    """
    _check_k(k, len(nums))
    if k == 0:
        return []
    buffer: List[int] = []  # never holds more than 2k values
    cutoff = None  # the k-th largest value at the time of the last cut
    for value in nums:
        if cutoff is not None and value <= cutoff:
            continue  # k values at least this large are already in the buffer
        buffer.append(value)
        if len(buffer) == 2 * k:
            _move_largest_to_front(buffer, k)
            del buffer[k:]
            cutoff = buffer[k - 1]
    _move_largest_to_front(buffer, k)
    del buffer[k:]
    buffer.sort(reverse=True)
    return buffer


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))
