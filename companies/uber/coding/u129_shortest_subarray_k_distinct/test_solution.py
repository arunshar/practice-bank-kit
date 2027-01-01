import random
import unittest

from solution import (
    ShortestGoodStream,
    count_exactly_k,
    count_good_subarrays,
    shortest_good_bounds,
    shortest_good_subarray,
)

# (arr, k, length). The first three come from the source.
EXAMPLES = [
    ([1, 2, 2, 3, 1, 4], 3, 3),
    ([2, 2, 1, 1, 3], 3, 4),
    ([1, 1, 1], 2, -1),
    ([7, 7], 1, 1),
    ([1, 2, 3], 3, 3),
    ([1, 2, 1, 1, 3, 2], 3, 3),
]


def brute_counts(arr):
    """Map every pair (first, last) to the number of different values in the block."""
    return {
        (i, j): len(set(arr[i:j + 1]))
        for i in range(len(arr))
        for j in range(i, len(arr))
    }


def brute_bounds(arr, k):
    good = [pair for pair, distinct in brute_counts(arr).items() if distinct >= k]
    return min(good, key=lambda pair: (pair[1] - pair[0], pair[0]), default=None)


def brute_length(arr, k):
    bounds = brute_bounds(arr, k)
    return -1 if bounds is None else bounds[1] - bounds[0] + 1


def stream_results(arr, k):
    stream = ShortestGoodStream(k)
    return [stream.push(value) for value in arr]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for arr, k, expected in EXAMPLES:
            with self.subTest(arr=arr, k=k):
                self.assertEqual(shortest_good_subarray(arr, k), expected)

    def test_k_equal_to_the_distinct_count_and_one_more(self):
        self.assertEqual(shortest_good_subarray([5, 5, 6, 6, 7, 7], 3), 4)
        self.assertEqual(shortest_good_subarray([5, 5, 6, 6, 7, 7], 4), -1)

    def test_k_larger_than_the_array(self):
        self.assertEqual(shortest_good_subarray([1, 2], 3), -1)
        self.assertEqual(shortest_good_subarray([1, 2], 10**18), -1)

    def test_empty_array(self):
        self.assertEqual(shortest_good_subarray([], 1), -1)
        self.assertIsNone(shortest_good_bounds([], 1))
        self.assertEqual(count_good_subarrays([], 1), 0)
        self.assertEqual(count_exactly_k([], 1), 0)

    def test_one_right_end_must_drop_several_elements(self):
        self.assertEqual(shortest_good_subarray([1, 1, 1, 1, 2], 2), 2)
        self.assertEqual(shortest_good_subarray([1, 2, 2, 2, 1, 1, 3], 3), 4)

    def test_answer_at_the_start_middle_and_end(self):
        self.assertEqual(shortest_good_bounds([1, 2, 3, 3, 3], 3), (0, 2))
        self.assertEqual(shortest_good_bounds([1, 1, 2, 3, 3], 3), (1, 3))
        self.assertEqual(shortest_good_bounds([1, 1, 1, 2, 3], 3), (2, 4))

    def test_bad_k(self):
        for k in (0, -1, 1.0, True, "1", None):
            for function in (
                shortest_good_subarray,
                shortest_good_bounds,
                count_good_subarrays,
                count_exactly_k,
            ):
                for arr in ([], [1, 2]):
                    with self.subTest(function=function.__name__, k=k, arr=arr):
                        with self.assertRaises(ValueError):
                            function(arr, k)
            with self.assertRaises(ValueError):
                ShortestGoodStream(k)

    def test_input_is_not_changed(self):
        arr = [1, 2, 2, 3, 1, 4]
        shortest_good_subarray(arr, 3)
        count_exactly_k(arr, 3)
        self.assertEqual(arr, [1, 2, 2, 3, 1, 4])

    def test_large_inputs(self):
        n = 100_000
        every = list(range(1, n + 1))
        self.assertEqual(shortest_good_subarray(every, n), n)
        self.assertEqual(shortest_good_subarray(every, n - 1), n - 1)
        self.assertEqual(shortest_good_subarray([1] * n, 2), -1)
        self.assertEqual(shortest_good_subarray([1] * (n - 1) + [2], 2), 2)
        self.assertEqual(stream_results([1, 2, 3, 4] * (n // 4), 4)[-1], 4)
        self.assertEqual(count_good_subarrays([1] * n, 1), n * (n + 1) // 2)


class VariantTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(shortest_good_bounds([1, 2, 2, 3, 1, 4], 3), (2, 4))
        self.assertEqual(shortest_good_bounds([2, 2, 1, 1, 3], 3), (1, 4))
        self.assertIsNone(shortest_good_bounds([1, 1, 1], 2))

    def test_tie_gives_the_leftmost_block(self):
        self.assertEqual(shortest_good_bounds([1, 2, 1, 2], 2), (0, 1))
        self.assertEqual(shortest_good_bounds([7, 7], 1), (0, 0))

    def test_counts(self):
        # [1, 2, 1] has the blocks [1, 2], [2, 1] and [1, 2, 1] with two values.
        self.assertEqual(count_good_subarrays([1, 2, 1], 1), 6)
        self.assertEqual(count_good_subarrays([1, 2, 1], 2), 3)
        self.assertEqual(count_exactly_k([1, 2, 1], 1), 3)
        self.assertEqual(count_exactly_k([1, 2, 1], 2), 3)
        self.assertEqual(count_exactly_k([1, 2, 1], 3), 0)
        self.assertEqual(count_good_subarrays([1, 2, 2, 3, 1, 4], 3), 8)
        self.assertEqual(count_exactly_k([1, 2, 2, 3, 1, 4], 3), 5)

    def test_stream(self):
        self.assertEqual(stream_results([1, 2, 2, 3, 1, 4], 3), [-1, -1, -1, 4, 3, 3])
        self.assertEqual(stream_results([7, 7], 1), [1, 1])

    def test_shorter_block_hides_behind_an_early_one(self):
        # The first good block has length 6, and later ones have 5, 4 and 3.
        arr = [1, 2, 2, 2, 2, 3, 3, 3, 1, 1, 2, 3]
        self.assertEqual(shortest_good_bounds(arr, 3), (9, 11))
        self.assertEqual(
            stream_results(arr, 3), [-1, -1, -1, -1, -1, 6, 6, 6, 5, 5, 4, 3]
        )

    def test_a_value_that_returns_after_it_left_the_window(self):
        arr = [1, 2, 1, 2, 1, 2]
        self.assertEqual(count_good_subarrays(arr, 1), 21)
        self.assertEqual(count_good_subarrays(arr, 2), 15)
        self.assertEqual(count_exactly_k(arr, 1), 6)
        self.assertEqual(stream_results(arr, 2), [-1, 2, 2, 2, 2, 2])

    def test_stream_refreshes_a_repeated_value(self):
        # The second 1 is newer than the 2, so the best block that ends at 3 is 2, 1, 3.
        self.assertEqual(stream_results([1, 2, 1, 3], 3), [-1, -1, -1, 3])
        self.assertEqual(stream_results([1, 2, 1, 1, 3, 2], 3), [-1, -1, -1, -1, 4, 3])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(992)
        for _ in range(2000):
            top = rng.randint(1, 6)
            arr = [rng.randint(1, top) for _ in range(rng.randint(0, 12))]
            k = rng.randint(1, 7)
            distinct = brute_counts(arr).values()
            with self.subTest(arr=arr, k=k):
                self.assertEqual(shortest_good_subarray(arr, k), brute_length(arr, k))
                self.assertEqual(shortest_good_bounds(arr, k), brute_bounds(arr, k))
                self.assertEqual(count_good_subarrays(arr, k), sum(d >= k for d in distinct))
                self.assertEqual(count_exactly_k(arr, k), sum(d == k for d in distinct))
                self.assertEqual(
                    stream_results(arr, k),
                    [brute_length(arr[: i + 1], k) for i in range(len(arr))],
                )


if __name__ == "__main__":
    unittest.main()
