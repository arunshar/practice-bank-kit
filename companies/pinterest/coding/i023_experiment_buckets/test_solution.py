"""Tests for i023. Run with: practicebank test i023 --target solution"""

import copy
import itertools
import random
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import (
    BUCKET_COUNT,
    ids_to_ranges,
    percentages_to_counts,
    ranges_to_ids,
    rebalance,
    resize_range,
    unallocated_ids,
)


def span(first, last):
    """Return the ids first..last with both ends included."""
    return list(range(first, last + 1))


def random_groups(rng, size, names):
    """Give each id to a random group or to nobody, in shuffled lists."""
    groups = {name: [] for name in names}
    for bucket in range(size):
        name = rng.choice(names + [None])
        if name is not None:
            groups[name].append(bucket)
    for ids in groups.values():
        rng.shuffle(ids)
    return groups


def random_targets(rng, size, names):
    """Return random counts whose total is at most size."""
    total = rng.choice([size, rng.randint(0, size)])
    cuts = sorted(rng.randint(0, total) for _ in range(len(names) - 1))
    ends = cuts + [total]
    return {n: hi - lo for n, lo, hi in zip(names, [0] + cuts, ends)}


def naive_rebalance(groups, targets, size):
    """Follow the stated rules one id at a time with sets."""
    now = {name: set(groups.get(name, ())) for name in targets}
    unheld = set(range(size)) - set().union(*now.values())
    given_up = set()
    for name, ids in now.items():
        while len(ids) > targets[name]:
            given_up.add(max(ids))
            ids.remove(max(ids))
    for name, ids in now.items():
        while len(ids) < targets[name]:
            source = unheld if unheld else given_up
            ids.add(min(source))
            source.remove(min(source))
    return {name: sorted(ids) for name, ids in now.items()}


def change_cost(before, after):
    """Return (ids that their group lost, ids that moved between two groups)."""
    old = {b: name for name, ids in before.items() for b in ids}
    new = {b: name for name, ids in after.items() for b in ids}
    lost = sum(new.get(b) != name for b, name in old.items())
    moved = sum(b in new and new[b] != name for b, name in old.items())
    return lost, moved


def every_valid_answer(targets, size):
    """Yield every way to give each group exactly its target count."""
    names = list(targets)
    for owners in itertools.product(names + [None], repeat=size):
        if all(owners.count(name) == targets[name] for name in names):
            yield {n: [b for b in range(size) if owners[b] == n] for n in names}


class UnallocatedTest(unittest.TestCase):
    def test_example_2(self):
        groups = {"control": span(0, 99), "enabled_1": span(100, 199)}
        self.assertEqual(unallocated_ids(groups), span(200, 999))

    def test_both_ends_belong_to_the_universe(self):
        self.assertEqual(BUCKET_COUNT, 1000)
        self.assertEqual(unallocated_ids({"control": span(1, 998)}), [0, 999])
        self.assertEqual(unallocated_ids({"control": [999, 0]}), span(1, 998))

    def test_nothing_and_everything_held(self):
        self.assertEqual(unallocated_ids({}), span(0, 999))
        self.assertEqual(unallocated_ids({"control": []}), span(0, 999))
        self.assertEqual(unallocated_ids({"control": span(0, 999)}), [])

    def test_invalid_ids(self):
        for bad in ([-1], [1000], [1.0], ["1"], [None], [True], [5, 5]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                unallocated_ids({"control": bad})

    def test_overlap(self):
        with self.assertRaises(ValueError):
            unallocated_ids({"control": [1, 2], "enabled_1": [2, 3]})

    def test_invalid_universe(self):
        for bad in (0, -5, 2.0, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                unallocated_ids({}, bad)

    def test_random_complement(self):
        rng = random.Random(23)
        for _ in range(200):
            size = rng.randint(1, 40)
            groups = random_groups(rng, size, ["control", "e1", "e2"])
            expected = [
                b for b in range(size) if all(b not in ids for ids in groups.values())
            ]
            self.assertEqual(unallocated_ids(groups, size), expected)


class PercentageTest(unittest.TestCase):
    def test_whole_counts(self):
        self.assertEqual(
            percentages_to_counts({"control": 20, "enabled_1": 20.5}),
            {"control": 200, "enabled_1": 205},
        )

    def test_example_4_tie_goes_to_the_first(self):
        self.assertEqual(percentages_to_counts({"a": 0.05, "b": 0.05}), {"a": 1, "b": 0})
        self.assertEqual(percentages_to_counts({"b": 0.05, "a": 0.05}), {"b": 1, "a": 0})

    def test_largest_loss_goes_first(self):
        self.assertEqual(percentages_to_counts({"a": 0.05, "b": 0.06}), {"a": 0, "b": 1})

    def test_thirds(self):
        third = Fraction(100, 3)
        self.assertEqual(
            percentages_to_counts({"a": third, "b": third, "c": third}),
            {"a": 334, "b": 333, "c": 333},
        )
        # 33.3 means exactly 333/10, so there is nothing to round.
        self.assertEqual(
            percentages_to_counts({"a": 33.3, "b": Decimal("33.3"), "c": 33.3}),
            {"a": 333, "b": 333, "c": 333},
        )

    def test_float_sum_of_exactly_100(self):
        shares = {str(i): 0.1 for i in range(1000)}
        self.assertEqual(set(percentages_to_counts(shares).values()), {1})

    def test_limits(self):
        self.assertEqual(percentages_to_counts({"a": 100, "b": 0}), {"a": 1000, "b": 0})
        self.assertEqual(percentages_to_counts({}), {})
        with self.assertRaises(ValueError):
            percentages_to_counts({"a": 100, "b": 0.001})

    def test_invalid(self):
        for bad in (-1, -0.01, float("nan"), float("inf"), Decimal("NaN"),
                    Decimal("Infinity"), "20", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                percentages_to_counts({"a": bad})
        with self.assertRaises(ValueError):
            percentages_to_counts({"a": 10}, 0)

    def test_random_properties(self):
        rng = random.Random(7)
        for _ in range(300):
            size = rng.randint(1, 50)
            parts = [rng.randint(0, 9) for _ in range(rng.randint(1, 5))]
            whole = max(1, sum(parts) + rng.randint(0, 5))
            shares = {str(i): Fraction(100 * p, whole) for i, p in enumerate(parts)}
            exact = {k: v * size / 100 for k, v in shares.items()}
            counts = percentages_to_counts(shares, size)
            self.assertEqual(sum(counts.values()), sum(exact.values()) // 1)
            for key in shares:
                self.assertLess(abs(counts[key] - exact[key]), 1)


class RebalanceTest(unittest.TestCase):
    def test_example_1(self):
        groups = {"control": span(0, 99), "enabled_1": span(100, 199)}
        targets = percentages_to_counts({"control": 20, "enabled_1": 20})
        self.assertEqual(
            rebalance(groups, targets),
            {
                "control": span(0, 99) + span(200, 299),
                "enabled_1": span(100, 199) + span(300, 399),
            },
        )

    def test_example_3(self):
        groups = {"control": span(0, 5), "enabled_1": [6, 7]}
        self.assertEqual(
            rebalance(groups, {"control": 3, "enabled_1": 6}, 10),
            {"control": [0, 1, 2], "enabled_1": [3, 4, 6, 7, 8, 9]},
        )

    def test_unheld_ids_go_first_even_when_larger(self):
        groups = {"a": [0, 1], "b": [2]}
        self.assertEqual(
            rebalance(groups, {"a": 1, "b": 2}, 5), {"a": [0], "b": [2, 3]}
        )

    def test_order_of_targets_decides_who_picks_first(self):
        groups = {"a": [0], "b": [1]}
        self.assertEqual(
            rebalance(groups, {"b": 2, "a": 2}, 4), {"b": [1, 2], "a": [0, 3]}
        )

    def test_same_targets_change_nothing(self):
        groups = {"a": [5, 3], "b": [9]}
        self.assertEqual(rebalance(groups, {"a": 2, "b": 1}), {"a": [3, 5], "b": [9]})

    def test_new_and_retired_groups(self):
        self.assertEqual(
            rebalance({"a": [0, 1, 2]}, {"a": 0, "b": 3}, 3), {"a": [], "b": [0, 1, 2]}
        )

    def test_total_equal_to_and_above_the_universe(self):
        self.assertEqual(
            rebalance({"a": [2]}, {"a": 2, "b": 1}, 3), {"a": [0, 2], "b": [1]}
        )
        with self.assertRaises(ValueError):
            rebalance({"a": [2]}, {"a": 2, "b": 2}, 3)
        with self.assertRaises(ValueError):
            rebalance({}, {"a": 1001})

    def test_empty_input(self):
        self.assertEqual(rebalance({}, {}), {})

    def test_invalid(self):
        cases = [
            ({"a": [1]}, {}),
            ({"a": []}, {"b": 1}),
            ({"a": [1]}, {"a": -1}),
            ({"a": [1]}, {"a": 1.0}),
            ({"a": [1]}, {"a": True}),
            ({"a": [-1]}, {"a": 1}),
            ({"a": [1000]}, {"a": 1}),
            ({"a": [1], "b": [1]}, {"a": 1, "b": 1}),
        ]
        for groups, targets in cases:
            with self.subTest(groups=groups, targets=targets):
                with self.assertRaises(ValueError):
                    rebalance(groups, targets)

    def test_group_names_that_look_like_nobody(self):
        groups = {None: [0], "": [1], 0: [2]}
        self.assertEqual(unallocated_ids(groups, 5), [3, 4])
        self.assertEqual(
            rebalance(groups, {None: 2, "": 1, 0: 0}, 5), {None: [0, 3], "": [1], 0: []}
        )

    def test_released_ids_wait_even_when_the_free_id_is_the_last_one(self):
        groups = {"a": span(0, 499), "b": span(500, 998)}
        after = rebalance(groups, {"a": 498, "b": 501})
        self.assertEqual(after["a"], span(0, 497))
        self.assertEqual(after["b"], [498] + span(500, 999))
        self.assertEqual(unallocated_ids(after), [499])

    def test_inputs_stay_unchanged(self):
        groups, targets = {"a": [4, 1], "b": [0]}, {"a": 1, "b": 3}
        saved = copy.deepcopy((groups, targets))
        rebalance(groups, targets, 5)
        self.assertEqual((groups, targets), saved)

    def test_random_against_the_rules(self):
        rng = random.Random(1023)
        names = ["control", "e1", "e2", "e3"]
        for _ in range(500):
            size = rng.randint(1, 30)
            groups = random_groups(rng, size, names)
            order = rng.sample(names, len(names))
            targets = random_targets(rng, size, order)
            self.assertEqual(
                rebalance(groups, targets, size), naive_rebalance(groups, targets, size)
            )

    def test_random_moves_are_minimal(self):
        """Compare both costs with the best over every valid answer."""
        rng = random.Random(99)
        names = ["control", "e1", "e2"]
        for _ in range(80):
            size = rng.randint(1, 5)
            groups = random_groups(rng, size, names)
            targets = random_targets(rng, size, names)
            costs = [change_cost(groups, x) for x in every_valid_answer(targets, size)]
            lost, moved = change_cost(groups, rebalance(groups, targets, size))
            self.assertEqual(lost, min(c[0] for c in costs))
            self.assertEqual(moved, min(c[1] for c in costs))


class RangeFormTest(unittest.TestCase):
    def test_ids_to_ranges(self):
        self.assertEqual(ids_to_ranges([]), [])
        self.assertEqual(ids_to_ranges([5]), [(5, 5)])
        self.assertEqual(ids_to_ranges([3, 1, 2, 5]), [(1, 3), (5, 5)])
        self.assertEqual(
            ids_to_ranges(span(0, 99) + span(200, 299)), [(0, 99), (200, 299)]
        )

    def test_ranges_to_ids(self):
        self.assertEqual(ranges_to_ids([]), [])
        self.assertEqual(ranges_to_ids([(4, 5), (0, 0), (1, 2)]), [0, 1, 2, 4, 5])
        self.assertEqual(len(ranges_to_ids([(1, 99)])), 99)

    def test_invalid(self):
        for bad in ([-1], [2, 2], [1.5], [True]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ids_to_ranges(bad)
        for bad in ([(2, 1)], [(-1, 3)], [(0, 3), (3, 5)], [(0, 9), (2, 3)], [(1,)], [5],
                    [None], [(1, 2, 3)], [(1, True)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ranges_to_ids(bad)

    def test_random_round_trip(self):
        rng = random.Random(5)
        for _ in range(200):
            ids = rng.sample(range(40), rng.randint(0, 40))
            ranges = ids_to_ranges(ids)
            self.assertEqual(ranges_to_ids(ranges), sorted(ids))
            for (_, last), (first, _) in zip(ranges, ranges[1:]):
                self.assertGreater(first, last + 1)


class ResizeRangeTest(unittest.TestCase):
    def test_source_variant_with_exact_sizes(self):
        ranges = {"a": (1, 99)}
        self.assertEqual(resize_range(ranges, "a", 200), {"a": (1, 200)})
        # The source shows 1..199, which holds 199 ids.
        self.assertEqual(resize_range(ranges, "a", 199), {"a": (1, 199)})
        self.assertEqual(ranges, {"a": (1, 99)})

    def test_shrink(self):
        ranges = {"a": (1, 99), "b": (100, 149)}
        self.assertEqual(resize_range(ranges, "a", 1), {"a": (1, 1), "b": (100, 149)})
        self.assertEqual(resize_range(ranges, "a", 0), {"b": (100, 149)})

    def test_grow_until_the_neighbor(self):
        ranges = {"b": (200, 299), "a": (1, 99)}
        self.assertEqual(
            resize_range(ranges, "a", 199), {"b": (200, 299), "a": (1, 199)}
        )
        with self.assertRaises(ValueError):
            resize_range(ranges, "a", 200)

    def test_grow_until_the_end(self):
        self.assertEqual(resize_range({"a": (990, 990)}, "a", 10), {"a": (990, 999)})
        with self.assertRaises(ValueError):
            resize_range({"a": (990, 990)}, "a", 11)

    def test_new_name(self):
        ranges = {"a": (2, 4), "b": (8, 9)}
        self.assertEqual(resize_range(ranges, "c", 2, 20)["c"], (0, 1))
        self.assertEqual(resize_range(ranges, "c", 3, 20)["c"], (5, 7))
        self.assertEqual(resize_range(ranges, "c", 10, 20)["c"], (10, 19))
        with self.assertRaises(ValueError):
            resize_range(ranges, "c", 11, 20)
        self.assertEqual(resize_range(ranges, "c", 0, 20), ranges)
        self.assertEqual(resize_range({}, "c", 1000), {"c": (0, 999)})

    def test_invalid(self):
        cases = [
            ({"a": (0, 5), "b": (5, 9)}, "a", 2),
            ({"a": (5, 0)}, "a", 2),
            ({"a": 5}, "a", 1),
            ({"a": (-1, 5)}, "a", 2),
            ({"a": (990, 1000)}, "a", 2),
            ({"a": (0, 5)}, "a", -1),
            ({"a": (0, 5)}, "a", 2.0),
            ({"a": (0, 5)}, "a", True),
        ]
        for ranges, name, size in cases:
            with self.subTest(ranges=ranges, size=size), self.assertRaises(ValueError):
                resize_range(ranges, name, size)

    def test_random_against_every_start(self):
        rng = random.Random(41)
        for _ in range(500):
            size = rng.randint(1, 14)
            ranges, bucket = {}, rng.randint(0, 3)
            while bucket < size and len(ranges) < 3:
                last = rng.randint(bucket, size - 1)
                ranges["r%d" % len(ranges)] = (bucket, last)
                bucket = last + rng.randint(1, 4)
            name = rng.choice(["r0", "r1", "r2"])
            want = rng.randint(1, size + 1)
            others = {
                b for k, (lo, hi) in ranges.items() if k != name for b in span(lo, hi)
            }
            starts = [ranges[name][0]] if name in ranges else range(size)
            fits = [
                s
                for s in starts
                if all(b < size and b not in others for b in range(s, s + want))
            ]
            if fits:
                expected = {**ranges, name: (fits[0], fits[0] + want - 1)}
                self.assertEqual(resize_range(ranges, name, want, size), expected)
            else:
                with self.assertRaises(ValueError):
                    resize_range(ranges, name, want, size)


if __name__ == "__main__":
    unittest.main()
