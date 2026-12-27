"""Tries every subset of edges and keeps the cheapest one after which the root reaches no original leaf."""
from __future__ import annotations

import math
import random
import unittest

SEED = 20261211


def subtree(kids, top):
    """Return the (parent, child, weight) edges and the original leaves at or below top."""
    edges, leaves, stack = [], set(), [top]
    while stack:
        v = stack.pop()
        if not kids.get(v):
            leaves.add(v)
        for c, w in kids.get(v, []):
            edges.append((v, c, w))
            stack.append(c)
    return edges, leaves


def reachable(kids, top, removed):
    """Return every node that top still reaches when the (parent, child) pairs in removed are deleted."""
    seen, stack = set(), [top]
    while stack:
        v = stack.pop()
        seen.add(v)
        stack.extend(c for c, _ in kids.get(v, []) if (v, c) not in removed)
    return seen


def oracle_search(kids, top):
    """Try every subset of edges below top. Return (cheapest cost, region).

    A subset is valid when top reaches no original leaf after its edges are deleted. The region
    is the set of nodes top still reaches under a cheapest valid subset, and among cheapest
    subsets the smallest region is kept. The region is None for an empty tree and when no subset
    is valid, which happens only when top is itself a leaf.
    """
    if top is None:
        return 0, None
    edges, leaves = subtree(kids, top)
    best, region = math.inf, None
    for mask in range(1 << len(edges)):
        removed, cost = set(), 0
        for i, (p, c, w) in enumerate(edges):
            if mask >> i & 1:
                removed.add((p, c))
                cost += w
        if cost > best:
            continue
        seen = reachable(kids, top, removed)
        if seen & leaves:
            continue
        if cost < best or len(seen) < len(region):
            best, region = cost, seen
    return best, region


def oracle_cost(kids, top):
    """Cheapest total weight of a valid subset, by the exhaustive search above."""
    return oracle_search(kids, top)[0]


def oracle_cut_set(kids, top):
    """Expected (parent, child) pairs from min_cut_edges, sorted.

    The solution.py docstring for min_cut_edges says ties go to cutting the edge, and test_tie in
    test_solution.py pins that rule. With non-negative weights, that rule leaves the root the
    fewest reachable nodes among all cheapest cut sets, and it deletes only the edges that leave
    that region. This oracle finds the region by brute force and returns those boundary edges.
    """
    _, region = oracle_search(kids, top)
    if region is None:
        return []
    edges, _ = subtree(kids, top)
    return sorted((p, c) for p, c, _ in edges if p in region and c not in region)


def random_binary(rng, n, lo, hi):
    """Random binary tree on 0..n-1 rooted at 0 as (parent, child, weight, side) rows."""
    rows, slots = [], [(0, "left"), (0, "right")]
    for v in range(1, n):
        p, side = slots.pop(rng.randrange(len(slots)))
        rows.append((p, v, rng.randint(lo, hi), side))
        slots += [(v, "left"), (v, "right")]
    return rows


def kids_of(rows):
    kids = {}
    for row in rows:
        kids.setdefault(row[0], []).append((row[1], row[2]))
    return kids


def to_nodes(solution, n, rows):
    """Build TreeNode objects by hand, so a lone child may sit on the right."""
    if n == 0:
        return None, []
    nodes = [solution.TreeNode(val=i) for i in range(n)]
    for p, c, w, side in rows:
        if side == "left":
            nodes[p].left, nodes[p].left_w = nodes[c], w
        else:
            nodes[p].right, nodes[p].right_w = nodes[c], w
    return nodes[0], nodes


def shape(root):
    """Map each reachable node value to (left value, left weight, right value, right weight)."""
    out, stack = {}, [root] if root is not None else []
    while stack:
        v = stack.pop()
        lv = (v.left.val, v.left_w) if v.left is not None else (None, None)
        rv = (v.right.val, v.right_w) if v.right is not None else (None, None)
        out[v.val] = lv + rv
        stack += [x for x in (v.left, v.right) if x is not None]
    return out


def expected_shape(n, edges, root):
    """First listed child goes left and the second goes right."""
    if n == 0:
        return {}
    slots = {v: [] for v in range(n)}
    for p, c, w in edges:
        slots[p].append((c, w))
    out = {}
    for v in range(n):
        s = slots[v] + [(None, None)] * (2 - len(slots[v]))
        out[v] = s[0] + s[1]
    reach, stack = set(), [root]
    while stack:
        v = stack.pop()
        reach.add(v)
        stack += [c for c, _ in slots[v]]
    return {v: out[v] for v in reach}


def relabel(rng, n, edges):
    """Rename nodes with a random permutation and shuffle the edge order. Returns (edges, root)."""
    perm = list(range(n))
    rng.shuffle(perm)
    out = [(perm[p], perm[c], w) for p, c, w in edges]
    rng.shuffle(out)
    return out, (perm[0] if n else 0)


class TreeCutDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def check_binary(n, rows, nonneg):
            nonlocal checked
            kids = kids_of(rows)
            top = 0 if n else None
            expected = oracle_cost(kids, top)
            root, nodes = to_nodes(solution, n, rows)
            got = solution.min_cut_cost_with_negatives(root)
            if got != expected:
                self.fail(f"with_negatives got {got} want {expected} seed {SEED} {(n, rows)!r}")
            checked += 1
            plain = [(p, c, w) for p, c, w, _ in rows]
            got = solution.min_cut_cost_nary(n, plain, allow_negative=True)
            if got != expected:
                self.fail(f"nary negative got {got} want {expected} seed {SEED} {(n, plain)!r}")
            checked += 1
            if not nonneg:
                return
            got = solution.min_cut_cost(root)
            if got != expected:
                self.fail(f"min_cut_cost got {got} want {expected} seed {SEED} {(n, rows)!r}")
            checked += 1
            got = solution.min_cut_cost_nary(n, plain)
            if got != expected:
                self.fail(f"nary got {got} want {expected} seed {SEED} {(n, plain)!r}")
            checked += 1
            cost, cuts = solution.min_cut_edges(root)
            if cost != expected:
                self.fail(f"min_cut_edges cost {cost} want {expected} seed {SEED} {(n, rows)!r}")
            checked += 1
            real = {}
            for p, c, w, side in rows:
                real[(id(nodes[p]), id(nodes[c]))] = (p, c, w)
            pairs = []
            for p, c in cuts:
                key = (id(p), id(c))
                if key not in real:
                    self.fail(f"min_cut_edges returned a non-edge seed {SEED} {(n, rows)!r}")
                pairs.append(real[key])
            if cost != math.inf and sum(w for _, _, w in pairs) != cost:
                self.fail(f"min_cut_edges weights do not sum to cost seed {SEED} {(n, rows)!r}")
            removed = {(p, c) for p, c, _ in pairs}
            if len(removed) != len(pairs):
                self.fail(f"min_cut_edges repeats an edge seed {SEED} {(n, rows)!r}")
            if top is not None and cost != math.inf and reachable(kids, top, removed) & subtree(kids, top)[1]:
                self.fail(f"min_cut_edges leaves a leaf reachable seed {SEED} {(n, rows)!r}")
            want = oracle_cut_set(kids, top)
            if sorted((p, c) for p, c, _ in pairs) != want:
                self.fail(f"min_cut_edges cut set {sorted((p, c) for p, c, _ in pairs)} "
                          f"want {want} seed {SEED} {(n, rows)!r}")
            checked += 1

        def check_nary(n, edges, root, nonneg):
            nonlocal checked
            kids = {}
            for p, c, w in edges:
                kids.setdefault(p, []).append((c, w))
            expected = oracle_cost(kids, root if n else None)
            args = (n, edges) if root == 0 else (n, edges, root)
            got = solution.min_cut_cost_nary(*args, allow_negative=True)
            if got != expected:
                self.fail(f"nary negative got {got} want {expected} seed {SEED} {(n, edges, root)!r}")
            checked += 1
            if nonneg:
                got = solution.min_cut_cost_nary(*args)
                if got != expected:
                    self.fail(f"nary got {got} want {expected} seed {SEED} {(n, edges, root)!r}")
                checked += 1

        def check_build(n, edges, root):
            nonlocal checked
            built = solution.build_tree(n, edges, root=root) if root else solution.build_tree(n, edges)
            if n == 0:
                self.assertIsNone(built)
            elif shape(built) != expected_shape(n, edges, root):
                self.fail(f"build_tree shape seed {SEED} {(n, edges, root)!r}")
            checked += 1

        # Hand-picked edge samples: empty, single node, the question's examples, a lone right
        # child, ties, zero weights, equal weights, and weights at the 32-bit bound.
        big = 2**31 - 1
        samples = [
            (0, [], True),
            (1, [], True),
            (2, [(0, 1, 7, "left")], True),
            (2, [(0, 1, 7, "right")], True),
            (2, [(0, 1, 0, "right")], True),
            (3, [(0, 1, 3, "left"), (0, 2, 5, "right")], True),
            (5, [(0, 1, 10, "left"), (1, 2, 2, "left"), (1, 3, 4, "right")], True),
            (4, [(0, 1, 6, "right"), (1, 2, 2, "left"), (1, 3, 4, "right")], True),
            (3, [(0, 1, 4, "left"), (1, 2, 4, "right")], True),
            (5, [(0, 1, 2, "left"), (0, 2, 2, "right"), (1, 3, 2, "right"), (2, 4, 2, "left")], True),
            (4, [(0, 1, 0, "left"), (1, 2, 5, "left"), (1, 3, 5, "right")], True),
            (4, [(0, 1, 0, "left"), (0, 2, 0, "right"), (1, 3, 0, "right")], True),
            (2, [(0, 1, big, "left")], True),
            (3, [(0, 1, 2**30, "left"), (0, 2, 2**30 - 1, "right")], True),
            (3, [(0, 1, big - 1, "right"), (1, 2, 1, "right")], True),
            (3, [(0, 1, -1, "left"), (1, 2, -1, "left")], False),
            (4, [(0, 1, 5, "left"), (1, 2, -3, "left"), (1, 3, 2, "right")], False),
            (4, [(0, 1, 0, "right"), (1, 2, -5, "left"), (1, 3, 4, "right")], False),
            (3, [(0, 1, -(2**30), "left"), (1, 2, -(2**30), "right")], False),
            (3, [(0, 1, -2, "left"), (0, 2, -2, "right")], False),
        ]
        for n, rows, nonneg in samples:
            check_binary(n, rows, nonneg)

        self.assertEqual(solution.min_cut_cost(None), 0)
        self.assertEqual(solution.min_cut_edges(None), (0, []))
        self.assertEqual(solution.min_cut_edges(solution.TreeNode(val=0)), (math.inf, []))
        self.assertEqual(solution.min_cut_cost_nary(1, []), math.inf)
        self.assertEqual(solution.min_cut_cost_nary(1, [], allow_negative=True), math.inf)
        checked += 5

        check_nary(6, [(0, i, i) for i in range(1, 6)], 0, True)
        check_nary(4, [(3, 0, 4), (3, 1, 2), (1, 2, 1)], 3, True)
        check_nary(5, [(2, 4, -1), (4, 0, -1), (4, 1, 3), (2, 3, 0)], 2, False)
        check_nary(3, [(1, 0, 1), (1, 2, 1)], 1, True)

        check_build(0, [], 0)
        check_build(3, [(0, 2, 5), (0, 1, 3)], 0)
        check_build(3, [(2, 0, 1), (0, 1, 9)], 2)
        for bad in ([(0, 1, 1), (0, 2, 1), (0, 3, 1)], [(1, 0, 4), (1, 2, 4), (1, 3, 4)]):
            with self.assertRaises(ValueError):
                solution.build_tree(4, bad, root=bad[0][0])
            checked += 1

        while checked < 500:
            kind = rng.randrange(4)
            if kind == 0:
                n = rng.randint(1, 12)
                check_binary(n, random_binary(rng, n, 0, rng.choice([0, 2, 9])), True)
            elif kind == 1:
                n = rng.randint(1, 12)
                check_binary(n, random_binary(rng, n, -6, 6), False)
            elif kind == 2:
                n = rng.randint(1, 11)
                nonneg = rng.random() < 0.5
                lo, hi = (0, 8) if nonneg else (-5, 7)
                base = [(rng.randrange(v), v, rng.randint(lo, hi)) for v in range(1, n)]
                edges, root = relabel(rng, n, base)
                check_nary(n, edges, root, nonneg)
            else:
                n = rng.randint(0, 10)
                rows = random_binary(rng, n, -3, 9) if n else []
                edges, root = relabel(rng, n, [(p, c, w) for p, c, w, _ in rows])
                check_build(n, edges, root)


if __name__ == "__main__":
    unittest.main()
