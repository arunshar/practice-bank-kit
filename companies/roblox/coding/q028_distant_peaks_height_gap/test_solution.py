import itertools
import random
import unittest

from solution import (
    DistantPeakStream,
    closest_distant_pair,
    min_distant_local_peak_gap,
    min_distant_peak_gap,
    min_gap_by_position,
)

HEIGHTS = [4, 9, 1, 7, 3, 8]


def brute(positions, heights, d):
    """Return (gap, i, j) for the first best allowed pair, or None."""
    best = None
    for i in range(len(heights)):
        for j in range(i + 1, len(heights)):
            if abs(positions[i] - positions[j]) >= d:
                candidate = (abs(heights[i] - heights[j]), i, j)
                if best is None or candidate < best:
                    best = candidate
    return best


def gap_of(result):
    return None if result is None else result[0]


class BaseTests(unittest.TestCase):
    def test_question_examples(self):
        for heights, d, expected in [
            (HEIGHTS, 2, 1),
            (HEIGHTS, 5, 4),
            (HEIGHTS, 6, None),
            ([10, 12, 15], 1, 2),
            ([10, 12, 15], 2, 5),
        ]:
            with self.subTest(heights=heights, d=d):
                self.assertEqual(min_distant_peak_gap(heights, d), expected)

    def test_too_few_peaks(self):
        self.assertIsNone(min_distant_peak_gap([], 1))
        self.assertIsNone(min_distant_peak_gap([7], 1))
        self.assertIsNone(min_distant_peak_gap([7, 7], 2))

    def test_distance_exactly_d_is_allowed(self):
        self.assertEqual(min_distant_peak_gap([5, 100, 5], 2), 0)
        self.assertIsNone(min_distant_peak_gap([5, 100, 5], 3))

    def test_equal_heights_too_close_do_not_count(self):
        self.assertEqual(min_distant_peak_gap([5, 5, 9], 2), 4)

    def test_zero_gap_is_not_none(self):
        self.assertEqual(min_distant_peak_gap([3, 3], 1), 0)

    def test_negative_heights(self):
        self.assertEqual(min_distant_peak_gap([-5, 0, 5, -7], 2), 2)
        self.assertEqual(min_distant_peak_gap([-9, -4, 3], 2), 12)

    def test_input_is_not_changed(self):
        heights = list(HEIGHTS)
        min_distant_peak_gap(heights, 2)
        closest_distant_pair(heights, 2)
        self.assertEqual(heights, HEIGHTS)

    def test_bad_arguments(self):
        for function in (
            min_distant_peak_gap, closest_distant_pair, min_distant_local_peak_gap
        ):
            for d in (0, -1, True, 1.0, None, "1"):
                with self.subTest(function=function.__name__, d=d):
                    with self.assertRaises(ValueError):
                        function([1, 2, 3], d)
            for bad in (1.5, True, None, "4"):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad, 3], 1)

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(4000):
            n = rng.randint(0, 12)
            spread = rng.choice([3, 20, 1000])
            heights = [rng.randint(-spread, spread) for _ in range(n)]
            d = rng.randint(1, n + 1)
            expected = brute(range(n), heights, d)
            self.assertEqual(min_distant_peak_gap(heights, d), gap_of(expected))
            pair = None if expected is None else expected[1:]
            self.assertEqual(closest_distant_pair(heights, d), pair)

    def test_every_short_list(self):
        for n in range(6):
            for heights in itertools.product((-2, 0, 1, 3), repeat=n):
                for d in range(1, n + 1):
                    expected = brute(range(n), heights, d)
                    pair = None if expected is None else expected[1:]
                    self.assertEqual(min_distant_peak_gap(heights, d), gap_of(expected))
                    self.assertEqual(closest_distant_pair(heights, d), pair)

    def test_many_close_peaks_hide_the_best_pair(self):
        # 100 equal peaks stand too close together. The best pair is (0, 100).
        heights = [50] * 100 + [57, 90]
        self.assertEqual(min_distant_peak_gap(heights, 100), 7)
        self.assertEqual(closest_distant_pair(heights, 100), (0, 100))

    def test_huge_values(self):
        self.assertIsNone(min_distant_peak_gap([1, 2], 10**30))
        self.assertEqual(min_distant_peak_gap([10**30, 0, -(10**30)], 2), 2 * 10**30)

    def test_non_ascii_digit_is_not_a_number(self):
        for heights, d in ((["\u0663", 1], 1), ([3, 1], "\u0661")):
            with self.assertRaises(ValueError):
                min_distant_peak_gap(heights, d)

    def test_large_input(self):
        n = 100_000
        # Heights 0, 3, 6, ...: positions d apart differ by exactly 3 * d.
        rising = [3 * i for i in range(n)]
        self.assertEqual(min_distant_peak_gap(rising, 50_000), 150_000)
        self.assertEqual(min_distant_peak_gap(rising[::-1], 1), 3)
        self.assertEqual(min_distant_peak_gap([1] * n, n - 1), 0)


class PairTests(unittest.TestCase):
    def test_ties_prefer_smallest_i_then_j(self):
        # (0, 4), (1, 5) and (3, 5) all reach the difference 1.
        self.assertEqual(closest_distant_pair(HEIGHTS, 2), (0, 4))
        # Partners 6 and 4 both differ by 1 from the 5 at position 0.
        self.assertEqual(closest_distant_pair([5, 90, 6, 4], 2), (0, 2))
        self.assertEqual(closest_distant_pair([5, 90, 4, 6], 2), (0, 2))

    def test_equal_heights_and_no_pair(self):
        self.assertEqual(closest_distant_pair([2, 2, 2, 2], 2), (0, 2))
        self.assertIsNone(closest_distant_pair([2, 2], 2))
        self.assertIsNone(closest_distant_pair([], 1))


class LocalPeakTests(unittest.TestCase):
    def test_question_example(self):
        heights = [1, 5, 2, 6, 3, 9, 0]
        self.assertEqual(min_distant_local_peak_gap(heights, 2), 1)
        self.assertEqual(min_distant_local_peak_gap(heights, 3), 4)
        self.assertIsNone(min_distant_local_peak_gap(heights, 5))

    def test_ends_and_flat_tops_are_not_peaks(self):
        self.assertIsNone(min_distant_local_peak_gap([9, 1, 5, 1, 9], 1))
        self.assertIsNone(min_distant_local_peak_gap([1, 5, 5, 1, 5, 1], 1))
        self.assertIsNone(min_distant_local_peak_gap([], 1))
        self.assertIsNone(min_distant_local_peak_gap([1, 2], 1))

    def test_random_against_brute_force(self):
        rng = random.Random(281)
        for _ in range(2000):
            n = rng.randint(0, 16)
            heights = [rng.randint(0, 9) for _ in range(n)]
            d = rng.randint(1, 8)
            where = [
                i for i in range(1, n - 1)
                if heights[i] > heights[i - 1] and heights[i] > heights[i + 1]
            ]
            expected = gap_of(brute(where, [heights[i] for i in where], d))
            self.assertEqual(min_distant_local_peak_gap(heights, d), expected)


class PositionTests(unittest.TestCase):
    def test_question_example(self):
        positions, heights = [0, 10, 3, 25], [5, 6, 50, 9]
        self.assertEqual(min_gap_by_position(positions, heights, 10), 1)
        self.assertEqual(min_gap_by_position(positions, heights, 12), 3)
        self.assertIsNone(min_gap_by_position(positions, heights, 26))

    def test_shared_coordinate_is_not_a_pair(self):
        self.assertIsNone(min_gap_by_position([4, 4], [1, 1], 1))

    def test_bad_arguments(self):
        for positions, heights, d in [
            ([1], [1, 2], 1),
            ([1, 2], [1], 1),
            ([1, 2.5], [1, 2], 1),
            ([1, 2], [1, True], 1),
            ([1, 2], [1, 2], 0),
        ]:
            with self.subTest(positions=positions, heights=heights, d=d):
                with self.assertRaises(ValueError):
                    min_gap_by_position(positions, heights, d)

    def test_random_against_brute_force(self):
        rng = random.Random(282)
        for _ in range(2000):
            n = rng.randint(0, 10)
            positions = [rng.randint(-15, 15) for _ in range(n)]
            heights = [rng.randint(-20, 20) for _ in range(n)]
            d = rng.randint(1, 20)
            self.assertEqual(
                min_gap_by_position(positions, heights, d),
                gap_of(brute(positions, heights, d)),
            )


class StreamTests(unittest.TestCase):
    def test_question_example(self):
        stream = DistantPeakStream(2)
        self.assertEqual([stream.add(h) for h in HEIGHTS], [None, None, 3, 2, 1, 1])

    def test_bad_arguments_change_nothing(self):
        for d in (0, -3, True, 2.0):
            with self.subTest(d=d):
                with self.assertRaises(ValueError):
                    DistantPeakStream(d)
        stream = DistantPeakStream(1)
        self.assertIsNone(stream.add(10))
        for bad in (None, 1.5, False):
            with self.assertRaises(ValueError):
                stream.add(bad)
        self.assertEqual(stream.add(14), 4)

    def test_random_against_brute_force(self):
        rng = random.Random(283)
        for _ in range(500):
            n, d = rng.randint(1, 14), rng.randint(1, 6)
            heights = [rng.randint(-30, 30) for _ in range(n)]
            stream = DistantPeakStream(d)
            for size, height in enumerate(heights, start=1):
                expected = gap_of(brute(range(size), heights[:size], d))
                self.assertEqual(stream.add(height), expected)


if __name__ == "__main__":
    unittest.main()
