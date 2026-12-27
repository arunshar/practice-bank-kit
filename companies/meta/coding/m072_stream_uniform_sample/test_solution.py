"""Tests for m072. Distribution checks use exact enumeration or fixed seeds."""

import math
import random
import unittest
from collections import Counter
from fractions import Fraction
from itertools import combinations

from solution import (
    StreamSampler,
    merge_samples,
    sample_stream,
    sample_stream_fewer_draws,
    sample_weighted_stream,
)

UNWEIGHTED = (sample_stream, sample_stream_fewer_draws)


class OtherRandomSource(Exception):
    """The code under test used a random call that cannot be enumerated."""


class ScriptedRandom(random.Random):
    """Replay a list of integer outcomes and record the size of each choice."""

    def __init__(self, script):
        super().__init__(0)
        self.script = script
        self.sizes = []

    def randrange(self, start, stop=None, step=1):
        options = range(start) if stop is None else range(start, stop, step)
        if not options:
            raise ValueError("empty range")
        at = len(self.sizes)
        self.sizes.append(len(options))
        if at == len(self.script):
            self.script.append(0)
        return options[self.script[at]]

    def randint(self, a, b):
        return self.randrange(a, b + 1)

    def choice(self, seq):
        return seq[self.randrange(len(seq))]

    def random(self):
        raise OtherRandomSource

    def getrandbits(self, k):
        raise OtherRandomSource


def exact_law(run):
    """Return {frozenset: probability} over every random outcome of run(rng)."""
    law = Counter()
    script = []
    while True:
        rng = ScriptedRandom(script)
        result = run(rng)
        law[frozenset(result)] += Fraction(1, math.prod(rng.sizes))
        while script and script[-1] == rng.sizes[len(script) - 1] - 1:
            script.pop()
        if not script:
            return dict(law)
        script[-1] += 1


def uniform_law(items, k):
    """Brute force: list every subset of size min(k, n) with equal chance."""
    subsets = [frozenset(c) for c in combinations(items, min(k, len(items)))]
    return {s: Fraction(1, len(subsets)) for s in subsets}


def successive_law(weights, k):
    """Brute force: follow every order of k weighted draws of positions."""
    law = Counter()

    def walk(chosen, chance):
        left = [i for i in range(len(weights)) if i not in chosen and weights[i]]
        if len(chosen) == k or not left:
            law[frozenset(chosen)] += chance
            return
        total = sum(weights[i] for i in left)
        for i in left:
            walk(chosen + (i,), chance * Fraction(weights[i], total))

    walk((), Fraction(1))
    return dict(law)


class CountingRandom(random.Random):
    def __init__(self, seed):
        self.calls = 0
        super().__init__(seed)

    def random(self):
        self.calls += 1
        return super().random()

    def getrandbits(self, k):
        self.calls += 1
        return super().getrandbits(k)


class Token:
    """An item that counts how many of its kind are alive."""

    live = 0
    peak = 0

    def __init__(self):
        Token.live += 1
        Token.peak = max(Token.peak, Token.live)

    def __del__(self):
        Token.live -= 1


class Case(unittest.TestCase):
    def assert_law(self, run, law, trials, seed):
        """Check seeded frequencies against a law, with a 5.5 sigma margin."""
        rng = random.Random(seed)
        counts = Counter(frozenset(run(rng)) for _ in range(trials))
        self.assertLessEqual(set(counts), set(law))
        for outcome, chance in law.items():
            p = float(chance)
            margin = 5.5 * math.sqrt(trials * p * (1 - p)) + 1e-9
            self.assertLessEqual(abs(counts[outcome] - trials * p), margin, outcome)

    def assert_exact(self, run, law):
        try:
            got = exact_law(run)
        except OtherRandomSource:
            self.skipTest("the exact check needs randrange, randint or choice")
        self.assertEqual(got, law)


class TestBase(Case):
    def test_example_pairs_of_four(self):
        law = uniform_law("abcd", 2)
        self.assertEqual(set(law.values()), {Fraction(1, 6)})
        for function in UNWEIGHTED:
            with self.subTest(function=function.__name__):
                self.assert_law(lambda r: function("abcd", 2, r), law, 20000, 1)

    def test_example_single_item(self):
        law = {frozenset(c): Fraction(1, 3) for c in "xyz"}
        for function in UNWEIGHTED:
            with self.subTest(function=function.__name__):
                self.assert_law(lambda r: function("xyz", 1, r), law, 20000, 2)

    def test_example_short_stream(self):
        for function in UNWEIGHTED:
            for items in ([], [10], [10, 20], [10, 20, 30]):
                with self.subTest(function=function.__name__, items=items):
                    self.assertEqual(sorted(function(iter(items), 3)), items)

    def test_exact_law_for_small_streams(self):
        for n in range(1, 7):
            for k in range(1, n + 1):
                with self.subTest(n=n, k=k):
                    self.assert_exact(
                        lambda r: sample_stream(range(n), k, r),
                        uniform_law(range(n), k),
                    )

    def test_every_prefix_is_uniform(self):
        def run(rng, stop):
            sampler = StreamSampler(2, rng)
            for item in range(stop):
                sampler.add(item)
                sampler.sample()  # Reading must not change the law.
            return sampler.sample()

        for stop in range(1, 7):
            with self.subTest(stop=stop):
                self.assert_law(
                    lambda r: run(r, stop), uniform_law(range(stop), 2), 8000, stop
                )

    def test_random_cases_against_store_everything(self):
        picker = random.Random(72)
        for case in range(12):
            n = picker.randint(1, 30)
            k = picker.randint(1, n + 2)
            size = min(k, n)
            trials = 3000
            brute = Counter()
            for _ in range(trials):
                brute.update(picker.sample(list(range(n)), size))
            p = size / n
            margin = 5.5 * math.sqrt(2 * trials * p * (1 - p)) + 1e-9
            for function in UNWEIGHTED:
                rng = random.Random(1000 + case)
                counts = Counter()
                for _ in range(trials):
                    got = function(iter(range(n)), k, rng)
                    self.assertEqual(len(got), size)
                    self.assertEqual(len(set(got)), size)
                    counts.update(got)
                with self.subTest(function=function.__name__, n=n, k=k):
                    for item in range(n):
                        self.assertLessEqual(abs(counts[item] - brute[item]), margin)

    def test_equal_and_unhashable_items_count_by_position(self):
        for function in UNWEIGHTED:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([5, 5, 5, 5], 3), [5, 5, 5])
                self.assertEqual(function([None] * 9, 2), [None, None])
                self.assertEqual(function([[1], [1]], 2), [[1], [1]])
                # P(the single "b" among 4 items is kept) is 2/4.
                rng = random.Random(3)
                hits = sum("b" in function("aaba", 2, rng) for _ in range(20000))
                self.assertLess(abs(hits - 10000), 400)

    def test_k_far_above_the_stream_length(self):
        for function in UNWEIGHTED:
            with self.subTest(function=function.__name__):
                self.assertEqual(sorted(function(iter([3, 1, 2]), 10**30)), [1, 2, 3])
        pairs = [("a", 1), ("b", 2)]
        self.assertEqual(sorted(sample_weighted_stream(iter(pairs), 10**30)), ["a", "b"])

    def test_first_item_after_the_fill_has_the_right_chance(self):
        # With n = k + 1, item k + 1 is kept with chance k / (k + 1).
        for function in UNWEIGHTED:
            rng, trials = random.Random(8), 20000
            hits = sum(9 in function(range(10), 9, rng) for _ in range(trials))
            with self.subTest(function=function.__name__):
                self.assertLess(abs(hits - 0.9 * trials), 5.5 * math.sqrt(trials * 0.09))

    def test_sampler_state(self):
        sampler = StreamSampler(2, random.Random(0))
        self.assertEqual((sampler.seen, sampler.sample()), (0, []))
        for count in range(1, 10):
            sampler.add(count)
            self.assertEqual(sampler.seen, count)
            self.assertEqual(len(sampler.sample()), min(2, count))
        copy = sampler.sample()
        copy.clear()
        self.assertEqual(len(sampler.sample()), 2)

    def test_same_seed_gives_same_sample(self):
        for function in UNWEIGHTED:
            first = function(range(1000), 10, random.Random(9))
            self.assertEqual(first, function(range(1000), 10, random.Random(9)))

    def test_memory_holds_only_the_sample(self):
        for function in UNWEIGHTED:
            with self.subTest(function=function.__name__):
                Token.live = Token.peak = 0
                kept = function((Token() for _ in range(5000)), 20, random.Random(4))
                self.assertEqual(len(kept), 20)
                self.assertLessEqual(Token.peak, 20 + 5)
                del kept

    def test_bad_k(self):
        for k in (0, -1, 2.0, "2", None, True):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    StreamSampler(k)
                for function in UNWEIGHTED + (sample_weighted_stream,):
                    with self.assertRaises(ValueError):
                        function([], k)
                with self.assertRaises(ValueError):
                    merge_samples([], 0, [], 0, k)


class TestFewerDraws(Case):
    def test_law_of_subsets(self):
        for n, k in ((5, 1), (6, 2), (7, 3), (5, 4), (6, 6)):
            with self.subTest(n=n, k=k):
                self.assert_law(
                    lambda r: sample_stream_fewer_draws(range(n), k, r),
                    uniform_law(range(n), k),
                    25000,
                    10 * n + k,
                )

    def test_each_position_of_a_longer_stream(self):
        trials, n, k = 20000, 80, 4
        rng = random.Random(5)
        counts = Counter()
        for _ in range(trials):
            counts.update(sample_stream_fewer_draws(range(n), k, rng))
        margin = 5.5 * math.sqrt(trials * (k / n) * (1 - k / n))
        for item in range(n):
            self.assertLessEqual(abs(counts[item] - trials * k / n), margin, item)

    def test_number_of_random_calls(self):
        rng = CountingRandom(6)
        self.assertEqual(len(sample_stream_fewer_draws(range(100000), 5, rng)), 5)
        self.assertLess(rng.calls, 2000)


class TestMerge(Case):
    def merged_law(self, run_merge, a, b, k):
        """Average the exact merge law over all uniform input samples."""
        law = Counter()
        for sa, pa in uniform_law(a, k).items():
            for sb, pb in uniform_law(b, k).items():
                part = exact_law(lambda r: run_merge(sorted(sa), sorted(sb), r))
                for outcome, chance in part.items():
                    law[outcome] += pa * pb * chance
        return dict(law)

    def test_exact_law(self):
        for size_a, size_b, k in (
            (3, 1, 2), (1, 3, 2), (2, 2, 2), (4, 2, 1), (0, 3, 2),
            (3, 0, 2), (1, 1, 3), (4, 3, 3), (0, 0, 2),
        ):
            a = range(size_a)
            b = range(size_a, size_a + size_b)
            with self.subTest(a=size_a, b=size_b, k=k):
                try:
                    law = self.merged_law(
                        lambda sa, sb, r: merge_samples(sa, size_a, sb, size_b, k, r),
                        a, b, k,
                    )
                except OtherRandomSource:
                    self.skipTest("the exact check needs randrange or randint")
                self.assertEqual(law, uniform_law(range(size_a + size_b), k))

    def test_seeded_law_end_to_end(self):
        def run(rng):
            a = sample_stream(range(5), 2, rng)
            b = sample_stream(range(5, 7), 2, rng)
            return merge_samples(a, 5, b, 2, 2, rng)

        self.assert_law(run, uniform_law(range(7), 2), 25000, 7)

    def test_inputs_stay_unchanged(self):
        a, b = [1, 2], [3, 4]
        merge_samples(a, 9, b, 9, 2, random.Random(0))
        self.assertEqual((a, b), ([1, 2], [3, 4]))

    def test_bad_counts(self):
        for args in (
            ([1], 5, [2, 3], 2),  # The first sample is too short.
            ([1, 2, 3], 5, [], 0),  # The first sample is too long.
            ([1, 2], 1, [], 0),
            ([1, 2], 2, [3], 0),
            ([], -1, [1], 1),
            ([1, 2], 2.0, [], 0),
            ([1], True, [], 0),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                merge_samples(*args, 2)


class TestWeighted(Case):
    def check(self, weights, k, seed, trials=25000):
        self.assert_law(
            lambda r: sample_weighted_stream(enumerate(weights), k, r),
            successive_law(weights, k),
            trials,
            seed,
        )

    def test_example(self):
        law = successive_law([1, 1, 2], 2)
        self.assertEqual(law[frozenset({0, 1})], Fraction(1, 6))
        self.assertEqual(law[frozenset({0, 2})], Fraction(5, 12))
        self.check([1, 1, 2], 1, 11)
        self.check([1, 1, 2], 2, 12)

    def test_other_weights(self):
        self.check([5, 1, 3, 2], 2, 13)
        self.check([1, 2, 3, 4, 5], 3, 14)
        self.check([1, 1, 1, 1, 1], 2, 15)
        self.check([0, 2, 0, 1, 1], 2, 16)

    def test_zero_weight_and_short_streams(self):
        self.assertEqual(sample_weighted_stream([], 2), [])
        self.assertEqual(sample_weighted_stream([("a", 0), ("b", 0.0)], 2), [])
        pairs = [("a", 1), ("b", 0), ("c", 0.5)]
        self.assertEqual(sorted(sample_weighted_stream(pairs, 3)), ["a", "c"])

    def test_extreme_weights_and_items_without_order(self):
        pairs = [({}, 5e-324), ({}, 1.7e308), ({}, 10**400)]
        self.assertEqual(sample_weighted_stream(pairs, 3), [{}, {}, {}])
        named = [("tiny", 5e-324), ("huge", 1e300), ("tiny", 5e-324)]
        self.assertEqual(sample_weighted_stream(named, 1, random.Random(1)), ["huge"])

    def test_bad_weights(self):
        for weight in (-1, -0.5, math.nan, math.inf, -math.inf, "1", None, True):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                sample_weighted_stream([("a", 1), ("b", weight)], 1)


if __name__ == "__main__":
    unittest.main()
