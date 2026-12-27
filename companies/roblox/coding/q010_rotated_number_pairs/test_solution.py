"""Tests for q010. The brute force below compares every pair directly."""

import random
import sys
import unittest

from solution import (
    RotationPairCounter,
    count_distinct_value_pairs,
    count_rotation_pairs,
    count_rotation_pairs_long,
    count_rotation_pairs_no_text,
    rotation_groups,
)

SOURCE_EXAMPLE = [1001, 1100, 110, 11]
MIXED = [13, 5604, 31, 2, 13, 4560, 546, 654, 456]
BAD_NUMBERS = [-1, -13, 1.0, "13", None, True, False]


def is_rotation(left, right):
    """Try every cut of left and compare the result with right."""
    x, y = str(left), str(right)
    if len(x) != len(y):
        return False
    return any(x[len(x) - cut:] + x[:len(x) - cut] == y for cut in range(len(x)))


def brute_pairs(numbers):
    return [
        (i, j)
        for i in range(len(numbers))
        for j in range(i + 1, len(numbers))
        if is_rotation(numbers[i], numbers[j])
    ]


def pairs_inside(groups):
    return sorted(
        (group[x], group[y])
        for group in groups
        for x in range(len(group))
        for y in range(x + 1, len(group))
    )


def random_arrays(seed, rounds):
    """Few digit choices and short lengths make matches and zeros frequent."""
    rng = random.Random(seed)
    for _ in range(rounds):
        digits = rng.choice(["01", "012", "12", "0123456789"])
        longest = rng.randint(1, 6)
        numbers = []
        for _ in range(rng.randint(0, 14)):
            text = "".join(rng.choice(digits) for _ in range(rng.randint(1, longest)))
            numbers.append(int(text))
        yield numbers


class BaseProblem(unittest.TestCase):
    def check(self, numbers, expected):
        """Every way to get the count must agree with the expected value."""
        counter = RotationPairCounter()
        for value in numbers:
            counter.add(value)
        self.assertEqual(len(brute_pairs(numbers)), expected)
        self.assertEqual(count_rotation_pairs(numbers), expected)
        self.assertEqual(count_rotation_pairs_long([str(v) for v in numbers]), expected)
        self.assertEqual(count_rotation_pairs_no_text(numbers), expected)
        self.assertEqual(counter.pairs, expected)

    def test_source_example(self):
        self.check(SOURCE_EXAMPLE, 1)

    def test_source_non_pair(self):
        self.check([110, 11], 0)

    def test_question_examples(self):
        cases = [
            ([], 0),
            ([7], 0),
            ([7, 7, 7], 3),
            ([1, 10, 100], 0),
            ([1212, 2121, 1212], 3),
            ([1002, 2100, 210, 21], 1),
            ([123, 321], 0),
            ([0, 0, 10], 1),
        ]
        for numbers, expected in cases:
            with self.subTest(numbers=numbers):
                self.check(numbers, expected)

    def test_mixed_array(self):
        self.check(MIXED, 5)

    def test_every_cut_of_one_number_matches(self):
        self.check([12345, 51234, 45123, 34512, 23451], 10)

    def test_same_digits_in_another_cyclic_order(self):
        # Two different cyclic orders use the same four digits here.
        self.check([1122, 1212, 2112, 2121, 1221, 2211], 7)

    def test_periodic_numbers_with_zeros_and_mixed_lengths(self):
        # 1010 with itself, 1001 with 1100, and 101 with 110.
        self.check([1010, 1001, 101, 1010, 1100, 110, 11, 10], 3)

    def test_every_number_below_1200(self):
        numbers = list(range(1200))
        self.check(numbers, len(brute_pairs(numbers)))

    def test_large_values(self):
        self.check([10**9, 10**9, 10**8, 999999999], 1)
        self.check([100000002, 210000000, 200000001], 1)
        self.check([10**30 + 7, 7 * 10**30 + 10**29], 1)

    def test_input_is_unchanged(self):
        numbers = list(MIXED)
        count_rotation_pairs(numbers)
        self.assertEqual(numbers, MIXED)

    def test_answer_above_32_bits(self):
        self.assertEqual(count_rotation_pairs([12345] * 65537), 2147516416)

    def test_many_different_numbers(self):
        # The numbers below 100000 are checked by adding up the group sizes.
        sizes = {}
        for value in range(100000):
            text = str(value)
            name = frozenset(text[c:] + text[:c] for c in range(len(text)))
            sizes[name] = sizes.get(name, 0) + 1
        expected = sum(size * (size - 1) // 2 for size in sizes.values())
        self.assertEqual(count_rotation_pairs(range(100000)), expected)

    def test_bad_values(self):
        for count in (count_rotation_pairs, count_rotation_pairs_no_text):
            for bad in BAD_NUMBERS:
                with self.subTest(count=count.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        count([13, bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(10, 1500):
            with self.subTest(numbers=numbers):
                self.check(numbers, len(brute_pairs(numbers)))


class DistinctValues(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_distinct_value_pairs(SOURCE_EXAMPLE), 1)
        self.assertEqual(count_distinct_value_pairs([13, 13, 31, 31]), 1)
        self.assertEqual(count_distinct_value_pairs(MIXED), 3)

    def test_equal_values_do_not_count(self):
        self.assertEqual(count_distinct_value_pairs([7, 7, 7]), 0)

    def test_bad_values(self):
        # [1, True] would hide the bad value if a set were built first.
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_distinct_value_pairs([1, 0, bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(11, 600):
            expected = len(brute_pairs(sorted(set(numbers))))
            with self.subTest(numbers=numbers):
                self.assertEqual(count_distinct_value_pairs(numbers), expected)


class Groups(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(rotation_groups(SOURCE_EXAMPLE), [[0, 1]])
        self.assertEqual(rotation_groups(MIXED), [[0, 2, 4], [1, 5], [6, 7]])

    def test_no_groups(self):
        self.assertEqual(rotation_groups([]), [])
        self.assertEqual(rotation_groups([1, 10, 100]), [])

    def test_bad_values(self):
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rotation_groups([bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(12, 600):
            groups = rotation_groups(numbers)
            with self.subTest(numbers=numbers):
                self.assertEqual(pairs_inside(groups), brute_pairs(numbers))
                self.assertTrue(all(len(group) >= 2 for group in groups))
                self.assertTrue(all(group == sorted(group) for group in groups))
                self.assertEqual(groups, sorted(groups, key=lambda group: group[0]))


class LongNumerals(unittest.TestCase):
    def test_every_short_string_of_ones_and_twos(self):
        # Many of these strings repeat a shorter pattern.
        for size in range(1, 9):
            texts = [
                format(bits, f"0{size}b").replace("0", "2") for bits in range(2**size)
            ]
            with self.subTest(size=size):
                self.assertEqual(
                    count_rotation_pairs_long(texts), len(brute_pairs(texts))
                )

    def test_very_long_strings(self):
        size = 100000
        texts = [
            "1" + "0" * (size - 1),
            "10" * (size // 2),
            "1" * size,
            "1" * (size - 1) + "2",
            "2" + "1" * (size - 1),
        ]
        self.assertEqual(count_rotation_pairs_long(texts), 1)

    def test_every_cut_of_nearly_repeating_strings(self):
        # Fibonacci strings hold long repeated parts, which stress the skips.
        shorter, longer = "2", "21"
        for _ in range(9):
            shorter, longer = longer, longer + shorter
            texts = [longer[cut:] + longer[:cut] for cut in range(len(longer))]
            size = len(texts)
            self.assertEqual(count_rotation_pairs_long(texts), size * (size - 1) // 2)
            # One changed digit moves the string to another group.
            other = "3" + longer[1:]
            self.assertEqual(count_rotation_pairs_long([longer, other]), 0)

    def test_integers_above_the_text_digit_limit(self):
        limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
        if not limit:
            self.skipTest("this Python has no digit limit")
        value = 10**limit
        with self.assertRaises(ValueError):
            count_rotation_pairs([value, value])
        numeral = "1" + "0" * limit
        self.assertEqual(count_rotation_pairs_long([numeral, numeral]), 1)
        self.assertEqual(count_rotation_pairs_no_text([value, value]), 1)

    def test_bad_strings(self):
        bad_strings = ["", "00", "012", "-13", "+13", "1 3", "1a", "13\n",
                       "\u0661\u0662", "1\u00b2", 13, None]
        for bad in bad_strings:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_rotation_pairs_long(["13", bad])


class Stream(unittest.TestCase):
    def test_running_totals(self):
        counter = RotationPairCounter()
        self.assertEqual(counter.pairs, 0)
        totals = [counter.add(value) for value in MIXED]
        self.assertEqual(totals, [0, 0, 1, 1, 3, 4, 4, 5, 5])
        self.assertEqual(counter.pairs, 5)

    def test_bad_value_leaves_the_counter_unchanged(self):
        counter = RotationPairCounter()
        counter.add(13)
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                counter.add(bad)
        self.assertEqual(counter.pairs, 0)
        self.assertEqual(counter.add(31), 1)

    def test_random_against_brute_force(self):
        for numbers in random_arrays(13, 300):
            counter = RotationPairCounter()
            for size, value in enumerate(numbers, start=1):
                total = counter.add(value)
                self.assertEqual(total, len(brute_pairs(numbers[:size])), numbers[:size])


if __name__ == "__main__":
    unittest.main()
