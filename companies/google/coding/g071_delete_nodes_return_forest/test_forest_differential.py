"""Deletes the values one at a time from a path-keyed copy of the tree, and checks the variants by literal removal rules."""
from __future__ import annotations

import random
import unittest
from collections import deque

SEED = 20261211

# A tree is a dict that maps a path string to a value. The root has path "",
# and each step down appends "0" for a left child or "1" for a right child.


def from_level(tokens):
    """Read a level-order list, where None marks a missing child, into a path dict."""
    if not tokens or tokens[0] is None:
        return {}
    tree = {"": tokens[0]}
    queue = deque([""])
    i = 1
    while queue and i < len(tokens):
        path = queue.popleft()
        for step in "01":
            if i < len(tokens) and tokens[i] is not None:
                tree[path + step] = tokens[i]
                queue.append(path + step)
            i += 1
    return tree


def level_array(tree, full=False):
    """Level order that lists both child slots of every present node."""
    if not tree:
        return []
    out = [tree[""]]
    for path in sorted(tree, key=lambda p: (len(p), p)):
        out.append(tree.get(path + "0"))
        out.append(tree.get(path + "1"))
    if not full:
        while out and out[-1] is None:
            out.pop()
    return out


def oracle_forest(tree, to_delete):
    """Remove each value in turn. A removed node's children split off as their own trees."""
    forest = [dict(tree)] if tree else []
    for value in to_delete:
        where = None
        for index, part in enumerate(forest):
            for path, v in part.items():
                if v == value:
                    where = (index, path)
                    break
            if where:
                break
        if where is None:
            continue  # the value is absent or was already removed
        index, hit = where
        part = forest.pop(index)
        rest = {p: v for p, v in part.items() if not p.startswith(hit)}
        if rest:
            forest.append(rest)
        for step in "01":
            prefix = hit + step
            sub = {p[len(prefix):]: v for p, v in part.items() if p.startswith(prefix)}
            if sub:
                forest.append(sub)
    return sorted(forest, key=lambda t: t[""])


def oracle_remove_leaves(tree, target):
    """Delete one leaf that holds the target, and repeat until no such leaf is left."""
    tree = dict(tree)
    while True:
        leaf = next(
            (p for p, v in tree.items()
             if v == target and p + "0" not in tree and p + "1" not in tree),
            None,
        )
        if leaf is None:
            return tree
        del tree[leaf]


def oracle_prune(tree):
    """Keep a node exactly when some node in its subtree holds a 1."""
    return {
        p: v for p, v in tree.items()
        if any(q.startswith(p) and w == 1 for q, w in tree.items())
    }


def oracle_trim(tree, low, high):
    """Drop out-of-range nodes and hang each kept node under its nearest kept ancestor."""
    kept = sorted((p for p, v in tree.items() if low <= v <= high), key=len)
    keep_set = set(kept)
    new_path = {}
    out = {}
    for p in kept:
        anc = next((p[:i] for i in range(len(p) - 1, -1, -1) if p[:i] in keep_set), None)
        q = "" if anc is None else new_path[anc] + p[len(anc)]
        if q in out:
            raise AssertionError(f"oracle_trim found two nodes for one slot in {tree!r}")
        new_path[p] = q
        out[q] = tree[p]
    return out


def random_shape(rng, values):
    """Place the values at random free child slots, sometimes leaning into a long chain."""
    if not values:
        return {}
    tree = {"": values[0]}
    free = ["0", "1"]
    lean = rng.random() < 0.3
    last = ""
    for v in values[1:]:
        if lean and rng.random() < 0.8:
            slot = last + rng.choice("01")
            free.remove(slot)
        else:
            slot = free.pop(rng.randrange(len(free)))
        tree[slot] = v
        free.extend((slot + "0", slot + "1"))
        last = slot
    return tree


def bst_from(values):
    """Insert distinct values one by one into a binary search tree."""
    tree = {}
    for v in values:
        path = ""
        while path in tree:
            path += "0" if v < tree[path] else "1"
        tree[path] = v
    return tree


def make_nodes(solution, tree):
    """Build solution.TreeNode objects for a path dict without using build_tree."""
    nodes = {}
    for path in sorted(tree, key=len):
        node = solution.TreeNode(tree[path])
        nodes[path] = node
        if path:
            parent = nodes[path[:-1]]
            if path[-1] == "0":
                parent.left = node
            else:
                parent.right = node
    return nodes.get(""), nodes


def read_nodes(root, limit):
    """Turn a returned tree into (path dict, node list), or (None, None) past limit nodes."""
    tree, seen = {}, []
    stack = [("", root)] if root is not None else []
    while stack:
        path, node = stack.pop()
        tree[path] = node.val
        seen.append(node)
        if len(tree) > limit:
            return None, None
        if node.left is not None:
            stack.append((path + "0", node.left))
        if node.right is not None:
            stack.append((path + "1", node.right))
    return tree, seen


def tokens_text(tokens):
    return " ".join("null" if t is None else str(t) for t in tokens)


def wrap(kind, values):
    """Hand the deletions over as a fresh container of the chosen kind."""
    if kind == "list":
        return list(values)
    if kind == "tuple":
        return tuple(values)
    if kind == "set":
        return set(values)
    return iter(list(values))


class ForestDifferential(unittest.TestCase):
    def call(self, label, desc, fn, *args):
        try:
            return fn(*args)
        except Exception as exc:  # name the input when the solution raises
            self.fail(f"{label} raised {type(exc).__name__}: {exc} seed {SEED} {desc!r}")

    def read_forest(self, label, desc, forest, nodes):
        """Read every returned root and check that each node is an input node."""
        originals = {id(node) for node in nodes.values()}
        out = []
        for root in forest:
            if root is None:
                self.fail(f"{label} returned None as a root seed {SEED} {desc!r}")
            tree, seen = read_nodes(root, len(nodes))
            if tree is None:
                self.fail(f"{label} returned a tree with too many nodes seed {SEED} {desc!r}")
            if any(id(node) not in originals for node in seen):
                self.fail(f"{label} returned nodes that are not the input nodes seed {SEED} {desc!r}")
            out.append(tree)
        return sorted(out, key=lambda t: t[""])

    def check_base(self, solution, tree, dels, kind, recursive=True):
        """Compare the base functions on one tree and one deletion list."""
        desc = (level_array(tree), list(dels), kind)
        expected = oracle_forest(tree, dels)
        roots = [t[""] for t in expected]
        checked = 0
        names = ["del_nodes", "del_nodes_recursive"] if recursive else ["del_nodes"]
        for name in names:
            root, nodes = make_nodes(solution, tree)
            forest = self.call(name, desc, getattr(solution, name), root, wrap(kind, dels))
            if self.read_forest(name, desc, forest, nodes) != expected:
                self.fail(f"{name} seed {SEED} {desc!r}")
            checked += 1
        root, _ = make_nodes(solution, tree)
        got = self.call("del_nodes_values", desc, solution.del_nodes_values, root, wrap(kind, dels))
        if got != roots:
            self.fail(f"del_nodes_values seed {SEED} {desc!r}")
        checked += 1
        if tree:
            line1 = tokens_text(level_array(tree, full=len(dels) % 2 == 1))
            line2 = " ".join(str(d) for d in dels)
            texts = [line1 + "\n" + line2 + "\n", line1 + "\n" + line2]
            if not dels:
                texts += [line1, line1 + "\n", line1 + "\n\n"]
            want = " ".join(str(v) for v in roots)
            for text in texts:
                if self.call("solve_text", text, solution.solve_text, text) != want:
                    self.fail(f"solve_text seed {SEED} {text!r}")
                checked += 1
        return checked

    def check_level_helpers(self, solution, tree, full):
        """Compare to_level_order, build_tree and parse_tokens on one tree."""
        desc = level_array(tree)
        root, _ = make_nodes(solution, tree)
        if self.call("to_level_order", desc, solution.to_level_order, root) != level_array(tree):
            self.fail(f"to_level_order seed {SEED} {desc!r}")
        tokens = level_array(tree, full=full)
        built = self.call("build_tree", tokens, solution.build_tree, list(tokens))
        got, _ = read_nodes(built, len(tree))
        if got != tree:
            self.fail(f"build_tree seed {SEED} {tokens!r}")
        line = tokens_text(tokens)
        if self.call("parse_tokens", line, solution.parse_tokens, line) != tokens:
            self.fail(f"parse_tokens seed {SEED} {line!r}")
        return 3

    def check_variants(self, solution, leaf_case, prune_case, trim_case):
        checked = 0
        if leaf_case is not None:
            tree, target = leaf_case
            desc = (level_array(tree), target)
            root, _ = make_nodes(solution, tree)
            out = self.call("remove_leaf_nodes", desc, solution.remove_leaf_nodes, root, target)
            got, _ = read_nodes(out, len(tree))
            if got != oracle_remove_leaves(tree, target):
                self.fail(f"remove_leaf_nodes seed {SEED} {desc!r}")
            checked += 1
        if prune_case is not None:
            tree = prune_case
            desc = level_array(tree)
            root, _ = make_nodes(solution, tree)
            got, _ = read_nodes(self.call("prune_tree", desc, solution.prune_tree, root), len(tree))
            if got != oracle_prune(tree):
                self.fail(f"prune_tree seed {SEED} {desc!r}")
            checked += 1
        if trim_case is not None:
            tree, low, high = trim_case
            desc = (level_array(tree), low, high)
            root, _ = make_nodes(solution, tree)
            out = self.call("trim_bst", desc, solution.trim_bst, root, low, high)
            got, _ = read_nodes(out, len(tree))
            if got != oracle_trim(tree, low, high):
                self.fail(f"trim_bst seed {SEED} {desc!r}")
            checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # Hand-picked base cases from question.md, test edges and the size limit.
        base_samples = [
            ([], []),
            ([], [1]),
            ([5], []),
            ([5], [5]),
            ([1, 2, 3, 4, 5, 6, 7], [3, 5]),
            ([1, 2, 4, None, 3], [3]),
            ([1, 2, 3], [1]),
            ([1, 2, 3], [1, 2, 3]),
            ([1, 2, 3], [2]),
            ([1, 2, 3], [9, 9, 2]),
            ([1, 2, 3], [1, 1]),
            ([-100000, 100000, 0], [-100000]),
            ([-100000, 100000, 0], [100000, 0]),
            ([1, 2, None, 3, None, 4], [2, 3]),
            ([1, None, 2, None, 3], [1, 2]),
            (list(range(1, 16)), [1, 4, 5, 6, 7]),
            (list(range(1, 16)), [2, 3, 8, 15]),
        ]
        for tokens, dels in base_samples:
            for kind in ("list", "set", "iter"):
                checked += self.check_base(solution, from_level(tokens), dels, kind)

        # A right chain of 1000 nodes with every odd value removed.
        chain = {"1" * i: i for i in range(1000)}
        checked += self.check_base(solution, chain, list(range(1, 1000, 2)), "list", recursive=False)
        # A left chain of 1000 nodes with extreme values and 500 random deletions.
        values = rng.sample(range(-100000, 100001), 998) + [-100000, 100000]
        values = list(dict.fromkeys(values))[:1000]
        rng.shuffle(values)
        left_chain = {"0" * i: v for i, v in enumerate(values)}
        checked += self.check_base(solution, left_chain, rng.sample(values, 500), "tuple", recursive=False)
        # A random 1000-node tree with 500 deletions, shallow enough for recursion.
        values = rng.sample(range(-100000, 100001), 1000)
        wide = {}
        free = [""]
        for v in values:
            slot = free.pop(rng.randrange(len(free)))
            wide[slot] = v
            free.extend((slot + "0", slot + "1"))
        checked += self.check_base(solution, wide, rng.sample(values, 500), "set")
        checked += self.check_level_helpers(solution, chain, True)
        checked += self.check_level_helpers(solution, wide, False)

        # Hand-picked level-order helper cases.
        if self.call("to_level_order", None, solution.to_level_order, None) != []:
            self.fail(f"to_level_order seed {SEED} None")
        if self.call("build_tree", [], solution.build_tree, []) is not None:
            self.fail(f"build_tree seed {SEED} []")
        checked += 2
        for line in ("", "1", "1 2 null 3", "-5 null -100000 100000", "null"):
            want = [None if t == "null" else int(t) for t in line.split()]
            if self.call("parse_tokens", line, solution.parse_tokens, line) != want:
                self.fail(f"parse_tokens seed {SEED} {line!r}")
            checked += 1
        for tokens in ([7], [1, 2, 4, None, 3], [1, None, 2, None, 3], list(range(1, 16))):
            checked += self.check_level_helpers(solution, from_level(tokens), False)
            checked += self.check_level_helpers(solution, from_level(tokens), True)

        # Hand-picked variant cases.
        leaf_samples = [
            ([1, 2, 3, 2, None, 2, 4], 2),
            ([1, 1, 1], 1),
            ([2, 1], 2),
            ([], 1),
            ([1], 1),
            ([1], 2),
            ([1, None, 1, None, 1], 1),
            ([1, 2, 2, 2, 2, 2, 2], 2),
        ]
        for tokens, target in leaf_samples:
            checked += self.check_variants(solution, (from_level(tokens), target), None, None)
        prune_samples = [
            [1, None, 0, 0, 1],
            [0, 0, 0],
            [],
            [1],
            [0],
            [0, None, 0, None, 1],
            [1, 0, 1, 0, 0, 0, 1],
        ]
        for tokens in prune_samples:
            checked += self.check_variants(solution, None, from_level(tokens), None)
        trim_samples = [
            ([3, 0, 4, None, 2, None, None, 1], 1, 3),
            ([5, 3, 8], 6, 7),
            ([], 0, 0),
            ([1], 1, 1),
            ([1], 2, 3),
            ([0, -100000, 100000], -100000, 100000),
            ([0, -100000, 100000], 1, 100000),
            ([0, -100000, 100000], -100000, -100000),
        ]
        for tokens, low, high in trim_samples:
            checked += self.check_variants(solution, None, None, (from_level(tokens), low, high))

        # Random small cases.
        rounds = 0
        while checked < 500 or rounds < 300:
            rounds += 1
            pool = range(-100000, 100001) if rng.random() < 0.4 else range(-15, 16)
            n = rng.randint(0, 24)
            values = rng.sample(pool, n)
            tree = random_shape(rng, values)
            present = set(values)
            dels = rng.sample(values, rng.randint(0, n)) if n else []
            budget = n - len(dels)
            while budget > 0 and rng.random() < 0.5:
                if dels and rng.random() < 0.5:
                    dels.append(rng.choice(dels))
                else:
                    absent = rng.choice(pool)
                    while absent in present:
                        absent = rng.choice(pool)
                    dels.append(absent)
                budget -= 1
            rng.shuffle(dels)
            kind = rng.choice(("list", "tuple", "set", "iter"))
            checked += self.check_base(solution, tree, dels, kind)
            checked += self.check_level_helpers(solution, tree, rng.random() < 0.5)

            m = rng.randint(0, 20)
            leaf_tree = random_shape(rng, [rng.randint(1, 3) for _ in range(m)])
            m = rng.randint(0, 20)
            prune_tree = random_shape(rng, [rng.randint(0, 1) for _ in range(m)])
            bst = bst_from(rng.sample(range(-30, 31), rng.randint(0, 25)))
            low = rng.randint(-35, 35)
            high = rng.randint(low, 36)
            checked += self.check_variants(
                solution, (leaf_tree, rng.randint(1, 3)), prune_tree, (bst, low, high)
            )


if __name__ == "__main__":
    unittest.main()
