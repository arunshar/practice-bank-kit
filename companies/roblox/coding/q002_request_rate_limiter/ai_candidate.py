"""Sliding-window rate limiting for one stream, for users and experiences, and for any set of fields.

A request at time t is accepted when fewer than the cap of accepted requests lie in
(t - window, t] for every limit that applies to it. Expired timestamps are discarded as time
moves forward, so the batch functions run in time linear in the number of requests.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Deque, Dict, Hashable, List, Mapping, Optional, Sequence, Tuple

Limit = Tuple[int, int]


def _validate_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _validate_limit(window_length: int, max_requests: int) -> None:
    _validate_int("windowLength", window_length)
    _validate_int("maxRequests", max_requests)
    if window_length < 1:
        raise ValueError("windowLength must be at least 1")
    if max_requests < 0:
        raise ValueError("maxRequests must not be negative")


def _validate_timestamps(timestamps: Sequence[int]) -> None:
    for timestamp in timestamps:
        _validate_int("timestamp", timestamp)
    for earlier, later in zip(timestamps, timestamps[1:]):
        if later < earlier:
            raise ValueError("timestamps must be in nondecreasing order")


def _validate_field_names(given: Mapping[str, object], expected: Mapping[str, object]) -> None:
    if given.keys() != expected.keys():
        raise ValueError(f"expected fields {sorted(expected)}, got {sorted(given)}")


def _evict(window: Deque[int], cutoff: int) -> None:
    """Remove every timestamp at or before the cutoff."""
    while window and window[0] <= cutoff:
        window.popleft()


def rate_limiter(
    requestTimestamps: List[int], windowLength: int, maxRequests: int
) -> List[bool]:
    """Decide each request against a single shared window."""
    _validate_limit(windowLength, maxRequests)
    _validate_timestamps(requestTimestamps)

    window: Deque[int] = deque()
    decisions: List[bool] = []
    for timestamp in requestTimestamps:
        _evict(window, timestamp - windowLength)
        accepted = len(window) < maxRequests
        if accepted:
            window.append(timestamp)
        decisions.append(accepted)
    return decisions


def per_entity_rate_limiter(
    requestTimestamps: List[int],
    userIds: List[int],
    experienceIds: List[str],
    windowLength: int,
    maxRequests: int,
) -> List[bool]:
    """Decide each request against the window of its user and the window of its experience."""
    _validate_limit(windowLength, maxRequests)
    _validate_timestamps(requestTimestamps)
    if len(userIds) != len(requestTimestamps) or len(experienceIds) != len(requestTimestamps):
        raise ValueError("all request lists must have the same length")

    by_user: Dict[int, List[int]] = defaultdict(list)
    by_experience: Dict[str, List[int]] = defaultdict(list)
    decisions: List[bool] = []
    for timestamp, user, experience in zip(requestTimestamps, userIds, experienceIds):
        cutoff = timestamp - windowLength
        by_user[user] = [seen for seen in by_user[user] if seen > cutoff]
        by_experience[experience] = [seen for seen in by_experience[experience] if seen > cutoff]

        accepted = (
            len(by_user[user]) < maxRequests
            and len(by_experience[experience]) < maxRequests
        )
        if accepted:
            by_user[user].append(timestamp)
            by_experience[experience].append(timestamp)
        decisions.append(accepted)
    return decisions


def multi_field_rate_limiter(
    requestTimestamps: List[int],
    fieldsByName: Mapping[str, Sequence[Hashable]],
    windowLength: int,
    maxRequests: int,
) -> List[bool]:
    """Decide each request against every field, with the same limit for all fields."""
    _validate_limit(windowLength, maxRequests)
    limits = {name: (windowLength, maxRequests) for name in fieldsByName}
    return multi_field_rate_limiter_with_limits(requestTimestamps, fieldsByName, limits)


def multi_field_rate_limiter_with_limits(
    requestTimestamps: List[int],
    fieldsByName: Mapping[str, Sequence[Hashable]],
    limitsByName: Mapping[str, Tuple[int, int]],
) -> List[bool]:
    """Decide each request against every field, where each field has its own (window, cap)."""
    _validate_field_names(fieldsByName, limitsByName)
    for window_length, max_requests in limitsByName.values():
        _validate_limit(window_length, max_requests)
    _validate_timestamps(requestTimestamps)
    for name, values in fieldsByName.items():
        if len(values) != len(requestTimestamps):
            raise ValueError(f"field {name!r} must have one value per request")

    windows: Dict[str, Dict[Hashable, Deque[int]]] = {
        name: defaultdict(deque) for name in fieldsByName
    }
    decisions: List[bool] = []
    for i, timestamp in enumerate(requestTimestamps):
        accepted = True
        for name, (window_length, max_requests) in limitsByName.items():
            window = windows[name][fieldsByName[name][i]]
            _evict(window, timestamp - window_length)
            if len(window) < max_requests:
                window.append(timestamp)
            else:
                accepted = False
        decisions.append(accepted)
    return decisions


class StreamingRateLimiter:
    """Online limiter that decides one request at a time and forgets idle entities."""

    def __init__(self, limitsByName: Mapping[str, Tuple[int, int]]) -> None:
        for window_length, max_requests in limitsByName.values():
            _validate_limit(window_length, max_requests)
        self._limits: Dict[str, Limit] = dict(limitsByName)
        self._last_timestamp: Optional[int] = None
        self._events: Dict[str, Deque[Tuple[int, Hashable]]] = {
            name: deque() for name in self._limits
        }
        self._active: Dict[str, Dict[Hashable, int]] = {name: {} for name in self._limits}

    def allow(self, timestamp: int, valuesByName: Mapping[str, Hashable]) -> bool:
        """Return True and record the request when every field has room."""
        _validate_int("timestamp", timestamp)
        if self._last_timestamp is not None and timestamp < self._last_timestamp:
            raise ValueError("timestamps must be in nondecreasing order")
        _validate_field_names(valuesByName, self._limits)
        for value in valuesByName.values():
            hash(value)

        self._last_timestamp = timestamp
        accepted = all(
            self._has_room(name, value, timestamp) for name, value in valuesByName.items()
        )
        if accepted:
            for name, value in valuesByName.items():
                self._events[name].append((timestamp, value))
                self._active[name][value] = self._active[name].get(value, 0) + 1
        return accepted

    def tracked_entities(self) -> int:
        """Return how many (field, value) pairs currently have stored state."""
        return sum(len(active) for active in self._active.values())

    def _has_room(self, name: str, value: Hashable, timestamp: int) -> bool:
        """Expire old events of one field, then compare the value's count with the cap."""
        window_length, max_requests = self._limits[name]
        events, active = self._events[name], self._active[name]
        while events and events[0][0] <= timestamp - window_length:
            _, expired = events.popleft()
            active[expired] -= 1
            if active[expired] == 0:
                del active[expired]
        return active.get(value, 0) < max_requests
