import random
import unittest
from fractions import Fraction

from solution import closest_approach


def position(track, t):
    """Find a position by a plain scan, independent of the solution."""
    for time, x, y in track:
        if time == t:
            return Fraction(x), Fraction(y)
    for (t0, x0, y0), (t1, x1, y1) in zip(track, track[1:]):
        if t0 < t < t1:
            left, right = t1 - t, t - t0
            return (
                Fraction(x0 * left + x1 * right) / (t1 - t0),
                Fraction(y0 * left + y1 * right) / (t1 - t0),
            )
    return None


def squared_distance(a, b, t):
    p, q = position(a, t), position(b, t)
    if p is None or q is None:
        return None
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def oracle(a, b):
    """Try each pair of segments and fit its parabola through three times."""
    candidates = {t for t, _, _ in a} | {t for t, _, _ in b}
    for (a0, _, _), (a1, _, _) in zip(a, a[1:]):
        for (b0, _, _), (b1, _, _) in zip(b, b[1:]):
            lo, hi = max(a0, b0), min(a1, b1)
            if lo >= hi:
                continue
            half = Fraction(hi - lo, 2)
            mid = lo + half
            f0 = squared_distance(a, b, lo)
            f1 = squared_distance(a, b, mid)
            f2 = squared_distance(a, b, hi)
            curve = f0 - 2 * f1 + f2
            if curve > 0:
                vertex = mid - half * (f2 - f0) / (2 * curve)
                if lo <= vertex <= hi:
                    candidates.add(vertex)
    scored = []
    for t in candidates:
        d2 = squared_distance(a, b, t)
        if d2 is not None:
            scored.append((d2, Fraction(t)))
    if not scored:
        return None
    d2, t = min(scored)
    return t, d2


def random_track(rng, max_samples, max_time, size):
    count = rng.randint(1, max_samples)
    times = sorted(rng.sample(range(max_time + 1), count))
    return [(t, rng.randint(-size, size), rng.randint(-size, size)) for t in times]


class ClosestApproachTest(unittest.TestCase):
    def test_crossing_between_samples(self):
        a = [(0, 0, 0), (10, 10, 0)]
        b = [(0, 10, 3), (10, 0, 3)]
        self.assertEqual(closest_approach(a, b), (5, 9))

    def test_bend_in_either_track(self):
        still = [(0, 0, 0), (10, 0, 0)]
        bend = [(0, 0, 10), (5, 0, 1), (10, 0, 10)]
        self.assertEqual(closest_approach(still, bend), (5, 1))
        self.assertEqual(closest_approach(bend, still), (5, 1))

    def test_constant_distance_returns_earliest_time(self):
        a = [(0, 0, 0), (8, 8, 0)]
        b = [(2, 2, 5), (6, 6, 5)]
        self.assertEqual(closest_approach(a, b), (2, 25))

    def test_two_equal_minima_return_the_first(self):
        a = [(0, 0, 0), (20, 0, 0)]
        b = [(0, 0, 5), (4, 0, 1), (8, 0, 5), (12, 0, 1), (20, 0, 5)]
        self.assertEqual(closest_approach(a, b), (4, 1))

    def test_no_shared_time(self):
        self.assertIsNone(
            closest_approach([(0, 0, 0), (3, 1, 1)], [(4, 0, 0), (9, 1, 1)])
        )

    def test_one_shared_instant(self):
        a = [(0, 0, 0), (5, 5, 0)]
        b = [(5, 5, 3), (9, 9, 9)]
        self.assertEqual(closest_approach(a, b), (5, 9))
        self.assertEqual(closest_approach(b, a), (5, 9))

    def test_single_sample_inside_other_track(self):
        a = [(4, 1, 1)]
        b = [(0, 0, 0), (8, 8, 0)]
        self.assertEqual(closest_approach(a, b), (4, 10))
        self.assertEqual(closest_approach(a, a), (4, 0))

    def test_drones_still_closing_at_the_end(self):
        a = [(0, 0, 0), (4, 0, 0)]
        b = [(0, 0, 10), (4, 0, 6)]
        self.assertEqual(closest_approach(a, b), (4, 36))

    def test_fractional_time_is_exact(self):
        a = [(0, 0, 0), (3, 0, 0)]
        b = [(0, -1, 1), (3, 1, 2)]
        result = closest_approach(a, b)
        self.assertEqual(result, (Fraction(3, 5), Fraction(9, 5)))
        self.assertIsInstance(result[0], Fraction)
        self.assertIsInstance(result[1], Fraction)

    def test_random_against_oracle(self):
        rng = random.Random(5005)
        for _ in range(500):
            a = random_track(rng, 6, 14, 6)
            b = random_track(rng, 6, 14, 6)
            self.assertEqual(closest_approach(a, b), oracle(a, b), (a, b))

    def test_swap_gives_the_same_answer(self):
        rng = random.Random(5006)
        for _ in range(100):
            a = random_track(rng, 8, 40, 1000)
            b = random_track(rng, 8, 40, 1000)
            self.assertEqual(closest_approach(a, b), closest_approach(b, a))

    def test_larger_input(self):
        rng = random.Random(5007)
        a = [(2 * i, rng.randint(-100, 100), 0) for i in range(3000)]
        b = [(2 * i + 1, rng.randint(-100, 100), 500) for i in range(3000)]
        t, d2 = closest_approach(a, b)
        self.assertEqual(squared_distance(a, b, t), d2)
        self.assertEqual(d2, 250000)


if __name__ == "__main__":
    unittest.main()
