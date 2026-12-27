"""Tests for a108. Brute forces live here and share no code with the solution."""

import random
import unittest
from itertools import combinations, product

from solution import (
    min_batches_for_padding,
    min_padding_fixed_order,
    min_padding_with_limits,
    min_total_padding,
    plan_batches,
)


def padding_of(batches):
    """Total padding of batches that are given as lists of lengths."""
    return sum(max(b) * len(b) - sum(b) for b in batches if b)


def brute_free(lengths, groups, size=None, tokens=None):
    """Try every assignment of documents to batches."""
    best = None
    for choice in product(range(groups), repeat=len(lengths)):
        batches = [[] for _ in range(groups)]
        for length, group in zip(lengths, choice):
            batches[group].append(length)
        used = [b for b in batches if b]
        if size is not None and any(len(b) > size for b in used):
            continue
        if tokens is not None and any(max(b) * len(b) > tokens for b in used):
            continue
        padding = padding_of(used)
        if best is None or padding < best:
            best = padding
    return best


def brute_fixed(lengths, groups):
    """Try every set of cut positions."""
    n = len(lengths)
    if n == 0:
        return 0
    best = None
    for cuts in range(min(groups, n)):
        for places in combinations(range(1, n), cuts):
            edges = [0, *places, n]
            padding = padding_of([lengths[a:b] for a, b in zip(edges, edges[1:])])
            if best is None or padding < best:
                best = padding
    return best


EXAMPLES = [
    ([1, 2, 10, 11], 2, 2),
    ([5, 1, 9, 5, 2], 2, 7),
    ([5, 1, 9, 5, 2], 3, 1),
    ([1, 1, 1, 10], 2, 0),
    ([1, 1, 1, 1, 1, 3, 6], 2, 3),
    ([4, 7], 5, 0),
]


class PlanChecks(unittest.TestCase):
    def check_plan(self, lengths, groups, expected):
        plan = plan_batches(lengths, groups)
        flat = sorted(index for batch in plan for index in batch)
        self.assertEqual(flat, list(range(len(lengths))))
        self.assertTrue(all(batch for batch in plan))
        self.assertEqual(len(plan), min(groups, len(set(lengths))))
        got = padding_of([[lengths[i] for i in batch] for batch in plan])
        self.assertEqual(got, expected)


class TestBase(PlanChecks):
    def test_examples(self):
        for lengths, groups, expected in EXAMPLES:
            with self.subTest(lengths=lengths, groups=groups):
                self.assertEqual(min_total_padding(lengths, groups), expected)
                self.check_plan(lengths, groups, expected)

    def test_no_documents(self):
        self.assertEqual(min_total_padding([], 3), 0)
        self.assertEqual(plan_batches([], 3), [])

    def test_one_document_and_one_batch(self):
        self.assertEqual(min_total_padding([8], 1), 0)
        self.assertEqual(plan_batches([8], 4), [[0]])
        self.assertEqual(min_total_padding([3, 8, 5], 1), 8)

    def test_equal_lengths_share_a_batch(self):
        self.assertEqual(min_total_padding([6] * 9, 1), 0)
        self.check_plan([6] * 9, 4, 0)

    def test_zero_length_documents(self):
        self.assertEqual(min_total_padding([0, 0, 4], 1), 8)
        self.assertEqual(min_total_padding([0, 0, 4], 2), 0)
        self.assertEqual(min_total_padding([0, 0], 1), 0)

    def test_batch_count_boundary(self):
        self.assertEqual(min_total_padding([1, 2, 3, 4], 3), 1)
        self.assertEqual(min_total_padding([1, 2, 3, 4], 4), 0)

    def test_input_is_not_changed(self):
        lengths = [5, 1, 9]
        min_total_padding(lengths, 2)
        plan_batches(lengths, 2)
        self.assertEqual(lengths, [5, 1, 9])

    def test_random_against_brute_force(self):
        rng = random.Random(108)
        for _ in range(350):
            top = rng.choice([3, 12, 60])
            lengths = [rng.randint(0, top) for _ in range(rng.randint(0, 7))]
            groups = rng.randint(1, 3)
            expected = brute_free(lengths, groups)
            with self.subTest(lengths=lengths, groups=groups):
                self.assertEqual(min_total_padding(lengths, groups), expected)
                self.check_plan(lengths, groups, expected)

    def test_medium_random_against_limit_variant(self):
        # With no limits, the variant must agree on larger inputs.
        rng = random.Random(801)
        for _ in range(60):
            lengths = [rng.randint(0, 500) for _ in range(rng.randint(10, 45))]
            groups = rng.randint(1, 9)
            expected = min_padding_with_limits(lengths, groups)
            with self.subTest(lengths=lengths, groups=groups):
                self.assertEqual(min_total_padding(lengths, groups), expected)
                self.check_plan(lengths, groups, expected)

    def test_large_input_with_known_answer(self):
        # Lengths 1..5000 in 100 batches: equal blocks of 50 are best, because
        # a block of m neighbors costs m(m-1)/2, which is convex in m.
        lengths = list(range(1, 5001))
        random.Random(5).shuffle(lengths)
        expected = 100 * (50 * 49 // 2)
        self.assertEqual(min_total_padding(lengths, 100), expected)
        self.check_plan(lengths, 100, expected)

    def test_invalid_input(self):
        for function in (min_total_padding, plan_batches, min_padding_fixed_order,
                         min_padding_with_limits):
            for lengths in ([3, -1], [2.5], [True], ["4"], [None]):
                with self.subTest(function=function.__name__, lengths=lengths):
                    with self.assertRaises(ValueError):
                        function(lengths, 2)
            for groups in (0, -1, 1.0, True, None):
                for lengths in ([], [1, 2]):
                    with self.subTest(function=function.__name__, groups=groups):
                        with self.assertRaises(ValueError):
                            function(lengths, groups)


class TestLimits(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_padding_with_limits([1, 1, 1, 10], 2, max_batch_size=2), 9)
        self.assertEqual(min_padding_with_limits([4, 4, 4, 5], 2, max_batch_tokens=10), 1)
        self.assertIsNone(min_padding_with_limits([1, 2, 3], 1, max_batch_size=2))

    def test_limits_are_inclusive(self):
        self.assertEqual(min_padding_with_limits([2, 3], 1, max_batch_size=2), 1)
        self.assertIsNone(min_padding_with_limits([2, 3], 1, max_batch_size=1))
        self.assertEqual(min_padding_with_limits([2, 3], 1, max_batch_tokens=6), 1)
        self.assertIsNone(min_padding_with_limits([2, 3], 1, max_batch_tokens=5))

    def test_document_longer_than_token_limit(self):
        self.assertIsNone(min_padding_with_limits([1, 9], 2, max_batch_tokens=8))

    def test_zero_token_limit(self):
        self.assertEqual(min_padding_with_limits([0, 0], 1, max_batch_tokens=0), 0)
        self.assertIsNone(min_padding_with_limits([0, 1], 2, max_batch_tokens=0))

    def test_no_documents(self):
        self.assertEqual(min_padding_with_limits([], 1, 1, 0), 0)

    def test_invalid_limits(self):
        for size in (0, -2, 1.5, True):
            with self.assertRaises(ValueError):
                min_padding_with_limits([1], 1, max_batch_size=size)
        for tokens in (-1, 2.0, False):
            with self.assertRaises(ValueError):
                min_padding_with_limits([1], 1, max_batch_tokens=tokens)

    def test_random_against_brute_force(self):
        rng = random.Random(1080)
        for _ in range(400):
            lengths = [rng.randint(0, 9) for _ in range(rng.randint(0, 6))]
            groups = rng.randint(1, 3)
            size = rng.choice([None, 1, 2, 3, 4])
            tokens = rng.choice([None, rng.randint(0, 40)])
            with self.subTest(lengths=lengths, groups=groups, size=size, tokens=tokens):
                self.assertEqual(
                    min_padding_with_limits(lengths, groups, size, tokens),
                    brute_free(lengths, groups, size, tokens),
                )


class TestFixedOrder(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_padding_fixed_order([1, 10, 1, 10], 2), 9)
        self.assertEqual(min_total_padding([1, 10, 1, 10], 2), 0)

    def test_edges(self):
        self.assertEqual(min_padding_fixed_order([], 2), 0)
        self.assertEqual(min_padding_fixed_order([7], 3), 0)
        self.assertEqual(min_padding_fixed_order([9, 1, 1], 1), 16)
        self.assertEqual(min_padding_fixed_order([9, 1, 9], 3), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(400):
            lengths = [rng.randint(0, 15) for _ in range(rng.randint(0, 9))]
            groups = rng.randint(1, 5)
            with self.subTest(lengths=lengths, groups=groups):
                self.assertEqual(
                    min_padding_fixed_order(lengths, groups),
                    brute_fixed(lengths, groups),
                )


class TestPaddingBudget(unittest.TestCase):
    def test_examples(self):
        for budget, expected in ((2, 2), (1, 3), (0, 4)):
            self.assertEqual(
                min_batches_for_padding([1, 2, 10, 11], budget), expected)

    def test_edges(self):
        self.assertEqual(min_batches_for_padding([], 0), 0)
        self.assertEqual(min_batches_for_padding([5, 5, 5], 0), 1)
        self.assertEqual(min_batches_for_padding([1, 4], 3), 1)
        self.assertEqual(min_batches_for_padding([1, 4], 2), 2)

    def test_invalid_input(self):
        for budget in (-1, 0.5, True, None):
            with self.assertRaises(ValueError):
                min_batches_for_padding([1], budget)
        with self.assertRaises(ValueError):
            min_batches_for_padding([-1], 3)

    def test_random_against_brute_force(self):
        rng = random.Random(81)
        for _ in range(150):
            lengths = [rng.randint(0, 9) for _ in range(rng.randint(1, 5))]
            budget = rng.randint(0, 20)
            expected = next(
                groups for groups in range(1, len(lengths) + 1)
                if brute_free(lengths, groups) <= budget
            )
            with self.subTest(lengths=lengths, budget=budget):
                self.assertEqual(min_batches_for_padding(lengths, budget), expected)


class TestAdversarial(PlanChecks):
    @staticmethod
    def direct(lengths, groups):
        """The quadratic program over single documents, written separately."""
        docs = sorted(lengths)
        n = len(docs)
        cost = [0] + [docs[j - 1] * j for j in range(1, n + 1)]
        for _ in range(min(groups, n) - 1):
            cost = [0] + [
                min(cost[i] + docs[j - 1] * (j - i) for i in range(j))
                for j in range(1, n + 1)
            ]
        return cost[n] - sum(docs)

    def test_heavy_repeats_and_wide_gaps(self):
        # Lengths that double, repeated counts and zeros stress the crossings.
        rng = random.Random(1088)
        for _ in range(80):
            lengths = [0] * rng.randint(0, 3)
            for power in range(rng.randint(1, 14)):
                lengths += [2**power] * rng.randint(0, 6)
            for groups in range(1, 8):
                expected = self.direct(lengths, groups)
                with self.subTest(lengths=lengths, groups=groups):
                    self.assertEqual(min_total_padding(lengths, groups), expected)
                    if lengths:
                        self.check_plan(lengths, groups, expected)

    def test_three_lines_through_one_point(self):
        # Several cuts tie, so the crossing comparisons are equalities.
        self.assertEqual(min_total_padding([1, 2, 3, 4, 5, 6], 2), 6)
        self.assertEqual(min_total_padding([2, 4, 6, 8], 3), 2)
        self.check_plan([1, 2, 3, 4, 5, 6], 4, 2)

    def test_lengths_beyond_64_bits(self):
        big = 10**25
        self.assertEqual(min_total_padding([1, big, big + 3, 2], 2), 4)
        self.assertEqual(min_padding_with_limits([1, big, big + 3, 2], 2), 4)
        # The best cut is after the first document, which costs 3 + (big + 1).
        self.assertEqual(min_padding_fixed_order([1, big, big + 3, 2], 2), big + 4)

    def test_more_batches_than_documents(self):
        self.assertEqual(min_total_padding([3, 9], 10**9), 0)
        self.assertEqual(plan_batches([9, 3], 10**9), [[1], [0]])
        self.assertEqual(min_padding_fixed_order([3, 9], 10**9), 0)
        self.assertEqual(min_padding_with_limits([3, 9], 10**9, 1), 0)


if __name__ == "__main__":
    unittest.main()
