"""Tests for h048. The brute force lives here, so a blank exercise still imports."""

import random
import unittest

from solution import (
    BookingCalendar,
    assign_units,
    first_busiest_time,
    max_concurrent_bookings,
)

STAYS = [(1, 5), (2, 4), (4, 8)]


def active_at(bookings, time, closed=False):
    return sum(s <= time < e or (closed and time == e) for s, e in bookings)


def brute_peak(bookings, closed=False):
    """Check every whole time unit from the first start to the last end."""
    if not bookings:
        return 0
    times = range(min(s for s, _ in bookings), max(e for _, e in bookings) + 1)
    return max(active_at(bookings, t, closed) for t in times)


def brute_first_time(bookings):
    if not bookings:
        return None
    peak = brute_peak(bookings)
    time = min(s for s, _ in bookings)
    while active_at(bookings, time) != peak:
        time += 1
    return time


def brute_assign(bookings):
    units = [None] * len(bookings)
    for i in sorted(range(len(bookings)), key=lambda k: (bookings[k][0], k)):
        start, end = bookings[i]
        taken = {
            units[j]
            for j, (s, e) in enumerate(bookings)
            if units[j] is not None and s < end and start < e
        }
        units[i] = next(u for u in range(len(bookings)) if u not in taken)
    return units


def random_bookings(rng, shortest=1):
    result = []
    for _ in range(rng.randint(0, 8)):
        start = rng.randint(-4, 8)
        result.append((start, start + rng.randint(shortest, 6)))
    return result


class MaxConcurrentBookings(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("checkout day is free", STAYS, 2),
            ("no bookings", [], 0),
            ("one booking", [(4, 9)], 1),
            ("touching bookings", [(1, 5), (5, 9)], 1),
            ("one day of overlap", [(1, 6), (5, 9)], 2),
            ("identical bookings", [(2, 4)] * 3, 3),
            ("nested bookings", [(0, 10), (1, 9), (2, 8)], 3),
            ("peak comes first, then falls", [(0, 3), (1, 3), (2, 3), (8, 9)], 3),
            ("unsorted input", [(15, 20), (5, 10), (0, 30)], 2),
            ("negative times", [(-9, -4), (-5, 0), (-4, 3), (0, 1)], 2),
            ("long stay over a chain", [(0, 9), (1, 3), (3, 5), (5, 7)], 2),
            ("equal starts, different ends", [(1, 2), (1, 3), (1, 9), (2, 4)], 3),
            ("peak at the last start", [(0, 9), (2, 9), (8, 9)], 3),
            ("large times", [(0, 10**12), (10**12 - 1, 10**12)], 2),
        ]
        for name, bookings, expected in cases:
            with self.subTest(name):
                self.assertEqual(max_concurrent_bookings(bookings), expected)

    def test_input_is_not_changed(self):
        bookings = [[15, 20], [5, 10], [0, 30]]
        max_concurrent_bookings(bookings)
        self.assertEqual(bookings, [[15, 20], [5, 10], [0, 30]])

    def test_one_pass_iterator_is_accepted(self):
        self.assertEqual(max_concurrent_bookings(iter(STAYS)), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(48)
        for _ in range(1500):
            bookings = random_bookings(rng)
            self.assertEqual(
                max_concurrent_bookings(bookings), brute_peak(bookings), bookings
            )

    def test_largest_size(self):
        n = 100_000
        self.assertEqual(max_concurrent_bookings([(i, i + 7) for i in range(n)]), 7)
        self.assertEqual(max_concurrent_bookings([(i, n) for i in range(n)]), n)


class ClosedEnds(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("the end counts", STAYS, 3),
            ("no bookings", [], 0),
            ("touching bookings", [(1, 5), (5, 9)], 2),
            ("one day apart", [(1, 3), (4, 6)], 1),
            ("zero length", [(4, 4)], 1),
            ("zero length between two", [(1, 4), (4, 4), (4, 6)], 3),
        ]
        for name, bookings, expected in cases:
            with self.subTest(name):
                self.assertEqual(
                    max_concurrent_bookings(bookings, closed=True), expected
                )

    def test_random_against_brute_force(self):
        rng = random.Random(49)
        for _ in range(1500):
            bookings = random_bookings(rng, shortest=0)
            self.assertEqual(
                max_concurrent_bookings(bookings, closed=True),
                brute_peak(bookings, closed=True),
                bookings,
            )


class BusiestTimeAndUnits(unittest.TestCase):
    def test_time_cases(self):
        self.assertEqual(first_busiest_time(STAYS), 2)
        self.assertIsNone(first_busiest_time([]))
        self.assertEqual(first_busiest_time([(5, 9), (1, 5)]), 1)

    def test_time_of_a_tie_is_the_earliest(self):
        self.assertEqual(first_busiest_time([(7, 9), (7, 8), (-3, 0), (-2, 0)]), -2)
        self.assertEqual(first_busiest_time([(0, 4)]), 0)

    def test_lowest_free_unit_is_reused(self):
        # Units 1 and 2 are both free at time 5, and unit 2 was freed first.
        self.assertEqual(
            assign_units([(0, 9), (1, 5), (2, 3), (5, 6), (5, 7)]), [0, 1, 2, 1, 2]
        )

    def test_unit_cases(self):
        self.assertEqual(assign_units(STAYS), [0, 1, 1])
        self.assertEqual(assign_units([]), [])
        self.assertEqual(assign_units([(5, 9), (1, 5)]), [0, 0])
        self.assertEqual(assign_units([(2, 3), (2, 3)]), [0, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(50)
        for _ in range(1500):
            bookings = random_bookings(rng)
            units = assign_units(bookings)
            self.assertEqual(units, brute_assign(bookings), bookings)
            self.assertEqual(len(set(units)), brute_peak(bookings), bookings)
            self.assertEqual(
                first_busiest_time(bookings), brute_first_time(bookings), bookings
            )


class Calendar(unittest.TestCase):
    def test_example(self):
        calendar = BookingCalendar()
        calls = [(10, 20), (50, 60), (10, 40), (5, 15)]
        self.assertEqual([calendar.book(s, e) for s, e in calls], [1, 1, 2, 3])

    def test_touching_and_repeated(self):
        calendar = BookingCalendar()
        calls = [(5, 9), (1, 5), (9, 12), (5, 9), (0, 20)]
        self.assertEqual([calendar.book(s, e) for s, e in calls], [1, 1, 1, 2, 3])

    def test_calendars_are_independent(self):
        BookingCalendar().book(1, 5)
        self.assertEqual(BookingCalendar().book(1, 5), 1)

    def test_rejected_call_changes_nothing(self):
        calendar = BookingCalendar()
        calendar.book(1, 5)
        for start, end in [(3, 3), (4, 2), (1, 5.0), (True, 5), ("1", "5"), (2, None)]:
            with self.subTest((start, end)), self.assertRaises(ValueError):
                calendar.book(start, end)
        self.assertEqual(calendar.book(2, 3), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(800):
            calendar = BookingCalendar()
            bookings = random_bookings(rng)
            for count, (start, end) in enumerate(bookings, 1):
                self.assertEqual(
                    calendar.book(start, end), brute_peak(bookings[:count]), bookings
                )


class BadBookings(unittest.TestCase):
    def test_every_function_rejects_them(self):
        functions = {
            "base": max_concurrent_bookings,
            "closed": lambda b: max_concurrent_bookings(b, closed=True),
            "time": first_busiest_time,
            "units": assign_units,
        }
        bad = [[(5, 4)], [(1, 2, 3)], [(1,)], [7], [(1, 2.0)], [(False, 2)], [("1", "2")]]
        for name, function in functions.items():
            for bookings in bad:
                with self.subTest(name, bookings=bookings):
                    with self.assertRaises(ValueError):
                        function(bookings)
            if name != "closed":
                with self.subTest(name, bookings="zero length"):
                    with self.assertRaises(ValueError):
                        function([(4, 4)])


if __name__ == "__main__":
    unittest.main()
