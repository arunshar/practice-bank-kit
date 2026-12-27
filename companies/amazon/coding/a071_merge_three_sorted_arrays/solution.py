"""a071: merge sorted integer inputs into one sorted output without repeats."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Iterable, Iterator, Optional, Sequence


@dataclass(eq=False, repr=False)
class ListNode:
    """One linked list node with an integer value and a link to the next node."""

    value: int
    next: Optional["ListNode"] = None


def _check_sorted(values: Sequence[int]) -> None:
    """Raise ValueError if the values decrease anywhere."""
    for i in range(1, len(values)):
        if values[i] < values[i - 1]:
            raise ValueError(f"input decreases at index {i}")


def merge_three_unique(
    a: Sequence[int], b: Sequence[int], c: Sequence[int]
) -> list[int]:
    """Return every value of a, b and c once, in increasing order.

    Raise ValueError if an input decreases anywhere. The inputs do not change.
    """
    for values in (a, b, c):
        _check_sorted(values)

    # An exhausted array reports infinity. No Python int equals it, so it can
    # never win against a real value or be confused with one.
    end = float("inf")
    i = j = k = 0
    merged: list[int] = []
    while True:
        x = a[i] if i < len(a) else end
        y = b[j] if j < len(b) else end
        z = c[k] if k < len(c) else end
        smallest = min(x, y, z)
        if smallest == end:
            return merged
        if not merged or merged[-1] != smallest:
            merged.append(smallest)
        # Every pointer that shows the smallest value moves one step. A repeat
        # inside one array shows up next round and fails the check above.
        if x == smallest:
            i += 1
        if y == smallest:
            j += 1
        if z == smallest:
            k += 1


def merge_k_linked_lists(
    heads: Sequence[Optional[ListNode]], unique: bool = False
) -> Optional[ListNode]:
    """Join sorted linked lists into one sorted list and return its head.

    Reuse the given nodes. Among equal values, nodes of earlier lists come
    first. If unique is True, keep only the first node of each value. Return
    None when there are no nodes. Raise ValueError, before changing any link,
    if a list decreases anywhere.
    """
    for head in heads:
        node = head
        while node is not None and node.next is not None:
            if node.next.value < node.value:
                raise ValueError("a linked list decreases")
            node = node.next

    # The index breaks ties, so two nodes are never compared with each other.
    heap = [(head.value, i, head) for i, head in enumerate(heads) if head is not None]
    heapq.heapify(heap)
    dummy = ListNode(0)
    tail = dummy
    while heap:
        value, i, node = heap[0]
        following = node.next  # Read the link before the node is reused.
        if following is None:
            heapq.heappop(heap)
        else:
            heapq.heapreplace(heap, (following.value, i, following))
        if not unique or tail is dummy or tail.value != value:
            tail.next = node
            tail = node
    tail.next = None  # The last kept node may still point at a dropped one.
    return dummy.next


def merge_k_unique(arrays: Sequence[Sequence[int]]) -> list[int]:
    """Return every value found in any of the arrays once, in increasing order.

    Raise ValueError if an array decreases anywhere. The inputs do not change.
    """
    return list(iter_merge_unique(arrays))


def iter_merge_unique(streams: Iterable[Iterable[int]]) -> Iterator[int]:
    """Yield every value found in any stream once, in increasing order.

    Raise ValueError on reaching a point where a stream decreases.
    """
    iterators = [iter(stream) for stream in streams]
    # Each entry is (current value, stream index), one per unfinished stream.
    heap: list[tuple[int, int]] = []
    for index, iterator in enumerate(iterators):
        for first in iterator:
            heap.append((first, index))
            break
    heapq.heapify(heap)

    started = False
    last = 0  # Meaningful only once started is True.
    while heap:
        value, index = heap[0]
        if not started or value != last:
            yield value
            started, last = True, value
        for following in iterators[index]:
            if following < value:
                raise ValueError(f"stream {index} decreases")
            heapq.heapreplace(heap, (following, index))
            break
        else:  # The stream had nothing left.
            heapq.heappop(heap)
