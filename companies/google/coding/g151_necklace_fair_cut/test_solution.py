"""Tests for g151. Run with: practicebank test g151 --target solution"""

import random
import unittest
from itertools import accumulate, product

from solution import (
    find_balanced_cuts,
    find_cuts,
    find_cuts_any_counts,
    find_cuts_from_counts,
    pieces,
)


def split(s, cuts):
    """The two pieces, written apart from the solution file."""
    if len(cuts) == 1:
        return s[:cuts[0]], s[cuts[0]:]
    i, j = cuts
    return s[i:j], s[j:] + s[:i]


def every_cut(s):
    n = len(s)
    for p in range(1, n):
        yield [p]
    for i in range(1, n):
        for j in range(i + 1, n):
            yield [i, j]


def fair(a, b):
    return a.count("D") == b.count("D") and a.count("R") == b.count("R")


def brute_fair(s):
    """First valid answer: one cut before two cuts, then the smallest i."""
    if not s:
        return []
    for cuts in every_cut(s):
        if fair(*split(s, cuts)):
            return cuts
    return None


def balanced(piece):
    return piece.count("D") == piece.count("R")


def brute_balanced_size(s):
    """Return the fewest cuts for two balanced non-empty pieces, or None."""
    for cuts in every_cut(s):
        if all(balanced(piece) for piece in split(s, cuts)):
            return len(cuts)
    return None


def d_counts(s):
    return [0] + list(accumulate(int(letter == "D") for letter in s))


def necklaces(max_length):
    for n in range(max_length + 1):
        for letters in product("DR", repeat=n):
            yield "".join(letters)


class TestBase(unittest.TestCase):
    def test_reported_examples(self):
        self.assertEqual(find_cuts("DRDR"), [2])
        self.assertEqual(pieces("DRDR", [2]), ("DR", "DR"))
        self.assertEqual(find_cuts("DDRR"), [1, 3])
        self.assertEqual(pieces("DDRR", [1, 3]), ("DR", "RD"))
        self.assertIsNone(find_cuts("DDDRRR"))

    def test_small_cases(self):
        self.assertEqual(find_cuts(""), [])
        self.assertEqual(pieces("", []), ("", ""))
        self.assertIsNone(find_cuts("DR"))
        self.assertIsNone(find_cuts("RD"))
        self.assertEqual(find_cuts("DDDDRRRR"), [2, 6])

    def test_last_start_position(self):
        # Only the piece that starts at index 3 of 0..3 fits.
        self.assertEqual(find_cuts("DRRRRDDD"), [3, 7])

    def test_odd_half_is_impossible_in_any_arrangement(self):
        self.assertIsNone(find_cuts("DRDRDR"))
        self.assertIsNone(find_cuts("DRRDDR"))

    def test_bad_input(self):
        for s in ("DDR", "D", "DDDR", "dr", "DRX", "DR D"):
            with self.assertRaises(ValueError):
                find_cuts(s)

    def test_pieces_rejects_bad_cuts(self):
        for cuts in ([], [0], [4], [3, 1], [2, 2], [1, 2, 3]):
            with self.assertRaises(ValueError):
                pieces("DDRR", cuts)

    def test_every_short_necklace(self):
        for s in necklaces(10):
            if balanced(s):
                self.assertEqual(find_cuts(s), brute_fair(s), s)

    def test_every_rotation_of_two_blocks(self):
        # Up to the order of the two pieces, a ring of two blocks has one fair split.
        # Rotations move that split to every position, the first and the last included.
        m = 24
        ring = "D" * m + "R" * m
        for shift in range(2 * m):
            s = ring[shift:] + ring[:shift]
            start = (m // 2 - shift) % m
            expected = [m] if start == 0 else [start, start + m]
            self.assertEqual(find_cuts(s), expected, shift)
            self.assertEqual(find_cuts_from_counts(d_counts(s)), expected, shift)

    def test_large_input(self):
        m = 100_000
        self.assertEqual(find_cuts("D" * m + "R" * m), [m // 2, m // 2 + m])


class TestAnyCounts(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_cuts_any_counts("DDDD"), [2])
        self.assertEqual(find_cuts_any_counts("DDRRRR"), [1, 4])
        self.assertIsNone(find_cuts_any_counts("DDR"))
        self.assertIsNone(find_cuts_any_counts("DRRR"))
        with self.assertRaises(ValueError):
            find_cuts_any_counts("AB")

    def test_every_short_necklace(self):
        for s in necklaces(9):
            self.assertEqual(find_cuts_any_counts(s), brute_fair(s), s)

    def test_random_longer(self):
        rng = random.Random(151)
        for _ in range(200):
            s = "".join(rng.choice("DR") for _ in range(rng.randint(10, 24)))
            self.assertEqual(find_cuts_any_counts(s), brute_fair(s), s)


class TestBalanced(unittest.TestCase):
    def test_examples(self):
        self.assertIsNone(find_balanced_cuts(""))
        self.assertIsNone(find_balanced_cuts("DR"))
        self.assertEqual(find_balanced_cuts("DRRD"), [2])
        self.assertEqual(find_balanced_cuts("DDDRRR"), [2, 4])
        with self.assertRaises(ValueError):
            find_balanced_cuts("DDR")
        with self.assertRaises(ValueError):
            find_balanced_cuts("D-")

    def test_every_short_necklace(self):
        for s in necklaces(10):
            if not balanced(s):
                continue
            cuts = find_balanced_cuts(s)
            size = brute_balanced_size(s)
            self.assertEqual(None if cuts is None else len(cuts), size, s)
            self.assertEqual(cuts is None, len(s) < 4, s)
            if cuts is not None:
                a, b = split(s, cuts)
                self.assertTrue(a and b and balanced(a) and balanced(b), (s, cuts))
                # Smallest last position among the answers with this many cuts.
                best = min(c[-1] for c in every_cut(s)
                           if len(c) == size and all(map(balanced, split(s, c))))
                self.assertEqual(cuts[-1], best, s)


    def test_first_repeat_comes_late(self):
        # The running sum climbs for half of the string before any value repeats.
        m = 100_000
        self.assertEqual(find_balanced_cuts("D" * m + "R" * m), [m - 1, m + 1])


class TestStoredCounts(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_cuts_from_counts(d_counts("DRDR")), [2])
        self.assertEqual(find_cuts_from_counts(d_counts("DDRR")), [1, 3])
        self.assertIsNone(find_cuts_from_counts(d_counts("DDDRRR")))
        self.assertEqual(find_cuts_from_counts([0]), [])
        with self.assertRaises(ValueError):
            find_cuts_from_counts([])
        # A jump of two letters at once is not a running count.
        with self.assertRaises(ValueError):
            find_cuts_from_counts([0, 0, 2, 2, 2])

    def test_every_short_necklace(self):
        for s in necklaces(10):
            cuts = find_cuts_from_counts(d_counts(s))
            expected = find_cuts_any_counts(s)
            self.assertEqual(cuts is None, expected is None, s)
            if cuts:
                self.assertEqual(len(cuts), len(expected), s)
                self.assertTrue(fair(*split(s, cuts)), (s, cuts))

    def test_reads_few_entries(self):
        class CountingList(list):
            reads = 0

            def __getitem__(self, index):
                CountingList.reads += 1
                return super().__getitem__(index)

        m = 2 ** 16
        s = "R" * 10 + "D" * m + "R" * (m - 10)
        cuts = find_cuts_from_counts(CountingList(d_counts(s)))
        self.assertTrue(fair(*split(s, cuts)))
        self.assertLess(CountingList.reads, 60)


if __name__ == "__main__":
    unittest.main()
