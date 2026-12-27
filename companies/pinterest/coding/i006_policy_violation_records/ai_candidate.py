"""Policy violation log: distinct-pin counts by policy and by date range.

Provides a simple log, an indexed log for many range queries, an offline batch
counter, and a timestamp-based log for posts.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from datetime import date

PinRecord = tuple[int, str, str]
PostRecord = Sequence  # [post_id: int, policy: str, timestamp: int]


def _require_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def _require_policy(value: object) -> str:
    if not isinstance(value, str) or value == "":
        raise ValueError(f"policy must be a non-empty string, got {value!r}")
    return value


def _require_date(value: object) -> str:
    """Return the value if it is a real day in YYYY-MM-DD form."""
    if not isinstance(value, str) or not value.isascii() or len(value) != 10:
        raise ValueError(f"date must be YYYY-MM-DD, got {value!r}")
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError(f"date must be YYYY-MM-DD, got {value!r}")
    return value


def _require_date_range(start_date: object, end_date: object) -> tuple[str, str]:
    start, end = _require_date(start_date), _require_date(end_date)
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    return start, end


def _unpack(record: object) -> tuple:
    if not isinstance(record, (list, tuple)) or len(record) != 3:
        raise ValueError(f"a record must have exactly three fields, got {record!r}")
    return tuple(record)


def _clean_pin_records(records: Iterable[PinRecord]) -> list[PinRecord]:
    """Validate the records and drop exact repeats, keeping first-seen order."""
    unique: dict[PinRecord, None] = {}
    for record in records:
        pin, policy, day = _unpack(record)
        key = (_require_int(pin, "pin id"), _require_policy(policy), _require_date(day))
        unique[key] = None
    return list(unique)


class ViolationLog:
    """Distinct-pin queries over a fixed list of (pin id, policy, date) records."""

    def __init__(self, records: Iterable[PinRecord]) -> None:
        self._records = _clean_pin_records(records)
        self._pins_by_policy: dict[str, set[int]] = defaultdict(set)
        for pin, policy, _ in self._records:
            self._pins_by_policy[policy].add(pin)

    def unique_pins_for_policy(self, policy: str) -> int:
        """Return the number of distinct pins that ever broke the policy."""
        return len(self._pins_by_policy.get(_require_policy(policy), ()))

    def unique_pins_in_range(self, start_date: str, end_date: str) -> int:
        """Return the number of distinct pins with a violation in the range."""
        start, end = _require_date_range(start_date, end_date)
        return len({pin for pin, _, day in self._records if start <= day <= end})

    def unique_pins_per_policy_in_range(
        self, start_date: str, end_date: str
    ) -> dict[str, int]:
        """Return policy -> number of distinct pins in the range."""
        start, end = _require_date_range(start_date, end_date)
        pins: dict[str, set[int]] = defaultdict(set)
        for pin, policy, day in self._records:
            if start <= day <= end:
                pins[policy].add(pin)
        return {policy: len(group) for policy, group in pins.items()}


class ManyQueryViolationLog:
    """Same answers as ViolationLog, tuned for many range queries.

    Records are sorted by date so a range is found by binary search, and the
    per-policy breakdown is cached for ranges that are asked for repeatedly.
    """

    def __init__(self, records: Iterable[PinRecord]) -> None:
        self._records = sorted(_clean_pin_records(records), key=lambda r: r[2])
        self._days = [day for _, _, day in self._records]
        pins_by_policy: dict[str, set[int]] = defaultdict(set)
        for pin, policy, _ in self._records:
            pins_by_policy[policy].add(pin)
        self._policy_counts = {p: len(pins) for p, pins in pins_by_policy.items()}
        self._breakdown_cache: dict[tuple[str, str], dict[str, int]] = {}

    def _matching(self, start: str, end: str) -> list[PinRecord]:
        low = bisect_left(self._days, start)
        high = bisect_right(self._days, end)
        return self._records[low:high]

    def unique_pins_for_policy(self, policy: str) -> int:
        """Return the number of distinct pins that ever broke the policy."""
        return self._policy_counts.get(_require_policy(policy), 0)

    def unique_pins_in_range(self, start_date: str, end_date: str) -> int:
        """Return the number of distinct pins with a violation in the range."""
        start, end = _require_date_range(start_date, end_date)
        return len({pin for pin, _, _ in self._matching(start, end)})

    def unique_pins_per_policy_in_range(
        self, start_date: str, end_date: str
    ) -> dict[str, int]:
        """Return policy -> number of distinct pins in the range."""
        key = _require_date_range(start_date, end_date)
        if key not in self._breakdown_cache:
            pins: dict[str, set[int]] = defaultdict(set)
            for pin, policy, _ in self._matching(*key):
                pins[policy].add(pin)
            self._breakdown_cache[key] = {p: len(group) for p, group in pins.items()}
        return self._breakdown_cache[key]


class _FenwickTree:
    """Point updates and prefix sums in O(log n)."""

    def __init__(self, size: int) -> None:
        self._tree = [0] * (size + 1)

    def add(self, index: int, delta: int) -> None:
        i = index + 1
        while i < len(self._tree):
            self._tree[i] += delta
            i += i & -i

    def prefix_sum(self, count: int) -> int:
        """Return the sum of the first `count` values."""
        total = 0
        while count > 0:
            total += self._tree[count]
            count -= count & -count
        return total


def count_unique_pins_for_ranges(
    records: Iterable[PinRecord], ranges: Iterable[tuple[str, str]]
) -> list[int]:
    """Return the distinct-pin count for each range, in the order given.

    Ranges are processed by end date while a Fenwick tree marks the latest row
    of every pin, for O((n + q) log n + q log q) total time.
    """
    rows = sorted((day, pin) for pin, _, day in _clean_pin_records(records))
    days = [day for day, _ in rows]
    queries = [_require_date_range(start, end) for start, end in ranges]
    answers = [0] * len(queries)

    marks = _FenwickTree(len(rows))
    latest_row: dict[int, int] = {}
    next_row = 0
    for index in sorted(range(len(queries)), key=lambda i: queries[i][1]):
        start, end = queries[index]
        while next_row < len(rows) and days[next_row] < end:
            pin = rows[next_row][1]
            if pin in latest_row:
                marks.add(latest_row[pin], -1)
            latest_row[pin] = next_row
            marks.add(next_row, 1)
            next_row += 1
        first_row = bisect_left(days, start)
        answers[index] = len(latest_row) - marks.prefix_sum(first_row)
    return answers


class PostViolationLog:
    """Queries over [post id, policy, timestamp] records sorted by timestamp."""

    def __init__(self, records: Iterable[PostRecord]) -> None:
        self._rows: list[tuple[int, str]] = []
        self._times: list[int] = []
        self._posts_by_policy: dict[str, set[int]] = defaultdict(set)
        self._policies_by_post: dict[int, set[str]] = defaultdict(set)
        seen: set[tuple[int, str, int]] = set()
        previous: int | None = None
        for record in records:
            post, policy, timestamp = _unpack(record)
            _require_int(post, "post id")
            _require_policy(policy)
            _require_int(timestamp, "timestamp")
            if previous is not None and timestamp < previous:
                raise ValueError("records must be sorted by timestamp")
            previous = timestamp
            if (post, policy, timestamp) in seen:
                continue
            seen.add((post, policy, timestamp))
            self._rows.append((post, policy))
            self._times.append(timestamp)
            self._posts_by_policy[policy].add(post)
            self._policies_by_post[post].add(policy)

    def _matching(self, start: int, end: int) -> list[tuple[int, str]]:
        _require_int(start, "start")
        _require_int(end, "end")
        if start > end:
            raise ValueError(f"start {start} is after end {end}")
        low = bisect_left(self._times, start)
        high = bisect_right(self._times, end)
        return self._rows[low:high]

    def unique_posts_for_policy(self, policy: str) -> int:
        """Return the number of distinct posts that ever broke the policy."""
        return len(self._posts_by_policy.get(_require_policy(policy), ()))

    def policies_for_post(self, post_id: int) -> list[str]:
        """Return the policies the post broke, in alphabetical order."""
        return sorted(self._policies_by_post.get(_require_int(post_id, "post id"), ()))

    def unique_posts_at(self, timestamp: int) -> int:
        """Return the number of distinct posts recorded at exactly this time."""
        return self.unique_posts_in_range(timestamp, timestamp)

    def unique_posts_in_range(self, start: int, end: int) -> int:
        """Return the number of distinct posts recorded in the range."""
        return len({post for post, _ in self._matching(start, end)})

    def violation_records_per_policy_in_range(
        self, start: int, end: int
    ) -> dict[str, int]:
        """Return policy -> number of violation records in the range."""
        return dict(Counter(policy for _, policy in self._matching(start, end)))

    def unique_posts_per_policy_in_range(self, start: int, end: int) -> dict[str, int]:
        """Return policy -> number of distinct posts in the range."""
        posts: dict[str, set[int]] = defaultdict(set)
        for post, policy in self._matching(start, end):
            posts[policy].add(post)
        return {policy: len(group) for policy, group in posts.items()}
