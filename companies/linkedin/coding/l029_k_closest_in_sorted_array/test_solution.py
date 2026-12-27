import random
import unittest
from collections.abc import Sequence

from solution import (
    k_closest,
    k_closest_from_blocks,
    k_closest_second_method,
    k_closest_unsorted,
)


def brute_force(values, target, k):
    """Sort by the full rule, keep k values, and sort them again."""
    return sorted(sorted(values, key=lambda v: (abs(v - target), v))[:k])


def split_blocks(values, sizes):
    """Cut values into blocks whose sizes repeat the given pattern."""
    blocks, start, turn = [], 0, 0
    while start < len(values):
        size = sizes[turn % len(sizes)]
        blocks.append(values[start : start + size])
        start += size
        turn += 1
    return blocks


def run_blocks(blocks, target, k):
    """Return the result and the list of block numbers that were read."""
    index = [(block[0], block[-1], len(block)) for block in blocks]
    reads = []

    def read_block(block_id):
        if not 0 <= block_id < len(blocks):
            raise AssertionError("block number out of range")
        reads.append(block_id)
        return list(blocks[block_id])

    return k_closest_from_blocks(index, read_block, target, k), reads


def by_blocks(values, target, k):
    return run_blocks(split_blocks(list(values), [2, 3, 1]), target, k)[0]


class CountingArray(Sequence):
    """A long sorted array 0, 3, 6, ... that fails after too many reads."""

    def __init__(self, size, limit):
        self.data = range(0, 3 * size, 3)
        self.left = limit

    def __len__(self):
        return len(self.data)

    def __getitem__(self, item):
        result = self.data[item]
        self.left -= len(result) if isinstance(item, slice) else 1
        if self.left < 0:
            raise AssertionError("too many values were read")
        return list(result) if isinstance(item, slice) else result


SORTED_INPUT = (k_closest, k_closest_second_method)
ALL = SORTED_INPUT + (k_closest_unsorted, by_blocks)

CASES = [
    # (values, target, k, expected)
    ([1, 3, 4, 8, 10, 15], 7, 3, [4, 8, 10]),  # question.md, example 1
    ([2, 4, 6, 8], 5, 1, [4]),  # question.md, example 2
    ([2, 4, 6, 8], 5, 3, [2, 4, 6]),  # question.md, example 3
    ([1, 1, 2, 2, 2, 2, 2, 3, 3], 3, 3, [2, 3, 3]),  # question.md, example 4
    ([5, 6, 9], -4, 2, [5, 6]),  # question.md, example 5
    ([5, 6, 9], 40, 2, [6, 9]),
    ([7], 100, 1, [7]),
    ([-5, -3, 0, 2], -4, 1, [-5]),
    ([-5, -3, 0, 2], -4, 2, [-5, -3]),
    ([1, 2, 3], 2, 3, [1, 2, 3]),
    ([4, 4, 4, 4], 4, 2, [4, 4]),
    ([4, 4, 4, 4], 9, 3, [4, 4, 4]),
    ([1, 5, 5, 5, 9], 5, 4, [1, 5, 5, 5]),
    ([1, 5, 5, 5, 9], 5, 1, [5]),
    ([0, 10**18], 5 * 10**17, 1, [0]),
    ([0, 10**18], 5 * 10**17 + 1, 1, [10**18]),
]


class ExampleTests(unittest.TestCase):
    def test_cases(self):
        for function in ALL:
            for values, target, k, expected in CASES:
                with self.subTest(function=function.__name__, values=values,
                                  target=target, k=k):
                    self.assertEqual(function(values, target, k), expected)

    def test_every_small_array(self):
        # All sorted arrays with up to 5 values from 0 to 4.
        arrays = [[]]
        for _ in range(5):
            arrays = [[]] + [a + [v] for a in arrays
                             for v in range(a[-1] if a else 0, 5)]
            for values in arrays:
                for target in range(-1, 6):
                    for k in range(1, len(values) + 1):
                        want = brute_force(values, target, k)
                        for function in ALL:
                            self.assertEqual(
                                function(values, target, k), want,
                                (function.__name__, values, target, k))

    def test_random(self):
        rng = random.Random(29)
        for _ in range(3000):
            size, span = rng.randint(1, 40), rng.choice([3, 30, 1000])
            values = sorted(rng.randint(-span, span) for _ in range(size))
            target, k = rng.randint(-span - 5, span + 5), rng.randint(1, size)
            want = brute_force(values, target, k)
            for function in ALL:
                self.assertEqual(function(values, target, k), want,
                                 (function.__name__, values, target, k))


class SortedInputTests(unittest.TestCase):
    def test_bad_k(self):
        for function in ALL:
            for values, k in (([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 1),
                              ([1, 2], True), ([1, 2], 1.0)):
                with self.subTest(function=function.__name__, k=k):
                    with self.assertRaises(ValueError):
                        function(values, 1, k)

    def test_input_is_not_changed_and_result_is_new(self):
        for function in ALL:
            values = [1, 2, 3]
            result = function(values, 2, 3)
            result.append(99)
            self.assertEqual(values, [1, 2, 3])

    def test_tuple_input_gives_a_list(self):
        for function in ALL:
            self.assertEqual(function((1, 2, 3), 3, 2), [2, 3])

    def test_long_array_reads_few_values(self):
        size = 10**9
        for function in SORTED_INPUT:
            for target, expected in ((-7, [0, 3, 6]),
                                     (3 * 10**8, [299999997, 300000000,
                                                  300000003]),
                                     (4 * size, [3 * size - 9, 3 * size - 6,
                                                 3 * size - 3])):
                with self.subTest(function=function.__name__, target=target):
                    array = CountingArray(size, limit=200)
                    self.assertEqual(function(array, target, 3), expected)


class UnsortedTests(unittest.TestCase):
    def test_examples(self):
        # question.md, variant 2
        self.assertEqual(k_closest_unsorted([8, 1, 15, 4, 10, 3], 7, 3),
                         [4, 8, 10])
        self.assertEqual(k_closest_unsorted([6, 4], 5, 1), [4])
        self.assertEqual(k_closest_unsorted([4, 6], 5, 1), [4])

    def test_one_pass_iterator(self):
        self.assertEqual(k_closest_unsorted(iter([9, 5, 1, 5]), 5, 3),
                         [1, 5, 5])
        with self.assertRaises(ValueError):
            k_closest_unsorted(iter([9, 5]), 5, 3)

    def test_random_order(self):
        rng = random.Random(658)
        for _ in range(2000):
            values = [rng.randint(-20, 20) for _ in range(rng.randint(1, 30))]
            target, k = rng.randint(-25, 25), rng.randint(1, len(values))
            before = list(values)
            self.assertEqual(k_closest_unsorted(values, target, k),
                             brute_force(values, target, k))
            self.assertEqual(values, before)


class BlockTests(unittest.TestCase):
    def test_examples(self):
        # question.md, variant 3
        blocks = [[1, 3], [4, 8], [10, 15]]
        self.assertEqual(run_blocks(blocks, 9, 1), ([8], [1]))
        result, reads = run_blocks(blocks, 7, 3)
        self.assertEqual(result, [4, 8, 10])
        self.assertEqual(sorted(reads), [1, 2])

    def test_reads_only_blocks_that_hold_results(self):
        rng = random.Random(7)
        for _ in range(3000):
            values = sorted(rng.sample(range(200), rng.randint(1, 40)))
            sizes = [rng.randint(1, 6) for _ in range(4)]
            blocks = split_blocks(values, sizes)
            target, k = rng.randint(-10, 210), rng.randint(1, len(values))
            result, reads = run_blocks(blocks, target, k)
            want = brute_force(values, target, k)
            self.assertEqual(result, want)
            needed = [i for i, block in enumerate(blocks)
                      if set(block) & set(want)]
            self.assertEqual(sorted(reads), needed)

    def test_bad_k_reads_nothing(self):
        def read_block(block_id):
            raise AssertionError("no block should be read")

        for k in (0, 5):
            with self.assertRaises(ValueError):
                k_closest_from_blocks([(1, 2, 2), (3, 4, 2)], read_block, 2, k)

    def test_bad_index(self):
        for index in ([(1, 2, 0), (3, 4, 2)], [(2, 1, 2)],
                      [(1, 5, 2), (4, 6, 2)]):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    k_closest_from_blocks(index, lambda b: [1, 2], 2, 1)

    def test_equal_values_may_cross_a_border(self):
        self.assertEqual(run_blocks([[1, 5], [5, 5], [5, 9]], 5, 4)[0],
                         [5, 5, 5, 5])

    def test_block_that_does_not_match(self):
        for block in ([1, 3], [1, 2, 4], [0, 4]):
            with self.subTest(block=block):
                with self.assertRaises(ValueError):
                    k_closest_from_blocks([(1, 4, 2)], lambda b: block, 2, 1)


class AdversarialTests(unittest.TestCase):
    def test_all_but_one_value(self):
        # With k = n - 1 the search has two starts, so one tie decides it.
        for function in ALL:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([-2, 0, 2], 0, 2), [-2, 0])
                self.assertEqual(function([-3, 0, 2], 0, 2), [0, 2])
                self.assertEqual(function([-2, -2, 2, 2], 0, 3), [-2, -2, 2])

    def test_long_runs_beside_the_target(self):
        values = [-1] * 50 + [0] + [1] * 50
        for function in ALL:
            for k in (1, 2, 51, 52, 100, 101):
                with self.subTest(function=function.__name__, k=k):
                    self.assertEqual(function(values, 0, k),
                                     brute_force(values, 0, k))

    def test_half_integer_targets(self):
        for function in ALL:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([1, 2, 3, 4], 2.5, 1), [2])
                self.assertEqual(function([1, 2, 3, 4], 2.5, 3), [1, 2, 3])

    def test_block_reads_with_repeated_values(self):
        rng = random.Random(77)
        for _ in range(3000):
            values = sorted(rng.randint(0, 6) for _ in range(rng.randint(1, 25)))
            size = rng.randint(1, 5)
            blocks = split_blocks(values, [size])
            target, k = rng.randint(-2, 8), rng.randint(1, len(values))
            result, reads = run_blocks(blocks, target, k)
            want = brute_force(values, target, k)
            self.assertEqual(result, want)
            self.assertEqual(len(reads), len(set(reads)))
            self.assertLessEqual(len(reads), (k - 1 + size - 1) // size + 1)
            for block_id in reads:
                self.assertTrue(set(blocks[block_id]) & set(want))


if __name__ == "__main__":
    unittest.main()
