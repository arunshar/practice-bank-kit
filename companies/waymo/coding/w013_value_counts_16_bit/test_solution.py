"""Tests for w013: Count 16-bit values without a hash table."""

import random
import unittest

from solution import (
    count_values,
    count_values_32_bit,
    count_values_prefix,
    render_input,
)

SOURCE_VALUES = [5, 1, 5, 65535, 1, 0, 5, 65535]
SOURCE_PAIRS = [(0, 1), (1, 2), (5, 3), (65535, 2)]


def brute_force(values):
    """Count each distinct value with a full scan of the list."""
    distinct = []
    for value in values:
        if value not in distinct:
            distinct.append(value)
    return [(value, values.count(value)) for value in sorted(distinct)]


class SharedChecks:
    """Checks that hold for the 16-bit and the 32-bit function."""

    limit = 0

    def count(self, values):
        raise NotImplementedError

    def test_source_example(self):
        self.assertEqual(self.count(SOURCE_VALUES), SOURCE_PAIRS)

    def test_empty(self):
        self.assertEqual(self.count([]), [])

    def test_single_item(self):
        self.assertEqual(self.count([9]), [(9, 1)])

    def test_one_repeated_value(self):
        self.assertEqual(self.count([7, 7, 7, 7]), [(7, 4)])

    def test_both_ends_of_the_range(self):
        top = self.limit - 1
        self.assertEqual(self.count([top, 0, top]), [(0, 1), (top, 2)])

    def test_values_around_byte_borders(self):
        self.assertEqual(
            self.count([256, 255, 257, 256, 1]),
            [(1, 1), (255, 1), (256, 2), (257, 1)],
        )

    def test_equal_counts_follow_value_order(self):
        self.assertEqual(self.count([30, 10, 20]), [(10, 1), (20, 1), (30, 1)])

    def test_rejects_out_of_range(self):
        for bad in (-1, -self.limit, self.limit, self.limit + 5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.count([3, bad])

    def test_rejects_non_integers(self):
        for bad in (True, 1.0, "1", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.count([bad])

    def test_input_is_unchanged(self):
        values = [4, 2, 4, 0]
        self.count(values)
        self.assertEqual(values, [4, 2, 4, 0])

    def test_calls_are_independent(self):
        self.assertEqual(self.count([6]), [(6, 1)])
        self.assertEqual(self.count([6]), [(6, 1)])

    def test_last_run_has_one_item(self):
        self.assertEqual(self.count([2, 9, 2, 0, 2]), [(0, 1), (2, 3), (9, 1)])

    def test_zeros_only(self):
        self.assertEqual(self.count([0, 0, 0]), [(0, 3)])

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(40):
            low = rng.choice([0, self.limit - 6])
            span = rng.choice([1, 6, self.limit])
            high = min(self.limit, low + span)
            values = [rng.randrange(low, high) for _ in range(rng.randrange(60))]
            self.assertEqual(self.count(values), brute_force(values))


class CountValuesTest(SharedChecks, unittest.TestCase):
    limit = 65536

    def count(self, values):
        return count_values(values)

    def test_count_larger_than_16_bits(self):
        # A 16-bit counter would wrap to 0 here and lose the value.
        self.assertEqual(count_values([8] * 65536), [(8, 65536)])

    def test_every_value_present(self):
        values = list(range(65535, -1, -1))
        self.assertEqual(count_values(values), [(v, 1) for v in range(65536)])

    def test_largest_n(self):
        values = [index % 4 for index in range(1_000_000)]
        self.assertEqual(count_values(values), [(v, 250_000) for v in range(4)])


class CountValues32BitTest(SharedChecks, unittest.TestCase):
    limit = 4294967296

    def count(self, values):
        return count_values_32_bit(values)

    def test_same_low_half(self):
        self.assertEqual(
            count_values_32_bit([65537, 1, 131073, 1]),
            [(1, 2), (65537, 1), (131073, 1)],
        )

    def test_same_high_half(self):
        self.assertEqual(
            count_values_32_bit([65539, 65536, 65538, 65536]),
            [(65536, 2), (65538, 1), (65539, 1)],
        )

    def test_values_that_differ_in_one_bit(self):
        values = [1 << bit for bit in range(32)]
        self.assertEqual(count_values_32_bit(values[::-1]), [(v, 1) for v in values])

    def test_random_mixed_halves(self):
        rng = random.Random(32)
        for _ in range(40):
            values = [
                rng.choice([0, 1, 32768, 65535]) * 65536 + rng.choice([0, 1, 65535])
                for _ in range(rng.randrange(60))
            ]
            self.assertEqual(count_values_32_bit(values), brute_force(values))


class CountValuesPrefixTest(unittest.TestCase):
    def test_counts_only_the_prefix(self):
        self.assertEqual(count_values_prefix([5, 1, 5, 5, 9], 3), [(1, 1), (5, 2)])

    def test_full_length(self):
        self.assertEqual(
            count_values_prefix(SOURCE_VALUES, len(SOURCE_VALUES)), SOURCE_PAIRS
        )

    def test_zero_length(self):
        self.assertEqual(count_values_prefix([5, 1], 0), [])
        self.assertEqual(count_values_prefix([], 0), [])

    def test_items_after_the_prefix_are_not_checked(self):
        self.assertEqual(count_values_prefix([5, -1], 1), [(5, 1)])

    def test_rejects_bad_value_in_prefix(self):
        with self.assertRaises(ValueError):
            count_values_prefix([5, -1], 2)

    def test_counted_range_ends_exactly_at_length(self):
        self.assertEqual(count_values_prefix([0, 65535, 65536], 2), [(0, 1), (65535, 1)])
        with self.assertRaises(ValueError):
            count_values_prefix([0, 65535, 65536], 3)

    def test_rejects_bad_length(self):
        for bad in (-1, 3, True, 1.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_values_prefix([5, 1], bad)


class RenderInputTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            render_input("8\n5 1 5 65535 1 0 5 65535\n"),
            "0 1\n1 2\n5 3\n65535 2",
        )

    def test_one_repeated_value(self):
        self.assertEqual(render_input("4\n7 7 7 7\n"), "7 4")

    def test_empty_array(self):
        self.assertEqual(render_input("0\n"), "")
        self.assertEqual(render_input("0\n\n"), "")

    def test_leading_zeros_and_extra_spaces(self):
        self.assertEqual(render_input(" 2\n007   7 \n"), "7 2")

    def test_rejects_other_digit_forms(self):
        # A superscript two and a fullwidth five both pass str.isdigit().
        for text in ("1\n\u00b2", "1\n\uff15", "\u0661\n5"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_input(text)

    def test_rejects_malformed_text(self):
        bad_texts = [
            "",  # n is missing
            "2\n5",  # one value is missing
            "1\n5 6",  # there is one extra value
            "-1\n",
            "x\n",
            "1\n-5",
            "1\n+5",
            "1\n1_0",
            "1\n5.0",
            "1\n65536",
            "1\n\u0665",  # an Arabic-Indic digit five
        ]
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_input(text)


if __name__ == "__main__":
    unittest.main()
