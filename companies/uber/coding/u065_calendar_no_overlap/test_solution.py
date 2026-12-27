"""Tests for u065: Booking calendar that rejects overlaps."""
import random
import unittest

from solution import CapacityCalendar, MyCalendar, PeakCalendar, solve

VARIANT_REQUESTS = [(10, 20), (50, 60), (10, 40), (5, 15), (5, 10), (25, 55)]


def run(calendar, requests):
    return [calendar.book(start, end) for start, end in requests]


def random_interval(rng, horizon):
    start = rng.randrange(horizon)
    return start, rng.randint(start + 1, min(horizon, start + rng.choice([1, 2, 4, horizon])))


class TestExamples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(run(MyCalendar(), [(10, 20), (15, 25), (20, 30)]), [True, False, True])

    def test_source_example_as_text(self):
        self.assertEqual(solve("3\n10 20\n15 25\n20 30\n"), "true\nfalse\ntrue")

    def test_bank_example(self):
        requests = [(10, 20), (30, 40), (20, 30), (5, 50), (12, 13), (0, 10)]
        self.assertEqual(run(MyCalendar(), requests), [True, True, True, False, False, True])


class TestBook(unittest.TestCase):
    def test_returns_real_booleans(self):
        calendar = MyCalendar()
        self.assertIs(calendar.book(1, 2), True)
        self.assertIs(calendar.book(1, 2), False)

    def test_touching_is_allowed_on_both_sides(self):
        self.assertEqual(run(MyCalendar(), [(5, 10), (10, 15), (0, 5)]), [True, True, True])

    def test_overlap_by_one_unit_is_rejected_on_both_sides(self):
        self.assertEqual(run(MyCalendar(), [(5, 10), (9, 15), (0, 6)]), [True, False, False])

    def test_same_start_or_same_end(self):
        requests = [(5, 10), (5, 10), (5, 7), (5, 12), (8, 10), (3, 10)]
        self.assertEqual(run(MyCalendar(), requests), [True] + [False] * 5)

    def test_inside_and_covering(self):
        self.assertEqual(run(MyCalendar(), [(5, 10), (6, 9), (0, 20)]), [True, False, False])

    def test_rejected_request_leaves_no_trace(self):
        calendar = MyCalendar()
        self.assertEqual(run(calendar, [(10, 20), (15, 25)]), [True, False])
        self.assertEqual(calendar.bookings(), [(10, 20)])
        self.assertTrue(calendar.book(20, 25))

    def test_bookings_are_in_time_order(self):
        calendar = MyCalendar()
        run(calendar, [(30, 40), (0, 5), (10, 20)])
        self.assertEqual(calendar.bookings(), [(0, 5), (10, 20), (30, 40)])

    def test_changing_the_returned_list_does_not_change_the_calendar(self):
        calendar = MyCalendar()
        calendar.book(1, 2)
        calendar.bookings().clear()
        self.assertEqual(calendar.bookings(), [(1, 2)])

    def test_calendars_do_not_share_state(self):
        self.assertTrue(MyCalendar().book(1, 5))
        self.assertTrue(MyCalendar().book(1, 5))

    def test_limits_of_the_constraints(self):
        top = 10**9
        self.assertEqual(run(MyCalendar(), [(0, 1), (top - 1, top), (1, top - 1), (0, top)]),
                         [True, True, True, False])

    def test_invalid_requests_raise_and_change_nothing(self):
        for make in (MyCalendar, lambda: CapacityCalendar(1), PeakCalendar):
            for start, end in [(5, 5), (0, 0), (6, 5), (-1, 5), (-5, -1)]:
                with self.subTest(start=start, end=end):
                    calendar = make()
                    with self.assertRaises(ValueError):
                        calendar.book(start, end)
                    self.assertEqual(calendar.book(0, 10), 1)  # True == 1

    def test_many_bookings_in_falling_order(self):
        calendar = MyCalendar()
        n = 30000
        self.assertTrue(all(calendar.book(2 * i, 2 * i + 1) for i in reversed(range(n))))
        self.assertFalse(any(calendar.book(2 * i, 2 * i + 2) for i in range(n)))
        self.assertEqual(len(calendar.bookings()), n)


class TestCancel(unittest.TestCase):
    def test_cancel_frees_the_slot(self):
        calendar = MyCalendar()
        run(calendar, [(10, 20), (20, 30)])
        self.assertIs(calendar.cancel(10, 20), True)
        self.assertEqual(calendar.bookings(), [(20, 30)])
        self.assertTrue(calendar.book(5, 20))

    def test_cancel_needs_exact_endpoints(self):
        calendar = MyCalendar()
        self.assertIs(calendar.cancel(1, 2), False)
        calendar.book(10, 20)
        for start, end in [(10, 19), (11, 20), (10, 21), (9, 20), (30, 40)]:
            self.assertFalse(calendar.cancel(start, end))
        self.assertEqual(calendar.bookings(), [(10, 20)])

    def test_cancel_twice(self):
        calendar = MyCalendar()
        calendar.book(1, 2)
        self.assertEqual([calendar.cancel(1, 2), calendar.cancel(1, 2)], [True, False])

    def test_cancel_rejects_invalid_intervals(self):
        for start, end in [(3, 3), (4, 3), (-1, 3)]:
            with self.assertRaises(ValueError):
                MyCalendar().cancel(start, end)


class TestEarliestFree(unittest.TestCase):
    def test_bank_example(self):
        calendar = MyCalendar()
        run(calendar, [(10, 20), (25, 30)])
        self.assertEqual([calendar.earliest_free(0, 10), calendar.earliest_free(12, 5),
                          calendar.earliest_free(12, 6)], [0, 20, 30])

    def test_empty_calendar_and_edges_of_a_booking(self):
        calendar = MyCalendar()
        self.assertEqual(calendar.earliest_free(7, 100), 7)
        calendar.book(10, 20)
        self.assertEqual(calendar.earliest_free(10, 1), 20)
        self.assertEqual(calendar.earliest_free(20, 1), 20)
        self.assertEqual(calendar.earliest_free(9, 1), 9)
        self.assertEqual(calendar.earliest_free(9, 2), 20)

    def test_search_does_not_book(self):
        calendar = MyCalendar()
        calendar.earliest_free(0, 5)
        self.assertEqual(calendar.bookings(), [])

    def test_invalid_arguments(self):
        for not_before, duration in [(-1, 1), (0, 0), (0, -2)]:
            with self.assertRaises(ValueError):
                MyCalendar().earliest_free(not_before, duration)


class TestCapacityAndPeak(unittest.TestCase):
    def test_capacity_two_example(self):
        self.assertEqual(run(CapacityCalendar(2), VARIANT_REQUESTS),
                         [True, True, True, False, True, True])

    def test_peak_example(self):
        self.assertEqual(run(PeakCalendar(), VARIANT_REQUESTS), [1, 1, 2, 3, 3, 3])

    def test_touching_does_not_add_up(self):
        self.assertEqual(run(PeakCalendar(), [(0, 5), (5, 10), (4, 6)]), [1, 1, 2])

    def test_capacity_must_be_positive(self):
        for capacity in (0, -1):
            with self.assertRaises(ValueError):
                CapacityCalendar(capacity)


class TestText(unittest.TestCase):
    def test_zero_requests(self):
        self.assertEqual(solve("0"), "")

    def test_malformed_input_raises(self):
        for text in ["", "2\n1 2", "1\n1", "1\n1 2 3", "1\n-1 2", "1\n1 x", "1\n5 5", "1\n1 \u0662"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class TestRandomized(unittest.TestCase):
    """Compare with a brute force that counts bookings on every unit of time."""

    def test_book_cancel_and_free_slot(self):
        rng = random.Random(65)
        for _ in range(400):
            horizon = rng.choice([4, 10, 40])
            calendar, stored = MyCalendar(), []
            for _ in range(40):
                start, end = random_interval(rng, horizon)
                busy = {t for a, b in stored for t in range(a, b)}
                action = rng.random()
                if action < 0.6:
                    expected = busy.isdisjoint(range(start, end))
                    if expected:
                        stored.append((start, end))
                    self.assertEqual(calendar.book(start, end), expected)
                elif action < 0.8:
                    if stored and rng.random() < 0.6:
                        start, end = rng.choice(stored)
                    expected = (start, end) in stored
                    if expected:
                        stored.remove((start, end))
                    self.assertEqual(calendar.cancel(start, end), expected)
                else:
                    duration = end - start
                    t = start
                    while not busy.isdisjoint(range(t, t + duration)):
                        t += 1
                    self.assertEqual(calendar.earliest_free(start, duration), t)
                self.assertEqual(calendar.bookings(), sorted(stored))

    def test_capacity_and_peak(self):
        rng = random.Random(66)
        for _ in range(400):
            horizon = rng.choice([4, 10, 40])
            capacity = rng.randint(1, 4)
            limited, peak = CapacityCalendar(capacity), PeakCalendar()
            limited_load, full_load = [0] * horizon, [0] * horizon
            for _ in range(30):
                start, end = random_interval(rng, horizon)
                expected = max(limited_load[start:end]) < capacity
                for t in range(start, end):
                    limited_load[t] += expected
                    full_load[t] += 1
                self.assertEqual(limited.book(start, end), expected)
                self.assertEqual(peak.book(start, end), max(full_load))

    def test_capacity_one_equals_the_base_calendar(self):
        rng = random.Random(67)
        requests = [random_interval(rng, 5000) for _ in range(1000)]
        self.assertEqual(run(CapacityCalendar(1), requests), run(MyCalendar(), requests))


class TestAdversarial(unittest.TestCase):
    def test_free_slot_needs_the_whole_gap(self):
        calendar = MyCalendar()
        run(calendar, [(0, 2), (3, 5), (7, 9), (12, 13)])
        self.assertEqual([calendar.earliest_free(0, d) for d in (1, 2, 3, 4)], [2, 5, 9, 13])
        self.assertEqual(calendar.earliest_free(10, 2), 10)
        self.assertEqual(calendar.earliest_free(11, 2), 13)
        self.assertTrue(calendar.book(9, 12))
        self.assertEqual(calendar.earliest_free(8, 1), 13)

    def test_rejected_request_adds_no_load(self):
        calendar = CapacityCalendar(2)
        self.assertEqual(run(calendar, [(0, 10), (4, 6), (2, 5), (6, 10), (2, 4)]),
                         [True, True, False, True, True])

    def test_cancelled_middle_booking_leaves_an_exact_gap(self):
        calendar = MyCalendar()
        run(calendar, [(0, 5), (5, 8), (8, 9)])
        self.assertTrue(calendar.cancel(5, 8))
        self.assertEqual(run(calendar, [(4, 8), (5, 9), (5, 8)]), [False, False, True])

    def test_text_rejects_digits_outside_ascii(self):
        for text in ("1\n1 \u00b2", "\uff11\n1 2", "1\n+1 2", "1\n1_0 20"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


if __name__ == "__main__":
    unittest.main()
