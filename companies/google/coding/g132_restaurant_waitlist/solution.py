"""g132: a restaurant waitlist that finds the earliest party for a free table."""

from __future__ import annotations

import math
import threading
from collections import OrderedDict

# It compares larger than every real pair of ticket and group_id.
_NOBODY = (math.inf, None)


def _check_id(group_id: object) -> None:
    if not isinstance(group_id, str) or not group_id:
        raise ValueError("group_id must be a nonempty string")


def _check_size(name: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


class RestaurantWaitlist:
    """Parties wait in the order in which they joined. Threads may share the object."""

    def __init__(self) -> None:
        # The parties of each size: group_id -> ticket, earliest first. A size
        # without waiting parties has no entry.
        self._lines: dict[int, OrderedDict[str, int]] = {}
        self._size_of: dict[str, int] = {}
        self._next_ticket = 0
        self._lock = threading.Lock()

    # -------------------------------------------------------------------- calls

    def join(self, group_id: str, group_size: int) -> bool:
        """Add a party at the end and return True.

        Return False, and change nothing, when the id is already waiting. Raise
        ValueError for an empty id or a size that is not a positive integer.
        """
        _check_id(group_id)
        _check_size("group_size", group_size)
        with self._lock:
            if group_id in self._size_of:
                return False
            if group_size not in self._lines:
                self._lines[group_size] = OrderedDict()
            line = self._lines[group_size]
            line[group_id] = self._next_ticket
            self._size_of[group_id] = group_size
            self._next_ticket += 1
            if len(line) == 1:
                self._first_changed(group_size)
            return True

    def leave(self, group_id: str) -> bool:
        """Remove a party from any place and return True.

        Return False when the id is not waiting. Raise ValueError for an empty id.
        """
        _check_id(group_id)
        with self._lock:
            if group_id not in self._size_of:
                return False
            self._remove(group_id)
            return True

    def find_first_match(self, table_size: int) -> str | None:
        """Return the earliest party with at most table_size people, or None.

        The party stays on the list. Raise ValueError unless table_size is a
        positive integer.
        """
        _check_size("table_size", table_size)
        with self._lock:
            return self._find(table_size)

    def serve(self, table_size: int) -> str | None:
        """Remove and return the party that find_first_match would return."""
        _check_size("table_size", table_size)
        with self._lock:  # finding and removing are one step
            group_id = self._find(table_size)
            if group_id is not None:
                self._remove(group_id)
            return group_id

    def waiting(self) -> list[str]:
        """Return the ids of all waiting parties in the order in which they joined."""
        with self._lock:
            entries = [(t, group_id) for line in self._lines.values() for group_id, t in line.items()]
        return [group_id for _, group_id in sorted(entries)]

    # ------------------------------------------------- helpers, the lock is held

    def _remove(self, group_id: str) -> None:
        # Both maps change here and nowhere else, so they stay equal.
        size = self._size_of.pop(group_id)
        line = self._lines[size]
        was_first = next(iter(line)) == group_id
        del line[group_id]
        if not line:
            del self._lines[size]
        if was_first:
            self._first_changed(size)

    def _find(self, table_size: int) -> str | None:
        best_ticket, best_id = _NOBODY
        for size, line in self._lines.items():
            if size <= table_size:
                group_id, ticket = next(iter(line.items()))
                if ticket < best_ticket:
                    best_ticket, best_id = ticket, group_id
        return best_id

    def _first_changed(self, size: int) -> None:
        """Note that the first party of this size is new or gone."""


class FastWaitlist(RestaurantWaitlist):
    """The same results, for a restaurant whose largest table is known."""

    def __init__(self, largest_table: int) -> None:
        """Start an empty list for a restaurant whose tables are at most this large.

        Raise ValueError unless largest_table is a positive integer.
        """
        _check_size("largest_table", largest_table)
        super().__init__()
        self._largest = largest_table
        # A binary tree over the sizes 0 to base - 1, where base is a power of 2.
        # Node base + s holds the first party of size s, as (ticket, group_id). A
        # parent holds the smaller pair of its children, 2 * node and 2 * node + 1.
        self._base = 1 << largest_table.bit_length()
        self._tree: list[tuple[float, str | None]] = [_NOBODY] * (2 * self._base)

    def join(self, group_id: str, group_size: int) -> bool:
        """Add a party as in RestaurantWaitlist.

        Also raise ValueError when the party is larger than the largest table.
        """
        _check_size("group_size", group_size)
        if group_size > self._largest:
            raise ValueError("no table is large enough for this party")
        return super().join(group_id, group_size)

    def _first_changed(self, size: int) -> None:
        line = self._lines.get(size)
        node = self._base + size
        self._tree[node] = _NOBODY
        if line:
            group_id, ticket = next(iter(line.items()))
            self._tree[node] = (ticket, group_id)
        while node > 1:
            node //= 2
            self._tree[node] = min(self._tree[2 * node], self._tree[2 * node + 1])

    def _find(self, table_size: int) -> str | None:
        node = self._base + min(table_size, self._largest)
        best = self._tree[node]
        while node > 1:
            if node % 2 == 1:  # the left neighbor covers only smaller sizes
                best = min(best, self._tree[node - 1])
            node //= 2
        return best[1]
