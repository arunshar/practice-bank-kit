"""Restaurant waitlist: seat arriving parties and hand out tables as they become free."""

from __future__ import annotations

import heapq
import threading
from bisect import bisect_left
from collections import OrderedDict
from typing import Dict, List, Mapping, Optional


class PartyTooLarge(ValueError):
    """No table in the restaurant has enough seats for this party."""


def _check_id(value: object, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


def _check_count(value: object, name: str) -> None:
    # bool is a subclass of int, so it has to be refused by name.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


class RestaurantWaitlist:
    """Waitlist in which a party sits only at a table of its own table size.

    The table size of a party is the smallest number of seats in the inventory
    that holds the party. Every call is safe to make from several threads.
    """

    def __init__(self, tables: Mapping[str, int]) -> None:
        """Store the inventory, a mapping from table id to number of seats.

        Raise ValueError for a bad table id or a bad number of seats.
        """
        for table_id, seats in tables.items():
            _check_id(table_id, "table id")
            _check_count(seats, "seats")

        # A "class" is an index into the sorted distinct seat counts.
        self._seat_counts: List[int] = sorted(set(tables.values()))
        self._table_ids: List[str] = list(tables)
        self._position: Dict[str, int] = {t: i for i, t in enumerate(self._table_ids)}
        self._table_class: Dict[str, int] = {
            t: bisect_left(self._seat_counts, seats) for t, seats in tables.items()
        }

        # Free tables of each class: a min-heap of inventory positions.
        self._free: List[List[int]] = [[] for _ in self._seat_counts]
        for position, table_id in enumerate(self._table_ids):
            # Positions only grow here, so each list is already a valid heap.
            self._free[self._table_class[table_id]].append(position)

        # Waiting parties of each class: party id -> arrival number, oldest first.
        self._lines: List["OrderedDict[str, int]"] = [OrderedDict() for _ in self._seat_counts]
        self._waiting_class: Dict[str, int] = {}
        self._next_arrival = 0

        # Two views of who sits where. They change together under the lock.
        self._party_at: Dict[str, str] = {}
        self._table_of: Dict[str, str] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ calls

    def join(self, party_id: str, size: int) -> Optional[str]:
        """Return the table id if the party sits down now, or None if it waits.

        Raise PartyTooLarge if no table holds the party. Raise ValueError for a
        bad argument or for a party that is already waiting or seated.
        """
        _check_id(party_id, "party id")
        _check_count(size, "size")
        with self._lock:
            if party_id in self._waiting_class or party_id in self._table_of:
                raise ValueError(f"party {party_id!r} is already here")
            party_class = bisect_left(self._seat_counts, size)
            if party_class == len(self._seat_counts):
                raise PartyTooLarge(f"no table holds {size} people")

            # A free table of a usable class means that nobody who may use it is
            # waiting, so the new party cannot jump ahead of anyone.
            table_class = self._class_to_open(party_class)
            if table_class is not None:
                table_id = self._table_ids[heapq.heappop(self._free[table_class])]
                self._seat(party_id, table_id)
                return table_id

            self._lines[party_class][party_id] = self._next_arrival
            self._waiting_class[party_id] = party_class
            self._next_arrival += 1
            return None

    def release_table(self, table_id: str, party_id: str) -> Optional[str]:
        """Free the table that party_id leaves and return the party seated next.

        Return None if the table stays free. Raise ValueError, and change
        nothing, if party_id does not sit at this table now.
        """
        _check_id(table_id, "table id")
        _check_id(party_id, "party id")
        with self._lock:
            if table_id not in self._table_class:
                raise ValueError(f"unknown table {table_id!r}")
            # Naming the leaving party stops a repeated report from evicting
            # the party that has just been seated.
            if self._party_at.get(table_id) != party_id:
                raise ValueError(f"party {party_id!r} is not at table {table_id!r}")
            del self._party_at[table_id]
            del self._table_of[party_id]

            table_class = self._table_class[table_id]
            line = self._line_to_serve(table_class)
            if line is None:
                heapq.heappush(self._free[table_class], self._position[table_id])
                return None
            next_party, _ = self._lines[line].popitem(last=False)
            del self._waiting_class[next_party]
            self._seat(next_party, table_id)
            return next_party

    def leave(self, party_id: str) -> bool:
        """Remove a waiting party and return True, or return False if it is not waiting."""
        _check_id(party_id, "party id")
        with self._lock:
            party_class = self._waiting_class.pop(party_id, None)
            if party_class is None:
                return False
            del self._lines[party_class][party_id]
            return True

    def table_of(self, party_id: str) -> Optional[str]:
        """Return the table where the party sits, or None if it is not seated."""
        _check_id(party_id, "party id")
        with self._lock:
            return self._table_of.get(party_id)

    def party_at(self, table_id: str) -> Optional[str]:
        """Return the party at the table, or None if it is free.

        Raise ValueError for an unknown table.
        """
        _check_id(table_id, "table id")
        with self._lock:
            if table_id not in self._table_class:
                raise ValueError(f"unknown table {table_id!r}")
            return self._party_at.get(table_id)

    def waiting(self) -> List[str]:
        """Return the ids of all waiting parties in arrival order."""
        with self._lock:
            entries = [(n, party) for line in self._lines for party, n in line.items()]
        return [party for _, party in sorted(entries)]

    # ------------------------------------------- the two seating decisions

    def _class_to_open(self, party_class: int) -> Optional[int]:
        """Class of the free table that a new party takes. The lock is held."""
        return party_class if self._free[party_class] else None

    def _line_to_serve(self, table_class: int) -> Optional[int]:
        """Class whose first party gets a freed table. The lock is held."""
        return table_class if self._lines[table_class] else None

    def _seat(self, party_id: str, table_id: str) -> None:
        self._party_at[table_id] = party_id
        self._table_of[party_id] = table_id


class FlexibleWaitlist(RestaurantWaitlist):
    """Waitlist in which a larger table may also seat a smaller party.

    A freed table goes to the earliest party of its own table size. If none
    waits, it goes to the earliest waiting party that it can hold. A new party
    takes a free table with the fewest seats that hold it.
    """

    def _class_to_open(self, party_class: int) -> Optional[int]:
        for table_class in range(party_class, len(self._free)):
            if self._free[table_class]:
                return table_class
        return None

    def _line_to_serve(self, table_class: int) -> Optional[int]:
        if self._lines[table_class]:
            return table_class
        best: Optional[int] = None
        best_arrival = self._next_arrival  # larger than every number in use
        for smaller in range(table_class):
            line = self._lines[smaller]
            if line:
                arrival = next(iter(line.values()))
                if arrival < best_arrival:
                    best, best_arrival = smaller, arrival
        return best
