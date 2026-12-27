"""Tests for t008. Every expected value is a literal or comes from the brute force below."""

import random
import unittest

from solution import (
    LiveKBoard,
    MultiLevelRevenueSystem,
    ReferralCreditTracker,
    RevenueSystem,
    WriteHeavyRevenueSystem,
    subtree_totals,
)


def build(cls, rows, *args, **kwargs):
    """Make cls(...) and insert rows of (revenue,) or (revenue, referrer_id)."""
    system = cls(*args, **kwargs)
    for row in rows:
        system.insert(*row)
    return system


def brute_total(rows, who, levels):
    """Own revenue plus referrals at most `levels` below (None means no limit)."""
    total = 0
    for i, (revenue, _) in enumerate(rows):
        steps, node = 0, i
        while node is not None and node != who:
            node, steps = rows[node][1], steps + 1
        if node == who and (levels is None or steps <= levels):
            total += revenue
    return total


def brute_pick(totals, k, minimum, highest=False):
    order = sorted((-t if highest else t, i) for i, t in enumerate(totals) if t >= minimum)
    return [i for _, i in order[:k]]


def random_rows(rng, count, top=12):
    rows = []
    for i in range(count):
        referrer = rng.randrange(i) if i and rng.random() < 0.7 else None
        rows.append((rng.randint(0, top), referrer))
    return rows


EXAMPLE_1 = [(300,), (200,), (100, 0), (150, 0), (50, 2)]
SOURCE_TEST = [(300,), (100, 0), (150, 0), (50, 1)]


class SharedBaseChecks:
    """Checks that both systems with direct credit must pass."""

    cls = None

    def test_example_1(self):
        s = self.cls()
        self.assertEqual([s.insert(*row) for row in EXAMPLE_1], [0, 1, 2, 3, 4])
        self.assertEqual([s.get_total_revenue(i) for i in range(5)], [550, 200, 150, 150, 50])
        self.assertEqual(s.get_lowest_k_by_total_revenue(3, 100), {2, 3, 1})
        self.assertEqual(s.lowest_k_in_order(3, 100), [2, 3, 1])

    def test_example_1_running_totals(self):
        s = build(self.cls, EXAMPLE_1[:3])
        self.assertEqual(s.get_total_revenue(0), 400)
        s.insert(150, 0)
        self.assertEqual(s.get_total_revenue(0), 550)

    def test_example_2(self):
        s = build(self.cls, [(100,), (200, 0)])
        self.assertEqual(s.get_total_revenue(0), 300)
        self.assertEqual(s.get_lowest_k_by_total_revenue(k=10, min_total_revenue=150), {0, 1})
        self.assertEqual(s.lowest_k_in_order(10, 150), [1, 0])
        self.assertEqual(s.get_lowest_k_by_total_revenue(k=5, min_total_revenue=500), set())

    def test_example_3_tie(self):
        s = build(self.cls, [(100,), (100,), (100,)])
        self.assertEqual(s.get_lowest_k_by_total_revenue(2, 50), {0, 1})

    def test_source_checks(self):
        s = build(self.cls, SOURCE_TEST)
        self.assertEqual(s.get_lowest_k_by_total_revenue(3, 100), {0, 1, 2})
        self.assertEqual(s.get_lowest_k_by_total_revenue(5, 1000), set())
        s = build(self.cls, [(300,), (200, 0)])
        self.assertEqual((s.get_total_revenue(0), s.get_total_revenue(1)), (500, 200))

    def test_returns_a_set(self):
        self.assertIsInstance(build(self.cls, [(1,)]).get_lowest_k_by_total_revenue(1, 0), set)

    def test_threshold_is_inclusive(self):
        s = build(self.cls, [(100,), (101,)])
        self.assertEqual(s.lowest_k_in_order(5, 100), [0, 1])
        self.assertEqual(s.lowest_k_in_order(5, 101), [1])
        self.assertEqual(s.lowest_k_in_order(5, 102), [])

    def test_tie_after_a_credit_still_uses_the_smaller_id(self):
        s = build(self.cls, [(50,), (100,), (50, 0)])  # totals 100, 100, 50
        self.assertEqual(s.lowest_k_in_order(2, 100), [0, 1])
        self.assertEqual(s.lowest_k_in_order(1, 100), [0])

    def test_empty_zero_k_and_negative_minimum(self):
        s = self.cls()
        self.assertEqual(s.get_lowest_k_by_total_revenue(3, 0), set())
        s.insert(0)
        self.assertEqual(s.get_lowest_k_by_total_revenue(0, 0), set())
        self.assertEqual(s.get_lowest_k_by_total_revenue(1, -5), {0})

    def test_zero_revenue_referral(self):
        s = build(self.cls, [(10,), (0, 0)])
        self.assertEqual(s.lowest_k_in_order(5, 0), [1, 0])
        self.assertEqual(s.get_total_revenue(0), 10)
        self.assertEqual(s.get_referral_levels(0), [[1]])

    def test_query_between_inserts_sees_new_data(self):
        s = build(self.cls, [(10,), (20,)])
        self.assertEqual(s.lowest_k_in_order(1, 0), [0])
        s.insert(15, 0)  # totals 25, 20, 15
        self.assertEqual(s.lowest_k_in_order(3, 0), [2, 1, 0])
        s.insert(0)
        self.assertEqual(s.lowest_k_in_order(1, 0), [3])

    def test_bad_input_raises_and_changes_nothing(self):
        s = build(self.cls, [(10,), (20,)])
        for args in [(-1,), (1.5,), (True,), ("5",), (None,), (5, -1), (5, 2), (5, 99),
                     (5, True), (5, 0.0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                s.insert(*args)
        self.assertEqual(s.lowest_k_in_order(9, 0), [0, 1])
        self.assertEqual([s.get_total_revenue(0), s.get_total_revenue(1)], [10, 20])
        self.assertEqual(s.insert(5), 2)

    def test_first_customer_cannot_refer_itself(self):
        with self.assertRaises(ValueError):
            self.cls().insert(5, 0)

    def test_bad_query_arguments(self):
        s = build(self.cls, [(10,)])
        for args in [(-1, 0), (1.0, 0), (True, 0), (1, 0.5), (1, None)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                s.get_lowest_k_by_total_revenue(*args)
        for bad in (-1, 1, None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.get_total_revenue(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(2008)
        for _ in range(120):
            s = self.cls()
            rows = random_rows(rng, rng.randint(1, 25))
            for count, (revenue, referrer) in enumerate(rows, 1):
                s.insert(revenue, referrer)
                if rng.random() < 0.5:
                    totals = [brute_total(rows[:count], i, 1) for i in range(count)]
                    k, minimum = rng.randint(0, count + 1), rng.randint(-1, 30)
                    expected = brute_pick(totals, k, minimum)
                    self.assertEqual(s.lowest_k_in_order(k, minimum), expected)
                    self.assertEqual(s.get_lowest_k_by_total_revenue(k, minimum), set(expected))


class RevenueSystemTest(SharedBaseChecks, unittest.TestCase):
    cls = RevenueSystem

    def test_larger_run(self):
        rng = random.Random(7)
        s, totals = RevenueSystem(), []
        for i in range(8000):
            revenue = rng.randint(0, 1000)
            referrer = rng.randrange(i) if i and rng.random() < 0.6 else None
            s.insert(revenue, referrer)
            totals.append(revenue)
            if referrer is not None:
                totals[referrer] += revenue
            if i % 200 == 0:
                minimum = rng.randint(0, 2500)
                self.assertEqual(s.lowest_k_in_order(20, minimum), brute_pick(totals, 20, minimum))


class WriteHeavyTest(SharedBaseChecks, unittest.TestCase):
    cls = WriteHeavyRevenueSystem


class ReferralTreeTest(unittest.TestCase):
    def test_levels(self):
        s = build(RevenueSystem, EXAMPLE_1)
        self.assertEqual(s.get_referral_levels(0), [[2, 3], [4]])
        self.assertEqual(s.get_referral_levels(2), [[4]])
        self.assertEqual(s.get_referral_levels(1), [])

    def test_levels_are_in_id_order(self):
        # 0 refers 1 and 2. Then 2 refers 3, and 1 refers 4.
        s = build(RevenueSystem, [(1,), (1, 0), (1, 0), (1, 2), (1, 1)])
        self.assertEqual(s.get_referral_levels(0), [[1, 2], [3, 4]])

    def test_result_is_a_copy(self):
        s = build(RevenueSystem, [(5,), (6, 0)])
        s.get_referral_levels(0)[0].append(99)
        self.assertEqual(s.get_referral_levels(0), [[1]])

    def test_n_levels(self):
        s = build(RevenueSystem, EXAMPLE_1)
        self.assertEqual([s.get_revenue_n_levels(0, n) for n in range(4)], [300, 550, 600, 600])

    def test_bad_arguments(self):
        s = build(RevenueSystem, [(5,)])
        for bad in (-1, 1, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    s.get_referral_levels(bad)
                with self.assertRaises(ValueError):
                    s.get_revenue_n_levels(bad, 1)
        with self.assertRaises(ValueError):
            s.get_revenue_n_levels(0, -1)

    def test_long_chain(self):
        s = build(RevenueSystem, [(1,)] + [(1, i) for i in range(4999)])
        self.assertEqual(s.get_revenue_n_levels(0, 10_000), 5000)
        self.assertEqual(s.get_revenue_n_levels(0, 3), 4)
        self.assertEqual(len(s.get_referral_levels(0)), 4999)

    def test_random(self):
        rng = random.Random(81)
        for _ in range(80):
            rows = random_rows(rng, rng.randint(1, 18))
            s = build(RevenueSystem, rows)
            who, n = rng.randrange(len(rows)), rng.randint(0, 6)
            self.assertEqual(s.get_revenue_n_levels(who, n), brute_total(rows, who, n))


class MultiLevelTest(unittest.TestCase):
    def test_example_1_with_indirect_credit(self):
        s = build(MultiLevelRevenueSystem, EXAMPLE_1)
        self.assertEqual([s.get_total_revenue(i) for i in range(5)], [600, 200, 150, 150, 50])
        self.assertEqual(s.lowest_k_in_order(5, 100), [2, 3, 1, 0])

    def test_level_limits_on_a_chain(self):
        rows = [(1,), (10, 0), (100, 1), (1000, 2)]
        for limit, total in [(0, 1), (1, 11), (2, 111), (3, 1111), (None, 1111)]:
            with self.subTest(limit=limit):
                s = build(MultiLevelRevenueSystem, rows, limit)
                self.assertEqual(s.get_total_revenue(0), total)

    def test_negative_limit(self):
        with self.assertRaises(ValueError):
            MultiLevelRevenueSystem(-1)

    def test_random(self):
        rng = random.Random(82)
        for _ in range(150):
            rows = random_rows(rng, rng.randint(1, 18))
            limit = rng.choice([None, 0, 1, 2, 3])
            s = build(MultiLevelRevenueSystem, rows, limit)
            totals = [brute_total(rows, i, limit) for i in range(len(rows))]
            self.assertEqual([s.get_total_revenue(i) for i in range(len(rows))], totals)
            k, minimum = rng.randint(0, 20), rng.randint(0, 60)
            self.assertEqual(s.lowest_k_in_order(k, minimum), brute_pick(totals, k, minimum))


class SubtreeTotalsTest(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(subtree_totals([300, 200, 100, 150, 50], [None, None, 0, 0, 2]),
                         [600, 200, 150, 150, 50])

    def test_empty_and_input_kept(self):
        self.assertEqual(subtree_totals([], []), [])
        revenues = [1, 2]
        subtree_totals(revenues, [None, 0])
        self.assertEqual(revenues, [1, 2])

    def test_long_chain(self):
        n = 50_000
        totals = subtree_totals([1] * n, [None] + list(range(n - 1)))
        self.assertEqual((totals[0], totals[-1]), (n, 1))

    def test_bad_input(self):
        for revenues, referrers in [([1], []), ([-1], [None]), ([1], [0]), ([1, 1], [None, -1]),
                                    ([1, 1], [1, None])]:
            with self.subTest(referrers=referrers), self.assertRaises(ValueError):
                subtree_totals(revenues, referrers)

    def test_random(self):
        rng = random.Random(83)
        for _ in range(100):
            rows = random_rows(rng, rng.randint(1, 18))
            self.assertEqual(subtree_totals([r for r, _ in rows], [p for _, p in rows]),
                             [brute_total(rows, i, None) for i in range(len(rows))])


class LiveKBoardTest(unittest.TestCase):
    def test_a_member_can_leave_and_be_replaced(self):
        b = build(LiveKBoard, [(10,), (20,), (30,)], 2)
        self.assertEqual(b.current(), [0, 1])
        b.insert(100, 0)  # totals 110, 20, 30, 100
        self.assertEqual(b.current(), [1, 2])

    def test_highest(self):
        b = build(LiveKBoard, [(10,), (20,), (30,)], 2, highest_first=True)
        self.assertEqual(b.current(), [2, 1])
        b.insert(15, 0)  # totals 25, 20, 30, 15
        self.assertEqual(b.current(), [2, 0])

    def test_ties_prefer_the_smaller_id_both_ways(self):
        rows = [(5,), (5,), (5,)]
        self.assertEqual(build(LiveKBoard, rows, 2).current(), [0, 1])
        self.assertEqual(build(LiveKBoard, rows, 2, highest_first=True).current(), [0, 1])

    def test_threshold_and_zero_k(self):
        b = build(LiveKBoard, [(5,), (9,)], 3, min_total_revenue=10)
        self.assertEqual(b.current(), [])
        b.insert(5, 0)  # customer 0 reaches exactly 10
        self.assertEqual(b.current(), [0])
        self.assertEqual(build(LiveKBoard, [(1,), (2, 0)], 0).current(), [])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            LiveKBoard(-1)
        b = build(LiveKBoard, [(5,)], 1)
        for args in [(-1,), (1, -1), (1, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                b.insert(*args)
        self.assertEqual(b.insert(1), 1)

    def test_random_after_every_insert(self):
        rng = random.Random(84)
        for _ in range(250):
            k, minimum, highest = rng.randint(0, 6), rng.randint(0, 15), rng.random() < 0.5
            b = LiveKBoard(k, minimum, highest)
            totals = []
            for revenue, referrer in random_rows(rng, 30, top=6):
                self.assertEqual(b.insert(revenue, referrer), len(totals))
                totals.append(revenue)
                if referrer is not None:
                    totals[referrer] += revenue
                self.assertEqual(b.current(), brute_pick(totals, k, minimum, highest))


class ReferralCreditTest(unittest.TestCase):
    ROWS = [(100,), (50, 0), (30, 1), (80,)]  # direct credits: 150, 80, 30, 80

    def make(self, **options):
        t = ReferralCreditTracker(**options)
        self.assertEqual([t.create_account(*row) for row in self.ROWS], [0, 1, 2, 3])
        return t

    def test_direct_and_indirect(self):
        direct, indirect = self.make(), self.make(indirect=True)
        self.assertEqual([direct.get_credit(i) for i in range(4)], [150, 80, 30, 80])
        self.assertEqual([indirect.get_credit(i) for i in range(4)], [180, 80, 30, 80])

    def test_order_and_threshold_choices(self):
        self.assertEqual(self.make().get_k_accounts(2, 80), [1, 3])
        self.assertEqual(self.make(inclusive=False).get_k_accounts(2, 80), [0])
        self.assertEqual(self.make(highest_first=True).get_k_accounts(2, 80), [0, 1])
        self.assertEqual(self.make(highest_first=True).get_k_accounts(9, 80), [0, 1, 3])
        self.assertEqual(
            self.make(highest_first=True, inclusive=False).get_k_accounts(9, 80), [0])
        self.assertEqual(self.make(highest_first=True).get_k_accounts(0, 0), [])

    def test_bad_input(self):
        t = self.make()
        for args in [(-1,), (1, -1), (1, 4)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                t.create_account(*args)
        for bad in (-1, 4):
            with self.assertRaises(ValueError):
                t.get_credit(bad)
        with self.assertRaises(ValueError):
            t.get_k_accounts(-1, 0)

    def test_random(self):
        rng = random.Random(85)
        for _ in range(150):
            indirect, highest, inclusive = (rng.random() < 0.5 for _ in range(3))
            t = ReferralCreditTracker(indirect, highest, inclusive)
            rows = random_rows(rng, rng.randint(1, 18))
            for row in rows:
                t.create_account(*row)
            totals = [brute_total(rows, i, None if indirect else 1) for i in range(len(rows))]
            k, threshold = rng.randint(0, 8), rng.randint(0, 30)
            minimum = threshold if inclusive else threshold + 1
            self.assertEqual(t.get_k_accounts(k, threshold),
                             brute_pick(totals, k, minimum, highest))


class AdversarialTest(unittest.TestCase):
    HUGE = 10**30  # above sys.maxsize

    def test_huge_k_and_n(self):
        for cls in (RevenueSystem, WriteHeavyRevenueSystem, MultiLevelRevenueSystem):
            with self.subTest(cls=cls.__name__):
                s = build(cls, [(5,), (3, 0)])
                self.assertEqual(s.lowest_k_in_order(self.HUGE, 0), [1, 0])
                self.assertEqual(s.get_revenue_n_levels(0, self.HUGE), 8)
        for highest, expected in ((False, [1, 0]), (True, [0, 1])):
            t = ReferralCreditTracker(highest_first=highest)
            t.create_account(5)
            t.create_account(3, 0)
            self.assertEqual(t.get_k_accounts(self.HUGE, 0), expected)
        self.assertEqual(build(LiveKBoard, [(5,), (3, 0)], self.HUGE).current(), [1, 0])

    def test_last_generation_of_a_chain_is_counted(self):
        s = build(RevenueSystem, [(1,), (10, 0), (100, 1)])
        self.assertEqual([s.get_revenue_n_levels(0, n) for n in range(4)], [1, 11, 111, 111])

    def test_member_that_leaves_and_returns(self):
        # Customer 0 leaves the board, and comes back when the others rise above it.
        b = build(LiveKBoard, [(1,), (5,), (5,)], 1)
        self.assertEqual(b.current(), [0])
        b.insert(9, 0)  # totals 10, 5, 5, 9
        self.assertEqual(b.current(), [1])
        for referrer in (1, 2, 3):
            b.insert(20, referrer)
        self.assertEqual(b.current(), [0])

    def test_many_credits_to_one_customer(self):
        rows = [(1,)] + [(1, 0)] * 3000
        for cls in (RevenueSystem, WriteHeavyRevenueSystem):
            s = build(cls, rows)
            self.assertEqual(s.lowest_k_in_order(2, 2), [0])
            self.assertEqual(s.get_total_revenue(0), 3001)


if __name__ == "__main__":
    unittest.main()
