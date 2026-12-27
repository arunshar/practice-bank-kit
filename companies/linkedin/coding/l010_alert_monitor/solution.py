"""Alert monitor: rolling count, severity histogram and next higher volume."""

from bisect import bisect_left, bisect_right
from collections import deque

MINUTE_SECONDS = 60
WINDOW_SECONDS = 15 * MINUTE_SECONDS
HOUR_SECONDS = 60 * MINUTE_SECONDS
SPIKE_MINUTES = 15
SEVERITIES = ("LOW", "MEDIUM", "HIGH")


def _check_non_negative_int(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0")


def _check_severity(severity: str) -> None:
    if severity not in SEVERITIES:
        raise ValueError(f"severity must be one of {', '.join(SEVERITIES)}")


def next_higher_indices(volumes: list[int]) -> list[int]:
    """Return, for each index, the first later index with a strictly larger volume.

    The entry is -1 when no later volume is larger. Raise ValueError when a
    volume is not an integer of at least 0.
    """
    answer = [-1] * len(volumes)
    # Indices still waiting for an answer. Their volumes never increase
    # from the bottom of the stack to the top.
    waiting: list[int] = []
    for index, volume in enumerate(volumes):
        _check_non_negative_int(volume, "volume")
        while waiting and volumes[waiting[-1]] < volume:
            answer[waiting.pop()] = index
        waiting.append(index)
    return answer


def next_higher_busy_minutes(timestamps: list[int]) -> dict[int, int]:
    """Answer the volume question only for the minutes that have an alert.

    A minute is timestamp // 60, and the timestamps are in non-decreasing
    order. Return minute -> the first later minute with a strictly larger
    number of alerts, or -1. Raise ValueError when a timestamp is not an
    integer of at least 0 or is earlier than the one before it.
    """
    volume_by_minute: dict[int, int] = {}
    previous = 0
    for timestamp in timestamps:
        _check_non_negative_int(timestamp, "time")
        if timestamp < previous:
            raise ValueError("timestamps must not decrease")
        previous = timestamp
        minute = timestamp // MINUTE_SECONDS
        volume_by_minute[minute] = volume_by_minute.get(minute, 0) + 1
    # Insertion order is time order, because the timestamps never decrease.
    minutes = list(volume_by_minute)
    later = next_higher_indices(list(volume_by_minute.values()))
    return {m: minutes[j] if j >= 0 else -1 for m, j in zip(minutes, later)}


class AlertMonitor:
    """Answer three questions about alerts that arrive in time order.

    Every time passed to a method must be an integer of at least 0 and must
    not be earlier than a time the object has already accepted. A call that
    breaks a rule raises ValueError and changes nothing.
    """

    def __init__(self) -> None:
        """Create a monitor with no alerts."""
        self._clock = 0
        # [timestamp, number of alerts at it], oldest first. One entry per
        # distinct second, so there are at most WINDOW_SECONDS + 1 entries.
        self._recent: deque[list[int]] = deque()
        self._recent_total = 0
        # Clock hour of the latest alert, and the counts inside it.
        self._hour = 0
        self._hour_counts = dict.fromkeys(SEVERITIES, 0)
        # [minute, volume] for minutes with alerts among the last SPIKE_MINUTES.
        self._minutes: deque[list[int]] = deque()
        self._first_minute: int | None = None

    def _advance(self, now: int) -> None:
        """Move the clock to now and drop alerts that left the rolling window."""
        _check_non_negative_int(now, "time")
        if now < self._clock:
            raise ValueError("time must not move backward")
        self._clock = now
        while self._recent and self._recent[0][0] < now - WINDOW_SECONDS:
            self._recent_total -= self._recent.popleft()[1]

    def record_alert(self, timestamp: int, severity: str) -> None:
        """Store one alert whose severity is in SEVERITIES."""
        # Check the label first, so that a rejected call moves nothing.
        _check_severity(severity)
        self._advance(timestamp)

        if self._recent and self._recent[-1][0] == timestamp:
            self._recent[-1][1] += 1
        else:
            self._recent.append([timestamp, 1])
        self._recent_total += 1

        hour = timestamp // HOUR_SECONDS
        if hour != self._hour:
            self._hour = hour
            self._hour_counts = dict.fromkeys(SEVERITIES, 0)
        self._hour_counts[severity] += 1

        minute = timestamp // MINUTE_SECONDS
        if self._first_minute is None:
            self._first_minute = minute
        if self._minutes and self._minutes[-1][0] == minute:
            self._minutes[-1][1] += 1
        else:
            self._minutes.append([minute, 1])
        while self._minutes[0][0] <= minute - SPIKE_MINUTES:
            self._minutes.popleft()

    def report_alerts_last_15_min(self, now: int) -> int:
        """Return the number of alerts at times t with now - 900 <= t <= now."""
        self._advance(now)
        return self._recent_total

    def report_severity_distribution(self, now: int) -> dict[str, int]:
        """Return severity -> count for the clock hour of the latest alert.

        Every name in SEVERITIES is a key, with 0 when it has no alert.
        """
        self._advance(now)
        return dict(self._hour_counts)

    def detect_alert_volume_spike(self) -> list[int]:
        """Return, for each recent minute, the next one with a strictly larger volume.

        The minutes are the 15 clock minutes that end with the minute of the
        latest alert, without any minute before the first alert. Index 0 is
        the oldest of them. Silent minutes have volume 0. An entry is -1 when
        no later minute is larger. With no alerts the result is an empty list.
        """
        if self._first_minute is None:
            return []
        last = self._minutes[-1][0]
        first = max(self._first_minute, last - SPIKE_MINUTES + 1)
        volume_by_minute = dict(self._minutes)
        return next_higher_indices(
            [volume_by_minute.get(m, 0) for m in range(first, last + 1)])


class AlertHistory:
    """Answer the count and histogram questions for any time, past or present.

    Alerts must be recorded in time order. Queries may use any integer time
    of at least 0, and alerts after that time are ignored. A call that breaks
    a rule raises ValueError and changes nothing.
    """

    def __init__(self) -> None:
        """Create a history with no alerts."""
        self._times: list[int] = []
        self._times_by_severity: dict[str, list[int]] = {
            severity: [] for severity in SEVERITIES}

    def record_alert(self, timestamp: int, severity: str) -> None:
        """Store one alert that is not earlier than the previous alert."""
        _check_severity(severity)
        _check_non_negative_int(timestamp, "time")
        if self._times and timestamp < self._times[-1]:
            raise ValueError("alerts must arrive in time order")
        self._times.append(timestamp)
        self._times_by_severity[severity].append(timestamp)

    def report_alerts_last_15_min(self, now: int) -> int:
        """Return the number of alerts at times t with now - 900 <= t <= now."""
        _check_non_negative_int(now, "time")
        return (bisect_right(self._times, now)
                - bisect_left(self._times, now - WINDOW_SECONDS))

    def report_severity_distribution(self, now: int) -> dict[str, int]:
        """Return severity -> count as it stood at time now.

        The counts cover the clock hour of the latest alert at or before now.
        Every name in SEVERITIES is a key.
        """
        _check_non_negative_int(now, "time")
        seen = bisect_right(self._times, now)
        if not seen:
            return dict.fromkeys(SEVERITIES, 0)
        start = self._times[seen - 1] // HOUR_SECONDS * HOUR_SECONDS
        return {
            severity: bisect_right(times, now) - bisect_left(times, start)
            for severity, times in self._times_by_severity.items()
        }


class VolumeStream:
    """Report the next higher minute for each minute as soon as it is known."""

    def __init__(self) -> None:
        """Create a stream in which the next closed minute has index 0."""
        self._next_minute = 0
        self._waiting: list[tuple[int, int]] = []  # (minute, volume)

    def close_minute(self, volume: int) -> list[tuple[int, int]]:
        """Accept the volume of the next minute and return the new answers.

        Each pair is (earlier_minute, this_minute), where this minute is the
        first later one with a strictly larger volume. Pairs are in increasing
        order of earlier_minute. Raise ValueError, and change nothing, when
        volume is not an integer of at least 0.
        """
        _check_non_negative_int(volume, "volume")
        minute = self._next_minute
        self._next_minute += 1
        settled: list[tuple[int, int]] = []
        while self._waiting and self._waiting[-1][1] < volume:
            settled.append((self._waiting.pop()[0], minute))
        self._waiting.append((minute, volume))
        settled.reverse()  # The newest minutes were settled first.
        return settled

    def unanswered(self) -> list[int]:
        """Return the closed minutes with no larger later minute yet, in order."""
        return [minute for minute, _ in self._waiting]
