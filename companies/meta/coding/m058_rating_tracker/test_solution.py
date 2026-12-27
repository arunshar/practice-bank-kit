"""Tests for m058. They import only from the module solution."""
import itertools
import random
import unittest

from solution import (
    START_RATING,
    RatingTracker,
    largest_drop,
    peak_after_first_change,
    peak_position,
    rating_summary,
)

# (diffs, (peak, final), first peak position, largest drop)
EXAMPLES = [
    ([100, -50, 200, -300], (1750, 1450), 3, 300),
    ([-10, -20, 5], (1500, 1475), 0, 30),
    ([50, -50, 50], (1550, 1550), 1, 50),
    ([10, -40, 60, -30, -30], (1530, 1470), 3, 60),
    ([-1600], (1500, -100), 0, 1600),
    ([], (1500, 1500), 0, 0),
]
BAD_VALUES = [1.0, float("nan"), "5", "\u0665", None, True, False]


def brute_history(diffs, start):
    """Build every rating by summing each prefix from scratch."""
    return [start + sum(diffs[:k]) for k in range(len(diffs) + 1)]


def brute_drop(history):
    return max(history[i] - history[j]
               for i in range(len(history)) for j in range(i, len(history)))


class TestRatingSummary(unittest.TestCase):
    def test_start_constant(self):
        self.assertEqual(START_RATING, 1500)

    def test_examples(self):
        for diffs, expected, _, _ in EXAMPLES:
            with self.subTest(diffs=diffs):
                self.assertEqual(rating_summary(diffs), expected)

    def test_custom_and_negative_start(self):
        self.assertEqual(rating_summary([5, -7], start=0), (5, -2))
        self.assertEqual(rating_summary([-5, 2], start=-10), (-10, -13))
        self.assertEqual(rating_summary([], start=-3), (-3, -3))

    def test_peak_is_the_last_rating(self):
        self.assertEqual(rating_summary([1, 1, 1]), (1503, 1503))

    def test_zero_changes(self):
        self.assertEqual(rating_summary([0, 0]), (1500, 1500))

    def test_reads_a_generator_once(self):
        self.assertEqual(rating_summary(d for d in [100, -50, 200, -300]), (1750, 1450))

    def test_every_short_list(self):
        for size in range(6):
            for diffs in itertools.product((-2, -1, 0, 1, 2), repeat=size):
                history = brute_history(list(diffs), 1)  # crosses zero
                self.assertEqual(rating_summary(diffs, 1), (max(history), history[-1]))
                self.assertEqual(peak_position(diffs, 1), history.index(max(history)))
                self.assertEqual(largest_drop(diffs, 1), brute_drop(history))

    def test_variants_read_a_generator_once(self):
        diffs = [-10, 30, -5, -20, 25]
        self.assertEqual(peak_after_first_change(d for d in diffs), 1520)
        self.assertEqual(peak_position(d for d in diffs), 2)
        self.assertEqual(largest_drop(d for d in diffs), 25)

    def test_input_is_not_changed(self):
        diffs = [3, -4, 5]
        rating_summary(diffs)
        self.assertEqual(diffs, [3, -4, 5])

    def test_large_values_and_long_input(self):
        self.assertEqual(rating_summary([2**31, -(2**40)]),
                         (1500 + 2**31, 1500 + 2**31 - 2**40))
        self.assertEqual(rating_summary([1, -1] * 100_000), (1501, 1500))


class TestVariants(unittest.TestCase):
    def test_peak_without_start(self):
        self.assertEqual(peak_after_first_change([-10, -20, 5]), 1490)
        self.assertEqual(peak_after_first_change([100, -50, 200, -300]), 1750)
        self.assertEqual(peak_after_first_change([-1600]), -100)
        self.assertEqual(peak_after_first_change([0]), 1500)
        self.assertEqual(peak_after_first_change([-5, 2], start=0), -3)

    def test_peak_without_start_needs_a_change(self):
        with self.assertRaises(ValueError):
            peak_after_first_change([])

    def test_peak_position_examples(self):
        for diffs, _, position, _ in EXAMPLES:
            with self.subTest(diffs=diffs):
                self.assertEqual(peak_position(diffs), position)

    def test_peak_position_ties(self):
        self.assertEqual(peak_position([0, 0]), 0)
        self.assertEqual(peak_position([-5, 5]), 0)
        self.assertEqual(peak_position([0, 7, 0, -7, 7]), 2)

    def test_largest_drop_examples(self):
        for diffs, _, _, drop in EXAMPLES:
            with self.subTest(diffs=diffs):
                self.assertEqual(largest_drop(diffs), drop)

    def test_largest_drop_may_come_before_the_peak(self):
        self.assertEqual(largest_drop([-100, 300, -20]), 100)
        self.assertEqual(largest_drop([1, 2, 3]), 0)


class TestTracker(unittest.TestCase):
    def test_step_by_step(self):
        tracker = RatingTracker()
        self.assertEqual((tracker.current, tracker.peak), (1500, 1500))
        seen = []
        for diff in [100, -50, 200, -300]:
            returned = tracker.apply(diff)
            self.assertEqual(returned, tracker.current)
            seen.append((tracker.current, tracker.peak))
        self.assertEqual(seen, [(1600, 1600), (1550, 1600), (1750, 1750), (1450, 1750)])

    def test_bad_change_keeps_state(self):
        tracker = RatingTracker(start=10)
        tracker.apply(5)
        for bad in BAD_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tracker.apply(bad)
        self.assertEqual((tracker.current, tracker.peak), (15, 15))

    def test_trackers_are_independent(self):
        first, second = RatingTracker(), RatingTracker()
        first.apply(9)
        self.assertEqual((second.current, second.peak), (1500, 1500))

    def test_properties_are_read_only(self):
        tracker = RatingTracker()
        with self.assertRaises(AttributeError):
            tracker.peak = 9999
        with self.assertRaises(AttributeError):
            tracker.current = 9999


class TestValidation(unittest.TestCase):
    def test_bad_values(self):
        for function in (rating_summary, peak_after_first_change, peak_position, largest_drop):
            for bad in BAD_VALUES:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad])
                    with self.assertRaises(ValueError):
                        function([1], start=bad)

    def test_tracker_start(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RatingTracker(start=bad)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(58)
        for _ in range(2000):
            size = rng.randint(0, 12)
            limit = rng.choice([1, 3, 400])  # Small limits create many ties.
            diffs = [rng.randint(-limit, limit) for _ in range(size)]
            start = rng.choice([1500, 0, -7])
            history = brute_history(diffs, start)
            with self.subTest(diffs=diffs, start=start):
                self.assertEqual(rating_summary(diffs, start), (max(history), history[-1]))
                self.assertEqual(peak_position(diffs, start), history.index(max(history)))
                self.assertEqual(largest_drop(diffs, start), brute_drop(history))
                if diffs:
                    self.assertEqual(peak_after_first_change(diffs, start), max(history[1:]))
                tracker = RatingTracker(start)
                for k, diff in enumerate(diffs, start=1):
                    self.assertEqual(tracker.apply(diff), history[k])
                    self.assertEqual(tracker.peak, max(history[:k + 1]))


if __name__ == "__main__":
    unittest.main()
