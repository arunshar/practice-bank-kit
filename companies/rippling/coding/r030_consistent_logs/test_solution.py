import random
import unittest

from solution import (
    consistent_span,
    count_consistent_stretches,
    longest_consistent_logs,
    longest_with_cap,
)


def top_count(items):
    return max((items.count(v) for v in items), default=0)


def rarest(logs):
    return min(logs.count(v) for v in logs)


def brute_spans(logs):
    """Every non-empty (start, end) that qualifies, by direct checking."""
    n = len(logs)
    if n == 0:
        return []
    g = rarest(logs)
    return [(i, j) for i in range(n) for j in range(i + 1, n + 1)
            if top_count(logs[i:j]) == g]


def brute_cap(logs, cap):
    n = len(logs)
    return max((j - i for i in range(n) for j in range(i + 1, n + 1)
                if top_count(logs[i:j]) <= cap), default=0)


class ExampleTests(unittest.TestCase):
    CASES = [
        ([1, 2, 1, 3, 1, 2], 3),
        ([1, 2, 2, 1, 3, 3], 6),
        ([5, 5, 5, 5], 4),
        ([4, 4, 4, 7, 7, 4], 4),
        ([], 0),
    ]

    def test_examples(self):
        for logs, want in self.CASES:
            with self.subTest(logs=logs):
                self.assertEqual(longest_consistent_logs(logs), want)

    def test_example_spans(self):
        self.assertEqual(consistent_span([4, 4, 4, 7, 7, 4]), (1, 5))
        self.assertEqual(consistent_span([1, 2, 2, 1, 3, 3]), (0, 6))


class EdgeTests(unittest.TestCase):
    def test_single_value(self):
        self.assertEqual(longest_consistent_logs([9]), 1)
        self.assertEqual(consistent_span([9]), (0, 1))
        self.assertEqual(count_consistent_stretches([9]), 1)

    def test_empty(self):
        self.assertEqual(longest_consistent_logs([]), 0)
        self.assertEqual(consistent_span([]), (0, 0))
        self.assertEqual(count_consistent_stretches([]), 0)
        self.assertEqual(longest_with_cap([], 3), 0)

    def test_strings(self):
        logs = ["err", "ok", "err", "warn", "ok"]
        self.assertEqual(longest_consistent_logs(logs), 3)

    def test_tie_takes_earliest_start(self):
        # g is 1. Both [1, 2] and [2, 3] have length 2.
        self.assertEqual(consistent_span([1, 2, 2, 3]), (0, 2))

    def test_longest_at_the_end(self):
        self.assertEqual(consistent_span([1, 1, 2, 3, 4]), (1, 5))

    def test_cap(self):
        logs = [1, 2, 3, 1, 2, 3, 1, 2]
        self.assertEqual(longest_with_cap(logs, 0), 0)
        self.assertEqual(longest_with_cap(logs, 1), 3)
        self.assertEqual(longest_with_cap(logs, 2), 6)
        self.assertEqual(longest_with_cap(logs, 3), 8)
        self.assertEqual(longest_with_cap(logs, 100), 8)

    def test_negative_cap(self):
        for logs in ([], [1, 2]):
            with self.subTest(logs=logs), self.assertRaises(ValueError):
                longest_with_cap(logs, -1)

    def test_input_not_changed(self):
        logs = [3, 1, 3, 2]
        longest_consistent_logs(logs)
        count_consistent_stretches(logs)
        self.assertEqual(logs, [3, 1, 3, 2])

    def test_large(self):
        n = 100_000
        distinct = list(range(n))
        self.assertEqual(longest_consistent_logs(distinct), n)
        self.assertEqual(count_consistent_stretches(distinct), n * (n + 1) // 2)
        same = [7] * n
        self.assertEqual(longest_consistent_logs(same), n)
        self.assertEqual(count_consistent_stretches(same), 1)


class AdversarialTests(unittest.TestCase):
    def test_values_that_compare_equal_are_one_value(self):
        # 1, 1.0 and True are one value, and the text "1" is another one.
        logs = [1, 1.0, True, "1", "1", "1"]
        self.assertEqual(longest_consistent_logs(logs), 6)
        self.assertEqual(longest_with_cap(logs, 2), 4)

    def test_negative_zero_and_non_ascii_values(self):
        logs = [0, -1, 0, "\u00e9", "\u00e9", "e"]
        self.assertEqual(longest_consistent_logs(logs), 3)
        self.assertEqual(consistent_span(logs), (1, 4))

    def test_huge_cap(self):
        self.assertEqual(longest_with_cap([3, 3, 3], 10**30), 3)

    def test_rarest_value_only_at_the_far_end(self):
        logs = [1, 1, 1, 2, 2, 2, 3, 4]
        self.assertEqual(longest_consistent_logs(logs), 3)
        self.assertEqual(consistent_span(logs), (5, 8))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(2500):
            n = rng.randint(0, 11)
            alphabet = rng.randint(1, 5)
            logs = [rng.randrange(alphabet) for _ in range(n)]
            spans = brute_spans(logs)
            best = max((j - i for i, j in spans), default=0)
            first = next(((i, j) for i, j in spans if j - i == best), (0, 0))
            cap = rng.randint(0, 4)
            with self.subTest(logs=logs, cap=cap):
                self.assertEqual(longest_consistent_logs(logs), best)
                self.assertEqual(consistent_span(logs), first)
                self.assertEqual(count_consistent_stretches(logs), len(spans))
                self.assertEqual(longest_with_cap(logs, cap), brute_cap(logs, cap))


if __name__ == "__main__":
    unittest.main()
