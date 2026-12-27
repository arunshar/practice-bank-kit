"""Tests for a118. They import only public names from solution."""

import random
import unittest

from solution import (
    AD,
    ORDER,
    GapTracker,
    closest_pair,
    min_gap_after_ad,
    min_gap_per_user,
    min_time_gap,
    min_time_gap_uneven,
)

# (orders, ads, smallest gap)
CASES = [
    ([10, 40, 90], [25, 47, 200], 7),
    ([1, 2, 3], [100, 103], 97),
    ([100, 103], [1, 2, 3], 97),
    ([5, 8], [8, 20], 0),
    ([], [4], None),
    ([4], [], None),
    ([], [], None),
    ([4], [4], 0),
    ([4], [9], 5),
    ([-10, -3], [2], 5),
    ([5, 5, 5], [9, 9], 4),
    # The best pair uses the last element of both streams.
    ([1, 50], [20, 51], 1),
    # The best pair uses the first element of both streams.
    ([1, 50], [2, 90], 1),
    ([0, 10**18], [10**18 - 1], 1),
    # Moving both pointers after each comparison would return 20 here.
    ([10, 40], [38, 60], 2),
    # Large times differ by 1, which a float could not tell apart.
    ([10**17], [10**17 + 1], 1),
    # Repeats on both sides of zero.
    ([-7, -7, 0, 0], [-4, -4, 9], 3),
]


def brute_gap(orders, ads):
    return min((abs(o - a) for o in orders for a in ads), default=None)


def brute_pair(orders, ads):
    pairs = [(abs(o - a), o, a) for o in orders for a in ads]
    return min(pairs)[1:] if pairs else None


def brute_after_ad(orders, ads):
    return min((o - a for o in orders for a in ads if a <= o), default=None)


def random_stream(rng, spread):
    return sorted(rng.randint(-spread, spread) for _ in range(rng.randint(0, 8)))


class MinTimeGapTest(unittest.TestCase):
    def test_cases(self):
        for orders, ads, expected in CASES:
            with self.subTest(orders=orders, ads=ads):
                self.assertEqual(min_time_gap(orders, ads), expected)

    def test_inputs_are_not_changed(self):
        orders, ads = [1, 5], [2, 9]
        min_time_gap(orders, ads)
        self.assertEqual((orders, ads), ([1, 5], [2, 9]))

    def test_unsorted_stream_is_rejected(self):
        for orders, ads in [([2, 1], [3]), ([3], [2, 1]), ([2, 1], []), ([0], [0, 9, 8])]:
            with self.subTest(orders=orders, ads=ads):
                with self.assertRaises(ValueError):
                    min_time_gap(orders, ads)

    def test_non_integer_time_is_rejected(self):
        for bad in ("5", 1.5, None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_time_gap([bad], [3])
                with self.assertRaises(ValueError):
                    min_time_gap([3], [bad])

    def test_large_streams_finish_quickly(self):
        size = 100_000
        orders = [10 * i for i in range(size)]
        ads = [10 * i + 5 for i in range(size)]
        ads[-1] -= 2
        self.assertEqual(min_time_gap(orders, ads), 3)


class PerUserTest(unittest.TestCase):
    def test_example(self):
        orders = {"u1": [10, 40, 90], "u2": [100], "u3": [7]}
        ads = {"u1": [25, 47, 200], "u2": [60, 130], "u4": [7]}
        self.assertEqual(
            min_gap_per_user(orders, ads),
            {"u1": 7, "u2": 30, "u3": None, "u4": None},
        )

    def test_no_users(self):
        self.assertEqual(min_gap_per_user({}, {}), {})

    def test_user_with_empty_stream(self):
        self.assertEqual(min_gap_per_user({"a": []}, {"a": [1]}), {"a": None})

    def test_bad_stream_is_rejected_for_a_user_without_ads(self):
        with self.assertRaises(ValueError):
            min_gap_per_user({"a": [2, 1]}, {})


class ClosestPairTest(unittest.TestCase):
    def test_pair(self):
        self.assertEqual(closest_pair([10, 40, 90], [25, 47, 200]), (40, 47))

    def test_order_time_comes_first_when_the_ad_is_earlier(self):
        self.assertEqual(closest_pair([9], [4]), (9, 4))

    def test_ties(self):
        self.assertEqual(closest_pair([1, 5], [3]), (1, 3))
        self.assertEqual(closest_pair([3], [1, 5]), (3, 1))
        self.assertEqual(closest_pair([4, 9], [4, 9]), (4, 4))

    def test_empty(self):
        self.assertIsNone(closest_pair([], [1]))
        self.assertIsNone(closest_pair([1], []))

    def test_unsorted_is_rejected(self):
        with self.assertRaises(ValueError):
            closest_pair([2, 1], [1])


class AfterAdTest(unittest.TestCase):
    def test_cases(self):
        cases = [
            ([10, 40], [12, 30], 10),
            ([10], [10], 0),
            ([10], [11], None),
            ([10], [9, 11], 1),
            ([], [1], None),
            ([1], [], None),
            ([50, 100], [1], 49),
        ]
        for orders, ads, expected in cases:
            with self.subTest(orders=orders, ads=ads):
                self.assertEqual(min_gap_after_ad(orders, ads), expected)

    def test_unsorted_is_rejected(self):
        with self.assertRaises(ValueError):
            min_gap_after_ad([5], [2, 1])


class CountingList(list):
    """A list that counts how many single items are read from it."""

    reads = 0

    def __getitem__(self, index):
        self.reads += 1
        return super().__getitem__(index)

    def __iter__(self):
        for index in range(len(self)):
            yield self[index]


class UnevenTest(unittest.TestCase):
    def test_cases(self):
        for orders, ads, expected in CASES:
            with self.subTest(orders=orders, ads=ads):
                self.assertEqual(min_time_gap_uneven(orders, ads), expected)

    def test_reads_few_items_of_the_long_stream(self):
        ads = CountingList(range(0, 1_000_000, 10))
        orders = [3, 500_004, 2_000_000]
        self.assertEqual(min_time_gap_uneven(orders, ads), 3)
        self.assertEqual(min_time_gap_uneven(ads, orders), 3)
        self.assertLess(ads.reads, 1_000)


class GapTrackerTest(unittest.TestCase):
    def test_gap_after_each_event(self):
        tracker = GapTracker()
        steps = [
            ("a", ORDER, 10, None),
            ("a", ORDER, 12, None),
            ("a", AD, 20, 8),
            ("b", AD, 21, None),
            ("a", ORDER, 25, 5),
            ("a", ORDER, 90, 5),
            ("a", AD, 90, 0),
        ]
        for user, kind, time, expected in steps:
            tracker.record(user, kind, time)
            self.assertEqual(tracker.gap(user), expected)
        self.assertIsNone(tracker.gap("b"))
        self.assertIsNone(tracker.gap("never seen"))

    def test_rejected_event_changes_nothing(self):
        tracker = GapTracker()
        tracker.record("a", ORDER, 10)
        for kind, time in [(AD, 9), ("click", 50), (AD, "50"), (AD, True)]:
            with self.subTest(kind=kind, time=time):
                with self.assertRaises(ValueError):
                    tracker.record("a", kind, time)
                self.assertIsNone(tracker.gap("a"))
        # Time 50 was rejected above, so time 13 is still in order.
        tracker.record("a", AD, 13)
        self.assertEqual(tracker.gap("a"), 3)

    def test_time_order_holds_across_users(self):
        tracker = GapTracker()
        tracker.record("a", ORDER, 10)
        with self.assertRaises(ValueError):
            tracker.record("b", ORDER, 9)


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(118)
        for _ in range(4_000):
            spread = rng.choice([3, 12, 60])
            orders, ads = random_stream(rng, spread), random_stream(rng, spread)
            with self.subTest(orders=orders, ads=ads):
                expected = brute_gap(orders, ads)
                self.assertEqual(min_time_gap(orders, ads), expected)
                self.assertEqual(min_time_gap_uneven(orders, ads), expected)
                self.assertEqual(closest_pair(orders, ads), brute_pair(orders, ads))
                self.assertEqual(
                    min_gap_after_ad(orders, ads), brute_after_ad(orders, ads)
                )

    def test_tracker_against_brute_force(self):
        rng = random.Random(811)
        for _ in range(500):
            tracker = GapTracker()
            seen = {(u, k): [] for u in "xyz" for k in (ORDER, AD)}
            time = 0
            for _ in range(rng.randint(1, 25)):
                time += rng.randint(0, 6)
                user, kind = rng.choice("xyz"), rng.choice((ORDER, AD))
                tracker.record(user, kind, time)
                seen[(user, kind)].append(time)
                for u in "xyz":
                    self.assertEqual(
                        tracker.gap(u), brute_gap(seen[(u, ORDER)], seen[(u, AD)])
                    )


if __name__ == "__main__":
    unittest.main()
