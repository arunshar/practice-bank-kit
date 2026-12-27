"""a064: count the customers who came in on two or more calendar dates."""

import json
import os
import tempfile
import zlib
from datetime import date, datetime, timezone, tzinfo
from typing import Dict, Iterable, List, Optional, Set, Tuple

Record = Tuple[str, int]  # (customer_id, seconds since the epoch)


def _check_whole(name: str, value: int, least: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be a whole number of at least {least}")


def _check_zone(zone: tzinfo) -> None:
    if not isinstance(zone, tzinfo):
        raise ValueError("zone must be a tzinfo")


def _check_customer(customer_id: str) -> None:
    if not isinstance(customer_id, str) or not customer_id:
        raise ValueError("customer_id must be a nonempty string")


def _day(entry_time: int, zone: tzinfo) -> int:
    """Turn a time into the number of its local calendar date."""
    _check_whole("time", entry_time, 0)
    try:
        return datetime.fromtimestamp(entry_time, zone).toordinal()
    except (OverflowError, OSError, ValueError) as error:
        raise ValueError("time is too large for a calendar date") from error


class RepeatCustomerCounter:
    """Count repeat customers while entries arrive one at a time, in any order."""

    def __init__(self, zone: tzinfo = timezone.utc) -> None:
        """Use `zone` for calendar dates. Raise ValueError if it is no tzinfo."""
        _check_zone(zone)
        self._zone = zone
        # Customer -> the first date we processed, or None once counted.
        self._first_day: Dict[str, Optional[int]] = {}
        self._repeats = 0

    def record(self, customer_id: str, entry_time: int) -> bool:
        """Take in one entry. Return True only if it makes a new repeat customer.

        Raise ValueError for an invalid argument, and then change nothing.
        """
        _check_customer(customer_id)
        return self._add(customer_id, _day(entry_time, self._zone))

    def _add(self, customer_id: str, day: int) -> bool:
        # An unknown customer gets this date, so the comparison below is equal.
        first = self._first_day.setdefault(customer_id, day)
        if first is None or first == day:
            return False
        self._first_day[customer_id] = None
        self._repeats += 1
        return True

    def count(self) -> int:
        """Return the number of repeat customers so far."""
        return self._repeats


def count_repeat_customers(
    records: Iterable[Record], zone: tzinfo = timezone.utc
) -> int:
    """Return how many customers have entries on two or more dates in `zone`.

    Raise ValueError for an invalid record or zone.
    """
    counter = RepeatCustomerCounter(zone)
    for customer_id, entry_time in records:
        counter.record(customer_id, entry_time)
    return counter.count()


def count_repeat_customers_between(
    records: Iterable[Record], start: int, end: int, zone: tzinfo = timezone.utc
) -> int:
    """Return the repeat customers among entries with start <= time < end.

    Raise ValueError for an invalid argument or if start > end. Records outside
    the window are checked too.
    """
    _check_whole("start", start, 0)
    _check_whole("end", end, 0)
    if start > end:
        raise ValueError("start must not be later than end")
    counter = RepeatCustomerCounter(zone)
    for customer_id, entry_time in records:
        _check_customer(customer_id)
        day = _day(entry_time, zone)
        if start <= entry_time < end:
            counter._add(customer_id, day)
    return counter.count()


def repeat_counts_by_period(
    records: Iterable[Record],
    days: int,
    anchor: date,
    zone: tzinfo = timezone.utc,
) -> List[Tuple[date, int]]:
    """Return (first_date, repeat customers) for each block of `days` dates.

    One block starts on `anchor`. The list covers every block from the one with
    the earliest entry to the one with the latest entry, in date order. Raise
    ValueError for an invalid argument, or if a block starts before year 1.
    """
    _check_whole("days", days, 1)
    if not isinstance(anchor, date) or isinstance(anchor, datetime):
        raise ValueError("anchor must be a date")
    _check_zone(zone)
    origin = anchor.toordinal()
    # Block number -> its own counter. Floor division also handles dates
    # before the anchor, because Python rounds toward minus infinity.
    blocks: Dict[int, RepeatCustomerCounter] = {}
    for customer_id, entry_time in records:
        _check_customer(customer_id)
        day = _day(entry_time, zone)
        block = (day - origin) // days
        if block not in blocks:
            blocks[block] = RepeatCustomerCounter(zone)
        blocks[block]._add(customer_id, day)
    if not blocks:
        return []
    if origin + min(blocks) * days < 1:
        raise ValueError("a block starts before the first supported date")
    return [
        (
            date.fromordinal(origin + block * days),
            blocks[block].count() if block in blocks else 0,
        )
        for block in range(min(blocks), max(blocks) + 1)
    ]


class SlidingRepeatCounter:
    """Count customers with entries on two or more of the last `days` dates."""

    def __init__(self, days: int, zone: tzinfo = timezone.utc) -> None:
        """Set the window length in dates. Raise ValueError if it is invalid."""
        _check_whole("days", days, 1)
        _check_zone(zone)
        self._days = days
        self._zone = zone
        self._clock = 0  # latest time seen
        self._today: Optional[int] = None
        # Customer -> (latest date, second latest different date or None).
        self._top_two: Dict[str, Tuple[int, Optional[int]]] = {}
        # Latest date -> customers, used to forget customers.
        self._by_latest: Dict[int, Set[str]] = {}
        # Second latest date -> number of customers, used to lower the answer.
        self._by_second: Dict[int, int] = {}
        self._repeats = 0

    def record(self, customer_id: str, entry_time: int) -> None:
        """Take in one entry. It may be earlier than entries already recorded.

        An entry later than the clock moves the clock. An entry whose date has
        left the window has no effect. Raise ValueError for an invalid argument,
        and then change nothing.
        """
        _check_customer(customer_id)
        day = _day(entry_time, self._zone)
        if entry_time > self._clock or self._today is None:
            self._advance(entry_time, day)
        elif day > self._today:
            # A late entry can still have a later local date, because a zone
            # offset change can turn the local date back for an hour.
            self._advance(self._clock, day)
        assert self._today is not None
        cutoff = self._today - self._days  # this date and older ones are out
        if day <= cutoff:
            return

        latest, second = self._top_two.get(customer_id, (None, None))
        if second is not None and second <= cutoff:
            second = None  # _advance already took it out of the answer
        if day in (latest, second):
            return
        # Three different dates at most. Keep the two latest ones.
        kept = sorted((d for d in (latest, second, day) if d is not None))[-2:]
        new_latest = kept[-1]
        new_second = kept[0] if len(kept) == 2 else None

        if new_latest != latest:
            if latest is not None:
                self._by_latest[latest].remove(customer_id)
                if not self._by_latest[latest]:
                    del self._by_latest[latest]
            self._by_latest.setdefault(new_latest, set()).add(customer_id)
        if new_second != second:
            if second is not None:
                self._by_second[second] -= 1
                if not self._by_second[second]:
                    del self._by_second[second]
                self._repeats -= 1
            if new_second is not None:
                self._by_second[new_second] = self._by_second.get(new_second, 0) + 1
                self._repeats += 1
        self._top_two[customer_id] = (new_latest, new_second)

    def count(self, now: int) -> int:
        """Return the customers with two or more dates in the window at `now`.

        The window is the date of `now` and the `days - 1` dates before it. If
        the local date has stepped back, the latest date seen ends the window.
        Raise ValueError for an invalid `now` or one before the latest time
        seen, and then change nothing.
        """
        day = _day(now, self._zone)
        if now < self._clock:
            raise ValueError("now must not be earlier than the latest time seen")
        self._advance(now, day)
        return self._repeats

    def stored_customers(self) -> int:
        """Return how many customers are remembered.

        Only customers with an entry date in the current window are kept.
        """
        return len(self._top_two)

    def _advance(self, now: int, day: int) -> None:
        """Move the clock to `now` and drop the dates that leave the window."""
        self._clock = now
        previous = self._today
        if previous is None:
            self._today = day
            return
        # A local date can step back for an hour when a zone changes its offset
        # just after midnight. The window itself never moves back.
        day = max(day, previous)
        self._today = day
        # No stored date is later than `previous`, so a long jump stays cheap.
        last_out = min(day - self._days, previous)
        for gone in range(previous - self._days + 1, last_out + 1):
            self._repeats -= self._by_second.pop(gone, 0)
            for customer_id in self._by_latest.pop(gone, ()):
                del self._top_two[customer_id]


def count_repeat_customers_large(
    records: Iterable[Record],
    max_files: int,
    work_dir: Optional[str] = None,
    zone: tzinfo = timezone.utc,
) -> int:
    """Return the same answer as count_repeat_customers for a very large log.

    `records` is read once and is never held in memory as a whole. At most
    `max_files` temporary files are used, inside `work_dir` or the system
    default, and none remain afterward. Raise ValueError for invalid input.
    """
    _check_whole("max_files", max_files, 1)
    _check_zone(zone)
    with tempfile.TemporaryDirectory(dir=work_dir) as folder:
        paths = [os.path.join(folder, f"part{i}.jsonl") for i in range(max_files)]
        files = []
        try:
            for path in paths:
                files.append(open(path, "w", encoding="ascii"))
            for customer_id, entry_time in records:
                _check_customer(customer_id)
                day = _day(entry_time, zone)
                # crc32 gives the same value in every process. Python's own
                # hash() of a string does not, so it is unsafe across workers.
                key = zlib.crc32(customer_id.encode("utf-8", "surrogatepass"))
                files[key % max_files].write(json.dumps([customer_id, day]) + "\n")
        finally:
            for file in files:
                file.close()

        total = 0
        for path in paths:
            # All entries of one customer are in one file, so the counts add up.
            counter = RepeatCustomerCounter(zone)
            with open(path, encoding="ascii") as file:
                for line in file:
                    customer_id, day = json.loads(line)
                    counter._add(customer_id, day)
            total += counter.count()
        return total
