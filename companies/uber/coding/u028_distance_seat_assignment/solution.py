"""u028: seat people one at a time, as far as possible from everyone seated."""

import heapq
from bisect import insort
from typing import Dict, List, Tuple

NO_SEAT = -1  # returned when every seat is taken


def _check_size(n: int) -> None:
    if type(n) is not int or n < 1:
        raise ValueError("n must be an integer of at least 1")


class AssignSeat:
    """A row of n seats, numbered 0 to n - 1, that people fill one at a time.

    tie is "smallest" or "largest". It names the index to take when several
    seats are equally good. A bad n or tie raises ValueError.
    """

    def __init__(self, n: int, tie: str = "smallest") -> None:
        _check_size(n)
        if tie not in ("smallest", "largest"):
            raise ValueError('tie must be "smallest" or "largest"')
        self._n = n
        self._sign = 1 if tie == "smallest" else -1
        self._seated = 0
        # One entry per inner gap: (-distance, sign * seat, left, right).
        # left and right are occupied, and every seat between them is empty.
        self._gaps: List[Tuple[int, int, int, int]] = []

    def _add_gap(self, left: int, right: int) -> None:
        width = right - left
        if width < 2:
            return  # no empty seat between the two people
        if self._sign == 1:
            seat = left + width // 2
        else:
            seat = right - width // 2
        heapq.heappush(self._gaps, (-(width // 2), self._sign * seat, left, right))

    def assign(self) -> int:
        """Seat the next person and return the seat index.

        Return NO_SEAT when the row is full.
        """
        if self._seated == self._n:
            return NO_SEAT
        self._seated += 1
        if self._seated == 1:
            return 0
        if self._seated == 2:
            # Only seat 0 is taken, so the far end is the unique best seat.
            self._add_gap(0, self._n - 1)
            return self._n - 1
        _, key, left, right = heapq.heappop(self._gaps)
        seat = self._sign * key
        self._add_gap(left, seat)
        self._add_gap(seat, right)
        return seat


class AssignSeatSimple:
    """Same results as AssignSeat(n) with the smallest index on a tie.

    It is meant for a small number of people.
    """

    def __init__(self, n: int) -> None:
        _check_size(n)
        self._n = n
        self._taken: List[int] = []  # sorted

    def assign(self) -> int:
        """Seat the next person and return the index, or NO_SEAT when full."""
        taken = self._taken
        if len(taken) == self._n:
            return NO_SEAT
        if not taken:
            taken.append(0)
            return 0
        # Seat 0 is always taken here, so there is no gap on the left side.
        best_distance, best_seat = 0, NO_SEAT
        for left, right in zip(taken, taken[1:]):
            distance = (right - left) // 2
            if distance > best_distance:  # strict, so the leftmost gap wins
                best_distance, best_seat = distance, left + distance
        if self._n - 1 - taken[-1] > best_distance:
            best_seat = self._n - 1
        insort(taken, best_seat)
        return best_seat


class AssignSeatAnyTie:
    """Like AssignSeat, but any of the equally good seats may be returned."""

    def __init__(self, n: int) -> None:
        _check_size(n)
        self._n = n
        self._seated = 0
        # Gap width -> left ends of the gaps with that width. Widths below 2
        # are not stored. The dict never holds more than four widths.
        self._lefts: Dict[int, List[int]] = {}

    def _add_gap(self, left: int, right: int) -> None:
        if right - left >= 2:
            self._lefts.setdefault(right - left, []).append(left)

    def assign(self) -> int:
        """Seat the next person at a best seat and return its index.

        Return NO_SEAT when the row is full.
        """
        if self._seated == self._n:
            return NO_SEAT
        self._seated += 1
        if self._seated == 1:
            return 0
        if self._seated == 2:
            self._add_gap(0, self._n - 1)
            return self._n - 1
        width = max(self._lefts)  # at most four keys, so constant work
        left = self._lefts[width].pop()
        if not self._lefts[width]:
            del self._lefts[width]
        seat = left + width // 2
        self._add_gap(left, seat)
        self._add_gap(seat, left + width)
        return seat


class ExamRoom:
    """A row of n seats in which people can also stand up and leave.

    Ties go to the smallest index. An empty room seats the next person at 0.
    """

    def __init__(self, n: int) -> None:
        _check_size(n)
        self._n = n
        # Neighbors among occupied seats. -1 and n are the two walls.
        self._next: Dict[int, int] = {-1: n}
        self._prev: Dict[int, int] = {n: -1}
        self._gaps: List[Tuple[int, int, int, int]] = []
        self._add_gap(-1, n)

    def _add_gap(self, left: int, right: int) -> None:
        self._next[left] = right
        self._prev[right] = left
        if right - left < 2:
            return
        if left == -1:
            # Also covers the empty room, where this is the only gap.
            distance, seat = right, 0
        elif right == self._n:
            distance, seat = self._n - 1 - left, self._n - 1
        else:
            distance = (right - left) // 2
            seat = left + distance
        heapq.heappush(self._gaps, (-distance, seat, left, right))

    def seat(self) -> int:
        """Seat the next person and return the index, or NO_SEAT when full."""
        while self._gaps:
            _, seat, left, right = heapq.heappop(self._gaps)
            if self._next.get(left) != right:
                continue  # this gap was split or merged earlier
            self._add_gap(left, seat)
            self._add_gap(seat, right)
            return seat
        return NO_SEAT

    def leave(self, seat: int) -> None:
        """Free an occupied seat. Raise ValueError when nobody sits there."""
        if type(seat) is not int or not 0 <= seat < self._n or seat not in self._next:
            raise ValueError("nobody sits at this seat")
        left, right = self._prev.pop(seat), self._next.pop(seat)
        self._add_gap(left, right)
