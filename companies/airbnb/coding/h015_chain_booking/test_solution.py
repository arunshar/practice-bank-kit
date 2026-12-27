"""Tests for h015. Run with: practicebank test h015 --target solution"""
import math
import random
import unittest

from solution import (
    best_first_booking,
    chain_size,
    max_chain_bookings,
    max_chain_bookings_fast,
)

SOURCE = [[1, 2, 3], [5, 2, 2], [3, 4, 1]]
TOUCHING = [[0, 0, 5], [3, 4, 0]]
LINE = [[0, 0, 1], [1, 0, 1], [2, 0, 1]]
DIAMOND = [[0, 0, 5], [4, 3, 4], [4, -3, 4], [6, 0, 0]]
BIG_RADIUS = [[0, 0, 9], [100, 0, 1], [101, 0, 1], [102, 0, 1]]


def brute_booked(listings, start):
    """Scan all pairs again and again until no new listing is booked."""
    booked = {start}
    changed = True
    while changed:
        changed = False
        for a in list(booked):
            for b in range(len(listings)):
                gap2 = sum((listings[a][k] - listings[b][k]) ** 2 for k in (0, 1))
                # isqrt rounds down, so compare the rounded-up root with the radius.
                root = math.isqrt(gap2)
                root += root * root < gap2
                if b not in booked and root <= listings[a][2]:
                    booked.add(b)
                    changed = True
    return sorted(booked)


class BothMethods(unittest.TestCase):
    def check(self, listings, expected):
        self.assertEqual(max_chain_bookings(listings), expected)
        self.assertEqual(max_chain_bookings_fast(listings), expected)

    def test_source_example(self):
        self.check(SOURCE, 2)

    def test_touching_counts(self):
        self.check(TOUCHING, 2)

    def test_just_out_of_reach(self):
        self.check([[0, 0, 4], [3, 4, 4]], 1)

    def test_line_with_a_cycle(self):
        self.check(LINE, 3)

    def test_shared_listing_counts_once(self):
        self.check(DIAMOND, 4)

    def test_largest_radius_is_not_best(self):
        self.check(BIG_RADIUS, 3)

    def test_empty_and_single(self):
        self.check([], 0)
        self.check([[7, -7, 0]], 1)

    def test_radius_zero_books_the_same_point(self):
        self.check([[2, 2, 0], [2, 2, 0], [2, 3, 0]], 2)

    def test_only_the_last_listing_books_all(self):
        # Gaps are 1, 2, 3 and 4. Each radius reaches back exactly one step.
        self.check([[0, 0, 0], [1, 0, 1], [3, 0, 2], [6, 0, 3], [10, 0, 4]], 5)

    def test_one_way_reach_is_not_shared(self):
        # Both outer listings reach the middle one, which reaches nobody.
        self.check([[0, 0, 5], [5, 0, 0], [10, 0, 5]], 2)

    def test_two_cycles_joined_one_way(self):
        # {0, 1} reaches {2, 3}, but not the other way round.
        listings = [[0, 0, 1], [1, 0, 4], [5, 0, 1], [6, 0, 1]]
        self.check(listings, 4)
        self.assertEqual([chain_size(listings, i) for i in range(4)], [4, 4, 2, 2])

    def test_huge_coordinates_stay_exact(self):
        # A float square root cannot tell these two distances apart.
        far = 10**17
        self.check([[0, 0, far], [far, 1, 0]], 1)
        self.check([[0, 0, far], [far, 0, 0]], 2)

    def test_long_chain_does_not_recurse(self):
        n = 1200  # deeper than the default recursion limit of 1000
        one_way = [[i * (i + 1) // 2, 0, i] for i in range(n)]
        self.assertEqual(chain_size(one_way, n - 1), n)
        self.assertEqual(max_chain_bookings_fast(one_way), n)

    def test_duplicates_and_negative_coordinates(self):
        # Three listings share one point. A radius of 0 still books all three of them.
        self.check([[-4, -4, 0]] * 3 + [[-4, -3, 1]], 4)
        self.check([[-4, -4, 0]] * 3 + [[-4, -2, 1]], 3)

    def test_many_paths_to_one_cluster_count_it_once(self):
        # The left listings book each other, and each one enters the right cluster at its own point.
        left = [[-10, y, 10] for y in range(4)]
        right = [[0, y, 1] for y in range(5)]
        listings = left + right
        sizes = [len(brute_booked(listings, i)) for i in range(len(listings))]
        self.assertEqual([chain_size(listings, i) for i in range(len(listings))], sizes)
        self.check(listings, 9)

    def test_input_is_not_changed(self):
        listings = [list(entry) for entry in DIAMOND]
        max_chain_bookings(listings)
        max_chain_bookings_fast(listings)
        best_first_booking(listings)
        self.assertEqual(listings, DIAMOND)


class ChainSize(unittest.TestCase):
    def test_each_start(self):
        self.assertEqual([chain_size(SOURCE, i) for i in range(3)], [2, 1, 1])
        self.assertEqual([chain_size(TOUCHING, i) for i in range(2)], [2, 1])
        self.assertEqual([chain_size(DIAMOND, i) for i in range(4)], [4, 2, 2, 1])

    def test_bad_start(self):
        for start in (-1, 3, True, 1.0, None):
            with self.subTest(start=start), self.assertRaises(ValueError):
                chain_size(SOURCE, start)
        with self.assertRaises(ValueError):
            chain_size([], 0)


class BestFirstBooking(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_first_booking(SOURCE), (0, [0, 2]))
        self.assertEqual(best_first_booking(DIAMOND), (0, [0, 1, 2, 3]))
        self.assertEqual(best_first_booking(BIG_RADIUS), (1, [1, 2, 3]))

    def test_tie_goes_to_the_smallest_start(self):
        self.assertEqual(best_first_booking(LINE), (0, [0, 1, 2]))
        self.assertEqual(best_first_booking([[0, 0, 0], [9, 0, 0]]), (0, [0]))

    def test_last_start_can_win(self):
        self.assertEqual(
            best_first_booking([[0, 0, 0], [1, 0, 1], [3, 0, 2]]), (2, [0, 1, 2])
        )

    def test_empty(self):
        self.assertIsNone(best_first_booking([]))


class BadInput(unittest.TestCase):
    def test_bad_listings(self):
        bad = ([0, 0], [0, 0, 1, 1], [0, 0, -1], [0.5, 0, 1], [0, "1", 1], [0, 0, True],
               [], 5, None, "abc")
        for entry in bad:
            listings = [[0, 0, 1], entry]
            with self.subTest(entry=entry):
                for function in (
                    max_chain_bookings,
                    max_chain_bookings_fast,
                    best_first_booking,
                ):
                    with self.assertRaises(ValueError):
                        function(listings)
                with self.assertRaises(ValueError):
                    chain_size(listings, 0)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_small_random_maps(self):
        rng = random.Random(15)
        for _ in range(1500):
            n = rng.randint(1, 9)
            side = rng.choice((3, 8, 15))
            listings = [
                [rng.randint(-side, side), rng.randint(-side, side), rng.randint(0, 7)]
                for _ in range(n)
            ]
            booked = [brute_booked(listings, start) for start in range(n)]
            sizes = [len(group) for group in booked]
            best = max(sizes)
            first = sizes.index(best)
            with self.subTest(listings=listings):
                self.assertEqual([chain_size(listings, i) for i in range(n)], sizes)
                self.assertEqual(max_chain_bookings(listings), best)
                self.assertEqual(max_chain_bookings_fast(listings), best)
                self.assertEqual(best_first_booking(listings), (first, booked[first]))

    def test_medium_random_maps(self):
        rng = random.Random(2026)
        for _ in range(15):
            listings = [
                [rng.randint(0, 200), rng.randint(0, 200), rng.randint(0, 25)]
                for _ in range(80)
            ]
            self.assertEqual(
                max_chain_bookings_fast(listings), max_chain_bookings(listings)
            )


if __name__ == "__main__":
    unittest.main()
