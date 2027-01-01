"""p132: merge many sorted linked lists, with small-memory, copying and lazy versions."""
from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Iterable, Iterator, Optional, Sequence


@dataclass(eq=False, repr=False)  # nodes compare by identity, and repr never walks the list
class ListNode:
    """One node of a singly linked list."""

    value: int
    next: Optional[ListNode] = None


def _checked_tail(head: ListNode) -> ListNode:
    """Return the last node, or raise ValueError if the values ever decrease."""
    node = head
    while node.next is not None:
        if node.next.value < node.value:
            raise ValueError("a list is not sorted")
        node = node.next
    return node


def _check_inputs(lists: Sequence[Optional[ListNode]]) -> None:
    """Raise ValueError if a list is unsorted or if two lists share a node."""
    # Lists that share any node also share every later node, so their tails match.
    tails: set[int] = set()
    for head in lists:
        if head is not None:
            tail = id(_checked_tail(head))
            if tail in tails:
                raise ValueError("two lists share nodes")
            tails.add(tail)


def merge_lists(lists: Sequence[Optional[ListNode]]) -> Optional[ListNode]:
    """Return the head of one sorted list made of all the original nodes, or None.

    On equal values, nodes from the list with the smaller index come first. The
    sequence itself is not changed. Raise ValueError, with everything
    unchanged, if a list is unsorted or if two lists share a node.
    """
    # Validation is a separate read-only pass, so a bad input is never half merged.
    _check_inputs(lists)

    # One entry per unfinished list. The index is unique, so it settles every tie
    # and Python never compares two nodes.
    heap = [(head.value, index, head)
            for index, head in enumerate(lists) if head is not None]
    heapq.heapify(heap)

    dummy = ListNode(0)  # a placeholder before the head, never part of the result
    tail = dummy
    while heap:
        _, index, node = heap[0]
        tail.next = node
        tail = node
        if len(heap) == 1:
            break  # the last list is already linked, so its rest comes along
        if node.next is not None:
            heapq.heapreplace(heap, (node.next.value, index, node.next))
        else:
            heapq.heappop(heap)
    return dummy.next


def _merge_two(first: Optional[ListNode], second: Optional[ListNode]) -> Optional[ListNode]:
    """Merge two valid lists in place. Ties go to first."""
    dummy = ListNode(0)
    tail = dummy
    while first is not None and second is not None:
        if first.value <= second.value:
            tail.next = first
            first = first.next
        else:
            tail.next = second
            second = second.next
        tail = tail.next
    tail.next = first if first is not None else second
    return dummy.next


def merge_lists_small_memory(lists: list[Optional[ListNode]]) -> Optional[ListNode]:
    """Return the same list as merge_lists. The entries of the argument may be overwritten.

    Raise ValueError, with everything unchanged, if a list is unsorted or if two
    lists share a node.
    """
    _check_inputs(lists)
    # Before each round, lists[i] for i = 0, step, 2 * step, ... holds the merge of
    # the original lists i .. i + step - 1. Only neighbors are merged, and the lower
    # one goes first, so ties keep their order.
    step = 1
    while step < len(lists):
        for i in range(0, len(lists) - step, 2 * step):
            lists[i] = _merge_two(lists[i], lists[i + step])
        step *= 2
    return lists[0] if lists else None


def iter_merged(sources: Iterable[Iterable[int]]) -> Iterator[int]:
    """Yield every value of every ascending source in ascending order.

    On equal values, the source with the smaller index comes first. At most one
    value per source is read and not yet returned. While the result is being read,
    raise ValueError if a source goes down or if one iterator object occurs twice.
    """
    iterators = [iter(source) for source in sources]
    if len({id(iterator) for iterator in iterators}) != len(iterators):
        raise ValueError("the same iterator was passed twice")
    heap: list[tuple[int, int]] = []
    for index, iterator in enumerate(iterators):
        for value in iterator:  # read the first value only, if there is one
            heap.append((value, index))
            break
    heapq.heapify(heap)

    while heap:
        value, index = heap[0]
        yield value
        # This line runs only when the caller asks for the next value.
        for following in iterators[index]:
            if following < value:
                raise ValueError(f"source {index} is not sorted")
            heapq.heapreplace(heap, (following, index))
            break
        else:
            heapq.heappop(heap)  # the source has run out


def _values(head: Optional[ListNode]) -> Iterator[int]:
    """Yield the values of one linked list."""
    while head is not None:
        yield head.value
        head = head.next


def merge_lists_copy(lists: Sequence[Optional[ListNode]]) -> Optional[ListNode]:
    """Return the head of a sorted list of new nodes with all the values, or None.

    The inputs stay unchanged and may share nodes. Raise ValueError if a list is
    unsorted.
    """
    dummy = ListNode(0)
    tail = dummy
    for value in iter_merged(_values(head) for head in lists):
        tail.next = ListNode(value)
        tail = tail.next
    return dummy.next
