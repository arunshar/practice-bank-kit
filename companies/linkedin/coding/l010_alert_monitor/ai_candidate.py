"""Alert monitoring over an append-only stream.

AlertMonitor answers live queries in amortized constant time, AlertHistory
answers the same queries for any time with binary search, and VolumeStream
reports next higher minutes as each minute closes.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import deque

MINUTE_SECONDS = 60
WINDOW_SECONDS = 15 * MINUTE_SECONDS
HOUR_SECONDS = 60 * MINUTE_SECONDS
SPIKE_MINUTES = 15
SEVERITIES = ("LOW", "MEDIUM", "HIGH")


def _require_count(value: int, name: str) -> None:
    """Raise ValueError unless value is a plain integer of at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")


def _require_label(severity: str) -> None:
    """Raise ValueError unless severity is a known level."""
    if severity not in SEVERITIES:
        raise ValueError(f"unknown severity {severity!r}")


def next_higher_indices(volumes: list[int]) -> list[int]:
    """Return the index of the next strictly larger volume for each position, or -1.

    Uses a monotonic stack, so the running time is O(n).
    """
    result = [-1] * len(volumes)
    stack: list[int] = []
    for i, volume in enumerate(volumes):
        _require_count(volume, "volume")
        while stack and volumes[stack[-1]] < volume:
            result[stack.pop()] = i
        stack.append(i)
    return result


def next_higher_busy_minutes(timestamps: list[int]) -> dict[int, int]:
    """Return minute -> next busier minute or -1, for minutes that have alerts."""
    counts: dict[int, int] = {}
    previous = 0
    for timestamp in timestamps:
        _require_count(timestamp, "time")
        if timestamp < previous:
            raise ValueError("timestamps must not decrease")
        previous = timestamp
        minute = timestamp // MINUTE_SECONDS
        counts[minute] = counts.get(minute, 0) + 1
    minutes = list(counts)
    later = next_higher_indices(list(counts.values()))
    return {m: minutes[j] if j >= 0 else -1 for m, j in zip(minutes, later)}


class AlertMonitor:
    """Live view of an alert stream whose clock only moves forward."""

    def __init__(self) -> None:
        self._now = 0
        self._window: deque[tuple[int, int]] = deque()  # (second, alerts in it)
        self._window_total = 0
        self._hour = 0
        self._by_severity = dict.fromkeys(SEVERITIES, 0)
        self._volume_by_minute: dict[int, int] = {}
        self._first_minute: int | None = None
        self._last_minute: int | None = None

    def _move_to(self, now: int) -> None:
        """Advance the shared clock and expire old window state."""
        _require_count(now, "time")
        if now < self._now:
            raise ValueError(f"time moved backward from {self._now} to {now}")
        self._now = now

        cutoff = now - WINDOW_SECONDS
        while self._window and self._window[0][0] < cutoff:
            _, expired = self._window.popleft()
            self._window_total -= expired

    def record_alert(self, timestamp: int, severity: str) -> None:
        """Store one alert."""
        _require_label(severity)
        self._move_to(timestamp)

        if self._window and self._window[-1][0] == timestamp:
            _, count = self._window.pop()
            self._window.append((timestamp, count + 1))
        else:
            self._window.append((timestamp, 1))
        self._window_total += 1

        hour = timestamp // HOUR_SECONDS
        if hour != self._hour:
            self._hour = hour
            self._by_severity = dict.fromkeys(SEVERITIES, 0)
        self._by_severity[severity] += 1

        minute = timestamp // MINUTE_SECONDS
        if not self._first_minute:
            self._first_minute = minute
        self._last_minute = minute
        self._volume_by_minute[minute] = self._volume_by_minute.get(minute, 0) + 1
        for old in [m for m in self._volume_by_minute if m <= minute - SPIKE_MINUTES]:
            del self._volume_by_minute[old]

    def report_alerts_last_15_min(self, now: int) -> int:
        """Return the number of alerts with now - 900 <= t <= now."""
        self._move_to(now)
        return self._window_total

    def report_severity_distribution(self, now: int) -> dict[str, int]:
        """Return severity -> count for the clock hour of the latest alert."""
        self._move_to(now)
        return dict(self._by_severity)

    def detect_alert_volume_spike(self) -> list[int]:
        """Return, per recent minute, the index of the next busier minute, or -1."""
        if self._first_minute is None or self._last_minute is None:
            return []
        first = max(self._first_minute, self._last_minute - SPIKE_MINUTES + 1)
        minutes = range(first, self._last_minute + 1)
        return next_higher_indices(
            [self._volume_by_minute.get(m, 0) for m in minutes])


class AlertHistory:
    """Full alert history that can be queried at any past or present time."""

    def __init__(self) -> None:
        self._times: list[int] = []
        self._times_by_severity: dict[str, list[int]] = {
            severity: [] for severity in SEVERITIES
        }

    def _times_for(self, severity: str) -> list[int]:
        """Return the time list of a severity."""
        _require_label(severity)
        return self._times_by_severity[severity]

    def record_alert(self, timestamp: int, severity: str) -> None:
        """Store one alert. Alerts must arrive in time order."""
        _require_count(timestamp, "time")
        if self._times and timestamp < self._times[-1]:
            raise ValueError("alerts must arrive in time order")
        self._times.append(timestamp)
        self._times_for(severity).append(timestamp)

    def report_alerts_last_15_min(self, now: int) -> int:
        """Return the number of alerts with now - 900 <= t <= now."""
        _require_count(now, "time")
        return bisect_right(self._times, now) - bisect_left(
            self._times, now - WINDOW_SECONDS
        )

    def report_severity_distribution(self, now: int) -> dict[str, int]:
        """Return severity -> count for the hour of the latest alert up to now."""
        _require_count(now, "time")
        seen = bisect_right(self._times, now)
        if not seen:
            return dict.fromkeys(SEVERITIES, 0)
        anchor = self._times[seen - 1]
        hour_start = anchor - anchor % HOUR_SECONDS
        return {
            severity: bisect_right(times, now) - bisect_left(times, hour_start)
            for severity, times in self._times_by_severity.items()
        }


class VolumeStream:
    """Online version of next_higher_indices, fed one closed minute at a time."""

    def __init__(self) -> None:
        self._minute = 0
        self._stack: list[tuple[int, int]] = []  # (minute, volume)

    def close_minute(self, volume: int) -> list[tuple[int, int]]:
        """Accept the next minute's volume and return the (earlier, this) pairs it settles."""
        _require_count(volume, "volume")
        minute = self._minute
        self._minute += 1

        settled: list[tuple[int, int]] = []
        while self._stack and self._stack[-1][1] < volume:
            earlier, _ = self._stack.pop()
            settled.append((earlier, minute))
        self._stack.append((minute, volume))
        return settled

    def unanswered(self) -> list[int]:
        """Return the minutes that still have no higher later minute."""
        return [minute for minute, _ in self._stack]
