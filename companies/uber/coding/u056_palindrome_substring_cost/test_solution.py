import itertools
import random
import unittest

from solution import substring_cost, total_palindrome_cost


def brute_cost(text: str) -> int:
    """Count mismatches between a string and its reverse. Each pair shows twice."""
    return sum(a != b for a, b in zip(text, reversed(text))) // 2


def brute_total(s: str) -> int:
    n = len(s)
    return sum(brute_cost(s[l:r + 1]) for l in range(n) for r in range(l, n))


def search_cost(text: str, alphabet: str) -> int:
    """Fewest replacements, straight from the definition: breadth-first search."""
    seen, layer, steps = {text}, [text], 0
    while True:
        if any(t == t[::-1] for t in layer):
            return steps
        following = []
        for t in layer:
            for i in range(len(t)):
                for c in alphabet:
                    changed = t[:i] + c + t[i + 1:]
                    if changed not in seen:
                        seen.add(changed)
                        following.append(changed)
        layer, steps = following, steps + 1


class TotalCostTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(total_palindrome_cost("abc"), 3)

    def test_our_examples(self):
        for s, want in [("aba", 2), ("abca", 6), ("aaaa", 0), ("z", 0), ("ACGT", 7)]:
            with self.subTest(s=s):
                self.assertEqual(total_palindrome_cost(s), want)

    def test_empty_and_two_letters(self):
        self.assertEqual(total_palindrome_cost(""), 0)
        self.assertEqual(total_palindrome_cost("aa"), 0)
        self.assertEqual(total_palindrome_cost("ab"), 1)

    def test_case_and_non_ascii_are_distinct_characters(self):
        self.assertEqual(total_palindrome_cost("aA"), 1)
        self.assertEqual(total_palindrome_cost("\u00e9e\u00e9"), 2)

    def test_reversal_gives_the_same_total(self):
        self.assertEqual(total_palindrome_cost("aabcb"), total_palindrome_cost("bcbaa"))

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        for _ in range(1500):
            alphabet = rng.choice(["ab", "ACGT", "abcdefghijklmnopqrstuvwxyz"])
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 18)))
            with self.subTest(s=s):
                self.assertEqual(total_palindrome_cost(s), brute_total(s))

    def test_every_short_string(self):
        for size in range(8):
            for letters in itertools.product("abc", repeat=size):
                s = "".join(letters)
                self.assertEqual(total_palindrome_cost(s), brute_total(s), s)

    def test_long_strings_against_center_expansion(self):
        # Blocks, equal ends and a lone odd letter give very uneven positions.
        for s in ("a" * 700 + "b" * 300, "x" + "y" * 998 + "x", "a" * 499 + "b" + "a" * 500,
                  "ab" * 250 + "ba" * 250):
            total = 0
            for center in range(2 * len(s) - 1):
                l, r = center // 2, (center + 1) // 2
                mismatches = 0
                while l >= 0 and r < len(s):
                    mismatches += s[l] != s[r]
                    total += mismatches
                    l, r = l - 1, r + 1
            self.assertEqual(total_palindrome_cost(s), total)

    def test_large_single_letter(self):
        self.assertEqual(total_palindrome_cost("a" * 200_000), 0)

    def test_large_alternating_exceeds_32_bits(self):
        # Even lengths L mismatch at all L // 2 pairs. Odd lengths cost 0.
        n = 200_000
        want = sum((n - size + 1) * (size // 2) for size in range(2, n + 1, 2))
        self.assertGreater(want, 2**32)
        self.assertEqual(total_palindrome_cost("ab" * (n // 2)), want)

    def test_large_all_distinct(self):
        n = 50_000
        want = sum((n - size + 1) * (size // 2) for size in range(2, n + 1))
        self.assertEqual(total_palindrome_cost("".join(map(chr, range(n)))), want)


class SubstringCostTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(substring_cost("abca", 0, 3), 1)
        self.assertEqual(substring_cost("ACGT", 0, 3), 2)
        self.assertEqual(substring_cost("abca", 1, 2), 1)
        self.assertEqual(substring_cost("abca", 3, 3), 0)

    def test_matches_the_definition(self):
        rng = random.Random(57)
        for _ in range(60):
            s = "".join(rng.choice("abc") for _ in range(rng.randint(1, 6)))
            with self.subTest(s=s):
                self.assertEqual(substring_cost(s, 0, len(s) - 1), search_cost(s, "abc"))

    def test_sum_over_all_pairs_is_the_total(self):
        s = "abacabadcc"
        parts = sum(substring_cost(s, l, r) for l in range(len(s)) for r in range(l, len(s)))
        self.assertEqual(parts, total_palindrome_cost(s))

    def test_invalid_indices(self):
        for l, r in [(-1, 1), (2, 1), (0, 3), (3, 3), (-2, -1)]:
            with self.subTest(l=l, r=r), self.assertRaises(ValueError):
                substring_cost("abc", l, r)
        with self.assertRaises(ValueError):
            substring_cost("", 0, 0)


if __name__ == "__main__":
    unittest.main()
