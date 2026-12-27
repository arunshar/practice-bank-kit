"""b083: Subarray with the largest min plus max.

Key fact: inside any subarray of length 2 or more, the maximum has a neighbor
that is at least the minimum. That pair scores at least as much as the whole
subarray, so only pairs of neighbors need to be checked.
"""

from collections import deque
from typing import Deque, Iterable, List, Sequence, Tuple


def best_min_plus_max(values: Iterable[int]) -> int:
    """Return the largest min + max over subarrays of length 2 or more.

    One pass, O(n) time and O(1) extra space. Any iterable works, so the same
    code handles a stream. Raise ValueError for fewer than 2 values.
    """
    iterator = iter(values)
    try:
        previous = next(iterator)
        current = next(iterator)
    except StopIteration:
        raise ValueError("at least 2 values are required") from None

    best = previous + current
    previous = current
    for current in iterator:
        best = max(best, previous + current)
        previous = current
    return best


def best_pair_location(values: Sequence[int]) -> Tuple[int, int]:
    """Variant 1: return inclusive (start, end) of the shortest best subarray.

    The shortest one is always a pair of neighbors, and the leftmost pair wins a tie.
    """
    if len(values) < 2:
        raise ValueError("at least 2 values are required")
    best_start = 0
    best_sum = values[0] + values[1]
    for start in range(1, len(values) - 1):
        pair_sum = values[start] + values[start + 1]
        if pair_sum > best_sum:  # strict, so the leftmost pair wins a tie
            best_sum = pair_sum
            best_start = start
    return best_start, best_start + 1


def best_min_plus_max_at_least(values: Sequence[int], min_length: int) -> int:
    """Variant 2: every subarray must hold at least min_length elements.

    Shrinking a longer subarray to min_length elements around its maximum keeps
    the maximum and cannot lower the minimum. So only windows of exactly
    min_length elements matter. O(n) time and O(min_length) space.
    """
    if not 1 <= min_length <= len(values):
        raise ValueError("min_length must be from 1 to the number of values")

    # Both deques hold indices. Values rise in min_queue and fall in max_queue,
    # so the front of each one is the minimum or maximum of the window.
    min_queue: Deque[int] = deque()
    max_queue: Deque[int] = deque()
    best = 0  # replaced by the first full window
    for right, value in enumerate(values):
        while min_queue and values[min_queue[-1]] >= value:
            min_queue.pop()
        min_queue.append(right)
        while max_queue and values[max_queue[-1]] <= value:
            max_queue.pop()
        max_queue.append(right)

        left = right - min_length + 1
        if min_queue[0] < left:
            min_queue.popleft()
        if max_queue[0] < left:
            max_queue.popleft()
        if left >= 0:
            score = values[min_queue[0]] + values[max_queue[0]]
            best = score if left == 0 else max(best, score)
    return best


def best_min_times_max(values: Sequence[int]) -> int:
    """Variant 3: largest min * max, length 2 or more, for any integers."""
    if len(values) < 2:
        raise ValueError("at least 2 values are required")
    return max(values[i] * values[i + 1] for i in range(len(values) - 1))


def smallest_min_plus_max(values: Sequence[int]) -> int:
    """Variant 4: smallest min + max over subarrays of length 2 or more."""
    if len(values) < 2:
        raise ValueError("at least 2 values are required")
    return min(values[i] + values[i + 1] for i in range(len(values) - 1))


class MinPlusMaxIndex:
    """Variant 5: best score inside values[left..right], with point updates.

    An iterative segment tree stores maximums of the neighbor sums. Leaf i holds
    values[i] + values[i + 1]. The build is O(n), and each query or update is
    O(log n). No recursion is used.
    """

    def __init__(self, values: Sequence[int]) -> None:
        if len(values) < 2:
            raise ValueError("at least 2 values are required")
        self._values: List[int] = list(values)
        self._leaves = len(values) - 1
        pair_sums = [values[i] + values[i + 1] for i in range(self._leaves)]
        # Node j has children 2j and 2j + 1. Slot 0 is unused.
        self._tree: List[int] = pair_sums + pair_sums
        for node in range(self._leaves - 1, 0, -1):
            self._tree[node] = max(self._tree[2 * node], self._tree[2 * node + 1])

    def query(self, left: int, right: int) -> int:
        """Return the best score inside values[left..right], both included."""
        if not 0 <= left < right < len(self._values):
            raise ValueError("need 0 <= left < right < number of values")
        # Cover the half-open leaf range [left, right) of neighbor sums.
        low = left + self._leaves
        high = right + self._leaves
        best = self._tree[low]
        while low < high:
            if low % 2 == 1:
                best = max(best, self._tree[low])
                low += 1
            if high % 2 == 1:
                high -= 1
                best = max(best, self._tree[high])
            low //= 2
            high //= 2
        return best

    def update(self, index: int, value: int) -> None:
        """Set values[index] = value."""
        if not 0 <= index < len(self._values):
            raise ValueError("index is out of range")
        self._values[index] = value
        # The value takes part in the pairs that start at index - 1 and index.
        for start in (index - 1, index):
            if 0 <= start < self._leaves:
                self._set_pair_sum(start)

    def _set_pair_sum(self, start: int) -> None:
        node = start + self._leaves
        self._tree[node] = self._values[start] + self._values[start + 1]
        node //= 2
        while node >= 1:
            self._tree[node] = max(self._tree[2 * node], self._tree[2 * node + 1])
            node //= 2
