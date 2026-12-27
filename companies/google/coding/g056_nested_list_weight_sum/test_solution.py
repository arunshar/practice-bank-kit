"""Tests for g056: Nested List Weight Sum and the string-parsing follow-up."""

import random
import sys
import unittest

from solution import (
    depth_sum_bfs,
    depth_sum_dfs,
    depth_sum_from_string,
    depth_sum_iterative,
    inverse_depth_sum,
    parse_nested,
)

LIST_SOLVERS = (depth_sum_dfs, depth_sum_iterative, depth_sum_bfs)


def brute_depth_sum(nested, depth=1):
    """Reference: plain recursion, written independently of solution.py."""
    return sum(
        brute_depth_sum(x, depth + 1) if isinstance(x, list) else x * depth
        for x in nested
    )


def brute_max_int_depth(nested, depth=1):
    best = 0
    for x in nested:
        if isinstance(x, list):
            best = max(best, brute_max_int_depth(x, depth + 1))
        else:
            best = max(best, depth)
    return best


def brute_inverse(nested):
    m = brute_max_int_depth(nested)

    def walk(items, depth):
        return sum(
            walk(x, depth + 1) if isinstance(x, list) else x * (m - depth + 1)
            for x in items
        )

    return walk(nested, 1)


def to_string(nested, rng=None):
    """Serialize with optional random spaces after commas."""
    parts = []
    for x in nested:
        parts.append(to_string(x, rng) if isinstance(x, list) else str(x))
    sep = ","
    if rng is not None and rng.random() < 0.5:
        sep = ", "
    return "[" + sep.join(parts) + "]"


def random_nested(rng, depth=1, max_depth=6):
    out = []
    for _ in range(rng.randint(0, 4)):
        if depth < max_depth and rng.random() < 0.35:
            out.append(random_nested(rng, depth + 1, max_depth))
        else:
            out.append(rng.randint(-1000, 1000))
    return out


class TestRecordExamples(unittest.TestCase):
    def test_main_example_lists(self):
        data = [3, 8, [2, 14], [2, [91]]]
        for f in LIST_SOLVERS:
            self.assertEqual(f(data), 320, f.__name__)

    def test_main_example_string(self):
        self.assertEqual(depth_sum_from_string("[3, 8, [2, 14], [2, [91]]]"), 320)

    def test_hand_trace(self):
        # 2*1 + 91*2 = 184. The 91 is flushed at the first ']' before depth drops.
        self.assertEqual(depth_sum_from_string("[2, [91]]"), 184)
        for f in LIST_SOLVERS:
            self.assertEqual(f([2, [91]]), 184)


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        for f in LIST_SOLVERS:
            self.assertEqual(f([]), 0)
        self.assertEqual(depth_sum_from_string("[]"), 0)
        self.assertEqual(depth_sum_from_string("[[],[[]]]"), 0)

    def test_single(self):
        for f in LIST_SOLVERS:
            self.assertEqual(f([7]), 7)
            self.assertEqual(f([[[7]]]), 21)
        self.assertEqual(depth_sum_from_string("[7]"), 7)

    def test_last_number_flush(self):
        # Number right before ']' at the very end of the input.
        self.assertEqual(depth_sum_from_string("[1,2,345]"), 348)
        self.assertEqual(depth_sum_from_string("[[10]]"), 20)

    def test_negatives_and_zero(self):
        self.assertEqual(depth_sum_from_string("[-3,[0,-4]]"), -3 - 8)
        for f in LIST_SOLVERS:
            self.assertEqual(f([-3, [0, -4]]), -11)

    def test_ties_equal_values_different_depths(self):
        for f in LIST_SOLVERS:
            self.assertEqual(f([5, [5], [[5]]]), 5 + 10 + 15)

    def test_large_values(self):
        big = 10**18
        self.assertEqual(depth_sum_from_string(f"[{big},[{big}]]"), 3 * big)
        for f in LIST_SOLVERS:
            self.assertEqual(f([big, [big]]), 3 * big)

    def test_whitespace(self):
        self.assertEqual(depth_sum_from_string("  [ 1 , [ 2 ] ]  "), 5)

    def test_deep_nesting_iterative_and_bfs(self):
        depth = sys.getrecursionlimit() + 500
        nested = [1]
        for _ in range(depth - 1):
            nested = [nested]
        expected = depth  # the single 1 sits at depth `depth`
        self.assertEqual(depth_sum_iterative(nested), expected)
        self.assertEqual(depth_sum_bfs(nested), expected)
        text = "[" * depth + "1" + "]" * depth
        self.assertEqual(depth_sum_from_string(text), expected)
        with self.assertRaises(RecursionError):
            depth_sum_dfs(nested)

    def test_malformed_strings(self):
        bad = ["", "5", "[1,2", "[1]]", "[1 2]", "[-]", "[1-2]", "[a]",
               "[1][2]", "1,[2]", "[1[2]]", "[-,1]"]
        for s in bad:
            with self.assertRaises(ValueError, msg=s):
                depth_sum_from_string(s)


class TestParserAndInverse(unittest.TestCase):
    def test_parse_roundtrip(self):
        data = [3, 8, [2, 14], [2, [91]], [], [-5]]
        self.assertEqual(parse_nested(to_string(data)), data)

    def test_inverse_example(self):
        # max int depth 3: 3,8 weight 3; 2,14,2 weight 2; 91 weight 1.
        data = [3, 8, [2, 14], [2, [91]]]
        self.assertEqual(inverse_depth_sum(data), 33 + 36 + 91)

    def test_inverse_ignores_trailing_empty_lists(self):
        self.assertEqual(inverse_depth_sum([1, [[[]]]]), 1)
        self.assertEqual(inverse_depth_sum([]), 0)


class TestRandomized(unittest.TestCase):
    def test_against_brute(self):
        rng = random.Random(56)
        for _ in range(1500):
            data = random_nested(rng)
            want = brute_depth_sum(data)
            for f in LIST_SOLVERS:
                self.assertEqual(f(data), want)
            text = to_string(data, rng)
            self.assertEqual(depth_sum_from_string(text), want, text)
            self.assertEqual(parse_nested(text), data)
            self.assertEqual(inverse_depth_sum(data), brute_inverse(data))


class TestAdversarialReview(unittest.TestCase):
    def test_comma_and_bracket_grammar_errors(self):
        bad = ["[1,,2]", "[1,]", "[,]", "[,1]", "[[1][2]]", "[[]1]", "[1]2",
               "[1],", "[]]", "[1 ,2 3]", "[- 1]", "[--1]", "[1,-]", "]["]
        for s in bad:
            with self.assertRaises(ValueError, msg=s):
                depth_sum_from_string(s)

    def test_valid_edge_strings(self):
        self.assertEqual(depth_sum_from_string("[[],[]]"), 0)
        self.assertEqual(depth_sum_from_string("[0]"), 0)
        self.assertEqual(depth_sum_from_string("[-0,[-7]]"), -14)
        self.assertEqual(depth_sum_from_string("[ -12 , [ 3 ] ]"), -12 + 6)
        self.assertEqual(depth_sum_from_string("[[[[]]],5]"), 5)

    def test_wide_flat_list(self):
        n = 200_000
        data = list(range(n))
        want = n * (n - 1) // 2
        for f in LIST_SOLVERS:
            self.assertEqual(f(data), want)
        self.assertEqual(depth_sum_from_string(to_string(data)), want)


if __name__ == "__main__":
    unittest.main()
