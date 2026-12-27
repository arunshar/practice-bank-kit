"""Tests for g073: visible people in a line."""

import random
import unittest

from solution import (
    LineWatcher,
    last_person_visible,
    last_person_visible_classic,
    total_visible_pairs,
    visible_counts,
    visible_counts_classic,
)


def sees_main(h, a, b):
    lo, hi = min(a, b), max(a, b)
    between = h[lo + 1:hi]
    return not between or max(between) <= max(h[a], h[b])


def sees_classic(h, a, b):
    lo, hi = min(a, b), max(a, b)
    between = h[lo + 1:hi]
    return not between or max(between) < min(h[a], h[b])


def brute_counts(h, rule, direction="both"):
    n = len(h)
    out = []
    for i in range(n):
        if direction == "front":
            js = range(i)
        elif direction == "back":
            js = range(i + 1, n)
        else:
            js = [j for j in range(n) if j != i]
        out.append(sum(1 for j in js if rule(h, i, j)))
    return out


EXAMPLE = [1, 10, 6, 7, 9, 8, 2, 4, 3, 5]


class TestExample(unittest.TestCase):
    def test_reported_example_part1(self):
        self.assertEqual(last_person_visible(EXAMPLE), 6)

    def test_reported_example_seen_set(self):
        n = len(EXAMPLE)
        seen = [EXAMPLE[j] for j in range(n - 1) if sees_main(EXAMPLE, n - 1, j)]
        self.assertEqual(sorted(seen), sorted([3, 4, 2, 8, 9, 10]))

    def test_reported_example_part2_last_entry(self):
        self.assertEqual(visible_counts(EXAMPLE)[-1], 6)
        self.assertEqual(visible_counts(EXAMPLE, "front")[-1], 6)

    def test_example_part2_matches_brute(self):
        self.assertEqual(visible_counts(EXAMPLE), brute_counts(EXAMPLE, sees_main))

    def test_classic_rule_on_example_differs(self):
        # Under the classic rule the last person sees only 3, 4 and 8.
        self.assertEqual(last_person_visible_classic(EXAMPLE), 3)


class TestEdges(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(last_person_visible([]), 0)
        self.assertEqual(visible_counts([]), [])
        self.assertEqual(visible_counts_classic([]), [])
        self.assertEqual(last_person_visible_classic([]), 0)
        self.assertEqual(total_visible_pairs([]), 0)

    def test_single(self):
        self.assertEqual(last_person_visible([7]), 0)
        self.assertEqual(visible_counts([7]), [0])
        self.assertEqual(visible_counts_classic([7]), [0])

    def test_two(self):
        self.assertEqual(visible_counts([3, 9]), [1, 1])
        self.assertEqual(visible_counts_classic([3, 9]), [1, 1])

    def test_all_equal(self):
        h = [4] * 6
        self.assertEqual(visible_counts(h), [5] * 6)  # equals never block
        self.assertEqual(visible_counts_classic(h), [1, 2, 2, 2, 2, 1])

    def test_ties_with_blocker(self):
        h = [5, 9, 5, 5]
        self.assertEqual(visible_counts(h), brute_counts(h, sees_main))
        self.assertEqual(last_person_visible(h), 2)  # the 9 blocks the front 5

    def test_sorted(self):
        inc = list(range(1, 8))
        dec = inc[::-1]
        self.assertEqual(visible_counts(inc), [6] * 7)
        self.assertEqual(visible_counts(dec), [6] * 7)
        self.assertEqual(visible_counts_classic(inc), [1] + [2] * 5 + [1])

    def test_large_values(self):
        h = [10**18, -(10**18), 10**18 - 1, 0]
        self.assertEqual(visible_counts(h), brute_counts(h, sees_main))
        self.assertEqual(visible_counts_classic(h), brute_counts(h, sees_classic))

    def test_bad_direction(self):
        with self.assertRaises(ValueError):
            visible_counts([1, 2], "sideways")
        with self.assertRaises(ValueError):
            visible_counts_classic([1, 2], "up")

    def test_line_watcher_on_example(self):
        w = LineWatcher()
        got = [w.add(x) for x in EXAMPLE]
        self.assertEqual(got, visible_counts(EXAMPLE, "front"))
        self.assertEqual(got[-1], 6)

    def test_long_input_runs(self):
        rng = random.Random(1)
        h = [rng.randint(1, 1000) for _ in range(200_000)]
        out = visible_counts(h)
        self.assertEqual(len(out), len(h))
        self.assertEqual(out[-1], last_person_visible(h))


class TestRandomized(unittest.TestCase):
    def test_random_against_brute(self):
        rng = random.Random(20261211)
        for _ in range(600):
            n = rng.randint(0, 14)
            h = [rng.randint(1, rng.choice([3, 6, 50])) for _ in range(n)]
            for d in ("both", "front", "back"):
                self.assertEqual(visible_counts(h, d), brute_counts(h, sees_main, d), (h, d))
                self.assertEqual(visible_counts_classic(h, d), brute_counts(h, sees_classic, d), (h, d))
            exp_last = brute_counts(h, sees_main, "front")[-1] if h else 0
            self.assertEqual(last_person_visible(h), exp_last, h)
            exp_last_c = brute_counts(h, sees_classic, "front")[-1] if h else 0
            self.assertEqual(last_person_visible_classic(h), exp_last_c, h)
            self.assertEqual(total_visible_pairs(h), sum(brute_counts(h, sees_main)) // 2)
            w = LineWatcher()
            self.assertEqual([w.add(x) for x in h], brute_counts(h, sees_main, "front"))


class TestAdversarialReview(unittest.TestCase):
    """Added in adversarial review: plateaus, nonpositive heights, big flat input."""

    def test_large_all_equal_is_linear_and_correct(self):
        # Long equal runs would make a naive search for p quadratic.
        n = 200_000
        h = [7] * n
        self.assertEqual(visible_counts(h, "front"), list(range(n)))
        self.assertEqual(last_person_visible(h), n - 1)
        self.assertEqual(total_visible_pairs(h), n * (n - 1) // 2)

    def test_plateaus_and_nonpositive_heights_against_brute(self):
        rng = random.Random(73)
        for _ in range(300):
            n = rng.randint(1, 16)
            h = []
            while len(h) < n:
                h.extend([rng.randint(-3, 3)] * rng.randint(1, 4))
            h = h[:n]
            self.assertEqual(visible_counts(h), brute_counts(h, sees_main), h)
            self.assertEqual(visible_counts_classic(h), brute_counts(h, sees_classic), h)

    def test_tall_wall_then_equal_pair(self):
        # Equal people on both sides of a taller wall cannot see each other.
        h = [3, 8, 3]
        self.assertEqual(visible_counts(h), [1, 2, 1])
        self.assertEqual(last_person_visible([3, 8, 8, 3]), 2)


if __name__ == "__main__":
    unittest.main()
