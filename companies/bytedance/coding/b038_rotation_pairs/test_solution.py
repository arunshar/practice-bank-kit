"""Tests for b038. The brute force below compares every pair directly."""

import random
import unittest

from solution import (
    RotationPairCounter,
    count_distinct_value_pairs,
    count_rotation_pairs,
    count_rotation_pairs_long,
    integer_rotation_key,
    least_rotation_start,
    rotation_groups,
    smallest_rotation,
)

SOURCE_EXAMPLE = [13, 5604, 31, 2, 13, 4560, 546, 654, 456]
BAD_NUMBERS = [0, -1, -13, 1.0, "13", None, True]


def is_rotation(left, right):
    """Try every cut of left. This does not use a group key."""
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
            lead = rng.choice(digits.replace("0", ""))
            rest = "".join(rng.choice(digits) for _ in range(rng.randint(0, longest - 1)))
            numbers.append(int(lead + rest))
        yield numbers


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_rotation_pairs(SOURCE_EXAMPLE), 5)

    def test_source_non_pairs(self):
        self.assertEqual(count_rotation_pairs([546, 456]), 0)
        self.assertEqual(count_rotation_pairs([4560, 456]), 0)

    def test_question_examples(self):
        cases = [
            ([7], 0),
            ([7, 7, 7], 3),
            ([1, 10, 100], 0),
            ([1212, 2121, 1212], 3),
            ([1002, 2100, 210, 21], 1),
            ([123, 321], 0),
        ]
        for numbers, expected in cases:
            with self.subTest(numbers=numbers):
                self.assertEqual(count_rotation_pairs(numbers), expected)

    def test_empty(self):
        self.assertEqual(count_rotation_pairs([]), 0)

    def test_every_cut_of_one_number_matches(self):
        rotations = [12345, 51234, 45123, 34512, 23451]
        self.assertEqual(count_rotation_pairs(rotations), 10)

    def test_largest_value(self):
        self.assertEqual(count_rotation_pairs([10**9, 10**9, 10**8, 999999999]), 1)

    def test_nine_digit_rotations_with_zeros(self):
        self.assertEqual(count_rotation_pairs([100000002, 210000000, 200000001]), 1)

    def test_input_is_unchanged(self):
        numbers = list(SOURCE_EXAMPLE)
        count_rotation_pairs(numbers)
        self.assertEqual(numbers, SOURCE_EXAMPLE)

    def test_answer_above_32_bits(self):
        self.assertEqual(count_rotation_pairs([123456789] * 100000), 4999950000)

    def test_bad_values(self):
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_rotation_pairs([13, bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(38, 1500):
            with self.subTest(numbers=numbers):
                self.assertEqual(count_rotation_pairs(numbers), len(brute_pairs(numbers)))


class Adversarial(unittest.TestCase):
    def check(self, numbers, expected):
        counter = RotationPairCounter()
        for value in numbers:
            counter.add(value)
        self.assertEqual(count_rotation_pairs(numbers), expected)
        self.assertEqual(count_rotation_pairs_long([str(v) for v in numbers]), expected)
        self.assertEqual(counter.pairs, expected)
        self.assertEqual(len(brute_pairs(numbers)), expected)

    def test_same_digits_in_another_cyclic_order(self):
        # A sorted-digit key would join all of these.
        self.check([1122, 1212, 2112, 2121, 1221, 2211], 7)

    def test_periodic_numbers_with_zeros_and_mixed_lengths(self):
        # 1010 with itself, 1001 with 1100, and 101 with 110.
        self.check([1010, 1001, 101, 1010, 1100, 110, 11, 10], 3)

    def test_every_number_below_1200(self):
        numbers = list(range(1, 1200))
        self.check(numbers, len(brute_pairs(numbers)))


class SmallestRotation(unittest.TestCase):
    def test_keeps_leading_zeros(self):
        self.assertEqual(smallest_rotation(4560), "0456")
        self.assertEqual(smallest_rotation(100), "001")
        self.assertEqual(smallest_rotation(7), "7")


class Groups(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(rotation_groups(SOURCE_EXAMPLE), [[0, 2, 4], [1, 5], [6, 7]])

    def test_no_groups(self):
        self.assertEqual(rotation_groups([]), [])
        self.assertEqual(rotation_groups([1, 10, 100]), [])

    def test_bad_values(self):
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rotation_groups([bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(39, 600):
            groups = rotation_groups(numbers)
            with self.subTest(numbers=numbers):
                self.assertEqual(pairs_inside(groups), brute_pairs(numbers))
                self.assertTrue(all(len(group) >= 2 for group in groups))
                self.assertTrue(all(group == sorted(group) for group in groups))
                self.assertEqual(groups, sorted(groups, key=lambda group: group[0]))


class DistinctValues(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_distinct_value_pairs(SOURCE_EXAMPLE), 3)

    def test_equal_values_do_not_count(self):
        self.assertEqual(count_distinct_value_pairs([7, 7, 7]), 0)
        self.assertEqual(count_distinct_value_pairs([13, 13, 31, 31]), 1)

    def test_bad_values(self):
        # [1, True] would hide the bad value if a set were built first.
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_distinct_value_pairs([1, bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(40, 600):
            expected = len(brute_pairs(sorted(set(numbers))))
            with self.subTest(numbers=numbers):
                self.assertEqual(count_distinct_value_pairs(numbers), expected)


class LongNumerals(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_rotation_pairs_long([str(v) for v in SOURCE_EXAMPLE]), 5)

    def test_least_rotation_on_all_short_binary_strings(self):
        for size in range(1, 11):
            for bits in range(2**size):
                text = format(bits, f"0{size}b")
                start = least_rotation_start(text)
                self.assertIn(start, range(size))
                best = min(text[c:] + text[:c] for c in range(size))
                self.assertEqual(text[start:] + text[:start], best, text)

    def test_long_strings(self):
        size = 100000
        texts = [
            "1" + "0" * (size - 1),
            "10" * (size // 2),
            "1" * size,
            "1" * (size - 1) + "2",
        ]
        moved = "2" + "1" * (size - 1)
        self.assertEqual(count_rotation_pairs_long(texts + [moved]), 1)

    def test_bad_strings(self):
        for bad in ["", "0", "012", "-13", "1 3", "1a", "\u0661\u0662", "1\u00b2", 13, None]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_rotation_pairs_long(["13", bad])

    def test_random_against_brute_force(self):
        for numbers in random_arrays(41, 600):
            with self.subTest(numbers=numbers):
                result = count_rotation_pairs_long([str(v) for v in numbers])
                self.assertEqual(result, len(brute_pairs(numbers)))


class IntegerKeyAndStream(unittest.TestCase):
    def test_key_matches_text_version(self):
        for value in list(range(1, 3000)) + [99999, 100000, 999999999, 10**9]:
            text = smallest_rotation(value)
            self.assertEqual(integer_rotation_key(value), (len(text), int(text)))

    def test_running_totals(self):
        counter = RotationPairCounter()
        totals = [counter.add(value) for value in SOURCE_EXAMPLE]
        self.assertEqual(totals, [0, 0, 1, 1, 3, 4, 4, 5, 5])
        self.assertEqual(counter.pairs, 5)

    def test_length_stays_in_the_key(self):
        counter = RotationPairCounter()
        self.assertEqual([counter.add(v) for v in (1, 10, 100)], [0, 0, 0])

    def test_bad_value_leaves_the_counter_unchanged(self):
        counter = RotationPairCounter()
        counter.add(13)
        for bad in BAD_NUMBERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                counter.add(bad)
        self.assertEqual(counter.add(31), 1)

    def test_random_against_brute_force(self):
        for numbers in random_arrays(42, 300):
            counter = RotationPairCounter()
            for size, value in enumerate(numbers, start=1):
                total = counter.add(value)
                self.assertEqual(total, len(brute_pairs(numbers[:size])), numbers[:size])


if __name__ == "__main__":
    unittest.main()
