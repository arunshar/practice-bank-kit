"""g105: device event deduplication and ranking by best window score.

An event is a (device_id, timestamp, value) tuple.
"""

import heapq
from bisect import bisect_left, bisect_right, insort
from collections import deque
from typing import Deque, Dict, Iterable, List, Optional, Set, Tuple

Event = Tuple[str, int, int]
Counts = Tuple[int, int, int]
Ranking = List[Tuple[str, int]]

WINDOW = 300
MAX_TIMESTAMP = 10**9
MAX_VALUE = 10**4
_DIGITS = frozenset("0123456789")


def _check_window(window: int) -> None:
    if type(window) is not int or window < 1:
        raise ValueError("window must be a positive integer")


def _check_event(device: str, timestamp: int, value: int, min_value: int) -> None:
    if not isinstance(device, str) or device.split() != [device]:
        raise ValueError(f"bad device id: {device!r}")
    if type(timestamp) is not int or not 0 <= timestamp <= MAX_TIMESTAMP:
        raise ValueError(f"bad timestamp: {timestamp!r}")
    if type(value) is not int or not min_value <= value <= MAX_VALUE:
        raise ValueError(f"bad value: {value!r}")


def _collect(
    events: Iterable[Event], min_value: int
) -> Tuple[Counts, Dict[str, List[Tuple[int, int]]]]:
    """Drop repeated events and group the rest by device."""
    seen: Set[Event] = set()
    groups: Dict[str, List[Tuple[int, int]]] = {}
    total = 0
    for device, timestamp, value in events:
        _check_event(device, timestamp, value, min_value)
        total += 1
        key = (device, timestamp, value)
        if key in seen:
            continue
        seen.add(key)
        groups.setdefault(device, []).append((timestamp, value))
    return (total, len(seen), total - len(seen)), groups


def _rank_key(pair: Tuple[str, int]) -> Tuple[int, str]:
    return -pair[1], pair[0]


def _best_fixed(items: List[Tuple[int, int]], window: int) -> int:
    """Largest window sum for one device. Values must not be negative."""
    items.sort()
    best = running = right = 0
    for start, value in items:
        # Take in every event that is earlier than the end of this window.
        while right < len(items) and items[right][0] < start + window:
            running += items[right][1]
            right += 1
        best = max(best, running)
        running -= value  # this event leaves before the next start
    return best


def rank_devices(events: List[Event], window: int = WINDOW) -> Tuple[Counts, Ranking]:
    """Return ((total, unique, duplicates), [(device_id, score), ...]).

    A device score is its largest sum of values over windows [t, t + window)
    that start at one of its timestamps. Higher scores come first, and equal
    scores are ordered by device id.
    """
    _check_window(window)
    counts, groups = _collect(events, 0)
    ranking = [(device, _best_fixed(items, window)) for device, items in groups.items()]
    ranking.sort(key=_rank_key)
    return counts, ranking


def _parse_number(token: str) -> int:
    if not token or not set(token) <= _DIGITS:
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def solve(text: str) -> str:
    """Read the program input and return the program output.

    The input is a count n followed by n lines of "device_id timestamp value".
    The output is "total unique duplicates", then "device_id score" lines.
    """
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise ValueError("missing event count")
    count = _parse_number(lines[0].strip())
    if len(lines) - 1 != count:
        raise ValueError(f"expected {count} event lines, got {len(lines) - 1}")
    events: List[Event] = []
    for line in lines[1:]:
        fields = line.split()
        if len(fields) != 3:
            raise ValueError(f"bad event line: {line!r}")
        events.append((fields[0], _parse_number(fields[1]), _parse_number(fields[2])))
    counts, ranking = rank_devices(events)
    output = ["{} {} {}".format(*counts)]
    output.extend(f"{device} {score}" for device, score in ranking)
    return "\n".join(output)


# Variant 1: answers between arrivals.
class LiveScoreboard:
    """Device scores that stay current while events arrive in any order."""

    def __init__(self, window: int = WINDOW) -> None:
        _check_window(window)
        self._window = window
        self._seen: Set[Event] = set()
        self._total = 0
        self._times: Dict[str, List[int]] = {}
        self._sums: Dict[str, Dict[int, int]] = {}
        self._best: Dict[str, int] = {}

    def add(self, device_id: str, timestamp: int, value: int) -> bool:
        """Record one event. Return False if it repeats an earlier event."""
        _check_event(device_id, timestamp, value, 0)
        self._total += 1
        key = (device_id, timestamp, value)
        if key in self._seen:
            return False
        self._seen.add(key)

        times = self._times.setdefault(device_id, [])
        sums = self._sums.setdefault(device_id, {})
        if timestamp not in sums:
            insort(times, timestamp)
            sums[timestamp] = 0
        sums[timestamp] += value

        # Only windows that contain this timestamp changed, and none got smaller.
        first = bisect_left(times, timestamp - self._window + 1)
        last = bisect_right(times, timestamp)
        best = self._best.get(device_id, 0)
        running, right = 0, first
        for index in range(first, last):
            start = times[index]
            while right < len(times) and times[right] < start + self._window:
                running += sums[times[right]]
                right += 1
            best = max(best, running)
            running -= sums[start]
        self._best[device_id] = best
        return True

    def score(self, device_id: str) -> Optional[int]:
        """Return the device score, or None if the device has no events."""
        return self._best.get(device_id)

    def counts(self) -> Counts:
        """Return (total, unique, duplicates) for the events added so far."""
        return self._total, len(self._seen), self._total - len(self._seen)

    def ranking(self) -> Ranking:
        """Return (device_id, score) pairs, best first, ties by device id."""
        return sorted(self._best.items(), key=_rank_key)


# Variant 2: any window length up to the limit, and values may be negative.
def _best_any_length(items: List[Tuple[int, int]], window: int) -> int:
    sums: Dict[int, int] = {}
    for timestamp, value in items:
        sums[timestamp] = sums.get(timestamp, 0) + value
    times = sorted(sums)
    prefix = [0]
    for timestamp in times:
        prefix.append(prefix[-1] + sums[timestamp])

    best: Optional[int] = None
    starts: Deque[int] = deque()  # start indices, their prefix sums increasing
    for end, timestamp in enumerate(times):
        while starts and prefix[starts[-1]] >= prefix[end]:
            starts.pop()
        starts.append(end)
        while times[starts[0]] <= timestamp - window:
            starts.popleft()
        score = prefix[end + 1] - prefix[starts[0]]
        if best is None or score > best:
            best = score
    assert best is not None  # a device in the input has at least one event
    return best


def rank_devices_any_length(
    events: List[Event], window: int = WINDOW
) -> Tuple[Counts, Ranking]:
    """Like rank_devices, for values from -10000 to 10000.

    A device score is the largest sum over any non-empty window of at most
    `window` seconds, starting at any second.
    """
    _check_window(window)
    counts, groups = _collect(events, -MAX_VALUE)
    ranking = [(d, _best_any_length(items, window)) for d, items in groups.items()]
    ranking.sort(key=_rank_key)
    return counts, ranking


# Variant 3: only the first k places.
def top_devices(events: List[Event], k: int, window: int = WINDOW) -> Ranking:
    """Return the first k (device_id, score) pairs of the ranking."""
    if type(k) is not int or k < 0:
        raise ValueError("k must be a non-negative integer")
    _check_window(window)
    _, groups = _collect(events, 0)
    scores = ((d, _best_fixed(items, window)) for d, items in groups.items())
    return heapq.nsmallest(k, scores, key=_rank_key)
