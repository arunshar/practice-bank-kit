"""Exhaustive operand cuts, operator choices and bracketings, printed with ast.unparse after merging same-operator chains."""
from __future__ import annotations

import ast
import random
import unittest
from itertools import combinations, product

SEED = 20261211

_TABLES: dict = {}


def _operand_lists(ds, allow_concat):
    """Yield every way to read the digits as an ordered list of operands."""
    n = len(ds)
    cut_choices = product((True, False), repeat=n - 1) if allow_concat else [(True,) * (n - 1)]
    for cuts in cut_choices:
        runs, start = [], 0
        for i in range(1, n + 1):
            if i == n or cuts[i - 1]:
                runs.append(ds[start:i])
                start = i
        # A run of two or more digits may not start with 0.
        if all(len(run) == 1 or run[0] != 0 for run in runs):
            yield [int("".join(map(str, run))) for run in runs]


def _bracketings(operands, ops, lo, hi):
    """Yield every binary tree over operands[lo..hi] with the operators fixed in place."""
    if lo == hi:
        yield ("n", operands[lo])
        return
    for m in range(lo, hi):
        for left in _bracketings(operands, ops, lo, m):
            for right in _bracketings(operands, ops, m + 1, hi):
                yield (ops[m], left, right)


def _value(tree):
    if tree[0] == "n":
        return tree[1]
    a, b = _value(tree[1]), _value(tree[2])
    return a + b if tree[0] == "+" else a * b


def _chain(tree, op):
    """List the operands of the maximal run of `op` nodes at the top of the tree."""
    if tree[0] != op:
        return [tree]
    return _chain(tree[1], op) + _chain(tree[2], op)


def _to_ast(tree):
    """Build a left-leaning ast for the tree so ast.unparse prints minimal parentheses."""
    if tree[0] == "n":
        return ast.Constant(tree[1])
    parts = [_to_ast(p) for p in _chain(tree, tree[0])]
    node = parts[0]
    for part in parts[1:]:
        node = ast.BinOp(node, ast.Add() if tree[0] == "+" else ast.Mult(), part)
    return node


def _table(ds, allow_concat=False):
    """Map every reachable value to the set of distinct printed expressions."""
    key = (tuple(ds), allow_concat)
    if key not in _TABLES:
        table: dict = {}
        if ds:
            for operands in _operand_lists(tuple(ds), allow_concat):
                for ops in product("+*", repeat=len(operands) - 1):
                    for tree in _bracketings(operands, ops, 0, len(operands) - 1):
                        table.setdefault(_value(tree), set()).add(ast.unparse(_to_ast(tree)))
        _TABLES[key] = table
    return _TABLES[key]


def oracle_expressions(ds, target, allow_concat=False):
    return sorted(_table(ds, allow_concat).get(target, ()))


def oracle_values(ds):
    return set(_table(ds))


def oracle_skips(ds, target):
    found = set()
    for k in range(1, len(ds) + 1):
        for idx in combinations(range(len(ds)), k):
            found.update(oracle_expressions(tuple(ds[i] for i in idx), target))
    return sorted(found)


class TargetExpressionsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(label, got, expected, case):
            nonlocal checked
            checked += 1
            if got != expected:
                self.fail(f"{label} seed {SEED} {case!r}: got {got!r}, expected {expected!r}")

        def check_base(ds, target):
            same("target_expressions", solution.target_expressions(ds, target),
                 oracle_expressions(ds, target), (ds, target))
            same("count_target_expressions", solution.count_target_expressions(ds, target),
                 len(oracle_expressions(ds, target)), (ds, target))
            same("can_reach", solution.can_reach(ds, target), target in oracle_values(ds), (ds, target))

        # Hand-picked edges: empty input, one digit, the reported example, ties from
        # zeros and ones, duplicates, a negative target, and all-9 products.
        edges = [
            ([], 0), ([], 1), ([7], 7), ([7], 8), ([0], 0), ([2, 3, 4], 14), ([2, 3, 4], 9),
            ([1, 2, 3], 6), ([1, 1, 1], 1), ([0, 0], 0), ([2, 2], 4), ([0, 0, 0, 0, 0], 0),
            ([1, 1, 1, 1, 1], 2), ([1, 0, 1, 0], 1), ([3, 1, 4, 1, 5], 20), ([2, 3], -1),
            ([9, 9, 9, 9, 9, 9], 9 ** 6), ((1, 2, 3, 4), 21), ([5, 0, 5], 25),
        ]
        for ds, target in edges:
            check_base(ds, target)
            same("reachable_values", solution.reachable_values(ds), oracle_values(ds), ds)
            if len(ds) <= 5:
                same("target_expressions concat", solution.target_expressions(ds, target, allow_concat=True),
                     oracle_expressions(ds, target, True), (ds, target))
                same("target_expressions_with_skips", solution.target_expressions_with_skips(ds, target),
                     oracle_skips(ds, target), (ds, target))
        for ds, target in [([1, 2, 3], 15), ([1, 0, 5], 105), ([1, 0, 5], 5), ([0, 5], 5), ([5, 0], 50),
                           ([9, 9, 9, 9], 9999), ([0, 0, 1], 1)]:
            same("target_expressions concat", solution.target_expressions(ds, target, allow_concat=True),
                 oracle_expressions(ds, target, True), (ds, target))
        for a, b, c, target in [(2, 3, 4, 14), (0, 0, 0, 0), (9, 9, 9, 729), (9, 9, 9, 162), (1, 1, 1, 2),
                                (0, 5, 7, 35), (3, 3, 3, -1)]:
            same("three_digit_expressions", solution.three_digit_expressions(a, b, c, target),
                 oracle_expressions((a, b, c), target), (a, b, c, target))
        # Digits outside 0..9 are an error in the contract.
        for bad in ([10], [12, 3], [-1, 2], [3, 4, 10]):
            for concat in (False, True):
                with self.assertRaises(ValueError, msg=f"seed {SEED} {(bad, concat)!r}"):
                    solution.target_expressions(bad, 5, allow_concat=concat)
                checked += 1

        # Random small inputs. Digits favor 0, 1 and 2 so that ties are common.
        pool = [0, 0, 1, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8, 9]
        while checked < 500:
            n = rng.randint(0, 6)
            ds = [rng.choice(pool) for _ in range(n)]
            if rng.random() < 0.3:
                ds = tuple(ds)
            values = sorted(oracle_values(ds))
            targets = [rng.randint(-1, 40)]
            if values:
                targets.append(rng.choice(values))
            for target in targets:
                check_base(ds, target)
            same("reachable_values", solution.reachable_values(ds), set(values), ds)
            if n <= 5:
                concat_values = sorted(_table(ds, True))
                target = rng.choice(concat_values) if concat_values and rng.random() < 0.8 else rng.randint(0, 120)
                same("target_expressions concat", solution.target_expressions(ds, target, allow_concat=True),
                     oracle_expressions(ds, target, True), (ds, target))
                target = rng.randint(0, 30)
                same("target_expressions_with_skips", solution.target_expressions_with_skips(ds, target),
                     oracle_skips(ds, target), (ds, target))
            a, b, c = (rng.randint(0, 9) for _ in range(3))
            triple_values = sorted(oracle_values((a, b, c)))
            target = rng.choice(triple_values) if rng.random() < 0.8 else rng.randint(-1, 100)
            same("three_digit_expressions", solution.three_digit_expressions(a, b, c, target),
                 oracle_expressions((a, b, c), target), (a, b, c, target))


if __name__ == "__main__":
    unittest.main()
