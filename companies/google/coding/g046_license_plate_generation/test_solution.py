"""Tests for g046 license plate generation. Run: practicebank test g046 --target solution"""

import itertools
import random
import unittest

from solution import (
    count_pattern, generate_pattern, group_sizes, index_of, next_plate,
    pattern_at, plate_at, plate_at_any_length, plate_groups, plates_range,
    total_plates,
)


def brute_plates(length, digits_fast=True, digits="0123456789",
                 letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    """List every plate in order by explicit nested enumeration."""
    out = []
    for j in range(length + 1):
        dig = ["".join(t) for t in itertools.product(digits, repeat=length - j)]
        let = ["".join(t) for t in itertools.product(letters, repeat=j)]
        if digits_fast:
            out.extend(d + l for l in let for d in dig)
        else:
            out.extend(d + l for d in dig for l in let)
    return out


class TestBaseSequence(unittest.TestCase):
    def test_worked_examples(self):
        self.assertEqual(plate_at(0), "00000")
        self.assertEqual(plate_at(1), "00001")
        self.assertEqual(plate_at(99_999), "99999")
        self.assertEqual(plate_at(100_000), "0000A")
        self.assertEqual(plate_at(100_001), "0001A")
        self.assertEqual(plate_at(109_999), "9999A")
        self.assertEqual(plate_at(110_000), "0000B")
        self.assertEqual(plate_at(359_999), "9999Z")
        self.assertEqual(plate_at(360_000), "000AA")

    def test_letters_fast_order(self):
        self.assertEqual(plate_at(100_000, digits_fast=False), "0000A")
        self.assertEqual(plate_at(100_001, digits_fast=False), "0000B")
        self.assertEqual(plate_at(100_026, digits_fast=False), "0001A")

    def test_total_and_last(self):
        expected = (26 ** 6 - 10 ** 6) // 16
        self.assertEqual(total_plates(5), expected)
        self.assertEqual(total_plates(5), 19_244_736)
        self.assertEqual(plate_at(expected - 1), "ZZZZZ")
        with self.assertRaises(IndexError):
            plate_at(expected)
        with self.assertRaises(IndexError):
            plate_at(-1)

    def test_empty_and_single_length(self):
        self.assertEqual(plate_at(0, length=0), "")
        with self.assertRaises(IndexError):
            plate_at(1, length=0)
        self.assertEqual(total_plates(1), 36)
        self.assertEqual(plates_range(0, 100, length=1), brute_plates(1))

    def test_full_match_small_lengths(self):
        for length in range(0, 4):
            for fast in (True, False):
                expected = brute_plates(length, fast)
                got = [plate_at(i, length, fast) for i in range(len(expected))]
                self.assertEqual(got, expected)
                for i, p in enumerate(expected):
                    self.assertEqual(index_of(p, fast), i)

    def test_group_structure(self):
        self.assertEqual(group_sizes(2), [100, 260, 676])
        self.assertEqual(plate_groups(2), [(0, 0, 100), (1, 100, 260), (2, 360, 676)])

    def test_next_plate(self):
        self.assertEqual(next_plate("99999"), "0000A")
        self.assertEqual(next_plate("9999Z"), "000AA")
        self.assertEqual(next_plate("0000A", digits_fast=False), "0000B")
        with self.assertRaises(IndexError):
            next_plate("ZZZZZ")

    def test_index_of_rejects_bad_plate(self):
        with self.assertRaises(ValueError):
            index_of("0A0A0")
        with self.assertRaises(ValueError):
            index_of("00a00")

    def test_large_length(self):
        n = total_plates(30) - 1
        self.assertEqual(plate_at(n, 30), "Z" * 30)
        self.assertEqual(index_of("Z" * 30), n)

    def test_custom_alphabet_without_IOQ(self):
        letters = "ABCDEFGHJKLMNPRSTUVWXYZ"  # 23 letters, no I, O, Q
        expected = brute_plates(2, True, letters=letters)
        got = [plate_at(i, 2, True, letters=letters) for i in range(len(expected))]
        self.assertEqual(got, expected)
        self.assertEqual(total_plates(2, letters=letters), 100 + 230 + 529)

    def test_randomized_against_brute(self):
        rng = random.Random(46)
        ref = {fast: brute_plates(4, fast) for fast in (True, False)}
        for _ in range(3000):
            fast = rng.random() < 0.5
            i = rng.randrange(len(ref[fast]))
            self.assertEqual(plate_at(i, 4, fast), ref[fast][i])
            self.assertEqual(index_of(ref[fast][i], fast), i)
        # Large-length round trip.
        for _ in range(500):
            length = rng.randint(1, 12)
            i = rng.randrange(total_plates(length))
            fast = rng.random() < 0.5
            self.assertEqual(index_of(plate_at(i, length, fast), fast), i)


class TestPatternVariant(unittest.TestCase):
    def test_small_pattern(self):
        got = list(generate_pattern("LD", letters="AB", digits="01"))
        self.assertEqual(got, ["A0", "A1", "B0", "B1"])

    def test_literals_and_counts(self):
        self.assertEqual(count_pattern("LLL-DDDD"), 26 ** 3 * 10 ** 4)
        self.assertEqual(pattern_at("LLL-DDDD", 0), "AAA-0000")
        self.assertEqual(pattern_at("LLL-DDDD", 1), "AAA-0001")
        self.assertEqual(pattern_at("LLL-DDDD", 10_000), "AAB-0000")
        self.assertEqual(pattern_at("LLL-DDDD", count_pattern("LLL-DDDD") - 1), "ZZZ-9999")

    def test_empty_pattern(self):
        self.assertEqual(list(generate_pattern("")), [""])
        self.assertEqual(pattern_at("", 0), "")
        with self.assertRaises(IndexError):
            pattern_at("D", 10)

    def test_pattern_matches_product(self):
        rng = random.Random(7)
        for _ in range(30):
            pat = "".join(rng.choice("DL-") for _ in range(rng.randint(0, 4)))
            pools = [("0123456789" if c == "D" else
                      "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c == "L" else c) for c in pat]
            brute = ["".join(t) for t in itertools.product(*pools)]
            self.assertEqual(list(generate_pattern(pat)), brute)
            for k in rng.sample(range(len(brute)), min(20, len(brute))):
                self.assertEqual(pattern_at(pat, k), brute[k])


class TestAnyLengthVariant(unittest.TestCase):
    def test_concatenated_lengths(self):
        brute = brute_plates(1) + brute_plates(2) + brute_plates(3)
        for i in range(0, len(brute), 37):
            self.assertEqual(plate_at_any_length(i, 3), brute[i])
        self.assertEqual(plate_at_any_length(0, 3), "0")
        self.assertEqual(plate_at_any_length(36, 3), "00")
        with self.assertRaises(IndexError):
            plate_at_any_length(len(brute), 3)


class TestAdversarialReview(unittest.TestCase):
    def test_overflow_boundary_claim(self):
        self.assertLess(total_plates(13), 2 ** 63)
        self.assertGreater(total_plates(14), 2 ** 63)
        self.assertEqual(total_plates(5), (26 ** 6 - 10 ** 6) // 16)

    def test_every_group_boundary_round_trips(self):
        for fast in (True, False):
            for _, start, size in plate_groups(5):
                for idx in (start, start + size - 1):
                    p = plate_at(idx, 5, fast)
                    self.assertEqual(index_of(p, fast), idx)
        with self.assertRaises(IndexError):
            plate_at(total_plates(5), 5)
        with self.assertRaises(IndexError):
            next_plate("ZZZZZ")
        self.assertEqual(next_plate("99999"), "0000A")
        self.assertEqual(next_plate("9999Z"), "000AA")

    def test_bad_plates(self):
        for bad in ("0A0A0", "0000a", "A0000", "00-0A"):
            with self.assertRaises(ValueError):
                index_of(bad)


if __name__ == "__main__":
    unittest.main()
