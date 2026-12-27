import random
import unittest
from fractions import Fraction
from itertools import combinations

from solution import (
    Transaction,
    best_possible_fee,
    fill_block,
    fill_block_with_parents,
    parse_transactions,
)


def pool(*rows):
    return [Transaction(*row) for row in rows]


def ids_of(txs):
    return [t.tx_id for t in txs]


def fee_of(txs, ids):
    fees = {t.tx_id: t.fee for t in txs}
    return sum(fees[i] for i in ids)


def example_1():
    return pool(("a", 60, 5), ("b", 40, 4), ("c", 30, 3), ("d", 7, 1))


def example_2():
    return pool(("x", 7, 6), ("y", 5, 5), ("z", 5, 5))


def example_3():
    return pool(("p", 1, 4), ("c", 50, 2, "p"), ("q", 20, 4))


def example_4():
    return pool(("p", 2, 4), ("a", 30, 2, "p"), ("b", 20, 2, "p"), ("q", 16, 4))


def example_5():
    return pool(("p", 0, 2), ("c1", 12, 2, "p"), ("c2", 10, 2, "p"), ("q", 14, 4))


def slow_packages(txs, capacity):
    """Apply the written package rule literally, with sets and Fractions."""
    by_id = {t.tx_id: t for t in txs}
    chosen = []
    room = capacity
    while True:
        options = []
        for t in txs:
            if t.tx_id in chosen:
                continue
            chain = []
            cur = t.tx_id
            while cur is not None and cur not in chosen:
                chain.append(cur)
                cur = by_id[cur].parent_id
            fee = sum(by_id[i].fee for i in chain)
            size = sum(by_id[i].size for i in chain)
            if size <= room:
                options.append((-Fraction(fee, size), size, t.tx_id, chain[::-1]))
        if not options:
            return chosen
        _, size, _, chain = min(options)
        chosen += chain
        room -= size


def slow_best(txs, capacity):
    best = 0
    for k in range(len(txs) + 1):
        for group in combinations(txs, k):
            names = {t.tx_id for t in group}
            if sum(t.size for t in group) <= capacity and all(
                t.parent_id is None or t.parent_id in names for t in group
            ):
                best = max(best, sum(t.fee for t in group))
    return best


def random_pool(rng, n, linked):
    names = [f"t{i}" for i in range(n)]
    rng.shuffle(names)
    txs = []
    for i, name in enumerate(names):
        parent = rng.choice(names[:i]) if linked and i and rng.random() < 0.6 else None
        txs.append(Transaction(name, rng.randint(0, 12), rng.randint(1, 6), parent))
    rng.shuffle(txs)
    return txs


class Examples(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(fill_block(example_1(), 10), ["a", "c", "d"])
        self.assertEqual(best_possible_fee(example_1(), 10), 107)

    def test_example_2(self):
        self.assertEqual(fill_block(example_2(), 10), ["x"])
        self.assertEqual(best_possible_fee(example_2(), 10), 10)

    def test_example_3(self):
        self.assertEqual(fill_block_with_parents(example_3(), 8), ["p", "c"])
        self.assertEqual(best_possible_fee(example_3(), 8), 51)

    def test_example_4(self):
        self.assertEqual(fill_block_with_parents(example_4(), 10), ["p", "a", "b"])
        self.assertEqual(best_possible_fee(example_4(), 10), 52)

    def test_example_5(self):
        self.assertEqual(fill_block_with_parents(example_5(), 6), ["q", "p"])
        self.assertEqual(best_possible_fee(example_5(), 6), 22)

    def test_example_6_parse(self):
        text = "p 1 4\n\nc 50 2 p\nq\t20 4\n"
        self.assertEqual(parse_transactions(text), example_3())


class FillBlock(unittest.TestCase):
    def test_empty_and_zero_capacity(self):
        self.assertEqual(fill_block([], 5), [])
        self.assertEqual(fill_block(example_1(), 0), [])

    def test_exact_fit_and_one_short(self):
        self.assertEqual(fill_block(pool(("a", 1, 5)), 5), ["a"])
        self.assertEqual(fill_block(pool(("a", 1, 5)), 4), [])

    def test_skip_then_continue(self):
        txs = pool(("big", 100, 9), ("s1", 5, 2), ("s2", 4, 2))
        self.assertEqual(fill_block(txs, 8), ["s1", "s2"])

    def test_tie_goes_to_smaller_size_then_smaller_id(self):
        txs = pool(("a", 4, 4), ("z", 2, 2), ("b", 2, 2))
        self.assertEqual(fill_block(txs, 8), ["b", "z", "a"])
        self.assertEqual(fill_block(txs[::-1], 8), ["b", "z", "a"])

    def test_zero_fee_fills_spare_room(self):
        self.assertEqual(fill_block(pool(("free", 0, 1), ("a", 1, 3)), 4), ["a", "free"])

    def test_rates_closer_than_float_precision(self):
        big = 10**17
        txs = pool(("a", big, 1), ("b", big + 1, 1))
        self.assertEqual(fill_block(txs, 1), ["b"])
        self.assertEqual(fill_block_with_parents(txs, 1), ["b"])

    def test_input_is_not_changed(self):
        txs = example_1()[::-1]
        fill_block(txs, 10)
        self.assertEqual(txs, example_1()[::-1])

    def test_parent_is_rejected(self):
        with self.assertRaises(ValueError):
            fill_block(example_3(), 8)

    def test_random_matches_written_rule_and_bound(self):
        rng = random.Random(2)
        for _ in range(400):
            txs = random_pool(rng, rng.randint(0, 8), False)
            cap = rng.randint(0, 20)
            got = fill_block(txs, cap)
            self.assertEqual(got, slow_packages(txs, cap))
            self.assertEqual(got, fill_block_with_parents(txs, cap))
            best = slow_best(txs, cap)
            fee = fee_of(txs, got)
            self.assertLessEqual(fee, best)
            # The loss is limited by the largest transaction that could fit.
            largest = max((t.size for t in txs if t.size <= cap), default=0)
            self.assertGreaterEqual(fee * cap, best * (cap - largest))

    def test_equal_sizes_give_the_best_fee(self):
        rng = random.Random(3)
        for _ in range(100):
            txs = pool(*((f"t{i}", rng.randint(0, 30), 3) for i in range(7)))
            cap = rng.randint(0, 22)
            self.assertEqual(fee_of(txs, fill_block(txs, cap)), slow_best(txs, cap))

    def test_large_pool(self):
        rng = random.Random(4)
        txs = pool(*((f"t{i}", rng.randint(0, 10**6), rng.randint(1, 500)) for i in range(50000)))
        sizes = {t.tx_id: t.size for t in txs}
        got = fill_block(txs, 10**6)
        self.assertLessEqual(sum(sizes[i] for i in got), 10**6)
        self.assertEqual(len(set(got)), len(got))


class FillBlockWithParents(unittest.TestCase):
    def test_empty_and_zero_capacity(self):
        self.assertEqual(fill_block_with_parents([], 5), [])
        self.assertEqual(fill_block_with_parents(example_3(), 0), [])

    def test_package_exact_fit_and_one_short(self):
        txs = pool(("c", 9, 2, "p"), ("p", 0, 3))
        self.assertEqual(fill_block_with_parents(txs, 5), ["p", "c"])
        self.assertEqual(fill_block_with_parents(txs, 4), ["p"])

    def test_parent_alone_can_beat_the_pair(self):
        txs = pool(("p", 10, 1), ("c", 1, 1, "p"), ("q", 5, 1))
        self.assertEqual(fill_block_with_parents(txs, 3), ["p", "q", "c"])

    def test_package_tie_rules(self):
        # p and p+c both have rate 2, so the smaller package p goes first.
        txs = pool(("c", 2, 1, "p"), ("p", 2, 1), ("a", 4, 2))
        self.assertEqual(fill_block_with_parents(txs, 4), ["p", "c", "a"])
        txs = pool(("k", 6, 1, "z"), ("z", 0, 1), ("b", 6, 2))
        self.assertEqual(fill_block_with_parents(txs, 2), ["b"])

    def test_three_generations_in_any_input_order(self):
        txs = pool(("g3", 90, 1, "g2"), ("g2", 0, 1, "g1"), ("g1", 0, 1), ("q", 20, 1))
        self.assertEqual(fill_block_with_parents(txs, 3), ["g1", "g2", "g3"])
        self.assertEqual(fill_block_with_parents(txs, 2), ["q", "g1"])

    def test_random_matches_written_rule(self):
        rng = random.Random(5)
        for _ in range(600):
            txs = random_pool(rng, rng.randint(0, 9), True)
            cap = rng.randint(0, 24)
            got = fill_block_with_parents(txs, cap)
            self.assertEqual(got, slow_packages(txs, cap))
            parent = {t.tx_id: t.parent_id for t in txs}
            for i, name in enumerate(got):
                self.assertTrue(parent[name] is None or parent[name] in got[:i])

    def test_blocked_package_does_not_block_a_sibling(self):
        # big never fits, so its child is lost too, but its sibling still goes in.
        txs = pool(("p", 1, 2), ("big", 99, 9, "p"), ("kid", 99, 1, "big"), ("sib", 3, 2, "p"))
        self.assertEqual(fill_block_with_parents(txs, 4), ["p", "sib"])
        self.assertEqual(fill_block_with_parents(txs, 3), ["p"])

    def test_package_exactly_fills_the_room_that_is_left(self):
        txs = pool(("top", 50, 3), ("p", 0, 1), ("c", 4, 2, "p"), ("d", 9, 9, "c"))
        self.assertEqual(fill_block_with_parents(txs, 6), ["top", "p", "c"])
        self.assertEqual(fill_block_with_parents(txs, 5), ["top", "p"])

    def test_very_long_chain(self):
        n = 5000
        txs = [Transaction("t0", 0, 1)]
        txs += [Transaction(f"t{i}", i, 1, f"t{i - 1}") for i in range(1, n)]
        self.assertEqual(fill_block_with_parents(txs[::-1], n), ids_of(txs))
        self.assertEqual(best_possible_fee(txs, 10), 45)


class BestPossibleFee(unittest.TestCase):
    def test_empty_and_zero_capacity(self):
        self.assertEqual(best_possible_fee([], 5), 0)
        self.assertEqual(best_possible_fee(example_1(), 0), 0)

    def test_capacity_above_total_size(self):
        self.assertEqual(best_possible_fee(example_1(), 10**12), 137)

    def test_random_against_all_subsets(self):
        rng = random.Random(6)
        for trial in range(400):
            txs = random_pool(rng, rng.randint(0, 9), trial % 2 == 0)
            cap = rng.randint(0, 24)
            self.assertEqual(best_possible_fee(txs, cap), slow_best(txs, cap))


class InvalidInput(unittest.TestCase):
    def test_bad_values(self):
        bad_pools = [
            pool(("a", 1, 0)),
            pool(("a", 1, -1)),
            pool(("a", -1, 1)),
            pool(("a", 1.5, 1)),
            pool(("a", 1, True)),
            pool(("", 1, 1)),
            pool(("a", 1, 1), ("a", 2, 2)),
        ]
        for solve in (fill_block, fill_block_with_parents, best_possible_fee):
            for txs in bad_pools:
                with self.subTest(solve=solve.__name__, txs=txs):
                    with self.assertRaises(ValueError):
                        solve(txs, 5)
            for capacity in (-1, 2.5):
                with self.assertRaises(ValueError):
                    solve([], capacity)

    def test_bad_links(self):
        bad_pools = [
            pool(("a", 1, 1, "missing")),
            pool(("a", 1, 1, "")),
            pool(("a", 1, 1, 7)),
            pool(("a", 1, 1, ["a"])),
            pool(("a", 1, 1, "a")),
            pool(("ok", 1, 1), ("a", 1, 1, "b"), ("b", 1, 1, "a")),
        ]
        for solve in (fill_block_with_parents, best_possible_fee):
            for txs in bad_pools:
                with self.subTest(solve=solve.__name__, txs=txs):
                    with self.assertRaises(ValueError):
                        solve(txs, 5)

    def test_parse_errors(self):
        for text in ("a 1", "a 1 2 p extra", "a -1 2", "a 1.0 2", "a x 2", "a \u0661 2", "a 1 \u00b2"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_transactions(text)

    def test_parse_cuts_only_at_spaces_tabs_and_line_ends(self):
        # A no-break space and a line separator belong to the id.
        self.assertEqual(
            parse_transactions("a\u00a0b 1 2\r\n\t c\u2028d  3 \t 4  p \n"),
            pool(("a\u00a0b", 1, 2), ("c\u2028d", 3, 4, "p")),
        )
        with self.assertRaises(ValueError):
            parse_transactions("a\u00a01 2 3x")
        with self.assertRaises(ValueError):
            parse_transactions("a\u00a01 2")

    def test_parse_empty_text(self):
        self.assertEqual(parse_transactions(" \n\n"), [])


if __name__ == "__main__":
    unittest.main()
