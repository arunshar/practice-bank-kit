"""Tests for b069. Every expected value comes from a literal or a brute force."""

import random
import tracemalloc
import unittest
from itertools import combinations, cycle, groupby, islice

from solution import (
    RunStream,
    longest_run_after_deletions,
    longest_run_after_replacements,
    longest_run_of_letter,
    longest_run_window,
    longest_run_with_costs,
    min_replacements,
)

BAD_COUNTS = (-1, True, 1.0, "1", None)


def brute_window(s, k):
    """Check every block, longest first and then leftmost."""
    for length in range(len(s), 0, -1):
        for start in range(len(s) - length + 1):
            block = s[start:start + length]
            # Dict order gives first appearance, and max keeps the first maximum.
            letter = max(dict.fromkeys(block), key=block.count)
            if length - block.count(letter) <= k:
                return start, length, letter
    return 0, 0, ""


def brute_costs(s, costs, budget, letters=None):
    best = 0
    for i in range(len(s)):
        for j in range(i + 1, len(s) + 1):
            for letter in letters or set(s):
                price = sum(costs[p] for p in range(i, j) if s[p] != letter)
                if price <= budget:
                    best = max(best, j - i)
    return best


def brute_deletions(s, k):
    """Really delete every set of at most k positions."""
    best = 0
    for size in range(min(k, len(s)) + 1):
        for gone in combinations(range(len(s)), size):
            kept = [c for i, c in enumerate(s) if i not in gone]
            for _, run in groupby(kept):
                best = max(best, len(list(run)))
    return best


def brute_min_replacements(s, length):
    if length == 0:
        return 0
    blocks = [s[i:i + length] for i in range(len(s) - length + 1)]
    return min(length - max(map(b.count, b)) for b in blocks)


def random_text(rng, longest, alphabet="ABCD"):
    letters = alphabet[:rng.randint(1, len(alphabet))]
    return "".join(rng.choice(letters) for _ in range(rng.randint(0, longest)))


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(longest_run_after_replacements("ABAB", 2), 4)
        self.assertEqual(longest_run_after_replacements("AABABBA", 1), 4)

    def test_source_checklist(self):
        # No budget, identical letters, alternating letters, budget above the length.
        cases = [("AABABBA", 0, 2), ("QQQQQ", 0, 5), ("QQQQQ", 2, 5),
                 ("ABABAB", 0, 1), ("ABABAB", 1, 3), ("ABABAB", 2, 5), ("ABABAB", 3, 6),
                 ("AABABBA", 7, 7), ("AABABBA", 8, 7), ("AABABBA", 1000, 7)]
        for s, k, want in cases:
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_after_replacements(s, k), want)
                self.assertEqual(brute_window(s, k)[1], want)

    def test_examples(self):
        cases = [("BAABAC", 1, 4), ("BAABAC", 2, 5), ("AABBB", 0, 3),
                 ("PQRST", 2, 3), ("XY", 5, 2), ("", 3, 0)]
        for s, k, want in cases:
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_after_replacements(s, k), want)

    def test_edges(self):
        cases = [("", 0, 0), ("A", 0, 1), ("A", 1, 1), ("AB", 0, 1), ("AB", 1, 2),
                 ("ZZZZ", 0, 4), ("ABCABC", 3, 5), ("ABCABC", 4, 6),
                 ("AAABCDEFGGGG", 1, 5), ("AAAABCDEFGGG", 1, 5)]
        for s, k, want in cases:
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_after_replacements(s, k), want)

    def test_stale_highest_count(self):
        # The early run sets the record, and later windows hold a lower true count.
        cases = [("AAAABCDEBCDE", 2, 6), ("AAABCDBCBBBB", 1, 6),
                 ("AAAAXYZXYZBBBBB", 0, 5), ("AAAAXYZXYZBBBB", 0, 4)]
        for s, k, want in cases:
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_after_replacements(s, k), want)
                self.assertEqual(brute_window(s, k)[1], want)

    def test_other_characters(self):
        self.assertEqual(longest_run_after_replacements("aAaA", 1), 3)
        self.assertEqual(longest_run_after_replacements("é é", 1), 3)

    def test_bad_k(self):
        for k in BAD_COUNTS:
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    longest_run_after_replacements("AB", k)

    def test_every_short_string(self):
        texts = [""]
        for _ in range(6):
            texts += [t + c for t in texts if len(t) == len(texts[-1]) for c in "ABC"]
        self.assertEqual(len(texts), sum(3 ** n for n in range(7)))
        for s in texts:
            for k in range(len(s) + 2):
                self.assertEqual(longest_run_after_replacements(s, k),
                                 brute_window(s, k)[1], (s, k))

    def test_random(self):
        rng = random.Random(69)
        for _ in range(1500):
            s, k = random_text(rng, 18), rng.randint(0, 8)
            self.assertEqual(longest_run_after_replacements(s, k),
                             brute_window(s, k)[1], (s, k))

    def test_large(self):
        self.assertEqual(longest_run_after_replacements("AB" * 100_000, 1000), 2001)


class WindowTests(unittest.TestCase):
    def test_examples_and_ties(self):
        cases = [("BAABAC", 1, (1, 4, "A")), ("BAABAC", 2, (0, 5, "A")),
                 ("", 2, (0, 0, "")), ("BA", 1, (0, 2, "B")),
                 ("ABB", 2, (0, 3, "B")), ("CCABB", 0, (0, 2, "C")),
                 ("PQRST", 2, (0, 3, "P"))]
        for s, k, want in cases:
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_window(s, k), want)

    def test_bad_k(self):
        for k in BAD_COUNTS:
            with self.assertRaises(ValueError):
                longest_run_window("AB", k)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(1500):
            s, k = random_text(rng, 15), rng.randint(0, 6)
            self.assertEqual(longest_run_window(s, k), brute_window(s, k), (s, k))


class LetterTests(unittest.TestCase):
    def test_examples(self):
        cases = [("BAABAC", "B", 2, 4), ("BAABAC", "Z", 2, 2), ("AB", "Z", 9, 2),
                 ("AB", "Z", 0, 0), ("", "A", 1, 0), ("AABA", "A", 0, 2)]
        for s, letter, k, want in cases:
            with self.subTest(s=s, letter=letter, k=k):
                self.assertEqual(longest_run_of_letter(s, letter, k), want)

    def test_bad_input(self):
        for letter in ("", "AB", None, 65):
            with self.assertRaises(ValueError):
                longest_run_of_letter("AB", letter, 1)
        for k in BAD_COUNTS:
            with self.assertRaises(ValueError):
                longest_run_of_letter("AB", "A", k)

    def test_random(self):
        rng = random.Random(2)
        for _ in range(800):
            s, k, letter = random_text(rng, 12), rng.randint(0, 5), rng.choice("ABCDE")
            self.assertEqual(longest_run_of_letter(s, letter, k),
                             brute_costs(s, [1] * len(s), k, [letter]), (s, letter, k))


class MinReplacementTests(unittest.TestCase):
    def test_examples(self):
        cases = [("BAABAC", 5, 2), ("BAABAC", 6, 3), ("BAABAC", 2, 0),
                 ("BAABAC", 1, 0), ("BAABAC", 0, 0), ("", 0, 0)]
        for s, length, want in cases:
            with self.subTest(s=s, length=length):
                self.assertEqual(min_replacements(s, length), want)

    def test_bad_length(self):
        for length in BAD_COUNTS + (3,):
            with self.assertRaises(ValueError):
                min_replacements("AB", length)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(800):
            s = random_text(rng, 14)
            length = rng.randint(0, len(s))
            self.assertEqual(min_replacements(s, length),
                             brute_min_replacements(s, length), (s, length))


class CostTests(unittest.TestCase):
    def test_examples(self):
        cases = [("ABAAC", [1, 5, 1, 1, 2], 3, 4), ("ABAAC", [1, 5, 1, 1, 2], 2, 3),
                 ("ABAAC", [1, 5, 1, 1, 2], 4, 4), ("ABAAC", [1, 5, 1, 1, 2], 5, 5),
                 ("ABC", [0, 0, 0], 0, 3), ("ABC", [9, 9, 9], 8, 1), ("", [], 0, 0)]
        for s, costs, budget, want in cases:
            with self.subTest(s=s, budget=budget):
                self.assertEqual(longest_run_with_costs(s, costs, budget), want)

    def test_every_distinct_letter_is_tried(self):
        for s in ("ABCDEFFFF", "FFFFABCDE", "ABCFFFFDE"):
            self.assertEqual(longest_run_with_costs(s, [1] * 9, 0), 4)

    def test_bad_input(self):
        for costs, budget in [([1], 1), ([1, 1, 1], 1), ([1, -1], 1), ([1, 1.5], 1)]:
            with self.assertRaises(ValueError):
                longest_run_with_costs("AB", costs, budget)
        for budget in BAD_COUNTS:
            with self.assertRaises(ValueError):
                longest_run_with_costs("AB", [1, 1], budget)

    def test_random(self):
        rng = random.Random(4)
        for _ in range(800):
            s = random_text(rng, 10)
            costs = [rng.randint(0, 5) for _ in s]
            budget = rng.randint(0, 12)
            self.assertEqual(longest_run_with_costs(s, costs, budget),
                             brute_costs(s, costs, budget), (s, costs, budget))


class DeletionTests(unittest.TestCase):
    def test_examples(self):
        for s, k, want in [("BAABAC", 1, 3), ("BAABAC", 0, 2), ("ABC", 9, 1), ("", 1, 0)]:
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_after_deletions(s, k), want)

    def test_bad_k(self):
        for k in BAD_COUNTS:
            with self.assertRaises(ValueError):
                longest_run_after_deletions("AB", k)

    def test_random(self):
        rng = random.Random(5)
        for _ in range(400):
            s, k = random_text(rng, 9), rng.randint(0, 4)
            self.assertEqual(longest_run_after_deletions(s, k),
                             brute_deletions(s, k), (s, k))


class StreamTests(unittest.TestCase):
    def test_example(self):
        stream = RunStream(1)
        self.assertEqual([stream.push(c) for c in "BAABAC"], [1, 2, 3, 3, 4, 4])

    def test_bad_input_changes_nothing(self):
        for k in BAD_COUNTS:
            with self.assertRaises(ValueError):
                RunStream(k)
        stream = RunStream(0)
        self.assertEqual(stream.push("A"), 1)
        for char in ("", "AA", None):
            with self.assertRaises(ValueError):
                stream.push(char)
        self.assertEqual(stream.push("A"), 2)

    def test_memory_does_not_grow_with_the_text(self):
        # Measure the memory that stays allocated after a short and a long prefix.
        stream, best, sizes = RunStream(3), 0, []
        tracemalloc.start()
        try:
            for end in (999, 30_000):  # multiples of 3, so the text stays ABCABC...
                for char in islice(cycle("ABC"), end):
                    best = stream.push(char)
                sizes.append(tracemalloc.get_traced_memory()[0])
        finally:
            tracemalloc.stop()
        self.assertEqual(best, longest_run_after_replacements("ABC" * 2000, 3))
        # Storing the 30,000 extra characters would need at least 30,000 bytes.
        self.assertLess(sizes[1] - sizes[0], 15_000)

    def test_random_prefixes(self):
        rng = random.Random(6)
        for _ in range(500):
            s, k = random_text(rng, 14), rng.randint(0, 5)
            stream = RunStream(k)
            for end, char in enumerate(s, 1):
                self.assertEqual(stream.push(char), brute_window(s[:end], k)[1], (s, k))


class ReviewTests(unittest.TestCase):
    def test_all_versions_agree_on_long_strings(self):
        rng = random.Random(7)
        for _ in range(60):
            s = "".join(rng.choice("AAABBC") for _ in range(rng.randint(50, 300)))
            k = rng.randint(0, 40)
            want = longest_run_after_replacements(s, k)
            with self.subTest(s=s, k=k):
                self.assertEqual(longest_run_after_replacements(s[::-1], k), want)
                self.assertEqual(max(longest_run_of_letter(s, c, k) for c in "ABC"), want)
                self.assertEqual(longest_run_with_costs(s, [1] * len(s), k), want)
                # A block of this length needs at most k changes, and one letter more needs more.
                self.assertLessEqual(min_replacements(s, want), k)
                if want < len(s):
                    self.assertGreater(min_replacements(s, want + 1), k)

    def test_the_final_window_is_not_a_valid_block(self):
        # The best block is at the start. The last window has the same length but needs 6 changes,
        # so an answer that is sliced from the final edges is wrong.
        s = "AAAAABC" + "DEFGHIJ"
        self.assertEqual(longest_run_after_replacements(s, 2), 7)
        self.assertEqual(longest_run_window(s, 2), (0, 7, "A"))
        self.assertEqual(min_replacements(s[-7:], 7), 6)
        self.assertEqual(longest_run_after_deletions(s, 2), 5)
        stream = RunStream(2)
        self.assertEqual([stream.push(c) for c in s][-8:], [7] * 8)


if __name__ == "__main__":
    unittest.main()
