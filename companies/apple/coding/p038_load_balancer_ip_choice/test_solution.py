"""Tests for p038. They import only the public names of solution."""

import random
import unittest
from collections import Counter

from solution import (
    CountryPicker,
    QuickPicker,
    RatioPicker,
    UpdatablePicker,
    WeightedPicker,
    pick_from_fraction,
    pick_random,
    pick_weighted,
)

IPS = ["10.0.0.1", "10.0.0.2", "10.0.0.3"]


def expanded_shares(names, weights):
    """Brute force: repeat each name weight times, then count exact shares."""
    pool = []
    for name, weight in zip(names, weights):
        pool.extend([name] * weight)
    return {name: count / len(pool) for name, count in Counter(pool).items()}


class PickerTestCase(unittest.TestCase):
    def assert_shares(self, pick, expected, draws=20_000):
        """Compare observed shares with expected ones, within 5.5 std errors."""
        counts = Counter(pick() for _ in range(draws))
        self.assertLessEqual(set(counts), {k for k, p in expected.items() if p > 0})
        for name, share in expected.items():
            allowed = 5.5 * (share * (1 - share) / draws) ** 0.5
            self.assertLessEqual(
                abs(counts[name] / draws - share), allowed + 1e-12, (name, expected)
            )


class UniformTests(PickerTestCase):
    def test_source_example_each_one_third(self):
        rng = random.Random(1)
        self.assert_shares(lambda: pick_random(IPS, rng), {ip: 1 / 3 for ip in IPS})

    def test_single_ip(self):
        self.assertEqual(pick_random(["a"]), "a")

    def test_duplicates_count_per_position(self):
        rng = random.Random(2)
        self.assert_shares(
            lambda: pick_random(["a", "b", "a", "a"], rng), {"a": 0.75, "b": 0.25}
        )

    def test_empty(self):
        with self.assertRaises(ValueError):
            pick_random([])

    def test_fraction_boundaries(self):
        ips = ["a", "b", "c", "d"]
        cases = [(0.0, "a"), (0.2499, "a"), (0.25, "b"), (0.5, "c"),
                 (0.7499, "c"), (0.75, "d"), (1 - 2**-53, "d")]
        for fraction, expected in cases:
            self.assertEqual(pick_from_fraction(ips, fraction), expected, fraction)

    def test_largest_fraction_stays_in_range(self):
        for size in range(1, 300):
            self.assertEqual(pick_from_fraction(list(range(size)), 1 - 2**-53), size - 1)

    def test_fraction_rejects_bad_input(self):
        for bad in (-0.1, 1.0, 1.5, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                pick_from_fraction(["a", "b"], bad)
        with self.assertRaises(ValueError):
            pick_from_fraction([], 0.5)

    def test_fraction_with_random_random(self):
        rng = random.Random(3)
        self.assert_shares(
            lambda: pick_from_fraction(IPS, rng.random()), {ip: 1 / 3 for ip in IPS}
        )


def one_shot(names, weights, rng=None):
    """Wrap pick_weighted so that it has the same shape as the classes."""
    class Wrapper:
        def pick(self):
            return pick_weighted(names, weights, rng)
    return Wrapper()


# Every way to draw from integer weights of at least 1.
ALL_MAKERS = [one_shot, WeightedPicker, CountryPicker, UpdatablePicker, RatioPicker, QuickPicker]


class WeightedTests(PickerTestCase):
    def test_source_example_1_2_7(self):
        for make in ALL_MAKERS:
            with self.subTest(make=make.__name__):
                picker = make(IPS, [1, 2, 7], random.Random(0))
                counts = Counter(picker.pick() for _ in range(100_000))
                for ip, share in zip(IPS, (0.10, 0.20, 0.70)):
                    self.assertLess(abs(counts[ip] / 100_000 - share), 0.01)

    def test_single_entry(self):
        for make in ALL_MAKERS:
            picker = make(["a"], [5])
            self.assertEqual({picker.pick() for _ in range(50)}, {"a"})

    def test_source_dominant_weight(self):
        for make in ALL_MAKERS:
            picker = make(["a", "b"], [1, 1000], random.Random(1))
            counts = Counter(picker.pick() for _ in range(1000))
            self.assertGreaterEqual(counts["b"], 990)

    def test_two_equal_weights_of_one(self):
        for make in ALL_MAKERS:
            with self.subTest(make=make.__name__):
                picker = make(["a", "b"], [1, 1], random.Random(4))
                self.assert_shares(picker.pick, {"a": 0.5, "b": 0.5})

    def test_duplicate_ips_add_their_weights(self):
        for make in ALL_MAKERS:
            with self.subTest(make=make.__name__):
                picker = make(["a", "b", "a"], [1, 2, 5], random.Random(5))
                self.assert_shares(picker.pick, {"a": 0.75, "b": 0.25})

    def test_random_inputs_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(12):
            size = rng.randint(1, 9)
            names = [f"ip{i}" for i in range(size)]
            weights = [rng.randint(1, 9) for _ in range(size)]
            expected = expanded_shares(names, weights)
            for make in ALL_MAKERS:
                with self.subTest(make=make.__name__, weights=weights):
                    picker = make(names, weights, random.Random(rng.random()))
                    self.assert_shares(picker.pick, expected, draws=8_000)

    def test_huge_weights(self):
        for make in ALL_MAKERS:
            with self.subTest(make=make.__name__):
                picker = make(["a", "b"], [10**400, 3 * 10**400], random.Random(6))
                self.assert_shares(picker.pick, {"a": 0.25, "b": 0.75}, draws=4_000)

    def test_many_entries_many_picks(self):
        size = 100_000
        names = [str(i) for i in range(size)]
        weights = [1] * (size // 2) + [3] * (size // 2)
        for make in (WeightedPicker, CountryPicker, UpdatablePicker, RatioPicker, QuickPicker):
            with self.subTest(make=make.__name__):
                picker = make(names, weights, random.Random(7))
                self.assert_shares(
                    lambda: int(picker.pick()) >= size // 2, {False: 0.25, True: 0.75}
                )

    def test_bad_lists(self):
        for make in (pick_weighted, *ALL_MAKERS[1:]):
            for names, weights in (([], []), (["a"], []), (["a"], [1, 2]), ([], [1])):
                with self.subTest(make=make.__name__, names=names, weights=weights):
                    with self.assertRaises(ValueError):
                        make(names, weights)

    def test_bad_weights(self):
        for make in (pick_weighted, WeightedPicker, QuickPicker):
            for bad in (0, -1, 1.5, True, "2", None):
                with self.subTest(make=make.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        make(["a", "b"], [3, bad])

    def test_caller_lists_are_copied(self):
        for make in ALL_MAKERS[1:]:
            names, weights = ["a", "b"], [1, 1]
            picker = make(names, weights, random.Random(8))
            names[0] = names[1] = "changed"
            weights[0] = 10**9
            self.assert_shares(picker.pick, {"a": 0.5, "b": 0.5}, draws=2_000)

    def test_given_generator_is_the_only_one_used(self):
        for make in ALL_MAKERS:
            before = random.getstate()
            first = make(IPS, [1, 2, 7], random.Random(9))
            second = make(IPS, [1, 2, 7], random.Random(9))
            self.assertEqual(
                [first.pick() for _ in range(50)], [second.pick() for _ in range(50)]
            )
            self.assertEqual(random.getstate(), before)


class CountryTests(PickerTestCase):
    def test_zero_population_is_never_returned(self):
        picker = CountryPicker(list("ABCDE"), [0, 1, 0, 3, 0], random.Random(10))
        self.assert_shares(picker.pick, {"A": 0, "B": 0.25, "C": 0, "D": 0.75, "E": 0})

    def test_bad_populations(self):
        for populations in ([0, 0], [1, -1], [3, -1], [-1, 3], [1, 2.0], [1, True]):
            with self.assertRaises(ValueError):
                CountryPicker(["A", "B"], populations)


class UpdatableTests(PickerTestCase):
    def test_update_example(self):
        picker = UpdatablePicker(IPS, [1, 2, 7], random.Random(11))
        picker.set_weight(2, 1)
        self.assert_shares(picker.pick, {IPS[0]: 0.25, IPS[1]: 0.5, IPS[2]: 0.25})
        picker.set_weight(1, 0)
        self.assert_shares(picker.pick, {IPS[0]: 0.5, IPS[1]: 0, IPS[2]: 0.5})

    def test_all_zero_then_restored(self):
        picker = UpdatablePicker(["a", "b"], [0, 0])
        with self.assertRaises(RuntimeError):
            picker.pick()
        picker.set_weight(1, 4)
        self.assertEqual({picker.pick() for _ in range(50)}, {"b"})

    def test_only_one_entry_switched_on(self):
        for size in range(1, 20):
            for index in range(size):
                picker = UpdatablePicker([str(i) for i in range(size)], [0] * size)
                picker.set_weight(index, 1)
                self.assertEqual({picker.pick() for _ in range(5)}, {str(index)})

    def test_huge_weight_leaves_nothing_behind(self):
        picker = UpdatablePicker(list("abcde"), [1, 1, 10**30, 1, 1], random.Random(17))
        self.assertEqual({picker.pick() for _ in range(100)}, {"c"})
        picker.set_weight(2, 0)
        self.assert_shares(picker.pick, {"a": 0.25, "b": 0.25, "c": 0, "d": 0.25, "e": 0.25})

    def test_zero_entries_at_both_ends(self):
        for size in range(3, 18):
            weights = [0] + [1] * (size - 2) + [0]
            picker = UpdatablePicker(list(range(size)), weights, random.Random(size))
            seen = {picker.pick() for _ in range(600)}
            self.assertEqual(seen, set(range(1, size - 1)))

    def test_bad_updates_change_nothing(self):
        picker = UpdatablePicker(["a", "b"], [1, 0])
        bad_calls = [(-1, 5), (2, 5), (True, 5), (1.0, 5), (1, -1), (1, True), (1, 2.5)]
        for index, weight in bad_calls:
            with self.subTest(index=index, weight=weight):
                with self.assertRaises(ValueError):
                    picker.set_weight(index, weight)
        self.assertEqual({picker.pick() for _ in range(200)}, {"a"})

    def test_bad_start_weight(self):
        for bad in (-1, 0.5, True):
            with self.assertRaises(ValueError):
                UpdatablePicker(["a"], [bad])

    def test_random_updates_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(10):
            size = rng.randint(1, 9)
            names = [f"ip{i}" for i in range(size)]
            weights = [rng.randint(0, 6) for _ in range(size)]
            picker = UpdatablePicker(names, weights, random.Random(rng.random()))
            for _ in range(4):
                for _ in range(rng.randint(1, 10)):
                    index = rng.randrange(size)
                    weights[index] = rng.randint(0, 6)
                    picker.set_weight(index, weights[index])
                if sum(weights) == 0:
                    with self.assertRaises(RuntimeError):
                        picker.pick()
                else:
                    shares = expanded_shares(names, weights)
                    self.assert_shares(picker.pick, shares, draws=5_000)


class RatioTests(PickerTestCase):
    def test_ratios(self):
        picker = RatioPicker(IPS, [0.1, 0.2, 0.7], random.Random(13))
        self.assert_shares(picker.pick, dict(zip(IPS, (0.1, 0.2, 0.7))))

    def test_ratios_need_not_add_up_to_one(self):
        picker = RatioPicker(["a", "b"], [0.5, 1], random.Random(14))
        self.assert_shares(picker.pick, {"a": 1 / 3, "b": 2 / 3})

    def test_extreme_ratios(self):
        picker = RatioPicker(["a", "b"], [5e-324, 1.5e-323], random.Random(15))
        self.assert_shares(picker.pick, {"a": 0.25, "b": 0.75})
        picker = RatioPicker(["a", "b"], [1.7e308, 1.7e308], random.Random(16))
        self.assert_shares(picker.pick, {"a": 0.5, "b": 0.5})

    def test_bad_ratios(self):
        for bad in (0.0, 0, -0.5, float("nan"), float("inf"), True, "1"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    RatioPicker(["a", "b"], [0.5, bad])


if __name__ == "__main__":
    unittest.main()
