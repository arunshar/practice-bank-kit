"""Tests for p009. Functions that return a list may use any output order."""
import copy
import itertools
import random
import unittest

from solution import (
    merge_half_open,
    merge_intervals,
    merge_intervals_in_range,
    merge_sorted_stream,
    merge_with_gap,
)


def normalize(result):
    """Turn a result into a sorted list of tuples so that order is ignored."""
    return sorted(tuple(pair) for pair in result)


def brute_force(intervals, joined):
    """Group intervals by the pairwise rule `joined`, then span each group."""
    unseen = [tuple(pair) for pair in intervals]
    spans = []
    while unseen:
        group = [unseen.pop()]
        for member in group:  # group grows while we walk it
            near = [other for other in unseen if joined(member, other)]
            unseen = [other for other in unseen if not joined(member, other)]
            group.extend(near)
        spans.append((min(s for s, _ in group), max(e for _, e in group)))
    return sorted(spans)


def share_closed_point(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])


def share_half_open_point(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])


def random_intervals(rng, low=0, high=30, longest=6, most=12):
    result = []
    for _ in range(rng.randint(0, most)):
        start = rng.randint(low, high)
        result.append([start, rng.randint(start, min(high, start + longest))])
    return result


# Closed-interval cases that the base, small-range and stream versions share.
CLOSED_CASES = [
    ("source example 1", [[1, 3], [1, 5], [6, 7]], [(1, 5), (6, 7)]),
    ("source example 2", [[1, 2], [2, 3]], [(1, 3)]),
    ("bank example 3", [[8, 9], [1, 10], [2, 3], [12, 12]], [(1, 10), (12, 12)]),
    ("source note, neighbors stay apart", [[1, 2], [3, 4]], [(1, 2), (3, 4)]),
    ("single", [[4, 9]], [(4, 9)]),
    ("empty input", [], []),
    ("duplicates", [[2, 4], [2, 4], [2, 4]], [(2, 4)]),
    ("short one inside long one", [[1, 10], [2, 3], [9, 11]], [(1, 11)]),
    ("same start, longest first", [[1, 9], [1, 2], [8, 12]], [(1, 12)]),
    ("chain", [[0, 2], [2, 4], [4, 6], [6, 8]], [(0, 8)]),
    ("late interval joins two blocks", [[1, 2], [5, 6], [2, 5]], [(1, 6)]),
    ("point alone", [[5, 5], [7, 7]], [(5, 5), (7, 7)]),
    ("point on a border", [[5, 5], [5, 8], [8, 8]], [(5, 8)]),
    ("equal points", [[0, 0], [0, 0]], [(0, 0)]),
    ("source limits", [[0, 0], [1000, 1000], [999, 1000]], [(0, 0), (999, 1000)]),
]


class MergeIntervalsTest(unittest.TestCase):
    def test_cases(self):
        for name, intervals, expected in CLOSED_CASES:
            with self.subTest(name):
                self.assertEqual(normalize(merge_intervals(intervals)), expected)

    def test_negative_numbers(self):
        self.assertEqual(
            normalize(merge_intervals([[-1, 0], [-5, -3], [-3, -2]])),
            [(-5, -2), (-1, 0)],
        )

    def test_long_first_block_swallows_later_gaps(self):
        # The end must stay 100 through both short intervals, so [50, 60] and
        # [100, 101] still join. The block then stops just before 102.
        intervals = [[102, 103], [100, 101], [50, 60], [2, 3], [0, 100]]
        self.assertEqual(normalize(merge_intervals(intervals)), [(0, 101), (102, 103)])

    def test_every_small_input(self):
        pairs = [(s, e) for s in range(4) for e in range(s, 4)]
        for size in range(4):
            for chosen in itertools.product(pairs, repeat=size):
                got = normalize(merge_intervals([list(pair) for pair in chosen]))
                self.assertEqual(got, brute_force(chosen, share_closed_point), chosen)

    def test_input_is_not_changed(self):
        intervals = [[3, 4], [1, 3], [9, 9]]
        before = copy.deepcopy(intervals)
        result = merge_intervals(intervals)
        for pair in result:
            pair[1] = 99
        self.assertEqual(intervals, before)

    def test_bad_intervals(self):
        for bad in ([[3, 1]], [[1]], [[]], [[1, 2, 3]], [[1, 2], [5, 4]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_intervals(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(1500):
            intervals = random_intervals(rng, low=-10)
            self.assertEqual(
                normalize(merge_intervals(intervals)),
                brute_force(intervals, share_closed_point),
                intervals,
            )

    def test_large_input(self):
        intervals = [[3 * i, 3 * i + 1] for i in range(50_000)]
        random.Random(1).shuffle(intervals)
        self.assertEqual(normalize(merge_intervals(intervals)), normalize(intervals))


class MergeIntervalsInRangeTest(unittest.TestCase):
    def test_cases(self):
        for name, intervals, expected in CLOSED_CASES:
            with self.subTest(name):
                result = merge_intervals_in_range(intervals, 1000)
                self.assertEqual(normalize(result), expected)

    def test_endpoint_equal_to_max_value(self):
        self.assertEqual(normalize(merge_intervals_in_range([[3, 3]], 3)), [(3, 3)])
        self.assertEqual(normalize(merge_intervals_in_range([[0, 0]], 0)), [(0, 0)])

    def test_out_of_range(self):
        for intervals, top in (
            ([[-1, 2]], 5),
            ([[-2, -1]], 5),
            ([[4, 6]], 5),
            ([[6, 6]], 5),
            ([], -1),
        ):
            with self.subTest(intervals=intervals), self.assertRaises(ValueError):
                merge_intervals_in_range(intervals, top)

    def test_bad_intervals(self):
        for bad in ([[3, 1]], [[1]], [[1, 2, 3]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_intervals_in_range(bad, 10)

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(1000):
            intervals = random_intervals(rng)
            self.assertEqual(
                normalize(merge_intervals_in_range(intervals, 30)),
                brute_force(intervals, share_closed_point),
                intervals,
            )


class MergeWithGapTest(unittest.TestCase):
    def test_question_example(self):
        self.assertEqual(
            normalize(merge_with_gap([[1, 2], [3, 4], [6, 7]], 1)), [(1, 4), (6, 7)]
        )

    def test_gap_tie(self):
        intervals = [[10, 12], [1, 5]]
        self.assertEqual(normalize(merge_with_gap(intervals, 5)), [(1, 12)])
        self.assertEqual(normalize(merge_with_gap(intervals, 4)), [(1, 5), (10, 12)])

    def test_zero_gap_is_the_base_rule(self):
        for name, intervals, expected in CLOSED_CASES:
            with self.subTest(name):
                self.assertEqual(normalize(merge_with_gap(intervals, 0)), expected)

    def test_errors(self):
        for intervals, gap in (([[1, 2]], -1), ([], -1), ([[2, 1]], 3), ([[1]], 0)):
            with self.subTest(intervals=intervals), self.assertRaises(ValueError):
                merge_with_gap(intervals, gap)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(1000):
            intervals = random_intervals(rng, low=-20)
            gap = rng.randint(0, 4)
            expected = brute_force(
                intervals, lambda a, b: max(a[0], b[0]) - min(a[1], b[1]) <= gap
            )
            self.assertEqual(normalize(merge_with_gap(intervals, gap)), expected)


class MergeHalfOpenTest(unittest.TestCase):
    def test_question_example(self):
        self.assertEqual(
            normalize(merge_half_open([[1, 2], [2, 3], [2, 5]])), [(1, 2), (2, 5)]
        )

    def test_empty_intervals_are_dropped(self):
        self.assertEqual(normalize(merge_half_open([[5, 5]])), [])
        self.assertEqual(normalize(merge_half_open([[1, 9], [4, 4]])), [(1, 9)])
        self.assertEqual(normalize(merge_half_open([])), [])

    def test_contained_interval(self):
        self.assertEqual(normalize(merge_half_open([[1, 9], [2, 3], [8, 10]])), [(1, 10)])

    def test_bad_intervals(self):
        for bad in ([[3, 1]], [[1]], [[1, 2, 3]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_half_open(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(1000):
            intervals = random_intervals(rng, low=-10)
            filled = [pair for pair in intervals if pair[0] < pair[1]]
            self.assertEqual(
                normalize(merge_half_open(intervals)),
                brute_force(filled, share_half_open_point),
                intervals,
            )


class MergeSortedStreamTest(unittest.TestCase):
    def test_cases_in_order(self):
        for name, intervals, expected in CLOSED_CASES:
            with self.subTest(name):
                result = merge_sorted_stream(iter(sorted(intervals)))
                self.assertEqual([tuple(pair) for pair in result], expected)

    def test_equal_starts_in_any_end_order(self):
        result = merge_sorted_stream([[1, 9], [1, 2], [8, 12]])
        self.assertEqual([tuple(pair) for pair in result], [(1, 12)])

    def test_endless_stream(self):
        endless = ([10 * i, 10 * i + 3] for i in itertools.count())
        first = itertools.islice(merge_sorted_stream(endless), 3)
        self.assertEqual([tuple(p) for p in first], [(0, 3), (10, 13), (20, 23)])

    def test_yields_as_soon_as_finished(self):
        read = []

        def source():
            for pair in ([1, 2], [2, 4], [6, 7], [9, 9]):
                read.append(pair)
                yield pair

        self.assertEqual(tuple(next(merge_sorted_stream(source()))), (1, 4))
        self.assertEqual(len(read), 3)

    def test_decreasing_start(self):
        # The second start is still inside the first interval, so only an
        # explicit order check can notice it.
        for stream in ([[5, 9], [4, 6]], [[1, 9], [6, 7], [5, 8]]):
            with self.subTest(stream=stream), self.assertRaises(ValueError):
                list(merge_sorted_stream(stream))

    def test_bad_intervals(self):
        for bad in ([[3, 1]], [[1]], [[1, 2, 3]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                list(merge_sorted_stream(bad))

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(1000):
            intervals = random_intervals(rng, low=-10)
            intervals.sort(key=lambda pair: pair[0])  # ends stay unordered
            result = [tuple(pair) for pair in merge_sorted_stream(intervals)]
            self.assertEqual(result, brute_force(intervals, share_closed_point))


if __name__ == "__main__":
    unittest.main()
