"""Tests for w075. Run with: practicebank test w075 --target solution"""

import itertools
import random
import unittest

from solution import smallest_transformed, sort_transformed


def brute_force(nums, a, b, c):
    """Apply the formula to every element and sort the results."""
    return sorted(a * x**2 + b * x + c for x in nums)


class CountingSequence:
    """An ascending sequence that counts how many elements are read."""

    def __init__(self, data):
        self._data = data
        self.reads = 0

    def __len__(self):
        return len(self._data)

    def __getitem__(self, index):
        self.reads += 1
        return self._data[index]


# (nums, a, b, c, expected)
FIRST_EXAMPLE = ([-4, -2, 2, 4], 1, 3, 5, [3, 9, 15, 33])
BANK_EXAMPLES = [
    ([-4, -2, 2, 4], -1, 3, 5, [-23, -5, 1, 7]),
    ([-4, -2, 2, 4], 0, -2, 1, [-7, -3, 5, 9]),
    ([-3, 0, 0, 3], 1, 0, 0, [0, 0, 9, 9]),
    ([-5, -2, 1, 6], 1, 0, 0, [1, 4, 25, 36]),
    ([1, 2], 1, -3, 0, [-2, -2]),
    ([1, 5, 8], 0, 0, 7, [7, 7, 7]),
    ([], 1, 1, 1, []),
]


class SortTransformedTest(unittest.TestCase):
    def test_first_example(self):
        nums, a, b, c, expected = FIRST_EXAMPLE
        self.assertEqual(sort_transformed(nums, a, b, c), expected)

    def test_bank_examples(self):
        for nums, a, b, c, expected in BANK_EXAMPLES:
            with self.subTest(nums=nums, a=a, b=b, c=c):
                self.assertEqual(sort_transformed(nums, a, b, c), expected)

    def test_every_sign_of_a_and_b(self):
        nums = [-7, -3, -3, -1, 0, 2, 2, 5, 9]
        for a in (-2, -1, 0, 1, 2):
            for b in (-9, -1, 0, 1, 9):
                with self.subTest(a=a, b=b):
                    self.assertEqual(
                        sort_transformed(nums, a, b, 4), brute_force(nums, a, b, 4)
                    )

    def test_single_element(self):
        for a in (-1, 0, 1):
            self.assertEqual(sort_transformed([3], a, 2, 1), [9 * a + 7])

    def test_all_elements_on_one_side_of_the_turning_point(self):
        for nums in ([10, 11, 15], [-15, -11, -10]):
            for a in (-1, 1):
                with self.subTest(nums=nums, a=a):
                    self.assertEqual(
                        sort_transformed(nums, a, 0, 0), brute_force(nums, a, 0, 0)
                    )

    def test_repeated_results_are_all_kept(self):
        self.assertEqual(sort_transformed([-2, -2, 2, 2], 1, 0, 0), [4, 4, 4, 4])
        self.assertEqual(sort_transformed([5, 5, 5], -1, 0, 0), [-25, -25, -25])

    def test_large_integers_stay_exact(self):
        big = 10**20
        self.assertEqual(
            sort_transformed([-big - 1, big], 1, 0, 0), [big**2, (big + 1) ** 2]
        )

    def test_input_is_not_changed(self):
        nums = [-4, -2, 2, 4]
        result = sort_transformed(nums, 0, 1, 0)
        self.assertEqual(nums, [-4, -2, 2, 4])
        self.assertIsNot(result, nums)

    def test_invalid_input(self):
        bad_calls = [
            ([2, 1], 1, 1, 1),
            ([1, 3, 2], 0, 1, 0),
            ([1, 2.0], 1, 1, 1),
            ([1.5], 1, 1, 1),
            ([True, 2], 1, 1, 1),
            (["1"], 1, 1, 1),
            ([1], 1.0, 1, 1),
            ([1], 1, None, 1),
            ([1], 1, 1, False),
            ([], "1", 1, 1),
        ]
        for args in bad_calls:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    sort_transformed(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(4000):
            nums = sorted(rng.randint(-12, 12) for _ in range(rng.randint(0, 12)))
            a, b, c = (rng.randint(-5, 5) for _ in range(3))
            self.assertEqual(
                sort_transformed(nums, a, b, c),
                brute_force(nums, a, b, c),
                (nums, a, b, c),
            )

    def test_long_input(self):
        nums = list(range(-100_000, 100_001))
        for a in (-3, 0, 3):
            # assertTrue avoids a very slow printed diff when this test fails.
            self.assertTrue(
                sort_transformed(nums, a, 7, 1) == brute_force(nums, a, 7, 1),
                f"wrong result for a={a}",
            )


class SmallestTransformedTest(unittest.TestCase):
    def test_bank_examples(self):
        self.assertEqual(
            smallest_transformed([-4, -2, 2, 4], -1, 3, 5, 2), [-23, -5]
        )
        self.assertEqual(
            smallest_transformed(range(-(10**12), 10**12 + 1), 1, -1, 0, 5),
            [0, 0, 2, 2, 6],
        )

    def test_k_limits(self):
        nums, a, b, c, expected = FIRST_EXAMPLE
        self.assertEqual(smallest_transformed(nums, a, b, c, 0), [])
        self.assertEqual(smallest_transformed(nums, a, b, c, 4), expected)
        self.assertEqual(smallest_transformed(nums, a, b, c, 99), expected)
        self.assertEqual(smallest_transformed([], a, b, c, 3), [])

    def test_few_reads_on_a_long_input(self):
        k = 10
        for a in (-1, 0, 1):
            for b in (-5, 0, 5):
                with self.subTest(a=a, b=b):
                    data = CountingSequence(range(-(10**6), 10**6))
                    result = smallest_transformed(data, a, b, 0, k)
                    self.assertEqual(len(result), k)
                    self.assertEqual(result, sorted(result))
                    self.assertLess(data.reads, 100)

    def test_turning_point_with_huge_values(self):
        # The turning point is at base + 7.5, and the nearest float is base.
        base = 10**17
        nums = list(range(base - 4, base + 20))
        a, b = 1, -(2 * base + 15)
        for k in (1, 3, 10, len(nums)):
            with self.subTest(k=k):
                self.assertEqual(
                    smallest_transformed(nums, a, b, 0, k),
                    brute_force(nums, a, b, 0)[:k],
                )

    def test_invalid_input(self):
        bad_calls = [
            ([1, 2], 1, 1, 1, -1),
            ([1, 2], 1, 1, 1, 1.0),
            ([1, 2], 1, 1, 1, True),
            ([1, 2], 1, 1, 0.5, 1),
            ([1, 2], True, 1, 1, 1),
            ([0.5], 1, 1, 1, 1),
            ([0.5], -1, 1, 1, 1),
            ([], 1, 1, 1, -1),
        ]
        for args in bad_calls:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    smallest_transformed(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(1019)
        for _ in range(4000):
            nums = sorted(rng.randint(-12, 12) for _ in range(rng.randint(0, 12)))
            a, b, c = (rng.randint(-5, 5) for _ in range(3))
            k = rng.randint(0, len(nums) + 2)
            self.assertEqual(
                smallest_transformed(nums, a, b, c, k),
                brute_force(nums, a, b, c)[:k],
                (nums, a, b, c, k),
            )


class AdversarialTest(unittest.TestCase):
    def test_every_short_input_and_every_k(self):
        for size in range(5):
            for values in itertools.combinations_with_replacement(range(-2, 3), size):
                nums = list(values)
                for a, b in itertools.product((-1, 0, 1), (-3, -2, -1, 0, 1, 2)):
                    expected = brute_force(nums, a, b, 1)
                    self.assertEqual(
                        sort_transformed(nums, a, b, 1), expected, (nums, a, b))
                    for k in range(size + 2):
                        self.assertEqual(
                            smallest_transformed(nums, a, b, 1, k),
                            expected[:k],
                            (nums, a, b, k),
                        )

    def test_turning_point_outside_a_huge_input(self):
        far = range(10**12, 2 * 10**12)
        self.assertEqual(
            smallest_transformed(far, 1, 0, 0, 2), [10**24, (10**12 + 1) ** 2])
        near = range(-2 * 10**12, -(10**12) + 1)
        self.assertEqual(
            smallest_transformed(near, 1, 0, 0, 2), [10**24, (10**12 + 1) ** 2])

    def test_order_error_at_the_last_position(self):
        with self.assertRaises(ValueError):
            sort_transformed([1, 2, 3, 2], 1, 0, 0)

    def test_tuple_and_range_inputs(self):
        self.assertEqual(sort_transformed((-2, 1), 1, 0, 0), [1, 4])
        self.assertEqual(sort_transformed(range(-2, 3), -1, 0, 0), [-4, -4, -1, -1, 0])


class TurningPointTest(unittest.TestCase):
    def test_turning_point_on_or_beside_a_repeated_element(self):
        nums = [-9, -4, -4, 3, 3, 3, 3, 8, 11]
        for a in (1, 2, -1, -2):
            for shift in (-1, 0, 1):
                b = -2 * a * 3 + shift  # the turning point is at 3, or a fraction beside it
                expected = brute_force(nums, a, b, 2)
                self.assertEqual(sort_transformed(nums, a, b, 2), expected)
                for k in range(len(nums) + 1):
                    with self.subTest(a=a, shift=shift, k=k):
                        self.assertEqual(smallest_transformed(nums, a, b, 2, k), expected[:k])

    def test_huge_coefficients_with_opposite_signs(self):
        big = 10**200
        nums = [-big, -1, 0, 1, 2, big]
        for a, b in ((big, -big), (-big, big), (1, -big), (-1, big), (0, -big)):
            expected = brute_force(nums, a, b, -big)
            with self.subTest(a_sign=(a > 0) - (a < 0), b_sign=(b > 0) - (b < 0)):
                self.assertTrue(sort_transformed(nums, a, b, -big) == expected)
                self.assertTrue(smallest_transformed(nums, a, b, -big, 4) == expected[:4])


if __name__ == "__main__":
    unittest.main()
