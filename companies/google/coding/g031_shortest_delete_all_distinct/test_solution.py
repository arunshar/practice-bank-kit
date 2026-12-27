import random
import unittest
from collections import Counter

from solution import (
    min_deletions_any_positions,
    shortest_deletion_length,
    shortest_deletion_length_k,
    shortest_deletion_span,
    shortest_deletion_span_k,
)


def brute_span(seq, k=1):
    """Try every block [i, j) in order of length, then start. O(n^3)."""
    n = len(seq)
    for length in range(n + 1):
        for i in range(n - length + 1):
            j = i + length
            rest = list(seq[:i]) + list(seq[j:])
            if all(v <= k for v in Counter(rest).values()):
                return i, j
    raise AssertionError("unreachable")


class TestExamples(unittest.TestCase):
    CASES = [
        ("abcabc", 3, (0, 3)),
        ("abcd", 0, (0, 0)),
        ("aabb", 2, (1, 3)),
        ("abca", 1, (0, 1)),
        ("aaaa", 3, (0, 3)),
        ("", 0, (0, 0)),
        ("abcdeaxyz", 1, (0, 1)),
    ]

    def test_examples(self):
        for s, length, span in self.CASES:
            with self.subTest(s=s):
                self.assertEqual(shortest_deletion_length(s), length)
                self.assertEqual(shortest_deletion_span(s), span)


class TestEdges(unittest.TestCase):
    def test_single(self):
        self.assertEqual(shortest_deletion_span("z"), (0, 0))

    def test_two_same(self):
        self.assertEqual(shortest_deletion_span("zz"), (0, 1))

    def test_case_sensitive(self):
        self.assertEqual(shortest_deletion_length("aA"), 0)

    def test_tie_prefers_smallest_start(self):
        # "abab": blocks [0,2), [1,3), [2,4) all have length 2.
        self.assertEqual(shortest_deletion_span("abab"), (0, 2))

    def test_middle_block(self):
        # One "x" may stay, so deleting two of the three middle "x" is enough.
        self.assertEqual(shortest_deletion_span("abxxxcd"), (2, 4))

    def test_large_integer_values(self):
        big = 10**18
        arr = [big, -big, 7, big, 3]
        self.assertEqual(shortest_deletion_span(arr), brute_span(arr))
        self.assertEqual(shortest_deletion_length(arr), 1)

    def test_k_variant(self):
        self.assertEqual(shortest_deletion_length_k("aaaa", 2), 2)
        self.assertEqual(shortest_deletion_length_k("aabbaabb", 2), 4)
        self.assertEqual(shortest_deletion_length_k("abc", 5), 0)
        with self.assertRaises(ValueError):
            shortest_deletion_span_k("abc", 0)

    def test_subsequence_followup(self):
        self.assertEqual(min_deletions_any_positions("abcabc"), 3)
        self.assertEqual(min_deletions_any_positions("abxyab"), 2)
        self.assertEqual(min_deletions_any_positions(""), 0)

    def test_long_input_is_linear(self):
        s = "abcdefghij" * 20000
        self.assertEqual(shortest_deletion_length(s), len(s) - 10)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(1500):
            n = rng.randint(0, 12)
            alphabet = "abcde"[: rng.randint(1, 5)]
            s = "".join(rng.choice(alphabet) for _ in range(n))
            k = rng.randint(1, 3)
            with self.subTest(s=s, k=k):
                self.assertEqual(shortest_deletion_span(s), brute_span(s, 1))
                self.assertEqual(shortest_deletion_span_k(s, k), brute_span(s, k))

    def test_integer_arrays(self):
        rng = random.Random(7)
        for _ in range(500):
            arr = [rng.choice([-(10**12), 0, 5, 10**12]) for _ in range(rng.randint(0, 10))]
            with self.subTest(arr=arr):
                self.assertEqual(shortest_deletion_span(arr), brute_span(arr))


class TestAdversarial(unittest.TestCase):
    def test_large_all_distinct_integers(self):
        arr = list(range(-100000, 100000))
        self.assertEqual(shortest_deletion_span(arr), (0, 0))

    def test_large_all_same(self):
        s = "q" * 200000
        self.assertEqual(shortest_deletion_span(s), (0, len(s) - 1))

    def test_kept_prefix_and_suffix_both_nonempty(self):
        # The best block keeps "ab" on the left and "cd" on the right.
        s = "abzzzzzzcd"
        self.assertEqual(shortest_deletion_span(s), (2, 7))
        self.assertEqual(shortest_deletion_span(s), brute_span(s))

    def test_longer_random_strings_against_brute(self):
        rng = random.Random(3131)
        for _ in range(150):
            n = rng.randint(13, 30)
            alphabet = "abcdefghij"[: rng.randint(3, 10)]
            s = "".join(rng.choice(alphabet) for _ in range(n))
            k = rng.randint(1, 4)
            with self.subTest(s=s, k=k):
                self.assertEqual(shortest_deletion_span_k(s, k), brute_span(s, k))


if __name__ == "__main__":
    unittest.main()
