"""Flip each leaf and re-evaluate the whole expression."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _eval(node):
    if node.op == "LEAF":
        return node.value
    if node.op == "NOT":
        return not _eval(node.left)
    left, right = _eval(node.left), _eval(node.right)
    if node.op == "AND":
        return left and right
    if node.op == "OR":
        return left or right
    return left ^ right


def _leaves(node):
    if node.op == "LEAF":
        return [node]
    out = _leaves(node.left)
    if node.right is not None:
        out.extend(_leaves(node.right))
    return out


def oracle_flips(root):
    if root is None:
        return []
    out = []
    for leaf in _leaves(root):
        leaf.value = not leaf.value
        out.append(_eval(root))
        leaf.value = not leaf.value
    return out


def _random_tree(rng, solution, depth):
    if depth == 0 or rng.random() < 0.35:
        return solution.leaf(rng.choice((False, True)))
    if rng.random() < 0.25:
        return solution.NOT(_random_tree(rng, solution, depth - 1))
    op = rng.choice((solution.AND, solution.OR, solution.XOR))
    return op(_random_tree(rng, solution, depth - 1), _random_tree(rng, solution, depth - 1))


class ExpressionDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        self.assertEqual(solution.flip_results(None), [])
        checked += 1
        while checked < 500:
            root = _random_tree(rng, solution, rng.randint(1, 3))
            want = oracle_flips(root)
            if solution.flip_results(root) != want:
                self.fail(f"flip_results seed {SEED} {root}")
            if solution.flip_results_path(root) != want:
                self.fail(f"flip_results_path seed {SEED} {root}")
            if solution.evaluate(root) != _eval(root):
                self.fail(f"evaluate seed {SEED} {root}")
            checked += 3


if __name__ == "__main__":
    unittest.main()
