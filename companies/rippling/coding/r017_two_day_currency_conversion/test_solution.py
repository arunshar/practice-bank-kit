import math
import random
import unittest

from solution import (
    best_plan,
    max_amount,
    max_amount_every_start,
    max_amount_many_days,
    max_amount_one_way,
    rates_agree,
)

FUNCTIONS = (max_amount, max_amount_one_way, best_plan)


def simple_paths(edges, start):
    """Yield (end, product) for every path from start without a repeat."""
    stack = [(start, 1.0, frozenset([start]))]
    while stack:
        at, product, seen = stack.pop()
        yield at, product
        for a, b, rate in edges:
            if a == at and b not in seen:
                stack.append((b, product * rate, seen | {b}))


def both_ways(pairs, rates):
    edges = [(a, b, r) for (a, b), r in zip(pairs, rates)]
    return edges + [(b, a, 1 / r) for a, b, r in edges]


def one_way(pairs, rates):
    return [(a, b, r) for (a, b), r in zip(pairs, rates)]


def brute(start, edges1, edges2, target=None):
    target = target or start
    best = 0.0
    for middle, first in simple_paths(edges1, start):
        for end, second in simple_paths(edges2, middle):
            if end == target:
                best = max(best, first * second)
    return best


def brute_one_way(start, edges1, edges2):
    def reach(edges, x):
        return {end for end, _ in simple_paths(edges, x)}

    def gains(edges, x):
        """True when some loop through x multiplies the amount above 1."""
        return any(
            product * rate > 1
            for end, product in simple_paths(edges, x)
            for a, b, rate in edges
            if a == end and b == x
        )

    for x in reach(edges1, start):
        if gains(edges1, x) and any(start in reach(edges2, y) for y in reach(edges1, x)):
            return math.inf
        for y in reach(edges2, x):
            if gains(edges2, y) and start in reach(edges2, y):
                return math.inf
    return brute(start, edges1, edges2)


def random_consistent_day(rng, names, count):
    worth = {n: rng.uniform(0.2, 5) for n in names}
    pairs = [rng.sample(names, 2) for _ in range(count)]
    return pairs, [worth[a] / worth[b] for a, b in pairs]


class Examples(unittest.TestCase):
    def check(self, args, expected):
        self.assertAlmostEqual(max_amount(*args), expected, places=9)

    def test_example_1_two_steps_then_back(self):
        self.check(("USD", [["USD", "EUR"], ["EUR", "GBP"]], [2.0, 3.0],
                    [["GBP", "USD"], ["EUR", "USD"]], [0.25, 0.4]), 1.5)

    def test_example_2_reverse_pairs(self):
        self.check(("USD", [["EUR", "USD"]], [0.5], [["USD", "EUR"]], [1.6]), 1.25)

    def test_example_3_do_nothing(self):
        self.check(("USD", [["USD", "EUR"]], [2.0], [["EUR", "USD"]], [0.3]), 1.0)

    def test_example_4_no_way_back(self):
        self.check(("USD", [["USD", "EUR"]], [9.0], [["GBP", "EUR"]], [4.0]), 1.0)

    def test_example_5_start_not_listed(self):
        self.check(("CHF", [["USD", "EUR"]], [2.0], [["EUR", "USD"]], [3.0]), 1.0)


class Base(unittest.TestCase):
    def test_empty_days(self):
        self.assertEqual(max_amount("A", [], [], [], []), 1.0)
        self.assertEqual(max_amount("A", [["A", "B"]], [2], [], []), 1.0)
        self.assertEqual(max_amount("A", [], [], [["A", "B"]], [2]), 1.0)

    def test_days_are_not_mixed_or_swapped(self):
        # Going out on day 2 and back on day 1 would give 4.
        self.assertEqual(max_amount("A", [["B", "A"]], [4.0], [["A", "B"]], [1.0]), 1.0)
        self.assertEqual(max_amount("A", [["A", "B"]], [4.0], [["B", "A"]], [1.0]), 4.0)

    def test_multi_step_return(self):
        self.assertAlmostEqual(
            max_amount("A", [["A", "D"]], [2.0],
                       [["D", "C"], ["C", "B"], ["B", "A"]], [2.0, 2.0, 2.0]), 16.0)

    def test_self_pair_and_repeated_pair(self):
        self.assertAlmostEqual(
            max_amount("A", [["A", "A"], ["A", "B"], ["B", "A"]], [1.0, 2.0, 0.5],
                       [["B", "A"], ["B", "A"]], [3.0, 3.0]), 6.0)

    def test_names_are_case_sensitive(self):
        self.assertEqual(max_amount("A", [["A", "b"]], [2.0], [["B", "A"]], [2.0]), 1.0)

    def test_inputs_are_not_changed(self):
        pairs, rates = [["A", "B"]], [2.0]
        max_amount("A", pairs, rates, pairs, rates)
        self.assertEqual((pairs, rates), ([["A", "B"]], [2.0]))

    def test_long_chain(self):
        n = 20_000
        pairs = [[f"c{i}", f"c{i + 1}"] for i in range(n)]
        rates = [2.0 if i % 2 == 0 else 0.5 for i in range(n)]
        self.assertAlmostEqual(
            max_amount("c0", pairs, rates, [[f"c{n}", "c0"]], [3.0]), 3.0)
        amount, plan = best_plan("c0", pairs, rates, [[f"c{n}", "c0"]], [3.0])
        self.assertAlmostEqual(amount, 3.0)
        self.assertEqual(len(plan), n + 1)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        names = list("ABCDE")
        for _ in range(300):
            p1, r1 = random_consistent_day(rng, names, rng.randint(0, 5))
            p2, r2 = random_consistent_day(rng, names, rng.randint(0, 5))
            every = max_amount_every_start(p1, r1, p2, r2)
            self.assertEqual(set(every), {n for p in p1 + p2 for n in p})
            for start in names:
                want = brute(start, both_ways(p1, r1), both_ways(p2, r2))
                got = max_amount(start, p1, r1, p2, r2)
                self.assertTrue(math.isclose(got, want, rel_tol=1e-9), (got, want))
                self.assertGreaterEqual(got, 1.0)
                if start in every:
                    self.assertTrue(math.isclose(every[start], want, rel_tol=1e-9))


class BadInput(unittest.TestCase):
    def test_bad_days_raise(self):
        bad = [
            ([["A", "B"]], []),
            ([], [1.0]),
            ([["A", "B"]], [0.0]),
            ([["A", "B"]], [-2.0]),
            ([["A", "B"]], [math.nan]),
            ([["A", "B"]], [math.inf]),
            ([["A", "B"]], ["2"]),
            ([["A", "B"]], [True]),
            ([["A", ""]], [2.0]),
            ([["A", 3]], [2.0]),
            ([["A"]], [2.0]),
            ([["A", "B", "C"]], [2.0]),
            (["AB"], [2.0]),
            ([["A", "A"]], [1.5]),
            ([["A", "B"]], [10**400]),
            ([["A", "B"]], [-(10**400)]),
            ([{"A", "B"}], [2.0]),
            ([None], [2.0]),
            ([5], [2.0]),
        ]
        for pairs, rates in bad:
            for function in FUNCTIONS:
                with self.subTest(pairs=pairs, rates=rates, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function("A", pairs, rates, [], [])
                    with self.assertRaises(ValueError):
                        function("A", [], [], pairs, rates)
            with self.assertRaises(ValueError):
                max_amount_many_days("A", [([], []), (pairs, rates)])
            with self.assertRaises(ValueError):
                rates_agree(pairs, rates)
            with self.assertRaises(ValueError):
                max_amount_every_start([], [], pairs, rates)

    def test_bad_start_target_and_tolerance_raise(self):
        for name in ("", None, 0):
            for function in FUNCTIONS:
                with self.assertRaises(ValueError):
                    function(name, [], [], [], [])
        with self.assertRaises(ValueError):
            max_amount_many_days("", [])
        with self.assertRaises(ValueError):
            max_amount_many_days("A", [], "")
        for tolerance in (-1.0, math.nan):
            with self.assertRaises(ValueError):
                rates_agree([], [], tolerance)


class OneWay(unittest.TestCase):
    def test_reverse_is_not_allowed(self):
        self.assertAlmostEqual(
            max_amount_one_way("USD", [["EUR", "USD"]], [0.5], [["USD", "EUR"]], [1.6]), 1.0)

    def test_picks_the_better_route(self):
        self.assertAlmostEqual(
            max_amount_one_way("A", [["A", "C"], ["A", "B"], ["B", "C"]], [3.0, 2.0, 2.0],
                               [["C", "A"]], [0.5]), 2.0)

    def test_endless_gain(self):
        loop = [["A", "B"], ["B", "A"]]
        self.assertEqual(max_amount_one_way("A", loop, [2.0, 0.6], [], []), math.inf)
        self.assertEqual(max_amount_one_way("A", [], [], loop, [2.0, 0.6]), math.inf)

    def test_endless_gain_that_cannot_come_home(self):
        pairs, rates = [["A", "B"], ["B", "C"], ["C", "B"]], [1.0, 2.0, 2.0]
        self.assertAlmostEqual(max_amount_one_way("A", pairs, rates, [], []), 1.0)
        self.assertEqual(max_amount_one_way("A", pairs, rates, [["C", "A"]], [0.001]), math.inf)

    def test_break_even_loops_are_finite(self):
        for rate in (3.0, 7.0, 0.1, 49.0):
            self.assertAlmostEqual(
                max_amount_one_way("A", [["A", "B"], ["B", "A"]], [rate, 1 / rate],
                                   [["B", "A"]], [2 / rate]), 2.0)

    def test_many_large_rates_do_not_overflow_inside(self):
        n = 200
        pairs = [[f"c{i}", f"c{i + 1}"] for i in range(n)][::-1]
        back = [[f"c{i + 1}", f"c{i}"] for i in range(n)]
        got = max_amount_one_way("c0", pairs, [1e6] * n, back, [1e-6] * n)
        self.assertTrue(math.isclose(got, 1.0, rel_tol=1e-9))

    def test_loop_out_of_reach_changes_nothing(self):
        loop, gain = [["X", "Y"], ["Y", "X"], ["X", "A"]], [2.0, 2.0, 1.0]
        self.assertEqual(max_amount_one_way("A", loop, gain, loop, gain), 1.0)

    def test_small_real_gain_in_a_long_loop_is_found(self):
        n = 60  # Every conversion gains 1e-7, and the pairs are listed in the slowest order.
        loop = [[f"c{i}", f"c{(i + 1) % n}"] for i in range(n)][::-1]
        self.assertEqual(max_amount_one_way("c0", loop, [1 + 1e-7] * n, [], []), math.inf)

    def test_gain_size_that_separates_endless_from_break_even(self):
        loop = [["A", "B"], ["B", "A"]]
        self.assertEqual(max_amount_one_way("A", loop, [1 + 1e-8] * 2, [], []), math.inf)
        got = max_amount_one_way("A", loop, [1 + 1e-10] * 2, [], [])
        self.assertTrue(math.isclose(got, 1.0, rel_tol=1e-9))

    def test_longest_simple_route_in_the_slowest_order(self):
        n = 40
        chain = [[f"c{i}", f"c{i + 1}"] for i in range(n)][::-1]
        got = max_amount_one_way("c0", chain, [1.5] * n, [[f"c{n}", "c0"]], [1.0])
        self.assertTrue(math.isclose(got, 1.5**n, rel_tol=1e-9))

    def test_random_against_brute_force(self):
        rng = random.Random(3387)
        names = list("ABCD")
        seen_inf = seen_gain = 0
        for _ in range(1500):
            days = []
            for _ in range(2):
                pairs = [rng.sample(names, 2) for _ in range(rng.randint(0, 5))]
                days.append((pairs, [rng.choice([0.25, 0.5, 1.0, 2.0]) for _ in pairs]))
            want = brute_one_way("A", one_way(*days[0]), one_way(*days[1]))
            got = max_amount_one_way("A", *days[0], *days[1])
            self.assertTrue(math.isclose(got, want, rel_tol=1e-9), (days, got, want))
            seen_inf += want == math.inf
            seen_gain += 1 < want < math.inf
        self.assertGreater(seen_inf, 20)
        self.assertGreater(seen_gain, 20)


class ManyDays(unittest.TestCase):
    def test_no_days(self):
        self.assertEqual(max_amount_many_days("A", []), 1.0)
        self.assertEqual(max_amount_many_days("A", [], "B"), 0.0)

    def test_three_days_and_target(self):
        days = [([["A", "B"]], [2.0]), ([["B", "C"]], [3.0]), ([["C", "A"]], [0.5])]
        self.assertAlmostEqual(max_amount_many_days("A", days), 3.0)
        self.assertAlmostEqual(max_amount_many_days("A", days, "C"), 6.0)
        self.assertAlmostEqual(max_amount_many_days("A", days, "B"), 2.0)
        self.assertEqual(max_amount_many_days("A", days, "Z"), 0.0)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        names = list("ABCD")
        for _ in range(250):
            days = [random_consistent_day(rng, names, rng.randint(0, 4)) for _ in range(3)]
            for target in names:
                want = brute("A", both_ways(*days[0]), both_ways(*days[1]), target)
                got = max_amount_many_days("A", days[:2], target)
                self.assertTrue(math.isclose(got, want, rel_tol=1e-9, abs_tol=0))
                want3 = max(
                    brute("A", both_ways(*days[0]), both_ways(*days[1]), mid)
                    * brute(mid, both_ways(*days[2]), [], target)
                    for mid in names)
                got3 = max_amount_many_days("A", days, target)
                self.assertTrue(math.isclose(got3, want3, rel_tol=1e-9, abs_tol=0))


class Plan(unittest.TestCase):
    def test_example_plan(self):
        amount, plan = best_plan("USD", [["USD", "EUR"], ["EUR", "GBP"]], [2.0, 3.0],
                                 [["GBP", "USD"], ["EUR", "USD"]], [0.25, 0.4])
        self.assertAlmostEqual(amount, 1.5)
        self.assertEqual(plan, [(1, "USD", "EUR"), (1, "EUR", "GBP"), (2, "GBP", "USD")])

    def test_no_gain_means_no_conversions(self):
        self.assertEqual(best_plan("A", [["A", "B"]], [49.0], [["A", "B"]], [49.0]), (1.0, []))
        tiny = 1 + 1e-10  # below the limit of one part in 10**9 in question.md
        self.assertEqual(best_plan("A", [["A", "B"]], [tiny], [["A", "B"]], [1.0]), (1.0, []))
        self.assertEqual(
            best_plan("A", [["A", "B"]], [1.001], [["A", "B"]], [1.0])[1],
            [(1, "A", "B"), (2, "B", "A")])

    def test_random_plans_replay_to_the_answer(self):
        rng = random.Random(8)
        names = list("ABCDE")
        for _ in range(300):
            p1, r1 = random_consistent_day(rng, names, rng.randint(1, 5))
            p2, r2 = random_consistent_day(rng, names, rng.randint(1, 5))
            amount, plan = best_plan("A", p1, r1, p2, r2)
            self.assertTrue(math.isclose(amount, max_amount("A", p1, r1, p2, r2), rel_tol=1e-9))
            tables = {1: both_ways(p1, r1), 2: both_ways(p2, r2)}
            held, at, last_day = 1.0, "A", 1
            for day, source, target in plan:
                self.assertEqual(source, at)
                self.assertGreaterEqual(day, last_day)
                held *= next(r for a, b, r in tables[day] if (a, b) == (source, target))
                at, last_day = target, day
            self.assertEqual(at, "A")
            self.assertTrue(math.isclose(held, amount, rel_tol=1e-9))


class Agreement(unittest.TestCase):
    def test_agree(self):
        self.assertTrue(rates_agree([], []))
        triangle = [["A", "B"], ["B", "C"], ["A", "C"]]
        self.assertTrue(rates_agree(triangle, [2.0, 3.0, 6.0]))
        self.assertFalse(rates_agree(triangle, [2.0, 3.0, 6.1]))
        self.assertTrue(rates_agree(triangle, [2.0, 3.0, 6.1], 0.02))

    def test_second_group_is_checked(self):
        pairs = [["A", "B"], ["C", "D"], ["D", "C"]]
        self.assertFalse(rates_agree(pairs, [2.0, 2.0, 0.6]))
        self.assertTrue(rates_agree(pairs, [2.0, 2.0, 0.5]))


class EveryStart(unittest.TestCase):
    def test_small(self):
        got = max_amount_every_start([["A", "B"]], [2.0], [["B", "A"], ["C", "D"]], [3.0, 5.0])
        self.assertEqual(set(got), set("ABCD"))
        self.assertAlmostEqual(got["A"], 6.0)
        self.assertAlmostEqual(got["B"], 1.0)
        self.assertEqual((got["C"], got["D"]), (1.0, 1.0))
        self.assertEqual(max_amount_every_start([], [], [], []), {})


if __name__ == "__main__":
    unittest.main()
