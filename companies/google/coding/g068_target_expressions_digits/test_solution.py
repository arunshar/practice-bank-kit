"""Tests for g068. Run with: practicebank test g068 --target solution"""

from __future__ import annotations

import random
import unittest
from itertools import combinations, product
from typing import List, Set, Tuple

from solution import (
    can_reach,
    count_target_expressions,
    reachable_values,
    target_expressions,
    target_expressions_with_skips,
    three_digit_expressions,
)


# ---------------------------------------------------------------------------
# Independent brute force. It enumerates every full binary tree with every
# operator labeling, then canonicalizes by flattening associative chains into
# n-ary nodes and printing with minimal parentheses. This shares no code with
# the interval DP in solution.py.
# ---------------------------------------------------------------------------

def _trees(ds: Tuple[int, ...], allow_concat: bool = False):
    """Yield trees: ("n", value) or (op, left, right)."""
    if len(ds) == 1 or (allow_concat and ds[0] != 0):
        if len(ds) == 1:
            yield ("n", ds[0])
        else:
            yield ("n", int("".join(map(str, ds))))
    for m in range(1, len(ds)):
        for left in _trees(ds[:m], allow_concat):
            for right in _trees(ds[m:], allow_concat):
                yield ("+", left, right)
                yield ("*", left, right)


def _flatten(t):
    """Turn a binary tree into an n-ary tree with merged same-operator chains."""
    if t[0] == "n":
        return t
    op = t[0]
    kids: List = []
    for child in (t[1], t[2]):
        fc = _flatten(child)
        if fc[0] == op:
            kids.extend(fc[1])
        else:
            kids.append(fc)
    return (op, kids)


def _render(t) -> str:
    if t[0] == "n":
        return str(t[1])
    if t[0] == "+":
        return " + ".join(_render(k) for k in t[1])
    return " * ".join(f"({_render(k)})" if k[0] == "+" else _render(k) for k in t[1])


def _value(t) -> int:
    if t[0] == "n":
        return t[1]
    a, b = _value(t[1]), _value(t[2])
    return a + b if t[0] == "+" else a * b


def brute(ds, target, allow_concat=False) -> List[str]:
    ds = tuple(ds)
    if not ds:
        return []
    return sorted({_render(_flatten(t)) for t in _trees(ds, allow_concat) if _value(t) == target})


def brute_values(ds) -> Set[int]:
    ds = tuple(ds)
    return {_value(t) for t in _trees(ds)} if ds else set()


class TestExamples(unittest.TestCase):
    def test_reported_example(self):
        # Digits [2, 3, 4] with target 14 give exactly these two expressions.
        self.assertEqual(target_expressions([2, 3, 4], 14), ["2 * (3 + 4)", "2 + 3 * 4"])

    def test_three_digit_direct_version(self):
        self.assertEqual(three_digit_expressions(2, 3, 4, 14), ["2 * (3 + 4)", "2 + 3 * 4"])

    def test_three_digit_matches_general(self):
        for a, b, c in product(range(10), repeat=3):
            for t in {a + b + c, a * b * c, a + b * c, (a + b) * c, a * (b + c), 7}:
                self.assertEqual(three_digit_expressions(a, b, c, t), target_expressions([a, b, c], t))

    def test_every_output_evaluates_to_target(self):
        for ds, t in [([2, 3, 4], 14), ([1, 2, 3, 4], 10), ([3, 1, 4, 1, 5], 20)]:
            for e in target_expressions(ds, t):
                self.assertEqual(eval(e), t)  # strings are digits, +, *, ( ) only


class TestEdges(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(target_expressions([], 0), [])
        self.assertEqual(count_target_expressions([], 0), 0)
        self.assertFalse(can_reach([], 0))

    def test_single_digit(self):
        self.assertEqual(target_expressions([7], 7), ["7"])
        self.assertEqual(target_expressions([7], 8), [])
        self.assertEqual(count_target_expressions([7], 7), 1)

    def test_unreachable(self):
        self.assertEqual(target_expressions([1, 1], 5), [])
        self.assertFalse(can_reach([1, 1], 5))

    def test_associativity_dedup(self):
        # (1 + 2) + 3 and 1 + (2 + 3) are one expression.
        self.assertEqual(target_expressions([1, 2, 3], 6), ["1 * 2 * 3", "1 + 2 + 3"])

    def test_ties_with_ones_and_zeros(self):
        # Many shapes share a value. 1s and 0s make ties very common.
        self.assertEqual(target_expressions([1, 1, 1], 1), ["1 * 1 * 1"])
        self.assertEqual(target_expressions([0, 0], 0), ["0 * 0", "0 + 0"])
        self.assertEqual(target_expressions([2, 2], 4), ["2 * 2", "2 + 2"])

    def test_large_value(self):
        # Nine 9s multiplied together is 9**9 = 387420489.
        self.assertEqual(target_expressions([9] * 9, 9 ** 9), [" * ".join(["9"] * 9)])
        self.assertTrue(can_reach([9] * 9, 9 ** 9))

    def test_bad_digit(self):
        with self.assertRaises(ValueError):
            target_expressions([12, 3], 15)


class TestVariants(unittest.TestCase):
    def test_concat(self):
        got = target_expressions([1, 2, 3], 15, allow_concat=True)
        self.assertEqual(got, ["12 + 3"])
        self.assertEqual(target_expressions([1, 0, 5], 105, allow_concat=True), ["105"])
        # Leading zero is never an operand: "05" is not allowed.
        self.assertNotIn("1 * 05", target_expressions([1, 0, 5], 5, allow_concat=True))

    def test_skips(self):
        got = target_expressions_with_skips([2, 3, 4], 6)
        self.assertEqual(got, ["2 * 3", "2 + 4"])

    def test_reachable_values_small(self):
        self.assertEqual(reachable_values([2, 3]), {5, 6})


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(68)
        for _ in range(150):
            n = rng.randint(1, 6)
            ds = [rng.randint(0, 9) for _ in range(n)]
            vals = sorted(brute_values(ds))
            t = rng.choice(vals) if rng.random() < 0.85 else rng.randint(0, 50)
            expected = brute(ds, t)
            self.assertEqual(target_expressions(ds, t), expected, (ds, t))
            self.assertEqual(count_target_expressions(ds, t), len(expected), (ds, t))
            self.assertEqual(can_reach(ds, t), bool(expected), (ds, t))
            self.assertEqual(reachable_values(ds), set(vals), ds)

    def test_concat_against_brute_force(self):
        rng = random.Random(1068)
        for _ in range(60):
            n = rng.randint(1, 5)
            ds = [rng.randint(0, 9) for _ in range(n)]
            t = rng.randint(0, 200)
            self.assertEqual(target_expressions(ds, t, allow_concat=True), brute(ds, t, True), (ds, t))

    def test_skips_against_brute_force(self):
        rng = random.Random(2068)
        for _ in range(30):
            n = rng.randint(1, 5)
            ds = [rng.randint(0, 9) for _ in range(n)]
            t = rng.randint(0, 40)
            exp: Set[str] = set()
            for k in range(1, n + 1):
                for idx in combinations(range(n), k):
                    exp.update(brute([ds[i] for i in idx], t))
            self.assertEqual(target_expressions_with_skips(ds, t), sorted(exp), (ds, t))


class TestAdversarial(unittest.TestCase):
    """Added in adversarial review."""

    def test_zeros_tie_bucket_matches_brute(self):
        ds = [0, 0, 0, 0, 0]
        self.assertEqual(target_expressions(ds, 0), brute(ds, 0))
        self.assertEqual(count_target_expressions(ds, 0), len(brute(ds, 0)))

    def test_mixed_precedence_strings_have_no_redundant_parens(self):
        out = target_expressions([1, 2, 3, 4], 21)
        self.assertIn("(1 + 2) * (3 + 4)", out)
        for e in out:
            self.assertNotIn("(1 * 2)", e)
            self.assertEqual(eval(e), 21)

    def test_seven_digits_against_brute(self):
        ds = [3, 1, 2, 2, 1, 3, 2]
        for t in (12, 36, 0, 100):
            got = target_expressions(ds, t)
            self.assertEqual(got, brute(ds, t), t)
            self.assertEqual(count_target_expressions(ds, t), len(got))

    def test_documented_one_to_nine_counts(self):
        self.assertEqual(len(reachable_values(range(1, 10))), 8907)


if __name__ == "__main__":
    unittest.main()
