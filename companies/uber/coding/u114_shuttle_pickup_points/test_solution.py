import itertools
import random
import unittest

from solution import (
    better_pickups,
    k_shuttle_pickups,
    pickups_from_allowed,
    pickups_on_a_line,
    total_distance,
)

TWO_GROUPS = [(0, 0), (10, 10), (0, 2), (2, 0), (10, 12), (12, 10)]
RECTANGLE = [(0, 0), (0, 2), (10, 0), (10, 2)]
REPEATED = [(1, 1), (1, 1), (5, 5)]


def l1(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def walked(points, pickups):
    return sum(min(l1(p, s) for s in pickups) for p in points)


def grid(points):
    """Every location that uses an x and a y of some rider. A best answer lies here."""
    return list(itertools.product(sorted({x for x, _ in points}),
                                  sorted({y for _, y in points})))


def smallest_total(points, k, spots):
    """Try every choice of k spots."""
    return min(
        walked(points, chosen)
        for chosen in itertools.combinations_with_replacement(spots, k)
    )


def random_points(rng, n, size):
    return [(rng.randint(-size, size), rng.randint(-size, size)) for _ in range(n)]


class PickupTestCase(unittest.TestCase):
    def assert_stable(self, points, pickups, spots=None):
        """No pickup can serve its own riders better from another spot."""
        groups = [[] for _ in pickups]
        for p in points:
            distances = [l1(p, s) for s in pickups]
            groups[distances.index(min(distances))].append(p)
        for group, pickup in zip(groups, pickups):
            if group:
                best = min(
                    sum(l1(p, s) for p in group) for s in (spots or grid(group))
                )
                self.assertEqual(
                    sum(l1(p, pickup) for p in group), best, (points, pickups)
                )


class TotalDistanceTests(PickupTestCase):
    def test_small_cases(self):
        self.assertEqual(total_distance([(0, 0), (3, -4)], [(0, 0)]), 7)
        self.assertEqual(total_distance([(0, 0), (3, -4)], [(0, 0), (3, -4)]), 0)
        self.assertEqual(total_distance(RECTANGLE, [(0, 1), (10, 1)]), 4)
        self.assertEqual(total_distance([(2, 2)], [(0, 0), (4, 1), (9, 9)]), 3)

    def test_random_sums(self):
        rng = random.Random(1140)
        for _ in range(200):
            points = random_points(rng, rng.randint(1, 6), 9)
            pickups = random_points(rng, rng.randint(1, 4), 9)
            self.assertEqual(total_distance(points, pickups), walked(points, pickups))

    def test_bad_input(self):
        for points, pickups in (([], [(0, 0)]), ([(0, 0)], []), ([(0,)], [(0, 0)])):
            with self.assertRaises(ValueError):
                total_distance(points, pickups)


class BaseTests(PickupTestCase):
    def test_one_pickup_examples(self):
        for points, total in (
            ([(0, 0), (4, 0), (2, 6)], 10),
            ([(0, 0), (4, 0)], 4),
            ([(7, -3)], 0),
            ([(0, 0), (0, 0), (9, 9)], 18),
        ):
            pickups = k_shuttle_pickups(points, 1)
            self.assertEqual(len(pickups), 1)
            self.assertEqual(walked(points, pickups), total)

    def test_one_pickup_is_exact(self):
        rng = random.Random(114)
        for _ in range(400):
            points = random_points(rng, rng.randint(1, 9), 6)
            pickups = k_shuttle_pickups(points, 1)
            self.assertEqual(
                walked(points, pickups), smallest_total(points, 1, grid(points))
            )

    def test_two_clear_groups(self):
        pickups = k_shuttle_pickups(TWO_GROUPS, 2)
        self.assertEqual(len(pickups), 2)
        self.assert_stable(TWO_GROUPS, pickups)
        self.assertGreaterEqual(walked(TWO_GROUPS, pickups), 8)

    def test_repeated_riders_and_a_pickup_without_riders(self):
        for points, k in ((REPEATED, 2), ([(3, 3)] * 5, 4), (RECTANGLE, 4)):
            pickups = k_shuttle_pickups(points, k)
            self.assertEqual(len(pickups), k)
            self.assert_stable(points, pickups)

    def test_results_are_stable_and_not_below_the_best(self):
        rng = random.Random(1141)
        for _ in range(300):
            points = random_points(rng, rng.randint(2, 6), 5)
            k = rng.randint(1, 2)
            pickups = k_shuttle_pickups(points, k, max_iters=1000)
            self.assertEqual(len(pickups), k)
            self.assert_stable(points, pickups)
            self.assertGreaterEqual(
                walked(points, pickups), smallest_total(points, k, grid(points))
            )

    def test_larger_inputs_are_stable(self):
        rng = random.Random(1142)
        for _ in range(8):
            points = random_points(rng, 150, 40)
            pickups = k_shuttle_pickups(points, rng.randint(2, 8), max_iters=10_000)
            self.assert_stable(points, pickups)

    def test_round_limit_and_untouched_input(self):
        points = random_points(random.Random(1143), 60, 50)
        before = list(points)
        pickups = k_shuttle_pickups(points, 5, max_iters=1)
        self.assertEqual(len(pickups), 5)
        self.assertEqual(points, before)

    def test_bad_input(self):
        for points, k, rounds in (
            ([], 1, 50), (RECTANGLE, 0, 50), (RECTANGLE, 5, 50), (RECTANGLE, True, 50),
            (RECTANGLE, 2.0, 50), (RECTANGLE, 2, 0), (RECTANGLE, 2, 1.5),
            ([(0, 0, 0)], 1, 50), ([(0, 1.5)], 1, 50), ([(0, True)], 1, 50), ([7], 1, 50),
        ):
            with self.subTest(points=points, k=k, rounds=rounds):
                with self.assertRaises(ValueError):
                    k_shuttle_pickups(points, k, rounds)
                with self.assertRaises(ValueError):
                    better_pickups(points, k, 3, rounds)
                with self.assertRaises(ValueError):
                    pickups_from_allowed(points, k, RECTANGLE, rounds)


class BetterTotalTests(PickupTestCase):
    def test_examples_reach_the_best_total(self):
        for points, total in ((RECTANGLE, 4), (REPEATED, 0), (TWO_GROUPS, 8)):
            pickups = better_pickups(points, 2)
            self.assertEqual(len(pickups), 2)
            self.assertEqual(walked(points, pickups), total)

    def test_never_worse_and_repeatable(self):
        rng = random.Random(1144)
        for _ in range(80):
            points = random_points(rng, rng.randint(3, 20), 9)
            k = rng.randint(1, 3)
            pickups = better_pickups(points, k, effort=4, max_iters=500, seed=7)
            self.assert_stable(points, pickups)
            self.assertLessEqual(
                walked(points, pickups),
                walked(points, k_shuttle_pickups(points, k, 500)),
            )
            self.assertEqual(
                pickups, better_pickups(points, k, 4, 500, seed=7)
            )

    def test_no_effort_and_bad_effort(self):
        pickups = better_pickups(RECTANGLE, 2, effort=0)
        self.assertEqual(
            walked(RECTANGLE, pickups),
            walked(RECTANGLE, k_shuttle_pickups(RECTANGLE, 2)),
        )
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                better_pickups(RECTANGLE, 2, effort=bad)


class LineTests(unittest.TestCase):
    def check(self, positions, k, total):
        found, pickups = pickups_on_a_line(positions, k)
        self.assertEqual(found, total, (positions, k))
        self.assertEqual(len(pickups), k)
        self.assertEqual(pickups, sorted(pickups))
        served = sum(min(abs(x - p) for p in pickups) for x in positions)
        self.assertEqual(served, total, (positions, k, pickups))

    def test_examples(self):
        self.check([1, 2, 3, 10, 11, 30], 3, 3)
        self.check([1, 2, 3, 10, 11, 30], 2, 18)

    def test_edges(self):
        self.check([5], 1, 0)
        self.check([4, 4, 4], 2, 0)
        self.check([9, -9], 1, 18)
        self.check([3, 1, 2], 3, 0)

    def test_random_against_every_choice(self):
        rng = random.Random(1145)
        for _ in range(500):
            positions = [rng.randint(-15, 15) for _ in range(rng.randint(1, 7))]
            k = rng.randint(1, min(3, len(positions)))
            total = min(
                sum(min(abs(x - p) for p in chosen) for x in positions)
                for chosen in itertools.combinations_with_replacement(positions, k)
            )
            self.check(positions, k, total)

    def test_bad_input(self):
        for positions, k in (([], 1), ([1], 2), ([1], 0), ([1.5], 1), ([True], 1)):
            with self.assertRaises(ValueError):
                pickups_on_a_line(positions, k)


class AllowedTests(PickupTestCase):
    def test_example(self):
        riders = [(0, 0), (0, 2), (9, 1), (10, 2)]
        allowed = [(5, 5), (0, 1), (9, 2), (1, 0)]
        pickups = pickups_from_allowed(riders, 2, allowed)
        self.assertLessEqual(set(pickups), set(allowed))
        self.assert_stable(riders, pickups, allowed)
        self.assertEqual(walked(riders, [(0, 1), (9, 2)]), 4)
        self.assertEqual(smallest_total(riders, 2, allowed), 4)

    def test_one_pickup_is_exact(self):
        rng = random.Random(1146)
        for _ in range(300):
            riders = random_points(rng, rng.randint(1, 8), 6)
            allowed = random_points(rng, rng.randint(1, 8), 6)
            pickups = pickups_from_allowed(riders, 1, allowed)
            self.assertIn(pickups[0], allowed)
            self.assertEqual(
                walked(riders, pickups), smallest_total(riders, 1, allowed)
            )

    def test_random_results_are_allowed_and_stable(self):
        rng = random.Random(1147)
        for _ in range(300):
            riders = random_points(rng, rng.randint(1, 12), 7)
            allowed = random_points(rng, rng.randint(3, 9), 7)
            k = rng.randint(1, 3)
            pickups = pickups_from_allowed(riders, k, allowed, max_iters=1000)
            self.assertEqual(len(pickups), k)
            self.assertLessEqual(set(pickups), set(allowed))
            self.assert_stable(riders, pickups, allowed)

    def test_more_pickups_than_riders_and_bad_input(self):
        self.assertEqual(len(pickups_from_allowed([(0, 0)], 2, [(5, 5), (1, 1)])), 2)
        for allowed, k in (([], 1), ([(0, 0)], 2), ([(0, 0.5)], 1)):
            with self.assertRaises(ValueError):
                pickups_from_allowed([(0, 0)], k, allowed)


class AdversarialTests(PickupTestCase):
    def test_far_riders_do_not_pull_the_single_pickup(self):
        far = 10**9
        points = [(far, -far), (0, 0), (far, -far), (0, 0), (0, 0)]
        self.assertEqual(walked(points, k_shuttle_pickups(points, 1)), 4 * far)
        self.assertEqual(pickups_on_a_line([-far, 0, far, 0], 2)[0], far)
        self.assertEqual(pickups_on_a_line([-far, 0, far, 0], 3)[0], 0)

    def test_allowed_spot_nearest_to_the_middle_is_not_the_best(self):
        riders = [(0, 0), (2, 0), (2, 0)]
        allowed = [(3, 0), (0, 0)]
        for spots in (allowed, allowed[::-1]):
            self.assertEqual(pickups_from_allowed(riders, 1, spots), [(0, 0)])
        self.assertEqual(walked(riders, [(0, 0)]), 4)
        self.assertEqual(walked(riders, [(3, 0)]), 5)


if __name__ == "__main__":
    unittest.main()
