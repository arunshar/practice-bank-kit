"""a200: a set whose elements expire.

An element added at time t with lifetime ttl is present for times in
[t, t + ttl). Times passed to one object never decrease.
"""

from __future__ import annotations

import heapq
import sys
from bisect import bisect_right
from typing import Callable

_DIGITS = frozenset("0123456789")
# A rebuild happens only when the queue holds more than 2 * live + _SLACK items.
_SLACK = 8


def _check_count(value: int, name: str) -> None:
    """Raise ValueError unless value is a non-negative integer."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")


def _check_element(x: str) -> None:
    if not isinstance(x, str):
        raise ValueError(f"element must be a string, got {x!r}")


class TimedSet:
    """A set of strings in which each element lives for a limited time."""

    def __init__(self) -> None:
        self._expiry: dict[str, int] = {}  # element -> first time it is absent
        # Min-heap of (expiry, element). An item is stale when the dictionary
        # no longer holds that exact expiry for the element.
        self._queue: list[tuple[int, str]] = []
        self._now = 0

    def add(self, x: str, t: int, ttl: int) -> None:
        """Put x into the set at time t until time t + ttl, replacing any old expiry."""
        _check_element(x)
        _check_count(ttl, "ttl")
        self._advance(t)
        if ttl == 0:
            self._expiry.pop(x, None)
        else:
            self._expiry[x] = t + ttl
            heapq.heappush(self._queue, (t + ttl, x))
        self._compact()

    def contains(self, x: str, t: int) -> bool:
        """Return True if x is in the set at time t."""
        _check_element(x)
        self._advance(t)
        return x in self._expiry

    def remove(self, x: str, t: int) -> None:
        """Take x out of the set at time t. A missing element is ignored."""
        _check_element(x)
        self._advance(t)
        self._expiry.pop(x, None)
        self._compact()

    def size(self, t: int) -> int:
        """Return how many elements are in the set at time t."""
        self._advance(t)
        return len(self._expiry)

    def records(self) -> int:
        """Return how many stored records the object holds right now."""
        return len(self._queue)

    def _advance(self, t: int) -> None:
        """Move the current time to t and drop everything that has expired."""
        _check_count(t, "t")
        if t < self._now:
            raise ValueError(f"time went backwards: {t} is before {self._now}")
        self._now = t
        while self._queue and self._queue[0][0] <= t:
            expiry, x = heapq.heappop(self._queue)
            if self._expiry.get(x) == expiry:  # skip stale items
                del self._expiry[x]
        self._compact()

    def _compact(self) -> None:
        """Rebuild the queue when stale items outnumber the live ones."""
        if len(self._queue) > 2 * len(self._expiry) + _SLACK:
            self._queue = [(expiry, x) for x, expiry in self._expiry.items()]
            heapq.heapify(self._queue)


class ExpiringSet:
    """A set of strings with lifetimes, timed by a function the caller supplies.

    clock takes no arguments and returns the current time as a non-negative
    integer. Lifetimes use the same unit as the clock.
    """

    def __init__(self, clock: Callable[[], int]) -> None:
        self._clock = clock
        self._items = TimedSet()

    def add(self, x: str, ttl: int) -> None:
        """Put x into the set for ttl time units, starting now."""
        self._items.add(x, self._clock(), ttl)

    def contains(self, x: str) -> bool:
        """Return True if x is in the set now."""
        return self._items.contains(x, self._clock())

    def remove(self, x: str) -> None:
        """Take x out of the set. A missing element is ignored."""
        self._items.remove(x, self._clock())

    def size(self) -> int:
        """Return how many elements are in the set now."""
        return self._items.size(self._clock())


def _parse_number(token: str) -> int:
    if not token or not set(token) <= _DIGITS:
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def run_commands(text: str) -> list[str]:
    """Run the commands in text and return one "true" or "false" per CONTAINS.

    The first line holds q, and each of the next q lines holds one command.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 1:
        raise ValueError("the first line must hold q")
    q = _parse_number(lines[0][0])
    if q < 1 or q != len(lines) - 1:
        raise ValueError("q must be positive and match the number of commands")

    timed = TimedSet()
    output: list[str] = []
    for parts in lines[1:]:
        name, args = parts[0], parts[1:]
        if name == "ADD" and len(args) == 3:
            timed.add(args[0], _parse_number(args[1]), _parse_number(args[2]))
        elif name == "CONTAINS" and len(args) == 2:
            present = timed.contains(args[0], _parse_number(args[1]))
            output.append("true" if present else "false")
        elif name == "REMOVE" and len(args) == 2:
            timed.remove(args[0], _parse_number(args[1]))
        else:
            raise ValueError(f"bad command: {' '.join(parts)!r}")
    return output


class TimeMap:
    """Values stored under a key at increasing times, read back as of a time."""

    def __init__(self) -> None:
        self._times: dict[str, list[int]] = {}
        self._values: dict[str, list[str]] = {}

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Store value for key at timestamp, which must be later than the last one for key."""
        _check_count(timestamp, "timestamp")
        times = self._times.setdefault(key, [])
        if times and timestamp <= times[-1]:
            raise ValueError("timestamps for one key must strictly increase")
        times.append(timestamp)
        self._values.setdefault(key, []).append(value)

    def get(self, key: str, timestamp: int) -> str:
        """Return the latest value for key stored at or before timestamp, else ""."""
        _check_count(timestamp, "timestamp")
        index = bisect_right(self._times.get(key, []), timestamp)
        return self._values[key][index - 1] if index else ""


if __name__ == "__main__":
    for line in run_commands(sys.stdin.read()):
        print(line)
