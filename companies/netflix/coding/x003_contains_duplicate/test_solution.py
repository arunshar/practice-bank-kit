"""Tests for x003. Run with: practicebank test x003 --target solution"""

import random
import unittest

from solution import (
    answer_from_text,
    contains_duplicate,
    find_nearby_similar_pair,
    has_nearby_duplicate,
    has_nearby_similar_pair,
    has_nearby_similar_reals,
    has_similar_pair,
)

# The five examples from the source: names and the expected answer.
SOURCE_EXAMPLES = [
    (["A", "B", "C", "D", "A"], True),
    (["A", "B", "C", "D"], False),
    ([], False),
    (["X"], False),
    (["A", "A", "A", "A", "A", "A"], True),
]

EXAMPLES = [
    # nums, index_diff, value_diff, expected pair
    ([10, 4, 17, 6, 30], 2, 2, (1, 3)),
    ([2, 8, 14, 2, 8, 14], 2, 5, None),
    ([-1, 1], 1, 1, None),
    ([5, 5], 0, 100, None),
    ([7, 3, 7], 2, 0, (0, 2)),
]


def brute_pair(nums, index_diff, value_diff):
    """Check every pair, smallest j first and then largest i."""
    for j in range(len(nums)):
        for i in range(j - 1, -1, -1):
            if j - i <= index_diff and abs(nums[i] - nums[j]) <= value_diff:
                return i, j
    return None


def brute_duplicate(items, index_diff):
    """Check every pair of positions for equal items within the limit."""
    return any(
        items[i] == items[j]
        for j in range(len(items))
        for i in range(j)
        if j - i <= index_diff
    )


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        for names, expected in SOURCE_EXAMPLES:
            with self.subTest(names=names):
                self.assertIs(contains_duplicate(names), expected)

    def test_source_examples_as_text(self):
        for names, expected in SOURCE_EXAMPLES:
            text = f"{len(names)}\n{' '.join(names)}\n"
            with self.subTest(text=text):
                self.assertEqual(
                    answer_from_text(text), "true" if expected else "false"
                )

    def test_repeat_at_each_end(self):
        self.assertIs(contains_duplicate(["a", "a", "b"]), True)
        self.assertIs(contains_duplicate(["b", "a", "a"]), True)

    def test_exact_equality(self):
        self.assertIs(contains_duplicate(["Dark", "dark"]), False)
        self.assertIs(contains_duplicate(["", ""]), True)
        self.assertIs(contains_duplicate(["1", "01"]), False)

    def test_integers(self):
        self.assertIs(contains_duplicate([3, -3, 0]), False)
        self.assertIs(contains_duplicate([3, -3, 0, -3]), True)

    def test_text_layout(self):
        self.assertEqual(answer_from_text("0"), "false")
        self.assertEqual(answer_from_text("0\n"), "false")
        self.assertEqual(answer_from_text("3\r\nA  B   A\r\n\r\n"), "true")
        self.assertEqual(answer_from_text("2\nA B"), "false")

    def test_bad_text(self):
        bad = ["", "\nA", "x\nA", "-1\nA", "+1\nA", "1.0\nA", "1_0\nA",
               "\u0661\nA", "\u00b2\nA B", "2\nA", "1\nA B", "1", "0\nA",
               "1\nA\nB"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                answer_from_text(text)

    def test_random_against_brute_force(self):
        rng = random.Random(217)
        for _ in range(2000):
            items = [rng.randint(-9, 9) for _ in range(rng.randint(0, 8))]
            names = [f"show{item}" for item in items]
            expected = brute_duplicate(items, len(items))
            self.assertIs(contains_duplicate(items), expected, items)
            self.assertIs(contains_duplicate(names), expected, names)

    def test_largest_input(self):
        names = [f"show{i}" for i in range(200_000)]
        self.assertIs(contains_duplicate(names), False)
        names[-1] = names[0]
        self.assertIs(contains_duplicate(names), True)
        self.assertIs(has_nearby_duplicate(names, 199_998), False)
        self.assertIs(has_nearby_duplicate(names, 199_999), True)


class DistanceTests(unittest.TestCase):
    def test_limit_is_inclusive(self):
        for items in ([1, 2, 3, 1], ["a", "b", "c", "a"]):
            self.assertIs(has_nearby_duplicate(items, 3), True)
            self.assertIs(has_nearby_duplicate(items, 2), False)

    def test_zero_limit_matches_nothing(self):
        self.assertIs(has_nearby_duplicate([4, 4, 4], 0), False)

    def test_later_repeat_is_closer(self):
        self.assertIs(has_nearby_duplicate([1, 2, 3, 1, 1], 1), True)
        self.assertIs(has_nearby_duplicate([1, 0, 2, 1, 5, 1], 2), True)

    def test_short_inputs_and_large_limit(self):
        self.assertIs(has_nearby_duplicate([], 5), False)
        self.assertIs(has_nearby_duplicate(["a"], 5), False)
        self.assertIs(has_nearby_duplicate(["a", "a"], 10**12), True)

    def test_random_against_brute_force(self):
        rng = random.Random(219)
        for _ in range(4000):
            items = [rng.randint(-5, 5) for _ in range(rng.randint(0, 11))]
            limit = rng.randint(0, 12)
            expected = brute_duplicate(items, limit)
            self.assertIs(
                has_nearby_duplicate(items, limit), expected, (items, limit)
            )

    def test_agrees_with_zero_value_limit(self):
        rng = random.Random(220219)
        for _ in range(500):
            items = [rng.randint(0, 20) for _ in range(12)]
            limit = rng.randint(0, 12)
            self.assertIs(
                has_nearby_duplicate(items, limit),
                has_nearby_similar_pair(items, limit, 0),
            )


class ItemValidationTests(unittest.TestCase):
    def test_bad_items(self):
        for items in (["1", 1], [1, True], [1.0, 1.0], [None], "ABCA", [["a"]]):
            with self.subTest(items=items):
                with self.assertRaises(ValueError):
                    contains_duplicate(items)
                with self.assertRaises(ValueError):
                    has_nearby_duplicate(items, 1)

    def test_bad_item_after_a_match(self):
        with self.assertRaises(ValueError):
            contains_duplicate([1, 1, "x"])

    def test_bad_limit(self):
        for limit in (-1, 1.0, True, None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                has_nearby_duplicate([1, 1], limit)

    def test_input_is_not_changed(self):
        names = ["b", "a", "c"]
        contains_duplicate(names)
        has_nearby_duplicate(names, 1)
        self.assertEqual(names, ["b", "a", "c"])


class IntegerTests(unittest.TestCase):
    def check(self, nums, index_diff, value_diff, expected):
        args = (nums, index_diff, value_diff)
        with self.subTest(args=args):
            self.assertEqual(find_nearby_similar_pair(*args), expected)
            self.assertIs(has_nearby_similar_pair(*args), expected is not None)
            self.assertIs(has_nearby_similar_reals(*args), expected is not None)

    def test_examples(self):
        for case in EXAMPLES:
            self.check(*case)

    def test_short_arrays(self):
        self.check([], 3, 3, None)
        self.check([1], 3, 3, None)

    def test_index_limit_is_inclusive(self):
        self.check([1, 100, 200, 1], 3, 0, (0, 3))
        self.check([1, 100, 200, 1], 2, 0, None)

    def test_value_limit_is_inclusive_on_both_sides(self):
        self.check([10, 13], 1, 3, (0, 1))
        self.check([13, 10], 1, 3, (0, 1))
        self.check([10, 14], 1, 3, None)
        self.check([14, 10], 1, 3, None)

    def test_negative_values_around_zero(self):
        self.check([-1, 1], 1, 2, (0, 1))
        self.check([-3, 3], 1, 5, None)
        self.check([-5, -7], 1, 2, (0, 1))
        self.check([-5, -8], 1, 2, None)

    def test_zero_index_limit_matches_nothing(self):
        self.check([4, 4, 4, 4], 0, 0, None)

    def test_limits_larger_than_the_input(self):
        self.check([-10**9, 10**9], 10**12, 2 * 10**9, (0, 1))
        self.check([-10**9, 10**9], 10**12, 2 * 10**9 - 1, None)

    def test_pair_tie_prefers_largest_first_position(self):
        self.check([0, 4, 2], 2, 2, (1, 2))
        self.check([4, 0, 2], 2, 2, (1, 2))

    def test_expired_value_shares_a_bucket_with_the_new_one(self):
        # Removal must come before the insert, or the new entry is lost.
        self.check([6, 50, 7, 90, 8], 1, 2, None)
        self.check([6, 50, 7, 90, 8, 8], 1, 2, (4, 5))
        self.check([-1, 20, -3, -2], 1, 2, (2, 3))

    def test_values_at_the_limits_of_the_range(self):
        top = 10**9
        self.check([-top, top, -top + 1], 2, 1, (0, 2))
        self.check([-top, top, -top + 1], 1, 1, None)
        self.check([top, -top, top - 1], 2, 0, None)

    def test_input_is_not_changed(self):
        nums = [9, 1, 5]
        find_nearby_similar_pair(nums, 2, 1)
        has_nearby_similar_reals(nums, 2, 1)
        has_similar_pair(nums, 1)
        self.assertEqual(nums, [9, 1, 5])

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(6000):
            span = rng.choice([3, 12, 60])
            nums = [rng.randint(-span, span) for _ in range(rng.randint(0, 12))]
            index_diff, value_diff = rng.randint(0, 13), rng.randint(0, 6)
            expected = brute_pair(nums, index_diff, value_diff)
            self.check(nums, index_diff, value_diff, expected)

    def test_large_inputs_without_a_match(self):
        nums = [3 * ((i * 7919) % 100_000) - 150_000 for i in range(100_000)]
        for index_diff in (1_000, 100_000):
            self.assertFalse(has_nearby_similar_pair(nums, index_diff, 2))
        self.assertFalse(has_nearby_similar_reals(nums, 1_000, 2))


class RealTests(unittest.TestCase):
    def test_examples(self):
        self.assertFalse(has_nearby_similar_reals([0.0, 0.75], 1, 0.5))
        self.assertTrue(has_nearby_similar_reals([0.0, 0.75], 1, 0.75))
        self.assertTrue(has_nearby_similar_reals([0.75, 0.0], 1, 0.75))

    def test_signed_zero_and_overflowing_difference(self):
        self.assertTrue(has_nearby_similar_reals([0.0, -0.0], 1, 0))
        self.assertFalse(has_nearby_similar_reals([-1.7e308, 1.7e308], 1, 1e308))
        # The expired value must leave the window even when zeros compare equal.
        self.assertFalse(has_nearby_similar_reals([0.0, 9.0, -0.0], 1, 0.5))

    def test_random_quarters_against_brute_force(self):
        rng = random.Random(220)
        for _ in range(3000):
            nums = [rng.randint(-60, 60) / 4 for _ in range(rng.randint(0, 10))]
            index_diff, value_diff = rng.randint(0, 11), rng.randint(0, 8) / 4
            expected = brute_pair(nums, index_diff, value_diff) is not None
            self.assertIs(
                has_nearby_similar_reals(nums, index_diff, value_diff),
                expected,
                (nums, index_diff, value_diff),
            )

    def test_invalid_inputs(self):
        nan, inf = float("nan"), float("inf")
        bad = [
            ([1.0, nan], 1, 1.0),
            ([1.0, inf], 1, 1.0),
            ([1, 2.0], 1, 1.0),
            ([True, 2], 1, 1.0),
            (["1"], 1, 1.0),
            ([1.0], -1, 1.0),
            ([1.0], 1.0, 1.0),
            ([1.0], 1, -0.5),
            ([1.0], 1, nan),
            ([1.0], 1, inf),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                has_nearby_similar_reals(*args)


class NoIndexLimitTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertIs(has_similar_pair([2, 8, 14, 2], 0), True)
        self.assertIs(has_similar_pair([2, 8, 14], 5), False)
        self.assertIs(has_similar_pair([2, 8, 14], 6), True)
        self.assertIs(has_similar_pair([], 5), False)
        self.assertIs(has_similar_pair([1], 5), False)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(2000):
            nums = [rng.randint(-40, 40) for _ in range(rng.randint(0, 9))]
            limit = rng.randint(0, 5)
            expected = brute_pair(nums, len(nums), limit) is not None
            self.assertIs(has_similar_pair(nums, limit), expected)


class ValidationTests(unittest.TestCase):
    def test_bad_limits_and_values(self):
        bad = [
            ([1, 2], -1, 0),
            ([1, 2], 0, -1),
            ([], -1, 0),
            ([1, 2], 1.0, 0),
            ([1, 2], 1, 0.5),
            ([1, 2], True, 0),
            ([1, 2.5], 1, 0),
            ([1, True], 1, 0),
            ([1, 1, "x"], 1, 0),
        ]
        for function in (has_nearby_similar_pair, find_nearby_similar_pair):
            for args in bad:
                with self.subTest(function=function.__name__, args=args):
                    with self.assertRaises(ValueError):
                        function(*args)

    def test_bad_input_without_index_limit(self):
        for args in [([1, 2], -1), ([1, 2], 0.5), ([1, 2.0], 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                has_similar_pair(*args)


class AdversarialTests(unittest.TestCase):
    def test_float_limit_that_rounding_decides(self):
        # 0.3 - 0.1 rounds to just below 0.2, and 0.8 - 0.6 to just above it.
        self.assertIs(has_nearby_similar_reals([0.1, 0.3], 1, 0.2), True)
        self.assertIs(has_nearby_similar_reals([0.6, 0.8], 1, 0.2), False)

    def test_integers_beyond_float_range(self):
        huge = 10**400
        self.assertIs(has_nearby_similar_reals([huge, 0, huge + 1], 2, 1), True)
        self.assertEqual(find_nearby_similar_pair([huge, 0, huge + 1], 2, 1), (0, 2))
        self.assertIsNone(find_nearby_similar_pair([-huge, 0, -huge - 2], 2, 1))

    def test_nearest_match_is_in_the_upper_bucket(self):
        # With width 3, the value 2 has a match below it and one above it.
        self.assertEqual(find_nearby_similar_pair([0, 4, 2], 2, 2), (1, 2))
        self.assertEqual(find_nearby_similar_pair([3, -1, 1], 2, 2), (1, 2))

    def test_unusual_separator_stays_inside_a_name(self):
        self.assertEqual(answer_from_text("2\nA\u2028A A"), "false")


if __name__ == "__main__":
    unittest.main()
