"""Recursive name-matching merge for small named trees."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _copy(node, Node):
    return Node(node.name, node.value, [_copy(c, Node) for c in node.children])


def oracle_merge(t1, t2, Node, value_rule):
    out = Node(t1.name, value_rule(t1.name, t1.value, t2.value))
    used = [False] * len(t2.children)
    for c1 in t1.children:
        match = None
        for i, c2 in enumerate(t2.children):
            if not used[i] and c2.name == c1.name:
                match = i
                break
        if match is None:
            out.children.append(_copy(c1, Node))
        else:
            used[match] = True
            out.children.append(oracle_merge(c1, t2.children[match], Node, value_rule))
    for i, c2 in enumerate(t2.children):
        if not used[i]:
            out.children.append(_copy(c2, Node))
    return out


def _random_tree(rng, Node, depth):
    node = Node(rng.choice("abc"), rng.randint(-2, 5))
    if depth == 0:
        return node
    for _ in range(rng.randint(0, 3)):
        node.children.append(_random_tree(rng, Node, depth - 1))
    return node


class MergeTreesDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        rule = lambda name, left, right: right
        while checked < 500:
            t1 = _random_tree(rng, solution.Node, rng.randint(0, 2))
            t2 = _random_tree(rng, solution.Node, rng.randint(0, 2))
            got = solution.to_dict(solution.merge_trees(t1, t2, rule))
            want = solution.to_dict(oracle_merge(t1, t2, solution.Node, rule))
            if got != want:
                self.fail(f"merge_trees seed {SEED} {solution.to_dict(t1)} vs {solution.to_dict(t2)}")
            checked += 1


if __name__ == "__main__":
    unittest.main()
