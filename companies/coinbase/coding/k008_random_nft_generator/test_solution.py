import copy
import itertools
import math
import random
import time
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    NFTMinter,
    count_unique,
    generate_nfts,
    generate_unique_nfts,
    generate_unique_quota_nfts,
    generate_unique_weighted_nfts,
    list_all_nfts,
    split_count,
)

SMALL = {"background": ["gold", "blue"], "hat": ["cap", "crown", "none"]}
SPLIT = {"background": {"gold": 60, "blue": 40}}


def key(nft):
    return tuple(nft.items())


def brute_all(attributes):
    """Every NFT as a tuple of (name, value) pairs, in listed order."""
    names = list(attributes)
    return [tuple(zip(names, combo))
            for combo in itertools.product(*attributes.values())]


def brute_weight(nft_key, weights):
    product = 1
    for name, value in nft_key:
        product *= weights.get(name, {}).get(value, 1)
    return product


def brute_sequences(attributes, weights, count):
    """Exact probability of each ordered result, by direct enumeration."""
    everything = brute_all(attributes)
    result = {}
    for sequence in itertools.permutations(everything, count):
        chance = Fraction(1)
        left = sum(brute_weight(k, weights) for k in everything)
        for k in sequence:
            weight = brute_weight(k, weights)
            chance *= Fraction(weight, left)
            left -= weight
        result[sequence] = chance
    return result


class Base(unittest.TestCase):
    def assert_frequencies(self, counts, expected):
        """Each frequency must lie within 5.5 standard errors of its chance."""
        trials = sum(counts.values())
        self.assertLessEqual(set(counts), set(expected))
        for outcome, chance in expected.items():
            p = float(chance)
            slack = 5.5 * math.sqrt(p * (1 - p) / trials) + 1e-12
            self.assertAlmostEqual(counts[outcome] / trials, p, delta=slack,
                                   msg=str(outcome))


class TestCountAndList(Base):
    def test_example(self):
        self.assertEqual(count_unique(SMALL), 6)
        self.assertEqual(list_all_nfts(SMALL), [
            {"background": "gold", "hat": "cap"},
            {"background": "gold", "hat": "crown"},
            {"background": "gold", "hat": "none"},
            {"background": "blue", "hat": "cap"},
            {"background": "blue", "hat": "crown"},
            {"background": "blue", "hat": "none"},
        ])

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(100):
            attributes = {f"a{i}": [f"v{j}" for j in range(rng.randint(1, 4))]
                          for i in range(rng.randint(1, 4))}
            want = brute_all(attributes)
            self.assertEqual([key(n) for n in list_all_nfts(attributes)], want)
            self.assertEqual(count_unique(attributes), len(want))

    def test_many_single_value_attributes(self):
        attributes = {f"a{i}": ["only"] for i in range(3000)}
        self.assertEqual(count_unique(attributes), 1)
        self.assertEqual(len(list_all_nfts(attributes)[0]), 3000)
        rng = random.Random(0)
        self.assertEqual(len(generate_unique_nfts(attributes, 1, rng)[0]), 3000)
        self.assertEqual(len(NFTMinter(attributes, rng).mint()), 3000)


class TestValidation(Base):
    def callers(self):
        rng = random.Random(0)
        return [
            lambda a, c: generate_nfts(a, c, rng),
            lambda a, c: generate_unique_nfts(a, c, rng),
            lambda a, c: generate_unique_weighted_nfts(a, {}, c, rng),
        ]

    def test_bad_attributes(self):
        for bad in ({}, {"hat": []}, {"hat": ["cap", "cap"]},
                    {"background": ["gold"], "hat": []}):
            for call in self.callers():
                with self.assertRaises(ValueError):
                    call(bad, 0)
            for call in (count_unique, list_all_nfts):
                with self.assertRaises(ValueError):
                    call(bad)
            with self.assertRaises(ValueError):
                NFTMinter(bad, random.Random(0))
            with self.assertRaises(ValueError):
                generate_unique_quota_nfts(bad, "hat", {"cap": 1}, 0,
                                           random.Random(0))

    def test_bad_count(self):
        for bad in (-1, 1.5, True):
            for call in self.callers():
                with self.assertRaises(ValueError):
                    call(SMALL, bad)
            with self.assertRaises(ValueError):
                split_count(bad, [1])
            with self.assertRaises(ValueError):
                generate_unique_quota_nfts(SMALL, "background",
                                           SPLIT["background"], bad,
                                           random.Random(0))

    def test_bad_weights(self):
        rng = random.Random(0)
        for bad in ({"shoes": {"red": 1}},
                    {"background": {"gold": 60}},
                    {"background": {"gold": 60, "blue": 40, "red": 1}},
                    {"background": {"gold": 60, "blue": 0}},
                    {"background": {"gold": 60, "blue": -40}},
                    {"background": {"gold": 0.6, "blue": 0.4}},
                    {"background": {"gold": True, "blue": 1}}):
            with self.assertRaises(ValueError):
                generate_nfts(SMALL, 1, rng, bad)
            with self.assertRaises(ValueError):
                generate_unique_weighted_nfts(SMALL, bad, 1, rng)
            with self.assertRaises(ValueError):
                NFTMinter(SMALL, rng, bad)
            name, shares = next(iter(bad.items()))
            with self.assertRaises(ValueError):
                generate_unique_quota_nfts(SMALL, name, shares, 1, rng)

    def test_inputs_are_not_changed(self):
        attributes, weights = copy.deepcopy(SMALL), copy.deepcopy(SPLIT)
        rng = random.Random(0)
        generate_nfts(attributes, 3, rng, weights)
        generate_unique_nfts(attributes, 3, rng)
        generate_unique_weighted_nfts(attributes, weights, 6, rng)
        generate_unique_quota_nfts(attributes, "background",
                                   weights["background"], 5, rng)
        self.assertEqual(attributes, SMALL)
        self.assertEqual(weights, SPLIT)


class TestRepeatsAllowed(Base):
    def test_more_than_the_number_of_different_nfts(self):
        got = generate_nfts(SMALL, 50, random.Random(2))
        self.assertEqual(len(got), 50)
        self.assertLessEqual({key(n) for n in got}, set(brute_all(SMALL)))
        self.assertEqual(generate_nfts(SMALL, 0, random.Random(2)), [])

    def test_equal_and_weighted_chances(self):
        for weights in ({}, SPLIT):
            got = generate_nfts(SMALL, 20000, random.Random(3), weights)
            expected = {k[0]: p for k, p in
                        brute_sequences(SMALL, weights, 1).items()}
            self.assert_frequencies(Counter(map(key, got)), expected)


class TestUnique(Base):
    def test_every_count_gives_valid_distinct_nfts(self):
        rng = random.Random(4)
        for _ in range(60):
            attributes = {f"a{i}": [f"v{j}" for j in range(rng.randint(1, 4))]
                          for i in range(rng.randint(1, 3))}
            want = set(brute_all(attributes))
            for count in range(len(want) + 1):
                got = [key(n) for n in generate_unique_nfts(attributes, count, rng)]
                self.assertEqual(len(got), count)
                self.assertEqual(len(set(got)), count)
                self.assertLessEqual(set(got), want)
            with self.assertRaises(ValueError):
                generate_unique_nfts(attributes, len(want) + 1, rng)

    def test_every_ordered_result_is_equally_likely(self):
        attributes = {"a": ["x", "y"], "b": ["p", "q"]}
        for count in (1, 2, 4):
            rng = random.Random(5)
            counts = Counter(
                tuple(key(n) for n in generate_unique_nfts(attributes, count, rng))
                for _ in range(12000))
            self.assert_frequencies(counts, brute_sequences(attributes, {}, count))

    def test_same_seed_same_result(self):
        first = generate_unique_nfts(SMALL, 4, random.Random(9))
        self.assertEqual(first, generate_unique_nfts(SMALL, 4, random.Random(9)))

    def test_huge_collection(self):
        attributes = {f"a{i}": [str(j) for j in range(10)] for i in range(40)}
        self.assertEqual(count_unique(attributes), 10 ** 40)
        start = time.perf_counter()
        got = generate_unique_nfts(attributes, 2000, random.Random(6))
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(len({key(n) for n in got}), 2000)
        for name in attributes:
            self.assertEqual({n[name] for n in got}, set(attributes[name]))


class TestWeightedUnique(Base):
    def test_first_two_picks_match_exact_chances(self):
        expected = brute_sequences(SMALL, SPLIT, 2)
        cap = (("background", "gold"), ("hat", "cap"))
        self.assertEqual(sum(p for s, p in expected.items() if s[0] == cap),
                         Fraction(1, 5))
        # After gold/cap is gone, gold has half of the weight that is left.
        self.assertEqual(sum(p for s, p in expected.items()
                             if s[0] == cap and s[1][0][1] == "gold"),
                         Fraction(1, 10))
        rng = random.Random(7)
        counts = Counter(
            tuple(key(n) for n in
                  generate_unique_weighted_nfts(SMALL, SPLIT, 2, rng))
            for _ in range(30000))
        self.assert_frequencies(counts, expected)

    def test_two_weighted_attributes(self):
        attributes = {"a": ["x", "y"], "b": ["p", "q"]}
        weights = {"a": {"x": 5, "y": 1}, "b": {"p": 1, "q": 3}}
        rng = random.Random(8)
        counts = Counter(
            tuple(key(n) for n in
                  generate_unique_weighted_nfts(attributes, weights, 3, rng))
            for _ in range(30000))
        self.assert_frequencies(counts, brute_sequences(attributes, weights, 3))

    def test_every_count_gives_valid_distinct_nfts(self):
        rng = random.Random(10)
        for _ in range(60):
            attributes = {f"a{i}": [f"v{j}" for j in range(rng.randint(1, 4))]
                          for i in range(rng.randint(1, 3))}
            weights = {n: {v: rng.randint(1, 50) for v in values}
                       for n, values in attributes.items() if rng.random() < 0.7}
            want = set(brute_all(attributes))
            for count in range(len(want) + 1):
                got = {key(n) for n in generate_unique_weighted_nfts(
                    attributes, weights, count, rng)}
                self.assertEqual(len(got), count)
                self.assertLessEqual(got, want)
            with self.assertRaises(ValueError):
                generate_unique_weighted_nfts(attributes, weights,
                                              len(want) + 1, rng)

    def test_taking_everything_ignores_the_weights(self):
        got = generate_unique_weighted_nfts(SMALL, SPLIT, 6, random.Random(0))
        self.assertEqual(Counter(n["background"] for n in got),
                         {"gold": 3, "blue": 3})

    def test_very_uneven_weights_still_finish(self):
        attributes = {"a": ["x", "y"], "b": [str(i) for i in range(20)],
                      "c": [str(i) for i in range(20)]}
        weights = {"a": {"x": 10 ** 15, "y": 1}}
        start = time.perf_counter()
        got = generate_unique_weighted_nfts(attributes, weights, 800,
                                            random.Random(11))
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(len({key(n) for n in got}), 800)

    def test_huge_collection(self):
        attributes = {f"a{i}": [str(j) for j in range(10)] for i in range(40)}
        weights = {"a0": {str(j): j + 1 for j in range(10)}}
        got = generate_unique_weighted_nfts(attributes, weights, 500,
                                            random.Random(12))
        self.assertEqual(len({key(n) for n in got}), 500)


class TestMinter(Base):
    def test_never_repeats_and_then_sells_out(self):
        minter = NFTMinter(SMALL, random.Random(13), SPLIT)
        seen = set()
        for left in range(6, 0, -1):
            self.assertEqual(minter.remaining(), left)
            seen.add(key(minter.mint()))
        self.assertEqual(seen, set(brute_all(SMALL)))
        self.assertEqual(minter.remaining(), 0)
        with self.assertRaises(LookupError):
            minter.mint()

    def test_changing_a_returned_nft_does_no_harm(self):
        minter = NFTMinter({"a": ["x", "y"]}, random.Random(14))
        first = minter.mint()
        old = first["a"]
        first["a"] = "changed"
        self.assertEqual({old, minter.mint()["a"]}, {"x", "y"})


class TestQuota(Base):
    def test_split_count(self):
        self.assertEqual(split_count(5, [60, 40]), [3, 2])
        self.assertEqual(split_count(10, [60, 40]), [6, 4])
        self.assertEqual(split_count(4, [60, 40]), [2, 2])
        self.assertEqual(split_count(1, [60, 40]), [1, 0])
        self.assertEqual(split_count(0, [60, 40]), [0, 0])
        self.assertEqual(split_count(1, [1, 1]), [1, 0])       # tie
        self.assertEqual(split_count(5, [1, 1, 1]), [2, 2, 1])  # tie
        for bad in ([], [0, 1], [-1, 2], [0.5, 0.5]):
            with self.assertRaises(ValueError):
                split_count(3, bad)

    def test_split_count_random(self):
        rng = random.Random(15)
        for _ in range(500):
            shares = [rng.randint(1, 9) for _ in range(rng.randint(1, 5))]
            count = rng.randint(0, 40)
            parts = split_count(count, shares)
            self.assertEqual(sum(parts), count)
            for part, share in zip(parts, shares):
                self.assertLess(abs(part - Fraction(count * share, sum(shares))), 1)

    def test_exact_split_and_distinct(self):
        rng = random.Random(16)
        for _ in range(50):
            got = generate_unique_quota_nfts(SMALL, "background",
                                             SPLIT["background"], 5, rng)
            self.assertEqual(Counter(n["background"] for n in got),
                             {"gold": 3, "blue": 2})
            self.assertEqual(len({key(n) for n in got}), 5)
            self.assertLessEqual({key(n) for n in got}, set(brute_all(SMALL)))
            self.assertEqual([list(n) for n in got], [["background", "hat"]] * 5)

    def test_a_value_runs_out(self):
        # Six NFTs exist, but a 4 and 2 split needs four gold ones.
        with self.assertRaises(ValueError):
            generate_unique_quota_nfts(SMALL, "background",
                                       SPLIT["background"], 6, random.Random(0))

    def test_every_ordered_result_is_equally_likely(self):
        attributes = {"a": ["x", "y"], "b": ["p", "q", "r"]}
        shares = {"x": 2, "y": 1}
        valid = [s for s in itertools.permutations(brute_all(attributes), 3)
                 if sum(k[0][1] == "x" for k in s) == 2]
        rng = random.Random(17)
        counts = Counter(
            tuple(key(n) for n in
                  generate_unique_quota_nfts(attributes, "a", shares, 3, rng))
            for _ in range(20000))
        self.assert_frequencies(counts, {s: Fraction(1, len(valid)) for s in valid})


class TestAdversarial(Base):
    def test_draws_beyond_the_library_range_and_near_full(self):
        # 2 ** 70 is larger than sys.maxsize, so random.sample would fail here.
        attributes = {f"a{i}": ["x", "y"] for i in range(70)}
        got = generate_unique_nfts(attributes, 3, random.Random(1))
        self.assertEqual(len({key(n) for n in got}), 3)
        # A draw of five out of six leaves out each NFT equally often.
        rng = random.Random(18)
        everything = set(brute_all(SMALL))
        left_out = Counter()
        for _ in range(6000):
            (missing,) = everything - {key(n) for n in generate_unique_nfts(SMALL, 5, rng)}
            left_out[missing] += 1
        self.assert_frequencies(left_out, {k: Fraction(1, 6) for k in everything})

    def test_same_value_under_two_attributes_and_odd_text(self):
        attributes = {"hat": ["none", ""], "\u0661": ["none", "\uff11", "1"]}
        got = generate_unique_weighted_nfts(attributes, {"hat": {"": 3, "none": 1}}, 6,
                                            random.Random(2))
        self.assertEqual({key(n) for n in got}, set(brute_all(attributes)))
        self.assertEqual([key(n) for n in list_all_nfts(attributes)], brute_all(attributes))

    def test_listed_nfts_are_separate_objects(self):
        got = list_all_nfts(SMALL)
        got[0]["hat"] = "changed"
        self.assertEqual([key(n) for n in got[1:]], brute_all(SMALL)[1:])

    def test_quota_where_a_value_gets_nothing(self):
        got = generate_unique_quota_nfts(SMALL, "background", {"gold": 1000, "blue": 1}, 3,
                                         random.Random(3))
        self.assertEqual({n["background"] for n in got}, {"gold"})
        self.assertEqual(generate_unique_quota_nfts(
            SMALL, "background", SPLIT["background"], 0, random.Random(3)), [])


if __name__ == "__main__":
    unittest.main()
