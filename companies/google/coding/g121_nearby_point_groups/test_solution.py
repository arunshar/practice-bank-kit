import math
import random
import unittest

from solution import (
    PointClusters,
    cluster_counts_for_radii,
    count_point_clusters,
    list_point_clusters,
)

# (points, radius, clusters)
CASES = [
    ([(0, 0), (4, 0), (8, 0)], 5, [[0, 1, 2]]),
    ([(0, 0), (4, 0), (8, 0)], 3, [[0], [1], [2]]),
    ([(0, 0), (3, 4)], 5, [[0, 1]]),
    ([(0, 0), (3, 4)], 4, [[0], [1]]),
    ([(0, 0), (1, 1)], 1, [[0], [1]]),
    ([(2, 2), (2, 2), (2, 3)], 0, [[0, 1], [2]]),
    ([(0, 0), (10, 0), (1, 0), (11, 0), (5, 9)], 1, [[0, 2], [1, 3], [4]]),
    ([(-1, 0), (1, 0)], 2, [[0, 1]]),
    ([(-1, -1), (0, 0)], 1, [[0], [1]]),
    ([(7, 7)], 0, [[0]]),
    ([], 3, []),
]


def brute(points, radius):
    """Mark every pair that some chain of links joins. Equal rows are clusters."""
    n = len(points)
    reach = [[math.dist(p, q) <= radius for q in points] for p in points]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if reach[i][k] and reach[k][j]:
                    reach[i][j] = True
    clusters = {tuple(j for j in range(n) if row[j]) for row in reach}
    return sorted(list(cluster) for cluster in clusters)


def count_by_adding(points, radius):
    clusters = PointClusters(radius)
    for x, y in points:
        clusters.add(x, y)
    return clusters.count


def count_from_radii(points, radius):
    return cluster_counts_for_radii(points, [radius])[0]


COUNTERS = (count_point_clusters, count_by_adding, count_from_radii)


class CountTests(unittest.TestCase):
    def test_cases(self):
        for points, radius, clusters in CASES:
            with self.subTest(points=points, radius=radius):
                self.assertEqual(brute(points, radius), clusters)
                self.assertEqual(list_point_clusters(points, radius), clusters)
                for counter in COUNTERS:
                    self.assertEqual(counter(points, radius), len(clusters))

    def test_two_clusters_joined_by_the_last_point(self):
        points = [(0, 0), (1, 0), (4, 0), (5, 0)]
        for counter in COUNTERS:
            self.assertEqual(counter(points, 2), 2)
            self.assertEqual(counter([*points, (3, 0)], 2), 1)
            self.assertEqual(counter([*points, (2, 5)], 2), 3)

    def test_one_point_joins_four_clusters(self):
        arms = [(3, 0), (-3, 0), (0, 3), (0, -3)]
        for counter in COUNTERS:
            self.assertEqual(counter(arms, 3), 4)
            self.assertEqual(counter([*arms, (0, 0)], 3), 1)
            self.assertEqual(counter([*arms, (0, 0), (0, 0)], 3), 1)

    def test_grid_borders_around_zero(self):
        # Every pair here is exactly 5 apart or just over it, in each direction.
        for x, y in [(5, 0), (-5, 0), (0, -5), (3, -4), (-4, -3), (-3, 4)]:
            for base in [(0, 0), (4, 4), (-1, -1), (-5, 5)]:
                near = (base[0] + x, base[1] + y)
                far = (near[0] + (1 if x >= 0 else -1), near[1] + (1 if y >= 0 else -1))
                for counter in COUNTERS:
                    with self.subTest(base=base, near=near, far=far):
                        self.assertEqual(counter([base, near], 5), 1)
                        self.assertEqual(counter([base, far], 5), 2)

    def test_very_large_coordinates_are_exact(self):
        # The distance is 1 more than the radius, which a float cannot show.
        far = 10**20
        for counter in COUNTERS:
            self.assertEqual(counter([(0, 0), (far + 1, 0)], far), 2)
            self.assertEqual(counter([(0, 0), (far, 0)], far), 1)

    def test_long_chain(self):
        points = [(2 * i, 0) for i in range(1500)]
        random.Random(1).shuffle(points)
        for counter in COUNTERS:
            self.assertEqual(counter(points, 2), 1)
            self.assertEqual(counter(points, 1), 1500)
        self.assertEqual(list_point_clusters(points, 2), [list(range(1500))])

    def test_input_is_not_changed(self):
        points = [[0, 0], [4, 0], [9, 9]]
        for function in (*COUNTERS, list_point_clusters):
            function(points, 5)
            self.assertEqual(points, [[0, 0], [4, 0], [9, 9]])

    def test_bad_input(self):
        for function in (*COUNTERS, list_point_clusters):
            for bad in ((0, 1.5), (True, 0), (0, "1"), (None, 0)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function([(0, 0), bad], 2)
            for radius in (-1, 1.5, True, None, "2"):
                with self.subTest(radius=radius), self.assertRaises(ValueError):
                    function([(0, 0)], radius)
        for bad in ((1,), (1, 2, 3), 5, None, {1, 2}):
            for function in (count_point_clusters, count_from_radii, list_point_clusters):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function([bad], 2)

    def test_random_against_all_chains(self):
        rng = random.Random(121)
        for _ in range(700):
            size = rng.choice([3, 6, 12])
            points = [
                (rng.randint(-size, size), rng.randint(-size, size))
                for _ in range(rng.randint(0, 10))
            ]
            radius = rng.randint(0, 6)
            expected = brute(points, radius)
            with self.subTest(points=points, radius=radius):
                self.assertEqual(list_point_clusters(points, radius), expected)
                for counter in COUNTERS:
                    self.assertEqual(counter(points, radius), len(expected))


class AddingTests(unittest.TestCase):
    def test_example(self):
        clusters = PointClusters(2)
        self.assertEqual(clusters.count, 0)
        answers = [clusters.add(x, 0) for x in (0, 4, 9, 2, 2)]
        self.assertEqual(answers, [1, 2, 3, 2, 2])
        self.assertEqual(clusters.count, 2)

    def test_bad_point_changes_nothing(self):
        clusters = PointClusters(2)
        clusters.add(0, 0)
        for bad in (1.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                clusters.add(0, bad)
        self.assertEqual(clusters.count, 1)
        self.assertEqual(clusters.add(1, 1), 1)

    def test_random_after_every_point(self):
        rng = random.Random(122)
        for _ in range(80):
            radius, points = rng.randint(0, 5), []
            clusters = PointClusters(radius)
            for _ in range(12):
                points.append((rng.randint(-9, 9), rng.randint(-9, 9)))
                self.assertEqual(
                    clusters.add(*points[-1]), len(brute(points, radius)), (points, radius)
                )


class RadiiTests(unittest.TestCase):
    def test_example(self):
        points = [(0, 0), (3, 4), (3, 6), (20, 0)]
        self.assertEqual(
            cluster_counts_for_radii(points, [0, 1, 2, 4, 5, 17, 18]),
            [4, 4, 3, 3, 2, 2, 1],
        )
        self.assertEqual(cluster_counts_for_radii(points, [18, 0]), [1, 4])
        self.assertEqual(cluster_counts_for_radii(points, []), [])
        self.assertEqual(cluster_counts_for_radii([], [1, 2]), [0, 0])

    def test_random(self):
        rng = random.Random(123)
        for _ in range(150):
            points = [
                (rng.randint(0, 12), rng.randint(0, 12)) for _ in range(rng.randint(0, 9))
            ]
            radii = list(range(18))
            rng.shuffle(radii)
            self.assertEqual(
                cluster_counts_for_radii(points, radii),
                [len(brute(points, radius)) for radius in radii],
            )


if __name__ == "__main__":
    unittest.main()
