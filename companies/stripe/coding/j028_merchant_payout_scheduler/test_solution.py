import random
import unittest

from solution import (
    balances_as_of,
    batch_payouts,
    merchant_payouts,
    next_payout_day,
    payouts_with_minimum,
)

TRANSACTIONS = [
    ("acme", 0, 500),
    ("bolt", 3, 200),
    ("acme", 7, 300),
    ("bolt", 8, 1000),
    ("acme", 15, 50),
]
PLAIN = {
    "acme": {"first_payout": 5, "interval": 5},
    "bolt": {"first_payout": 2, "interval": 7},
}
HOLD = {
    "acme": {"first_payout": 5, "interval": 5, "hold_days": 2},
    "bolt": {"first_payout": 2, "interval": 7, "hold_days": 2},
}


def slow_day(day, first, interval, strict=False):
    """Walk the timetable one payout at a time."""
    payout = first
    while payout < day or (strict and payout == day):
        payout += interval
    return payout


def simulate(transactions, schedules, horizon, minimum=None, same_day=True):
    """Play every calendar day for every merchant."""
    payouts, leftover = [], {}
    for merchant in sorted(schedules):
        s = schedules[merchant]
        waiting = [(d + s.get("hold_days", 0), a)
                   for m, d, a in transactions if m == merchant]
        carry = 0
        payout = s["first_payout"]
        while payout <= horizon:
            joins = [a for e, a in waiting if e < payout or (same_day and e == payout)]
            waiting = [(e, a) for e, a in waiting
                       if not (e < payout or (same_day and e == payout))]
            carry += sum(joins)
            if minimum is None:
                if joins:
                    payouts.append((merchant, payout, carry))
                carry = 0
            elif carry >= minimum:
                payouts.append((merchant, payout, carry))
                carry = 0
            payout += s["interval"]
        assert not waiting, "horizon too small"
        if carry:
            leftover[merchant] = carry
    return payouts, leftover


def random_case(rng):
    names = ["a", "b", "c", "B"][: rng.randint(1, 4)]
    schedules = {}
    for name in names:
        s = {"first_payout": rng.randint(0, 9), "interval": rng.randint(1, 6)}
        if rng.random() < 0.7:
            s["hold_days"] = rng.randint(0, 8)
        schedules[name] = s
    transactions = [
        (rng.choice(names), rng.randint(0, 20), rng.randint(-5, 15))
        for _ in range(rng.randint(0, 12))
    ]
    return transactions, schedules


class NextPayoutDayTest(unittest.TestCase):
    def test_around_the_boundaries(self):
        got = [next_payout_day(d, 4, 3) for d in range(12)]
        self.assertEqual(got, [4, 4, 4, 4, 4, 7, 7, 7, 10, 10, 10, 13])

    def test_first_payout_on_day_zero(self):
        self.assertEqual([next_payout_day(d, 0, 2) for d in range(4)], [0, 2, 2, 4])

    def test_large_days_are_exact(self):
        self.assertEqual(next_payout_day(10**18 + 1, 0, 10**18), 2 * 10**18)
        self.assertEqual(next_payout_day(10**18 + 1, 1, 1), 10**18 + 1)

    def test_bad_values(self):
        for args in [(-1, 0, 1), (0, -1, 1), (0, 0, 0), (0, 0, -2), (1.0, 0, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                next_payout_day(*args)


class Part1Test(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            batch_payouts(TRANSACTIONS, 7), [(7, 1000), (14, 1000), (21, 50)])

    def test_empty(self):
        self.assertEqual(batch_payouts([], 7), [])

    def test_day_zero_waits_for_first_payout(self):
        self.assertEqual(batch_payouts([("a", 0, 9)], 4), [(4, 9)])
        self.assertEqual(batch_payouts([("a", 0, 9), ("a", 1, 1)], 1), [(1, 10)])

    def test_payout_day_and_next_day(self):
        self.assertEqual(
            batch_payouts([("a", 5, 2), ("a", 4, 1), ("b", 4, 3)], 4),
            [(4, 4), (8, 2)])

    def test_zero_total_is_reported(self):
        self.assertEqual(batch_payouts([("a", 1, 5), ("b", 2, -5)], 3), [(3, 0)])

    def test_duplicates_count_twice(self):
        self.assertEqual(batch_payouts([("a", 1, 5)] * 2, 3), [(3, 10)])

    def test_bad_input(self):
        for interval in (0, -1, 2.0, True, "3"):
            with self.subTest(interval=interval), self.assertRaises(ValueError):
                batch_payouts([], interval)
        for row in [("a", -1, 5), ("", 1, 5), (None, 1, 5), ("a", 1.5, 5),
                    ("a", 1, 5.0), ("a", True, 5), ("a", 1, False)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                batch_payouts([row], 3)

    def test_random(self):
        rng = random.Random(28)
        for _ in range(400):
            transactions, _ = random_case(rng)
            interval = rng.randint(1, 9)
            expected = {}
            for _, day, amount in transactions:
                key = slow_day(day, interval, interval)
                expected[key] = expected.get(key, 0) + amount
            self.assertEqual(
                batch_payouts(transactions, interval), sorted(expected.items()))


class Part2And3Test(unittest.TestCase):
    def test_example_part_2(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, PLAIN),
            [("acme", 5, 500), ("acme", 10, 300), ("acme", 15, 50),
             ("bolt", 9, 1200)])

    def test_example_part_3(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, HOLD),
            [("acme", 5, 500), ("acme", 10, 300), ("acme", 20, 50),
             ("bolt", 9, 200), ("bolt", 16, 1000)])

    def test_variant_payout_day_excluded(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, PLAIN, same_day=False),
            [("acme", 5, 500), ("acme", 10, 300), ("acme", 20, 50),
             ("bolt", 9, 1200)])

    def test_first_payout_boundary(self):
        rows = [("a", 3, 1), ("a", 4, 10), ("a", 5, 100)]
        plan = {"a": {"first_payout": 4, "interval": 10}}
        self.assertEqual(merchant_payouts(rows, plan), [("a", 4, 11), ("a", 14, 100)])
        self.assertEqual(
            merchant_payouts(rows, plan, same_day=False),
            [("a", 4, 1), ("a", 14, 110)])

    def test_hold_ends_on_payout_day(self):
        rows = [("a", 2, 1), ("a", 3, 10)]
        plan = {"a": {"first_payout": 5, "interval": 5, "hold_days": 3}}
        self.assertEqual(merchant_payouts(rows, plan), [("a", 5, 1), ("a", 10, 10)])

    def test_days_sort_as_numbers_and_names_as_strings(self):
        rows = [("b", 10, 1), ("b", 9, 2), ("a", 100, 3), ("B", 1, 4)]
        plan = {m: {"first_payout": 0, "interval": 1} for m in "abB"}
        self.assertEqual(
            merchant_payouts(rows, plan),
            [("B", 1, 4), ("a", 100, 3), ("b", 9, 2), ("b", 10, 1)])

    def test_merchant_without_transactions(self):
        self.assertEqual(merchant_payouts([], PLAIN), [])
        self.assertEqual(merchant_payouts([], {}), [])

    def test_accepts_a_generator_and_large_days(self):
        plan = {"a": {"first_payout": 0, "interval": 1, "hold_days": 10**12}}
        self.assertEqual(
            merchant_payouts((row for row in [("a", 10**12, 7)]), plan),
            [("a", 2 * 10**12, 7)])

    def test_hold_that_ends_at_the_first_payout(self):
        plan = {"a": {"first_payout": 4, "interval": 3, "hold_days": 4}}
        rows = [("a", 0, 1), ("a", 1, 10), ("a", 3, 100), ("a", 4, 1000)]
        self.assertEqual(merchant_payouts(rows, plan), [("a", 4, 1), ("a", 7, 110), ("a", 10, 1000)])
        self.assertEqual(merchant_payouts(rows, plan, same_day=False),
                         [("a", 7, 11), ("a", 10, 1100)])

    def test_bad_schedules(self):
        bad = [
            {"first_payout": 1},
            {"interval": 1},
            {"first_payout": 1, "interval": 1, "hold_day": 2},
            {"first_payout": -1, "interval": 1},
            {"first_payout": 1, "interval": 0},
            {"first_payout": 1, "interval": 1, "hold_days": -1},
            {"first_payout": 1, "interval": 1.0},
        ]
        for schedule in bad:
            with self.subTest(schedule=schedule), self.assertRaises(ValueError):
                merchant_payouts([], {"a": schedule})
        with self.assertRaises(ValueError):
            merchant_payouts([], {"": {"first_payout": 1, "interval": 1}})

    def test_unknown_merchant_and_bad_row(self):
        for row in [("zeta", 1, 1), ("acme", -1, 1), ("acme", 1, 1.5)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                merchant_payouts([row], PLAIN)

    def test_random_against_simulation(self):
        rng = random.Random(2828)
        for _ in range(600):
            transactions, schedules = random_case(rng)
            for same_day in (True, False):
                expected, _ = simulate(transactions, schedules, 60, same_day=same_day)
                self.assertEqual(
                    merchant_payouts(transactions, schedules, same_day), expected)


class BalancesTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            balances_as_of(TRANSACTIONS, HOLD, 9),
            {"acme": (500, 300, 0), "bolt": (200, 0, 1000)})

    def test_money_moves_through_the_states(self):
        plan = {"a": {"first_payout": 6, "interval": 6, "hold_days": 2}}
        got = [balances_as_of([("a", 1, 9)], plan, d)["a"] for d in range(8)]
        self.assertEqual(
            got,
            [(0, 0, 0), (0, 0, 9), (0, 0, 9), (0, 9, 0), (0, 9, 0), (0, 9, 0),
             (9, 0, 0), (9, 0, 0)])

    def test_transaction_after_the_day_is_not_held(self):
        plan = {"a": {"first_payout": 0, "interval": 5, "hold_days": 1}}
        rows = [("a", 4, 1), ("a", 5, 10), ("a", 6, 100)]
        self.assertEqual(balances_as_of(rows, plan, 5), {"a": (1, 0, 10)})
        self.assertEqual(balances_as_of(rows, plan, 0), {"a": (0, 0, 0)})

    def test_merchant_without_transactions(self):
        self.assertEqual(
            balances_as_of([], PLAIN, 3), {"acme": (0, 0, 0), "bolt": (0, 0, 0)})

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            balances_as_of([], PLAIN, -1)
        with self.assertRaises(ValueError):
            balances_as_of([("zeta", 50, 1)], PLAIN, 3)
        with self.assertRaises(ValueError):
            balances_as_of([("acme", -1, 1)], PLAIN, 3)

    def test_random(self):
        rng = random.Random(5)
        for _ in range(500):
            transactions, schedules = random_case(rng)
            day = rng.randint(0, 35)
            expected = {}
            for m, s in schedules.items():
                seen = [(d + s.get("hold_days", 0), a)
                        for n, d, a in transactions if n == m and d <= day]
                held = sum(a for e, a in seen if e > day)
                paid = sum(a for e, a in seen
                           if slow_day(e, s["first_payout"], s["interval"]) <= day)
                expected[m] = (paid, sum(a for _, a in seen) - held - paid, held)
            self.assertEqual(balances_as_of(transactions, schedules, day), expected)


class MinimumTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            payouts_with_minimum(TRANSACTIONS, PLAIN, 350),
            ([("acme", 5, 500), ("acme", 15, 350), ("bolt", 9, 1200)], {}))

    def test_one_cent_short(self):
        self.assertEqual(
            payouts_with_minimum(TRANSACTIONS, PLAIN, 351),
            ([("acme", 5, 500), ("bolt", 9, 1200)], {"acme": 350}))

    def test_negative_balance_carries(self):
        plan = {"a": {"first_payout": 1, "interval": 1}}
        rows = [("a", 1, -30), ("a", 2, 20), ("a", 3, 15)]
        self.assertEqual(payouts_with_minimum(rows, plan, 1), ([("a", 3, 5)], {}))
        self.assertEqual(payouts_with_minimum(rows[:2], plan, 1), ([], {"a": -10}))

    def test_zero_balance_is_not_leftover(self):
        plan = {"a": {"first_payout": 1, "interval": 1}}
        self.assertEqual(
            payouts_with_minimum([("a", 1, 5), ("a", 2, -5)], plan, 9), ([], {}))

    def test_bad_minimum(self):
        for minimum in (0, -1, 1.0):
            with self.subTest(minimum=minimum), self.assertRaises(ValueError):
                payouts_with_minimum([], PLAIN, minimum)

    def test_random_against_simulation(self):
        rng = random.Random(99)
        for _ in range(600):
            transactions, schedules = random_case(rng)
            minimum = rng.randint(1, 25)
            self.assertEqual(
                payouts_with_minimum(transactions, schedules, minimum),
                simulate(transactions, schedules, 60, minimum=minimum))


if __name__ == "__main__":
    unittest.main()
