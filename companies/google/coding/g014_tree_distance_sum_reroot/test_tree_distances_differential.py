"""All-pairs distances on small trees, including a one-node tree."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle(n, edges):
    if n <= 0:
        return []
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    ans = []
    for src in range(n):
        dist = {src: 0}
        q = [src]
        for u in q:
            for v, w in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + w
                    q.append(v)
        ans.append(sum(dist[i] for i in range(n)))
    return ans


def _tree(rng, n):
    edges = []
    for v in range(1, n):
        u = rng.randrange(v)
        w = rng.choice((-2, -1, 1, 2, 5))
        edges.append((u, v, w))
    return edges


class TreeDistanceDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        for n, edges in ((0, []), (1, []), (2, [(0, 1, 3)])):
            self.assertEqual(solution.sum_of_distances_weighted(n, edges), oracle(n, edges))
            checked += 1
        while checked < 500:
            n = rng.randint(1, 7)
            edges = _tree(rng, n)
            if solution.sum_of_distances_weighted(n, edges) != oracle(n, edges):
                self.fail(f"weighted seed {SEED} {(n, edges)}")
            unit = [(u, v) for u, v, _ in edges]
            if solution.sum_of_distances(n, unit) != oracle(n, [(u, v, 1) for u, v in unit]):
                self.fail(f"unit seed {SEED} {(n, unit)}")
            checked += 2


if __name__ == "__main__":
    unittest.main()
