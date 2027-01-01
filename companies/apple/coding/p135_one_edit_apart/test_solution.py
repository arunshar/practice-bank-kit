"""Tests for p135. Run with: practicebank test p135 --target solution"""

import itertools
import random
import unittest

from solution import (
    at_most_one_edit,
    find_single_edit,
    is_one_edit_apart,
    one_edit_apart_streams,
    within_k_edits,
)

EXAMPLES = [
    ("ab", "acb", True),
    ("cab", "ad", False),
    ("1203", "1213", True),
    ("a", "a", False),
    ("", "", False),
    ("", "x", True),
    ("ab", "ba", False),
    ("aab", "ab", True),
]


def distance(s, t):
    """The full edit distance table, used as the reference."""
    row = list(range(len(t) + 1))
    for i, a in enumerate(s, 1):
        last, row[0] = row[0], i
        for j, b in enumerate(t, 1):
            last, row[j] = row[j], min(last + (a != b), row[j] + 1, row[j - 1] + 1)
    return row[-1]


def apply_edit(s, edit):
    operation, index, character = edit
    if operation == "insert":
        return s[:index] + character + s[index:]
    if operation == "delete":
        return s[:index] + s[index + 1:]
    return s[:index] + character + s[index + 1:]


def all_edits(s, letters):
    """Every edit of s, as (operation, index, character) tuples."""
    for i in range(len(s) + 1):
        for c in letters:
            yield ("insert", i, c)
    for i, old in enumerate(s):
        yield ("delete", i, "")
        for c in letters:
            if c != old:
                yield ("replace", i, c)


def short_strings(letters, longest):
    for size in range(longest + 1):
        for letters_used in itertools.product(letters, repeat=size):
            yield "".join(letters_used)


def one_shot(text):
    """A stream that can be read only once."""
    return (c for c in text)


def random_pairs(seed, rounds, longest=10):
    """Pairs that are between 0 and 4 random edits apart, or fully random."""
    rng = random.Random(seed)
    for _ in range(rounds):
        s = "".join(rng.choice("aB1") for _ in range(rng.randint(0, longest)))
        t = s
        for _ in range(rng.randint(0, 4)):
            t = apply_edit(t, rng.choice(list(all_edits(t, "aB1"))))
        if rng.random() < 0.1:
            t = "".join(rng.choice("aB1") for _ in range(rng.randint(0, longest)))
        yield s, t


class ExactlyOneTest(unittest.TestCase):
    """Runs the base function and the stream version on the same cases."""

    def check(self, s, t, expected):
        with self.subTest(s=s[:20], t=t[:20]):
            self.assertIs(is_one_edit_apart(s, t), expected)
            self.assertIs(is_one_edit_apart(t, s), expected)
            self.assertIs(one_edit_apart_streams(one_shot(s), one_shot(t)), expected)
            self.assertIs(one_edit_apart_streams(one_shot(t), one_shot(s)), expected)

    def test_examples(self):
        for s, t, expected in EXAMPLES:
            self.check(s, t, expected)

    def test_edit_at_each_end(self):
        for s, t in [("abc", "xabc"), ("abc", "abcx"), ("abc", "xbc"), ("abc", "abx"),
                     ("a", "b"), ("a", ""), ("a", "A"), ("aaaa", "aaaaa")]:
            self.check(s, t, True)

    def test_two_edits(self):
        for s, t in [("", "ab"), ("abc", "xbx"), ("abc", "xabcx"), ("abcd", "abdx"),
                     ("abc", "axx"), ("abab", "baba"), ("abc", "axcd")]:
            self.check(s, t, False)

    def test_all_pairs_of_short_strings(self):
        texts = list(short_strings("ab", 5))
        for s in texts:
            for t in texts:
                expected = distance(s, t) == 1
                self.assertIs(is_one_edit_apart(s, t), expected, (s, t))
                self.assertIs(one_edit_apart_streams(one_shot(s), one_shot(t)),
                              expected, (s, t))

    def test_random_against_full_table(self):
        for s, t in random_pairs(135, 600):
            self.check(s, t, distance(s, t) == 1)

    def test_longest_allowed_strings(self):
        s = "aB3" * 3333 + "a"
        self.check(s, s, False)
        self.check(s, s[:-1], True)
        self.check(s, s[1:], True)
        self.check(s, "X" + s[1:], True)
        self.check(s, "X" + s[1:-1] + "X", False)
        self.check(s, s[:-2], False)


class AtMostOneTest(unittest.TestCase):
    def test_examples(self):
        for s, t, expected in EXAMPLES:
            with self.subTest(s=s, t=t):
                self.assertIs(at_most_one_edit(s, t), expected or s == t)

    def test_random_against_full_table(self):
        for s, t in random_pairs(136, 400):
            self.assertIs(at_most_one_edit(s, t), distance(s, t) <= 1, (s, t))


class FindEditTest(unittest.TestCase):
    def test_known_edits(self):
        cases = [
            ("ab", "acb", ("insert", 1, "c")),
            ("1203", "1213", ("replace", 2, "1")),
            ("aab", "ab", ("delete", 1, "")),
            ("aa", "aaa", ("insert", 2, "a")),
            ("aaa", "aa", ("delete", 2, "")),
            ("", "x", ("insert", 0, "x")),
            ("x", "", ("delete", 0, "")),
            ("cab", "ad", None),
            ("a", "a", None),
            ("", "", None),
            ("", "ab", None),
            ("abc", "a", None),
        ]
        for s, t, expected in cases:
            with self.subTest(s=s, t=t):
                self.assertEqual(find_single_edit(s, t), expected)

    def test_all_pairs_against_every_possible_edit(self):
        texts = list(short_strings("ab", 4))
        for s in texts:
            results = {}
            for edit in all_edits(s, "ab"):
                t = apply_edit(s, edit)
                if t not in results or edit[1] > results[t][1]:
                    results[t] = edit
            for t in texts:
                self.assertEqual(find_single_edit(s, t), results.get(t), (s, t))


class WithinKTest(unittest.TestCase):
    def test_example(self):
        self.assertIs(within_k_edits("horse", "ros", 2), False)
        self.assertIs(within_k_edits("horse", "ros", 3), True)

    def test_zero_means_equal(self):
        self.assertIs(within_k_edits("", "", 0), True)
        self.assertIs(within_k_edits("ab", "ab", 0), True)
        self.assertIs(within_k_edits("ab", "aB", 0), False)

    def test_random_for_every_useful_k(self):
        for s, t in random_pairs(137, 250, longest=8):
            true_distance = distance(s, t)
            for k in range(max(len(s), len(t)) + 2):
                self.assertIs(within_k_edits(s, t, k), true_distance <= k, (s, t, k))
                self.assertIs(within_k_edits(t, s, k), true_distance <= k, (t, s, k))

    def test_long_strings_and_huge_k(self):
        s = "aB3" * 3333 + "a"
        t = "X" + s[1:5000] + s[5001:] + "X"
        self.assertIs(within_k_edits(s, t, 3), True)
        self.assertIs(within_k_edits(s, t, 2), False)
        self.assertIs(within_k_edits(s, "", 10**18), True)

    def test_bad_k(self):
        for k in (-1, 1.0, "1", None, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                within_k_edits("a", "b", k)


class StreamTest(unittest.TestCase):
    def test_stops_early_when_no_explanation_is_left(self):
        def endless(head, tail):
            yield from head
            while True:
                yield tail

        self.assertIs(
            one_edit_apart_streams(endless("abc", "x"), endless("zzz", "y")), False)

class AdversarialTest(unittest.TestCase):
    def test_edit_inside_runs_of_equal_characters(self):
        # Several indexes give the same string, and only the largest one is right.
        rng = random.Random(1350)
        for _ in range(300):
            s = "".join(c * rng.randint(1, 4) for c in rng.choices("aB1", k=rng.randint(1, 5)))
            t = apply_edit(s, rng.choice(list(all_edits(s, "aB1"))))
            best = max((e for e in all_edits(s, "aB1") if apply_edit(s, e) == t),
                       key=lambda edit: edit[1])
            self.assertEqual(find_single_edit(s, t), best, (s, t))
            self.assertIs(one_edit_apart_streams(one_shot(s), one_shot(t)), True, (s, t))

    def test_short_stream_against_an_endless_one(self):
        # One stream is over, and the answer must still come after a few characters.
        for s in ("", "a", "aaaa"):
            with self.subTest(s=s):
                self.assertIs(one_edit_apart_streams(one_shot(s), itertools.repeat("a")), False)
                self.assertIs(one_edit_apart_streams(itertools.repeat("a"), one_shot(s)), False)


if __name__ == "__main__":
    unittest.main()
