import random
import unittest
from itertools import combinations, combinations_with_replacement

from solution import (
    find_square_triple,
    has_square_triple,
    has_square_triple_bounded,
    has_square_triple_by_value,
)


def brute_force(nums):
    """Try each set of three positions, with each member as c."""
    for x, y, z in combinations([v * v for v in nums], 3):
        if x + y == z or x + z == y or y + z == x:
            return True
    return False


def bounded(nums):
    return has_square_triple_bounded(nums, max((abs(v) for v in nums), default=0))


DECIDERS = {
    "base": has_square_triple,
    "by_value": has_square_triple_by_value,
    "bounded": bounded,
    "find": lambda nums: find_square_triple(nums) is not None,
}


class SquareTripleTest(unittest.TestCase):
    def check(self, nums, expected):
        for name, decide in DECIDERS.items():
            with self.subTest(function=name, nums=nums[:12]):
                self.assertIs(decide(nums), expected)

    # Examples from the source
    def test_source_mixed_values(self):
        self.check([0, 1, -2, 3, 4, 5], True)

    def test_source_three_zeros(self):
        self.check([0, 0, 0], True)

    def test_source_zero_and_opposites(self):
        self.check([0, 1, -1], True)

    def test_source_single_zero(self):
        self.check([0], False)

    # Edge cases
    def test_fewer_than_three_elements(self):
        for nums in ([], [5], [0, 0], [3, 4], [1, -1]):
            self.check(nums, False)

    def test_exactly_three_elements_in_each_order(self):
        for nums in ([3, 4, 5], [5, 4, 3], [4, 5, 3], [5, 3, 4]):
            self.check(nums, True)

    def test_one_or_two_zeros_do_not_replace_missing_copies(self):
        self.check([0, 1, 2], False)
        self.check([0, 0, 1], False)
        self.check([0, 0, 7, 9], False)

    def test_equal_pair_needs_a_zero(self):
        self.check([7, 7, 0], True)
        self.check([-7, -7, 0], True)
        self.check([7, 7, 7], False)
        self.check([1, -1, 2], False)

    def test_all_negative(self):
        self.check([-3, -4, -5], True)
        self.check([-3, -4, -6], False)

    def test_duplicates_around_a_triple(self):
        self.check([3, 3, 4, 4, 5, 5], True)
        self.check([3, 3, 4, 4, 6, 6], False)

    def test_plain_sum_is_not_enough(self):
        self.check([1, 2, 3], False)

    def test_values_that_only_almost_match(self):
        # 20^2 + 21^2 = 29^2, and the changed lists miss by one.
        self.check([20, 21, 29], True)
        self.check([20, 21, 28], False)
        self.check([20, 22, 29], False)

    def test_multiple_of_a_primitive_triple(self):
        self.check([9, 12, 15], True)
        self.check([10, 24, 26], True)
        self.check([1, 33, 56, 65], True)

    def test_every_leg_pair_for_three_values_of_c(self):
        for a in range(1, 61):
            for b in range(a, 61):
                nums = [b, a, 0]
                for c in (61, 65, 75):
                    nums[2] = c
                    self.assertIs(bounded(nums), a * a + b * b == c * c)

    def test_huge_values_stay_exact(self):
        big = 10**20
        for decide in (has_square_triple, has_square_triple_by_value):
            self.assertIs(decide([3 * big, 4 * big, 5 * big]), True)
            self.assertIs(decide([3 * big, 4 * big, 5 * big + 1]), False)
        self.assertEqual(sorted(find_square_triple([5 * big, 3 * big, 4 * big])), [0, 1, 2])

    def test_input_is_not_changed(self):
        nums = [5, -4, 0, 3]
        self.check(nums, True)
        self.assertEqual(nums, [5, -4, 0, 3])

    def test_tuple_input(self):
        self.check((8, 15, 17), True)

    # The search that returns positions
    def test_positions_refer_to_the_original_array(self):
        i, j, k = find_square_triple([5, 100, -3, 4])
        self.assertEqual(({i, j}, k), ({2, 3}, 0))
        self.assertIsNone(find_square_triple([1, 2, 3]))

    def test_positions_with_zeros_and_ties(self):
        self.assertEqual(sorted(find_square_triple([0, 0, 0])), [0, 1, 2])
        i, j, k = find_square_triple([-9, 2, 0, 9])
        self.assertEqual(sorted((i, j, k)), [0, 2, 3])
        self.assertNotEqual(k, 2)  # the zero must be a leg

    # Adversarial inputs
    def test_c_is_not_used_as_its_own_leg(self):
        self.check([0, 0, 5], False)
        self.check([0, 5, 0], False)
        self.check([5, 0, 0, -5], True)

    def test_pair_sits_at_both_ends_or_next_to_each_other(self):
        self.check([3, 100, 101, 4, 5], True)
        self.check([20, 21, 29, 1000], True)
        self.check([7, 24, 25, 11, 13], True)

    def test_squares_past_64_bits(self):
        low = -2**31
        self.assertIs(has_square_triple([low, low, 0]), True)
        self.assertIs(has_square_triple([low, low, 1]), False)
        # Floating-point square roots cannot tell these two hypotenuses apart.
        a, b, c = 2 * 10**9, 10**18 - 1, 10**18 + 1
        self.assertIs(has_square_triple([a, b, c]), True)
        self.assertIs(has_square_triple([a, b, c + 1]), False)

    def test_every_small_multiset(self):
        for size in range(6):
            for nums in combinations_with_replacement(range(-5, 6), size):
                expected = brute_force(nums)
                for name, decide in DECIDERS.items():
                    self.assertIs(decide(nums), expected, (name, nums))

    # Validation
    def test_non_integers_are_rejected(self):
        for bad in (3.0, "3", None, True):
            for decide in (has_square_triple, has_square_triple_by_value, find_square_triple):
                with self.assertRaises(ValueError):
                    decide([bad, 4, 5])
            with self.assertRaises(ValueError):
                has_square_triple_bounded([bad, 4, 5], 5)

    def test_limit_is_checked(self):
        self.assertIs(has_square_triple_bounded([3, 4, -5], 5), True)
        self.assertIs(has_square_triple_bounded([], 0), False)
        self.assertIs(has_square_triple_bounded([0, 0, 0], 0), True)
        for nums, limit in (([3, 4, 5], 4), ([0, 0, 0, -6], 5), ([], -1), ([1], 2.5)):
            with self.assertRaises(ValueError):
                has_square_triple_bounded(nums, limit)

    # Larger and random inputs
    def test_odd_numbers_never_form_a_triple(self):
        # The sum of two odd squares is 2 mod 4, and no square is 2 mod 4.
        self.check(list(range(1, 1600, 2)), False)

    def test_bounded_version_on_a_large_array(self):
        odds = list(range(1, 100_000, 2))
        self.assertIs(has_square_triple_bounded(odds, 100_000), False)
        self.assertIs(has_square_triple_bounded(odds + [4], 100_000), True)

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        seen = {True: 0, False: 0}
        for _ in range(4000):
            top = rng.choice([1, 3, 6, 15, 40, 120])
            nums = [rng.randint(-top, top) for _ in range(rng.randint(0, 12))]
            if rng.random() < 0.5:
                nums = [v for v in nums if v]  # arrays with no zero reach the main search
            expected = brute_force(nums)
            seen[expected] += 1
            for name, decide in DECIDERS.items():
                self.assertIs(decide(nums), expected, (name, nums))
            found = find_square_triple(nums)
            if found is not None:
                i, j, k = found
                self.assertEqual(len({i, j, k}), 3, (nums, found))
                self.assertTrue(all(0 <= p < len(nums) for p in found))
                self.assertEqual(nums[i] ** 2 + nums[j] ** 2, nums[k] ** 2)
        self.assertGreater(min(seen.values()), 500)


if __name__ == "__main__":
    unittest.main()
