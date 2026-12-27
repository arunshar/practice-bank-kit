"""Tests for g047: Longest Duplicate Substring."""

import random
import unittest

from solution import (
    lcp_array,
    longest_dup_length,
    longest_dup_substring,
    longest_dup_suffix_array,
    longest_non_overlapping_dup,
    longest_substring_at_least_k,
    suffix_array,
)


def count_overlapping(s: str, t: str) -> int:
    """Count occurrences of t in s, allowing overlap."""
    return sum(1 for i in range(len(s) - len(t) + 1) if s[i : i + len(t)] == t)


def brute_best_len(s: str, k: int = 2, non_overlap: bool = False) -> int:
    """Brute force: try every substring and keep the longest that qualifies."""
    best = 0
    n = len(s)
    for i in range(n):
        for j in range(i + 1, n + 1):
            t = s[i:j]
            L = len(t)
            if L <= best:
                continue
            starts = [p for p in range(n - L + 1) if s[p : p + L] == t]
            if non_overlap:
                ok = len(starts) >= 2 and starts[-1] - starts[0] >= L
            else:
                ok = len(starts) >= k
            if ok:
                best = L
    return best


class TestExamples(unittest.TestCase):
    def test_banana(self):
        self.assertEqual(longest_dup_substring("banana"), "ana")
        self.assertEqual(longest_dup_suffix_array("banana"), "ana")

    def test_abcd(self):
        self.assertEqual(longest_dup_substring("abcd"), "")
        self.assertEqual(longest_dup_suffix_array("abcd"), "")


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(longest_dup_substring(""), "")
        self.assertEqual(longest_dup_suffix_array(""), "")
        self.assertEqual(longest_dup_length(""), 0)

    def test_single(self):
        self.assertEqual(longest_dup_substring("z"), "")
        self.assertEqual(longest_dup_suffix_array("z"), "")

    def test_two_equal(self):
        self.assertEqual(longest_dup_substring("aa"), "a")

    def test_all_same_overlap(self):
        # Overlap is allowed, so "aaaa" occurs at 0 and 1.
        self.assertEqual(longest_dup_substring("aaaaa"), "aaaa")
        self.assertEqual(longest_dup_suffix_array("aaaaa"), "aaaa")

    def test_ties(self):
        # "ab" and "cd" both repeat with length 2. Either is a correct answer.
        s = "abxcdyabzcd"
        got = longest_dup_substring(s)
        self.assertEqual(len(got), 2)
        self.assertGreaterEqual(count_overlapping(s, got), 2)

    def test_large_unicode_values(self):
        s = "\U0001F600中\U0001F600中!"
        self.assertEqual(longest_dup_substring(s), "\U0001F600中")

    def test_long_input_runs_fast(self):
        rng = random.Random(7)
        core = "".join(rng.choice("ab") for _ in range(2000))
        s = core + "qqq" + core[500:1500]
        got = longest_dup_substring(s)
        self.assertGreaterEqual(len(got), 1000)
        self.assertGreaterEqual(count_overlapping(s, got), 2)
        self.assertEqual(len(got), len(longest_dup_suffix_array(s)))

    def test_length_variant(self):
        self.assertEqual(longest_dup_length("banana"), 3)


class TestVariants(unittest.TestCase):
    def test_at_least_k(self):
        self.assertEqual(longest_substring_at_least_k("banana", 3), "a")
        self.assertEqual(longest_substring_at_least_k("banana", 2), "ana")
        self.assertEqual(longest_substring_at_least_k("aaaa", 3), "aa")
        self.assertEqual(longest_substring_at_least_k("abc", 1), "abc")
        self.assertEqual(longest_substring_at_least_k("abc", 5), "")

    def test_non_overlapping(self):
        # "ana" overlaps in "banana", so the best disjoint pair is "an" or "na".
        self.assertEqual(len(longest_non_overlapping_dup("banana")), 2)
        self.assertEqual(longest_non_overlapping_dup("aaaaa"), "aa")
        self.assertEqual(longest_non_overlapping_dup("abcd"), "")

    def test_suffix_array_and_lcp(self):
        s = "banana"
        sa = suffix_array(s)
        self.assertEqual(sa, [5, 3, 1, 0, 4, 2])
        self.assertEqual(lcp_array(s, sa), [0, 1, 3, 0, 0, 2])


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(300):
            n = rng.randint(0, 14)
            alpha = rng.choice(["ab", "abc", "abcd"])
            s = "".join(rng.choice(alpha) for _ in range(n))

            got = longest_dup_substring(s)
            self.assertEqual(len(got), brute_best_len(s), s)
            if got:
                self.assertGreaterEqual(count_overlapping(s, got), 2)
            self.assertEqual(len(longest_dup_suffix_array(s)), len(got), s)

            k = rng.randint(2, 4)
            gk = longest_substring_at_least_k(s, k)
            self.assertEqual(len(gk), brute_best_len(s, k=k), (s, k))
            if gk:
                self.assertGreaterEqual(count_overlapping(s, gk), k)

            gn = longest_non_overlapping_dup(s)
            self.assertEqual(len(gn), brute_best_len(s, non_overlap=True), s)
            if gn:
                starts = [i for i in range(len(s)) if s.startswith(gn, i)]
                self.assertGreaterEqual(starts[-1] - starts[0], len(gn))


class TestAdversarialReview(unittest.TestCase):
    def test_forced_collisions_stay_correct(self):
        import solution
        old = solution._MOD
        solution._MOD = 7  # tiny modulus: almost every window collides
        try:
            rng = random.Random(1044)
            for _ in range(200):
                n = rng.randint(0, 12)
                t = "".join(rng.choice("abc") for _ in range(n))
                got = longest_dup_substring(t)
                self.assertEqual(len(got), brute_best_len(t), t)
                if got:
                    self.assertGreaterEqual(count_overlapping(t, got), 2)
                self.assertEqual(len(longest_non_overlapping_dup(t)),
                                 brute_best_len(t, non_overlap=True), t)
                self.assertEqual(len(longest_substring_at_least_k(t, 3)),
                                 brute_best_len(t, k=3), t)
        finally:
            solution._MOD = old

    def test_worst_case_unary_and_periodic_inputs(self):
        n = 30000
        self.assertEqual(len(longest_dup_substring("a" * n)), n - 1)
        per = "ab" * (n // 2)
        self.assertEqual(len(longest_dup_substring(per)), n - 2)
        self.assertEqual(len(longest_dup_suffix_array("ab" * 500)), 998)

    def test_unique_tail_extends_answer(self):
        self.assertEqual(longest_dup_substring("abcXabcY"), "abc")
        self.assertEqual(longest_non_overlapping_dup("aaaa"), "aa")
        self.assertEqual(longest_non_overlapping_dup("aaa"), "a")


if __name__ == "__main__":
    unittest.main()
