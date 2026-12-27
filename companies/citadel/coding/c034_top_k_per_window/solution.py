"""Reference solution for c034: largest K elements of every window."""

from collections import Counter, deque
from random import Random
from typing import Deque, List, Optional, Sequence, Union

Number = Union[int, float]


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_arguments(values: Sequence[Number], window: int, k: int) -> None:
    if not _is_plain_int(window) or window < 1:
        raise ValueError("window must be an integer of at least 1")
    if not _is_plain_int(k) or not 1 <= k <= window:
        raise ValueError("k must be an integer from 1 to window")
    if any(value != value for value in values):
        raise ValueError("NaN has no place in an order")


def top_k_per_window(
    values: Sequence[Number], window: int, k: int
) -> List[List[Number]]:
    """Return the k largest elements of every full window, left to right.

    Each inner list is ordered largest first, and equal elements count
    separately. Return an empty list when no full window fits. Raise ValueError
    unless 1 <= k <= window, and raise ValueError when a value is NaN.
    """
    _check_arguments(values, window, k)
    if window > len(values):
        return []  # Skip building a store that would never be read.
    bag = ValueBag()
    result: List[List[Number]] = []
    for right, value in enumerate(values):
        if right >= window:
            bag.erase(values[right - window])
        bag.insert(value)
        if right >= window - 1:
            result.append(bag.largest(k))
    return result


def max_per_window(values: Sequence[Number], window: int) -> List[Number]:
    """Return the largest element of every full window, left to right.

    Return an empty list when no full window fits. Raise ValueError when window
    is below 1 or when a value is NaN.
    """
    _check_arguments(values, window, 1)
    # Indices of candidates. Their values strictly fall from front to back.
    candidates: Deque[int] = deque()
    result: List[Number] = []
    for right, value in enumerate(values):
        while candidates and values[candidates[-1]] <= value:
            candidates.pop()  # The new element is larger and leaves later.
        candidates.append(right)
        if candidates[0] <= right - window:
            candidates.popleft()
        if right >= window - 1:
            result.append(values[candidates[0]])
    return result


class _Node:
    """One element of a skip list. links[level] is the next node there."""

    __slots__ = ("value", "links")

    def __init__(self, value: Optional[Number], height: int) -> None:
        self.value = value
        self.links: List[Optional["_Node"]] = [None] * height


class ValueBag:
    """Hold numbers, where the same number may appear more than once."""

    # The bag is a skip list in descending order. Level 0 links every element,
    # and each higher level keeps about half of the elements below it. The
    # largest elements are therefore the first nodes of level 0.
    _MAX_HEIGHT = 32

    def __init__(self) -> None:
        self._head = _Node(None, 1)
        self._size = 0
        self._random = Random(34)  # A fixed seed makes every run repeatable.

    def __len__(self) -> int:
        """Return the number of elements, counting every copy."""
        return self._size

    def _nodes_before(self, value: Number) -> List[_Node]:
        """For each level, return the last node whose value is above value."""
        before = [self._head] * len(self._head.links)
        node = self._head
        for level in range(len(before) - 1, -1, -1):
            following = node.links[level]
            while following is not None and following.value > value:
                node = following
                following = node.links[level]
            before[level] = node
        return before

    def insert(self, value: Number) -> None:
        """Add one copy of value. Raise ValueError for NaN."""
        if value != value:
            raise ValueError("NaN has no place in an order")
        height = 1
        while height < self._MAX_HEIGHT and self._random.random() < 0.5:
            height += 1
        while len(self._head.links) < height:
            self._head.links.append(None)
        before = self._nodes_before(value)
        node = _Node(value, height)
        for level in range(height):
            node.links[level] = before[level].links[level]
            before[level].links[level] = node
        self._size += 1

    def erase(self, value: Number) -> None:
        """Remove one copy of value.

        Raise ValueError and change nothing when value is not in the bag.
        """
        before = self._nodes_before(value)
        target = before[0].links[0]
        if target is None or target.value != value:
            raise ValueError("value is not in the bag")
        for level in range(len(target.links)):
            before[level].links[level] = target.links[level]
        self._size -= 1

    def largest(self, k: int) -> List[Number]:
        """Return up to k elements, largest first, and change nothing.

        Return every element when k is above the size. Raise ValueError when k
        is negative or is not an integer.
        """
        if not _is_plain_int(k) or k < 0:
            raise ValueError("k must be an integer of at least 0")
        result: List[Number] = []
        node = self._head.links[0]
        while node is not None and len(result) < k:
            result.append(node.value)
            node = node.links[0]
        return result


def top_k_distinct_per_window(
    values: Sequence[Number], window: int, k: int
) -> List[List[Number]]:
    """Return the k largest different values of every full window.

    Each inner list is ordered largest first and has no repeats. It is shorter
    than k when the window has fewer different values. The argument rules are
    the same as for top_k_per_window.
    """
    _check_arguments(values, window, k)
    if window > len(values):
        return []
    copies: Counter = Counter()
    bag = ValueBag()  # Holds each different value of the window once.
    result: List[List[Number]] = []
    for right, value in enumerate(values):
        if right >= window:
            leaving = values[right - window]
            copies[leaving] -= 1
            if copies[leaving] == 0:
                del copies[leaving]
                bag.erase(leaving)
        copies[value] += 1
        if copies[value] == 1:
            bag.insert(value)
        if right >= window - 1:
            result.append(bag.largest(k))
    return result


def top_k_sum_per_window(
    values: Sequence[int], window: int, k: int
) -> List[int]:
    """Return the sum of the k largest elements of every full window.

    All values must be integers, and other values raise ValueError. The other
    argument rules are the same as for top_k_per_window.
    """
    _check_arguments(values, window, k)
    if not all(_is_plain_int(value) for value in values):
        raise ValueError("values must be integers")
    if window > len(values):
        return []
    # Invariant after each step: top holds the min(k, size) largest elements,
    # and rest holds the others. Values in top are negated, so that its largest
    # entry gives the smallest member.
    top = ValueBag()
    rest = ValueBag()
    total = 0
    result: List[int] = []
    for right, value in enumerate(values):
        if right >= window:
            leaving = values[right - window]
            # Everything in rest is <= the smallest member of top. A value at
            # or above that member therefore has a copy in top.
            if leaving >= -top.largest(1)[0]:
                top.erase(-leaving)
                total -= leaving
            else:
                rest.erase(leaving)
        rest.insert(value)
        best = rest.largest(1)[0]
        if len(top) == k:
            weakest = -top.largest(1)[0]
            if best > weakest:
                top.erase(-weakest)
                rest.insert(weakest)
                total -= weakest
        if len(top) < k:
            rest.erase(best)
            top.insert(-best)
            total += best
        if right >= window - 1:
            result.append(total)
    return result


def _add_to_best(best: List[Number], value: Number, k: int) -> None:
    """Insert value into a descending list that keeps at most k elements."""
    if len(best) == k:
        if value <= best[-1]:
            return
        best.pop()
    position = len(best)
    while position > 0 and best[position - 1] < value:
        position -= 1
    best.insert(position, value)


def _merge_best(
    first: List[Number], second: List[Number], k: int
) -> List[Number]:
    """Return the k largest elements of two descending lists, in order."""
    merged: List[Number] = []
    i = j = 0
    while len(merged) < k and (i < len(first) or j < len(second)):
        if j == len(second) or (i < len(first) and first[i] >= second[j]):
            merged.append(first[i])
            i += 1
        else:
            merged.append(second[j])
            j += 1
    return merged


def top_k_per_window_second_method(
    values: Sequence[Number], window: int, k: int
) -> List[List[Number]]:
    """Return exactly what top_k_per_window returns, found in another way."""
    _check_arguments(values, window, k)
    last_start = len(values) - window
    result: List[List[Number]] = []
    # Cut the array into blocks of length window. A window that starts inside a
    # block is a tail of that block plus a beginning of the next block.
    for block in range(0, last_start + 1, window):
        tails: List[List[Number]] = []  # Best k of each tail, shortest first.
        best: List[Number] = []
        for index in range(block + window - 1, block - 1, -1):
            _add_to_best(best, values[index], k)
            tails.append(best.copy())
        beginning: List[Number] = []  # Best k seen so far in the next block.
        for start in range(block, min(block + window, last_start + 1)):
            if start > block:
                _add_to_best(beginning, values[start + window - 1], k)
            tail = tails[block + window - 1 - start]
            result.append(_merge_best(tail, beginning, k))
    return result
