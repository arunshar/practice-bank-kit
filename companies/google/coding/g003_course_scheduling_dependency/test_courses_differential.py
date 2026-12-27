"""Brute-force checks for course order, damage spread and sequence merges."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _cycle(n, edges):
    color = [0] * n
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)

    def walk(u):
        color[u] = 1
        for v in adj[u]:
            if color[v] == 1 or (color[v] == 0 and walk(v)):
                return True
        color[u] = 2
        return False

    return any(color[i] == 0 and walk(i) for i in range(n))


def _valid_order(n, prereqs, order):
    return sorted(order) == list(range(n)) and all(
        order.index(p) < order.index(c) for c, p in prereqs
    )


def oracle_levels(n, prereqs):
    if n == 0:
        return []
    edges = [(p, c) for c, p in prereqs]
    if _cycle(n, edges):
        return []
    preds = [[] for _ in range(n)]
    for c, p in prereqs:
        preds[c].append(p)
    depth = [-1] * n

    def sem(c):
        if depth[c] >= 0:
            return depth[c]
        depth[c] = 0 if not preds[c] else 1 + max(sem(p) for p in preds[c])
        return depth[c]

    buckets = {}
    for c in range(n):
        buckets.setdefault(sem(c), []).append(c)
    return [sorted(buckets[i]) for i in range(max(buckets) + 1)]


def oracle_bad(n, edges, damaged):
    bad = set(damaged)
    changed = True
    while changed:
        changed = False
        for u, v in edges:
            if u in bad and v not in bad:
                bad.add(v)
                changed = True
    return bad


def oracle_merge(sequences):
    first = {}
    for seq in sequences:
        for x in seq:
            if x not in first:
                first[x] = len(first)
    nodes = list(first)
    edges = []
    for seq in sequences:
        for x, y in zip(seq, seq[1:]):
            if x == y:
                return None
            edges.append((first[x], first[y]))
    if _cycle(len(nodes), edges):
        return None
    preds = [[] for _ in nodes]
    indeg = [0] * len(nodes)
    for u, v in edges:
        preds[v].append(u)
        indeg[v] += 1
    ready = sorted(i for i in range(len(nodes)) if indeg[i] == 0)
    out = []
    indeg = indeg[:]
    adj = [[] for _ in nodes]
    for u, v in edges:
        adj[u].append(v)
    indeg = [0] * len(nodes)
    for u, v in edges:
        indeg[v] += 1
    ready = [i for i in range(len(nodes)) if indeg[i] == 0]
    ready.sort()
    while ready:
        u = ready.pop(0)
        out.append(nodes[u])
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
                ready.sort()
    return out


class CoursesDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        samples = [
            (0, []),
            (1, []),
            (3, [(1, 0), (2, 1), (0, 2)]),
            (4, [(1, 0), (2, 0), (3, 1), (3, 2)]),
            (3, [(0, 0)]),
            (2, []),
        ]
        for n, pre in samples:
            order = solution.find_order(n, pre)
            if n == 0:
                self.assertEqual(order, [])
            elif _cycle(n, [(p, c) for c, p in pre]):
                self.assertEqual(order, [])
                self.assertFalse(solution.can_finish(n, pre))
            else:
                self.assertTrue(_valid_order(n, pre, order))
                self.assertTrue(solution.can_finish(n, pre))
            self.assertEqual(solution.find_order_levels(n, pre), oracle_levels(n, pre))
            checked += 2
        while checked < 500:
            n = rng.randint(0, 6)
            pre = []
            for _ in range(rng.randint(0, n)):
                if n == 0:
                    break
                pre.append((rng.randrange(n), rng.randrange(n)))
            edges = [(p, c) for c, p in pre]
            cyc = n > 0 and _cycle(n, edges)
            order = solution.find_order(n, pre)
            if cyc or n == 0:
                if order != []:
                    self.fail(f"find_order seed {SEED} expected empty {(n, pre)} got {order}")
            elif not _valid_order(n, pre, order):
                self.fail(f"find_order seed {SEED} invalid {(n, pre)} {order}")
            if solution.can_finish(n, pre) != (n == 0 or not cyc):
                self.fail(f"can_finish seed {SEED} {(n, pre)}")
            if solution.find_order_levels(n, pre) != oracle_levels(n, pre):
                self.fail(f"levels seed {SEED} {(n, pre)}")
            damaged = [rng.randrange(n) for _ in range(rng.randint(0, min(2, n)))] if n else []
            graph = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, n))] if n else []
            if n and solution.unusable_nodes(n, graph, damaged) != oracle_bad(n, graph, damaged):
                self.fail(f"unusable seed {SEED} {(n, graph, damaged)}")
            seqs = []
            alphabet = list("abcd")[: rng.randint(0, 4)]
            for _ in range(rng.randint(0, 3)):
                seqs.append([rng.choice(alphabet or ["a"]) for _ in range(rng.randint(0, 4))])
            got = solution.merge_order(*seqs)
            want = oracle_merge(seqs)
            if (got is None) != (want is None):
                self.fail(f"merge_order seed {SEED} {seqs} got {got} want {want}")
            if got is not None:
                for seq in seqs:
                    pos = {x: i for i, x in enumerate(got)}
                    for x, y in zip(seq, seq[1:]):
                        if pos[x] >= pos[y]:
                            self.fail(f"merge_order order seed {SEED} {seqs} {got}")
            checked += 5


if __name__ == "__main__":
    unittest.main()
