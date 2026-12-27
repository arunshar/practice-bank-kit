import math
import random
import unittest

from solution import spatial_block_folds


def oracle(points, block_size, folds, buffer):
    """Follow the rules directly with a full scan over all pairs."""

    def block(p):
        return tuple(math.floor(c / block_size) for c in p)

    remaining = [(block(p), i) for i, p in enumerate(points)]
    names = {b for b, _ in remaining}
    if len(names) < folds:
        raise ValueError
    groups = [[] for _ in range(folds)]
    while names:
        sizes = {b: sum(1 for c, _ in remaining if c == b) for b in names}
        largest = max(sizes.values())
        chosen = min(b for b in names if sizes[b] == largest)
        names.remove(chosen)
        lightest = min(range(folds), key=lambda f: (len(groups[f]), f))
        groups[lightest] += [i for b, i in remaining if b == chosen]

    result = []
    for group in groups:
        test = sorted(group)
        train = [
            i
            for i in range(len(points))
            if i not in group
            and all(math.dist(points[i], points[j]) > buffer for j in test)
        ]
        result.append((train, test))
    return result


class SpatialBlockFoldsTest(unittest.TestCase):
    def test_example_one(self):
        points = [(1, 1), (2, 8), (9, 5), (12, 5), (25, 5), (38, 5)]
        self.assertEqual(
            spatial_block_folds(points, 10, 2, 4),
            [([4, 5], [0, 1, 2]), ([0, 1], [3, 4, 5])],
        )

    def test_negative_coordinates(self):
        points = [(-5, 5), (5, 5), (25, 5)]
        self.assertEqual(
            spatial_block_folds(points, 10, 2, 0),
            [([1], [0, 2]), ([0, 2], [1])],
        )

    def test_distance_equal_to_buffer_is_dropped(self):
        points = [(8, 0), (12, 0)]
        self.assertEqual(
            spatial_block_folds(points, 10, 2, 4), [([], [0]), ([], [1])]
        )
        self.assertEqual(
            spatial_block_folds(points, 10, 2, 3), [([1], [0]), ([0], [1])]
        )

    def test_buffer_works_in_every_direction(self):
        for dx, dy in [(3, 0), (-3, 0), (0, 3), (0, -3), (2, -2), (-2, 2)]:
            points = [(0, 0), (dx, dy)]
            self.assertEqual(
                spatial_block_folds(points, 1, 2, 3),
                [([], [0]), ([], [1])]
                if (0, 0) < (dx, dy)
                else [([], [1]), ([], [0])],
            )

    def test_buffer_larger_than_block(self):
        points = [(0, 0), (1, 0), (2, 0), (50, 0)]
        self.assertEqual(
            spatial_block_folds(points, 1, 2, 5), oracle(points, 1, 2, 5)
        )

    def test_shared_positions_stay_together(self):
        points = [(4, 4), (4, 4), (40, 4), (4, 4)]
        self.assertEqual(
            spatial_block_folds(points, 10, 2, 0),
            [([2], [0, 1, 3]), ([0, 1, 3], [2])],
        )

    def test_too_few_blocks(self):
        with self.assertRaises(ValueError):
            spatial_block_folds([(1, 1), (2, 2)], 10, 2, 0)

    def test_random_against_oracle(self):
        rng = random.Random(7007)
        compared = 0
        for _ in range(300):
            size = rng.randint(1, 20)
            points = [
                (rng.randint(-20, 20), rng.randint(-20, 20)) for _ in range(size)
            ]
            args = (points, rng.randint(1, 15), rng.randint(2, 4), rng.randint(0, 12))
            try:
                expected = oracle(*args)
            except ValueError:
                with self.assertRaises(ValueError):
                    spatial_block_folds(*args)
                continue
            compared += 1
            self.assertEqual(spatial_block_folds(*args), expected, args)
        self.assertGreater(compared, 200)

    def test_properties_on_larger_input(self):
        rng = random.Random(7008)
        points = [
            (rng.randint(-5000, 5000), rng.randint(-5000, 5000)) for _ in range(600)
        ]
        result = spatial_block_folds(points, 900, 5, 120)
        tested = sorted(i for _, test in result for i in test)
        self.assertEqual(tested, list(range(600)))
        for train, test in result:
            train_set, test_set = set(train), set(test)
            self.assertFalse(train_set & test_set)
            for i in range(600):
                if i in test_set:
                    continue
                near = min(math.dist(points[i], points[j]) for j in test)
                self.assertEqual(i in train_set, near > 120)


if __name__ == "__main__":
    unittest.main()
