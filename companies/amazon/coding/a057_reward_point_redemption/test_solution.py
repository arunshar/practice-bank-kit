import random
import unittest
from decimal import Decimal
from fractions import Fraction
from itertools import product

from solution import RewardProgram, redeem_points, redeem_points_exactly

SOURCE_PROGRAMS = [
    ("airline", 36000, "0.012"),
    ("store", 12000, "0.009"),
    ("credit_card", 25000, "0.0085"),
]


def build(rows):
    return [RewardProgram(*row) for row in rows]


def brute_force(target, rows, exact):
    """Try every allocation and return the fewest total points, or None."""
    goal = Fraction(target)
    rates = [Fraction(rate) for _, _, rate in rows]
    fewest = None
    for counts in product(*(range(balance + 1) for _, balance, _ in rows)):
        worth = sum(c * r for c, r in zip(counts, rates))
        if worth == goal or (worth > goal and not exact):
            if fewest is None or sum(counts) < fewest:
                fewest = sum(counts)
    return fewest


class RedemptionCase(unittest.TestCase):
    def check(self, function, target, rows, expected_total):
        """Any allocation with the right total passes, because ties are free."""
        plan = function(target, build(rows))
        if expected_total is None:
            self.assertIsNone(plan)
            return None
        self.assertIsNotNone(plan)
        self.assertEqual(set(plan), {name for name, _, _ in rows})
        worth = Fraction(0)
        for name, balance, rate in rows:
            self.assertIsInstance(plan[name], int)
            self.assertGreaterEqual(plan[name], 0)
            self.assertLessEqual(plan[name], balance)
            worth += plan[name] * Fraction(rate)
        if function is redeem_points_exactly:
            self.assertEqual(worth, Fraction(target))
        else:
            self.assertGreaterEqual(worth, Fraction(target))
        self.assertEqual(sum(plan.values()), expected_total)
        return plan


class TestOverpaymentAllowed(RedemptionCase):
    def test_source_input(self):
        plan = self.check(redeem_points, "168", SOURCE_PROGRAMS, 14000)
        self.assertEqual(plan, {"airline": 14000, "store": 0, "credit_card": 0})

    def test_best_balance_runs_out(self):
        # Several splits of the last 7556 points work, so only the total is fixed.
        plan = self.check(redeem_points, "500", SOURCE_PROGRAMS, 43556)
        self.assertEqual(plan["airline"], 36000)

    def test_input_order_does_not_matter(self):
        self.check(redeem_points, "500", SOURCE_PROGRAMS[::-1], 43556)

    def test_forced_overpayment(self):
        self.check(redeem_points, "0.06", [("a", 4, "0.05"), ("b", 4, "0.02")], 2)

    def test_whole_wallet_and_just_above(self):
        # 432 + 108 + 212.5 = 752.5
        self.check(redeem_points, "752.5", SOURCE_PROGRAMS, 73000)
        self.check(redeem_points, "752.5001", SOURCE_PROGRAMS, None)
        self.check(redeem_points, "752.51", SOURCE_PROGRAMS, None)

    def test_equal_rates_any_split(self):
        self.check(redeem_points, "0.05", [("a", 3, "0.01"), ("b", 3, "0.01")], 5)

    def test_floating_point_trap(self):
        self.check(redeem_points, "0.07", [("a", 100, "0.01")], 7)
        self.check(redeem_points, "0.3", [("a", 1, "0.1"), ("b", 2, "0.1")], 3)

    def test_tiny_shortfall_needs_one_more_point(self):
        self.check(redeem_points, "1.0000000000000000000001", [("a", 5, "1")], 2)

    def test_zero_target_and_empty_list(self):
        self.check(redeem_points, 0, SOURCE_PROGRAMS, 0)
        self.assertEqual(redeem_points(0, []), {})
        self.assertIsNone(redeem_points("0.01", []))

    def test_zero_balance_is_skipped(self):
        self.check(redeem_points, 2, [("a", 0, 5), ("b", 2, 1)], 2)

    def test_amount_types_agree(self):
        for target, rate in [("1", "0.25"), (1, Decimal("0.25")), (Fraction(1), Fraction(1, 4))]:
            self.check(redeem_points, target, [("a", 9, rate)], 4)
            self.check(redeem_points_exactly, target, [("a", 9, rate)], 4)

    def test_huge_balances_and_amounts(self):
        rows = [("low", 10**9, "0.0001"), ("high", 10**9, "0.0003")]
        self.check(redeem_points, "300000.0001", rows, 10**9 + 1)
        self.check(redeem_points, "400000", rows, 2 * 10**9)
        self.check(redeem_points, "400000.00000001", rows, None)

    def test_many_programs(self):
        rows = [(f"p{i}", 1, i + 1) for i in range(20000)]
        # The three best points are worth 20000 + 19999 + 19998 = 59997.
        self.check(redeem_points, 59997, rows, 3)
        self.check(redeem_points, 59998, rows, 4)


class TestExactCoverage(RedemptionCase):
    def test_source_input(self):
        self.check(redeem_points_exactly, "168", SOURCE_PROGRAMS, 14000)

    def test_exact_needs_more_points(self):
        self.check(redeem_points_exactly, "0.06", [("a", 4, "0.05"), ("b", 4, "0.02")], 3)

    def test_enough_value_but_no_exact_sum(self):
        rows = [("a", 4, "0.05"), ("b", 2, "0.02")]
        self.check(redeem_points, "0.06", rows, 2)
        self.check(redeem_points_exactly, "0.06", rows, None)

    def test_balance_limit_is_inclusive(self):
        self.check(redeem_points_exactly, 6, [("a", 3, 2)], 3)
        self.check(redeem_points_exactly, 6, [("a", 2, 2), ("b", 9, 1)], 4)
        self.check(redeem_points_exactly, 6, [("a", 2, 2)], None)

    def test_target_not_a_multiple_of_the_unit(self):
        self.check(redeem_points_exactly, "0.05", [("a", 9, "0.02"), ("b", 9, "0.04")], None)

    def test_fractional_cents_are_kept(self):
        self.check(redeem_points_exactly, "0.03", [("a", 9, "0.015")], 2)
        self.check(redeem_points_exactly, "0.02", [("a", 9, "0.015")], None)

    def test_zero_target_and_empty_list(self):
        self.check(redeem_points_exactly, 0, SOURCE_PROGRAMS, 0)
        self.assertEqual(redeem_points_exactly(0, []), {})
        self.assertIsNone(redeem_points_exactly(1, []))

    def test_exact_answer_may_leave_the_best_rate_unused(self):
        # Every point of "a" leaves an odd amount that nothing else can pay.
        self.check(redeem_points_exactly, 12, [("a", 1, 7), ("b", 9, 2)], 6)
        # Two programs must stop one point short of their balances.
        self.check(redeem_points_exactly, 23, [("a", 3, 7), ("b", 4, 3), ("c", 1, 1)], 5)

    def test_one_unit_target_needs_every_unit(self):
        self.check(redeem_points_exactly, 7, [("a", 4, 1), ("b", 3, 1), ("c", 9, 8)], 7)
        self.check(redeem_points_exactly, 7, [("a", 3, 1), ("b", 3, 1), ("c", 9, 8)], None)

    def test_equal_rates(self):
        self.check(redeem_points_exactly, 5, [("a", 3, 1), ("b", 3, 1)], 5)


class TestRandomized(RedemptionCase):
    def test_against_brute_force(self):
        rng = random.Random(57)
        failures = {redeem_points: 0, redeem_points_exactly: 0}
        for _ in range(1500):
            rows = [
                (f"p{i}", rng.randint(0, 5), Fraction(rng.randint(1, 12), rng.choice([1, 2, 10])))
                for i in range(rng.randint(0, 4))
            ]
            target = Fraction(rng.randint(0, 80), rng.choice([1, 2, 5, 10]))
            for function in failures:
                expected = brute_force(target, rows, function is redeem_points_exactly)
                failures[function] += expected is None
                self.check(function, target, rows, expected)
        # The mix must hold both outcomes, or the test would show little.
        for count in failures.values():
            self.assertTrue(100 < count < 1400)


class TestValidation(unittest.TestCase):
    def assert_rejected(self, target, rows):
        for function in (redeem_points, redeem_points_exactly):
            with self.subTest(function=function.__name__, target=target, rows=rows):
                with self.assertRaises(ValueError):
                    function(target, build(rows))

    def test_bad_target(self):
        bad = [-1, "-1", "", "$5", "1e3", " 1", "\u0663", "1/3", 1.5, True, None,
               Decimal("NaN"), Decimal("Infinity"), Decimal("-0.01")]
        for target in bad:
            self.assert_rejected(target, [("a", 1, 1)])

    def test_bad_balance(self):
        for balance in [-1, 1.0, "3", True, None]:
            self.assert_rejected(1, [("a", balance, 1)])

    def test_bad_rate(self):
        for rate in [0, "0.0", -1, 0.01, "abc", None, Decimal("NaN")]:
            self.assert_rejected(1, [("a", 1, rate)])

    def test_bad_names(self):
        self.assert_rejected(1, [("a", 1, 1), ("a", 1, 2)])
        self.assert_rejected(1, [("", 1, 1)])
        self.assert_rejected(1, [(7, 1, 1)])

    def test_zero_target_still_validates(self):
        self.assert_rejected(0, [("a", -1, 1)])

    def test_input_is_not_changed(self):
        programs = build(SOURCE_PROGRAMS[::-1])
        before = list(programs)
        redeem_points("500", programs)
        redeem_points_exactly("0.6", programs)
        self.assertEqual(programs, before)


if __name__ == "__main__":
    unittest.main()
