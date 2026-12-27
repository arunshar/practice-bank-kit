"""Recursive size sums for small file trees, including a shared node."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle_size(node, seen=None):
    if node is None:
        return 0
    if seen is None:
        return _plain(node)
    if id(node) in seen:
        return 0
    seen.add(id(node))
    if node.__class__.__name__ == "File":
        return node.size
    return node.size if hasattr(node, "size") else sum(oracle_size(c, seen) for c in node.children)


def _plain(node):
    if node.__class__.__name__ == "File":
        return node.size
    return sum(_plain(c) for c in node.children)


def _tree(rng, File, Dir, depth, shared):
    if depth == 0 or rng.random() < 0.4:
        return File(rng.randint(-2, 9))
    kids = [_tree(rng, File, Dir, depth - 1, shared) for _ in range(rng.randint(0, 3))]
    if shared and rng.random() < 0.3:
        kids.append(shared)
    return Dir(*kids)


class FilesystemDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        self.assertEqual(solution.total_size(None), 0)
        checked += 1
        while checked < 500:
            shared = solution.File(rng.randint(0, 4))
            root = _tree(rng, solution.File, solution.Dir, rng.randint(0, 3), shared)
            plain = _plain(root)
            if solution.total_size(root) != plain or solution.total_size_iterative(root) != plain:
                self.fail(f"total_size seed {SEED}")
            shared_sum = oracle_size(root, set())
            if solution.total_size_shared(root) != shared_sum:
                self.fail(f"shared seed {SEED}")
            checked += 3


if __name__ == "__main__":
    unittest.main()
