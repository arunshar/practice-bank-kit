import random
import tracemalloc
import unittest
from itertools import islice, permutations

from solution import (
    advance_permutation,
    distinct_arrangements,
    next_larger_number,
    next_permutation,
    next_permutation_with_flag,
    previous_permutation,
    previous_with_one_swap,
)

EXAMPLES = [
    ([1, 4, 2, 3], [1, 4, 3, 2]),
    ([2, 5, 4, 1], [4, 1, 2, 5]),
    ([5, 3, 2], [2, 3, 5]),
    ([2, 3, 3, 1], [3, 1, 2, 3]),
    ([-1, 0, -3], [0, -3, -1]),
    ([4, 4], [4, 4]),
    ([7], [7]),
]


def all_orders(values):
    """Brute force: every distinct arrangement in dictionary order."""
    return [list(order) for order in sorted(set(permutations(values)))]


def take_arrangements(values):
    """Collect the results, with a cap so that a wrong stop rule cannot hang."""
    return list(islice(distinct_arrangements(values), len(all_orders(values)) + 5))


def random_values(rng, max_length=6):
    # A narrow value range makes repeated values common.
    return [rng.randint(-2, 3) for _ in range(rng.randint(0, max_length))]


class NextPermutationTest(unittest.TestCase):
    def test_question_examples(self):
        for before, after in EXAMPLES:
            with self.subTest(before=before):
                nums = before[:]
                self.assertIsNone(next_permutation(nums))
                self.assertEqual(nums, after)

    def test_empty_list(self):
        nums = []
        next_permutation(nums)
        self.assertEqual(nums, [])

    def test_two_values(self):
        for before, after in [([1, 2], [2, 1]), ([2, 1], [1, 2])]:
            nums = before[:]
            next_permutation(nums)
            self.assertEqual(nums, after)

    def test_equal_neighbors_are_not_an_ascent(self):
        for before, after in [
            ([1, 2, 2], [2, 1, 2]),
            ([2, 2, 1], [1, 2, 2]),
            ([1, 3, 3, 1, 1], [3, 1, 1, 1, 3]),
        ]:
            with self.subTest(before=before):
                nums = before[:]
                next_permutation(nums)
                self.assertEqual(nums, after)

    def test_random_against_brute_force(self):
        rng = random.Random(59)
        for _ in range(500):
            nums = random_values(rng)
            orders = all_orders(nums)
            expected = orders[(orders.index(nums) + 1) % len(orders)]
            with self.subTest(nums=nums[:]):
                next_permutation(nums)
                self.assertEqual(nums, expected)

    def test_wide_plateaus(self):
        for k in range(1, 30):
            nums = [1] + [2] * k + [1] * k
            next_permutation(nums)
            self.assertEqual(nums, [2] + [1] * (k + 1) + [2] * (k - 1))
            previous_permutation(nums)
            self.assertEqual(nums, [1] + [2] * k + [1] * k)

    def test_pivot_at_index_zero_and_at_the_last_pair(self):
        for before, after in [
            ([0, 3, 2, 1], [1, 0, 2, 3]),
            ([3, 2, 0, 1], [3, 2, 1, 0]),
            ([0, 0, 0, -1, 0], [0, 0, 0, 0, -1]),
        ]:
            with self.subTest(before=before):
                nums = before[:]
                next_permutation(nums)
                self.assertEqual(nums, after)

    def test_long_list_uses_constant_extra_memory(self):
        size = 50_000
        nums = [0] + list(range(size, 0, -1))
        expected = [1, 0] + list(range(2, size + 1))
        tracemalloc.start()
        try:
            next_permutation(nums)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(nums, expected)
        # A copy of the tail would need about 400,000 bytes.
        self.assertLess(peak, 50_000)


class PreviousPermutationTest(unittest.TestCase):
    def test_reverses_examples(self):
        for before, after in EXAMPLES:
            with self.subTest(after=after):
                nums = after[:]
                self.assertIsNone(previous_permutation(nums))
                self.assertEqual(nums, before)

    def test_empty_list(self):
        nums = []
        previous_permutation(nums)
        self.assertEqual(nums, [])

    def test_random_against_brute_force(self):
        rng = random.Random(159)
        for _ in range(500):
            nums = random_values(rng)
            orders = all_orders(nums)
            expected = orders[orders.index(nums) - 1]
            with self.subTest(nums=nums[:]):
                previous_permutation(nums)
                self.assertEqual(nums, expected)


class WrapFlagTest(unittest.TestCase):
    def test_flag_values(self):
        for before, expected in [
            ([1, 2], True),
            ([2, 1], False),
            ([1, 1, 2], True),
            ([3, 3], False),
            ([9], False),
            ([], False),
        ]:
            with self.subTest(before=before):
                self.assertIs(next_permutation_with_flag(before[:]), expected)

    def test_flag_matches_order(self):
        rng = random.Random(259)
        for _ in range(300):
            before = random_values(rng)
            after = before[:]
            moved = next_permutation_with_flag(after)
            self.assertIs(moved, after > before)


class DistinctArrangementsTest(unittest.TestCase):
    def test_repeated_values(self):
        self.assertEqual(
            take_arrangements([2, 1, 2]),
            [[1, 2, 2], [2, 1, 2], [2, 2, 1]],
        )

    def test_empty_and_single(self):
        self.assertEqual(take_arrangements([]), [[]])
        self.assertEqual(take_arrangements([8]), [[8]])

    def test_input_unchanged_and_results_separate(self):
        values = [3, 1, 2]
        results = []
        for order in islice(distinct_arrangements(values), 10):
            results.append(order[:])
            order.clear()  # The generator must not depend on this list.
        self.assertEqual(values, [3, 1, 2])
        self.assertEqual(results, all_orders(values))

    def test_random_against_brute_force(self):
        rng = random.Random(359)
        for _ in range(100):
            values = random_values(rng)
            self.assertEqual(take_arrangements(values), all_orders(values))


class NextLargerNumberTest(unittest.TestCase):
    def test_known_values(self):
        for number, expected in [
            (0, -1),
            (7, -1),
            (10, -1),
            (11, -1),
            (12, 21),
            (201, 210),
            (1020, 1200),
            (2541, 4125),
            (2147483476, 2147483647),
            (2147483647, 2147483674),
        ]:
            with self.subTest(number=number):
                self.assertEqual(next_larger_number(number), expected)

    def test_negative_raises(self):
        for number in (-1, -12):
            with self.assertRaisesRegex(ValueError, "non-negative"):
                next_larger_number(number)

    def test_against_upward_search(self):
        for number in range(1000):
            key = sorted(str(number))
            expected = next(
                (c for c in range(number + 1, 1000)
                 if sorted(str(c)) == key),
                -1,
            )
            self.assertEqual(next_larger_number(number), expected)


class AdvancePermutationTest(unittest.TestCase):
    def test_zero_steps_and_full_cycle(self):
        for steps in (0, 12, 12 * 10**30):  # [1, 1, 2, 3] has 12 arrangements.
            nums = [2, 1, 3, 1]
            self.assertIsNone(advance_permutation(nums, steps))
            self.assertEqual(nums, [2, 1, 3, 1])

    def test_empty_list(self):
        nums = []
        advance_permutation(nums, 5)
        self.assertEqual(nums, [])

    def test_negative_steps_raise_and_keep_input(self):
        nums = [1, 2, 3]
        with self.assertRaises(ValueError):
            advance_permutation(nums, -1)
        self.assertEqual(nums, [1, 2, 3])

    def test_random_against_brute_force(self):
        rng = random.Random(459)
        for _ in range(400):
            nums = random_values(rng)
            steps = rng.randint(0, 2000)
            orders = all_orders(nums)
            expected = orders[(orders.index(nums) + steps) % len(orders)]
            with self.subTest(nums=nums[:], steps=steps):
                advance_permutation(nums, steps)
                self.assertEqual(nums, expected)

    def test_total_minus_one_steps_is_the_previous_arrangement(self):
        rng = random.Random(659)
        for _ in range(200):
            nums = random_values(rng)
            back = nums[:]
            previous_permutation(back)
            advance_permutation(nums, len(all_orders(nums)) - 1)
            self.assertEqual(nums, back)

    def test_matches_repeated_steps_on_length_100(self):
        rng = random.Random(559)
        jumped = [rng.randint(0, 20) for _ in range(100)]
        walked = jumped[:]
        advance_permutation(jumped, 1000)
        for _ in range(1000):
            next_permutation(walked)
        self.assertEqual(jumped, walked)


class PreviousWithOneSwapTest(unittest.TestCase):
    def test_known_values(self):
        for before, after in [
            ([3, 1, 1, 3], [1, 3, 1, 3]),
            ([3, 2, 1], [3, 1, 2]),
            ([1, 9, 4, 6, 7], [1, 7, 4, 6, 9]),
            ([2, 1], [1, 2]),
            ([1, 1, 5], [1, 1, 5]),
            ([4, 4], [4, 4]),
            ([7], [7]),
            ([], []),
        ]:
            with self.subTest(before=before):
                nums = before[:]
                self.assertIsNone(previous_with_one_swap(nums))
                self.assertEqual(nums, after)

    def test_random_against_every_swap(self):
        rng = random.Random(759)
        for _ in range(500):
            nums = random_values(rng, 8)
            earlier = []
            for i in range(len(nums)):
                for j in range(i + 1, len(nums)):
                    order = nums[:]
                    order[i], order[j] = order[j], order[i]
                    if order < nums:
                        earlier.append(order)
            expected = max(earlier, default=nums[:])
            with self.subTest(nums=nums[:]):
                previous_with_one_swap(nums)
                self.assertEqual(nums, expected)


class AdversarialTest(unittest.TestCase):
    def test_negated_values_swap_next_and_previous(self):
        rng = random.Random(859)
        for _ in range(300):
            nums = random_values(rng, 12)
            negated = [-value for value in nums]
            next_permutation(nums)
            previous_permutation(negated)
            self.assertEqual(nums, [-value for value in negated])

    def test_long_plateau_with_one_swap(self):
        size = 50_000  # far above the recursion limit
        nums = [1] + [0] * size + [1]
        previous_with_one_swap(nums)
        self.assertEqual(nums, [0, 1] + [0] * (size - 1) + [1])

    def test_large_number_with_zeros(self):
        self.assertEqual(next_larger_number(10**500), -1)
        self.assertEqual(next_larger_number(19 * 10**500), 9 * 10**501 + 1)

    def test_huge_values_are_compared_exactly(self):
        # These two integers are equal after a conversion to float.
        nums = [2**53, 2**53 + 1]
        self.assertIs(next_permutation_with_flag(nums), True)
        self.assertEqual(nums, [2**53 + 1, 2**53])


if __name__ == "__main__":
    unittest.main()
