import random
import unittest
from math import hypot, sqrt

from solution import classify_gap, longest_stay


def smallest(function, low, high, steps):
    """Ternary search for the least value of a convex function."""
    for _ in range(steps):
        third = (high - low) / 3
        if function(low + third) <= function(high - third):
            high -= third
        else:
            low += third
    return function((low + high) / 2)


def oracle_stay(fix_a, fix_b, vmax, site):
    """Minimize over the whole disk with two nested searches.

    The path length is convex in the parking point, and the disk is convex,
    so both searches are valid. No case analysis and no angles are used.
    """
    ta, ax, ay = fix_a
    tb, bx, by = fix_b
    cx, cy, r = site
    if hypot(bx - ax, by - ay) > vmax * (tb - ta):
        return None

    def best_in_column(x):
        half = sqrt(max(0.0, r * r - (x - cx) ** 2))
        return smallest(
            lambda y: hypot(x - ax, y - ay) + hypot(x - bx, y - by),
            cy - half, cy + half, 44,
        )

    return tb - ta - smallest(best_in_column, cx - r, cx + r, 44) / vmax


class GapTest(unittest.TestCase):
    def test_example_1(self):
        gap = ((0, 0, 0), (100, 60, 0), 1, (30, 40, 0))
        self.assertAlmostEqual(longest_stay(*gap), 0.0, places=9)
        self.assertEqual(classify_gap(*gap, 0), "possible")
        self.assertEqual(classify_gap(*gap, 1), "ruled_out")

    def test_example_2(self):
        gap = ((0, 0, 0), (100, 60, 0), 1, (30, 40, 10))
        self.assertAlmostEqual(longest_stay(*gap), 100 - 60 * sqrt(2), places=9)
        self.assertEqual(classify_gap(*gap, 15), "possible")
        self.assertEqual(classify_gap(*gap, 16), "ruled_out")

    def test_example_3_time_windows_overlap_but_visit_is_impossible(self):
        gap = ((0, -30, 30), (70, 30, 30), 1, (0, 0, 10))
        arrive = hypot(30, 30) - 10
        leave = 70 - (hypot(30, 30) - 10)
        self.assertLess(arrive, leave)
        self.assertAlmostEqual(longest_stay(*gap), 70 - 2 * sqrt(1300), places=9)
        self.assertEqual(classify_gap(*gap, 0), "ruled_out")

    def test_example_4_broken_gap(self):
        gap = ((0, 0, 0), (10, 11, 0), 1, (5, 0, 1))
        self.assertIsNone(longest_stay(*gap))
        self.assertEqual(classify_gap(*gap, 0), "broken")

    def test_gap_that_needs_exactly_top_speed(self):
        self.assertEqual(
            classify_gap((0, 0, 0), (5, 30, 40), 10, (15, 20, 0), 0), "possible"
        )
        self.assertEqual(
            classify_gap((0, 0, 0), (5, 30, 40), 10, (15, 21, 0), 0), "ruled_out"
        )

    def test_segment_through_disk_and_fix_inside_disk(self):
        self.assertAlmostEqual(
            longest_stay((0, -10, 0), (30, 10, 0), 1, (0, 3, 5)), 10.0
        )
        self.assertAlmostEqual(
            longest_stay((0, 1, 1), (30, 10, 1), 1, (0, 0, 5)), 21.0
        )
        self.assertAlmostEqual(
            longest_stay((0, 1, 1), (30, 2, 1), 1, (0, 0, 5)), 29.0
        )

    def test_same_position_before_and_after(self):
        self.assertAlmostEqual(
            longest_stay((0, 0, 0), (50, 0, 0), 1, (20, 0, 5)), 20.0
        )

    def test_site_beyond_one_fix(self):
        self.assertAlmostEqual(
            longest_stay((0, 0, 0), (40, 10, 0), 1, (20, 0, 5)), 20.0
        )

    def test_arc_across_the_angle_cut(self):
        # The directions from the center are on both sides of 180 degrees.
        gap = ((0, -30, 30), (100, -30, -30), 1, (0, 0, 10))
        self.assertAlmostEqual(longest_stay(*gap), 100 - 2 * sqrt(1300), places=9)

    def test_only_the_length_of_the_gap_matters(self):
        early = longest_stay((0, -30, 30), (70, 30, 30), 2, (0, 0, 10))
        late = longest_stay((1000, -30, 30), (1070, 30, 30), 2, (0, 0, 10))
        self.assertAlmostEqual(early, 70 - sqrt(1300), places=9)
        self.assertAlmostEqual(late, early, places=9)
        self.assertIsNone(longest_stay((50, 0, 0), (60, 11, 0), 1, (5, 0, 1)))

    def test_symmetry_and_growth(self):
        rng = random.Random(77)
        for _ in range(200):
            a = [rng.uniform(-50, 50) for _ in range(2)]
            b = [rng.uniform(-50, 50) for _ in range(2)]
            c = [rng.uniform(-50, 50) for _ in range(2)]
            r = rng.uniform(0, 20)
            there = longest_stay((0, *a), (500, *b), 2, (*c, r))
            back = longest_stay((0, *b), (500, *a), 2, (*c, r))
            larger = longest_stay((0, *a), (500, *b), 2, (*c, r + 1))
            self.assertAlmostEqual(there, back, places=7)
            self.assertGreaterEqual(larger, there - 1e-9)

    def test_random_against_oracle(self):
        rng = random.Random(2024)
        seen = {"broken": 0, "possible": 0, "ruled_out": 0}
        for _ in range(110):
            fix_a = (0, rng.randrange(-20, 21), rng.randrange(-20, 21))
            fix_b = (
                rng.randrange(8, 40),
                rng.randrange(-20, 21),
                rng.randrange(-20, 21),
            )
            vmax = rng.choice([1, 1.5, 2, 3])
            site = (rng.randrange(-20, 21), rng.randrange(-20, 21),
                    rng.choice([0, 1, 3, 8]))
            expected = oracle_stay(fix_a, fix_b, vmax, site)
            actual = longest_stay(fix_a, fix_b, vmax, site)
            label = classify_gap(fix_a, fix_b, vmax, site, 1.2345)
            seen[label] += 1
            if expected is None:
                self.assertIsNone(actual)
                self.assertEqual(label, "broken")
            else:
                self.assertAlmostEqual(actual, expected, delta=1e-6)
                self.assertEqual(label == "possible", expected >= 1.2345)
        self.assertTrue(all(count >= 10 for count in seen.values()), seen)


if __name__ == "__main__":
    unittest.main()
