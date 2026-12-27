"""Tests for bank entry i002."""

import copy
import random
import unittest
from itertools import permutations

from solution import (
    MAX_UNSETTLED_PEOPLE,
    ExpenseGroup,
    net_balances,
    settle,
    settle_minimum,
)


def bill(payer, amount, *payees):
    return {"payer": payer, "amount": amount, "payees": list(payees)}


SOURCE_EXAMPLE = [
    bill("Alice", 4000, "Bob", "Alice", "Charlie", "Daisy"),
    bill("Charlie", 2000, "Alice", "Charlie"),
]


def slow_balances(transactions):
    """Independent count that hands out each bill one unit at a time."""
    totals = {}
    for t in transactions:
        totals.setdefault(t["payer"], 0)
        for name in t["payees"]:
            totals.setdefault(name, 0)
        for unit in range(t["amount"]):
            totals[t["payer"]] += 1
            totals[t["payees"][unit % len(t["payees"])]] -= 1
    return totals


def bills_for(values):
    """Build bills through a hub so that person i ends with values[i]."""
    bills = []
    for i, value in enumerate(values):
        if value > 0:
            bills.append(bill(f"p{i}", value, "hub"))
        elif value < 0:
            bills.append(bill("hub", -value, f"p{i}"))
    return bills


def brute_by_search(values):
    """Breadth-first search over real paybacks, with any pair and amount."""
    start = tuple(values)
    bound = sum(value for value in start if value > 0)
    frontier, seen, steps = {start}, {start}, 0
    while True:
        if any(not any(state) for state in frontier):
            return steps
        following = set()
        for state in frontier:
            for payer, payee in permutations(range(len(state)), 2):
                for amount in range(1, bound + 1):
                    moved = list(state)
                    moved[payer] += amount
                    moved[payee] -= amount
                    if moved[payer] > bound or moved[payee] < -bound:
                        continue
                    key = tuple(moved)
                    if key not in seen:
                        seen.add(key)
                        following.add(key)
        frontier, steps = following, steps + 1


def brute_by_groups(values):
    """Try every split of the unsettled people into groups."""
    values = [value for value in values if value]
    best = 0

    def place(index, sums):
        nonlocal best
        if index == len(values):
            if not any(sums):
                best = max(best, len(sums))
            return
        for g in range(len(sums)):
            sums[g] += values[index]
            place(index + 1, sums)
            sums[g] -= values[index]
        sums.append(values[index])
        place(index + 1, sums)
        sums.pop()

    place(0, [])
    return len(values) - best


def random_bills(rng, people, count, top):
    names = [f"p{i}" for i in range(people)]
    return [
        bill(rng.choice(names), rng.randint(1, top),
             *rng.sample(names, rng.randint(1, min(people, 5))))
        for _ in range(count)
    ]


class SettleCase(unittest.TestCase):
    def assert_settles(self, before, paybacks):
        """Check the shape of the paybacks and that they clear `before`."""
        left = dict(before)
        for payback in paybacks:
            self.assertEqual(set(payback), {"payer", "amount", "payees"})
            self.assertEqual(len(payback["payees"]), 1)
            payer, payee = payback["payer"], payback["payees"][0]
            self.assertNotEqual(payer, payee)
            self.assertGreater(payback["amount"], 0)
            self.assertLess(before[payer], 0)
            self.assertGreater(before[payee], 0)
            left[payer] += payback["amount"]
            left[payee] -= payback["amount"]
        self.assertFalse(any(left.values()), (before, paybacks))


class BalanceTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            net_balances(SOURCE_EXAMPLE),
            {"Alice": 2000, "Bob": -1000, "Charlie": 0, "Daisy": -1000})

    def test_payer_inside_payees(self):
        self.assertEqual(
            net_balances([bill("Ann", 90, "Ann", "Ben", "Cal")]),
            {"Ann": 60, "Ben": -30, "Cal": -30})

    def test_payer_outside_payees(self):
        self.assertEqual(
            net_balances([bill("Ann", 90, "Ben", "Cal")]),
            {"Ann": 90, "Ben": -45, "Cal": -45})

    def test_uneven_split_charges_the_first_payees(self):
        self.assertEqual(
            net_balances([bill("Ann", 100, "Ben", "Cal", "Ann")]),
            {"Ann": 67, "Ben": -34, "Cal": -33})
        self.assertEqual(
            net_balances([bill("Ann", 101, "Ben", "Cal", "Ann")]),
            {"Ann": 68, "Ben": -34, "Cal": -34})

    def test_amount_smaller_than_the_group(self):
        self.assertEqual(
            net_balances([bill("Ann", 1, "Ben", "Cal")]),
            {"Ann": 1, "Ben": -1, "Cal": 0})

    def test_own_bill_and_empty_list(self):
        self.assertEqual(net_balances([bill("Ann", 5, "Ann")]), {"Ann": 0})
        self.assertEqual(net_balances([]), {})

    def test_names_are_exact(self):
        self.assertEqual(net_balances([bill("Ann", 5, "ann")]), {"Ann": 5, "ann": -5})

    def test_random_against_unit_by_unit(self):
        rng = random.Random(2)
        for _ in range(300):
            bills = random_bills(rng, rng.randint(1, 7), rng.randint(0, 8), 40)
            balances = net_balances(bills)
            self.assertEqual(balances, slow_balances(bills))
            self.assertEqual(sum(balances.values()), 0)


class BadInputTest(unittest.TestCase):
    BAD = [
        None, "abc", ["Ann", 5, ["Ben"]],
        {"amount": 5, "payees": ["Ben"]},
        {"payer": "Ann", "payees": ["Ben"]},
        {"payer": "Ann", "amount": 5},
        bill("Ann", 0, "Ben"), bill("Ann", -5, "Ben"), bill("Ann", 2.5, "Ben"),
        bill("Ann", "5", "Ben"), bill("Ann", True, "Ben"),
        bill("Ann", 5), bill("Ann", 5, "Ben", "Ben"),
        bill("", 5, "Ben"), bill("Ann", 5, ""), bill(1, 5, "Ben"),
        bill("Ann", 5, None), bill("Ann", 5, ["Ben"]),
        bill("Ann", "\uff15", "Ben"),  # a non-ASCII digit
        {"payer": "Ann", "amount": 5, "payees": "Ben"},
        {"payer": "Ann", "amount": 5, "payees": None},
    ]

    def test_functions_reject(self):
        for bad in self.BAD:
            for function in (net_balances, settle, settle_minimum):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([bill("Ann", 5, "Ben"), bad])

    def test_failed_record_changes_nothing(self):
        group = ExpenseGroup()
        group.record("Ann", 5, ["Ben"])
        for bad in self.BAD:
            if not isinstance(bad, dict) or len(bad) != 3:
                continue
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                group.record(bad["payer"], bad["amount"], bad["payees"])
            self.assertEqual(group.balances(), {"Ann": 5, "Ben": -5})

    def test_extra_keys_and_tuples_are_accepted(self):
        entry = {"payer": "Ann", "amount": 5, "payees": ("Ben",), "note": "taxi"}
        self.assertEqual(net_balances([entry]), {"Ann": 5, "Ben": -5})


class SettleTest(SettleCase):
    def test_source_example(self):
        # Only one settlement in which debtors pay creditors exists here.
        expected = [bill("Bob", 1000, "Alice"), bill("Daisy", 1000, "Alice")]
        for function in (settle, settle_minimum):
            with self.subTest(function=function.__name__):
                paybacks = function(SOURCE_EXAMPLE)
                self.assertEqual(sorted(paybacks, key=lambda p: p["payer"]), expected)

    def test_nothing_to_settle(self):
        cancelled = [bill("Ann", 7, "Ben"), bill("Ben", 7, "Ann")]
        for function in (settle, settle_minimum):
            for bills in ([], cancelled, [bill("Ann", 5, "Ann")]):
                self.assertEqual(function(bills), [])

    def test_input_is_unchanged(self):
        bills = copy.deepcopy(SOURCE_EXAMPLE)
        for function in (net_balances, settle, settle_minimum):
            function(bills)
            self.assertEqual(bills, SOURCE_EXAMPLE)

    def test_paybacks_are_valid_transactions(self):
        rng = random.Random(3)
        for _ in range(100):
            bills = random_bills(rng, 6, 6, 50)
            for function in (settle, settle_minimum):
                after = net_balances(bills + function(bills))
                self.assertFalse(any(after.values()))

    def test_random_length_bounds(self):
        rng = random.Random(4)
        for _ in range(300):
            bills = random_bills(rng, rng.randint(1, 9), rng.randint(0, 10), 30)
            before = slow_balances(bills)
            paybacks = settle(bills)
            self.assert_settles(before, paybacks)
            unsettled = sum(1 for value in before.values() if value)
            shortest = len(settle_minimum(bills))
            self.assertLessEqual(shortest, len(paybacks))
            if unsettled:
                self.assertLess(len(paybacks), unsettled)
                self.assertLess(len(paybacks), 2 * shortest)

    def test_amounts_beyond_float_precision(self):
        amount = 10 ** 30 + 1
        bills = [bill("Ann", amount, "Ben", "Cal"), bill("Ben", 1, "Cal")]
        half = 5 * 10 ** 29
        self.assertEqual(
            net_balances(bills), {"Ann": amount, "Ben": -half, "Cal": -half - 1})
        for function in (settle, settle_minimum):
            self.assert_settles(net_balances(bills), function(bills))

    def test_long_chain_cancels(self):
        # Everyone passes the same amount on, so only the two ends stay unsettled.
        bills = [bill(f"p{i}", 9, f"p{i + 1}") for i in range(20000)]
        expected = [bill("p20000", 9, "p0")]
        self.assertEqual(settle(bills), expected)
        self.assertEqual(settle_minimum(bills), expected)

    def test_names_that_look_alike_stay_separate(self):
        # One name uses a single letter, and the other uses e plus an accent mark.
        bills = [bill("\u00e9", 4, "e\u0301")]
        self.assertEqual(settle(bills), [bill("e\u0301", 4, "\u00e9")])

    def test_large_group(self):
        rng = random.Random(5)
        bills = random_bills(rng, 5000, 30000, 10000)
        paybacks = settle(bills)
        self.assert_settles(net_balances(bills), paybacks)
        self.assertLess(len(paybacks), 5000)


class MinimumTest(SettleCase):
    def check(self, bills, expected):
        paybacks = settle_minimum(bills)
        self.assertEqual(len(paybacks), expected, bills)
        self.assert_settles(slow_balances(bills), paybacks)

    def test_two_separate_pairs(self):
        # Sending everything through one of the four people needs three.
        self.check([bill("Ann", 5, "Ben"), bill("Cal", 8, "Dee")], 2)

    def test_matching_largest_first_is_not_enough(self):
        self.check(bills_for([5, 4, -4, -3, -2]), 3)

    def test_groups_without_opposite_pairs(self):
        self.check(bills_for([1, 2, -3, 10, 20, -30]), 4)
        self.check(bills_for([8, 9, -5, -3, -7, -2]), 4)

    def test_size_limit(self):
        self.assertEqual(MAX_UNSETTLED_PEOPLE, 16)
        at_limit = [bill(f"a{i}", i + 1, f"b{i}") for i in range(8)]
        settled = [bill("x", 4, "y"), bill("y", 4, "x")]
        self.check(at_limit + settled, 8)
        over = at_limit + [bill("a0", 1, "extra")]
        with self.assertRaises(ValueError):
            settle_minimum(over)
        self.assert_settles(slow_balances(over), settle(over))

    def test_random_against_payback_search(self):
        rng = random.Random(6)
        for _ in range(150):
            bills = random_bills(rng, 4, rng.randint(0, 4), 4)
            values = list(slow_balances(bills).values())
            if sum(value for value in values if value > 0) <= 6:
                self.check(bills, brute_by_search(values))

    def test_random_against_group_search(self):
        rng = random.Random(7)
        for _ in range(200):
            bills = random_bills(rng, rng.randint(1, 8), rng.randint(0, 8), 12)
            self.check(bills, brute_by_groups(slow_balances(bills).values()))


class ExpenseGroupTest(SettleCase):
    def test_empty_group(self):
        group = ExpenseGroup()
        self.assertEqual(group.balances(), {})
        self.assertEqual(group.settle(), [])

    def test_partial_payback_then_full(self):
        group = ExpenseGroup()
        group.record("Ann", 90, ["Ann", "Ben", "Cal"])
        group.record("Ben", 10, ["Ann"])
        self.assertEqual(group.balances(), {"Ann": 50, "Ben": -20, "Cal": -30})
        plan = group.settle()
        # Asking for a plan does not pay it.
        self.assertEqual(group.balances(), {"Ann": 50, "Ben": -20, "Cal": -30})
        for payback in plan:
            group.record(payback["payer"], payback["amount"], payback["payees"])
        self.assertEqual(group.balances(), {"Ann": 0, "Ben": 0, "Cal": 0})
        self.assertEqual(group.settle(), [])

    def test_returned_balances_are_a_copy(self):
        group = ExpenseGroup()
        group.record("Ann", 5, ["Ben"])
        group.balances()["Ann"] = 99
        self.assertEqual(group.balances(), {"Ann": 5, "Ben": -5})

    def test_groups_are_independent(self):
        first, second = ExpenseGroup(), ExpenseGroup()
        first.record("Ann", 5, ["Ben"])
        self.assertEqual(second.balances(), {})

    def test_random_matches_the_functions(self):
        rng = random.Random(8)
        for _ in range(50):
            group, bills = ExpenseGroup(), []
            for entry in random_bills(rng, 6, 8, 40):
                bills.append(entry)
                group.record(entry["payer"], entry["amount"], entry["payees"])
                self.assertEqual(group.balances(), slow_balances(bills))
                self.assert_settles(slow_balances(bills), group.settle())


if __name__ == "__main__":
    unittest.main()
