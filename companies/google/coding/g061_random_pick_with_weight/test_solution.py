"""Tests for g061: Random Pick with Weight."""

import random
import unittest
from collections import Counter

from solution import (
    AliasPicker,
    DynamicWeightedPicker,
    FloatWeightedPicker,
    WeightedPicker,
    ZeroBasedPicker,
    sample_without_replacement,
    solve_locate,
    stream_weighted_sample,
)


def brute_locate(w, target):
    """Linear scan: first index whose running sum reaches target."""
    run = 0
    for i, x in enumerate(w):
        run += x
        if run >= target:
            return i
    raise ValueError


def brute_expand(w):
    """Every target 1..total mapped to its owner index."""
    out = []
    for i, x in enumerate(w):
        out.extend([i] * x)
    return out


class TestExamples(unittest.TestCase):
    def test_locate_example(self):
        self.assertEqual(solve_locate({"w": [1, 3], "targets": [1, 2, 3, 4]}), [0, 1, 1, 1])

    def test_frequency_example(self):
        p = WeightedPicker([1, 3], random.Random(7))
        n = 40000
        c = Counter(p.pickIndex() for _ in range(n))
        self.assertAlmostEqual(c[1] / n, 0.75, delta=0.01)


class TestEdgeCases(unittest.TestCase):
    def test_empty_raises(self):
        for cls in (WeightedPicker, ZeroBasedPicker, AliasPicker, DynamicWeightedPicker):
            with self.assertRaises(ValueError):
                cls([])

    def test_nonpositive_raises(self):
        with self.assertRaises(ValueError):
            WeightedPicker([1, 0, 2])

    def test_single(self):
        p = WeightedPicker([5], random.Random(1))
        self.assertEqual({p.pick_index() for _ in range(50)}, {0})
        self.assertEqual(AliasPicker([5]).pick_index(), 0)

    def test_ties(self):
        p = WeightedPicker([2, 2, 2])
        self.assertEqual([p.locate(t) for t in range(1, 7)], [0, 0, 1, 1, 2, 2])

    def test_boundaries_and_range(self):
        p = WeightedPicker([3, 1, 4])
        self.assertEqual(p.locate(1), 0)
        self.assertEqual(p.locate(3), 0)
        self.assertEqual(p.locate(4), 1)
        self.assertEqual(p.locate(8), 2)
        for bad in (0, 9):
            with self.assertRaises(ValueError):
                p.locate(bad)

    def test_large_values(self):
        w = [100000] * 10000
        p = WeightedPicker(w)
        self.assertEqual(p.total, 10 ** 9)
        self.assertEqual(p.locate(10 ** 9), 9999)
        self.assertEqual(p.locate(100001), 1)

    def test_zero_based_conventions_agree(self):
        w = [1, 3, 2]
        one, zero = WeightedPicker(w), ZeroBasedPicker(w)
        for t in range(sum(w)):
            self.assertEqual(zero.locate(t), one.locate(t + 1))
        with self.assertRaises(ValueError):
            zero.locate(sum(w))


class TestRandomized(unittest.TestCase):
    def test_locate_matches_brute(self):
        rng = random.Random(2026)
        for _ in range(200):
            w = [rng.randint(1, 20) for _ in range(rng.randint(1, 30))]
            exp = brute_expand(w)
            p, z, d = WeightedPicker(w), ZeroBasedPicker(w), DynamicWeightedPicker(w)
            for t in range(1, sum(w) + 1):
                self.assertEqual(p.locate(t), exp[t - 1])
                self.assertEqual(z.locate(t - 1), exp[t - 1])
                self.assertEqual(d.locate(t), exp[t - 1])

    def test_dynamic_updates_match_brute(self):
        rng = random.Random(11)
        for _ in range(50):
            w = [rng.randint(1, 50) for _ in range(rng.randint(1, 40))]
            d = DynamicWeightedPicker(w)
            for _ in range(30):
                i = rng.randrange(len(w))
                w[i] = rng.randint(1, 50)
                d.update(i, w[i])
                t = rng.randint(1, sum(w))
                self.assertEqual(d.total, sum(w))
                self.assertEqual(d.locate(t), brute_locate(w, t))

    def test_alias_exact_probabilities(self):
        rng = random.Random(5)
        for _ in range(100):
            w = [rng.randint(1, 100) for _ in range(rng.randint(1, 25))]
            got = AliasPicker(w).probabilities()
            tot = sum(w)
            for g, x in zip(got, w):
                self.assertAlmostEqual(g, x / tot, places=9)

    def test_samplers_empirical(self):
        w = [1, 2, 3, 4]
        tot = sum(w)
        n = 40000
        for picker in (
            WeightedPicker(w, random.Random(1)),
            ZeroBasedPicker(w, random.Random(2)),
            AliasPicker(w, random.Random(3)),
            DynamicWeightedPicker(w, random.Random(4)),
            FloatWeightedPicker([0.1, 0.2, 0.3, 0.4], random.Random(5)),
        ):
            c = Counter(picker.pick_index() for _ in range(n))
            for i, x in enumerate(w):
                self.assertAlmostEqual(c[i] / n, x / tot, delta=0.015)

    def test_float_clamp(self):
        p = FloatWeightedPicker([0.5, 0.5])
        self.assertEqual(p.locate(p.total), 1)
        self.assertEqual(p.locate(0.0), 0)


class TestFollowUps(unittest.TestCase):
    def test_without_replacement_distinct(self):
        rng = random.Random(9)
        out = sample_without_replacement([5, 1, 1, 1], 3, rng)
        self.assertEqual(len(set(out)), 3)
        self.assertEqual(sample_without_replacement([1, 2], 0, rng), [])
        self.assertEqual(sorted(sample_without_replacement([1, 2], 2, rng)), [0, 1])
        with self.assertRaises(ValueError):
            sample_without_replacement([1], 2, rng)

    def test_without_replacement_first_pick_rate(self):
        # With k=1 the method reduces to an ordinary weighted pick.
        rng = random.Random(13)
        n = 20000
        c = Counter(sample_without_replacement([1, 3], 1, rng)[0] for _ in range(n))
        self.assertAlmostEqual(c[1] / n, 0.75, delta=0.015)

    def test_stream_sample(self):
        rng = random.Random(17)
        self.assertIsNone(stream_weighted_sample([], rng))
        n = 20000
        c = Counter(stream_weighted_sample([(0, 1.0), (1, 3.0)], rng) for _ in range(n))
        self.assertAlmostEqual(c[1] / n, 0.75, delta=0.015)


class TestAdversarial(unittest.TestCase):
    def test_mixed_convention_skews_ends(self):
        # A [0, total) draw paired with a >= search gives index 0 one extra slot
        # and the last index one fewer. The correct pickers must not do that.
        import bisect, itertools
        w = [2, 3, 5]
        prefix = list(itertools.accumulate(w))
        wrong = Counter(bisect.bisect_left(prefix, t) for t in range(sum(w)))
        self.assertEqual(wrong, Counter({0: 3, 1: 3, 2: 4}))
        one, zero = WeightedPicker(w), ZeroBasedPicker(w)
        self.assertEqual(Counter(one.locate(t) for t in range(1, 11)), Counter({0: 2, 1: 3, 2: 5}))
        self.assertEqual(Counter(zero.locate(t) for t in range(10)), Counter({0: 2, 1: 3, 2: 5}))

    def test_fenwick_power_of_two_sizes(self):
        for n in (1, 2, 4, 8, 16, 1024):
            w = [(i % 7) + 1 for i in range(n)]
            d = DynamicWeightedPicker(w)
            exp = brute_expand(w)
            for t in (1, sum(w), sum(w) // 2 + 1):
                self.assertEqual(d.locate(t), exp[t - 1])

    def test_alias_large_skewed_weights(self):
        w = [100000] + [1] * 9999
        got = AliasPicker(w).probabilities()
        tot = sum(w)
        self.assertAlmostEqual(got[0], 100000 / tot, places=12)
        self.assertAlmostEqual(got[-1], 1 / tot, places=12)
        self.assertAlmostEqual(sum(got), 1.0, places=9)

    def test_dynamic_update_to_extremes(self):
        d = DynamicWeightedPicker([1, 1, 1])
        d.update(2, 100000)
        self.assertEqual(d.locate(3), 2)
        self.assertEqual(d.locate(2), 1)
        with self.assertRaises(ValueError):
            d.update(0, 0)

if __name__ == "__main__":
    unittest.main()
