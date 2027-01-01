import random
import unittest
from itertools import product

from solution import max_water, max_water_bars


def area(heights, i, j):
    return (j - i) * min(heights[i], heights[j])


def brute_force(heights):
    """Try every pair. Return (best area, set of the widest best pairs)."""
    n = len(heights)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    best = max(area(heights, i, j) for i, j in pairs)
    winners = [p for p in pairs if area(heights, *p) == best]
    width = max(j - i for i, j in winners)
    return best, {(i, j) for i, j in winners if j - i == width}


def tallest_first(heights):
    """A second method for large inputs: add bars from tallest to shortest."""
    order = sorted(range(len(heights)), key=lambda i: -heights[i])
    low = high = order[0]
    best = 0
    for i in order[1:]:
        best = max(best, heights[i] * max(i - low, high - i))
        low, high = min(low, i), max(high, i)
    return best


class ExampleTests(unittest.TestCase):
    CASES = [
        ([1, 7, 2, 5, 4, 7, 3, 6], 36, (1, 7)),
        ([2, 2, 2], 4, (0, 2)),
        ([2, 9, 1, 5, 8, 3], 24, (1, 4)),
        ([4, 7, 2, 6, 3], 12, (0, 4)),
        ([5, 0, 0, 5], 15, (0, 3)),
        ([1, 1], 1, (0, 1)),
        ([0, 5, 0], 0, (0, 2)),
    ]

    def test_areas(self):
        for heights, expected, _ in self.CASES:
            with self.subTest(heights=heights):
                self.assertEqual(max_water(heights), expected)

    def test_bars(self):
        for heights, _, pair in self.CASES:
            with self.subTest(heights=heights):
                self.assertEqual(max_water_bars(heights), pair)


class EdgeTests(unittest.TestCase):
    def test_too_few_bars(self):
        for heights in ([], [7]):
            for function in (max_water, max_water_bars):
                with self.subTest(heights=heights, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(heights)

    def test_negative_height(self):
        for heights in ([-1, 3], [3, -1], [3, -1, 3]):
            for function in (max_water, max_water_bars):
                with self.subTest(heights=heights, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(heights)

    def test_neighboring_bars_can_win(self):
        self.assertEqual(max_water([1, 9, 9, 1]), 9)
        self.assertEqual(max_water_bars([1, 9, 9, 1]), (1, 2))

    def test_best_pair_is_not_centered(self):
        self.assertEqual(max_water([1, 1, 1, 10, 1, 10]), 20)
        self.assertEqual(max_water([10, 1, 10, 1, 1, 1]), 20)

    def test_equal_ends(self):
        self.assertEqual(max_water([3, 20, 20, 3]), 20)
        self.assertEqual(max_water([4, 4, 4, 4]), 12)

    def test_sorted_heights(self):
        self.assertEqual(max_water([1, 2, 3, 4, 5]), 6)
        self.assertEqual(max_water([5, 4, 3, 2, 1]), 6)

    def test_all_zero(self):
        self.assertEqual(max_water([0, 0, 0, 0]), 0)
        self.assertEqual(max_water_bars([0, 0, 0, 0]), (0, 3))

    def test_input_is_unchanged(self):
        heights = [4, 7, 2, 6, 3]
        max_water(heights)
        max_water_bars(heights)
        self.assertEqual(heights, [4, 7, 2, 6, 3])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(3000):
            top = rng.choice([1, 3, 10, 50])
            heights = [rng.randint(0, top) for _ in range(rng.randint(2, 14))]
            best, widest = brute_force(heights)
            with self.subTest(heights=heights):
                self.assertEqual(max_water(heights), best)
                self.assertIn(max_water_bars(heights), widest)
                if best > 0:
                    # solution.md proves that the widest best pair is unique.
                    self.assertEqual(len(widest), 1)

    def test_large_input(self):
        rng = random.Random(11)
        heights = [rng.randint(0, 10_000) for _ in range(100_000)]
        self.assertEqual(max_water(heights), tallest_first(heights))


class AdversarialTests(unittest.TestCase):
    def test_every_short_list_with_small_heights(self):
        for size in range(2, 7):
            for heights in product(range(4), repeat=size):
                best, widest = brute_force(heights)
                self.assertEqual(max_water(heights), best, heights)
                self.assertIn(max_water_bars(heights), widest, heights)

    def test_tie_prefers_the_wider_pair(self):
        # Bars 0 and 4 hold 4 * 3, and bars 1 and 3 hold 2 * 6.
        self.assertEqual(max_water_bars([3, 6, 0, 6, 3]), (0, 4))

    def test_very_large_heights(self):
        self.assertEqual(max_water([10**20, 0, 10**20 - 1]), 2 * (10**20 - 1))

    def test_long_flat_list(self):
        self.assertEqual(max_water([1] * 100_000), 99_999)


class MirrorTests(unittest.TestCase):
    def test_reversed_list_gives_the_mirrored_pair(self):
        rng = random.Random(114)
        for _ in range(500):
            heights = [rng.randint(0, 20) for _ in range(rng.randint(2, 40))]
            left, right = max_water_bars(heights)
            last = len(heights) - 1
            self.assertEqual(max_water(heights[::-1]), max_water(heights), heights)
            # The widest best pair is unique, or it is the first and last bar.
            self.assertEqual(max_water_bars(heights[::-1]), (last - right, last - left), heights)

    def test_tall_bars_hidden_behind_long_steps(self):
        # The best pair is far from both ends, and short bars must not stop the search.
        heights = [3] * 50 + [500, 0, 0, 500] + [3] * 50
        self.assertEqual(max_water(heights), 1500)
        self.assertEqual(max_water_bars(heights), (50, 53))
        self.assertEqual(max_water(heights), brute_force(heights)[0])


if __name__ == "__main__":
    unittest.main()
