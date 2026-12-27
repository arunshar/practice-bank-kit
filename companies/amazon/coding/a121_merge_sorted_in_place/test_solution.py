"""Tests for a121: merge two sorted arrays in place."""

import itertools
import random
import tracemalloc
import unittest

from solution import (
    is_ascending,
    merge_in_place,
    merge_in_place_directed,
    merge_unsorted_in_place,
)

SPARE = "spare"  # A write-only marker. Comparing it with a number raises TypeError.


def with_room(values, room):
    """Return a list that holds values and then `room` spare slots."""
    return list(values) + [SPARE] * room


def peak_bytes(call):
    """Return the peak memory that Python allocates while call runs."""
    tracemalloc.start()
    try:
        call()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


class MergeInPlaceTest(unittest.TestCase):
    def check(self, values, second, expected):
        first = with_room(values, len(second))
        before = list(second)
        self.assertIsNone(merge_in_place(first, len(values), second))
        self.assertEqual(first, expected)
        self.assertEqual(second, before)

    def test_question_examples(self):
        self.check([1, 4, 7], [2, 4, 9], [1, 2, 4, 4, 7, 9])
        self.check([5, 6], [1, 2], [1, 2, 5, 6])
        self.check([], [5], [5])
        self.check([3], [], [3])

    def test_both_empty(self):
        self.check([], [], [])

    def test_second_all_larger(self):
        self.check([1, 2], [3, 4], [1, 2, 3, 4])

    def test_negatives_and_duplicates(self):
        self.check([-3, -3, 0], [-5, -3, 0, 0], [-5, -3, -3, -3, 0, 0, 0])

    def test_zero_is_a_real_value(self):
        first = [-1, 0, 0, 0, 0]
        merge_in_place(first, 3, [-2, 0])
        self.assertEqual(first, [-2, -1, 0, 0, 0])

    def test_strings(self):
        self.check(["ant", "cat"], ["bee"], ["ant", "bee", "cat"])

    def test_ties_put_first_before_second(self):
        first = with_room([1, 2, 2], 2)
        merge_in_place(first, 3, [2.0, 3.0])
        self.assertEqual([type(v) for v in first], [int, int, int, float, float])

    def test_extra_slots_keep_their_content(self):
        first = [1, 5, SPARE, "x", "y"]
        merge_in_place(first, 2, [3])
        self.assertEqual(first, [1, 3, 5, "x", "y"])

    def test_very_different_lengths_with_ties(self):
        self.check([0], [0] * 500, [0] * 501)
        self.check([0] * 500, [0], [0] * 501)
        self.check([-1, 1], [0] * 500, [-1] + [0] * 500 + [1])

    def test_unsorted_input_keeps_every_value(self):
        first = with_room([7, 1], 2)
        merge_in_place(first, 2, [5, 0])
        self.assertCountEqual(first, [0, 1, 5, 7])
        self.assertFalse(is_ascending(first, 4))

    def test_random_against_brute_force(self):
        rng = random.Random(121)
        for _ in range(3000):
            values = sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 9)))
            second = sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 9)))
            self.check(values, second, sorted(values + second))

    def test_no_second_array_is_allocated(self):
        count = 20000
        first = with_room(range(count, 2 * count), count)
        second = list(range(count))
        peak = peak_bytes(lambda: merge_in_place(first, count, second))
        self.assertEqual(first, list(range(2 * count)))
        self.assertLess(peak, 20000)


class DirectedTest(unittest.TestCase):
    def test_question_example(self):
        first = with_room([9, 5, 1], 2)
        result = merge_in_place_directed(first, 3, [2, 6], True, False, True)
        self.assertIsNone(result)
        self.assertEqual(first, [9, 6, 5, 2, 1])

    def test_defaults_are_ascending(self):
        first = with_room([1, 4], 1)
        merge_in_place_directed(first, 2, [2])
        self.assertEqual(first, [1, 2, 4])

    def test_random_all_eight_directions(self):
        rng = random.Random(122)
        for flags in itertools.product([False, True], repeat=3):
            a_down, b_down, out_down = flags
            for _ in range(400):
                a = [rng.randint(-5, 5) for _ in range(rng.randint(0, 8))]
                b = [rng.randint(-5, 5) for _ in range(rng.randint(0, 8))]
                a.sort(reverse=a_down)
                b.sort(reverse=b_down)
                before = list(b)
                first = with_room(a, len(b)) + ["tail"]
                merge_in_place_directed(first, len(a), b, *flags)
                expected = sorted(a + b, reverse=out_down) + ["tail"]
                self.assertEqual(first, expected, (a, b, flags))
                self.assertEqual(b, before)

    def test_ties_put_first_before_second(self):
        for flags in itertools.product([False, True], repeat=3):
            first = with_room([2, 2], 2)
            merge_in_place_directed(first, 2, [2.0, 2.0], *flags)
            self.assertEqual([type(v) for v in first], [int, int, float, float])

    def test_no_second_array_is_allocated(self):
        count = 20000
        first = with_room(range(count, 0, -1), count)
        second = list(range(count))
        peak = peak_bytes(
            lambda: merge_in_place_directed(first, count, second, True, False, False)
        )
        self.assertTrue(is_ascending(first, 2 * count))
        self.assertLess(peak, 20000)


class UnsortedTest(unittest.TestCase):
    def test_question_example(self):
        first = with_room([7, 1], 2)
        second = [5, 0]
        self.assertIsNone(merge_unsorted_in_place(first, 2, second))
        self.assertEqual(first, [0, 1, 5, 7])
        self.assertEqual(second, [5, 0])

    def test_random_against_brute_force(self):
        rng = random.Random(123)
        for _ in range(3000):
            a = [rng.randint(-9, 9) for _ in range(rng.randint(0, 10))]
            b = [rng.randint(-9, 9) for _ in range(rng.randint(0, 10))]
            first = with_room(a, len(b)) + ["tail"]
            merge_unsorted_in_place(first, len(a), b)
            self.assertEqual(first, sorted(a + b) + ["tail"])

    def test_every_order_and_split_of_small_inputs(self):
        for size in range(7):
            for items in set(itertools.permutations([0, 0, -1, 2, 2, 5][:size])):
                for split in range(size + 1):
                    a, b = list(items[:split]), list(items[split:])
                    first = with_room(a, len(b))
                    merge_unsorted_in_place(first, len(a), b)
                    self.assertEqual(first, sorted(items))

    def test_no_second_array_is_allocated(self):
        rng = random.Random(124)
        a = [rng.random() for _ in range(5000)]
        b = [rng.random() for _ in range(5000)]
        first = with_room(a, len(b))
        peak = peak_bytes(lambda: merge_unsorted_in_place(first, len(a), b))
        self.assertEqual(first, sorted(a + b))
        self.assertLess(peak, 20000)


class ArgumentTest(unittest.TestCase):
    def test_bad_arguments_change_nothing(self):
        for merge in (merge_in_place, merge_in_place_directed, merge_unsorted_in_place):
            for first, count, second in (
                ([1, 2, 0], -1, [3]),
                ([1, 2], 2, [0]),
                ([1, 2], 3, []),
                ([], 0, [1]),
            ):
                before = list(first)
                with self.subTest(merge=merge.__name__, count=count):
                    with self.assertRaises(ValueError):
                        merge(first, count, second)
                    self.assertEqual(first, before)

    def test_same_list_twice_is_rejected(self):
        for merge in (merge_in_place, merge_in_place_directed, merge_unsorted_in_place):
            same = [1, 2]
            with self.assertRaises(ValueError):
                merge(same, 0, same)
            self.assertEqual(same, [1, 2])


class IsAscendingTest(unittest.TestCase):
    def test_values(self):
        self.assertTrue(is_ascending([], 0))
        self.assertTrue(is_ascending([4], 1))
        self.assertTrue(is_ascending([1, 1, 2], 3))
        self.assertFalse(is_ascending([2, 1], 2))
        self.assertFalse(is_ascending([1, 3, 2], 3))

    def test_only_the_prefix_counts(self):
        self.assertTrue(is_ascending([1, 2, 0], 2))
        self.assertFalse(is_ascending([1, 2, 0], 3))

    def test_bad_count(self):
        for count in (-1, 3):
            with self.assertRaises(ValueError):
                is_ascending([1, 2], count)


if __name__ == "__main__":
    unittest.main()
