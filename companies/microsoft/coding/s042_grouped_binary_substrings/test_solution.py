"""Tests for s042."""

import itertools
import random
import unittest

from solution import (
    count_distinct_grouped_substrings,
    count_grouped_substrings,
    count_grouped_substrings_in_chunks,
)

EXAMPLES = [
    ("0011", 2),
    ("00110011", 6),
    ("10101", 4),
    ("0001", 1),
    ("0110", 2),
    ("0", 0),
    ("1111", 0),
]


def qualifying_texts(s):
    """List every qualifying occurrence by checking all substrings directly."""
    found = []
    for start in range(len(s)):
        for end in range(start + 1, len(s) + 1):
            text = s[start:end]
            if text.count("0") != text.count("1"):
                continue
            changes = sum(a != b for a, b in zip(text, text[1:]))
            if changes == 1:
                found.append(text)
    return found


def random_binary(rng, max_length):
    """Build a string from blocks, so that long blocks are common."""
    pieces = []
    for _ in range(rng.randint(0, 6)):
        pieces.append(rng.choice("01") * rng.randint(1, 6))
    return "".join(pieces)[:max_length]


def random_split(rng, s):
    chunks = []
    position = 0
    while position < len(s):
        size = rng.randint(0, 4)
        chunks.append(s[position:position + size])
        position += size
    return chunks


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for s, expected in EXAMPLES:
            with self.subTest(s=s):
                self.assertEqual(count_grouped_substrings(s), expected)

    def test_empty(self):
        self.assertEqual(count_grouped_substrings(""), 0)

    def test_last_block_is_counted(self):
        self.assertEqual(count_grouped_substrings("01"), 1)
        self.assertEqual(count_grouped_substrings("000111"), 3)

    def test_unequal_neighbors(self):
        self.assertEqual(count_grouped_substrings("0000011"), 2)
        self.assertEqual(count_grouped_substrings("0011111"), 2)
        self.assertEqual(count_grouped_substrings("0001100000"), 4)

    def test_invalid_characters(self):
        for s in ["2", "01a", " 01", "0-1", "0\u0661", "\uff10\uff11"]:
            with self.subTest(s=s):
                with self.assertRaises(ValueError):
                    count_grouped_substrings(s)

    def test_all_short_strings(self):
        for length in range(11):
            for chars in itertools.product("01", repeat=length):
                s = "".join(chars)
                self.assertEqual(
                    count_grouped_substrings(s), len(qualifying_texts(s)), s
                )

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(500):
            s = random_binary(rng, 36)
            self.assertEqual(
                count_grouped_substrings(s), len(qualifying_texts(s)), s
            )

    def test_growing_and_shrinking_runs(self):
        # The runs are 1, 2, ..., 400, so the pairs add 1 + 2 + ... + 399.
        s = "".join("01"[k % 2] * k for k in range(1, 401))
        self.assertEqual(count_grouped_substrings(s), 399 * 400 // 2)
        self.assertEqual(count_grouped_substrings(s[::-1]), 399 * 400 // 2)

    def test_swapping_digits_or_reversing_keeps_the_count(self):
        rng = random.Random(696)
        swap = str.maketrans("01", "10")
        for _ in range(200):
            s = random_binary(rng, 36)
            expected = count_grouped_substrings(s)
            self.assertEqual(count_grouped_substrings(s.translate(swap)), expected, s)
            self.assertEqual(count_grouped_substrings(s[::-1]), expected, s)

    def test_large_inputs(self):
        half = 100_000
        self.assertEqual(count_grouped_substrings("0" * half + "1" * half), half)
        self.assertEqual(count_grouped_substrings("01" * half), 2 * half - 1)


class ChunkTests(unittest.TestCase):
    def test_examples_one_character_at_a_time(self):
        for s, expected in EXAMPLES:
            with self.subTest(s=s):
                self.assertEqual(
                    count_grouped_substrings_in_chunks(iter(s)), expected
                )

    def test_empty_chunks(self):
        self.assertEqual(count_grouped_substrings_in_chunks([]), 0)
        self.assertEqual(count_grouped_substrings_in_chunks(["", ""]), 0)
        self.assertEqual(
            count_grouped_substrings_in_chunks(["", "00", "", "11", ""]), 2
        )

    def test_block_crosses_a_border(self):
        self.assertEqual(count_grouped_substrings_in_chunks(["0", "001", "11"]), 3)

    def test_invalid_character_in_a_later_chunk(self):
        with self.assertRaises(ValueError):
            count_grouped_substrings_in_chunks(["01", "0x"])

    def test_random_splits(self):
        rng = random.Random(7)
        for _ in range(500):
            s = random_binary(rng, 30)
            chunks = random_split(rng, s)
            self.assertEqual(
                count_grouped_substrings_in_chunks(iter(chunks)),
                len(qualifying_texts(s)),
                chunks,
            )


class DistinctTests(unittest.TestCase):
    def test_small_cases(self):
        cases = [("", 0), ("0", 0), ("111", 0), ("01", 1), ("10101", 2),
                 ("00110011", 4), ("0001", 1), ("0110001", 3)]
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(count_distinct_grouped_substrings(s), expected)

    def test_invalid_character(self):
        with self.assertRaises(ValueError):
            count_distinct_grouped_substrings("012")

    def test_random_against_brute_force(self):
        rng = random.Random(99)
        for _ in range(500):
            s = random_binary(rng, 36)
            self.assertEqual(
                count_distinct_grouped_substrings(s),
                len(set(qualifying_texts(s))),
                s,
            )


if __name__ == "__main__":
    unittest.main()
