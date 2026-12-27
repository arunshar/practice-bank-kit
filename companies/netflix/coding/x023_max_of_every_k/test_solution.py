import itertools
import random
import unittest

from solution import (
    LastKMax,
    max_of_every_k,
    max_of_every_k_direct,
    max_of_every_k_lists_only,
    max_positions_of_every_k,
    min_of_every_k,
)


def values_at_positions(nums, k):
    """Turn the positions variant into values, so that it runs through the same cases."""
    return [nums[position] for position in max_positions_of_every_k(nums, k)]


VALUE_VERSIONS = (max_of_every_k, max_of_every_k_direct, max_of_every_k_lists_only, values_at_positions)
FAST_VERSIONS = (max_of_every_k, max_of_every_k_lists_only, max_positions_of_every_k)
ALL_VERSIONS = VALUE_VERSIONS + (max_positions_of_every_k, min_of_every_k)


def reference(nums, k, pick=max):
    """Independent brute force: collect each block with explicit indices."""
    return [pick([nums[start + j] for j in range(k)]) for start in range(len(nums) - k + 1)]


def reference_positions(nums, k):
    """Scan each block and move only to a strictly larger value, so the earliest maximum stays."""
    answer = []
    for start in range(len(nums) - k + 1):
        best = start
        for j in range(start + 1, start + k):
            if nums[j] > nums[best]:
                best = j
        answer.append(best)
    return answer


class CountingInt(int):
    """An int that counts order comparisons, so the speed test needs no clock."""

    count = 0

    def __lt__(self, other):
        CountingInt.count += 1
        return int(self) < int(other)

    def __le__(self, other):
        CountingInt.count += 1
        return int(self) <= int(other)

    def __gt__(self, other):
        CountingInt.count += 1
        return int(self) > int(other)

    def __ge__(self, other):
        CountingInt.count += 1
        return int(self) >= int(other)


class LiveInt(int):
    """An int that counts how many of its instances are still referenced (CPython)."""

    live = 0

    def __new__(cls, value):
        LiveInt.live += 1
        return super().__new__(cls, value)

    def __del__(self):
        LiveInt.live -= 1


class BlockTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for solve in VALUE_VERSIONS:
            with self.subTest(solve=solve.__name__, nums=nums, k=k):
                self.assertEqual(solve(nums, k), expected)

    def test_question_examples(self):
        self.check([2, 6, -1, 0, 4, 3, 9, 5], 3, [6, 6, 4, 4, 9, 9])
        self.check([4, 4, 2, 4, 1, 1], 2, [4, 4, 4, 4, 1])
        self.check([-5, -2, -9], 1, [-5, -2, -9])
        self.check([2, 8, 5], 3, [8])
        self.check([9, 7, 5, 3], 2, [9, 7, 5])

    def test_block_of_full_length(self):
        self.check([1, 2, 9], 3, [9])
        self.check([9, 2, 1], 3, [9])
        self.check([7], 1, [7])

    def test_maximum_expires_exactly_when_it_leaves(self):
        self.check([9, 1, 2, 3], 3, [9, 3])
        self.check([9, 1, 1, 1, 1], 3, [9, 1, 1])

    def test_equal_maximum_survives_when_the_older_copy_leaves(self):
        self.check([5, 5, 1, 1], 2, [5, 5, 1])
        self.check([5, 1, 5, 1, 1], 3, [5, 5, 5])
        self.check([2, 2, 2, 2], 3, [2, 2])

    def test_all_negative(self):
        self.check([-4, -3, -8, -9, -7], 2, [-3, -3, -8, -7])

    def test_increasing_and_decreasing(self):
        self.check([1, 2, 3, 4, 5], 3, [3, 4, 5])
        self.check([5, 4, 3, 2, 1], 3, [5, 4, 3])

    def test_length_that_is_not_a_multiple_of_k(self):
        self.check([6, 1, 1, 1, 8, 1, 1], 4, [6, 8, 8, 8])

    def test_empty_list(self):
        for solve in ALL_VERSIONS:
            self.assertEqual(solve([], 1), [], solve.__name__)
            self.assertEqual(solve([], 4), [], solve.__name__)

    def test_bad_block_size(self):
        for solve in ALL_VERSIONS:
            for nums, k in (([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 0), ([], -2)):
                with self.subTest(solve=solve.__name__, nums=nums, k=k):
                    with self.assertRaises(ValueError):
                        solve(nums, k)

    def test_input_is_not_changed(self):
        for solve in ALL_VERSIONS:
            nums = [3, 1, 4, 1, 5]
            solve(nums, 2)
            self.assertEqual(nums, [3, 1, 4, 1, 5], solve.__name__)

    def test_values_beyond_fixed_width_integers(self):
        low, high = -(2**63), 2**63 - 1
        nums = [low, low, high, low, 10**30, -(10**30)]
        self.check(nums, 2, [low, high, high, 10**30, 10**30])
        self.assertEqual(min_of_every_k(nums, 2), [low, low, low, low, -(10**30)])

    def test_random_against_reference(self):
        rng = random.Random(9)
        for _ in range(3000):
            n = rng.randint(1, 14)
            k = rng.randint(1, n)
            spread = rng.choice([1, 3, 50])  # small spreads force many ties
            nums = [rng.randint(-spread, spread) for _ in range(n)]
            expected = reference(nums, k)
            for solve in VALUE_VERSIONS:
                self.assertEqual(solve(nums, k), expected, (solve.__name__, nums, k))
            self.assertEqual(min_of_every_k(nums, k), reference(nums, k, min), (nums, k))
            self.assertEqual(max_positions_of_every_k(nums, k), reference_positions(nums, k), (nums, k))

    def test_longer_random_lists_with_ties(self):
        rng = random.Random(39)
        n = 400
        for k in (1, 2, 7, 199, 200, 201, 399, 400):
            nums = [rng.randint(-4, 4) for _ in range(n)]
            expected = reference(nums, k)
            for solve in VALUE_VERSIONS:
                self.assertEqual(solve(nums, k), expected, (solve.__name__, k))
            self.assertEqual(min_of_every_k(nums, k), reference(nums, k, min), k)

    def test_number_of_comparisons_stays_small(self):
        n, k = 2000, 1000
        rng = random.Random(90)
        shapes = {
            "increasing": list(range(n)),
            "decreasing": list(range(n, 0, -1)),
            "equal": [7] * n,
            "random": [rng.randint(-999, 999) for _ in range(n)],
        }
        for name, raw in shapes.items():
            nums = [CountingInt(value) for value in raw]
            for solve in FAST_VERSIONS:
                with self.subTest(solve=solve.__name__, shape=name):
                    CountingInt.count = 0
                    solve(nums, k)
                    # A full scan of every block needs about one million comparisons.
                    self.assertLessEqual(CountingInt.count, 6 * n)


class AdversarialTests(unittest.TestCase):
    def test_every_short_list_over_three_values(self):
        for n in range(1, 7):
            for nums in itertools.product((-1, 0, 1), repeat=n):
                for k in range(1, n + 1):
                    expected = reference(nums, k)
                    for solve in VALUE_VERSIONS:
                        self.assertEqual(solve(nums, k), expected, (solve.__name__, nums, k))
                    self.assertEqual(
                        max_positions_of_every_k(nums, k), reference_positions(nums, k), (nums, k))

    def test_stream_front_expires_in_the_same_step_as_an_equal_value_arrives(self):
        stream = LastKMax(2)
        self.assertEqual([stream.push(v) for v in [0, -1, 0, -1, -2, -3]],
                         [None, 0, 0, 0, -1, -2])


class MinimumTests(unittest.TestCase):
    def test_minimum(self):
        self.assertEqual(min_of_every_k([2, 6, -1, 0, 4, 3, 9, 5], 3), [-1, -1, -1, 0, 3, 3])
        self.assertEqual(min_of_every_k([1, 9, 9, 9], 3), [1, 9])


class PositionTests(unittest.TestCase):
    def test_general_case(self):
        self.assertEqual(max_positions_of_every_k([2, 6, -1, 0, 4, 3, 9, 5], 3), [1, 1, 4, 4, 6, 6])

    def test_tie_gives_the_smallest_index_inside_the_block(self):
        self.assertEqual(max_positions_of_every_k([5, 5, 1, 5], 2), [0, 1, 3])
        self.assertEqual(max_positions_of_every_k([2, 2, 2, 2], 3), [0, 1])
        self.assertEqual(max_positions_of_every_k([5, 1, 5, 1, 1], 3), [0, 2, 2])


class StreamTests(unittest.TestCase):
    def test_first_example_as_a_stream(self):
        stream = LastKMax(3)
        answers = [stream.push(value) for value in [2, 6, -1, 0, 4, 3, 9, 5]]
        self.assertEqual(answers, [None, None, 6, 6, 4, 4, 9, 9])

    def test_block_of_one_answers_at_once(self):
        stream = LastKMax(1)
        self.assertEqual([stream.push(value) for value in [2, 0, -1]], [2, 0, -1])

    def test_two_streams_do_not_share_state(self):
        first, second = LastKMax(2), LastKMax(2)
        first.push(100)
        self.assertIsNone(second.push(1))
        self.assertEqual(second.push(2), 2)
        self.assertEqual(first.push(3), 100)

    def test_bad_block_size(self):
        for k in (0, -1):
            with self.assertRaises(ValueError):
                LastKMax(k)

    def test_stores_at_most_k_values(self):
        k = 50
        rng = random.Random(29)
        for raw in (range(500, 0, -1), [3] * 500, [rng.randint(0, 9) for _ in range(500)]):
            before = LiveInt.live
            stream = LastKMax(k)
            for number in raw:
                stream.push(LiveInt(number))
                self.assertLessEqual(LiveInt.live - before, k)
            del stream

    def test_random_against_reference(self):
        rng = random.Random(19)
        for _ in range(1000):
            n = rng.randint(1, 14)
            k = rng.randint(1, n + 2)  # k can exceed the number of values seen so far
            nums = [rng.randint(-3, 3) for _ in range(n)]
            stream = LastKMax(k)
            answers = [stream.push(value) for value in nums]
            expected = [None] * min(n, k - 1) + reference(nums, k)
            self.assertEqual(answers, expected, (nums, k))


if __name__ == "__main__":
    unittest.main()
