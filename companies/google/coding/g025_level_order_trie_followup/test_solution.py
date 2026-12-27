"""Tests for g025. Run: practicebank test g025 --target solution"""

import random
import unittest
from typing import Dict, List, Optional

from solution import (
    TreeNode,
    Trie,
    build_tree,
    level_averages,
    level_order,
    level_order_bottom,
    level_order_recursive,
    right_side_view,
    zigzag_level_order,
)


def brute_levels(root: Optional[TreeNode]) -> List[List[int]]:
    """Brute force: find the max depth, then collect each depth separately."""

    def height(node: Optional[TreeNode]) -> int:
        return 0 if node is None else 1 + max(height(node.left), height(node.right))

    def collect(node: Optional[TreeNode], d: int, target: int, out: List[int]) -> None:
        if node is None:
            return
        if d == target:
            out.append(node.val)
            return
        collect(node.left, d + 1, target, out)
        collect(node.right, d + 1, target, out)

    result = []
    for t in range(height(root)):
        row: List[int] = []
        collect(root, 0, t, row)
        result.append(row)
    return result


def random_tree(rng: random.Random, n: int) -> Optional[TreeNode]:
    """Attach n nodes at random free child slots."""
    if n == 0:
        return None
    root = TreeNode(rng.randint(-1000, 1000))
    nodes = [root]
    for _ in range(n - 1):
        while True:
            parent = rng.choice(nodes)
            side = rng.choice(("left", "right"))
            if getattr(parent, side) is None:
                child = TreeNode(rng.randint(-1000, 1000))
                setattr(parent, side, child)
                nodes.append(child)
                break
    return root


class TestBase(unittest.TestCase):
    def test_examples(self) -> None:
        cases = [
            ([3, 9, 20, None, None, 15, 7], [[3], [9, 20], [15, 7]]),
            ([1], [[1]]),
            ([], []),
        ]
        for arr, want in cases:
            root = build_tree(arr)
            self.assertEqual(level_order(root), want)
            self.assertEqual(level_order_recursive(root), want)

    def test_none_root_entry(self) -> None:
        self.assertEqual(level_order(build_tree([None])), [])

    def test_left_skewed_and_duplicates(self) -> None:
        root = build_tree([5, 5, None, 5, None, 5])
        self.assertEqual(level_order(root), [[5], [5], [5], [5]])

    def test_extreme_values(self) -> None:
        root = build_tree([-1000, 1000, -1000])
        self.assertEqual(level_order(root), [[-1000], [1000, -1000]])

    def test_deep_chain_no_recursion_error(self) -> None:
        root = TreeNode(0)
        node = root
        for i in range(1, 2000):
            node.right = TreeNode(i)
            node = node.right
        want = [[i] for i in range(2000)]
        self.assertEqual(level_order(root), want)
        self.assertEqual(level_order_recursive(root), want)

    def test_randomized_against_brute(self) -> None:
        rng = random.Random(25)
        for _ in range(300):
            root = random_tree(rng, rng.randint(0, 60))
            want = brute_levels(root)
            self.assertEqual(level_order(root), want)
            self.assertEqual(level_order_recursive(root), want)
            self.assertEqual(level_order_bottom(root), want[::-1])
            zz = [row if i % 2 == 0 else row[::-1] for i, row in enumerate(want)]
            self.assertEqual(zigzag_level_order(root), zz)
            self.assertEqual(right_side_view(root), [row[-1] for row in want])


class TestVariants(unittest.TestCase):
    def setUp(self) -> None:
        self.root = build_tree([3, 9, 20, None, None, 15, 7])

    def test_bottom(self) -> None:
        self.assertEqual(level_order_bottom(self.root), [[15, 7], [9, 20], [3]])

    def test_zigzag(self) -> None:
        self.assertEqual(zigzag_level_order(self.root), [[3], [20, 9], [15, 7]])

    def test_right_view(self) -> None:
        self.assertEqual(right_side_view(self.root), [3, 20, 7])
        self.assertEqual(right_side_view(build_tree([1, 2, 3, 4])), [1, 3, 4])

    def test_averages(self) -> None:
        self.assertEqual(level_averages(self.root), [3.0, 14.5, 11.0])

    def test_empty(self) -> None:
        for fn in (level_order_bottom, zigzag_level_order, right_side_view, level_averages):
            self.assertEqual(fn(None), [])


class TestTrie(unittest.TestCase):
    def test_basic_ops(self) -> None:
        t = Trie()
        t.insert("apple")
        self.assertTrue(t.search("apple"))
        self.assertFalse(t.search("app"))
        self.assertTrue(t.starts_with("app"))
        t.insert("app")
        self.assertTrue(t.search("app"))
        self.assertFalse(t.starts_with("b"))

    def test_empty_trie(self) -> None:
        t = Trie()
        self.assertFalse(t.search("a"))
        self.assertTrue(t.starts_with(""))
        self.assertEqual(t.words_by_level(), [])
        self.assertEqual(t.words_with_prefix(""), [])

    def test_words_by_level_and_prefix(self) -> None:
        t = Trie()
        for w in ["car", "cat", "a", "card", "be", "ca", "cat"]:
            t.insert(w)
        self.assertEqual(t.words_by_level(), [["a"], ["be", "ca"], ["car", "cat"], ["card"]])
        self.assertEqual(t.words_with_prefix("ca"), ["ca", "car", "card", "cat"])
        self.assertEqual(t.words_with_prefix("x"), [])

    def test_randomized_trie(self) -> None:
        rng = random.Random(7)
        for _ in range(100):
            words = {"".join(rng.choice("abc") for _ in range(rng.randint(1, 5)))
                     for _ in range(rng.randint(0, 25))}
            t = Trie()
            for w in words:
                t.insert(w)
            by_len: Dict[int, List[str]] = {}
            for w in words:
                by_len.setdefault(len(w), []).append(w)
            want = [sorted(by_len[k]) for k in sorted(by_len)]
            self.assertEqual(t.words_by_level(), want)
            for _ in range(5):
                p = "".join(rng.choice("abc") for _ in range(rng.randint(0, 3)))
                self.assertEqual(t.words_with_prefix(p),
                                 sorted(w for w in words if w.startswith(p)))
                self.assertEqual(t.starts_with(p), any(w.startswith(p) for w in words) or p == "")
                self.assertEqual(t.search(p), p in words)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review pass."""

    def test_children_of_missing_nodes_are_not_listed(self) -> None:
        # Right-only chain: the array skips the children of every None.
        root = build_tree([1, None, 2, None, 3, None, 4])
        self.assertEqual(level_order(root), [[1], [2], [3], [4]])
        # Mixed gaps: 2 has only a right child, 3 has only a left child.
        root = build_tree([1, 2, 3, None, 4, 5])
        self.assertEqual(level_order(root), [[1], [2, 3], [4, 5]])
        self.assertEqual(level_order_recursive(root), [[1], [2, 3], [4, 5]])

    def test_deep_left_chain_and_negative_averages(self) -> None:
        root = TreeNode(0)
        node = root
        for i in range(1, 2000):
            node.left = TreeNode(-i)
            node = node.left
        self.assertEqual(level_order_recursive(root), [[-i] for i in range(2000)])
        self.assertEqual(level_averages(build_tree([-3, -1, -2])), [-3.0, -1.5])

    def test_trie_empty_string_and_duplicate_insert(self) -> None:
        t = Trie()
        for w in ["", "b", "b", "ab"]:
            t.insert(w)
        self.assertTrue(t.search(""))
        self.assertEqual(t.words_by_level(), [[""], ["b"], ["ab"]])
        self.assertEqual(t.words_with_prefix(""), ["", "ab", "b"])


if __name__ == "__main__":
    unittest.main()
