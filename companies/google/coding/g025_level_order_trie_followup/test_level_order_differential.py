"""Sorts every tree node by depth and left-right path, and models the trie as a plain set of words."""
from __future__ import annotations

import math
import random
import unittest

SEED = 20261211

# A tree is a dict that maps a path string to a value. The root has path "",
# and each step down appends "0" for a left child or "1" for a right child.


def oracle_levels(tree):
    """Group values by path length, and order each group by its path string."""
    by_depth = {}
    for path in sorted(tree):
        by_depth.setdefault(len(path), []).append(tree[path])
    return [by_depth[d] for d in sorted(by_depth)]


def oracle_zigzag(tree):
    return [row if i % 2 == 0 else row[::-1] for i, row in enumerate(oracle_levels(tree))]


def oracle_right_view(tree):
    return [row[-1] for row in oracle_levels(tree)]


def oracle_averages(tree):
    return [sum(row) / len(row) for row in oracle_levels(tree)]


def oracle_full_array(tree):
    """The level-order array with every child slot of every present node listed."""
    if not tree:
        return []
    order = sorted(tree, key=lambda p: (len(p), p))
    out = [tree[""]]
    for path in order:
        out.append(tree.get(path + "0"))
        out.append(tree.get(path + "1"))
    return out


def strip_trailing_none(values):
    values = list(values)
    while values and values[-1] is None:
        values.pop()
    return values


def make_nodes(solution, tree):
    """Build solution.TreeNode objects for a path dict without using build_tree."""
    if not tree:
        return None
    nodes = {path: solution.TreeNode(val) for path, val in tree.items()}
    for path, node in nodes.items():
        if path:
            parent = nodes[path[:-1]]
            if path[-1] == "0":
                parent.left = node
            else:
                parent.right = node
    return nodes[""]


def read_nodes(root, limit):
    """Turn a returned tree back into a path dict, or None if it has too many nodes."""
    tree = {}
    stack = [("", root)] if root is not None else []
    while stack:
        path, node = stack.pop()
        tree[path] = node.val
        if len(tree) > limit:
            return None
        if node.left is not None:
            stack.append((path + "0", node.left))
        if node.right is not None:
            stack.append((path + "1", node.right))
    return tree


def random_tree(rng, size, values):
    """Attach size nodes at random free child slots, sometimes leaning toward chains."""
    if size == 0:
        return {}
    tree = {"": rng.choice(values)}
    free = ["0", "1"]
    deepest = ""
    lean = rng.random() < 0.25
    while len(tree) < size:
        if lean:
            slot = deepest + rng.choice("01")
            free.remove(slot)
        else:
            slot = free.pop(rng.randrange(len(free)))
        tree[slot] = rng.choice(values)
        free.extend((slot + "0", slot + "1"))
        if len(slot) > len(deepest):
            deepest = slot
    return tree


def chain(n, step):
    return {step * i: (i if step == "1" else -i) for i in range(n)}


class WordModel:
    """A word store backed by a plain set. Every answer comes from scanning the set."""

    def __init__(self):
        self.words = set()

    def insert(self, word):
        self.words.add(word)

    def search(self, word):
        return word in self.words

    def starts_with(self, prefix):
        return prefix == "" or any(w.startswith(prefix) for w in self.words)

    def words_with_prefix(self, prefix):
        return sorted(w for w in self.words if w.startswith(prefix))

    def words_by_level(self):
        by_len = {}
        for w in self.words:
            by_len.setdefault(len(w), []).append(w)
        return [sorted(by_len[k]) for k in sorted(by_len)]


class LevelOrderDifferential(unittest.TestCase):
    def check_tree(self, solution, tree):
        """Compare every tree function on one tree. Returns the number of comparisons."""
        want = oracle_levels(tree)
        expected = {
            "level_order": want,
            "level_order_recursive": want,
            "level_order_bottom": want[::-1],
            "zigzag_level_order": oracle_zigzag(tree),
            "right_side_view": oracle_right_view(tree),
        }
        for name, exp in expected.items():
            got = getattr(solution, name)(make_nodes(solution, tree))
            if got != exp:
                self.fail(f"{name} seed {SEED} {strip_trailing_none(oracle_full_array(tree))!r}")
        got = solution.level_averages(make_nodes(solution, tree))
        exp = oracle_averages(tree)
        if len(got) != len(exp) or not all(
            isinstance(g, float) and math.isclose(g, e, rel_tol=1e-12, abs_tol=1e-12)
            for g, e in zip(got, exp)
        ):
            self.fail(f"level_averages seed {SEED} {strip_trailing_none(oracle_full_array(tree))!r}")

        count = len(expected) + 1
        full = oracle_full_array(tree)
        short = strip_trailing_none(full)
        for cut in sorted({len(short), len(full), (len(short) + len(full)) // 2}):
            arr = full[:cut]
            built = read_nodes(solution.build_tree(arr), len(tree))
            if built != tree:
                self.fail(f"build_tree seed {SEED} {arr!r}")
            count += 1
        return count

    def check_trie(self, solution, ops):
        """Replay (operation, argument) pairs on the trie and the set model."""
        trie = solution.Trie()
        model = WordModel()
        count = 0
        for op, arg in ops:
            if op == "insert":
                trie.insert(arg)
                model.insert(arg)
                continue
            got = getattr(trie, op)() if op == "words_by_level" else getattr(trie, op)(arg)
            exp = getattr(model, op)() if op == "words_by_level" else getattr(model, op)(arg)
            if got != exp:
                self.fail(f"trie {op} seed {SEED} {ops!r}")
            count += 1
        return count

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        tree_samples = [
            {},
            {"": 1},
            {"": 3, "0": 9, "1": 20, "10": 15, "11": 7},
            {"": 5, "0": 5, "00": 5, "000": 5},
            {"": -1000, "0": 1000, "1": -1000},
            {"": 1, "1": 2, "11": 3, "111": 4},
            {"": 1, "0": 2, "1": 3, "01": 4, "10": 5},
            {"": 1, "0": 2, "1": 3, "00": 4},
            {"": -3, "0": -1, "1": -2},
            {"": 0, "0": -7, "01": 7, "010": -7},
            chain(2000, "1"),
            chain(2000, "0"),
            random_tree(rng, 2000, list(range(-1000, 1001))),
        ]
        for tree in tree_samples:
            checked += self.check_tree(solution, tree)

        for arr in ([], [None]):
            if solution.build_tree(arr) is not None:
                self.fail(f"build_tree seed {SEED} {arr!r}")
            checked += 1

        trie_samples = [
            [("search", "a"), ("starts_with", ""), ("words_by_level", None),
             ("words_with_prefix", ""), ("starts_with", "a")],
            [("insert", "apple"), ("search", "apple"), ("search", "app"),
             ("starts_with", "app"), ("insert", "app"), ("search", "app"),
             ("starts_with", "b"), ("words_with_prefix", "ap")],
            [("insert", w) for w in ["car", "cat", "a", "card", "be", "ca", "cat"]]
            + [("words_by_level", None), ("words_with_prefix", "ca"),
               ("words_with_prefix", "x"), ("words_with_prefix", "card"),
               ("words_with_prefix", "cards")],
            [("insert", ""), ("insert", "b"), ("insert", "b"), ("insert", "ab"),
             ("search", ""), ("words_by_level", None), ("words_with_prefix", ""),
             ("words_with_prefix", "a")],
            [("insert", "Zeta"), ("insert", "zeta"), ("insert", "été"),
             ("insert", "e"), ("words_by_level", None), ("words_with_prefix", ""),
             ("starts_with", "é"), ("search", "Z")],
        ]
        for ops in trie_samples:
            checked += self.check_trie(solution, ops)

        values = [-1000, -3, -1, 0, 0, 2, 2, 5, 1000]
        alphabet = "abcZé"
        round_no = 0
        while checked < 500 or round_no < 200:
            round_no += 1
            tree = random_tree(rng, rng.randint(0, 14), values)
            checked += self.check_tree(solution, tree)

            letters = alphabet[: rng.randint(1, len(alphabet))]
            ops = []
            for _ in range(rng.randint(0, 25)):
                kind = rng.choice(("insert", "insert", "search", "starts_with",
                                   "words_with_prefix", "words_by_level"))
                if kind == "words_by_level":
                    ops.append((kind, None))
                    continue
                low = 0 if kind != "insert" or rng.random() < 0.05 else 1
                word = "".join(rng.choice(letters) for _ in range(rng.randint(low, 5)))
                if kind != "insert" and ops and rng.random() < 0.3:
                    stored = [a for k, a in ops if k == "insert"]
                    if stored:
                        base = rng.choice(stored)
                        word = base[: rng.randint(0, len(base))]
                ops.append((kind, word))
            ops.append(("words_by_level", None))
            checked += self.check_trie(solution, ops)


if __name__ == "__main__":
    unittest.main()
