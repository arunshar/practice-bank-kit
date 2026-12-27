import random
import unittest
from fractions import Fraction

from solution import PathThinner, thin_path


def segment_is_good(pings, i, j, eps):
    """Check every ping between i and j with integer arithmetic only."""
    t0, x0, y0 = pings[i]
    t1, x1, y1 = pings[j]
    span = t1 - t0
    for t, x, y in pings[i + 1:j]:
        if abs((x - x0) * span - (x1 - x0) * (t - t0)) > eps * span:
            return False
        if abs((y - y0) * span - (y1 - y0) * (t - t0)) > eps * span:
            return False
    return True


def oracle(pings, eps):
    """Apply the rule in the statement directly, with all pings stored."""
    if not pings:
        return []
    kept = [0]
    for j in range(1, len(pings)):
        if not segment_is_good(pings, kept[-1], j, eps):
            kept.append(j - 1)
    if kept[-1] != len(pings) - 1:
        kept.append(len(pings) - 1)
    return [pings[i] for i in kept]


def largest_error(pings, kept):
    """Rebuild the position at each time and return the worst axis error."""
    worst = Fraction(0)
    k = 0
    for t, x, y in pings:
        while k + 1 < len(kept) and kept[k + 1][0] <= t:
            k += 1
        t0, x0, y0 = kept[k]
        if t0 == t:
            guess = (Fraction(x0), Fraction(y0))
        else:
            t1, x1, y1 = kept[k + 1]
            part = Fraction(t - t0, t1 - t0)
            guess = (x0 + part * (x1 - x0), y0 + part * (y1 - y0))
        worst = max(worst, abs(guess[0] - x), abs(guess[1] - y))
    return worst


def fewest_pings(pings, eps):
    """Return the size of the smallest valid subset, by dynamic programming."""
    best = [1]
    for j in range(1, len(pings)):
        best.append(1 + min(
            best[i] for i in range(j) if segment_is_good(pings, i, j, eps)
        ))
    return best[-1]


def random_walk(rng, size, step):
    t, x, y = rng.randrange(100), 0, 0
    pings = []
    for _ in range(size):
        pings.append((t, x, y))
        t += rng.randrange(1, 5)
        x += rng.randrange(-step, step + 1)
        y += rng.randrange(-step, step + 1)
    return pings


class ThinPathTest(unittest.TestCase):
    def check(self, pings, eps, expected):
        self.assertEqual(oracle(pings, eps), expected)
        self.assertEqual(thin_path(pings, eps), expected)

    def test_example_1(self):
        pings = [(0, 0, 0), (1, 2, 1), (2, 4, 0), (3, 6, 0), (4, 6, 4), (5, 6, 8)]
        self.check(pings, 1, [(0, 0, 0), (3, 6, 0), (5, 6, 8)])

    def test_example_2(self):
        pings = [(0, 0, 0), (1, 5, 0), (10, 10, 0)]
        self.check(pings, 1, pings)
        self.check(pings, 4, [(0, 0, 0), (10, 10, 0)])

    def test_example_3_live_rule_can_keep_more_than_needed(self):
        pings = [(0, 0, 0), (1, 0, 0), (2, 3, 0), (3, 3, 0)]
        self.check(pings, 1, pings)
        self.assertEqual(fewest_pings(pings, 1), 2)

    def test_empty_one_and_two_pings(self):
        self.check([], 3, [])
        self.check([(5, 1, 1)], 3, [(5, 1, 1)])
        self.check([(5, 1, 1), (6, 9, 9)], 0, [(5, 1, 1), (6, 9, 9)])

    def test_eps_zero_keeps_only_velocity_changes(self):
        pings = [(0, 0, 0), (1, 1, 2), (3, 3, 6), (4, 4, 8), (5, 4, 8), (6, 4, 8)]
        self.check(pings, 0, [(0, 0, 0), (4, 4, 8), (6, 4, 8)])

    def test_error_equal_to_eps_is_allowed(self):
        self.check([(0, 0, 0), (1, 0, 2), (2, 0, 0)], 2, [(0, 0, 0), (2, 0, 0)])
        pings = [(0, 0, 0), (1, 0, 3), (2, 0, 0)]
        self.check(pings, 2, pings)

    def test_uneven_time_steps(self):
        # The path is straight in space, but the speed changes a lot.
        pings = [(0, 0, 0), (1, 90, 0), (10, 100, 0)]
        self.check(pings, 5, pings)

    def test_push_reports_a_kept_ping_with_a_delay_of_one(self):
        thinner = PathThinner(0)
        self.assertEqual(thinner.push(0, 0, 0), (0, 0, 0))
        self.assertIsNone(thinner.push(1, 1, 0))
        self.assertEqual(thinner.push(2, 5, 0), (1, 1, 0))
        self.assertEqual(thinner.finish(), (2, 5, 0))
        self.assertIsNone(thinner.finish())

    def test_random_against_oracle_and_bound(self):
        rng = random.Random(3303)
        for _ in range(500):
            pings = random_walk(rng, rng.randrange(1, 25), rng.choice([1, 3, 8]))
            eps = rng.randrange(0, 6)
            kept = thin_path(pings, eps)
            self.assertEqual(kept, oracle(pings, eps))
            self.assertLessEqual(largest_error(pings, kept), eps)
            self.assertGreaterEqual(len(kept), fewest_pings(pings, eps))

    def test_long_path_stays_inside_the_bound(self):
        pings = random_walk(random.Random(8), 6000, 3)
        kept = thin_path(pings, 10)
        self.assertLessEqual(largest_error(pings, kept), 10)
        self.assertLess(len(kept), len(pings) // 2)


if __name__ == "__main__":
    unittest.main()
