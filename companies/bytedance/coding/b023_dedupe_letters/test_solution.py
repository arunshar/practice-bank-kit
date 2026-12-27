"""Tests for b023. They import only from the module named solution."""

import random
import unittest
from collections import Counter
from itertools import combinations, product

from solution import (
    largest_unique,
    smallest_unique,
    smallest_unique_by_order,
    smallest_unique_positions,
    smallest_with_k_copies,
)


def all_results(s, k=1):
    """Every (string, index tuple) that keeps min(k, count) copies of each."""
    need = Counter({c: min(k, n) for c, n in Counter(s).items() if min(k, n)})
    results = []
    for chosen in combinations(range(len(s)), sum(need.values())):
        text = "".join(s[i] for i in chosen)
        if Counter(text) == need:
            results.append((text, chosen))
    return results


def pick_first_letter_repeatedly(s):
    """A slower independent method: choose the best next character each time."""
    answer = ""
    while s:
        # The next character must sit no later than the earliest last copy.
        limit = min(s.rindex(c) for c in set(s))
        best = min(s[: limit + 1])
        answer += best
        s = s[s.index(best) + 1:].replace(best, "")
    return answer


def pick_copies_repeatedly(s, k):
    """The same idea for up to k copies: take the best character that is still safe."""
    need = Counter({c: min(k, n) for c, n in Counter(s).items() if min(k, n)})
    answer = ""
    while need:
        for char in sorted(need):
            rest = s[s.index(char):]
            left = Counter(rest)
            if all(left[c] >= n for c, n in need.items()):
                break
        answer += char
        s = rest[1:]
        need[char] -= 1
        need = +need  # drop the characters that are finished
    return answer


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(smallest_unique("bcabc"), "abc")
        self.assertEqual(smallest_unique("cbacdcbc"), "acdb")

    def test_bank_examples(self):
        cases = {"cba": "cba", "aaaa": "a", "abacb": "abc", "xzbxab": "xzab", "": ""}
        for s, expected in cases.items():
            with self.subTest(s=s):
                self.assertEqual(smallest_unique(s), expected)

    def test_single_character(self):
        self.assertEqual(smallest_unique("q"), "q")

    def test_last_copy_must_not_be_dropped(self):
        # c has no later copy in the first two strings, so b cannot pass it.
        self.assertEqual(smallest_unique("bcb"), "bc")
        self.assertEqual(smallest_unique("cb"), "cb")
        self.assertEqual(smallest_unique("cbc"), "bc")

    def test_dropped_character_can_return(self):
        self.assertEqual(smallest_unique("cbcac"), "bac")
        self.assertEqual(smallest_unique("cacb"), "acb")

    def test_other_alphabets(self):
        self.assertEqual(smallest_unique("aBaB"), "Ba")  # B has the smaller code
        self.assertEqual(smallest_unique("2 1 2"), " 12")
        self.assertEqual(smallest_unique("\u00e9a\u00e9"), "a\u00e9")
        self.assertEqual(smallest_unique("\U0001f600z\U0001f600"), "z\U0001f600")

    def test_digits_from_other_scripts(self):
        # ASCII 1 has a smaller code point than the Arabic-Indic digit one.
        self.assertEqual(smallest_unique("\u06611\u06611"), "1\u0661")
        self.assertEqual(smallest_unique("\u06611"), "\u06611")

    def test_every_short_string(self):
        for length in range(8):
            for letters in product("abc", repeat=length):
                s = "".join(letters)
                self.assertEqual(smallest_unique(s), min(all_results(s))[0], s)

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(1500):
            s = "".join(rng.choices("abcdef"[: rng.randint(1, 6)], k=rng.randint(0, 11)))
            self.assertEqual(smallest_unique(s), min(all_results(s))[0], s)

    def test_random_longer_against_second_method(self):
        rng = random.Random(230)
        alphabet = "abcdefghijklmnopqrstuvwxyzABC019"
        for _ in range(400):
            s = "".join(rng.choices(alphabet, k=rng.randint(0, 150)))
            self.assertEqual(smallest_unique(s), pick_first_letter_repeatedly(s), s)

    def test_large_inputs(self):
        self.assertEqual(smallest_unique("ba" * 50_000), "ab")
        many = "".join(chr(0x4E00 + i) for i in range(20_000))
        # A falling run and then a rising run: everything is pushed and dropped.
        self.assertEqual(smallest_unique(many[::-1] + many), many)
        self.assertEqual(smallest_unique(many[::-1]), many[::-1])


class LargestTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_unique("bcabc"), "cab")
        self.assertEqual(largest_unique("abab"), "ba")
        self.assertEqual(largest_unique("abc"), "abc")
        self.assertEqual(largest_unique(""), "")

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(800):
            s = "".join(rng.choices("abcde", k=rng.randint(0, 10)))
            self.assertEqual(largest_unique(s), max(all_results(s))[0], s)


class CustomOrderTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_unique_by_order("bcabc", "cba"), "cab")
        self.assertEqual(smallest_unique_by_order("bcabc", "zabcy"), "abc")
        self.assertEqual(smallest_unique_by_order("", ""), "")

    def test_bad_order(self):
        with self.assertRaises(ValueError):
            smallest_unique_by_order("ab", "aba")
        with self.assertRaises(ValueError):
            smallest_unique_by_order("abc", "ab")

    def test_random_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(800):
            order = "".join(rng.sample("abcde", 5))
            s = "".join(rng.choices("abcde", k=rng.randint(0, 10)))
            expected = min(
                (text for text, _ in all_results(s)),
                key=lambda text: [order.index(c) for c in text],
            )
            self.assertEqual(smallest_unique_by_order(s, order), expected, (s, order))


class PositionTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_unique_positions("bcabc"), [2, 3, 4])
        self.assertEqual(smallest_unique_positions("cbacdcbc"), [2, 3, 4, 6])
        self.assertEqual(smallest_unique_positions(""), [])

    def test_tie_takes_the_earliest_positions(self):
        self.assertEqual(smallest_unique_positions("aaaa"), [0])
        self.assertEqual(smallest_unique_positions("abab"), [0, 1])

    def test_every_short_string(self):
        for length in range(7):
            for letters in product("abcd", repeat=length):
                s = "".join(letters)
                # min compares the text first and then the index tuple.
                self.assertEqual(
                    smallest_unique_positions(s), list(min(all_results(s))[1]), s
                )


class CopiesTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_with_k_copies("cbacdcbc", 1), "acdb")
        self.assertEqual(smallest_with_k_copies("bcbab", 2), "bcab")
        self.assertEqual(smallest_with_k_copies("bbaab", 2), "baab")
        self.assertEqual(smallest_with_k_copies("aaaa", 3), "aaa")

    def test_limits_of_k(self):
        self.assertEqual(smallest_with_k_copies("banana", 0), "")
        self.assertEqual(smallest_with_k_copies("banana", 3), "banana")
        self.assertEqual(smallest_with_k_copies("banana", 99), "banana")
        self.assertEqual(smallest_with_k_copies("", 2), "")
        with self.assertRaises(ValueError):
            smallest_with_k_copies("a", -1)

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(2000):
            s = "".join(rng.choices("abcd"[: rng.randint(1, 4)], k=rng.randint(0, 10)))
            k = rng.randint(0, 4)
            self.assertEqual(
                smallest_with_k_copies(s, k), min(all_results(s, k))[0], (s, k)
            )

    def test_random_longer_against_second_method(self):
        rng = random.Random(27)
        for _ in range(300):
            s = "".join(rng.choices("abcdefgh019", k=rng.randint(0, 70)))
            k = rng.randint(0, 6)
            self.assertEqual(
                smallest_with_k_copies(s, k), pick_copies_repeatedly(s, k), (s, k)
            )

    def test_large_input(self):
        self.assertEqual(smallest_with_k_copies("ba" * 50_000, 3), "aaabbb")


if __name__ == "__main__":
    unittest.main()
