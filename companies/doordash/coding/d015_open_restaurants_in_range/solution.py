"""d015: open restaurants within range of a city.

The interview supplies the City and Restaurant classes. This file only calls
them, so the two Protocol classes below describe the calls that it relies on.
"""

from __future__ import annotations

import math
import time
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait
from typing import Any, Callable, Hashable, Iterable, NamedTuple, Optional, Protocol, Union

MISSING_RECORD = "missing_record"
MISSING_CITY = "missing_city"
OPEN_CHECK_FAILED = "open_check_failed"
RANGE_CHECK_FAILED = "range_check_failed"
DEADLINE_PASSED = "deadline_passed"


class City(Protocol):
    """The supplied city type."""

    def is_within_range(self, other_city: "City", range: Any) -> bool:
        """Return True when other_city is within range of this city."""
        ...


class Restaurant(Protocol):
    """The supplied restaurant type."""

    city: Optional[City]

    def is_open(self) -> bool:
        """Return True when the restaurant is open at this moment."""
        ...


class Failure(NamedTuple):
    """One input record that was left out because it could not be verified."""

    index: int
    reason: str


class EligibilityReport(NamedTuple):
    """The eligible restaurants in input order, and the failures by index."""

    eligible: list
    failures: list


# These errors mean "the service did not answer". Any other exception is a bug
# in the code or in the supplied class, so it must reach the caller.
_SERVICE_ERRORS = (TimeoutError, ConnectionError)

# The thread library rejects very long waits, so a longer deadline is cut to one year.
_LONGEST_WAIT_SECONDS = 365 * 24 * 3600


def find_eligible_restaurants(
    restaurants: Optional[Iterable[Optional[Restaurant]]],
    target_city: Optional[City],
    range: Any,
) -> list:
    """Return the open restaurants whose city is within range of target_city.

    The result keeps the input order and keeps repeated records. A record that
    cannot be verified is left out. Missing input gives an empty list.
    """
    # The supplied signature names a parameter "range", so the builtin range()
    # is hidden inside this function.
    if restaurants is None or target_city is None:
        return []

    eligible = []
    for restaurant in restaurants:
        if restaurant is None:
            continue
        try:
            city = restaurant.city
            if city is None:
                continue
            # "and" stops at the first False, so a closed restaurant never
            # causes a range call.
            if restaurant.is_open() and target_city.is_within_range(city, range):
                eligible.append(restaurant)
        except _SERVICE_ERRORS:
            continue  # Leave out what we cannot verify. Production code logs it.
    return eligible


def find_eligible_with_report(
    restaurants: Optional[Iterable[Optional[Restaurant]]],
    target_city: City,
    range: Any,
) -> EligibilityReport:
    """Return the eligible restaurants together with the unverified records.

    Each unverified record gives one Failure with its input index and a reason.
    Raise ValueError when target_city is None.
    """
    _require_target(target_city)
    eligible = []
    failures = []
    for index, restaurant in enumerate(restaurants or ()):
        city, problem = _read_city(restaurant)
        if problem is not None:
            failures.append(Failure(index, problem))
            continue
        step = OPEN_CHECK_FAILED
        try:
            if not restaurant.is_open():
                continue
            step = RANGE_CHECK_FAILED
            if target_city.is_within_range(city, range):
                eligible.append(restaurant)
        except _SERVICE_ERRORS:
            failures.append(Failure(index, step))
    return EligibilityReport(eligible, failures)


def remove_repeated_restaurants(
    restaurants: Iterable[Optional[Restaurant]],
    record_key: Callable[[Restaurant], Optional[Hashable]],
) -> list:
    """Return the records in input order, with only the first one for each key.

    record_key(restaurant) gives the identity of a record. A record that is
    None, or whose key is None, is kept.
    """
    seen = set()
    kept = []
    for restaurant in restaurants:
        key = None if restaurant is None else record_key(restaurant)
        if key is not None:
            if key in seen:
                continue
            seen.add(key)
        kept.append(restaurant)
    return kept


def find_eligible_concurrently(
    restaurants: Optional[Iterable[Optional[Restaurant]]],
    target_city: City,
    range: Any,
    max_workers: int = 16,
    city_key: Optional[Callable[[City], Hashable]] = None,
    deadline_seconds: Optional[float] = None,
) -> EligibilityReport:
    """Return the same kind of report, for checks that are slow.

    At most max_workers checks are in flight at any moment. Cities with equal
    city_key values share one range check. Without city_key, only the same City
    object shares one. A record whose checks are unfinished after
    deadline_seconds is a Failure with the reason DEADLINE_PASSED. Raise
    ValueError when target_city is None, when max_workers is not a positive
    int, or when deadline_seconds is not a finite positive number.
    """
    _require_target(target_city)
    if isinstance(max_workers, bool) or not isinstance(max_workers, int) or max_workers < 1:
        raise ValueError("max_workers must be a positive int")
    if deadline_seconds is not None:
        if (
            isinstance(deadline_seconds, bool)
            or not isinstance(deadline_seconds, (int, float))
            or (isinstance(deadline_seconds, float) and not math.isfinite(deadline_seconds))
            or deadline_seconds <= 0
        ):
            raise ValueError("deadline_seconds must be a finite positive number")
    stop_at = None
    if deadline_seconds is not None:
        stop_at = time.monotonic() + min(deadline_seconds, _LONGEST_WAIT_SECONDS)

    records = list(restaurants or ())
    failures = []

    # Group the input indexes by city. The group keeps the City object alive,
    # so id() cannot be reused by another city during this call.
    groups: dict = {}
    for index, restaurant in enumerate(records):
        city, problem = _read_city(restaurant)
        if problem is not None:
            failures.append(Failure(index, problem))
            continue
        key = id(city) if city_key is None else city_key(city)
        groups.setdefault(key, (city, []))[1].append(index)

    pool = ThreadPoolExecutor(max_workers=max_workers)
    try:
        # Phase 1: one range check per distinct city.
        members = list(groups.values())
        answers = _run_checks(
            pool,
            [lambda city=city: target_city.is_within_range(city, range) for city, _ in members],
            RANGE_CHECK_FAILED,
            stop_at,
        )
        in_range = []
        for (_, indexes), answer in zip(members, answers):
            if isinstance(answer, str):
                failures.extend(Failure(index, answer) for index in indexes)
            elif answer:
                in_range.extend(indexes)

        # Phase 2: ask for the open state of the restaurants that are left.
        # This answer changes with time, so it is good to ask for it last.
        in_range.sort()
        answers = _run_checks(
            pool, [records[index].is_open for index in in_range], OPEN_CHECK_FAILED, stop_at
        )
    finally:
        # Do not wait here: after a deadline, a stuck call may still be running.
        pool.shutdown(wait=False, cancel_futures=True)

    eligible = []
    for index, answer in zip(in_range, answers):  # in_range is in input order
        if isinstance(answer, str):
            failures.append(Failure(index, answer))
        elif answer:
            eligible.append(records[index])
    failures.sort()
    return EligibilityReport(eligible, failures)


def _require_target(target_city: Optional[City]) -> None:
    if target_city is None:
        raise ValueError("target_city is required")


def _read_city(restaurant: Optional[Restaurant]) -> tuple:
    """Return (city, None), or (None, reason) when there is no usable city."""
    if restaurant is None:
        return None, MISSING_RECORD
    try:
        city = restaurant.city
    except _SERVICE_ERRORS:
        city = None
    return (None, MISSING_CITY) if city is None else (city, None)


def _run_checks(
    pool: ThreadPoolExecutor,
    checks: list,
    failure_reason: str,
    stop_at: Optional[float],
) -> list[Union[bool, str]]:
    """Run the checks in the pool. Return a bool or a failure reason for each."""

    def guarded(check: Callable[[], bool]) -> Union[bool, str]:
        try:
            return bool(check())
        except _SERVICE_ERRORS:
            return failure_reason

    if stop_at is not None and time.monotonic() >= stop_at:
        return [DEADLINE_PASSED] * len(checks)
    futures = [pool.submit(guarded, check) for check in checks]
    remaining = None if stop_at is None else max(0.0, stop_at - time.monotonic())
    # Service errors are already turned into reasons, so an exception here is a
    # bug. FIRST_EXCEPTION stops the wait early, and result() raises it again.
    done = wait(futures, timeout=remaining, return_when=FIRST_EXCEPTION).done
    for future in done:
        if future.exception() is not None:
            future.result()
    return [future.result() if future in done else DEADLINE_PASSED for future in futures]
