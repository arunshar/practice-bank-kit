import itertools
import random
import unittest

from solution import Shard, ShardManager, movement_cost


def build(limit, ranges):
    """Make a manager from (id, start, end) rows."""
    manager = ShardManager(limit)
    for row in ranges:
        manager.add_shard(*row)
    return manager


def rows(shards):
    return [(s.id, s.start, s.end) for s in shards]


def coverage(ranges, key):
    return sum(1 for _, start, end in ranges if start <= key <= end)


def plain_cost(before, after):
    """Movement counted key by key with sets."""
    old = {i: set(range(a, b + 1)) for i, a, b in before}
    new = {i: set(range(a, b + 1)) for i, a, b in after}
    return sum(len(old.get(i, set()) ^ new.get(i, set())) for i in old.keys() | new.keys())


def brute_least_cost(limit, before, low, high):
    """Try every range, or no range, for every shard."""
    keys = range(low, high + 1)
    options = [None] + [(a, b) for a in keys for b in range(a, high + 1)]
    best = None
    for choice in itertools.product(options, repeat=len(before)):
        after = [(row[0], *c) for row, c in zip(before, choice) if c is not None]
        if all(1 <= coverage(after, k) <= limit for k in keys):
            cost = plain_cost(before, after)
            best = cost if best is None else min(best, cost)
    return best


class RebalanceCase(unittest.TestCase):
    def check(self, limit, before, cost=None, key_space=None):
        """Any result that keeps the rules and has the expected movement passes."""
        manager = build(limit, before)
        result = manager.rebalance() if key_space is None else manager.rebalance(key_space=key_space)
        after = rows(result)
        self.assertEqual(result, manager.shards())
        self.assertEqual(after, sorted(after, key=lambda r: (r[1], r[2], r[0])))
        self.assertEqual(len({r[0] for r in after}), len(after))
        self.assertLessEqual({r[0] for r in after}, {r[0] for r in before})
        low, high = key_space or (min(r[1] for r in before), max(r[2] for r in before))
        for _, start, end in after:
            self.assertTrue(low <= start <= end <= high)
        # Coverage changes only at a start or just after an end.
        points = {low, high}
        for _, start, end in after:
            points |= {start, end + 1}
        if len(after) <= 60:
            for key in points:
                if low <= key <= high:
                    self.assertTrue(1 <= coverage(after, key) <= limit, (before, after, key))
        if cost is not None:
            self.assertEqual(movement_cost([Shard(*r) for r in before], result), cost, (before, after))
        return after


class TestExamples(RebalanceCase):
    def test_overlap_is_trimmed(self):
        self.check(1, [("A", 0, 10), ("B", 5, 15)], 6)

    def test_hole_is_filled(self):
        self.check(1, [("A", 0, 4), ("B", 10, 14)], 5)

    def test_identical_ranges(self):
        after = self.check(2, [("A", 0, 9), ("B", 0, 9), ("C", 0, 9)], 10)
        self.assertGreaterEqual(len(after), 2)

    def test_trim_and_fill_together(self):
        self.check(2, [("A", 0, 10), ("B", 2, 6), ("C", 4, 12), ("D", 16, 20)], 6)

    def test_touching_ranges_do_not_change(self):
        before = [("A", 0, 4), ("B", 5, 9)]
        self.assertEqual(self.check(1, before, 0), before)

    def test_remove_then_rebalance(self):
        manager = build(1, [("A", 0, 9), ("B", 10, 19), ("C", 20, 29)])
        manager.remove_shard("B")
        before = manager.shards()
        after = manager.rebalance()
        self.assertEqual(movement_cost(before, after), 10)
        self.assertEqual([s.id for s in after], ["A", "C"])
        self.assertEqual((after[0].start, after[1].end), (0, 29))
        self.assertEqual(after[0].end + 1, after[1].start)


class TestEdges(RebalanceCase):
    def test_empty(self):
        self.assertEqual(ShardManager(1).rebalance(), [])
        self.assertEqual(ShardManager(1).rebalance(key_space=(0, 9)), [])

    def test_one_shard_and_one_key(self):
        self.assertEqual(self.check(1, [("A", 7, 7)], 0), [("A", 7, 7)])

    def test_one_shared_key(self):
        self.check(1, [("A", 0, 5), ("B", 5, 9)], 1)

    def test_one_missing_key(self):
        self.check(1, [("A", 0, 4), ("B", 6, 9)], 1)

    def test_overlap_exactly_at_limit_does_not_change(self):
        before = [("A", 0, 9), ("B", 3, 5)]
        self.assertEqual(self.check(2, before, 0), before)

    def test_limit_above_shard_count(self):
        self.check(50, [("A", 0, 9), ("B", 0, 9), ("C", 12, 12)], 2)

    def test_contained_shard_can_disappear(self):
        # Trimming the outer shard instead would lose more keys.
        self.assertEqual(self.check(1, [("A", 0, 100), ("B", 40, 44)], 5), [("A", 0, 100)])

    def test_removed_id_can_be_used_again(self):
        manager = build(1, [("A", 0, 100), ("B", 40, 44)])
        manager.rebalance()
        manager.add_shard("B", 101, 110)
        self.assertEqual(rows(manager.shards()), [("A", 0, 100), ("B", 101, 110)])

    def test_hole_after_a_long_early_shard(self):
        # The shard that starts last is not the one that ends last.
        self.check(2, [("A", 0, 20), ("B", 5, 6), ("C", 25, 30)], 4)

    def test_negative_and_huge_keys(self):
        self.check(1, [("A", -10, -3), ("B", -5, 2)], 3)
        big = 10 ** 18
        self.check(1, [("A", 0, big), ("B", 1, big + 5), ("C", 2 * big, 3 * big)], big + big - 6)

    def test_only_rebalance_changes_ranges(self):
        before = [("A", 0, 9), ("B", 3, 12), ("C", 20, 22)]
        self.assertEqual(rows(build(1, before).shards()), before)

    def test_second_rebalance_changes_nothing(self):
        manager = build(2, [("A", 0, 9), ("B", 1, 9), ("C", 2, 12), ("D", 20, 25)])
        first = manager.rebalance()
        self.assertEqual(manager.rebalance(), first)

    def test_shards_sorted_by_start_end_id(self):
        manager = build(9, [("b", 1, 5), ("a", 1, 5), ("z", 1, 2), ("y", 0, 9)])
        self.assertEqual([s.id for s in manager.shards()], ["y", "z", "a", "b"])


class TestAdversarial(RebalanceCase):
    def test_every_pair_and_triple_of_small_ranges(self):
        ranges = [(a, b) for a in range(-1, 3) for b in range(a, 3)]
        for size in (2, 3):
            for choice in itertools.product(ranges, repeat=size):
                before = [(f"s{i}", *r) for i, r in enumerate(choice)]
                low, high = min(r[0] for r in choice), max(r[1] for r in choice)
                counts = [coverage(before, k) for k in range(low, high + 1)]
                for limit in (1, 2):
                    cost = sum(max(0, c - limit) + (c == 0) for c in counts)
                    self.check(limit, before, cost)

    def test_trimmed_shard_reaches_a_hole(self):
        # B is cut on the left and then extended on the right.
        self.assertEqual(
            self.check(1, [("A", 0, 5), ("B", 3, 8), ("C", 12, 13)], 6),
            [("A", 0, 5), ("B", 6, 11), ("C", 12, 13)])

    def test_two_holes_after_the_same_long_shard(self):
        self.check(2, [("A", 0, 9), ("B", 1, 2), ("C", 12, 12), ("D", 15, 15)], 4)


class TestKeySpace(RebalanceCase):
    def test_both_edges(self):
        self.assertEqual(self.check(1, [("A", 3, 5)], 7, key_space=(0, 9)), [("A", 0, 9)])

    def test_edges_and_hole(self):
        self.check(1, [("A", 2, 3), ("B", 6, 7)], 6, key_space=(0, 9))

    def test_exact_fit(self):
        self.check(1, [("A", 0, 9)], 0, key_space=(0, 9))

    def test_bad_key_space_changes_nothing(self):
        before = [("A", 2, 5), ("B", 4, 9)]
        for space in [(3, 9), (2, 8), (9, 2), (0, 9.5), (False, 9)]:
            manager = build(1, before)
            with self.assertRaises(ValueError):
                manager.rebalance(key_space=space)
            self.assertEqual(rows(manager.shards()), before)


class TestValidation(unittest.TestCase):
    def test_limit(self):
        for limit in [0, -1, 1.5, "2", True, None]:
            with self.assertRaises(ValueError):
                ShardManager(limit)

    def test_add(self):
        manager = build(1, [("A", 0, 4)])
        bad = [("A", 5, 9), ("", 0, 1), (3, 0, 1), (None, 0, 1), ("B", 5, 4),
               ("B", 0.0, 4), ("B", 0, "4"), ("B", True, 4)]
        for row in bad:
            with self.assertRaises(ValueError):
                manager.add_shard(*row)
        self.assertEqual(rows(manager.shards()), [("A", 0, 4)])

    def test_remove_unknown(self):
        manager = build(1, [("A", 0, 4)])
        for name in ["B", "", None, -1]:
            with self.assertRaises(ValueError):
                manager.remove_shard(name)
        manager.remove_shard("A")
        with self.assertRaises(ValueError):
            manager.remove_shard("A")


class TestMovementCost(unittest.TestCase):
    def test_cases(self):
        a = Shard("A", 0, 9)
        self.assertEqual(movement_cost([a], [a]), 0)
        self.assertEqual(movement_cost([a], [Shard("A", 2, 12)]), 5)
        self.assertEqual(movement_cost([a], [Shard("A", 9, 9)]), 9)
        self.assertEqual(movement_cost([a], [Shard("A", 10, 11)]), 12)
        self.assertEqual(movement_cost([a], [Shard("A", 20, 21)]), 12)
        self.assertEqual(movement_cost([a], []), 10)
        self.assertEqual(movement_cost([], [a]), 10)
        self.assertEqual(movement_cost([a], [Shard("B", 0, 9)]), 20)
        self.assertEqual(movement_cost([], []), 0)

    def test_duplicate_id(self):
        pair = [Shard("A", 0, 1), Shard("A", 5, 6)]
        with self.assertRaises(ValueError):
            movement_cost(pair, [])
        with self.assertRaises(ValueError):
            movement_cost([], pair)


class TestRandom(RebalanceCase):
    @staticmethod
    def random_rows(rng, count, top):
        out = []
        for i in range(count):
            a, b = sorted((rng.randint(0, top), rng.randint(0, top)))
            out.append((f"s{i}", a, b))
        rng.shuffle(out)
        return out

    def test_against_every_possible_plan(self):
        rng = random.Random(22)
        for trial in range(60):
            before = self.random_rows(rng, rng.randint(1, 3), 4)
            limit = rng.randint(1, 3)
            space = (0, 4) if trial % 2 else None
            low, high = space or (min(r[1] for r in before), max(r[2] for r in before))
            self.check(limit, before, brute_least_cost(limit, before, low, high), space)

    def test_against_a_count_for_each_key(self):
        # Each key loses its extra copies and gains one copy when it has none.
        rng = random.Random(2022)
        for trial in range(600):
            before = self.random_rows(rng, rng.randint(1, 9), 25)
            limit = rng.randint(1, 4)
            space = (-2, 27) if trial % 2 else None
            low, high = space or (min(r[1] for r in before), max(r[2] for r in before))
            counts = [coverage(before, k) for k in range(low, high + 1)]
            cost = sum(max(0, c - limit) + (c == 0) for c in counts)
            after = self.check(limit, before, cost, space)
            self.assertEqual(plain_cost(before, after), cost)

    def test_many_shards(self):
        rng = random.Random(5)
        before = []
        for i in range(20000):
            start = rng.randint(0, 10 ** 15)
            before.append((f"s{i}", start, start + rng.randint(0, 10 ** 12)))
        after = self.check(3, before)
        events = sorted([(a, 1) for _, a, _ in after] + [(b + 1, -1) for _, _, b in after])
        active, last = 0, None
        for key, change in events:
            if last is not None and key != last:
                self.assertTrue(1 <= active <= 3)
            active += change
            last = key


if __name__ == "__main__":
    unittest.main()
