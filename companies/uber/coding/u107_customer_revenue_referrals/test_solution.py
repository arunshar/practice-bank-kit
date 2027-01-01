"""Tests for u107. Every expected value is a literal or comes from the brute force."""

import random
import unittest

from solution import (
    ChainCreditTracker,
    CustomerRevenueTracker,
    FrequentQueryTracker,
    chain_totals,
)

HUGE = 10**30  # above sys.maxsize


def build(tracker, rows):
    """Insert rows of (revenue, referrer or None) and return the tracker."""
    for revenue, referrer in rows:
        if referrer is None:
            tracker.insertNewCustomer(revenue)
        else:
            tracker.insertNewCustomerWithReferral(revenue, referrer)
    return tracker


def brute_total(rows, who, levels):
    """Own revenue plus referrals at most `levels` below (None means no limit)."""
    total = 0
    for customer, (revenue, _) in enumerate(rows):
        steps, node = 0, customer
        while node is not None and node != who:
            node, steps = rows[node][1], steps + 1
        if node == who and (levels is None or steps <= levels):
            total += revenue
    return total


def brute_pick(totals, k, minimum):
    order = sorted((t, i) for i, t in enumerate(totals) if t >= minimum)
    return [i for _, i in order[:k]]


def random_rows(rng, size, top=12):
    return [
        (rng.randint(0, top), rng.randrange(i) if i and rng.random() < 0.7 else None)
        for i in range(size)
    ]


EXAMPLE_1 = [(10, None), (30, 0), (50, 1)]


class SharedChecks:
    """Checks for every tracker in which only the direct referrer gets credit."""

    def make(self):
        raise NotImplementedError

    def test_source_example_1(self):
        t = self.make()
        self.assertEqual(t.insertNewCustomer(10), 0)
        self.assertEqual(t.insertNewCustomerWithReferral(30, 0), 1)
        self.assertEqual(t.insertNewCustomerWithReferral(50, 1), 2)
        self.assertEqual(t.getLowestK(1, 45), [2])
        self.assertEqual(t.getLowestK(2, 45), [2, 1])

    def test_source_example_2_and_own_example_3(self):
        t = self.make()
        self.assertEqual([t.insertNewCustomer(20), t.insertNewCustomer(20)], [0, 1])
        self.assertEqual(t.getLowestK(2, 20), [0, 1])
        self.assertEqual(t.insertNewCustomerWithReferral(5, 0), 2)
        self.assertEqual(t.getLowestK(2, 20), [1, 0])
        self.assertEqual(t.getLowestK(10, 0), [2, 1, 0])
        self.assertEqual(t.getLowestK(3, 26), [])

    def test_overloaded_referral_form(self):
        t = self.make()
        t.insertNewCustomer(10)
        self.assertEqual(t.insertNewCustomer(30, 0), 1)
        self.assertEqual(t.insertNewCustomer(7, None), 2)
        self.assertEqual(t.getLowestK(5, 31), [0])  # totals 40, 30, 7

    def test_threshold_is_inclusive(self):
        t = build(self.make(), [(100, None), (101, None)])
        self.assertEqual(t.getLowestK(5, 100), [0, 1])
        self.assertEqual(t.getLowestK(5, 101), [1])
        self.assertEqual(t.getLowestK(5, 102), [])

    def test_ties_prefer_the_smaller_id(self):
        t = build(self.make(), [(50, None), (100, None), (50, 0), (100, None)])
        # Totals are 100, 100, 50, 100.
        self.assertEqual(t.getLowestK(2, 51), [0, 1])
        self.assertEqual(t.getLowestK(4, 0), [2, 0, 1, 3])

    def test_referrer_credited_many_times(self):
        t = build(self.make(), [(1, None)] + [(1, 0)] * 300)
        self.assertEqual(t.getLowestK(5, 2), [0])
        self.assertEqual(t.getLowestK(1, 301), [0])
        self.assertEqual(t.getLowestK(1, 302), [])

    def test_empty_small_and_huge_k(self):
        t = self.make()
        self.assertEqual(t.getLowestK(3, 0), [])
        t.insertNewCustomer(0)
        self.assertEqual(t.getLowestK(0, 0), [])
        self.assertEqual(t.getLowestK(1, -5), [0])
        self.assertEqual(t.getLowestK(HUGE, 0), [0])
        self.assertEqual(t.getLowestK(HUGE, HUGE), [])

    def test_zero_revenue_referral(self):
        t = build(self.make(), [(10, None), (0, 0)])
        self.assertEqual(t.getLowestK(5, 0), [1, 0])
        self.assertEqual(t.getLowestK(5, 11), [])

    def test_bad_insert_changes_nothing_and_uses_no_id(self):
        t = build(self.make(), [(10, None), (20, None)])
        for args in [(-1,), (1.5,), (True,), ("5",), (None,), (5, -1), (5, 2), (5, True),
                     (5, 0.0), (-1, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                t.insertNewCustomer(*args)
        for args in [(5, None), (5, 2), (5, -1), (-5, 0), (5, "0")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                t.insertNewCustomerWithReferral(*args)
        self.assertEqual(t.getLowestK(9, 0), [0, 1])
        self.assertEqual(t.getLowestK(9, 11), [1])
        self.assertEqual(t.insertNewCustomer(5), 2)

    def test_first_customer_has_no_referrer(self):
        t = self.make()
        with self.assertRaises(ValueError):
            t.insertNewCustomerWithReferral(5, 0)
        self.assertEqual(t.insertNewCustomer(5), 0)

    def test_bad_query(self):
        t = build(self.make(), [(10, None)])
        for args in [(-1, 0), (1.0, 0), (True, 0), (None, 0), (1, 0.5), (1, None), (1, True)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                t.getLowestK(*args)

    def test_zero_credit_keeps_order_and_later_credit_changes_it(self):
        t = build(self.make(), [(10, None), (10, None), (0, 1), (0, 0)])
        self.assertEqual(t.getLowestK(4, 0), [2, 3, 0, 1])
        self.assertEqual(t.insertNewCustomerWithReferral(1, 3), 4)
        # Totals are 10, 10, 0, 1, 1.
        self.assertEqual(t.getLowestK(5, 0), [2, 3, 4, 0, 1])
        self.assertEqual(t.getLowestK(3, 1), [3, 4, 0])

    def test_total_above_32_bits(self):
        big = 10**9
        t = build(self.make(), [(big, None)] + [(big, 0)] * 9)
        self.assertEqual(t.getLowestK(3, big + 1), [0])
        self.assertEqual(t.getLowestK(3, 10 * big), [0])
        self.assertEqual(t.getLowestK(3, 10 * big + 1), [])

    def test_random_against_brute_force(self):
        rng = random.Random(107)
        for _ in range(150):
            rows = random_rows(rng, rng.randint(1, 20))
            t = self.make()
            for size, row in enumerate(rows, 1):
                self.assertEqual(t.insertNewCustomer(*row), size - 1)
                if rng.random() < 0.5:
                    totals = [brute_total(rows[:size], i, 1) for i in range(size)]
                    k, minimum = rng.randint(0, size + 1), rng.randint(-1, 30)
                    self.assertEqual(t.getLowestK(k, minimum), brute_pick(totals, k, minimum))


class BaseTest(SharedChecks, unittest.TestCase):
    def make(self):
        return CustomerRevenueTracker()


class FrequentQueryTest(SharedChecks, unittest.TestCase):
    def make(self):
        return FrequentQueryTracker()


class OneLevelTest(SharedChecks, unittest.TestCase):
    """A limit of one level must match the base class."""

    def make(self):
        return ChainCreditTracker(1)


class SourceSizeTest(unittest.TestCase):
    def test_ten_thousand_calls(self):
        rng = random.Random(7)
        trackers = [CustomerRevenueTracker(), FrequentQueryTracker()]
        totals = []
        for call in range(10_000):
            if call % 100:
                revenue = rng.randint(0, 10**9)
                referrer = rng.randrange(len(totals)) if totals and rng.random() < 0.6 else None
                for t in trackers:
                    t.insertNewCustomer(revenue, referrer)
                totals.append(revenue)
                if referrer is not None:
                    totals[referrer] += revenue
            else:
                k, minimum = rng.choice([1, 20, 10_000]), rng.randint(0, 10**9)
                expected = brute_pick(totals, k, minimum)
                for t in trackers:
                    self.assertEqual(t.getLowestK(k, minimum), expected)


class ChainCreditTest(unittest.TestCase):
    def totals_of(self, tracker, size):
        """Read each total through the public query alone."""
        found = {}
        for minimum in range(0, 200):
            for customer in tracker.getLowestK(size, minimum):
                found[customer] = minimum
        return [found[i] for i in range(size)]

    def test_source_example_1_with_chain_credit(self):
        self.assertEqual(self.totals_of(build(ChainCreditTracker(), EXAMPLE_1), 3), [90, 80, 50])

    def test_level_limits(self):
        rows = [(1, None), (10, 0), (20, 1), (40, 2)]
        for limit, first in [(0, 1), (1, 11), (2, 31), (3, 71), (4, 71), (None, 71)]:
            with self.subTest(limit=limit):
                t = build(ChainCreditTracker(limit), rows)
                self.assertEqual(self.totals_of(t, 4)[0], first)

    def test_bad_limit(self):
        for bad in (-1, 1.0, True, "1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ChainCreditTracker(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(108)
        for _ in range(300):
            rows = random_rows(rng, rng.randint(1, 15))
            limit = rng.choice([None, 0, 1, 2, 3])
            totals = [brute_total(rows, i, limit) for i in range(len(rows))]
            t = build(ChainCreditTracker(limit), rows)
            for _ in range(5):
                k, minimum = rng.randint(0, 16), rng.randint(0, 60)
                self.assertEqual(t.getLowestK(k, minimum), brute_pick(totals, k, minimum))


class ChainTotalsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(chain_totals([10, 30, 50], [None, 0, 1]), [90, 80, 50])
        self.assertEqual(chain_totals([20, 20, 5], [None, None, 0]), [25, 20, 5])
        self.assertEqual(chain_totals([], []), [])

    def test_input_is_not_changed(self):
        revenues, referrers = [1, 2], [None, 0]
        chain_totals(revenues, referrers)
        self.assertEqual((revenues, referrers), ([1, 2], [None, 0]))

    def test_long_chain(self):
        n = 50_000
        totals = chain_totals([1] * n, [None] + list(range(n - 1)))
        self.assertEqual((totals[0], totals[1], totals[-1]), (n, n - 1, 1))

    def test_bad_input(self):
        for revenues, referrers in [([1], []), ([], [None]), ([-1], [None]), ([1], [0]),
                                    ([1, 1], [None, -1]), ([1, 1], [1, None]),
                                    ([1, 1], [None, True]), ([1.0], [None])]:
            with self.subTest(revenues=revenues, referrers=referrers):
                with self.assertRaises(ValueError):
                    chain_totals(revenues, referrers)

    def test_random_against_brute_force(self):
        rng = random.Random(109)
        for _ in range(300):
            rows = random_rows(rng, rng.randint(1, 15))
            self.assertEqual(chain_totals([r for r, _ in rows], [p for _, p in rows]),
                             [brute_total(rows, i, None) for i in range(len(rows))])


if __name__ == "__main__":
    unittest.main()
