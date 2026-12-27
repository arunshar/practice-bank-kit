"""q002: Rate limiter over a moving time window, then limits per user and per experience."""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Deque, Dict, Hashable, List, Mapping, Sequence, Tuple


def _require_int(name: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_limit(window_length: int, max_requests: int) -> None:
    _require_int("windowLength", window_length)
    _require_int("maxRequests", max_requests)
    if window_length < 1:
        raise ValueError(f"windowLength must be at least 1, got {window_length}")
    if max_requests < 0:
        raise ValueError(f"maxRequests must be at least 0, got {max_requests}")


def _check_timestamps(timestamps: Sequence[int]) -> None:
    for i, timestamp in enumerate(timestamps):
        _require_int("timestamp", timestamp)
        if i and timestamp < timestamps[i - 1]:
            raise ValueError(f"timestamps must be sorted, but position {i} goes backward")


def _check_same_names(names: Mapping[str, object], limits: Mapping[str, object]) -> None:
    if set(names) != set(limits):
        raise ValueError(f"field names {sorted(names)} do not match limits {sorted(limits)}")


def _drop_expired(window: Deque[int], timestamp: int, window_length: int) -> None:
    # The live window is (timestamp - window_length, timestamp], so <= is the right test.
    cutoff = timestamp - window_length
    while window and window[0] <= cutoff:
        window.popleft()


# ---------------------------------------------------------------- Part 1

def rate_limiter(
    requestTimestamps: List[int], windowLength: int, maxRequests: int
) -> List[bool]:
    """Return True for each accepted request and False for each denied request."""
    _check_limit(windowLength, maxRequests)
    _check_timestamps(requestTimestamps)

    accepted: Deque[int] = deque()  # accepted timestamps, oldest first
    decisions: List[bool] = []
    for timestamp in requestTimestamps:
        _drop_expired(accepted, timestamp, windowLength)
        has_room = len(accepted) < maxRequests
        if has_room:
            accepted.append(timestamp)  # denied requests are never stored
        decisions.append(has_room)
    return decisions


# ---------------------------------------------------------------- Part 2

def per_entity_rate_limiter(
    requestTimestamps: List[int],
    userIds: List[int],
    experienceIds: List[str],
    windowLength: int,
    maxRequests: int,
) -> List[bool]:
    """Return True for each request whose user and experience both have room."""
    _check_limit(windowLength, maxRequests)
    _check_timestamps(requestTimestamps)
    # zip would silently drop the tail of the longer lists.
    if not len(requestTimestamps) == len(userIds) == len(experienceIds):
        raise ValueError("the three request lists must have the same length")

    # Two maps keep user 7 and experience 7 apart.
    user_windows: Dict[int, Deque[int]] = defaultdict(deque)
    experience_windows: Dict[str, Deque[int]] = defaultdict(deque)
    decisions: List[bool] = []
    for timestamp, user, experience in zip(requestTimestamps, userIds, experienceIds):
        user_window = user_windows[user]
        experience_window = experience_windows[experience]
        _drop_expired(user_window, timestamp, windowLength)
        _drop_expired(experience_window, timestamp, windowLength)

        # Check both windows before writing to either one.
        has_room = len(user_window) < maxRequests and len(experience_window) < maxRequests
        if has_room:
            user_window.append(timestamp)
            experience_window.append(timestamp)
        decisions.append(has_room)
    return decisions


# ---------------------------------------------------------------- Variants 1 and 2

def multi_field_rate_limiter(
    requestTimestamps: List[int],
    fieldsByName: Mapping[str, Sequence[Hashable]],
    windowLength: int,
    maxRequests: int,
) -> List[bool]:
    """Return True for each request that has room in every field, under one shared limit."""
    _check_limit(windowLength, maxRequests)
    limits = {name: (windowLength, maxRequests) for name in fieldsByName}
    return multi_field_rate_limiter_with_limits(requestTimestamps, fieldsByName, limits)


def multi_field_rate_limiter_with_limits(
    requestTimestamps: List[int],
    fieldsByName: Mapping[str, Sequence[Hashable]],
    limitsByName: Mapping[str, Tuple[int, int]],
) -> List[bool]:
    """Return True for each request that has room in every field.

    limitsByName maps each field name to its (windowLength, maxRequests) pair.
    """
    _check_same_names(fieldsByName, limitsByName)
    for window_length, max_requests in limitsByName.values():
        _check_limit(window_length, max_requests)
    _check_timestamps(requestTimestamps)
    for name, values in fieldsByName.items():
        if len(values) != len(requestTimestamps):
            raise ValueError(f"field {name!r} must have one value per request")

    windows: Dict[str, Dict[Hashable, Deque[int]]] = {
        name: defaultdict(deque) for name in fieldsByName
    }
    decisions: List[bool] = []
    for i, timestamp in enumerate(requestTimestamps):
        current: List[Deque[int]] = []
        has_room = True
        for name, values in fieldsByName.items():
            window_length, max_requests = limitsByName[name]
            window = windows[name][values[i]]
            _drop_expired(window, timestamp, window_length)
            current.append(window)
            has_room = has_room and len(window) < max_requests
        if has_room:
            for window in current:
                window.append(timestamp)
        decisions.append(has_room)
    return decisions


# ---------------------------------------------------------------- Variant 3

class StreamingRateLimiter:
    """Decides requests one at a time.

    limitsByName maps each field name to its (windowLength, maxRequests) pair.
    """

    def __init__(self, limitsByName: Mapping[str, Tuple[int, int]]) -> None:
        for window_length, max_requests in limitsByName.values():
            _check_limit(window_length, max_requests)
        self._limits = dict(limitsByName)
        self._latest: int | None = None
        # Each field has one time-ordered queue over all of its values, plus a live count
        # per value. The queue expires every value, including those that never return.
        self._queues: Dict[str, Deque[Tuple[int, Hashable]]] = {
            name: deque() for name in self._limits
        }
        self._counts: Dict[str, Dict[Hashable, int]] = {name: {} for name in self._limits}

    def allow(self, timestamp: int, valuesByName: Mapping[str, Hashable]) -> bool:
        """Return True when the request is accepted.

        Timestamps may not go backward between calls.
        """
        # Every check runs before the first change, so a failed call leaves no trace.
        _require_int("timestamp", timestamp)
        if self._latest is not None and timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._latest}")
        _check_same_names(valuesByName, self._limits)
        for value in valuesByName.values():
            hash(value)  # raises TypeError for an unhashable value

        self._latest = timestamp
        has_room = True
        for name, (window_length, max_requests) in self._limits.items():
            self._expire(name, timestamp - window_length)
            if self._counts[name].get(valuesByName[name], 0) >= max_requests:
                has_room = False  # keep looping, because every field must still expire
        if has_room:
            for name, value in valuesByName.items():
                self._queues[name].append((timestamp, value))
                self._counts[name][value] = self._counts[name].get(value, 0) + 1
        return has_room

    def tracked_entities(self) -> int:
        """Return the number of (field, value) pairs with stored state."""
        return sum(len(counts) for counts in self._counts.values())

    def _expire(self, name: str, cutoff: int) -> None:
        queue, counts = self._queues[name], self._counts[name]
        while queue and queue[0][0] <= cutoff:
            _, value = queue.popleft()
            counts[value] -= 1
            if counts[value] == 0:
                del counts[value]
