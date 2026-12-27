import random
import time
import unittest
from itertools import combinations

from solution import (
    Property,
    all_best_combinations,
    best_combination,
    best_combination_long_list,
    fewest_properties_combination,
)

SINGLE_ANSWER = (best_combination, best_combination_long_list)
RETURNS_ONE = SINGLE_ANSWER + (fewest_properties_combination,)
EVERY_FUNCTION = RETURNS_ONE + (all_best_combinations,)


def make(capacities):
    return [Property(f"p{i}", "Mission", c) for i, c in enumerate(capacities)]


def brute_force(capacities, group_size, count_first=False):
    """Return (best key, every tied set as a list of ids)."""
    best, sets = None, []
    n = len(capacities)
    for size in range(1, n + 1):
        for chosen in combinations(range(n), size):
            total = sum(capacities[i] for i in chosen)
            if total < group_size:
                continue
            key = (size, total) if count_first else (total, size)
            if best is None or key < best:
                best, sets = key, []
            if key == best:
                sets.append(list(chosen))
    return best, [[f"p{i}" for i in chosen] for chosen in sorted(sets)]


class ExampleTests(unittest.TestCase):
    CASES = [
        ([2, 3, 5, 9], 8, ["p1", "p2"]),
        ([4, 6, 7], 9, ["p0", "p1"]),
        ([2, 3, 5, 10], 10, ["p3"]),
        ([6, 5, 4], 7, ["p1", "p2"]),
        ([2, 2, 2, 9], 6, ["p0", "p1", "p2"]),
        ([2, 3], 6, None),
    ]

    def test_rows_1_to_6(self):
        for function in SINGLE_ANSWER:
            for capacities, group_size, expected in self.CASES:
                with self.subTest(f=function.__name__, caps=capacities):
                    self.assertEqual(function(make(capacities), group_size), expected)

    def test_row_7_neighborhoods(self):
        homes = [
            Property("a", "Mission", 4),
            Property("b", "Sunset", 6),
            Property("c", "Mission", 5),
        ]
        cases = [
            (None, ["b"]),
            ("Mission", ["a", "c"]),
            ("Sunset", ["b"]),
            ("Marina", None),
            ("mission", None),
            ("", None),
        ]
        for function in RETURNS_ONE:
            for area, expected in cases:
                with self.subTest(f=function.__name__, area=area):
                    self.assertEqual(function(homes, 6, area), expected)
        self.assertEqual(all_best_combinations(homes, 6, "Mission"), [["a", "c"]])
        self.assertEqual(all_best_combinations(homes, 6, "Marina"), [])

    def test_every_best_set(self):
        self.assertEqual(
            all_best_combinations(make([3, 5, 4, 4]), 8), [["p0", "p1"], ["p2", "p3"]]
        )

    def test_swapped_rules(self):
        self.assertEqual(fewest_properties_combination(make([2, 2, 2, 9]), 6), ["p3"])


class EdgeTests(unittest.TestCase):
    def test_no_solution(self):
        for capacities, group_size in ([], 1), ([1], 2), ([3, 3], 7):
            for function in RETURNS_ONE:
                self.assertIsNone(function(make(capacities), group_size))
            self.assertEqual(all_best_combinations(make(capacities), group_size), [])

    def test_all_properties_needed_for_an_exact_fit(self):
        for function in RETURNS_ONE:
            self.assertEqual(function(make([3, 1, 2]), 6), ["p0", "p1", "p2"])

    def test_single_property(self):
        for function in RETURNS_ONE:
            self.assertEqual(function(make([4]), 4), ["p0"])
            self.assertEqual(function(make([4]), 1), ["p0"])

    def test_same_property_is_not_used_twice(self):
        for function in RETURNS_ONE:
            self.assertEqual(function(make([4, 9]), 8), ["p1"])
            self.assertIsNone(function(make([4]), 8))

    def test_tie_on_both_rules_accepts_any_best_set(self):
        for function in SINGLE_ANSWER:
            self.assertIn(function(make([3, 5, 4, 4]), 8), [["p0", "p1"], ["p2", "p3"]])

    def test_equal_capacities_are_different_properties(self):
        self.assertEqual(
            all_best_combinations(make([2, 2, 2]), 4),
            [["p0", "p1"], ["p0", "p2"], ["p1", "p2"]],
        )

    def test_ids_follow_input_order(self):
        homes = [Property("z", "M", 1), Property("a", "M", 5), Property("m", "M", 3)]
        for function in RETURNS_ONE:
            self.assertEqual(function(homes, 9), ["z", "a", "m"])

    def test_input_is_not_changed(self):
        homes = make([2, 9, 4])
        copy = list(homes)
        for function in EVERY_FUNCTION:
            function(homes, 5)
            self.assertEqual(homes, copy)


class AdversarialTests(unittest.TestCase):
    def test_later_exact_fit_with_fewer_properties(self):
        # Taking the largest first finds 10 + 1 + 1, but 6 + 6 uses only two.
        for function in SINGLE_ANSWER:
            self.assertEqual(function(make([10, 1, 1, 6, 6]), 12), ["p3", "p4"])

    def test_no_exact_fit_and_a_tie_on_the_total(self):
        # Group 11 has no exact fit. 12 = 4 + 4 + 4 = 6 + 6.
        for function in SINGLE_ANSWER:
            self.assertEqual(function(make([4, 4, 6, 4, 6]), 11), ["p2", "p4"])

    def test_very_large_capacities(self):
        big = 10 ** 30
        for function in RETURNS_ONE:
            self.assertEqual(function(make([big, big + 1, 1]), big + 1), ["p1"])


class BadInputTests(unittest.TestCase):
    def test_bad_group_size(self):
        for function in EVERY_FUNCTION:
            for bad in (0, -1, 2.0, "3", True, None):
                with self.subTest(f=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(make([5]), bad)

    def test_bad_capacity(self):
        for function in EVERY_FUNCTION:
            for bad in (0, -2, 1.5, "3", True, None):
                with self.subTest(f=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(make([5, bad]), 3)

    def test_bad_ids(self):
        for function in EVERY_FUNCTION:
            for ids in (["a", "a"], ["a", ""], ["a", 7]):
                with self.subTest(f=function.__name__, ids=ids):
                    with self.assertRaises(ValueError):
                        function([Property(name, "M", 3) for name in ids], 3)

    def test_properties_outside_the_neighborhood_are_checked_too(self):
        homes = [Property("a", "Mission", 4), Property("b", "Sunset", 0)]
        for function in EVERY_FUNCTION:
            with self.assertRaises(ValueError):
                function(homes, 3, "Mission")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(1500):
            n = rng.randint(0, 8)
            top = rng.choice([3, 8, 30])
            capacities = [rng.randint(1, top) for _ in range(n)]
            group_size = rng.randint(1, sum(capacities) + 2)
            homes = make(capacities)
            _, ties = brute_force(capacities, group_size)
            _, swapped = brute_force(capacities, group_size, count_first=True)
            with self.subTest(caps=capacities, group=group_size):
                for function in SINGLE_ANSWER:
                    self.assertIn(function(homes, group_size), ties or [None])
                self.assertEqual(all_best_combinations(homes, group_size), ties)
                self.assertIn(
                    fewest_properties_combination(homes, group_size), swapped or [None]
                )


class SizeTests(unittest.TestCase):
    def test_base_handles_twenty_properties(self):
        rng = random.Random(7)
        capacities = [rng.randint(1, 50) for _ in range(20)]
        homes = make(capacities)
        size_of = {home.property_id: home.capacity for home in homes}
        for group_size in (37, 181, sum(capacities) - 5):
            keys = set()
            for function in SINGLE_ANSWER:
                chosen = function(homes, group_size)
                keys.add((sum(size_of[name] for name in chosen), len(chosen)))
            self.assertEqual(len(keys), 1)

    def test_base_handles_a_very_long_selection(self):
        self.assertEqual(len(best_combination(make([1] * 3000), 2500)), 2500)

    def test_long_list_without_an_exact_fit(self):
        # Every capacity is even, so the odd group size has no exact fit.
        rng = random.Random(5)
        capacities = [2 * rng.randint(1, 20) for _ in range(300)]
        homes = make(capacities)
        size_of = {home.property_id: home.capacity for home in homes}
        start = time.perf_counter()
        chosen = best_combination_long_list(homes, 1001)
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(sum(size_of[name] for name in chosen), 1002)
        self.assertEqual(len(set(chosen)), len(chosen))
        # The largest capacities give a lower limit on the count, and here
        # that limit is reached.
        reached = fewest = 0
        for capacity in sorted(capacities, reverse=True):
            if reached >= 1002:
                break
            reached += capacity
            fewest += 1
        self.assertEqual(len(chosen), fewest)


if __name__ == "__main__":
    unittest.main()
