import math
import random
import unittest
from fractions import Fraction

from solution import (
    best_conversion,
    best_rate_all_losses,
    best_rate_limited,
    best_rate_two_way,
    best_route,
    find_gain_loop,
    solve,
)

SOURCE_TEXT = "3\nUSD EUR 0.90\nEUR GBP 0.80\nUSD GBP 0.70\nUSD GBP\n"


def simple_loops(records):
    """Yield (nodes, exact product) for every simple loop, by plain enumeration."""
    nodes = sorted({c for a, b, _ in records for c in (a, b)})

    def walk(start, node, seen, product):
        for a, b, rate in records:
            if a != node:
                continue
            if b == start:
                yield seen, product * Fraction(rate)
            elif b not in seen and b > start:
                yield from walk(start, b, seen | {b}, product * Fraction(rate))

    for start in nodes:
        yield from walk(start, start, frozenset([start]), Fraction(1))


def reach(records, start):
    seen, grew = {start}, True
    while grew:
        grew = False
        for a, b, _ in records:
            if a in seen and b not in seen:
                seen.add(b)
                grew = True
    return seen


def brute(records, source, target):
    """Exact answer: check every simple loop, then every simple path."""
    if target not in reach(records, source):
        return -1.0
    for nodes, product in simple_loops(records):
        if product > 1:
            node = min(nodes)
            if node in reach(records, source) and target in reach(records, node):
                return math.inf
    best = Fraction(0)

    def walk(node, seen, product):
        nonlocal best
        if node == target:
            best = max(best, product)
            return
        for a, b, rate in records:
            if a == node and b not in seen:
                walk(b, seen | {b}, product * Fraction(rate))

    walk(source, {source}, Fraction(1))
    return float(best)


def brute_limited(records, source, target, limit):
    best = {source: Fraction(1)} if source == target else {}
    front = [(source, Fraction(1))]
    for _ in range(limit):
        front = [(b, p * Fraction(r)) for node, p in front for a, b, r in records if a == node]
        for node, p in front:
            if node == target:
                best[target] = max(best.get(target, Fraction(0)), p)
    return float(best[target]) if target in best else -1.0


def random_records(rng, rates, max_nodes=5, max_edges=9):
    codes = "ABCDEF"[: rng.randint(2, max_nodes)]
    count = rng.randint(1, max_edges)
    records = [(rng.choice(codes), rng.choice(codes), rng.choice(rates)) for _ in range(count)]
    return codes, records


class Base(unittest.TestCase):
    def close(self, got, want, msg=None):
        if want in (-1.0, math.inf):
            self.assertEqual(got, want, msg)
        else:
            self.assertTrue(math.isclose(got, want, rel_tol=1e-9), msg or (got, want))


class TestExamples(Base):
    def test_source_example(self):
        self.assertEqual(solve(SOURCE_TEXT), "0.720000")

    def test_bank_examples(self):
        cases = [
            ("3\nA B 0.9\nA C 0.5\nC B 3.0\nA B", "1.500000"),
            ("3\nA B 2\nB A 0.6\nB C 1\nA C", "INF"),
            ("4\nA B 0.5\nA X 1\nX Y 2\nY X 1\nA B", "0.500000"),
            ("3\nA B 0.5\nB A 2\nB C 3\nA C", "1.500000"),
            ("1\nA B 0.9\nB A", "-1"),
        ]
        for text, want in cases:
            with self.subTest(text=text):
                self.assertEqual(solve(text), want)


class TestBase(Base):
    def test_same_source_and_target(self):
        self.assertEqual(best_conversion([("A", "B", 0.5)], "A", "A"), 1.0)
        self.assertEqual(best_conversion([("A", "B", 0.5), ("B", "A", 1.5)], "A", "A"), 1.0)
        self.assertEqual(best_conversion([("A", "B", 0.8), ("B", "A", 1.5)], "A", "A"), math.inf)
        self.assertEqual(best_conversion([("A", "B", 0.5)], "Z", "Z"), 1.0)
        # The loop is reachable from A but never comes back to A.
        self.assertEqual(best_conversion([("A", "B", 1), ("B", "B", 2)], "A", "A"), 1.0)

    def test_unknown_currency(self):
        self.assertEqual(best_conversion([("A", "B", 0.5)], "A", "Z"), -1.0)
        self.assertEqual(best_conversion([("A", "B", 0.5)], "Z", "A"), -1.0)
        self.assertEqual(best_conversion([], "A", "B"), -1.0)

    def test_codes_are_case_sensitive(self):
        self.assertEqual(best_conversion([("usd", "EUR", 0.5)], "USD", "EUR"), -1.0)

    def test_gain_loop_that_source_cannot_reach(self):
        records = [("A", "B", 0.5), ("X", "Y", 2), ("Y", "X", 2), ("Y", "B", 9)]
        self.close(best_conversion(records, "A", "B"), 0.5)

    def test_unreachable_wins_over_gain_loop(self):
        records = [("A", "A", 2), ("C", "B", 1)]
        self.assertEqual(best_conversion(records, "A", "B"), -1.0)

    def test_loop_only_through_target(self):
        records = [("A", "B", 0.5), ("B", "C", 2), ("C", "B", 1)]
        self.assertEqual(best_conversion(records, "A", "B"), math.inf)

    def test_self_records(self):
        self.close(best_conversion([("A", "A", 1), ("A", "B", 0.5)], "A", "B"), 0.5)
        self.assertEqual(best_conversion([("A", "A", 1.01), ("A", "B", 0.5)], "A", "B"), math.inf)

    def test_repeated_records_use_the_best(self):
        for rates in ([0.5, 0.7, 0.6], [0.7, 0.5], [0.5, 0.7]):
            self.close(best_conversion([("A", "B", r) for r in rates], "A", "B"), 0.7)

    def test_break_even_loops_are_not_gains(self):
        for r in (0.1, 0.3, 0.7, 3.0, 7.0, 1234.567):
            records = [("A", "B", r), ("B", "A", 1 / r), ("B", "C", 1.0)]
            self.close(best_conversion(records, "A", "C"), r)

    def test_small_real_gain_is_found(self):
        records = [("A", "B", 1.0000001), ("B", "A", 1.0)]
        self.assertEqual(best_conversion(records, "A", "B"), math.inf)

    def test_consistent_market_has_no_gain(self):
        rng = random.Random(41)
        value = [rng.uniform(0.01, 100) for _ in range(60)]
        records = []
        for _ in range(1500):
            i, j = rng.randrange(60), rng.randrange(60)
            records.append((f"C{i}", f"C{j}", value[i] / value[j]))
        records.append(("C0", "C1", value[0] / value[1]))
        self.close(best_conversion(records, "C0", "C1"), value[0] / value[1])

    def test_long_chain_in_bad_order(self):
        n = 20000
        records = [(f"N{i}", f"N{i + 1}", 2.0 if i % 2 else 0.5) for i in range(n)]
        records.reverse()
        self.assertTrue(math.isclose(best_conversion(records, "N0", f"N{n}"), 1.0, rel_tol=1e-7))

    def test_long_gain_loop(self):
        n = 20000
        records = [(f"N{i}", f"N{(i + 1) % n}", 1.0) for i in range(n - 1)]
        records.append((f"N{n - 1}", "N0", 1.5))
        self.assertEqual(best_conversion(records, "N0", "N7"), math.inf)

    def test_number_range(self):
        up = [("A", "B", 1e200), ("B", "C", 1e200)]
        with self.assertRaises(OverflowError):
            best_conversion(up, "A", "C")
        down = [("A", "B", 1e-200), ("B", "C", 1e-200)]
        self.assertEqual(best_conversion(down, "A", "C"), 0.0)
        # A very large value in the middle of the chain is not a problem.
        middle = up + [("C", "D", 1e-200), ("D", "E", 1e-200)]
        self.assertTrue(math.isclose(best_conversion(middle, "A", "E"), 1.0, rel_tol=1e-9))

    def test_bad_records(self):
        bad = [
            ("A", "B", 0), ("A", "B", -1.0), ("A", "B", math.nan), ("A", "B", math.inf),
            ("A", "B", True), ("A", "B", "0.5"), ("A", "B", 10**400), ("", "B", 1.0),
            ("A", "B C", 1.0), (1, "B", 1.0), ("A", "B"), "AB1",
        ]
        for record in bad:
            with self.subTest(record=str(record)[:30]), self.assertRaises(ValueError):
                best_conversion([record], "A", "B")
            # The record is still checked when the query does not need it.
            with self.subTest(record=str(record)[:30], unused=True), self.assertRaises(ValueError):
                best_conversion([record], "A", "A")
        with self.assertRaises(ValueError):
            best_conversion([("A", "B", 1.0)], "", "B")
        with self.assertRaises(ValueError):
            best_conversion([("A", "B", 1.0)], "A", None)

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        rates = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
        kinds = {"none": 0, "inf": 0, "value": 0}
        for trial in range(3000):
            # Mostly losses, so that finite answers stay common.
            pool = rates if trial % 2 else rates[:5]
            codes, records = random_records(rng, pool)
            source, target = rng.choice(codes), rng.choice(codes)
            want = brute(records, source, target)
            kinds["none" if want == -1 else "inf" if want == math.inf else "value"] += 1
            self.close(best_conversion(records, source, target), want, (records, source, target))
        self.assertGreater(min(kinds.values()), 200)


class TestText(Base):
    def test_blank_lines_and_spacing(self):
        self.assertEqual(solve("\n1\n\n  A   B  5e-1 \nA B\n\n"), "0.500000")

    def test_bad_text(self):
        bad = [
            "", "x\nA B 1\nA B", "0\nA B", "-1\nA B", "2\nA B 1\nA B", "1\nA B 1\nA B\nA B",
            "1\nA B\nA B", "1\nA B nan\nA B", "1\nA B 1_0\nA B", "1\nA B 0\nA B",
            "\u0661\nA B 1\nA B", "1\nA B \u0661\nA B", "1\nA B 1\nA", "1 1\nA B 1\nA B",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class TestRoute(Base):
    def test_routes(self):
        records = [("USD", "EUR", 0.90), ("EUR", "GBP", 0.80), ("USD", "GBP", 0.70)]
        rate, route = best_route(records, "USD", "GBP")
        self.close(rate, 0.72)
        self.assertEqual(route, ["USD", "EUR", "GBP"])
        self.assertEqual(best_route(records, "USD", "USD"), (1.0, ["USD"]))
        self.assertEqual(best_route(records, "GBP", "USD"), (-1.0, []))
        self.assertEqual(best_route([("A", "A", 2), ("A", "B", 1)], "A", "B"), (math.inf, []))

    def test_random_routes_earn_the_stated_rate(self):
        rng = random.Random(2)
        for _ in range(800):
            codes, records = random_records(rng, [0.25, 0.5, 0.75, 1.0, 1.25])
            source, target = rng.choice(codes), rng.choice(codes)
            rate, route = best_route(records, source, target)
            self.close(rate, brute(records, source, target))
            if rate in (-1.0, math.inf):
                self.assertEqual(route, [])
                continue
            self.assertEqual((route[0], route[-1]), (source, target))
            product = 1.0
            for a, b in zip(route, route[1:]):
                product *= max(r for x, y, r in records if (x, y) == (a, b))
            self.close(product, rate)


class TestAllLosses(Base):
    def test_random(self):
        rng = random.Random(3)
        for _ in range(800):
            codes, records = random_records(rng, [0.25, 0.5, 0.75, 0.9, 1.0])
            source, target = rng.choice(codes), rng.choice(codes)
            want = brute(records, source, target)
            self.close(best_rate_all_losses(records, source, target), want)

    def test_rejects_gain(self):
        self.close(best_rate_all_losses([("A", "B", 1)], "A", "B"), 1.0)
        with self.assertRaises(ValueError):
            best_rate_all_losses([("A", "B", 1.0001)], "A", "B")


class TestLimited(Base):
    def test_limits(self):
        records = [("B", "C", 0.8), ("A", "B", 0.9), ("A", "C", 0.7)]
        self.assertEqual(best_rate_limited(records, "A", "C", 0), -1.0)
        self.assertEqual(best_rate_limited(records, "A", "A", 0), 1.0)
        self.close(best_rate_limited(records, "A", "C", 1), 0.7)
        self.close(best_rate_limited(records, "A", "C", 2), 0.72)

    def test_one_round_uses_one_exchange(self):
        records = [("A", "B", 1), ("B", "C", 1)]
        self.assertEqual(best_rate_limited(records, "A", "C", 1), -1.0)

    def test_gain_loop_stays_finite(self):
        self.close(best_rate_limited([("A", "A", 2)], "A", "A", 10), 1024.0)

    def test_bad_limit(self):
        for limit in (-1, 1.0, True, None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                best_rate_limited([("A", "B", 1)], "A", "B", limit)

    def test_random(self):
        rng = random.Random(4)
        for _ in range(500):
            codes, records = random_records(rng, [0.5, 0.75, 1.0, 1.5, 2.0], max_edges=7)
            source, target, limit = rng.choice(codes), rng.choice(codes), rng.randint(0, 4)
            want = brute_limited(records, source, target, limit)
            self.close(best_rate_limited(records, source, target, limit), want)


class TestTwoWay(Base):
    def test_backward_use(self):
        records = [("A", "B", 0.3), ("C", "B", 0.6)]
        self.close(best_rate_two_way(records, "A", "C"), 0.5)
        self.close(best_rate_two_way(records, "B", "A"), 1 / 0.3)
        self.assertEqual(best_rate_two_way(records, "A", "Z"), -1.0)

    def test_two_different_quotes_give_a_gain(self):
        records = [("A", "B", 0.5), ("A", "B", 0.6)]
        self.assertEqual(best_rate_two_way(records, "A", "B"), math.inf)


class TestGainLoop(Base):
    def check_loop(self, records, loop):
        self.assertGreaterEqual(len(loop), 2)
        self.assertEqual(loop[0], loop[-1])
        product = Fraction(1)
        for a, b in zip(loop, loop[1:]):
            product *= max(Fraction(r) for x, y, r in records if (x, y) == (a, b))
        self.assertGreater(product, 1)

    def test_simple(self):
        self.assertIsNone(find_gain_loop([]))
        self.assertIsNone(find_gain_loop([("A", "B", 5)]))
        self.assertIsNone(find_gain_loop([("A", "B", 2), ("B", "A", 0.5)]))
        self.assertEqual(find_gain_loop([("A", "A", 2)]), ["A", "A"])

    def test_order_follows_the_trades(self):
        records = [("A", "B", 2), ("B", "C", 2), ("C", "A", 2), ("Z", "A", 1)]
        loop = find_gain_loop(records)
        self.check_loop(records, loop)
        self.assertEqual(len(loop), 4)

    def test_random(self):
        rng = random.Random(5)
        found = 0
        for _ in range(1000):
            _, records = random_records(rng, [0.25, 0.5, 0.75, 1.0, 1.5, 2.0])
            loop = find_gain_loop(records)
            if any(product > 1 for _, product in simple_loops(records)):
                self.assertIsNotNone(loop, records)
                self.check_loop(records, loop)
                found += 1
            else:
                self.assertIsNone(loop, records)
        self.assertGreater(found, 100)


class TestAdversarial(Base):
    def test_break_even_loops_after_a_huge_running_amount(self):
        # The log of the running amount is far above 1000, where neighboring
        # floats are more than 1e-12 apart. The loops are break-even.
        rng = random.Random(7)
        for _ in range(60):
            n = 40
            ups = [rng.uniform(1, 9) * 1e285 for _ in range(n)]
            value = [rng.uniform(0.01, 100) for _ in range(5)]
            loop = [f"U{n}", "L1", "L2", "L3", "L4"]
            records = [(f"U{i}", f"U{i + 1}", up) for i, up in enumerate(ups)]
            records += [
                (loop[i], loop[j], value[i] / value[j])
                for i in range(5) for j in range(5) if i != j
            ]
            down = [f"U{n}"] + [f"D{i}" for i in range(1, n + 1)]
            records += [(down[i], down[i + 1], 1 / up) for i, up in enumerate(ups)]
            got = best_conversion(records, "U0", f"D{n}")
            self.assertTrue(math.isclose(got, 1.0, rel_tol=1e-7), got)

    def test_real_gain_after_a_huge_running_amount(self):
        records = [(f"U{i}", f"U{i + 1}", 1e285) for i in range(40)]
        records += [("U40", "X", 1.001), ("X", "U40", 1.0)]
        self.assertEqual(best_conversion(records, "U0", "X"), math.inf)

    def test_two_loops_that_share_a_currency(self):
        # Each loop loses alone. Only the mix of their best parts gains.
        records = [("A", "B", 3.0), ("B", "A", 0.3), ("A", "B", 1.5), ("B", "A", 0.5)]
        self.assertEqual(best_conversion(records, "A", "B"), math.inf)
        self.assertIsNotNone(find_gain_loop(records))
        self.close(best_conversion(records[:2], "A", "B"), 3.0)

    def test_two_way_with_a_reciprocal_that_does_not_fit(self):
        with self.assertRaises(ValueError):
            best_rate_two_way([("A", "B", 1e-310)], "A", "B")

    def test_negative_zero_rate(self):
        with self.assertRaises(ValueError):
            best_conversion([("A", "B", -0.0)], "A", "B")


if __name__ == "__main__":
    unittest.main()
