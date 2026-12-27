"""Tests for m048. They import only from the module named solution."""
import copy
import itertools
import random
import unittest

from solution import (
    intersect_interval_lists,
    iter_merged_intervals,
    merge_interval_lists,
    merge_keep_touching,
    merge_many_interval_lists,
)

EXAMPLES = [
    ([(1, 3), (6, 8)], [(2, 5), (10, 12)], [(1, 5), (6, 8), (10, 12)]),
    ([(1, 2), (5, 6)], [(3, 4), (7, 8)], [(1, 2), (3, 4), (5, 6), (7, 8)]),
    ([(1, 4), (7, 10)], [(3, 8)], [(1, 10)]),
    ([(1, 20)], [(2, 3), (5, 6), (25, 30)], [(1, 20), (25, 30)]),
    ([(1, 2)], [(2, 3)], [(1, 3)]),
    ([(4, 4)], [(1, 2)], [(1, 2), (4, 4)]),
    ([], [(1, 2)], [(1, 2)]),
]

BAD_LISTS = [
    [(3, 1)],                # start after end
    [(5, 6), (1, 2)],        # not sorted
    [(1, 4), (3, 6)],        # overlap inside one list
    [(1, 9), (2, 3)],        # nested inside one list
    [(1, 2, 3)],
    [(1,)],
    [7],
    ["12"],
    [(1.0, 2)],
    [(1, "2")],
    [(None, 2)],
    [(False, 2)],
    [(0, True)],
]


def runs(points):
    """Group a set of integers into maximal (low, high) runs."""
    result = []
    for p in sorted(points):
        if result and p == result[-1][1] + 1:
            result[-1][1] = p
        else:
            result.append([p, p])
    return result


# Brute force: mark covered points on a grid with step one half. The integer x
# sits at 2x, so the gap between 2 and 3 has its own point.
def closed_points(intervals):
    return {p for s, e in intervals for p in range(2 * s, 2 * e + 1)}


def brute_union(lists):
    points = set().union(*(closed_points(one) for one in lists))
    return [(lo // 2, hi // 2) for lo, hi in runs(points)]


def brute_common(a, b):
    points = closed_points(a) & closed_points(b)
    return [(lo // 2, hi // 2) for lo, hi in runs(points)]


def brute_keep_touching(a, b):
    # Leave the endpoints out, so touching intervals have a hole between them.
    points = {p for s, e in a + b for p in range(2 * s + 1, 2 * e)}
    return [((lo - 1) // 2, (hi + 1) // 2) for lo, hi in runs(points)]


def random_list(rng, size, min_length):
    result = []
    position = rng.randint(-8, 4)
    for _ in range(rng.randint(0, size)):
        start = position + rng.choice([0, 0, 1, 1, 2, 3])
        end = start + rng.randint(min_length, 5)
        result.append((start, end))
        position = end
    return result


class MergeTwoTests(unittest.TestCase):
    def test_examples_in_both_orders(self):
        for a, b, want in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(merge_interval_lists(a, b), want)
                self.assertEqual(merge_interval_lists(b, a), want)

    def test_both_empty(self):
        self.assertEqual(merge_interval_lists([], []), [])

    def test_identical_lists(self):
        a = [(1, 2), (4, 6)]
        self.assertEqual(merge_interval_lists(a, a), a)

    def test_same_start_different_end(self):
        self.assertEqual(merge_interval_lists([(1, 3)], [(1, 7)]), [(1, 7)])

    def test_touching_inside_one_list_is_joined(self):
        self.assertEqual(merge_interval_lists([(1, 2), (2, 3)], []), [(1, 3)])

    def test_neighboring_integers_stay_separate(self):
        self.assertEqual(merge_interval_lists([(1, 2)], [(3, 4)]), [(1, 2), (3, 4)])

    def test_points(self):
        self.assertEqual(merge_interval_lists([(2, 2)], [(2, 2)]), [(2, 2)])
        self.assertEqual(merge_interval_lists([(2, 2)], [(2, 5)]), [(2, 5)])
        self.assertEqual(merge_interval_lists([(5, 5)], [(2, 5)]), [(2, 5)])

    def test_negative_and_large_endpoints(self):
        big = 10 ** 30
        self.assertEqual(
            merge_interval_lists([(-big, -5)], [(-5, 0), (7, big)]),
            [(-big, 0), (7, big)],
        )

    def test_inputs_unchanged_and_output_is_tuples(self):
        a, b = [[1, 3], [6, 8]], [[2, 5]]
        before = copy.deepcopy((a, b))
        result = merge_interval_lists(a, b)
        self.assertEqual(result, [(1, 5), (6, 8)])
        self.assertTrue(all(type(item) is tuple for item in result))
        self.assertEqual((a, b), before)

    def test_repeated_points_inside_one_list(self):
        self.assertEqual(
            merge_interval_lists([(0, 0), (0, 0), (0, 2)], [(-1, -1), (2, 2)]),
            [(-1, -1), (0, 2)],
        )

    def test_long_chain_becomes_one_interval(self):
        n = 5_000
        a = [(4 * k, 4 * k + 3) for k in range(n)]
        b = [(4 * k + 2, 4 * k + 5) for k in range(n)]
        self.assertEqual(merge_interval_lists(a, b), [(0, 4 * n + 1)])

    def test_large_input(self):
        n = 100_000
        a = [(4 * k, 4 * k + 1) for k in range(n)]
        b = [(4 * k + 2, 4 * k + 3) for k in range(n)]
        want = [(2 * k, 2 * k + 1) for k in range(2 * n)]
        # assertTrue avoids a very slow text diff of two huge lists on failure.
        self.assertTrue(merge_interval_lists(a, b) == want, "wrong large result")
        covered = merge_interval_lists(a, [(0, 4 * n)])
        self.assertTrue(covered == [(0, 4 * n)], "wrong large covered result")


class ValidationTests(unittest.TestCase):
    def test_bad_lists_raise_in_every_function(self):
        functions = [
            merge_interval_lists,
            merge_keep_touching,
            lambda a, b: list(iter_merged_intervals(a, b)),
            lambda a, b: merge_many_interval_lists([a, b]),
            intersect_interval_lists,
        ]
        for number, function in enumerate(functions):
            for bad in BAD_LISTS:
                with self.subTest(function=number, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad, [(0, 20)])
                    with self.assertRaises(ValueError):
                        function([(0, 20)], bad)


class KeepTouchingTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            merge_keep_touching([(1, 3)], [(3, 5), (6, 7)]),
            [(1, 3), (3, 5), (6, 7)],
        )

    def test_overlap_still_joins(self):
        self.assertEqual(merge_keep_touching([(1, 4)], [(3, 5)]), [(1, 5)])
        self.assertEqual(merge_keep_touching([(1, 9)], [(3, 5)]), [(1, 9)])
        self.assertEqual(merge_keep_touching([(1, 3), (3, 5)], [(2, 4)]), [(1, 5)])

    def test_zero_length_raises(self):
        with self.assertRaises(ValueError):
            merge_keep_touching([(2, 2)], [])
        with self.assertRaises(ValueError):
            merge_keep_touching([(1, 5)], [(2, 2)])


class IterTests(unittest.TestCase):
    def test_examples(self):
        for a, b, want in EXAMPLES:
            self.assertEqual(list(iter_merged_intervals(iter(a), iter(b))), want)

    def test_endless_inputs(self):
        a = ((10 * k, 10 * k + 3) for k in itertools.count())
        b = ((10 * k + 2, 10 * k + 5) for k in itertools.count())
        got = list(itertools.islice(iter_merged_intervals(a, b), 4))
        self.assertEqual(got, [(0, 5), (10, 15), (20, 25), (30, 35)])

    def test_reads_only_what_the_first_result_needs(self):
        read = []

        def source():
            for k in range(100):
                read.append(k)
                yield (10 * k, 10 * k + 1)

        self.assertEqual(next(iter_merged_intervals(source(), [])), (0, 1))
        self.assertLessEqual(len(read), 2)

    def test_result_before_a_later_error(self):
        stream = iter_merged_intervals([(1, 2), (4, 5), (9, 8)], [])
        self.assertEqual(next(stream), (1, 2))
        with self.assertRaises(ValueError):
            list(stream)


class ManyTests(unittest.TestCase):
    def test_example(self):
        lists = [[(1, 2), (9, 10)], [(2, 4)], [(4, 5), (7, 8)]]
        self.assertEqual(
            merge_many_interval_lists(lists), [(1, 5), (7, 8), (9, 10)]
        )

    def test_empty(self):
        self.assertEqual(merge_many_interval_lists([]), [])
        self.assertEqual(merge_many_interval_lists([[], []]), [])

    def test_one_list(self):
        self.assertEqual(merge_many_interval_lists([[(1, 2), (2, 4)]]), [(1, 4)])


class IntersectTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            intersect_interval_lists([(1, 5), (8, 10)], [(3, 9)]), [(3, 5), (8, 9)]
        )

    def test_edges(self):
        self.assertEqual(intersect_interval_lists([], [(1, 2)]), [])
        self.assertEqual(intersect_interval_lists([(1, 2)], [(3, 4)]), [])
        self.assertEqual(intersect_interval_lists([(1, 2)], [(2, 3)]), [(2, 2)])
        self.assertEqual(
            intersect_interval_lists([(1, 2), (2, 3)], [(1, 3)]), [(1, 3)]
        )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(48)
        for _ in range(3000):
            a, b, c = (random_list(rng, 6, 0) for _ in range(3))
            note = f"a={a} b={b} c={c}"
            want = brute_union([a, b])
            self.assertEqual(merge_interval_lists(a, b), want, note)
            self.assertEqual(list(iter_merged_intervals(a, b)), want, note)
            self.assertEqual(
                merge_many_interval_lists([a, b, c]), brute_union([a, b, c]), note
            )
            self.assertEqual(intersect_interval_lists(a, b), brute_common(a, b), note)

    def test_keep_touching_against_brute_force(self):
        rng = random.Random(480)
        for _ in range(3000):
            a, b = random_list(rng, 6, 1), random_list(rng, 6, 1)
            note = f"a={a} b={b}"
            self.assertEqual(
                merge_keep_touching(a, b), brute_keep_touching(a, b), note
            )


if __name__ == "__main__":
    unittest.main()
