"""u124: finish time of round trips between two timetables."""

from bisect import bisect_left
from typing import List, Optional, Sequence

LEG_TIME = 100


def _check_int(value: object, lowest: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < lowest:
        raise ValueError(f"{name} must be an integer of at least {lowest}")


def _check_timetable(times: Sequence[int], name: str) -> None:
    previous = 0
    for time in times:
        _check_int(time, 0, f"every time in {name}")
        if time < previous:
            raise ValueError(f"{name} must be sorted in ascending order")
        previous = time


def _run(
    a_times: Sequence[int],
    b_times: Sequence[int],
    missions: int,
    out_leg: int,
    back_leg: int,
    start: int,
) -> Optional[int]:
    now = start
    i = j = 0  # Every departure before index i (in A) or j (in B) is missed.
    for _ in range(missions):
        while i < len(a_times) and a_times[i] < now:
            i += 1
        if i == len(a_times):
            return None
        now = a_times[i] + out_leg
        while j < len(b_times) and b_times[j] < now:
            j += 1
        if j == len(b_times):
            return None
        now = b_times[j] + back_leg
    return now


def finish_time(
    a_times: Sequence[int], b_times: Sequence[int], missions: int
) -> Optional[int]:
    """Return the time of the last arrival at A, or None if a mission gets stuck.

    The clock starts at 0, and each leg takes LEG_TIME. Raise ValueError when a
    timetable is not sorted, a time is not an integer of at least 0, or missions
    is not an integer of at least 1.
    """
    _check_timetable(a_times, "a_times")
    _check_timetable(b_times, "b_times")
    _check_int(missions, 1, "missions")
    return _run(a_times, b_times, missions, LEG_TIME, LEG_TIME, 0)


def finish_time_with_legs(
    a_times: Sequence[int],
    b_times: Sequence[int],
    missions: int,
    out_leg: int,
    back_leg: int,
    start: int = 0,
) -> Optional[int]:
    """Return the same answer as finish_time for other leg times and another start.

    Going from A to B takes out_leg, and going back takes back_leg. Raise
    ValueError when a leg is below 1, start is below 0, or finish_time would raise.
    """
    _check_timetable(a_times, "a_times")
    _check_timetable(b_times, "b_times")
    _check_int(missions, 1, "missions")
    _check_int(out_leg, 1, "out_leg")
    _check_int(back_leg, 1, "back_leg")
    _check_int(start, 0, "start")
    return _run(a_times, b_times, missions, out_leg, back_leg, start)


class TripPlanner:
    """Answer many questions about the same two timetables."""

    def __init__(self, a_times: Sequence[int], b_times: Sequence[int]) -> None:
        _check_timetable(a_times, "a_times")
        _check_timetable(b_times, "b_times")
        self._a = list(a_times)
        size = len(self._a)
        # _back[i] is the arrival at A for a mission that leaves with departure i.
        self._back: List[Optional[int]] = [None] * size
        # jump[i] is the departure of the next mission. The value size means none.
        jump = [size] * (size + 1)
        i_next = j = 0
        for i, departure in enumerate(self._a):
            while j < len(b_times) and b_times[j] < departure + LEG_TIME:
                j += 1
            if j == len(b_times):
                break  # Later departures from A reach B too late as well.
            arrival = b_times[j] + LEG_TIME
            self._back[i] = arrival
            while i_next < size and self._a[i_next] < arrival:
                i_next += 1
            jump[i] = i_next
        # _jumps[k][i] is the departure used 2**k missions after departure i.
        self._jumps = [jump]
        while 2 ** len(self._jumps) < size:
            last = self._jumps[-1]
            self._jumps.append([last[last[i]] for i in range(size + 1)])

    def finish(self, start: int, missions: int) -> Optional[int]:
        """Return the finish time of `missions` missions that begin at `start`.

        Return None if a mission gets stuck. Raise ValueError when start is not
        an integer of at least 0 or missions is not an integer of at least 1.
        """
        _check_int(start, 0, "start")
        _check_int(missions, 1, "missions")
        if missions > len(self._a):
            return None  # Each mission needs its own departure from A.
        i = bisect_left(self._a, start)
        left = missions - 1
        for jump in self._jumps:
            if left & 1:
                i = jump[i]
            left >>= 1
        return None if i == len(self._a) else self._back[i]
