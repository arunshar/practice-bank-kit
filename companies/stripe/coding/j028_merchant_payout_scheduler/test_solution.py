import random
import unittest

from solution import (
    balances_as_of,
    batch_payouts,
    format_dollars,
    merchant_payouts,
    next_payout_day,
    payouts_with_minimum,
)


def tx(tid, merchant, day, amount):
    return {"id": tid, "merchant": merchant, "day": day, "amount": amount}


def plan(name, first, interval, hold=None):
    row = {"name": name, "first_payout": first, "payout_interval": interval}
    if hold is not None:
        row["hold_days"] = hold
    return row


TRANSACTIONS = [
    tx("t1", "acme", 0, 500),
    tx("t2", "bolt", 3, 200),
    tx("t3", "acme", 7, 300),
    tx("t4", "bolt", 8, 1000),
    tx("t5", "acme", 15, 50),
]
PLAIN = [plan("acme", 5, 5), plan("bolt", 2, 7)]
HOLD = [plan("acme", 5, 5, 3), plan("bolt", 2, 7, 2)]


def dollars(cents):
    """Format with string slices, which is a different method from the solution."""
    digits = str(abs(cents)).rjust(3, "0")
    return ("-" if cents < 0 else "") + digits[:-2] + "." + digits[-2:]


def may_join(payout, day, hold, boundary):
    if boundary == "after":
        return payout > day + hold
    if boundary == "hold_end":
        return payout > day and payout - day >= hold
    return payout - day >= hold


def simulate(transactions, merchants, horizon, boundary="after", minimum=None):
    """Play every calendar day for every merchant."""
    waiting = {m["name"]: [] for m in merchants}
    for row in transactions:
        waiting[row["merchant"]].append(row)
    carry = {m["name"]: [] for m in merchants}
    payouts = []
    for today in range(horizon + 1):
        for m in sorted(merchants, key=lambda m: m["name"]):
            name = m["name"]
            if today < m["first_payout"] or (today - m["first_payout"]) % m["payout_interval"]:
                continue
            joins = [r for r in waiting[name]
                     if may_join(today, r["day"], m.get("hold_days", 0), boundary)]
            waiting[name] = [r for r in waiting[name] if r not in joins]
            carry[name] += joins
            total = sum(r["amount"] for r in carry[name])
            if minimum is None:
                pay = bool(joins)
            else:
                pay = total >= minimum
            if pay:
                payouts.append((today, name, dollars(total), [r["id"] for r in carry[name]]))
                carry[name] = []
    assert not any(waiting.values()), "horizon too small"
    leftover = {n: sum(r["amount"] for r in rows) for n, rows in carry.items()}
    return payouts, {n: v for n, v in leftover.items() if v}


def random_case(rng):
    names = ["a", "b", "c", "B"][: rng.randint(1, 4)]
    merchants = [
        plan(name, rng.randint(0, 9), rng.randint(1, 6),
             rng.randint(0, 8) if rng.random() < 0.7 else None)
        for name in names
    ]
    rng.shuffle(merchants)
    transactions = [
        tx(f"t{i}", rng.choice(names), rng.randint(0, 20), rng.randint(-5, 15))
        for i in range(rng.randint(0, 12))
    ]
    return transactions, merchants


class HelperTest(unittest.TestCase):
    def test_next_payout_day_around_the_boundaries(self):
        got = [next_payout_day(d, 4, 3) for d in range(12)]
        self.assertEqual(got, [4, 4, 4, 4, 7, 7, 7, 10, 10, 10, 13, 13])

    def test_first_payout_on_day_zero(self):
        self.assertEqual([next_payout_day(d, 0, 2) for d in range(4)], [2, 2, 4, 4])

    def test_large_days_are_exact(self):
        self.assertEqual(next_payout_day(10**18 - 1, 0, 10**18), 10**18)
        self.assertEqual(next_payout_day(10**18, 0, 10**18), 2 * 10**18)
        self.assertEqual(next_payout_day(10**18 + 1, 1, 1), 10**18 + 2)

    def test_next_payout_day_bad_values(self):
        for args in [(-1, 0, 1), (0, -1, 1), (0, 0, 0), (0, 0, -2), (1.0, 0, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                next_payout_day(*args)

    def test_format_dollars(self):
        cases = [(0, "0.00"), (5, "0.05"), (50, "0.50"), (99, "0.99"), (100, "1.00"),
                 (123456, "1234.56"), (-5, "-0.05"), (-250, "-2.50"),
                 (10**17 + 1, "1000000000000000.01")]
        for cents, text in cases:
            with self.subTest(cents=cents):
                self.assertEqual(format_dollars(cents), text)
        for bad in (1.5, "3", True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                format_dollars(bad)


class Part1Test(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            batch_payouts(TRANSACTIONS, 7),
            [(7, "7.00", ["t1", "t2"]), (14, "13.00", ["t3", "t4"]), (21, "0.50", ["t5"])])

    def test_empty(self):
        self.assertEqual(batch_payouts([], 7), [])

    def test_merchant_field_is_not_needed(self):
        rows = [{"id": "x", "amount": 9, "day": 0}]
        self.assertEqual(batch_payouts(rows, 4), [(4, "0.09", ["x"])])

    def test_day_before_on_and_after_a_payout_day(self):
        rows = [{"id": f"d{d}", "amount": 100, "day": d} for d in (5, 4, 3, 8)]
        self.assertEqual(
            batch_payouts(rows, 4),
            [(4, "1.00", ["d3"]), (8, "2.00", ["d5", "d4"]), (12, "1.00", ["d8"])])

    def test_interval_of_one(self):
        rows = [{"id": "x", "amount": 1, "day": 0}, {"id": "y", "amount": 2, "day": 1}]
        self.assertEqual(batch_payouts(rows, 1), [(1, "0.01", ["x"]), (2, "0.02", ["y"])])

    def test_zero_and_negative_totals_are_reported(self):
        rows = [tx("a", "m", 1, 5), tx("b", "m", 2, -5), tx("c", "m", 3, -5)]
        self.assertEqual(batch_payouts(rows, 3), [(3, "0.00", ["a", "b"]), (6, "-0.05", ["c"])])

    def test_bad_input(self):
        for interval in (0, -1, 2.0, True, "3"):
            with self.subTest(interval=interval), self.assertRaises(ValueError):
                batch_payouts([], interval)
        good = {"id": "x", "amount": 5, "day": 1}
        for change in [{"day": -1}, {"id": ""}, {"id": None}, {"day": 1.5},
                       {"amount": 5.0}, {"day": True}, {"amount": False}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                batch_payouts([{**good, **change}], 3)
        for key in good:
            row = {k: v for k, v in good.items() if k != key}
            with self.subTest(missing=key), self.assertRaises(ValueError):
                batch_payouts([row], 3)
        with self.assertRaises(ValueError):
            batch_payouts([good, good], 3)

    def test_random(self):
        rng = random.Random(28)
        for _ in range(300):
            transactions, _ = random_case(rng)
            interval = rng.randint(1, 9)
            one = [{**row, "merchant": "all"} for row in transactions]
            expected, _ = simulate(one, [plan("all", interval, interval)], 40)
            self.assertEqual(
                batch_payouts(transactions, interval),
                [(day, text, ids) for day, _, text, ids in expected])


class Part2And3Test(unittest.TestCase):
    def test_example_part_2(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, PLAIN),
            [(5, "acme", "5.00", ["t1"]), (9, "bolt", "12.00", ["t2", "t4"]),
             (10, "acme", "3.00", ["t3"]), (20, "acme", "0.50", ["t5"])])

    def test_example_part_3(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, HOLD),
            [(5, "acme", "5.00", ["t1"]), (9, "bolt", "2.00", ["t2"]),
             (15, "acme", "3.00", ["t3"]), (16, "bolt", "10.00", ["t4"]),
             (20, "acme", "0.50", ["t5"])])

    def test_variant_a_example(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, HOLD, boundary="hold_end"),
            [(5, "acme", "5.00", ["t1"]), (9, "bolt", "2.00", ["t2"]),
             (10, "acme", "3.00", ["t3"]), (16, "bolt", "10.00", ["t4"]),
             (20, "acme", "0.50", ["t5"])])

    def test_variant_b_example(self):
        self.assertEqual(
            merchant_payouts(TRANSACTIONS, PLAIN, boundary="same_day"),
            [(5, "acme", "5.00", ["t1"]), (9, "bolt", "12.00", ["t2", "t4"]),
             (10, "acme", "3.00", ["t3"]), (15, "acme", "0.50", ["t5"])])

    def test_first_payout_boundary(self):
        rows = [tx("p", "a", 3, 1), tx("q", "a", 4, 10), tx("r", "a", 5, 100)]
        self.assertEqual(
            merchant_payouts(rows, [plan("a", 4, 10)]),
            [(4, "a", "0.01", ["p"]), (14, "a", "1.10", ["q", "r"])])

    def test_hold_boundary_for_every_reading(self):
        # The payout days are 5, 10 and 15, and the hold is 3.
        merchants = [plan("a", 5, 5, 3)]
        days = {"after": {1: 5, 2: 10, 3: 10}, "hold_end": {1: 5, 2: 5, 3: 10},
                "same_day": {1: 5, 2: 5, 3: 10}}
        for boundary, table in days.items():
            for day, payout in table.items():
                with self.subTest(boundary=boundary, day=day):
                    self.assertEqual(
                        merchant_payouts([tx("x", "a", day, 7)], merchants, boundary),
                        [(payout, "a", "0.07", ["x"])])

    def test_hold_longer_than_several_intervals(self):
        # The payout days are 3, 5, 7, 9 and 11, and the hold is 7.
        merchants = [plan("a", 3, 2, 7)]
        rows = [tx("x", "a", 2, 100), tx("y", "a", 1, 10), tx("z", "a", 0, 1)]
        self.assertEqual(
            merchant_payouts(rows, merchants), [(9, "a", "0.11", ["y", "z"]), (11, "a", "1.00", ["x"])])
        self.assertEqual(
            merchant_payouts(rows, merchants, "hold_end"),
            [(7, "a", "0.01", ["z"]), (9, "a", "1.10", ["x", "y"])])

    def test_hold_end_keeps_the_same_day_rule(self):
        for hold in (0, 1):
            rows = [tx("x", "a", 5, 7)]
            expected = {0: {"after": 10, "hold_end": 10, "same_day": 5},
                        1: {"after": 10, "hold_end": 10, "same_day": 10}}[hold]
            for boundary, payout in expected.items():
                with self.subTest(hold=hold, boundary=boundary):
                    got = merchant_payouts(rows, [plan("a", 5, 5, hold)], boundary)
                    self.assertEqual(got[0][0], payout)

    def test_same_day_on_day_zero(self):
        self.assertEqual(
            merchant_payouts([tx("x", "a", 0, 7)], [plan("a", 0, 4)], "same_day"),
            [(0, "a", "0.07", ["x"])])

    def test_same_payout_day_sorts_by_name(self):
        rows = [tx("1", "b", 1, 1), tx("2", "a", 1, 2), tx("3", "B", 1, 3), tx("4", "a", 11, 4)]
        merchants = [plan(m, 2, 10) for m in "baB"]
        self.assertEqual(
            merchant_payouts(rows, merchants),
            [(2, "B", "0.03", ["3"]), (2, "a", "0.02", ["2"]), (2, "b", "0.01", ["1"]),
             (12, "a", "0.04", ["4"])])

    def test_ids_keep_the_input_order(self):
        rows = [tx("z", "a", 3, 1), tx("m", "a", 1, 1), tx("b", "a", 2, 1)]
        self.assertEqual(
            merchant_payouts(rows, [plan("a", 4, 4)]), [(4, "a", "0.03", ["z", "m", "b"])])

    def test_merchant_without_transactions(self):
        self.assertEqual(merchant_payouts([], PLAIN), [])
        self.assertEqual(merchant_payouts([], []), [])

    def test_accepts_generators_and_large_days(self):
        rows = (row for row in [tx("x", "a", 10**12, 7)])
        merchants = (row for row in [plan("a", 0, 1, 10**12)])
        self.assertEqual(
            merchant_payouts(rows, merchants), [(2 * 10**12 + 1, "a", "0.07", ["x"])])

    def test_bad_merchants(self):
        good = plan("a", 1, 1)
        bad = [
            {"name": "a", "first_payout": 1},
            {"first_payout": 1, "payout_interval": 1},
            {**good, "hold_day": 2},
            {**good, "first_payout": -1},
            {**good, "payout_interval": 0},
            {**good, "payout_interval": 1.0},
            {**good, "hold_days": -1},
            {**good, "name": ""},
        ]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(ValueError):
                merchant_payouts([], [row])
        with self.assertRaises(ValueError):
            merchant_payouts([], [good, good])

    def test_bad_rows_and_boundary(self):
        for row in [tx("x", "zeta", 1, 1), tx("x", "acme", -1, 1), tx("x", "acme", 1, 1.5),
                    tx("x", "", 1, 1), {"id": "x", "amount": 1, "day": 1}]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                merchant_payouts([row], PLAIN)
        with self.assertRaises(ValueError):
            merchant_payouts([tx("x", "acme", 1, 1), tx("x", "bolt", 2, 2)], PLAIN)
        with self.assertRaises(ValueError):
            merchant_payouts([], PLAIN, boundary="before")

    def test_random_against_simulation(self):
        rng = random.Random(2828)
        for _ in range(300):
            transactions, merchants = random_case(rng)
            for boundary in ("after", "hold_end", "same_day"):
                expected, _ = simulate(transactions, merchants, 45, boundary)
                self.assertEqual(
                    merchant_payouts(transactions, merchants, boundary), expected)


class BalancesTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            balances_as_of(TRANSACTIONS, HOLD, 15),
            {"acme": (800, 0, 50), "bolt": (200, 1000, 0)})

    def test_money_moves_through_the_states(self):
        merchants = [plan("a", 6, 6, 2)]
        got = [balances_as_of([tx("x", "a", 1, 9)], merchants, d)["a"] for d in range(8)]
        self.assertEqual(
            got,
            [(0, 0, 0), (0, 0, 9), (0, 0, 9), (0, 9, 0), (0, 9, 0), (0, 9, 0),
             (9, 0, 0), (9, 0, 0)])

    def test_transaction_on_a_payout_day_is_not_paid_that_day(self):
        rows = [tx("x", "a", 5, 9)]
        merchants = [plan("a", 5, 5)]
        self.assertEqual(balances_as_of(rows, merchants, 5), {"a": (0, 9, 0)})
        self.assertEqual(balances_as_of(rows, merchants, 10), {"a": (9, 0, 0)})

    def test_later_transactions_and_idle_merchants(self):
        self.assertEqual(
            balances_as_of([tx("x", "acme", 4, 1)], PLAIN, 3), {"acme": (0, 0, 0), "bolt": (0, 0, 0)})

    def test_bad_input(self):
        for rows, day in [([], -1), ([tx("x", "zeta", 50, 1)], 3), ([tx("x", "acme", -1, 1)], 3)]:
            with self.subTest(rows=rows, day=day), self.assertRaises(ValueError):
                balances_as_of(rows, PLAIN, day)

    def test_random(self):
        rng = random.Random(5)
        for _ in range(300):
            transactions, merchants = random_case(rng)
            day = rng.randint(0, 35)
            payout_of = {tid: when for when, _, _, ids in
                         simulate(transactions, merchants, 45)[0] for tid in ids}
            expected = {}
            for m in merchants:
                sums = [0, 0, 0]
                for r in transactions:
                    if r["merchant"] != m["name"] or r["day"] > day:
                        continue
                    if day - r["day"] < m.get("hold_days", 0):
                        sums[2] += r["amount"]
                    else:
                        sums[0 if payout_of[r["id"]] <= day else 1] += r["amount"]
                expected[m["name"]] = tuple(sums)
            self.assertEqual(balances_as_of(transactions, merchants, day), expected)


class MinimumTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            payouts_with_minimum(TRANSACTIONS, PLAIN, 350),
            ([(5, "acme", "5.00", ["t1"]), (9, "bolt", "12.00", ["t2", "t4"]),
              (20, "acme", "3.50", ["t3", "t5"])], {}))

    def test_carried_ids_come_first_even_when_they_are_later_in_the_input(self):
        rows = [tx("late", "a", 9, 40), tx("early", "a", 1, 30), tx("b1", "b", 1, 90)]
        merchants = [plan("a", 5, 5, 2), plan("b", 5, 5)]
        self.assertEqual(
            payouts_with_minimum(rows, merchants, 70),
            ([(5, "b", "0.90", ["b1"]), (15, "a", "0.70", ["early", "late"])], {}))
        self.assertEqual(
            payouts_with_minimum(rows, merchants, 71), ([(5, "b", "0.90", ["b1"])], {"a": 70}))

    def test_one_cent_short(self):
        self.assertEqual(
            payouts_with_minimum(TRANSACTIONS, PLAIN, 351),
            ([(5, "acme", "5.00", ["t1"]), (9, "bolt", "12.00", ["t2", "t4"])], {"acme": 350}))

    def test_negative_balance_carries(self):
        merchants = [plan("a", 1, 1)]
        rows = [tx("p", "a", 1, -30), tx("q", "a", 2, 20), tx("r", "a", 3, 15)]
        self.assertEqual(
            payouts_with_minimum(rows, merchants, 1), ([(4, "a", "0.05", ["p", "q", "r"])], {}))
        self.assertEqual(payouts_with_minimum(rows[:2], merchants, 1), ([], {"a": -10}))

    def test_zero_balance_is_not_leftover(self):
        rows = [tx("p", "a", 1, 5), tx("q", "a", 2, -5)]
        self.assertEqual(payouts_with_minimum(rows, [plan("a", 1, 1)], 9), ([], {}))

    def test_bad_minimum(self):
        for minimum in (0, -1, 1.0):
            with self.subTest(minimum=minimum), self.assertRaises(ValueError):
                payouts_with_minimum([], PLAIN, minimum)

    def test_random_against_simulation(self):
        rng = random.Random(99)
        for _ in range(300):
            transactions, merchants = random_case(rng)
            minimum = rng.randint(1, 25)
            got_payouts, got_left = payouts_with_minimum(transactions, merchants, minimum)
            payouts, left = simulate(transactions, merchants, 45, minimum=minimum)
            # Both lists hold the same ids, and the simulation joins them in the same order.
            self.assertEqual(got_payouts, payouts)
            self.assertEqual(got_left, left)


if __name__ == "__main__":
    unittest.main()
