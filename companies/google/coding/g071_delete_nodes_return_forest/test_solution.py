"""Tests for g071. Run: practicebank test g071 --target solution"""

import random
import unittest
from typing import Dict, List, Optional, Set, Tuple

from solution import (
    TreeNode,
    build_tree,
    del_nodes,
    del_nodes_recursive,
    del_nodes_values,
    parse_tokens,
    prune_tree,
    remove_leaf_nodes,
    solve_text,
    to_level_order,
    trim_bst,
)


# ---------------------------------------------------------------------------
# Test helpers and brute forces (independent of the solution's logic)
# ---------------------------------------------------------------------------

def copy_tree(node: Optional[TreeNode]) -> Optional[TreeNode]:
    if node is None:
        return None
    return TreeNode(node.val, copy_tree(node.left), copy_tree(node.right))


def all_nodes(root: Optional[TreeNode]) -> List[TreeNode]:
    out, stack = [], [root] if root else []
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(c for c in (n.left, n.right) if c)
    return out


def brute_forest(root: Optional[TreeNode], to_delete: Set[int]) -> List[Tuple]:
    """Brute force: copy every maximal surviving component, return serializations."""

    def copy_kept(node: Optional[TreeNode]) -> Optional[TreeNode]:
        if node is None or node.val in to_delete:
            return None
        return TreeNode(node.val, copy_kept(node.left), copy_kept(node.right))

    parent: Dict[int, Optional[TreeNode]] = {}
    for n in all_nodes(root):
        for c in (n.left, n.right):
            if c:
                parent[id(c)] = n
    roots = []
    for n in all_nodes(root):
        p = parent.get(id(n))
        if n.val not in to_delete and (p is None or p.val in to_delete):
            roots.append(n)
    return sorted(tuple(to_level_order(copy_kept(r))) for r in roots)


def forest_signature(forest: List[TreeNode]) -> List[Tuple]:
    return sorted(tuple(to_level_order(r)) for r in forest)


def random_tree(rng: random.Random, n: int, values: List[int]) -> Optional[TreeNode]:
    """Random shape: attach each new node to a random free child slot."""
    if n == 0:
        return None
    root = TreeNode(values[0])
    slots = [(root, "left"), (root, "right")]
    for v in values[1:n]:
        i = rng.randrange(len(slots))
        parent, side = slots[i]
        slots[i] = slots[-1]
        slots.pop()
        child = TreeNode(v)
        setattr(parent, side, child)
        slots.extend([(child, "left"), (child, "right")])
    return root


def bst_insert(root: Optional[TreeNode], v: int) -> TreeNode:
    if root is None:
        return TreeNode(v)
    cur = root
    while True:
        if v < cur.val:
            if cur.left is None:
                cur.left = TreeNode(v)
                return root
            cur = cur.left
        else:
            if cur.right is None:
                cur.right = TreeNode(v)
                return root
            cur = cur.right


def brute_remove_leaves(root: Optional[TreeNode], target: int) -> Optional[TreeNode]:
    """Repeat single sweeps until nothing changes (quadratic but obvious)."""
    root = copy_tree(root)
    changed = True
    while changed and root is not None:
        changed = False
        if root.left is None and root.right is None and root.val == target:
            return None
        for n in all_nodes(root):
            for side in ("left", "right"):
                c = getattr(n, side)
                if c and c.left is None and c.right is None and c.val == target:
                    setattr(n, side, None)
                    changed = True
    return root


def brute_prune(root: Optional[TreeNode]) -> Optional[TreeNode]:
    def has_one(n: Optional[TreeNode]) -> bool:
        return n is not None and (n.val == 1 or has_one(n.left) or has_one(n.right))

    def build(n: Optional[TreeNode]) -> Optional[TreeNode]:
        if not has_one(n):
            return None
        return TreeNode(n.val, build(n.left), build(n.right))  # type: ignore[union-attr]

    return build(root)


def ancestor_pairs(root: Optional[TreeNode], keep: Set[int]) -> Set[Tuple[int, int]]:
    pairs: Set[Tuple[int, int]] = set()

    def walk(n: Optional[TreeNode], anc: List[int]) -> None:
        if n is None:
            return
        if n.val in keep:
            pairs.update((a, n.val) for a in anc)
            anc = anc + [n.val]
        walk(n.left, anc)
        walk(n.right, anc)

    walk(root, [])
    return pairs


def inorder(n: Optional[TreeNode]) -> List[int]:
    return inorder(n.left) + [n.val] + inorder(n.right) if n else []


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

class TestBaseExamples(unittest.TestCase):
    def test_record_example(self):
        root = build_tree([1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(del_nodes_values(root, [3, 5]), [1, 6, 7])

    def test_record_example_structure(self):
        forest = del_nodes(build_tree([1, 2, 3, 4, 5, 6, 7]), [3, 5])
        self.assertEqual(forest_signature(forest), [(1, 2, None, 4), (6,), (7,)])

    def test_record_example_text(self):
        self.assertEqual(solve_text("1 2 3 4 5 6 7\n3 5\n"), "1 6 7")

    def test_delete_leaf_only(self):
        self.assertEqual(del_nodes_values(build_tree(parse_tokens("1 2 4 null 3")), [3]), [1])

    def test_delete_root(self):
        self.assertEqual(del_nodes_values(build_tree([1, 2, 3]), [1]), [2, 3])

    def test_delete_everything(self):
        self.assertEqual(del_nodes_values(build_tree([1, 2, 3]), [1, 2, 3]), [])

    def test_empty_deletion_line(self):
        self.assertEqual(solve_text("1 2 3\n"), "1")
        self.assertEqual(solve_text("1 2 3"), "1")


class TestBaseEdges(unittest.TestCase):
    def test_empty_tree(self):
        self.assertEqual(del_nodes(None, [1]), [])
        self.assertEqual(del_nodes_recursive(None, [1]), [])

    def test_single_node_kept_and_deleted(self):
        self.assertEqual(del_nodes_values(TreeNode(5), []), [5])
        self.assertEqual(del_nodes_values(TreeNode(5), [5]), [])

    def test_values_not_in_tree_and_duplicates(self):
        self.assertEqual(del_nodes_values(build_tree([1, 2, 3]), [9, 9, 2, 2]), [1])

    def test_negative_and_extreme_values(self):
        root = build_tree([-100000, 100000, 0])
        self.assertEqual(del_nodes_values(root, [-100000]), [0, 100000])

    def test_consecutive_deleted_chain(self):
        # 1 -> 2 -> 3 -> 4 down the left side; delete 2 and 3, so 4 is the new root.
        root = build_tree([1, 2, None, 3, None, 4])
        forest = del_nodes(root, [2, 3])
        self.assertEqual(forest_signature(forest), [(1,), (4,)])

    def test_links_cut_in_place(self):
        root = build_tree([1, 2, 3])
        del_nodes(root, [2])
        self.assertIsNone(root.left)
        self.assertEqual(root.right.val, 3)

    def test_deep_degenerate_tree_iterative(self):
        n = 20000  # far beyond the default recursion limit
        root = TreeNode(0)
        cur = root
        for v in range(1, n):
            cur.right = TreeNode(v)
            cur = cur.right
        to_delete = list(range(1, n, 2))  # every odd value
        self.assertEqual(del_nodes_values(root, to_delete), list(range(0, n, 2)))

    def test_recursive_matches_on_example(self):
        forest = del_nodes_recursive(build_tree([1, 2, 3, 4, 5, 6, 7]), [3, 5])
        self.assertEqual(sorted(r.val for r in forest), [1, 6, 7])


class TestBaseRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(71)
        for _ in range(400):
            n = rng.randint(0, 40)
            values = rng.sample(range(-100000, 100001), n)
            original = random_tree(rng, n, values)
            k = rng.randint(0, n)
            to_delete = set(rng.sample(values, k)) if n else set()
            if rng.random() < 0.3:
                to_delete.add(200000)  # a value absent from the tree
            expected = brute_forest(original, to_delete)
            got_iter = forest_signature(del_nodes(copy_tree(original), to_delete))
            got_rec = forest_signature(del_nodes_recursive(copy_tree(original), to_delete))
            self.assertEqual(got_iter, expected)
            self.assertEqual(got_rec, expected)


# ---------------------------------------------------------------------------
# Variants
# ---------------------------------------------------------------------------

class TestVariantA(unittest.TestCase):
    def test_cascade(self):
        root = build_tree([1, 2, 3, 2, None, 2, 4])
        self.assertEqual(to_level_order(remove_leaf_nodes(root, 2)), [1, None, 3, None, 4])

    def test_whole_tree_removed(self):
        self.assertIsNone(remove_leaf_nodes(build_tree([1, 1, 1]), 1))

    def test_inner_target_not_removed(self):
        root = build_tree([2, 1])
        self.assertEqual(to_level_order(remove_leaf_nodes(root, 2)), [2, 1])

    def test_randomized(self):
        rng = random.Random(7101)
        for _ in range(300):
            n = rng.randint(0, 25)
            vals = [rng.randint(1, 3) for _ in range(n)]
            original = random_tree(rng, n, vals)
            target = rng.randint(1, 3)
            expected = to_level_order(brute_remove_leaves(original, target))
            got = to_level_order(remove_leaf_nodes(copy_tree(original), target))
            self.assertEqual(got, expected)


class TestVariantB(unittest.TestCase):
    def test_example(self):
        root = build_tree([1, None, 0, 0, 1])
        self.assertEqual(to_level_order(prune_tree(root)), [1, None, 0, None, 1])

    def test_all_zero(self):
        self.assertIsNone(prune_tree(build_tree([0, 0, 0])))

    def test_randomized(self):
        rng = random.Random(7102)
        for _ in range(300):
            n = rng.randint(0, 25)
            vals = [rng.randint(0, 1) for _ in range(n)]
            original = random_tree(rng, n, vals)
            expected = to_level_order(brute_prune(original))
            self.assertEqual(to_level_order(prune_tree(copy_tree(original))), expected)


class TestVariantC(unittest.TestCase):
    def test_example(self):
        root = build_tree([3, 0, 4, None, 2, None, None, 1])
        self.assertEqual(to_level_order(trim_bst(root, 1, 3)), [3, 2, None, 1])

    def test_empty_range(self):
        self.assertIsNone(trim_bst(build_tree([5, 3, 8]), 6, 7))

    def test_randomized(self):
        rng = random.Random(7103)
        for _ in range(300):
            n = rng.randint(0, 30)
            vals = rng.sample(range(-50, 51), n)
            original = None
            for v in vals:
                original = bst_insert(original, v)
            low = rng.randint(-60, 60)
            high = rng.randint(low, 61)
            keep = {v for v in vals if low <= v <= high}
            result = trim_bst(copy_tree(original), low, high)
            self.assertEqual(inorder(result), sorted(keep))
            self.assertEqual(ancestor_pairs(result, keep), ancestor_pairs(original, keep))


class TestAdversarial(unittest.TestCase):
    """Added in adversarial review."""

    def test_alternating_levels_full_tree(self):
        # Complete tree of 15 nodes in level order 1..15. Delete levels 1 and 3.
        root = build_tree(list(range(1, 16)))
        forest = del_nodes(root, [1, 4, 5, 6, 7])
        self.assertEqual(sorted(r.val for r in forest), [2, 3, 8, 9, 10, 11, 12, 13, 14, 15])
        for r in forest:
            if r.val in (2, 3):
                self.assertIsNone(r.left)
                self.assertIsNone(r.right)

    def test_root_deleted_with_one_child_chain(self):
        root = build_tree([1, None, 2, None, 3])
        self.assertEqual(del_nodes_values(root, [1, 2]), [3])

    def test_max_size_random_matches_recursive(self):
        rng = random.Random(1000)
        values = rng.sample(range(-100000, 100001), 1000)
        original = random_tree(rng, 1000, values)
        dels = set(rng.sample(values, 500))
        self.assertEqual(
            forest_signature(del_nodes(copy_tree(original), dels)),
            brute_forest(original, dels),
        )


if __name__ == "__main__":
    unittest.main()
