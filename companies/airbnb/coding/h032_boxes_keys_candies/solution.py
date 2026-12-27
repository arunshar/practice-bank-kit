"""h032: boxes, keys and candies.

The data model (Box) knows nothing about the search. The search (_Explorer)
keeps all changing state, so the same boxes can be explored many times.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Box:
    """One box and its contents.

    box_id: the unique integer id of this box.
    candies: how many candies are inside, zero or more.
    keys: ids of the boxes that the keys inside can open.
    children: ids of the boxes that lie directly inside.
    is_open: True when the box needs no key.

    Raises ValueError when candies is negative.
    """

    box_id: int
    candies: int = 0
    keys: tuple[int, ...] = ()
    children: tuple[int, ...] = ()
    is_open: bool = False

    def __post_init__(self) -> None:
        if self.candies < 0:
            raise ValueError(f"box {self.box_id} has a negative candy count")
        # Copy lists into tuples so that a caller cannot change a box later.
        object.__setattr__(self, "keys", tuple(self.keys))
        object.__setattr__(self, "children", tuple(self.children))


@dataclass(frozen=True)
class ExplorationReport:
    """The result of one exploration.

    candies: total candies collected.
    opened: ids of the opened boxes, in the order they were opened.
    still_locked: sorted ids of the boxes that were found but never opened.
    """

    candies: int
    opened: tuple[int, ...]
    still_locked: tuple[int, ...]


def _index_boxes(boxes: Iterable[Box], start_ids: Sequence[int]) -> dict[int, Box]:
    """Map id to box, and reject duplicate ids and ids that name no box."""
    by_id: dict[int, Box] = {}
    for box in boxes:
        if box.box_id in by_id:
            raise ValueError(f"duplicate box id {box.box_id}")
        by_id[box.box_id] = box
    for box in by_id.values():
        for other in box.keys + box.children:
            if other not in by_id:
                raise ValueError(f"box {box.box_id} refers to unknown box {other}")
    for box_id in start_ids:
        if box_id not in by_id:
            raise ValueError(f"unknown start box {box_id}")
    return by_id


class _Explorer:
    """The state of one exploration.

    A box moves one way: not found -> locked -> scheduled for opening.
    Finding a box and collecting its key are the only two events, and each
    event checks whether the other one has already happened.
    """

    def __init__(self, by_id: dict[int, Box], keys_work_remotely: bool) -> None:
        self._by_id = by_id
        self._keys_work_remotely = keys_work_remotely
        self._found_keys: set[int] = set()
        self._seen_but_locked: set[int] = set()
        self._scheduled: set[int] = set()  # every id that ever entered the queue
        self._queue: deque[int] = deque()

    def _schedule(self, box_id: int) -> None:
        if box_id not in self._scheduled:
            self._scheduled.add(box_id)
            self._seen_but_locked.discard(box_id)
            self._queue.append(box_id)

    def _find_box(self, box_id: int) -> None:
        if self._by_id[box_id].is_open or box_id in self._found_keys:
            self._schedule(box_id)
        else:
            self._seen_but_locked.add(box_id)

    def _collect_key(self, box_id: int) -> None:
        self._found_keys.add(box_id)
        if self._keys_work_remotely or box_id in self._seen_but_locked:
            self._schedule(box_id)

    def run(self, start_ids: Iterable[int]) -> ExplorationReport:
        for box_id in start_ids:
            self._find_box(box_id)
        candies = 0
        opened: list[int] = []
        while self._queue:
            box = self._by_id[self._queue.popleft()]
            opened.append(box.box_id)
            candies += box.candies
            for key in box.keys:
                self._collect_key(key)
            for child in box.children:
                self._find_box(child)
        return ExplorationReport(
            candies, tuple(opened), tuple(sorted(self._seen_but_locked))
        )


def max_candies(boxes: Iterable[Box], start_ids: Iterable[int]) -> int:
    """Return the largest number of candies that can be collected.

    The rules and the errors are the same as for explore.
    """
    return explore(boxes, start_ids).candies


def explore(boxes: Iterable[Box], start_ids: Iterable[int]) -> ExplorationReport:
    """Return the full report for a person who starts with the boxes in start_ids.

    A box can be opened when it has been found and it is open or its key is held.
    Raises ValueError on a duplicate box id or an id that names no box.
    """
    starts = list(start_ids)
    return _Explorer(_index_boxes(boxes, starts), False).run(starts)


def max_candies_remote_keys(boxes: Iterable[Box], start_ids: Iterable[int]) -> int:
    """Return the largest candy total when a key opens its box from anywhere.

    A box with a held key can be opened even when it has not been found.
    A box without a held key must be found and must be open.
    Raises ValueError in the same cases as explore.
    """
    starts = list(start_ids)
    return _Explorer(_index_boxes(boxes, starts), True).run(starts).candies


def max_candies_from_arrays(
    status: Sequence[int],
    candies: Sequence[int],
    keys: Sequence[Sequence[int]],
    contained_boxes: Sequence[Sequence[int]],
    initial_boxes: Sequence[int],
) -> int:
    """Return the largest candy total for boxes given as parallel arrays.

    Box i is open when status[i] is 1 and locked when it is 0.
    Raises ValueError on unequal lengths, a status other than 0 or 1,
    a negative candy count, or an index outside the arrays.
    """
    if not len(status) == len(candies) == len(keys) == len(contained_boxes):
        raise ValueError("the four box arrays must have equal lengths")
    if any(value not in (0, 1) for value in status):
        raise ValueError("status values must be 0 or 1")
    boxes = [
        Box(i, candies[i], tuple(keys[i]), tuple(contained_boxes[i]), status[i] == 1)
        for i in range(len(status))
    ]
    return max_candies(boxes, initial_boxes)
