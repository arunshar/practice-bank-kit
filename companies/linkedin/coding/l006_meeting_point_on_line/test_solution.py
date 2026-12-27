import itertools
import random
import unittest
from fractions import Fraction as F

from solution import (
    MeetingPointTracker,
    best_meeting_point,
    best_squared_point,
    optimal_interval,
    place_k_points_absolute,
    place_k_points_squared,
    total_distance,
)

BAD_LISTS = ([], [1, 2.5], [1, "2"], [None], [True, 2])


def brute_total(xs, p):
    return sum(abs(x - p) for x in xs)


def brute_one(xs):
    """Try every half-integer point in the range. Return (lowest, highest, total)."""
    points = [F(i, 2) for i in range(2 * min(xs) - 2, 2 * max(xs) + 3)]
    totals = [brute_total(xs, p) for p in points]
    low = min(totals)
    winners = [p for p, t in zip(points, totals) if t == low]
    return winners[0], winners[-1], low


def brute_k_absolute(xs, k):
    spots = range(min(xs), max(xs) + 1)
    k = min(k, len(spots))
    return min(sum(min(abs(x - c) for c in chosen) for x in xs)
               for chosen in itertools.combinations(spots, k))


def brute_k_squared(xs, k):
    """Try every assignment of people to k groups, consecutive or not."""
    best = None
    for labels in itertools.product(range(k), repeat=len(xs)):
        total = F(0)
        for g in range(k):
            group = [x for x, label in zip(xs, labels) if label == g]
            if group:
                mean = F(sum(group), len(group))
                total += sum((x - mean) ** 2 for x in group)
        if best is None or total < best:
            best = total
    return best


def paid(xs, points, power):
    return sum(min(abs(x - c) for c in points) ** power for x in xs)


class TestOnePoint(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([1, 2, 9], (2, 8), (2, 2)),
            ([10, 1, 4, 7], (4, 12), (4, 7)),
            ([5], (5, 0), (5, 5)),
            ([3, 3, 3, 100], (3, 97), (3, 3)),
            ([-5, 0, -1], (-1, 5), (-1, -1)),
        ]
        for xs, best, interval in cases:
            with self.subTest(xs=xs):
                self.assertEqual(best_meeting_point(xs), best)
                self.assertEqual(optimal_interval(xs), interval)

    def test_two_points_and_all_equal(self):
        self.assertEqual(best_meeting_point([8, 2]), (2, 6))
        self.assertEqual(optimal_interval([8, 2]), (2, 8))
        self.assertEqual(best_meeting_point([7, 7, 7, 7]), (7, 0))
        self.assertEqual(optimal_interval([7, 7, 7, 7]), (7, 7))

    def test_total_distance(self):
        self.assertEqual(total_distance([10, 1, 4, 7], 6), 12)
        self.assertEqual(total_distance([10, 1, 4, 7], 0), 22)
        self.assertEqual(total_distance([0, 1], F(1, 3)), 1)

    def test_total_outside_and_inside_interval(self):
        xs = [10, 1, 4, 7]
        for p in (4, F(9, 2), 5, 7):
            self.assertEqual(total_distance(xs, p), 12)
        for p in (F(39, 10), F(71, 10)):
            self.assertGreater(total_distance(xs, p), 12)

    def test_huge_values_are_exact(self):
        big = 10 ** 30
        self.assertEqual(best_meeting_point([big, -big, big + 1]), (big, 2 * big + 1))

    def test_input_is_not_changed(self):
        xs = [9, 1, 5, 5, 0]
        copy = list(xs)
        best_meeting_point(xs)
        optimal_interval(xs)
        best_squared_point(xs)
        place_k_points_squared(xs, 2)
        place_k_points_absolute(xs, 2)
        self.assertEqual(xs, copy)

    def test_tuple_input(self):
        self.assertEqual(best_meeting_point((3, 1, 2)), (2, 2))

    def test_invalid(self):
        for bad in BAD_LISTS:
            for f in (best_meeting_point, optimal_interval, best_squared_point):
                with self.subTest(f=f.__name__, bad=bad), self.assertRaises(ValueError):
                    f(bad)
            with self.assertRaises(ValueError):
                total_distance(bad, 0)
        for point in (True, 1.5, None):
            with self.assertRaises(ValueError):
                total_distance([1, 2], point)

    def test_random_against_brute(self):
        rng = random.Random(6)
        for _ in range(500):
            xs = [rng.randint(-8, 8) for _ in range(rng.randint(1, 9))]
            low, high, total = brute_one(xs)
            self.assertEqual(best_meeting_point(xs), (low, total), xs)
            self.assertEqual(optimal_interval(xs), (low, high), xs)

    def test_large_inputs(self):
        n = 200_000
        self.assertEqual(best_meeting_point(list(range(n))), (n // 2 - 1, (n // 2) ** 2))
        self.assertEqual(best_meeting_point([4] * n), (4, 0))


class TestSquaredPoint(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(best_squared_point([1, 2, 9]), (4, 38))
        self.assertEqual(best_squared_point([0, 1]), (F(1, 2), F(1, 2)))
        self.assertEqual(best_squared_point([-3]), (-3, 0))

    def test_random_no_nearby_point_is_better(self):
        rng = random.Random(7)
        for _ in range(200):
            xs = [rng.randint(-20, 20) for _ in range(rng.randint(1, 8))]
            point, total = best_squared_point(xs)
            self.assertEqual(total, sum((x - point) ** 2 for x in xs))
            for i in range(-44, 45):
                q = F(i, 2)
                self.assertGreaterEqual(sum((x - q) ** 2 for x in xs), total)
            for step in (F(-1, 1000), F(1, 1000)):
                self.assertGreater(sum((x - point - step) ** 2 for x in xs), total)


class TestKPoints(unittest.TestCase):
    def check_points(self, xs, k, total, points, power):
        self.assertTrue(1 <= len(points) <= k)
        self.assertEqual(list(points), sorted(set(points)))
        self.assertEqual(paid(xs, points, power), total)

    def test_examples(self):
        self.assertEqual(place_k_points_squared([1, 2, 9, 11], 2), (F(5, 2), [F(3, 2), 10]))
        xs = [1, 4, 8, 10, 20]
        total, points = place_k_points_absolute(xs, 3)
        self.assertEqual(total, 5)
        self.check_points(xs, 3, total, points, 1)

    def test_k_one_matches_single_point(self):
        xs = [4, -2, 9, 9, 1, 0]
        point, total = best_squared_point(xs)
        self.assertEqual(place_k_points_squared(xs, 1), (total, [point]))
        self.assertEqual(place_k_points_absolute(xs, 1)[0], best_meeting_point(xs)[1])

    def test_k_reaches_or_passes_distinct_count(self):
        xs = [5, 1, 5, 1, 3]
        for k in (3, 4, 5, 50):
            for f in (place_k_points_squared, place_k_points_absolute):
                with self.subTest(k=k, f=f.__name__):
                    self.assertEqual(f(xs, k), (0, [1, 3, 5]))
        self.assertEqual(place_k_points_squared([2, 2, 2], 2), (0, [2]))

    def test_invalid(self):
        for f in (place_k_points_squared, place_k_points_absolute):
            for bad in BAD_LISTS:
                with self.assertRaises(ValueError):
                    f(bad, 1)
            for k in (0, -1, True, 1.0, None):
                with self.subTest(f=f.__name__, k=k), self.assertRaises(ValueError):
                    f([1, 2, 3], k)

    def test_random_against_brute(self):
        rng = random.Random(8)
        for _ in range(150):
            xs = [rng.randint(-9, 9) for _ in range(rng.randint(1, 6))]
            k = rng.randint(1, 3)
            total, points = place_k_points_squared(xs, k)
            self.assertEqual(total, brute_k_squared(xs, k), (xs, k))
            self.check_points(xs, k, total, points, 2)
        for _ in range(200):
            xs = [rng.randint(0, 12) for _ in range(rng.randint(1, 8))]
            k = rng.randint(1, 4)
            total, points = place_k_points_absolute(xs, k)
            self.assertEqual(total, brute_k_absolute(xs, k), (xs, k))
            self.check_points(xs, k, total, points, 1)

    def test_medium_against_full_table(self):
        """Compare with a plain table that tries every last group on longer lists."""
        rng = random.Random(9)
        for _ in range(12):
            xs = sorted(rng.randint(0, 200) for _ in range(rng.randint(20, 35)))
            n, k = len(xs), rng.randint(2, 6)
            for power, f in ((1, place_k_points_absolute), (2, place_k_points_squared)):
                price = {}
                for a in range(n):
                    for b in range(a + 1, n + 1):
                        group = xs[a:b]
                        c = group[len(group) // 2] if power == 1 else F(sum(group), len(group))
                        price[a, b] = sum(abs(x - c) ** power for x in group)
                row = [0] + [price[0, b] for b in range(1, n + 1)]
                for _ in range(k - 1):
                    row = [0] + [min(row[a] + price[a, b] for a in range(b)) for b in range(1, n + 1)]
                total, points = f(xs, k)
                self.assertEqual(total, row[n])
                self.check_points(xs, k, total, points, power)

    def test_few_hundred_positions(self):
        xs = [100 * g + offset for g in range(20) for offset in range(-7, 8)]
        total, points = place_k_points_squared(xs, 20)
        self.assertEqual((total, points), (20 * 280, [100 * g for g in range(20)]))
        total, points = place_k_points_absolute(xs, 20)
        self.assertEqual((total, points), (20 * 56, [100 * g for g in range(20)]))


class TestTracker(unittest.TestCase):
    def test_small_stream(self):
        t = MeetingPointTracker()
        seen = []
        for x in [10, 1, 4, 7, 7]:
            t.add(x)
            seen.append(t.best())
        self.assertEqual(seen, [(10, 0), (1, 9), (4, 9), (4, 12), (7, 12)])

    def test_invalid(self):
        t = MeetingPointTracker()
        with self.assertRaises(ValueError):
            t.best()
        t.add(3)
        for bad in (True, 1.5, "2", None):
            with self.assertRaises(ValueError):
                t.add(bad)
        self.assertEqual(t.best(), (3, 0))

    def test_random_against_brute(self):
        rng = random.Random(10)
        for _ in range(60):
            t = MeetingPointTracker()
            xs = []
            for _ in range(rng.randint(1, 20)):
                x = rng.randint(-10, 10)
                xs.append(x)
                t.add(x)
                low, _, total = brute_one(xs)
                self.assertEqual(t.best(), (low, total), xs)

    def test_long_sorted_streams(self):
        n = 50_000
        for stream in (range(n), range(n - 1, -1, -1)):
            t = MeetingPointTracker()
            for x in stream:
                t.add(x)
            self.assertEqual(t.best(), (n // 2 - 1, (n // 2) ** 2))


class TestAdversarial(unittest.TestCase):
    def test_smallest_optimum_for_every_small_multiset(self):
        for n in range(1, 6):
            for xs in itertools.product(range(-1, 3), repeat=n):
                low, high, total = brute_one(xs)
                self.assertEqual(best_meeting_point(xs), (low, total), xs)
                self.assertEqual(optimal_interval(xs), (low, high), xs)

    def test_k_points_stay_exact_for_huge_values(self):
        # The squares pass 2 ** 53, so a float table would lose the small gaps.
        big = 10 ** 20
        xs = [big + 1, -big, big, -big - 3]
        self.assertEqual(place_k_points_squared(xs, 2),
                         (5, [F(-2 * big - 3, 2), F(2 * big + 1, 2)]))
        total, points = place_k_points_absolute(xs, 2)
        self.assertEqual(total, 4)
        self.assertEqual(paid(xs, points, 1), 4)

    def test_far_position_takes_its_own_point(self):
        self.assertEqual(place_k_points_squared([0, 0, 0, 1, 1000], 2),
                         (F(3, 4), [F(1, 4), 1000]))

    def test_tracker_with_ties_and_negatives(self):
        t = MeetingPointTracker()
        seen = []
        for x in [0, 0, -3, -3, -3, 0]:
            t.add(x)
            seen.append(t.best())
        self.assertEqual(seen, [(0, 0), (0, 0), (0, 3), (-3, 6), (-3, 6), (-3, 9)])


if __name__ == "__main__":
    unittest.main()
