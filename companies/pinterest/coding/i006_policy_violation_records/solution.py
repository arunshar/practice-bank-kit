"""Policy violation record aggregation: count different pins, never rows."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Iterable, Sequence
from datetime import date

PinRecord = tuple[int, str, str]
PostRecord = Sequence  # [post_id: int, policy: str, timestamp: int]


# ---------------------------------------------------------------- validation
def _check_int(value: object, name: str) -> int:
    # bool is a subclass of int, so it needs its own test.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def _check_policy(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"policy must be a non-empty string, got {value!r}")
    return value


def _check_date(value: object) -> str:
    """Accept only YYYY-MM-DD. In this form, string order equals date order."""
    if not isinstance(value, str) or len(value) != 10 or not value.isascii():
        raise ValueError(f"date must look like YYYY-MM-DD, got {value!r}")
    # fromisoformat also accepts week dates such as 2026-W10-1, so compare the
    # parsed day with the input. It raises ValueError for an unreal day.
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError(f"date must look like YYYY-MM-DD, got {value!r}")
    return value


def _check_date_range(start_date: object, end_date: object) -> tuple[str, str]:
    start, end = _check_date(start_date), _check_date(end_date)
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    return start, end


def _check_shape(record: object) -> None:
    # A set of three values also has length 3, but its order means nothing.
    if not isinstance(record, (list, tuple)) or len(record) != 3:
        raise ValueError(f"a record needs three fields in order, got {record!r}")


def _check_pin_records(records: Iterable[PinRecord]) -> list[PinRecord]:
    """Return checked records, with exact repeats removed."""
    seen: dict[PinRecord, None] = {}
    for record in records:
        _check_shape(record)
        pin, policy, day = record
        seen[(_check_int(pin, "pin id"), _check_policy(policy), _check_date(day))] = None
    return list(seen)


# -------------------------------------------------------------- base problem
class ViolationLog:
    """Answers counting questions about a fixed list of (pin id, policy, date)."""

    def __init__(self, records: Iterable[PinRecord]) -> None:
        """Store the records. Raise ValueError when a record is malformed."""
        self._records = _check_pin_records(records)
        self._pins_by_policy: dict[str, set[int]] = defaultdict(set)
        for pin, policy, _ in self._records:
            self._pins_by_policy[policy].add(pin)

    def unique_pins_for_policy(self, policy: str) -> int:
        """Return how many different pins broke the policy on any date."""
        # .get avoids creating an empty entry for an unknown policy.
        return len(self._pins_by_policy.get(_check_policy(policy), ()))

    def unique_pins_in_range(self, start_date: str, end_date: str) -> int:
        """Return how many different pins broke any policy, both ends included."""
        start, end = _check_date_range(start_date, end_date)
        return len({pin for pin, _, day in self._records if start <= day <= end})

    def unique_pins_per_policy_in_range(
        self, start_date: str, end_date: str
    ) -> dict[str, int]:
        """Return policy -> number of different pins, both ends included.

        A policy without a match is left out.
        """
        start, end = _check_date_range(start_date, end_date)
        pins: dict[str, set[int]] = defaultdict(set)
        for pin, policy, day in self._records:
            if start <= day <= end:
                pins[policy].add(pin)
        return {policy: len(group) for policy, group in pins.items()}


# ------------------------------------------------- variant: many range queries
class ManyQueryViolationLog:
    """Gives the same answers as ViolationLog, for many range questions."""

    def __init__(self, records: Iterable[PinRecord]) -> None:
        """Store the records. Raise ValueError when a record is malformed."""
        self._records = sorted(_check_pin_records(records), key=lambda r: r[2])
        self._days = [day for _, _, day in self._records]
        pins_by_policy: dict[str, set[int]] = defaultdict(set)
        for pin, policy, _ in self._records:
            pins_by_policy[policy].add(pin)
        # The log is fixed, so the counts are enough and the sets can go.
        self._policy_counts = {p: len(pins) for p, pins in pins_by_policy.items()}

    def _slice(self, start_date: str, end_date: str) -> range:
        start, end = _check_date_range(start_date, end_date)
        # First index with day >= start, then first index with day > end.
        return range(bisect_left(self._days, start), bisect_right(self._days, end))

    def unique_pins_for_policy(self, policy: str) -> int:
        """Return how many different pins broke the policy on any date."""
        return self._policy_counts.get(_check_policy(policy), 0)

    def unique_pins_in_range(self, start_date: str, end_date: str) -> int:
        """Return how many different pins broke any policy, both ends included."""
        return len({self._records[i][0] for i in self._slice(start_date, end_date)})

    def unique_pins_per_policy_in_range(
        self, start_date: str, end_date: str
    ) -> dict[str, int]:
        """Return policy -> number of different pins, both ends included.

        A policy without a match is left out.
        """
        pins: dict[str, set[int]] = defaultdict(set)
        for i in self._slice(start_date, end_date):
            pin, policy, _ = self._records[i]
            pins[policy].add(pin)
        return {policy: len(group) for policy, group in pins.items()}


# ------------------------------------------ variant: all ranges known up front
def count_unique_pins_for_ranges(
    records: Iterable[PinRecord], ranges: Iterable[tuple[str, str]]
) -> list[int]:
    """Return, for each (start, end) range, how many different pins broke any
    policy in it. Both ends are included, and answers follow the input order.
    """
    rows = sorted((day, pin) for pin, _, day in _check_pin_records(records))
    days = [day for day, _ in rows]
    checked = [_check_date_range(start, end) for start, end in ranges]
    answers = [0] * len(checked)

    # Fenwick tree over row positions. A position holds 1 exactly when it is
    # the latest row, among the rows read so far, for its pin.
    tree = [0] * (len(rows) + 1)

    def add(position: int, delta: int) -> None:
        i = position + 1
        while i < len(tree):
            tree[i] += delta
            i += i & -i

    def marks_before(position: int) -> int:
        total, i = 0, position
        while i > 0:
            total += tree[i]
            i -= i & -i
        return total

    latest: dict[int, int] = {}  # pin -> position of its latest row so far
    read = 0
    for q in sorted(range(len(checked)), key=lambda index: checked[index][1]):
        start, end = checked[q]
        while read < len(rows) and days[read] <= end:
            pin = rows[read][1]
            if pin in latest:
                add(latest[pin], -1)
            latest[pin] = read
            add(read, 1)
            read += 1
        # A pin is in the range exactly when its latest row is at or after start.
        answers[q] = len(latest) - marks_before(bisect_left(days, start))
    return answers


# ------------------------------------------ variant: five timestamp queries
class PostViolationLog:
    """Answers questions about [post id, policy, timestamp] records in time order."""

    def __init__(self, records: Iterable[PostRecord]) -> None:
        """Store the records.

        Raise ValueError when a record is malformed or the timestamps decrease.
        """
        self._posts: list[int] = []
        self._policies: list[str] = []
        self._times: list[int] = []
        self._posts_by_policy: dict[str, set[int]] = defaultdict(set)
        self._policies_by_post: dict[int, set[str]] = defaultdict(set)
        for record in records:
            _check_shape(record)
            post = _check_int(record[0], "post id")
            policy = _check_policy(record[1])
            time = _check_int(record[2], "timestamp")
            if self._times and time < self._times[-1]:
                raise ValueError("records must be sorted by timestamp")
            self._posts.append(post)
            self._policies.append(policy)
            self._times.append(time)
            self._posts_by_policy[policy].add(post)
            self._policies_by_post[post].add(policy)

    def _slice(self, start: int, end: int) -> range:
        _check_int(start, "start")
        _check_int(end, "end")
        if start > end:
            raise ValueError(f"start {start} is after end {end}")
        return range(bisect_left(self._times, start), bisect_right(self._times, end))

    def unique_posts_for_policy(self, policy: str) -> int:
        """Return how many different posts broke the policy at any time."""
        return len(self._posts_by_policy.get(_check_policy(policy), ()))

    def policies_for_post(self, post_id: int) -> list[str]:
        """Return the different policies the post broke, in alphabetical order."""
        return sorted(self._policies_by_post.get(_check_int(post_id, "post id"), ()))

    def unique_posts_at(self, timestamp: int) -> int:
        """Return how many different posts have a record at exactly this time."""
        return self.unique_posts_in_range(timestamp, timestamp)

    def unique_posts_in_range(self, start: int, end: int) -> int:
        """Return how many different posts have a record, both ends included."""
        return len({self._posts[i] for i in self._slice(start, end)})

    def violation_records_per_policy_in_range(
        self, start: int, end: int
    ) -> dict[str, int]:
        """Return policy -> number of records, both ends included.

        Every record counts, also an exact repeat. A policy without a match is
        left out.
        """
        counts: dict[str, int] = defaultdict(int)
        for i in self._slice(start, end):
            counts[self._policies[i]] += 1
        return dict(counts)

    def unique_posts_per_policy_in_range(self, start: int, end: int) -> dict[str, int]:
        """Return policy -> number of different posts, both ends included.

        A policy without a match is left out.
        """
        posts: dict[str, set[int]] = defaultdict(set)
        for i in self._slice(start, end):
            posts[self._policies[i]].add(self._posts[i])
        return {policy: len(group) for policy, group in posts.items()}
