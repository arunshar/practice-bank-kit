"""Tests for bank entry j047."""

import random
import unittest
from itertools import permutations

from solution import (
    MAX_UNSETTLED_PEOPLE,
    min_transfers,
    min_transfers_small_memory,
    quick_settlement,
    settlement_plan,
)

EXAMPLES = [
    ([[0, 1, 10], [2, 0, 5]], 2),
    ([[0, 1, 10], [1, 0, 1], [1, 2, 5], [2, 0, 5]], 1),
    ([[0, 1, 7], [1, 2, 7], [2, 0, 7]], 0),
    ([[0, 2, 3], [0, 3, 2], [1, 4, 4]], 3),
    ([], 0),
]


def balances_of(entries):
    """Independent balance count, zero balances included."""
    totals = {}
    for giver, receiver, amount in entries:
        totals[giver] = totals.get(giver, 0) + amount
        totals[receiver] = totals.get(receiver, 0) - amount
    return totals


def entries_for(values):
    """Build entries through person 0 so that person i + 1 gets values[i]."""
    entries = []
    for person, value in enumerate(values, start=1):
        if value > 0:
            entries.append([person, 0, value])
        elif value < 0:
            entries.append([0, person, -value])
    return entries


def brute_by_search(entries):
    """Breadth-first search over real transfers, with any pair and amount."""
    start = tuple(balances_of(entries).values())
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


def brute_by_groups(entries):
    """Try every split of the unsettled people into groups."""
    values = [value for value in balances_of(entries).values() if value]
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


def random_entries(rng, people, count, top):
    return [
        [rng.randrange(people), rng.randrange(people), rng.randint(1, top)]
        for _ in range(count)
    ]


class SettlementCase(unittest.TestCase):
    def assert_settles(self, entries, plan):
        for payer, payee, amount in plan:
            self.assertNotEqual(payer, payee)
            self.assertGreater(amount, 0)
        final = balances_of([list(e) for e in entries] + [list(t) for t in plan])
        self.assertFalse(any(final.values()), (entries, plan))


class EntryTest(SettlementCase):
    def test_direction_and_dropped_people(self):
        # Each of these has exactly one shortest list, up to its order.
        for function in (settlement_plan, quick_settlement):
            with self.subTest(function=function.__name__):
                self.assertEqual(
                    sorted(tuple(t) for t in function([[0, 1, 10], [2, 0, 5]])),
                    [(1, 0, 5), (1, 2, 5)])
                self.assertEqual([tuple(t) for t in function(EXAMPLES[1][0])], [(1, 0, 4)])

    def test_self_payment_changes_nothing(self):
        self.assertEqual(min_transfers([[3, 3, 9]]), 0)
        self.assertEqual(settlement_plan([[3, 3, 9]]), [])
        self.assertEqual(min_transfers([[3, 3, 9], [0, 3, 1]]), 1)

    def test_bad_entries(self):
        bad = [
            [-1, 0, 5], [0, -1, 5], [0, 1, 0], [0, 1, -3], [0, 1], [0, 1, 2, 3],
            [0, 1, 2.5], None, 5, {0, 1, 5}, "015", ["0", 1, 2], [True, 0, 2], [0, 1, True],
        ]
        for entry in bad:
            for function in (min_transfers, min_transfers_small_memory,
                             settlement_plan, quick_settlement):
                with self.subTest(entry=entry, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([[0, 1, 1], entry])


class ExactTest(SettlementCase):
    def check(self, entries, expected):
        self.assertEqual(min_transfers(entries), expected, entries)
        self.assertEqual(min_transfers_small_memory(entries), expected, entries)
        plan = settlement_plan(entries)
        self.assertEqual(len(plan), expected, entries)
        self.assert_settles(entries, plan)

    def test_examples(self):
        for entries, expected in EXAMPLES:
            with self.subTest(entries=entries):
                self.check(entries, expected)

    def test_matching_largest_first_is_not_enough(self):
        # Pairing 5 with 4 first leads to four transfers.
        self.check(entries_for([5, 4, -4, -3, -2]), 3)

    def test_groups_without_opposite_pairs(self):
        self.check(entries_for([1, 2, -3, 10, 20, -30]), 4)
        self.check(entries_for([8, 9, -5, -3, -7, -2]), 4)

    def test_no_plan_pays_through_a_go_between(self):
        # Only debtors pay and only creditors receive, so the total paid is least.
        rng = random.Random(1291)
        for _ in range(200):
            entries = random_entries(rng, 8, 10, 6)
            balances = balances_of(entries)
            for plan in (settlement_plan(entries), quick_settlement(entries)):
                for payer, payee, _ in plan:
                    self.assertLess(balances[payer], 0)
                    self.assertGreater(balances[payee], 0)
                owed = sum(value for value in balances.values() if value > 0)
                self.assertEqual(sum(amount for _, _, amount in plan), owed)

    def test_equal_balances_at_the_size_limit(self):
        # One creditor and 15 equal debtors form a single group.
        self.check([[0, person, 1] for person in range(1, 16)], 15)
        # Four groups of three equal debtors and one creditor.
        self.check(entries_for([3, -1, -1, -1] * 4), 12)

    def test_exact_opposite_that_also_fits_other_groups(self):
        # 5 and -5 cancel, and 5 also fits with -2 and -3. The best split has three groups.
        self.check(entries_for([5, -2, -3, 5, -5, 4, -1, -3]), 5)

    def test_two_groups_that_share_every_value_size(self):
        # Without an exact opposite, the first partner of the right sign is a bad choice.
        self.check(entries_for([6, -5, 9, -4, -2, -4]), 4)

    def test_large_sparse_labels_and_amounts(self):
        big = 10 ** 18
        self.check([[10 ** 12, 7, big], [7, 500, big - 1]], 2)

    def test_input_is_unchanged(self):
        entries = [[0, 1, 10], [2, 0, 5]]
        for function in (min_transfers, min_transfers_small_memory,
                         settlement_plan, quick_settlement):
            function(entries)
        self.assertEqual(entries, [[0, 1, 10], [2, 0, 5]])

    def test_size_limit(self):
        self.assertEqual(MAX_UNSETTLED_PEOPLE, 16)
        at_limit = [[2 * i, 2 * i + 1, i + 1] for i in range(8)]
        self.check(at_limit, 8)
        # Settled people do not count toward the limit.
        settled = [[50, 51, 4], [51, 52, 4], [52, 50, 4]]
        self.assertEqual(min_transfers(at_limit + settled), 8)
        over = at_limit + [[0, 16, 1]]
        for function in (min_transfers, min_transfers_small_memory, settlement_plan):
            with self.assertRaises(ValueError):
                function(over)
        self.assert_settles(over, quick_settlement(over))

    def test_both_counts_agree_on_larger_groups(self):
        rng = random.Random(47)
        for _ in range(25):
            entries = random_entries(rng, 11, 16, 40)
            self.assertEqual(
                min_transfers_small_memory(entries), min_transfers(entries), entries)

    def test_random_against_transfer_search(self):
        rng = random.Random(129)
        for _ in range(150):
            entries = random_entries(rng, 4, rng.randint(0, 4), 2)
            self.check(entries, brute_by_search(entries))

    def test_random_against_group_search(self):
        rng = random.Random(1290)
        for _ in range(250):
            entries = random_entries(rng, rng.randint(2, 8), rng.randint(0, 10), 6)
            self.check(entries, brute_by_groups(entries))


class QuickTest(SettlementCase):
    def test_empty_and_settled(self):
        self.assertEqual(quick_settlement([]), [])
        self.assertEqual(quick_settlement(EXAMPLES[2][0]), [])

    def test_random_bounds(self):
        rng = random.Random(7)
        for _ in range(300):
            entries = random_entries(rng, rng.randint(2, 9), rng.randint(0, 12), 9)
            plan = quick_settlement(entries)
            self.assert_settles(entries, plan)
            unsettled = sum(1 for v in balances_of(entries).values() if v)
            best = min_transfers(entries)
            self.assertLessEqual(best, len(plan))
            if unsettled:
                self.assertLess(len(plan), unsettled)
                self.assertLess(len(plan), 2 * best)

    def test_large_group(self):
        rng = random.Random(11)
        entries = random_entries(rng, 5000, 20000, 1000)
        plan = quick_settlement(entries)
        self.assert_settles(entries, plan)
        self.assertLess(len(plan), 5000)


if __name__ == "__main__":
    unittest.main()
