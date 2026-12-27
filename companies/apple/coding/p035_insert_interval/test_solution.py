"""Tests for p035. Run with: practicebank test p035 --target solution"""
import copy
import random
import unittest

from solution import (
    insert_half_open,
    insert_in_place,
    insert_interval,
    insert_many,
    remove_range,
)


def in_place(intervals, new_interval):
    """Run insert_in_place on a deep copy and return the changed copy."""
    work = copy.deepcopy(intervals)
    returned = insert_in_place(work, new_interval)
    if returned is not None:
        raise AssertionError("insert_in_place must return None")
    return work


def brute_closed(pairs):
    """Rebuild closed intervals from covered points on a half-step grid.

    Integer x maps to 2x, so [1, 2] and [3, 4] keep a hole at 2.5.
    """
    points = set()
    for start, end in pairs:
        points.update(range(2 * start, 2 * end + 1))
    result = []
    for point in sorted(points):
        if point - 1 not in points:
            result.append([point // 2, None])
        if point + 1 not in points:
            result[-1][1] = point // 2
    return result


def brute_half_open_insert(intervals, new_interval):
    """Join the new interval with each entry that shares a unit cell."""
    cells = set(range(*new_interval))
    if not cells:
        return [list(pair) for pair in intervals]
    hit = [p for p in intervals if cells & set(range(*p))]
    rest = [list(p) for p in intervals if p not in hit]
    group = hit + [list(new_interval)]
    return sorted(rest + [[min(p[0] for p in group), max(p[1] for p in group)]])


def brute_remove(intervals, removed):
    """Drop unit cells one by one and rebuild the runs inside each entry."""
    gone = set(range(*removed))
    result = []
    for start, end in intervals:
        open_run = False
        for cell in range(start, end):
            if cell in gone:
                open_run = False
            elif open_run:
                result[-1][1] = cell + 1
            else:
                result.append([cell, cell + 1])
                open_run = True
    return result


def random_closed(rng):
    result, position = [], rng.randint(-8, 0)
    for _ in range(rng.randint(0, 6)):
        end = position + rng.randint(0, 3)
        result.append([position, end])
        position = end + rng.randint(1, 4)
    return result


def random_half_open(rng):
    result, position = [], rng.randint(-8, 0)
    for _ in range(rng.randint(0, 6)):
        end = position + rng.randint(1, 4)
        result.append([position, end])
        position = end + rng.randint(0, 3)
    return result


def random_pair(rng):
    start = rng.randint(-12, 22)
    return [start, start + rng.randint(0, 9)]


class CountingList(list):
    """A list that counts how many entries are read from it."""

    reads = 0

    def __getitem__(self, index):
        found = super().__getitem__(index)
        self.reads += len(found) if isinstance(index, slice) else 1
        return found

    def __iter__(self):
        for item in super().__iter__():
            self.reads += 1
            yield item


# (stored intervals, new interval, answer), with both ends included
CLOSED_CASES = [
    # The five examples of question.md
    ([[1, 4], [7, 9], [12, 15]], [8, 10], [[1, 4], [7, 10], [12, 15]]),
    (
        [[1, 2], [4, 6], [8, 9], [11, 13], [20, 25]],
        [5, 12],
        [[1, 2], [4, 13], [20, 25]],
    ),
    ([[1, 3], [6, 8]], [3, 6], [[1, 8]]),
    ([[1, 2], [9, 10]], [4, 5], [[1, 2], [4, 5], [9, 10]]),
    ([], [5, 7], [[5, 7]]),
    # Before and after every entry
    ([[5, 6], [8, 9]], [1, 2], [[1, 2], [5, 6], [8, 9]]),
    ([[5, 6], [8, 9]], [11, 12], [[5, 6], [8, 9], [11, 12]]),
    # Touching on one side only
    ([[1, 3], [6, 8]], [3, 4], [[1, 4], [6, 8]]),
    ([[1, 3], [6, 8]], [5, 6], [[1, 3], [5, 8]]),
    # Neighboring integers do not touch
    ([[1, 2], [5, 6]], [3, 4], [[1, 2], [3, 4], [5, 6]]),
    # The new interval covers everything, or lies inside one entry
    ([[2, 3], [5, 6], [8, 9]], [0, 20], [[0, 20]]),
    ([[1, 10], [12, 13]], [4, 5], [[1, 10], [12, 13]]),
    ([[1, 10]], [1, 10], [[1, 10]]),
    # Single points
    ([[1, 4], [7, 9]], [5, 5], [[1, 4], [5, 5], [7, 9]]),
    ([[1, 4], [7, 9]], [4, 4], [[1, 4], [7, 9]]),
    ([[3, 3], [5, 5]], [3, 5], [[3, 5]]),
    # Negative values
    ([[-9, -7], [-3, -1]], [-7, -4], [[-9, -4], [-3, -1]]),
]


class InsertIntervalTest(unittest.TestCase):
    def test_examples_and_edges(self):
        for stored, new, answer in CLOSED_CASES:
            with self.subTest(stored=stored, new=new):
                self.assertEqual(insert_interval(stored, new), answer)

    def test_inputs_are_not_changed_or_shared(self):
        stored, new = [[1, 2], [5, 6], [9, 9]], [6, 7]
        result = insert_interval(stored, new)
        for pair in result:
            pair[0] = -99
        self.assertEqual(stored, [[1, 2], [5, 6], [9, 9]])
        self.assertEqual(new, [6, 7])

    def test_bad_pairs(self):
        for bad in ([], [1], [1, 2, 3], [4, 3]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    insert_interval([[1, 2]], bad)
                with self.assertRaises(ValueError):
                    insert_interval([bad], [1, 2])

    def test_bad_stored_order(self):
        for stored in ([[5, 6], [1, 2]], [[1, 4], [3, 6]], [[1, 2], [2, 3]]):
            with self.subTest(stored=stored):
                with self.assertRaises(ValueError):
                    insert_interval(stored, [20, 21])

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(4000):
            stored, new = random_closed(rng), random_pair(rng)
            self.assertEqual(
                insert_interval(stored, new),
                brute_closed(stored + [new]),
                (stored, new),
            )

    def test_nan_endpoint_is_rejected(self):
        nan = float("nan")
        for bad in ([nan, 1], [1, nan], [nan, nan]):
            for function in (insert_interval, insert_in_place, insert_half_open, remove_range):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([[1, 2]], bad)

    def test_huge_values_and_tuples(self):
        big = 10**400
        self.assertEqual(insert_interval(((-big, -1), (big, big + 1)), (0, big)),
                         [[-big, -1], [0, big + 1]])

    def test_every_new_interval_around_single_points(self):
        stored = [[-2, -2], [0, 0], [1, 1], [3, 3]]
        for start in range(-4, 6):
            for end in range(start, 6):
                expected = brute_closed(stored + [[start, end]])
                with self.subTest(new=[start, end]):
                    self.assertEqual(insert_interval(stored, [start, end]), expected)
                    self.assertEqual(in_place(stored, [start, end]), expected)
                    self.assertEqual(insert_many(stored, [[start, end]] * 2), expected)

    def test_large_input(self):
        stored = [[4 * i, 4 * i + 1] for i in range(100_000)]
        result = insert_interval(stored, [5, 399_990])
        self.assertEqual(result, [[0, 1], [4, 399_990], [399_992, 399_993],
                                  [399_996, 399_997]])


class InsertInPlaceTest(unittest.TestCase):
    def test_examples_and_edges(self):
        for stored, new, answer in CLOSED_CASES:
            with self.subTest(stored=stored, new=new):
                self.assertEqual(in_place(stored, new), answer)

    def test_bad_new_interval_leaves_list_alone(self):
        for bad in ([], [1], [1, 2, 3], [4, 3]):
            stored = [[1, 2], [5, 6]]
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    insert_in_place(stored, bad)
                self.assertEqual(stored, [[1, 2], [5, 6]])

    def test_new_pair_is_not_shared(self):
        stored, new = [[1, 2]], [5, 6]
        insert_in_place(stored, new)
        stored[1][0] = -99
        self.assertEqual(new, [5, 6])

    def test_reads_few_entries(self):
        size = 50_000
        for new in ([-5, -4], [100_002, 100_005], [4 * size, 4 * size + 1]):
            with self.subTest(new=new):
                stored = CountingList([4 * i, 4 * i + 1] for i in range(size))
                stored.reads = 0
                insert_in_place(stored, new)
                self.assertLess(stored.reads, 200)

    def test_random_sequences(self):
        rng = random.Random(57)
        for _ in range(500):
            stored = random_closed(rng)
            for _ in range(8):
                new = random_pair(rng)
                expected = brute_closed(stored + [new])
                insert_in_place(stored, new)
                self.assertEqual(stored, expected, new)


class InsertHalfOpenTest(unittest.TestCase):
    def test_cases(self):
        cases = [
            ([[1, 2], [4, 6]], [2, 5], [[1, 2], [2, 6]]),
            ([[1, 3], [6, 8]], [3, 6], [[1, 3], [3, 6], [6, 8]]),
            ([[1, 2], [2, 4]], [1, 3], [[1, 4]]),
            ([[1, 2], [2, 4]], [3, 9], [[1, 2], [2, 9]]),
            ([], [1, 2], [[1, 2]]),
            ([[5, 6]], [1, 5], [[1, 5], [5, 6]]),
            ([[1, 9]], [4, 4], [[1, 9]]),
            ([], [4, 4], []),
        ]
        for stored, new, answer in cases:
            with self.subTest(stored=stored, new=new):
                self.assertEqual(insert_half_open(stored, new), answer)

    def test_bad_input(self):
        for stored in ([[1, 3], [2, 5]], [[4, 5], [1, 2]], [[3, 3]], [[1]]):
            for new in ([8, 9], [8, 8]):
                with self.subTest(stored=stored, new=new):
                    with self.assertRaises(ValueError):
                        insert_half_open(stored, new)
        with self.assertRaises(ValueError):
            insert_half_open([], [2, 1])

    def test_empty_insert_returns_a_copy(self):
        stored = [[1, 2]]
        insert_half_open(stored, [7, 7])[0][0] = -99
        self.assertEqual(stored, [[1, 2]])

    def test_random_against_brute_force(self):
        rng = random.Random(135)
        for _ in range(4000):
            stored, new = random_half_open(rng), random_pair(rng)
            self.assertEqual(
                insert_half_open(stored, new),
                brute_half_open_insert(stored, new),
                (stored, new),
            )


class InsertManyTest(unittest.TestCase):
    def test_cases(self):
        cases = [
            ([[1, 2], [8, 9]], [[9, 11], [2, 3], [3, 5]], [[1, 5], [8, 11]]),
            ([[1, 2]], [], [[1, 2]]),
            ([], [[4, 5], [1, 2], [2, 3]], [[1, 3], [4, 5]]),
            ([], [], []),
            ([[1, 10]], [[2, 3], [4, 5]], [[1, 10]]),
        ]
        for stored, new, answer in cases:
            with self.subTest(stored=stored, new=new):
                self.assertEqual(insert_many(stored, new), answer)

    def test_inputs_are_not_changed(self):
        stored, new = [[1, 2], [6, 7]], [[7, 9], [2, 3]]
        insert_many(stored, new)
        self.assertEqual(stored, [[1, 2], [6, 7]])
        self.assertEqual(new, [[7, 9], [2, 3]])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            insert_many([[1, 2], [2, 3]], [])
        with self.assertRaises(ValueError):
            insert_many([[1, 2]], [[3, 4], [6, 5]])

    def test_random_against_brute_force(self):
        rng = random.Random(235)
        for _ in range(2500):
            stored = random_closed(rng)
            new = [random_pair(rng) for _ in range(rng.randint(0, 5))]
            self.assertEqual(
                insert_many(stored, new), brute_closed(stored + new), (stored, new)
            )


class RemoveRangeTest(unittest.TestCase):
    def test_cases(self):
        cases = [
            ([[1, 5], [6, 10]], [3, 7], [[1, 3], [7, 10]]),
            ([[1, 10]], [4, 6], [[1, 4], [6, 10]]),
            ([[1, 10]], [1, 10], []),
            ([[1, 10]], [5, 5], [[1, 10]]),
            ([[1, 3], [3, 6]], [6, 9], [[1, 3], [3, 6]]),
            ([[4, 6]], [1, 4], [[4, 6]]),
            ([], [1, 2], []),
        ]
        for stored, removed, answer in cases:
            with self.subTest(stored=stored, removed=removed):
                self.assertEqual(remove_range(stored, removed), answer)

    def test_bad_input(self):
        for stored, removed in (
            ([[1, 2]], [5, 4]),
            ([[1, 4], [2, 6]], [8, 9]),
            ([[2, 2]], [8, 9]),
        ):
            with self.subTest(stored=stored, removed=removed):
                with self.assertRaises(ValueError):
                    remove_range(stored, removed)

    def test_random_against_brute_force(self):
        rng = random.Random(335)
        for _ in range(4000):
            stored, removed = random_half_open(rng), random_pair(rng)
            self.assertEqual(
                remove_range(stored, removed),
                brute_remove(stored, removed),
                (stored, removed),
            )


if __name__ == "__main__":
    unittest.main()
