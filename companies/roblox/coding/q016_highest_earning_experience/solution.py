"""Track the running profit of many experiences and report the highest one."""
from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Sequence
from typing import Any, Optional


def _check_name(name: object) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"name must be a non-empty string, got {name!r}")


def _check_int(label: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer, got {value!r}")


class ProfitTracker:
    """Running profit totals, with a query for the name that has the largest total."""

    def __init__(self) -> None:
        """Start with no experiences."""
        # The map is the truth. A heap entry is only a claim to check against it.
        self._total_of: dict[str, int] = {}
        self._heap: list[tuple[int, str]] = []  # (-total, name)

    def update(self, name: str, delta: int) -> None:
        """Add delta to the total of name. A new name starts from a total of 0.

        Raise ValueError for an empty or non-string name, or a delta that is not an integer.
        """
        _check_name(name)
        _check_int("delta", delta)
        if delta == 0 and name in self._total_of:
            return  # the entry already in the heap is still right
        total = self._total_of.get(name, 0) + delta
        self._total_of[name] = total
        # The old entry stays behind. top() drops it if it ever reaches the front.
        heapq.heappush(self._heap, (-total, name))

    def top(self) -> Optional[str]:
        """Return the name with the largest total, and the smallest name among equal totals.

        Return None when no update has arrived yet.
        """
        if not self._heap:
            return None
        # Each name keeps one entry with its current total, so the heap cannot run empty here.
        while -self._heap[0][0] != self._total_of[self._heap[0][1]]:
            heapq.heappop(self._heap)
        return self._heap[0][1]


def run_operations(operations: Sequence[Sequence[Any]]) -> list[Optional[str]]:
    """Return the answers of all top operations in order, starting from an empty tracker.

    An operation is ["update", name, delta] or ["top"]. Raise ValueError for any other shape.
    """
    tracker = ProfitTracker()
    answers: list[Optional[str]] = []
    for operation in operations:
        if not isinstance(operation, (list, tuple)):
            raise ValueError(f"bad operation {operation!r}")
        if len(operation) == 3 and operation[0] == "update":
            tracker.update(operation[1], operation[2])
        elif len(operation) == 1 and operation[0] == "top":
            answers.append(tracker.top())
        else:
            raise ValueError(f"bad operation {operation!r}")
    return answers


class ProfitBoard:
    """Profit totals with ranked queries, removal and limited record keeping."""

    def __init__(self) -> None:
        """Start with no experiences."""
        self._total_of: dict[str, int] = {}
        self._heap: list[tuple[int, str]] = []

    def update(self, name: str, delta: int) -> None:
        """Add delta to the total of name, under the same rules as ProfitTracker.update."""
        _check_name(name)
        _check_int("delta", delta)
        if delta == 0 and name in self._total_of:
            return
        total = self._total_of.get(name, 0) + delta
        self._total_of[name] = total
        heapq.heappush(self._heap, (-total, name))
        self._compact_if_large()

    def total(self, name: str) -> int:
        """Return the current total of name. Raise ValueError for an unknown name."""
        _check_name(name)
        if name not in self._total_of:
            raise ValueError(f"unknown experience {name!r}")
        return self._total_of[name]

    def remove(self, name: str) -> None:
        """Forget name and its total. A later update starts again from 0.

        Raise ValueError for an unknown name.
        """
        self.total(name)  # validates the name
        del self._total_of[name]
        self._compact_if_large()

    def top(self) -> Optional[str]:
        """Return the name with the largest total (ties: smallest name), or None if empty."""
        best = self.top_k(1)
        return best[0] if best else None

    def top_k(self, k: int) -> list[str]:
        """Return up to k names, by falling total and then by rising name.

        Return every name when k is larger than the number of experiences.
        Raise ValueError unless k is an integer of at least 1.
        """
        _check_int("k", k)
        if k < 1:
            raise ValueError(f"k must be at least 1, got {k}")
        wanted = min(k, len(self._total_of))
        picked: list[tuple[int, str]] = []
        while len(picked) < wanted:
            entry = heapq.heappop(self._heap)
            # A total that returns to an old value leaves two equal entries.
            # Equal entries come out next to each other, so one comparison finds them.
            if self._is_current(entry) and (not picked or picked[-1] != entry):
                picked.append(entry)
        for entry in picked:
            heapq.heappush(self._heap, entry)
        return [name for _, name in picked]

    def record_count(self) -> int:
        """Return the number of records kept for answering queries.

        The count must be at most twice the number of present experiences after every call.
        """
        return len(self._heap)

    def _is_current(self, entry: tuple[int, str]) -> bool:
        return self._total_of.get(entry[1]) == -entry[0]

    def _compact_if_large(self) -> None:
        """Rebuild the heap once more than half of it must be out of date."""
        if len(self._heap) > 2 * len(self._total_of):
            self._heap = [(-total, name) for name, total in self._total_of.items()]
            heapq.heapify(self._heap)


class SteadyProfitTracker:
    """The same contract as ProfitTracker, for callers that cannot accept one slow call."""

    def __init__(self) -> None:
        """Start with no experiences."""
        self._total_of: dict[str, int] = {}
        self._names: list[str] = []  # a binary heap that holds each name once
        self._place_of: dict[str, int] = {}  # name -> its index in self._names

    def update(self, name: str, delta: int) -> None:
        """Add delta to the total of name, under the same rules as ProfitTracker.update."""
        _check_name(name)
        _check_int("delta", delta)
        if name not in self._total_of:
            self._total_of[name] = 0
            self._place_of[name] = len(self._names)
            self._names.append(name)
        self._total_of[name] += delta
        # At most one of these two moves does anything.
        self._move_up(self._place_of[name])
        self._move_down(self._place_of[name])

    def top(self) -> Optional[str]:
        """Return the name with the largest total (ties: smallest name), or None if empty."""
        return self._names[0] if self._names else None

    def _key(self, place: int) -> tuple[int, str]:
        name = self._names[place]
        return (-self._total_of[name], name)

    def _swap(self, a: int, b: int) -> None:
        names = self._names
        names[a], names[b] = names[b], names[a]
        self._place_of[names[a]] = a
        self._place_of[names[b]] = b

    def _move_up(self, place: int) -> None:
        while place > 0:
            parent = (place - 1) // 2
            if self._key(parent) <= self._key(place):
                return
            self._swap(parent, place)
            place = parent

    def _move_down(self, place: int) -> None:
        size = len(self._names)
        while True:
            best = place
            for child in (2 * place + 1, 2 * place + 2):
                if child < size and self._key(child) < self._key(best):
                    best = child
            if best == place:
                return
            self._swap(best, place)
            place = best


class WindowedProfitTracker:
    """Profit totals that count only the updates of the most recent time window."""

    def __init__(self, window: int) -> None:
        """Set the window length. Raise ValueError unless it is an integer of at least 1."""
        _check_int("window", window)
        if window < 1:
            raise ValueError(f"window must be at least 1, got {window}")
        self._window = window
        self._now: Optional[int] = None
        self._events: deque[tuple[int, str, int]] = deque()  # (time, name, delta)
        self._live_events: dict[str, int] = {}  # name -> its updates inside the window
        self._board = ProfitBoard()

    def update(self, time: int, name: str, delta: int) -> None:
        """Record at the given time that name earned delta.

        Raise ValueError for a bad name, a non-integer delta or time, or a time that
        is earlier than the time of a previous call.
        """
        _check_name(name)
        _check_int("delta", delta)
        self._advance(time)
        self._events.append((time, name, delta))
        self._live_events[name] = self._live_events.get(name, 0) + 1
        self._board.update(name, delta)

    def top(self, time: int) -> Optional[str]:
        """Return the name with the largest total over updates u with time - u < window.

        Equal totals go to the smallest name. Return None when no update is in the window.
        Raise ValueError for a non-integer time or one earlier than that of a previous call.
        """
        self._advance(time)
        return self._board.top()

    def _advance(self, time: int) -> None:
        _check_int("time", time)
        if self._now is not None and time < self._now:
            raise ValueError(f"time {time} is earlier than {self._now}")
        self._now = time
        while self._events and time - self._events[0][0] >= self._window:
            _, name, delta = self._events.popleft()
            self._live_events[name] -= 1
            if self._live_events[name] == 0:
                del self._live_events[name]
                self._board.remove(name)
            else:
                self._board.update(name, -delta)
