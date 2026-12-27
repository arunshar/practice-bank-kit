"""Tests for d015. The City and Restaurant classes here are local stand-ins."""

import random
import threading
import time
import unittest

from solution import (
    DEADLINE_PASSED,
    MISSING_CITY,
    MISSING_RECORD,
    OPEN_CHECK_FAILED,
    RANGE_CHECK_FAILED,
    EligibilityReport,
    Failure,
    find_eligible_concurrently,
    find_eligible_restaurants,
    find_eligible_with_report,
    remove_repeated_restaurants,
)


class CallLog:
    """Counts calls and the largest number of calls in flight."""

    def __init__(self):
        self.lock = threading.Lock()
        self.calls = []
        self.active = 0
        self.peak = 0

    def __call__(self, kind, name, pause=0.0):
        with self.lock:
            self.calls.append((kind, name))
            self.active += 1
            self.peak = max(self.peak, self.active)
        if pause:
            time.sleep(pause)
        with self.lock:
            self.active -= 1

    def count(self, kind):
        return sum(1 for seen, _ in self.calls if seen == kind)


class FakeCity:
    """A city on a line. The distance limit itself counts as within range."""

    def __init__(self, name, position, log=None, error=None, pause=0.0):
        self.name, self.position = name, position
        self.log, self.error, self.pause = log, error, pause

    def is_within_range(self, other_city, limit):
        if other_city.log:
            other_city.log("range", other_city.name, other_city.pause)
        if other_city.error:
            raise other_city.error
        return abs(self.position - other_city.position) <= limit


class FakeRestaurant:
    def __init__(self, name, city, is_open=True, log=None, error=None, pause=0.0, hook=None):
        self.name, self.city, self.open_now = name, city, is_open
        self.log, self.error, self.pause, self.hook = log, error, pause, hook

    def is_open(self):
        if self.log:
            self.log("open", self.name, self.pause)
        if self.hook:
            self.hook()
        if self.error:
            raise self.error
        return self.open_now


class UnreadableCity:
    """A restaurant whose city lookup fails."""

    name = "unreadable"

    @property
    def city(self):
        raise ConnectionError("no answer")

    def is_open(self):
        return True


HOME = FakeCity("Home", 0)
ALL_FINDERS = (
    ("base", find_eligible_restaurants),
    ("report", lambda r, t, d: find_eligible_with_report(r, t, d).eligible),
    ("concurrent", lambda r, t, d: find_eligible_concurrently(r, t, d).eligible),
)
REPORTERS = (
    ("report", find_eligible_with_report),
    ("concurrent", find_eligible_concurrently),
)


def names(restaurants):
    return [restaurant.name for restaurant in restaurants]


def example_one():
    near, edge, far = FakeCity("Near", 3), FakeCity("Edge", 10), FakeCity("Far", 11)
    return [
        FakeRestaurant("A", edge),
        FakeRestaurant("B", near, is_open=False),
        FakeRestaurant("C", far),
        FakeRestaurant("D", near),
        FakeRestaurant("E", HOME),
    ]


def example_two():
    near = FakeCity("Near", 3)
    return [
        FakeRestaurant("A", near),
        None,
        FakeRestaurant("B", None),
        FakeRestaurant("C", near, error=TimeoutError()),
        FakeRestaurant("D", FakeCity("Lost", 4, error=ConnectionError())),
        FakeRestaurant("E", near),
    ]


class SharedBehavior(unittest.TestCase):
    def test_example_one_order_and_limit(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(names(finder(example_one(), HOME, 10)), ["A", "D", "E"])

    def test_example_two_unverified_records(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(names(finder(example_two(), HOME, 10)), ["A", "E"])

    def test_example_three_repeated_records(self):
        near = FakeCity("Near", 3)
        first, second = FakeRestaurant("A", near), FakeRestaurant("B", near)
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                found = finder([first, second, first], HOME, 10)
                self.assertEqual(len(found), 3)
                self.assertTrue(found[0] is first and found[1] is second and found[2] is first)

    def test_empty_and_none_input(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(finder([], HOME, 10), [])
                self.assertEqual(finder(None, HOME, 10), [])

    def test_any_iterable_and_input_unchanged(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(names(finder(iter(example_one()), HOME, 10)), ["A", "D", "E"])
                rows = example_one()
                copy = list(rows)
                finder(rows, HOME, 10)
                self.assertEqual(rows, copy)

    def test_range_zero(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(names(finder(example_one(), HOME, 0)), ["E"])

    def test_target_asks_about_the_restaurant_city(self):
        """The call direction matters, and the range is passed unchanged."""
        seen = []

        class Target:
            def is_within_range(self, other_city, limit):
                seen.append((other_city, limit))
                return True

        marker, city = object(), object()
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                seen.clear()
                self.assertEqual(len(finder([FakeRestaurant("A", city)], Target(), marker)), 1)
                self.assertEqual(len(seen), 1)
                self.assertIs(seen[0][0], city)
                self.assertIs(seen[0][1], marker)

    def test_unreadable_city_is_left_out(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(finder([UnreadableCity()], HOME, 10), [])

    def test_unexpected_errors_reach_the_caller(self):
        near = FakeCity("Near", 3)
        broken_open = [FakeRestaurant("A", near), FakeRestaurant("B", near, error=KeyError("bug"))]
        broken_range = [FakeRestaurant("A", FakeCity("Bad", 1, error=RuntimeError("bug")))]
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                with self.assertRaises(KeyError):
                    finder(broken_open, HOME, 10)
                with self.assertRaises(RuntimeError):
                    finder(broken_range, HOME, 10)


class CallCount(unittest.TestCase):
    def test_no_wasted_calls(self):
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                log = CallLog()
                rows = [
                    FakeRestaurant("closed-far", FakeCity("closed-far", 50, log), False, log),
                    FakeRestaurant("good", FakeCity("good", 1, log), True, log),
                ]
                self.assertEqual(names(finder(rows, HOME, 10)), ["good"])
                by_name = [name for _, name in log.calls]
                # One False answer settles a record, so a second call is waste.
                self.assertEqual(by_name.count("closed-far"), 1)
                self.assertEqual(by_name.count("good"), 2)


class MissingTarget(unittest.TestCase):
    def test_base_returns_empty(self):
        self.assertEqual(find_eligible_restaurants(example_one(), None, 10), [])

    def test_reports_raise(self):
        for label, reporter in REPORTERS:
            with self.subTest(label), self.assertRaises(ValueError):
                reporter(example_one(), None, 10)


class Reports(unittest.TestCase):
    def test_example_two_reasons(self):
        expected = [
            Failure(1, MISSING_RECORD),
            Failure(2, MISSING_CITY),
            Failure(3, OPEN_CHECK_FAILED),
            Failure(4, RANGE_CHECK_FAILED),
        ]
        for label, reporter in REPORTERS:
            with self.subTest(label):
                report = reporter(example_two(), HOME, 10)
                self.assertIsInstance(report, EligibilityReport)
                self.assertEqual(names(report.eligible), ["A", "E"])
                self.assertEqual(report.failures, expected)

    def test_a_clear_no_is_not_a_failure(self):
        for label, reporter in REPORTERS:
            with self.subTest(label):
                self.assertEqual(reporter(example_one(), HOME, 10).failures, [])

    def test_unreadable_city_reason(self):
        for label, reporter in REPORTERS:
            with self.subTest(label):
                report = reporter([UnreadableCity()], HOME, 10)
                self.assertEqual(report.failures, [Failure(0, MISSING_CITY)])


class RemoveRepeated(unittest.TestCase):
    def test_first_record_wins_and_order_stays(self):
        rows = [FakeRestaurant(name, HOME) for name in ("A", "B", "A", "C", "B")]
        kept = remove_repeated_restaurants(rows, lambda r: r.name)
        self.assertEqual(names(kept), ["A", "B", "C"])
        self.assertIs(kept[0], rows[0])
        self.assertIs(kept[1], rows[1])

    def test_missing_keys_and_records_are_kept(self):
        rows = [FakeRestaurant(None, HOME), None, FakeRestaurant(None, HOME), None]
        self.assertEqual(remove_repeated_restaurants(rows, lambda r: r.name), rows)

    def test_falsy_keys_are_real_keys(self):
        rows = [FakeRestaurant(0, HOME), FakeRestaurant(0, HOME)]
        self.assertEqual(remove_repeated_restaurants(rows, lambda r: r.name), rows[:1])

    def test_empty(self):
        self.assertEqual(remove_repeated_restaurants([], lambda r: r.name), [])


class Concurrent(unittest.TestCase):
    def test_checks_really_overlap(self):
        """Each open check waits until four of them are running together."""
        barrier = threading.Barrier(4, timeout=5)
        near = FakeCity("Near", 1)
        rows = [FakeRestaurant(str(i), near, hook=barrier.wait) for i in range(4)]
        report = find_eligible_concurrently(rows, HOME, 10, max_workers=4)
        self.assertEqual(names(report.eligible), ["0", "1", "2", "3"])

    def test_in_flight_limit(self):
        for limit in (1, 3):
            with self.subTest(limit):
                log = CallLog()
                rows = [
                    FakeRestaurant(str(i), FakeCity(str(i), 1, log, pause=0.003), True, log, pause=0.003)
                    for i in range(20)
                ]
                report = find_eligible_concurrently(rows, HOME, 10, max_workers=limit)
                self.assertEqual(len(report.eligible), 20)
                self.assertLessEqual(log.peak, limit)

    def test_order_when_later_records_finish_first(self):
        near = FakeCity("Near", 1)
        rows = [FakeRestaurant(str(i), near, pause=0.02 * (5 - i), log=CallLog()) for i in range(5)]
        report = find_eligible_concurrently(rows, HOME, 10, max_workers=5)
        self.assertEqual(names(report.eligible), ["0", "1", "2", "3", "4"])

    def test_order_across_interleaved_cities(self):
        one, two = FakeCity("One", 1), FakeCity("Two", 2)
        rows = [FakeRestaurant(str(i), (one, two)[i % 2]) for i in range(6)]
        report = find_eligible_concurrently(rows, HOME, 10)
        self.assertEqual(names(report.eligible), ["0", "1", "2", "3", "4", "5"])

    def test_one_range_check_per_city_key(self):
        log = CallLog()
        rows = [FakeRestaurant(str(i), FakeCity(f"c{i % 3}", i % 3, log)) for i in range(30)]
        report = find_eligible_concurrently(rows, HOME, 1, city_key=lambda c: c.name)
        self.assertEqual(names(report.eligible), [str(i) for i in range(30) if i % 3 <= 1])
        self.assertEqual(log.count("range"), 3)

    def test_same_city_object_is_shared_without_a_key(self):
        log = CallLog()
        near = FakeCity("Near", 1, log)
        rows = [FakeRestaurant(str(i), near) for i in range(10)]
        self.assertEqual(len(find_eligible_concurrently(rows, HOME, 10).eligible), 10)
        self.assertEqual(log.count("range"), 1)

    def test_equal_names_do_not_merge_without_a_key(self):
        rows = [
            FakeRestaurant("near", FakeCity("Springfield", 1)),
            FakeRestaurant("far", FakeCity("Springfield", 99)),
        ]
        self.assertEqual(names(find_eligible_concurrently(rows, HOME, 10).eligible), ["near"])

    def test_failed_city_fails_every_member(self):
        lost = FakeCity("Lost", 1, error=TimeoutError())
        rows = [FakeRestaurant("A", lost), FakeRestaurant("B", HOME), FakeRestaurant("C", lost)]
        report = find_eligible_concurrently(rows, HOME, 10)
        self.assertEqual(names(report.eligible), ["B"])
        self.assertEqual(
            report.failures, [Failure(0, RANGE_CHECK_FAILED), Failure(2, RANGE_CHECK_FAILED)]
        )

    def test_deadline_returns_the_finished_part(self):
        release = threading.Event()
        self.addCleanup(release.set)
        near = FakeCity("Near", 1)
        rows = [
            FakeRestaurant("A", near),
            FakeRestaurant("stuck", near, hook=lambda: release.wait(20)),
            FakeRestaurant("B", near),
        ]
        started = time.monotonic()
        report = find_eligible_concurrently(rows, HOME, 10, max_workers=2, deadline_seconds=0.5)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(names(report.eligible), ["A", "B"])
        self.assertEqual(report.failures, [Failure(1, DEADLINE_PASSED)])

    def test_deadline_in_the_range_checks(self):
        release = threading.Event()
        self.addCleanup(release.set)

        class StuckTarget:
            def is_within_range(self, other_city, limit):
                release.wait(20)
                return True

        rows = [FakeRestaurant("A", HOME), FakeRestaurant("B", HOME)]
        report = find_eligible_concurrently(rows, StuckTarget(), 10, deadline_seconds=0.1)
        self.assertEqual(report.eligible, [])
        self.assertEqual(report.failures, [Failure(0, DEADLINE_PASSED), Failure(1, DEADLINE_PASSED)])

    def test_no_new_calls_start_after_the_deadline(self):
        release = threading.Event()
        self.addCleanup(release.set)
        log = CallLog()
        far, near = FakeCity("Far", 99), FakeCity("Near", 1)

        class HalfStuckTarget:
            def is_within_range(self, other_city, limit):
                if other_city is far:
                    release.wait(20)
                return True

        rows = [FakeRestaurant("A", near, log=log), FakeRestaurant("B", far, log=log)]
        report = find_eligible_concurrently(rows, HalfStuckTarget(), 10, deadline_seconds=0.1)
        self.assertEqual(report.failures, [Failure(0, DEADLINE_PASSED), Failure(1, DEADLINE_PASSED)])
        self.assertEqual(log.calls, [])

    def test_generous_deadline_changes_nothing(self):
        report = find_eligible_concurrently(example_one(), HOME, 10, deadline_seconds=30)
        self.assertEqual(names(report.eligible), ["A", "D", "E"])
        self.assertEqual(report.failures, [])

    def test_very_long_deadline(self):
        for seconds in (1e10, 1e300, 10**400):
            with self.subTest(digits=len(str(seconds))):
                report = find_eligible_concurrently(example_one(), HOME, 10, deadline_seconds=seconds)
                self.assertEqual(names(report.eligible), ["A", "D", "E"])

    def test_unexpected_error_wins_over_a_stuck_check(self):
        """A bug must reach the caller at once, even when another check never returns."""
        release = threading.Event()
        self.addCleanup(release.set)
        near = FakeCity("Near", 1)
        rows = [
            FakeRestaurant("stuck", near, hook=lambda: release.wait(20)),
            FakeRestaurant("bug", near, error=KeyError("bug")),
        ]
        started = time.monotonic()
        with self.assertRaises(KeyError):
            find_eligible_concurrently(rows, HOME, 10, max_workers=2)
        self.assertLess(time.monotonic() - started, 5)

    def test_bad_settings(self):
        for workers in (0, -1, True, 2.0, None):
            with self.subTest(workers=workers), self.assertRaises(ValueError):
                find_eligible_concurrently([], HOME, 10, max_workers=workers)
        for seconds in (0, -1, float("nan"), float("inf"), True, "5"):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                find_eligible_concurrently([], HOME, 10, deadline_seconds=seconds)


class RandomizedAndLarge(unittest.TestCase):
    def test_against_a_truth_table(self):
        rng = random.Random(15)
        for _ in range(150):
            limit = rng.randint(0, 6)
            cities = [
                FakeCity(str(i), rng.randint(-8, 8), error=TimeoutError() if rng.random() < 0.2 else None)
                for i in range(5)
            ]
            rows, expected, required, allowed = [], [], set(), set()
            for index in range(rng.randint(0, 25)):
                if rng.random() < 0.08:
                    rows.append(None)
                    required.add(index)
                    continue
                city = None if rng.random() < 0.08 else rng.choice(cities)
                state = rng.choice([True, True, False, None])  # None means an error
                error = ConnectionError() if state is None else None
                rows.append(FakeRestaurant(index, city, bool(state), error=error))
                if city is None:
                    required.add(index)
                    continue
                near = None if city.error else abs(city.position) <= limit
                if state and near:
                    expected.append(index)
                elif None in (state, near):
                    # A clear False on the other check may hide the error.
                    allowed.add(index)
                    if False not in (state, near):
                        required.add(index)
            for label, finder in ALL_FINDERS:
                with self.subTest(label):
                    self.assertEqual(names(finder(rows, HOME, limit)), expected)
            for label, reporter in REPORTERS:
                with self.subTest(label):
                    failed = [failure.index for failure in reporter(rows, HOME, limit).failures]
                    self.assertEqual(failed, sorted(set(failed)))
                    self.assertTrue(required <= set(failed) <= required | allowed)

    def test_hundred_thousand_records(self):
        cities = [FakeCity(str(i), i) for i in range(100)]
        rows = [FakeRestaurant(i, cities[i % 100], i % 2 == 0) for i in range(100_000)]
        expected = [i for i in range(100_000) if i % 2 == 0 and i % 100 <= 10]
        for label, finder in ALL_FINDERS:
            with self.subTest(label):
                self.assertEqual(names(finder(rows, HOME, 10)), expected)


if __name__ == "__main__":
    unittest.main()
