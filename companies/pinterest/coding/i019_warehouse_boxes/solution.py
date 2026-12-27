"""Place boxes in a row of rooms that is entered from one end."""

from __future__ import annotations

from bisect import bisect_right
from typing import Iterable, List, Optional, Tuple


def _checked(heights: Iterable[int], name: str) -> List[int]:
    """Return a copy of heights, or raise ValueError for a bad entry."""
    copy = list(heights)
    for height in copy:
        if isinstance(height, bool) or not isinstance(height, int) or height < 1:
            raise ValueError(f"{name} must hold integers of at least 1, got {height!r}")
    return copy


def max_boxes(boxes: List[int], warehouse: List[int]) -> int:
    """Return the largest number of boxes that fit when every box enters from
    the left and each room holds at most one box.

    Raise ValueError if a height is not an integer of at least 1.
    """
    ascending = sorted(_checked(boxes, "boxes"))
    usable = _checked(warehouse, "warehouse")
    # A box must pass every earlier room, so the lowest one limits it.
    for i in range(1, len(usable)):
        usable[i] = min(usable[i], usable[i - 1])

    placed = 0  # ascending[:placed] is already inside.
    for capacity in reversed(usable):  # From the tightest room to the loosest.
        if placed < len(ascending) and ascending[placed] <= capacity:
            placed += 1
    return placed


def _tallest_first(boxes: List[int], warehouse: List[int]) -> List[int]:
    """Return the box heights placed in rooms 0, 1, 2, ... for the best total.

    Raw room heights are enough. Each placed box is no taller than the box
    before it, so a box that fits room i has also fitted every earlier room.
    """
    rooms = _checked(warehouse, "warehouse")
    chosen: List[int] = []
    for box in sorted(_checked(boxes, "boxes"), reverse=True):
        if len(chosen) == len(rooms):
            break
        if box <= rooms[len(chosen)]:
            chosen.append(box)
        # Otherwise skip the box. It fits neither this room nor a deeper one.
    return chosen


def max_total_height(boxes: List[int], warehouse: List[int]) -> int:
    """Return the largest possible sum of the heights of the boxes inside,
    under the same rules as max_boxes.

    Raise ValueError if a height is not an integer of at least 1.
    """
    return sum(_tallest_first(boxes, warehouse))


def max_total_from_capacities(boxes: List[int], capacities: List[int]) -> int:
    """Return the largest possible sum of placed box heights when each entry of
    capacities, in any order, is the tallest box that one room can receive.

    Raise ValueError if a value is not an integer of at least 1.
    """
    # Usable heights in descending order behave like a warehouse row.
    return max_total_height(
        boxes, sorted(_checked(capacities, "capacities"), reverse=True)
    )


class RoomFeed:
    """Give boxes to rooms that are offered one at a time.

    Raise ValueError if a box height is not an integer of at least 1.
    """

    def __init__(self, boxes: List[int]) -> None:
        self._sorted = sorted(_checked(boxes, "boxes"))
        # Slot i stands for _sorted[i - 1], and slot 0 means "no box".
        # Following _next from a slot leads to the nearest unused slot at or
        # below it.
        self._next = list(range(len(self._sorted) + 1))
        self._total = 0

    def _unused_at_or_below(self, slot: int) -> int:
        while self._next[slot] != slot:
            self._next[slot] = self._next[self._next[slot]]  # Shorten the path.
            slot = self._next[slot]
        return slot

    def offer(self, capacity: int) -> Optional[int]:
        """Give one unused box to a new room that can receive a box of at most
        this height. Return the height of that box, or None if none fits.

        After every call, total() is the largest possible sum for the
        capacities offered so far. Raise ValueError if capacity is not an
        integer of at least 1.
        """
        _checked([capacity], "capacity")
        slot = self._unused_at_or_below(bisect_right(self._sorted, capacity))
        if slot == 0:
            return None
        self._next[slot] = slot - 1
        self._total += self._sorted[slot - 1]
        return self._sorted[slot - 1]

    def total(self) -> int:
        """Return the sum of the heights of all boxes given out so far."""
        return self._total


def placement_plan(boxes: List[int], warehouse: List[int]) -> List[Tuple[int, int]]:
    """Return (box height, room index) pairs in the order in which the boxes
    are pushed in from the left. The plan reaches max_total_height.

    Raise ValueError if a height is not an integer of at least 1.
    """
    chosen = _tallest_first(boxes, warehouse)
    # The deepest box goes first, so that no placed box blocks a later one.
    return [(chosen[room], room) for room in reversed(range(len(chosen)))]


def max_boxes_two_doors(boxes: List[int], warehouse: List[int]) -> int:
    """Return the largest number of boxes that fit when each box may enter from
    the left end or from the right end.

    Raise ValueError if a height is not an integer of at least 1.
    """
    rooms = _checked(warehouse, "warehouse")
    left, right = 0, len(rooms) - 1  # Rooms outside [left, right] are assigned.
    for box in sorted(_checked(boxes, "boxes"), reverse=True):
        if left > right:
            break
        if box <= rooms[left]:
            left += 1
        elif box <= rooms[right]:
            right -= 1
        # Otherwise the box is too tall for both ends, so it stays outside.
    return left + len(rooms) - 1 - right
