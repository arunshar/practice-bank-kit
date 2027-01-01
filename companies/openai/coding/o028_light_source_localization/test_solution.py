"""Tests for o028: light source sampling and maximum-likelihood localization."""

import math
import random
import unittest
from fractions import Fraction

from solution import (
    best_grid_source,
    compare_bins,
    estimate_px_known_height,
    estimate_source,
    hit_cdf,
    hit_pdf,
    hit_position,
    improve_source,
    log_likelihood,
    max_cdf_gap,
    sample_hits,
)


def make_hits(px, py, n, rng):
    """Independent generator for test data: a ratio of two normals is Cauchy."""
    return [px + py * rng.gauss(0, 1) / rng.gauss(0, 1) for _ in range(n)]


def exact_three(a, b, c):
    """Closed form of the best source for three distinct hits."""
    x, y, z = (b - c) ** 2, (c - a) ** 2, (a - b) ** 2
    total = x + y + z
    return ((a * x + b * y + c * z) / total,
            math.sqrt(3) * abs((a - b) * (b - c) * (c - a)) / total)


def exact_four(hits):
    """Closed form for four distinct hits, where two half circles cross."""
    a, b, c, d = sorted(hits)
    px = (a * c - b * d) / (a + c - b - d)
    return px, math.sqrt((px - a) * (c - px))


def brute_source(hits):
    """Zooming grid search over px and log(py)."""
    def score(x, log_y):
        y = math.exp(log_y)
        return sum(log_y - math.log((h - x) ** 2 + y * y) for h in hits)

    low, high = min(hits), max(hits)
    x, half_x = (low + high) / 2, (high - low) / 2
    v, half_v = math.log(high - low) - 5, 6.0
    for _ in range(45):
        _, x, v = max(
            (score(x + half_x * i / 6, v + half_v * j / 6),
             x + half_x * i / 6, v + half_v * j / 6)
            for i in range(-6, 7) for j in range(-6, 7))
        half_x *= 0.6
        half_v *= 0.6
    return x, math.exp(v)


class SamplingTest(unittest.TestCase):
    def test_hit_position_examples(self):
        self.assertEqual(hit_position(3.0, 2.0, 0.0), 3.0)
        self.assertAlmostEqual(hit_position(0.0, 1.0, math.pi / 4), 1.0, places=12)
        self.assertAlmostEqual(hit_position(1.0, 2.0, -math.pi / 4), -1.0, places=12)
        self.assertAlmostEqual(hit_position(1.0, 2.0, math.pi / 3),
                               1 + 2 * math.sqrt(3), places=12)

    def test_hit_position_rejects_parallel_and_upward_angles(self):
        for angle in (math.pi / 2, -math.pi / 2, 2.0, -3.0, math.nan):
            with self.assertRaises(ValueError):
                hit_position(0.0, 1.0, angle)

    def test_sample_size_and_reproducibility(self):
        self.assertEqual(sample_hits(0.0, 1.0, 0, random.Random(1)), [])
        first = sample_hits(1.0, 2.0, 50, random.Random(7))
        self.assertEqual(len(first), 50)
        self.assertEqual(first, sample_hits(1.0, 2.0, 50, random.Random(7)))
        self.assertNotEqual(first, sample_hits(1.0, 2.0, 50, random.Random(8)))

    def test_sample_rejects_negative_n(self):
        with self.assertRaises(ValueError):
            sample_hits(0.0, 1.0, -1, random.Random(1))

    def test_sample_survives_a_zero_draw(self):
        class ZeroFirst(random.Random):
            draws = 0

            def random(self):
                self.draws += 1
                return 0.0 if self.draws == 1 else super().random()

        hits = sample_hits(0.0, 1.0, 5, ZeroFirst(3))
        self.assertEqual(len(hits), 5)
        self.assertTrue(all(abs(x) < 1e12 for x in hits))

    def test_samples_follow_the_theory(self):
        n = 20000
        for px, py, seed in ((0.0, 1.0, 11), (-40.0, 0.5, 12), (3.0, 25.0, 13)):
            hits = sample_hits(px, py, n, random.Random(seed))
            self.assertLess(max_cdf_gap(hits, px, py), 2.2 / math.sqrt(n))


class TheoryTest(unittest.TestCase):
    def test_pdf_examples(self):
        self.assertAlmostEqual(hit_pdf(0, 0, 1), 1 / math.pi, places=14)
        self.assertAlmostEqual(hit_pdf(1, 0, 1), 1 / (2 * math.pi), places=14)
        self.assertAlmostEqual(hit_pdf(3, 1, 2), 1 / (4 * math.pi), places=14)

    def test_cdf_examples(self):
        for x, want in ((-1, 0.25), (0, 0.5), (1, 0.75)):
            self.assertAlmostEqual(hit_cdf(x, 0, 1), want, places=14)
        self.assertAlmostEqual(hit_cdf(7, 5, 2), 0.75, places=14)

    def test_pdf_is_the_slope_of_the_cdf(self):
        h = 1e-5
        for x in (-7.0, -1.0, 0.3, 2.0, 9.0):
            slope = (hit_cdf(x + h, 1.5, 0.7) - hit_cdf(x - h, 1.5, 0.7)) / (2 * h)
            self.assertAlmostEqual(slope, hit_pdf(x, 1.5, 0.7), places=8)

    def test_bad_source(self):
        for px, py in ((0, 0), (0, -1), (math.nan, 1), (math.inf, 1),
                       (0, math.nan), (0, math.inf), (1e101, 1), (0, 1e-101)):
            for call in (lambda: hit_pdf(0, px, py), lambda: hit_cdf(0, px, py),
                         lambda: hit_position(px, py, 0),
                         lambda: sample_hits(px, py, 1, random.Random(1)),
                         lambda: log_likelihood([0], px, py),
                         lambda: max_cdf_gap([0], px, py),
                         lambda: compare_bins([0], px, py, [0])):
                with self.assertRaises(ValueError):
                    call()


class CompareTest(unittest.TestCase):
    def test_bins_example(self):
        rows = compare_bins([-3, -1, -0.5, 0, 0.5, 1, 1, 8], 0, 1, [-1, 0, 1])
        self.assertEqual([observed for observed, _ in rows],
                         [0.125, 0.25, 0.25, 0.375])
        for _, expected in rows:
            self.assertAlmostEqual(expected, 0.25, places=14)

    def test_bins_cover_the_whole_line(self):
        rows = compare_bins([5, 6], 2, 3, [-10, 0, 1.5])
        self.assertEqual([r[0] for r in rows], [0, 0, 0, 1])
        self.assertAlmostEqual(sum(r[1] for r in rows), 1.0, places=14)

    def test_single_edge_touching_a_hit(self):
        self.assertEqual([r[0] for r in compare_bins([4], 0, 1, [4])], [0, 1])

    def test_bad_edges(self):
        for edges in ([], [1, 1], [2, 1], [0, math.inf], [math.nan]):
            with self.assertRaises(ValueError):
                compare_bins([1], 0, 1, edges)

    def test_gap_examples(self):
        self.assertAlmostEqual(max_cdf_gap([0], 0, 1), 0.5, places=14)
        self.assertAlmostEqual(max_cdf_gap([-1, 1], 0, 1), 0.25, places=14)
        self.assertAlmostEqual(max_cdf_gap([-1, -1], 0, 1), 0.75, places=14)
        self.assertAlmostEqual(max_cdf_gap([1, 1], 0, 1), 0.75, places=14)

    def test_gap_matches_brute_force(self):
        rng = random.Random(5)
        for _ in range(200):
            hits = [rng.randint(-4, 4) for _ in range(rng.randint(1, 8))]
            px, py = rng.uniform(-3, 3), rng.uniform(0.2, 4)
            want = 0.0
            for x in hits:
                f = hit_cdf(x, px, py)
                at = sum(h <= x for h in hits) / len(hits)
                before = sum(h < x for h in hits) / len(hits)
                want = max(want, abs(at - f), abs(before - f))
            self.assertAlmostEqual(max_cdf_gap(hits, px, py), want, places=12)

    def test_gap_with_repeated_hits(self):
        # One jump of full height at the median leaves half above and half below.
        self.assertAlmostEqual(max_cdf_gap([0, 0, 0], 0, 1), 0.5)
        # The steps inside a tie do not exist, so only 0 and 3/4 count at x = 1.
        self.assertAlmostEqual(max_cdf_gap([1, 1, 1, 1e9], 0, 1), 0.75)

    def test_gap_exposes_a_wrong_source(self):
        hits = make_hits(0, 1, 4000, random.Random(21))
        self.assertLess(max_cdf_gap(hits, 0, 1), 2.2 / math.sqrt(4000))
        self.assertGreater(max_cdf_gap(hits, 1, 1), 0.1)
        self.assertGreater(max_cdf_gap(hits, 0, 3), 0.1)


class LikelihoodTest(unittest.TestCase):
    def test_example_and_product(self):
        self.assertAlmostEqual(log_likelihood([0], 0, 1), -math.log(math.pi), places=12)
        hits = [-2, 0.5, 3]
        want = sum(math.log(hit_pdf(x, 1, 2)) for x in hits)
        self.assertAlmostEqual(log_likelihood(hits, 1, 2), want, places=12)

    def test_many_hits_do_not_underflow(self):
        value = log_likelihood([1000.0] * 5000, 0, 1)
        self.assertAlmostEqual(value / 5000, math.log(hit_pdf(1000, 0, 1)), places=9)

    def test_bad_hits(self):
        for hits in ([], [math.nan], [0, 1, 2, math.inf], [0, 1, 2, 1e101]):
            for call in (lambda: log_likelihood(hits, 0, 1),
                         lambda: max_cdf_gap(hits, 0, 1),
                         lambda: compare_bins(hits, 0, 1, [0]),
                         lambda: estimate_source(hits),
                         lambda: improve_source(hits, (0, 1)),
                         lambda: best_grid_source(hits, [0], [1]),
                         lambda: estimate_px_known_height(hits, 1)):
                with self.assertRaises(ValueError):
                    call()


class GridTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_grid_source([0, 1, 2, 5], [0, 1, 2], [0.5, 1, 2]), (1, 1))
        self.assertEqual(best_grid_source([4], [1], [7]), (1, 7))

    def test_ties_go_to_the_earlier_value(self):
        # The two hits are symmetric around 0, so px and -px tie.
        self.assertEqual(best_grid_source([-1, 1], [-3, 3], [1])[0], -3)
        self.assertEqual(best_grid_source([-1, 1], [3, -3], [1])[0], 3)
        # With px = 0 and one hit at 1, the heights 0.25 and 4 tie as well.
        self.assertEqual(log_likelihood([1], 0, 0.25), log_likelihood([1], 0, 4))
        self.assertEqual(best_grid_source([1], [0], [0.25, 4]), (0, 0.25))
        self.assertEqual(best_grid_source([1], [0], [4, 0.25]), (0, 4))

    def test_matches_the_product_of_densities(self):
        rng = random.Random(33)
        for _ in range(200):
            hits = [rng.uniform(-5, 5) for _ in range(rng.randint(1, 8))]
            xs = [rng.uniform(-6, 6) for _ in range(rng.randint(1, 5))]
            ys = [rng.uniform(0.1, 6) for _ in range(rng.randint(1, 5))]
            want = max(((x, y) for x in xs for y in ys),
                       key=lambda p: math.prod(hit_pdf(h, *p) for h in hits))
            self.assertEqual(best_grid_source(hits, xs, ys), want)

    def test_finds_the_cell_of_the_true_source(self):
        hits = make_hits(3.0, 2.0, 4000, random.Random(34))
        self.assertEqual(
            best_grid_source(hits, range(-10, 11), [0.5, 1, 2, 4, 8]), (3, 2))

    def test_bad_values(self):
        for xs, ys in (([], [1]), ([0], []), ([0], [0]), ([math.nan], [1]), ([0], [1, -1])):
            with self.assertRaises(ValueError):
                best_grid_source([0, 1, 2], xs, ys)


class EstimateSourceTest(unittest.TestCase):
    def check(self, got, want, tolerance=1e-8):
        self.assertAlmostEqual(got[0], want[0], delta=tolerance * want[1])
        self.assertAlmostEqual(got[1], want[1], delta=tolerance * want[1])

    def test_examples(self):
        self.check(estimate_source([-1, 0, 1]), (0, 1 / math.sqrt(3)))
        self.check(estimate_source([0, 1, 2, 5]), (1.25, math.sqrt(0.9375)))
        self.check(estimate_source([0, 1, 2, 1000]), exact_four([0, 1, 2, 1000]))

    def test_three_and_four_hits_match_closed_forms(self):
        rng = random.Random(31)
        for _ in range(300):
            hits = rng.sample(range(-60, 61), 3)
            self.check(estimate_source(hits), exact_three(*hits), 1e-7)
            hits = rng.sample(range(-60, 61), 4)
            self.check(estimate_source(hits), exact_four(hits), 1e-6)

    def test_matches_grid_search(self):
        rng = random.Random(32)
        for _ in range(12):
            hits = [rng.uniform(-10, 10) for _ in range(rng.randint(5, 12))]
            self.check(estimate_source(hits), brute_source(hits), 1e-5)

    def test_order_shift_scale_and_mirror(self):
        hits = [0.5, -2.0, 7.0, 1.0, 1.5, 30.0]
        px, py = estimate_source(hits)
        self.check(estimate_source(hits[::-1]), (px, py))
        self.check(estimate_source([4 * x - 9 for x in hits]), (4 * px - 9, 4 * py))
        self.check(estimate_source([-x for x in hits]), (-px, py))

    def test_large_offset_and_far_outliers(self):
        got = estimate_source([1e9, 1e9 + 1, 1e9 + 2])
        self.assertAlmostEqual(got[0] - 1e9, 1.0, delta=1e-6)
        self.assertAlmostEqual(got[1], 1 / math.sqrt(3), delta=1e-7)
        self.check(estimate_source([-1e100, 0, 1, 2, 1e100]), (1, math.sqrt(3)))

    def test_two_tight_groups(self):
        for e, tolerance in ((1e-2, 1e-9), (1e-4, 1e-6)):
            hits = [0, e, 1, 1 + 2 * e]
            self.check(estimate_source(hits), exact_four(hits), tolerance)

    def test_half_of_the_hits_in_one_very_tight_group(self):
        for e in (1e-6, 1e-10, 1e-15, 1e-50, 1e-90):
            self.check(estimate_source([0, e, 1, 2]), (2 * e, math.sqrt(2 * e)), 1e-2)
        for hits in ([0, 1e-10, 1, 2], [-1, 1e-12, 0, 7], [-3, -2, 0, 1e-9]):
            exact = [Fraction(x) for x in hits]
            self.check(estimate_source(hits), exact_four(exact), 1e-9)

    def test_tight_group_next_to_equal_far_hits(self):
        # Four of the seven hits are close together, and the other three coincide.
        hits = [0, 1e-9, 1, 3, 1e8, 1e8, 1e8]
        px, py = estimate_source(hits)
        best = log_likelihood(hits, px, py)
        for dx, scale in ((1e-3, 1), (-1e-3, 1), (0, 1.001), (0, 0.999)):
            self.assertGreater(best, log_likelihood(hits, px + dx * py, py * scale))

    def test_repeated_hits_below_half_are_fine(self):
        for hits in ([0, 0, 0, 1, 2, 3, 4], [-1, 0, 0, 0, 1, 2, 3]):
            self.check(estimate_source(hits), brute_source(hits), 1e-5)

    def test_half_or_more_equal_hits(self):
        for hits in ([3], [1, 2], [4, 4], [1, 1, 1], [0, 0, 5],
                     [0, 0, 1, 1], [0, 0, 1, 2], [0, 0, 0, 7, 8, 9]):
            with self.assertRaises(ValueError):
                estimate_source(hits)

    def test_recovers_the_true_source(self):
        n = 20000
        for px, py, seed in ((2.0, 3.0, 41), (-500.0, 0.01, 42)):
            got = estimate_source(make_hits(px, py, n, random.Random(seed)))
            margin = 5 * py * math.sqrt(2 / n)
            self.assertAlmostEqual(got[0], px, delta=margin)
            self.assertAlmostEqual(got[1], py, delta=margin)


    def test_error_shrinks_as_the_sample_grows(self):
        def mean_squared_error(n):
            total = 0.0
            for seed in range(60):
                px, py = estimate_source(make_hits(1.0, 2.0, n, random.Random(1000 + seed)))
                total += (px - 1.0) ** 2 + (py - 2.0) ** 2
            return total / 60

        # Theory: 2 * py**2 / n for each coordinate, so 16 / n in total.
        for n in (50, 800):
            self.assertAlmostEqual(mean_squared_error(n) * n / 16, 1.0, delta=0.5)


class ImproveSourceTest(unittest.TestCase):
    def check(self, hits, start, want=None, tolerance=1e-5):
        px, py = improve_source(hits, start)
        want = want or estimate_source(hits)
        self.assertAlmostEqual(px, want[0], delta=tolerance * want[1])
        self.assertAlmostEqual(py, want[1], delta=tolerance * want[1])

    def test_examples(self):
        self.check([-1, 0, 1], (5, 5), (0, 1 / math.sqrt(3)))
        self.check([0, 1, 2, 5], (1, 1), (1.25, math.sqrt(0.9375)))

    def test_far_starts(self):
        for start in ((1e6, 1), (0, 1e-6), (-1e6, 1e6), (2, 1e9)):
            with self.subTest(start=start):
                self.check([0, 1, 2, 5], start)

    def test_random_hits_after_a_grid(self):
        rng = random.Random(35)
        for _ in range(40):
            px, py = rng.uniform(-50, 50), rng.uniform(0.5, 5)
            hits = make_hits(px, py, rng.randint(20, 60), rng)
            start = best_grid_source(hits, range(-50, 51, 10), [0.5, 1, 2, 4, 8])
            self.check(hits, start)

    def test_bad_input(self):
        for hits in ([3], [1, 2], [0, 0, 1, 1]):
            with self.assertRaises(ValueError):
                improve_source(hits, (0, 1))
        for start in ((0, 0), (0, -1), (math.inf, 1), (0, math.nan)):
            with self.assertRaises(ValueError):
                improve_source([0, 1, 2], start)


class KnownHeightTest(unittest.TestCase):
    def test_examples(self):
        self.assertAlmostEqual(estimate_px_known_height([5], 2), 5, places=4)
        self.assertAlmostEqual(estimate_px_known_height([-1, 1], 3), 0, places=4)
        self.assertAlmostEqual(abs(estimate_px_known_height([-10, 10], 1)),
                               math.sqrt(99), places=4)

    def test_picks_the_higher_of_two_peaks(self):
        self.assertAlmostEqual(
            estimate_px_known_height([0, 100, 100.5, 101], 0.5), 100.5, delta=0.01)

    def test_one_close_pair_beats_many_single_hits(self):
        # Each hit has its own peak, and only the last two share one.
        hits = [0, 50, 100, 150, 200, 200.6]
        for order in (hits, hits[::-1]):
            self.assertAlmostEqual(estimate_px_known_height(order, 0.5), 200.3, delta=0.02)

    def test_far_apart_hits(self):
        got = estimate_px_known_height([-1e100, 7, 7, 1e100], 1e-100)
        self.assertEqual(got, 7)

    def test_matches_dense_grid(self):
        rng = random.Random(51)
        for _ in range(60):
            hits = [rng.uniform(-20, 20) for _ in range(rng.randint(1, 9))]
            py = rng.choice([0.3, 1.0, 4.0])
            got = log_likelihood(hits, estimate_px_known_height(hits, py), py)
            low, high = min(hits), max(hits)
            grid = max(log_likelihood(hits, low + (high - low) * i / 800, py)
                       for i in range(801))
            self.assertGreaterEqual(got, grid - 2e-9)

    def test_bad_height(self):
        for py in (0, -1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                estimate_px_known_height([1, 2], py)


if __name__ == "__main__":
    unittest.main()
