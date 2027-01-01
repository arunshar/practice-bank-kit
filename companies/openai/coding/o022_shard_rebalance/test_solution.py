import itertools
import random
import unittest

from solution import KeyRouter, Shard, Shards, movement_cost, rebalance


def build(limit, ranges):
    """Make a manager from (id, start, end) rows."""
    manager = Shards(limit)
    for row in ranges:
        manager.add_shard(Shard(*row))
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


class TestSourceExamples(unittest.TestCase):
    """The examples that the question page shows."""

    def test_class_form(self):
        manager = build(1, [("A", 0, 100), ("B", 80, 180)])
        self.assertEqual(rows(manager.rebalance()), [("A", 0, 100), ("B", 101, 180)])

    def test_shifts_that_cascade(self):
        self.assertEqual(sorted(rebalance(2, ["A:0:30", "B:0:31", "C:0:32", "D:0:100"])),
                         ["A:0:30", "B:0:31", "C:31:32", "D:32:100"])

    def test_gap_after_a_shift(self):
        self.assertEqual(sorted(rebalance(2, ["A:0:100", "B:40:110", "C:80:200", "D:210:300"])),
                         ["A:0:100", "B:40:110", "C:101:209", "D:210:300"])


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
        self.assertEqual(Shards(1).rebalance(), [])
        self.assertEqual(Shards(1).rebalance(key_space=(0, 9)), [])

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
        manager.add_shard(Shard("B", 101, 110))
        self.assertEqual(rows(manager.shards()), [("A", 0, 100), ("B", 101, 110)])

    def test_hole_after_a_long_early_shard(self):
        # The shard that starts last is not the one that ends last.
        self.check(2, [("A", 0, 20), ("B", 5, 6), ("C", 25, 30)], 4)

    def test_later_range_gives_way(self):
        # Adding the later range first changes nothing, because the start decides.
        manager = build(1, [("B", 80, 180), ("A", 0, 100)])
        self.assertEqual(rows(manager.rebalance()), [("A", 0, 100), ("B", 101, 180)])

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

    def test_key_space_of_one_key_and_bad_space_without_shards(self):
        self.assertEqual(self.check(1, [("A", 4, 4), ("B", 4, 4)], 1, key_space=(4, 4)), [("A", 4, 4)])
        with self.assertRaises(ValueError):
            Shards(1).rebalance(key_space=(5, 4))

    def test_trimmed_last_shard_still_reaches_the_upper_edge(self):
        # C loses all its keys, so the edge must go to B, which ends last among the kept ones.
        self.assertEqual(
            self.check(1, [("A", 2, 6), ("B", 4, 8), ("C", 5, 8)], 12, key_space=(0, 11)),
            [("A", 0, 6), ("B", 7, 11)])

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
                Shards(limit)

    def test_add(self):
        manager = build(1, [("A", 0, 4)])
        bad = [("A", 5, 9), ("", 0, 1), (3, 0, 1), (None, 0, 1), ("B", 5, 4),
               ("B", 0.0, 4), ("B", 0, "4"), ("B", True, 4)]
        for row in bad:
            with self.assertRaises(ValueError):
                manager.add_shard(Shard(*row))
        for row in [("B", 5, 9), "B", None]:
            with self.assertRaises(ValueError):
                manager.add_shard(row)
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


def follow_the_rules(limit, texts):
    """The four rules of the string form, applied one key at a time."""
    rows_in = []
    for text in texts:
        name, start, end = text.split(":")
        rows_in.append((name, int(start), int(end)))
    low, high = min(r[1] for r in rows_in), max(r[2] for r in rows_in)
    kept = []
    for name, start, end in sorted(rows_in, key=lambda r: (r[1], r[2])):
        if any(coverage(kept, key) >= limit for key in range(start, end + 1)):
            while start <= high and coverage(kept, start) >= limit:
                start += 1
        if start <= end:
            kept.append((name, start, end))
    for key in range(low, high + 1):
        if coverage(kept, key) == 0:
            index = max(i for i, row in enumerate(kept) if row[1] < key)
            kept[index] = (kept[index][0], kept[index][1], key)
    return [f"{name}:{start}:{end}" for name, start, end in kept]


class TestStringForm(unittest.TestCase):
    def test_small_cases(self):
        cases = [
            (1, [], []),
            (1, ["a:7:7"], ["a:7:7"]),
            (1, ["a:0:5", "b:5:5"], ["a:0:5"]),
            (1, ["a:0:5", "b:5:6"], ["a:0:5", "b:6:6"]),
            (1, ["b:5:9", "a:0:4"], ["a:0:4", "b:5:9"]),
            (1, ["b:6:9", "a:0:4"], ["a:0:5", "b:6:9"]),
            (1, ["a:-9:-5", "b:-2:3"], ["a:-9:-3", "b:-2:3"]),
            (100_000, ["a:0:5", "b:0:5"], ["a:0:5", "b:0:5"]),
            (1, ["my shard-1:0:3"], ["my shard-1:0:3"]),
        ]
        for limit, texts, expected in cases:
            self.assertEqual(sorted(rebalance(limit, texts)), sorted(expected), (limit, texts))

    def test_equal_ranges_keep_the_input_order(self):
        self.assertEqual(rebalance(1, ["b:0:5", "a:0:5"]), ["b:0:5"])
        self.assertEqual(rebalance(1, ["a:0:5", "b:0:5"]), ["a:0:5"])

    def test_the_last_kept_shard_is_extended(self):
        # The class form extends A here, because that moves fewer keys.
        self.assertEqual(sorted(rebalance(2, ["A:0:20", "B:5:6", "C:25:30"])),
                         ["A:0:20", "B:5:24", "C:25:30"])
        self.assertEqual(rows(build(2, [("A", 0, 20), ("B", 5, 6), ("C", 25, 30)]).rebalance()),
                         [("A", 0, 24), ("B", 5, 6), ("C", 25, 30)])

    def test_input_is_not_changed(self):
        texts = ["b:0:9", "a:0:5"]
        rebalance(1, texts)
        self.assertEqual(texts, ["b:0:9", "a:0:5"])

    def test_bad_input(self):
        for texts in (["a:0"], ["a:0:1:2"], [":0:1"], ["a:5:4"], ["a:x:4"], ["a:0:4.0"], ["a::4"],
                      ["a: 0:4"], ["a:+0:4"], ["a:0:\u0664"], ["a:0:4\n"], ["a:0:1", "a:5:6"],
                      [None], [("a", 0, 1)]):
            with self.assertRaises(ValueError, msg=repr(texts)):
                rebalance(1, texts)
        for limit in (0, -1, True, 1.0, None):
            with self.assertRaises(ValueError, msg=repr(limit)):
                rebalance(limit, ["a:0:1"])

    def test_random_against_the_rules(self):
        rng = random.Random(226)
        for _ in range(1500):
            texts = []
            for i in range(rng.randint(1, 8)):
                a, b = sorted((rng.randint(-8, 14), rng.randint(-8, 14)))
                texts.append(f"s{i}:{a}:{min(b, a + rng.choice((1, 4, 30)))}")
            rng.shuffle(texts)
            limit = rng.randint(1, 4)
            self.assertEqual(sorted(rebalance(limit, texts)),
                             sorted(follow_the_rules(limit, texts)), (limit, texts))

    def test_largest_size(self):
        rng = random.Random(9)
        texts = []
        for i in range(10_000):
            a, b = sorted(rng.randint(-10 ** 9, 10 ** 9) for _ in range(2))
            texts.append(f"s{i}:{a}:{b}")
        for limit in (1, 50, 100_000):
            after = [text.split(":") for text in rebalance(limit, texts)]
            events = sorted([(int(a), 1) for _, a, _ in after]
                            + [(int(b) + 1, -1) for _, _, b in after])
            active, last = 0, None
            for key, change in events:
                if last is not None and key != last:
                    self.assertTrue(1 <= active <= limit)
                active += change
                last = key


class TestKeyRouter(unittest.TestCase):
    """Part 2 of the newer onsite form. Any hashing method with these properties passes."""

    KEYS = [f"user-{i}" for i in range(20_000)]

    def make(self, names):
        router = KeyRouter()
        for name in names:
            router.add_shard(name)
        return router

    def owners(self, router):
        return {key: router.get_shard(key) for key in self.KEYS}

    def test_order_of_the_calls_does_not_matter(self):
        names = ["a", "b", "c", "d"]
        other = self.make(["x", *reversed(names)])
        other.remove_shard("x")
        self.assertEqual(self.owners(self.make(names)), self.owners(other))

    def test_adding_moves_keys_only_to_the_new_shard(self):
        router = self.make("abcdefghi")
        before = self.owners(router)
        router.add_shard("j")
        after = self.owners(router)
        moved = [key for key in self.KEYS if before[key] != after[key]]
        self.assertEqual({after[key] for key in moved}, {"j"})
        self.assertLess(len(moved), len(self.KEYS) * 0.15)
        router.remove_shard("j")
        self.assertEqual(self.owners(router), before)

    def test_removing_moves_only_the_keys_of_that_shard(self):
        router = self.make("abcdefghij")
        before = self.owners(router)
        router.remove_shard("c")
        after = self.owners(router)
        for key in self.KEYS:
            if before[key] != "c":
                self.assertEqual(after[key], before[key])
            else:
                self.assertNotEqual(after[key], "c")
        self.assertEqual(len({after[key] for key in self.KEYS if before[key] == "c"}), 9)

    def test_shards_get_similar_shares(self):
        owners = self.owners(self.make("abcdefghij"))
        for name in "abcdefghij":
            share = sum(owner == name for owner in owners.values())
            self.assertTrue(1_000 < share < 3_000, (name, share))

    def test_removed_shard_can_come_back(self):
        router = self.make("abc")
        before = self.owners(router)
        for _ in range(2):
            router.remove_shard("b")
            with self.assertRaises(ValueError):
                router.remove_shard("b")
            router.add_shard("b")
            self.assertEqual(self.owners(router), before)

    def test_one_shard_and_none(self):
        router = KeyRouter()
        with self.assertRaises(ValueError):
            router.get_shard("k")
        router.add_shard("only")
        self.assertEqual({router.get_shard(k) for k in ("", "k", "\u00e9")}, {"only"})
        router.remove_shard("only")
        with self.assertRaises(ValueError):
            router.get_shard("k")

    def test_bad_calls_change_nothing(self):
        router = self.make("ab")
        before = self.owners(router)
        for bad in ("a", "", None, 3):
            with self.assertRaises(ValueError):
                router.add_shard(bad)
        for bad in ("c", "", None, 3):
            with self.assertRaises(ValueError):
                router.remove_shard(bad)
        for bad in (None, 3, b"k"):
            with self.assertRaises(ValueError):
                router.get_shard(bad)
        self.assertEqual(self.owners(router), before)


if __name__ == "__main__":
    unittest.main()
