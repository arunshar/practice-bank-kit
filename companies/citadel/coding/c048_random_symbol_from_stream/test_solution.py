"""Tests for c048.

The main tool is exact_chances. It replays a function once for every possible
result of its random draws and adds up exact fractions, so no test on small
inputs depends on luck.
"""

import gc
import random
import unittest
import weakref
from collections import Counter
from fractions import Fraction
from itertools import combinations

from solution import (
    SymbolGroupSampler,
    SymbolSampler,
    WeightedSymbolSampler,
    merge_samplers,
    random_symbol,
)


class ScriptedRandom(random.Random):
    """Replays a fixed list of draws, then answers 0, and records each range width."""

    def __init__(self, script):
        super().__init__(0)
        self.script = list(script)
        self.draws = []
        self.widths = []

    def randrange(self, start, stop=None, step=1):
        if step != 1:
            raise AssertionError("the tests support only step 1")
        low, high = (0, start) if stop is None else (start, stop)
        width = high - low
        if width < 1:
            raise ValueError("empty range")
        position = len(self.draws)
        draw = self.script[position] if position < len(self.script) else 0
        self.draws.append(draw)
        self.widths.append(width)
        return low + draw

    def randint(self, a, b):
        return self.randrange(a, b + 1)

    def random(self):
        raise AssertionError("use rng.randrange or rng.randint")

    def getrandbits(self, k):
        raise AssertionError("use rng.randrange or rng.randint")


def exact_chances(run):
    """Return {result: exact chance} for run(rng) over all possible draws."""
    chances = Counter()
    script = []
    while True:
        rng = ScriptedRandom(script)
        result = run(rng)
        chance = Fraction(1)
        for width in rng.widths:
            chance /= width
        chances[result] += chance
        # Move to the next script, like an odometer with mixed digit sizes.
        script = rng.draws
        while script and script[-1] == rng.widths[len(script) - 1] - 1:
            script.pop()
        if not script:
            return dict(chances)
        script[-1] += 1


def brute_uniform(symbols):
    """Store everything and count. This is what the constraints forbid."""
    return {s: Fraction(c, len(symbols)) for s, c in Counter(symbols).items()}


def brute_weighted(pairs):
    total = sum(weight for _, weight in pairs)
    chances = Counter()
    for symbol, weight in pairs:
        chances[symbol] += Fraction(weight, total)
    return dict(chances)


def brute_groups(symbols, group_size):
    groups = list(combinations(symbols, min(group_size, len(symbols))))
    chances = Counter()
    for group in groups:
        chances[tuple(sorted(group))] += Fraction(1, len(groups))
    return dict(chances)


def fill(sampler, symbols):
    for symbol in symbols:
        sampler.add(symbol)
    return sampler


def fill_weighted(sampler, pairs):
    for symbol, weight in pairs:
        sampler.add(symbol, weight)
    return sampler


class Token:
    """An object that can be watched with a weak reference."""


class SymbolSamplerTests(unittest.TestCase):
    def test_example_1_every_prefix(self):
        for prefix in ("A", "AB", "ABC"):
            with self.subTest(prefix=prefix):
                got = exact_chances(lambda rng: fill(SymbolSampler(rng), prefix).current())
                self.assertEqual(got, {s: Fraction(1, len(prefix)) for s in prefix})

    def test_example_2_repeated_symbol(self):
        got = exact_chances(lambda rng: fill(SymbolSampler(rng), "ABA").current())
        self.assertEqual(got, {"A": Fraction(2, 3), "B": Fraction(1, 3)})

    def test_empty_sampler(self):
        sampler = SymbolSampler(random.Random(1))
        self.assertEqual(sampler.seen, 0)
        with self.assertRaises(ValueError):
            sampler.current()
        sampler.add("A")
        self.assertEqual(sampler.current(), "A")

    def test_seen_counts_arrivals(self):
        sampler = SymbolSampler(random.Random(1))
        for count in range(1, 6):
            sampler.add("A")
            self.assertEqual(sampler.seen, count)

    def test_current_is_stable_without_new_arrivals(self):
        sampler = fill(SymbolSampler(random.Random(2)), range(50))
        self.assertEqual({sampler.current() for _ in range(50)}, {sampler.current()})

    def test_asking_between_arrivals_keeps_the_chances(self):
        def run(rng):
            sampler = SymbolSampler(rng)
            for symbol in "ABCD":
                sampler.add(symbol)
                sampler.current()
            return sampler.current()

        self.assertEqual(exact_chances(run), brute_uniform("ABCD"))

    def test_none_and_empty_string_are_symbols(self):
        for symbol in (None, "", 0):
            with self.subTest(symbol=symbol):
                sampler = SymbolSampler(random.Random(3))
                sampler.add(symbol)
                self.assertEqual(sampler.current(), symbol)
        got = exact_chances(lambda rng: fill(SymbolSampler(rng), [None, "", "A"]).current())
        self.assertEqual(got, brute_uniform([None, "", "A"]))

    def test_old_arrivals_are_not_stored(self):
        sampler = SymbolSampler(random.Random(4))
        watchers = []
        for _ in range(500):
            token = Token()
            watchers.append(weakref.ref(token))
            sampler.add(token)
        del token
        gc.collect()
        self.assertEqual(sum(ref() is not None for ref in watchers), 1)

    def test_default_randomness(self):
        self.assertIn(fill(SymbolSampler(), "ABC").current(), "ABC")
        # 40 samplers over 1000 symbols agree by luck with chance 1000 ** -39.
        answers = {fill(SymbolSampler(), range(1000)).current() for _ in range(40)}
        self.assertGreater(len(answers), 1)


class RandomSymbolTests(unittest.TestCase):
    def test_example_3(self):
        self.assertEqual(random_symbol(["XYZ"]), "XYZ")
        with self.assertRaises(ValueError):
            random_symbol([])
        with self.assertRaises(ValueError):
            random_symbol(iter(()))

    def test_reads_a_generator_once_to_the_end(self):
        def run(rng):
            source = (symbol for symbol in "ABCDE")
            answer = random_symbol(source, rng)
            self.assertEqual(list(source), [])
            return answer

        self.assertEqual(exact_chances(run), brute_uniform("ABCDE"))

    def test_same_seed_gives_same_answer(self):
        first = random_symbol(range(1000), random.Random(7))
        self.assertEqual(first, random_symbol(range(1000), random.Random(7)))

    def test_random_streams_match_brute_force(self):
        source = random.Random(48)
        for _ in range(60):
            symbols = [source.choice("ABCD") for _ in range(source.randint(1, 6))]
            with self.subTest(symbols=symbols):
                got = exact_chances(lambda rng: random_symbol(symbols, rng))
                self.assertEqual(got, brute_uniform(symbols))

    def test_long_stream_frequencies(self):
        rng = random.Random(2026)
        runs, size = 12000, 30
        counts = Counter(random_symbol(range(size), rng) for _ in range(runs))
        expected = runs / size
        chi_square = sum((counts[i] - expected) ** 2 / expected for i in range(size))
        # With 29 degrees of freedom, a correct sampler exceeds 70 with chance
        # below 1 in 10000. The seed is fixed, so the result never changes.
        self.assertLess(chi_square, 70)


class SymbolGroupSamplerTests(unittest.TestCase):
    @staticmethod
    def chances(symbols, group_size):
        return exact_chances(
            lambda rng: tuple(sorted(fill(SymbolGroupSampler(group_size, rng), symbols).current()))
        )

    def test_example_pairs_from_four(self):
        got = self.chances("ABCD", 2)
        self.assertEqual(got, {pair: Fraction(1, 6) for pair in combinations("ABCD", 2)})

    def test_fewer_equal_and_one_more_than_group_size(self):
        for symbols in ("", "A", "AB", "ABC", "ABCD"):
            with self.subTest(symbols=symbols):
                self.assertEqual(self.chances(symbols, 3), brute_groups(symbols, 3))

    def test_random_streams_match_brute_force(self):
        source = random.Random(49)
        for _ in range(40):
            symbols = [source.choice("ABCDE") for _ in range(source.randint(0, 6))]
            size = source.randint(1, 4)
            with self.subTest(symbols=symbols, size=size):
                self.assertEqual(self.chances(symbols, size), brute_groups(symbols, size))

    def test_group_of_one_matches_the_single_sampler(self):
        got = self.chances("ABAC", 1)
        self.assertEqual(got, {(s,): c for s, c in brute_uniform("ABAC").items()})

    def test_returned_list_is_a_copy(self):
        sampler = fill(SymbolGroupSampler(3, random.Random(5)), "AB")
        sampler.current().append("Z")
        self.assertEqual(sorted(sampler.current()), ["A", "B"])
        self.assertEqual(sampler.seen, 2)

    def test_bad_group_size(self):
        for size in (0, -1, True, 2.0, "2", None):
            with self.subTest(size=size), self.assertRaises(ValueError):
                SymbolGroupSampler(size)

    def test_old_arrivals_are_not_stored(self):
        sampler = SymbolGroupSampler(5, random.Random(6))
        watchers = []
        for _ in range(300):
            token = Token()
            watchers.append(weakref.ref(token))
            sampler.add(token)
        del token
        gc.collect()
        self.assertEqual(sum(ref() is not None for ref in watchers), 5)


class WeightedSymbolSamplerTests(unittest.TestCase):
    @staticmethod
    def chances(pairs):
        return exact_chances(lambda rng: fill_weighted(WeightedSymbolSampler(rng), pairs).current())

    def test_example(self):
        got = self.chances([("A", 2), ("B", 1), ("C", 3)])
        self.assertEqual(got, {"A": Fraction(2, 6), "B": Fraction(1, 6), "C": Fraction(3, 6)})

    def test_random_streams_match_brute_force(self):
        source = random.Random(50)
        for _ in range(40):
            pairs = [(source.choice("ABC"), source.randint(1, 4)) for _ in range(source.randint(1, 4))]
            with self.subTest(pairs=pairs):
                self.assertEqual(self.chances(pairs), brute_weighted(pairs))

    def test_empty_and_bad_weights(self):
        sampler = WeightedSymbolSampler(random.Random(8))
        with self.assertRaises(ValueError):
            sampler.current()
        for weight in (0, -1, True, 1.5, "1", None):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                sampler.add("BAD", weight)
        self.assertEqual(sampler.total_weight, 0)
        with self.assertRaises(ValueError):
            sampler.current()
        sampler.add("A", 5)
        with self.assertRaises(ValueError):
            sampler.add("BAD", -3)
        self.assertEqual((sampler.current(), sampler.total_weight), ("A", 5))

    def test_none_is_a_symbol(self):
        got = self.chances([(None, 3), ("A", 1)])
        self.assertEqual(got, {None: Fraction(3, 4), "A": Fraction(1, 4)})

    def test_huge_weights_stay_exact(self):
        big = 10**30
        # The last draw decides. Both edges of the split are checked.
        def last_draw(value):
            sampler = WeightedSymbolSampler(ScriptedRandom([0, value]))
            fill_weighted(sampler, [("A", big), ("B", 1)])
            self.assertEqual(sampler.total_weight, big + 1)
            return sampler.current()

        answers = [last_draw(value) for value in (0, 1, big - 1, big)]
        # B owns exactly one of the big + 1 draws, at one end of the range.
        self.assertEqual(answers.count("B"), 1)


class MergeSamplersTests(unittest.TestCase):
    def test_exact_chances_for_all_small_sizes(self):
        symbols = "ABCDEF"
        for left_size in range(4):
            for right_size in range(4):
                if left_size + right_size == 0:
                    continue
                part = symbols[: left_size + right_size]

                def run(rng):
                    left = fill(SymbolSampler(rng), part[:left_size])
                    right = fill(SymbolSampler(rng), part[left_size:])
                    merged = merge_samplers(left, right, rng)
                    self.assertEqual(merged.seen, len(part))
                    return merged.current()

                with self.subTest(left=left_size, right=right_size):
                    self.assertEqual(exact_chances(run), brute_uniform(part))

    def test_merged_sampler_accepts_more_arrivals(self):
        def run(rng):
            left = fill(SymbolSampler(rng), "AB")
            right = fill(SymbolSampler(rng), "C")
            return fill(merge_samplers(left, right, rng), "DE").current()

        self.assertEqual(exact_chances(run), brute_uniform("ABCDE"))

    def test_merge_of_merges(self):
        # Merged counts must be right, or a second merge gives wrong chances.
        def run(rng):
            parts = [fill(SymbolSampler(rng), part) for part in ("AB", "C", "DE")]
            inner = merge_samplers(parts[0], parts[1], rng)
            return merge_samplers(inner, parts[2], rng).current()

        self.assertEqual(exact_chances(run), brute_uniform("ABCDE"))

    def test_none_survives_a_merge(self):
        def run(rng):
            left = fill(SymbolSampler(rng), [None])
            return merge_samplers(left, fill(SymbolSampler(rng), "AB"), rng).current()

        self.assertEqual(exact_chances(run), brute_uniform([None, "A", "B"]))

    def test_two_empty_samplers(self):
        merged = merge_samplers(SymbolSampler(), SymbolSampler())
        self.assertEqual(merged.seen, 0)
        with self.assertRaises(ValueError):
            merged.current()
        merged.add("A")
        self.assertEqual(merged.current(), "A")

    def test_inputs_stay_unchanged(self):
        left = fill(SymbolSampler(random.Random(1)), "AB")
        right = fill(SymbolSampler(random.Random(2)), "CDE")
        before = (left.current(), left.seen, right.current(), right.seen)
        merged = merge_samplers(left, right, random.Random(3))
        fill(merged, "XYZ" * 20)
        self.assertEqual(before, (left.current(), left.seen, right.current(), right.seen))


class AdversarialTests(unittest.TestCase):
    def test_very_unequal_merge(self):
        def run(rng):
            left = fill(SymbolSampler(rng), "ABCDE")
            right = fill(SymbolSampler(rng), "F")
            return merge_samplers(right, left, rng).current()

        self.assertEqual(exact_chances(run), brute_uniform("ABCDEF"))

    def test_unhashable_symbols_are_accepted(self):
        symbol = ["not", "hashable"]
        single = fill(SymbolSampler(random.Random(1)), [symbol])
        self.assertIs(single.current(), symbol)
        self.assertIs(fill(SymbolGroupSampler(2, random.Random(1)), [symbol]).current()[0], symbol)
        self.assertIs(fill_weighted(WeightedSymbolSampler(), [(symbol, 3)]).current(), symbol)
        merged = merge_samplers(single, SymbolSampler(), random.Random(2))
        self.assertIs(merged.current(), symbol)

    def test_digit_strings_are_not_weights_or_sizes(self):
        for digit in ("\u0661", "\uff11"):
            with self.subTest(digit=ascii(digit)):
                with self.assertRaises(ValueError):
                    SymbolGroupSampler(digit)
                with self.assertRaises(ValueError):
                    WeightedSymbolSampler().add("A", digit)


if __name__ == "__main__":
    unittest.main()
