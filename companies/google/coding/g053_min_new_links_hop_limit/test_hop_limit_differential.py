"""Try every set of missing links by size and simulate hop-limited spread to find the fewest new links."""
from __future__ import annotations

import random
import unittest
from itertools import combinations

SEED = 20261211


def oracle_edges(n, connections):
    """Distinct undirected links as (small, large), or ValueError for a bad label or a negative n."""
    if n < 0:
        raise ValueError("negative n")
    out = set()
    for u, v in connections:
        if u < 1 or u > n or v < 1 or v > n:
            raise ValueError("label out of range")
        if u != v:
            out.add((u, v) if u < v else (v, u))
    return out


def _neighbors(n, links):
    nbrs = {i: set() for i in range(1, n + 1)}
    for u, v in links:
        nbrs[u].add(v)
        nbrs[v].add(u)
    return nbrs


def _all_within(n, links, ttl):
    """Spread a message from every machine for ttl hops (None means until it stops) and check it reaches all."""
    nbrs = _neighbors(n, links)
    for s in range(1, n + 1):
        reach = {s}
        hops = 0
        while ttl is None or hops < ttl:
            grown = set(reach)
            for u in reach:
                grown |= nbrs[u]
            if grown == reach:
                break
            reach = grown
            hops += 1
        if len(reach) < n:
            return False
    return True


_CACHE: dict = {}


def oracle_min_links(n, connections, ttl):
    """Smallest number of added links that puts every pair within ttl hops, by trying subsets in size order."""
    have = oracle_edges(n, connections)
    if n <= 1:
        return 0
    if ttl is not None and ttl < 1:
        raise ValueError("ttl below 1")
    key = (n, frozenset(have), ttl)
    if key in _CACHE:
        return _CACHE[key]
    missing = [p for p in combinations(range(1, n + 1), 2) if p not in have]
    for k in range(len(missing) + 1):
        for extra in combinations(missing, k):
            if _all_within(n, list(have) + list(extra), ttl):
                _CACHE[key] = k
                return k
    raise AssertionError("the complete graph always works")


def oracle_components_minus_one(n, connections):
    """Count connected groups by flood fill and subtract one."""
    have = oracle_edges(n, connections)
    if n <= 1:
        return 0
    nbrs = _neighbors(n, have)
    seen = set()
    groups = 0
    for s in range(1, n + 1):
        if s in seen:
            continue
        groups += 1
        stack = [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            for w in nbrs[u]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
    return groups - 1


def oracle_missing_pairs(n, connections):
    """Count every pair of machines that has no direct link."""
    have = oracle_edges(n, connections)
    return sum(1 for p in combinations(range(1, n + 1), 2) if p not in have)


def hub_plan_problem(n, connections, plan):
    """Return a message if plan is not 'link one highest-degree machine to every machine it does not touch'."""
    have = oracle_edges(n, connections)
    if n <= 1:
        return None if plan == [] else "plan must be empty for n <= 1"
    if not isinstance(plan, list):
        return "plan must be a list"
    for e in plan:
        if not (isinstance(e, tuple) and len(e) == 2 and 1 <= e[0] < e[1] <= n):
            return f"bad edge {e!r}"
        if e in have:
            return f"edge {e!r} already exists"
    if len(set(plan)) != len(plan):
        return "duplicate edge in plan"
    nbrs = _neighbors(n, have)
    max_deg = max(len(nbrs[x]) for x in range(1, n + 1))
    if not plan:
        return None if max_deg == n - 1 else "empty plan but no machine touches all others"
    hubs = set(plan[0])
    for e in plan[1:]:
        hubs &= set(e)
    for h in sorted(hubs):
        want = {(min(h, x), max(h, x)) for x in range(1, n + 1) if x != h and x not in nbrs[h]}
        if len(nbrs[h]) == max_deg and set(plan) == want:
            return None
    return "plan is not a full hub plan around a highest-degree machine"


class UnionFindModel:
    """A list of Python sets, one per group."""

    def __init__(self, n):
        self.groups = [{i} for i in range(1, n + 1)]

    def group_of(self, x):
        for g in self.groups:
            if x in g:
                return g
        raise AssertionError(x)

    def union(self, a, b):
        ga, gb = self.group_of(a), self.group_of(b)
        if ga is gb:
            return False
        self.groups.remove(gb)
        ga |= gb
        return True


def random_connections(rng, n):
    pairs = list(combinations(range(1, n + 1), 2))
    p = rng.choice([0.0, 0.2, 0.4, 0.6, 0.9])
    conns = [list(e) if rng.random() < 0.5 else [e[1], e[0]] for e in pairs if rng.random() < p]
    if n >= 1 and rng.random() < 0.3:
        v = rng.randint(1, n)
        conns.append([v, v])
    if conns and rng.random() < 0.3:
        u, v = rng.choice(conns)
        conns.append([v, u])
    if conns and rng.random() < 0.2:
        conns.append(list(rng.choice(conns)))
    if rng.random() < 0.3:
        conns = [tuple(c) for c in conns]
    rng.shuffle(conns)
    return conns


class HopLimitDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(label, got, want, inp):
            nonlocal checked
            if got != want:
                self.fail(f"{label} got {got!r} want {want!r} seed {SEED} {inp!r}")
            checked += 1

        # Invalid labels and a negative n raise ValueError in every function that reads links.
        bad_inputs = [(3, [[1, 4]]), (3, [[0, 2]]), (2, [[-1, 1]]), (0, [[1, 1]]), (-1, [])]
        for n, conns in bad_inputs:
            for name, call in [
                ("normalize_edges", lambda: solution.normalize_edges(n, conns)),
                ("min_links_unlimited", lambda: solution.min_links_unlimited(n, conns)),
                ("min_links_ttl_one", lambda: solution.min_links_ttl_one(n, conns)),
                ("min_new_links", lambda: solution.min_new_links(n, conns)),
                ("min_new_links ttl 1", lambda: solution.min_new_links(n, conns, 1)),
                ("min_new_links ttl 2", lambda: solution.min_new_links(n, conns, 2)),
                ("hub_upper_bound", lambda: solution.hub_upper_bound(n, conns)),
                ("min_new_links_exact", lambda: solution.min_new_links_exact(n, conns, 2)),
            ]:
                with self.assertRaises(ValueError, msg=f"{name} seed {SEED} {(n, conns)!r}"):
                    call()
                checked += 1

        # ttl below 1 with two or more machines raises ValueError, and n <= 1 always gives 0.
        for n, conns, ttl in [(2, [], 0), (3, [[1, 2]], 0), (4, [[1, 2], [3, 4]], -2), (5, [], -1)]:
            with self.assertRaises(ValueError, msg=f"min_new_links seed {SEED} {(n, conns, ttl)!r}"):
                solution.min_new_links(n, conns, ttl)
            with self.assertRaises(ValueError, msg=f"exact seed {SEED} {(n, conns, ttl)!r}"):
                solution.min_new_links_exact(n, conns, ttl)
            checked += 2
        for n, conns in [(0, []), (1, []), (1, [[1, 1]]), (1, [(1, 1), [1, 1]])]:
            for ttl in (None, -3, 0, 1, 2, 5):
                same("min_new_links small n", solution.min_new_links(n, conns, ttl), 0, (n, conns, ttl))
            same("unlimited small n", solution.min_links_unlimited(n, conns), 0, (n, conns))
            same("ttl one small n", solution.min_links_ttl_one(n, conns), 0, (n, conns))
            same("normalize small n", solution.normalize_edges(n, conns), set(), (n, conns))
            same("hub small n", solution.hub_upper_bound(n, conns), [], (n, conns))

        # Hand-picked graphs: the two worked examples, empty, complete, paths, a cycle,
        # a star, disconnected groups, only self-loops, duplicates, and the hub overshoot case.
        samples = [
            (4, [[1, 2], [2, 3]]),
            (2, []),
            (2, [[2, 1], [1, 2]]),
            (5, []),
            (5, [list(p) for p in combinations(range(1, 6), 2)]),
            (4, [[1, 2], [2, 3], [3, 4]]),
            (5, [[1, 2], [2, 3], [3, 4], [4, 5], [5, 1]]),
            (5, [[3, 1], [3, 2], [3, 4], [3, 5]]),
            (5, [[1, 2], [3, 4]]),
            (3, [[1, 1], [2, 2], [3, 3]]),
            (3, [[1, 2], [2, 1], [1, 2], [3, 3], [2, 3]]),
            (6, [[1, 3], [1, 5], [2, 3], [2, 4], [2, 5], [3, 4], [4, 6]]),
            (6, [[1, 2], [2, 3], [3, 4], [4, 5], [5, 6]]),
            (6, [[1, 2], [2, 3], [3, 1], [4, 5], [5, 6], [6, 4]]),
        ]

        def compare_graph(n, conns, ttls):
            nonlocal checked
            same("normalize_edges", solution.normalize_edges(n, conns), oracle_edges(n, conns), (n, conns))
            same("normalize_edges iter", solution.normalize_edges(n, iter(conns)), oracle_edges(n, conns),
                 (n, conns))
            unlimited = oracle_min_links(n, conns, None)
            same("oracle cross check", oracle_components_minus_one(n, conns), unlimited, (n, conns))
            same("min_links_unlimited", solution.min_links_unlimited(n, conns), unlimited, (n, conns))
            same("min_new_links None", solution.min_new_links(n, conns), unlimited, (n, conns))
            same("min_new_links None iter", solution.min_new_links(n, iter(conns), None), unlimited, (n, conns))
            one = oracle_min_links(n, conns, 1)
            same("oracle cross check ttl 1", oracle_missing_pairs(n, conns), one, (n, conns))
            same("min_links_ttl_one", solution.min_links_ttl_one(n, conns), one, (n, conns))
            plan = solution.hub_upper_bound(n, conns)
            problem = hub_plan_problem(n, conns, plan)
            if problem is not None:
                self.fail(f"hub_upper_bound {problem}: got {plan!r} seed {SEED} {(n, conns)!r}")
            checked += 1
            two = oracle_min_links(n, conns, 2)
            if len(plan) < two:
                self.fail(f"hub_upper_bound shorter than optimum {two}: {plan!r} seed {SEED} {(n, conns)!r}")
            if not _all_within(n, list(oracle_edges(n, conns)) + plan, 2):
                self.fail(f"hub_upper_bound leaves a pair beyond 2 hops: {plan!r} seed {SEED} {(n, conns)!r}")
            for ttl in ttls:
                want = oracle_min_links(n, conns, ttl)
                same("min_new_links", solution.min_new_links(n, conns, ttl), want, (n, conns, ttl))
                same("min_new_links_exact", solution.min_new_links_exact(n, conns, ttl), want, (n, conns, ttl))

        for n, conns in samples:
            compare_graph(n, conns, range(1, n + 2))

        # A medium graph for the closed-form variants, checked by flood fill and pair counting.
        n = 300
        conns = [[rng.randint(1, n), rng.randint(1, n)] for _ in range(450)]
        conns += [[v, u] for u, v in conns[:40]]
        same("normalize_edges medium", solution.normalize_edges(n, conns), oracle_edges(n, conns), n)
        comp = oracle_components_minus_one(n, conns)
        same("min_links_unlimited medium", solution.min_links_unlimited(n, conns), comp, n)
        for ttl in (None, n - 1, n + 7):
            same("min_new_links medium", solution.min_new_links(n, conns, ttl), comp, (n, ttl))
        pairs = oracle_missing_pairs(n, conns)
        same("min_links_ttl_one medium", solution.min_links_ttl_one(n, conns), pairs, n)
        same("min_new_links medium ttl 1", solution.min_new_links(n, conns, 1), pairs, n)
        plan = solution.hub_upper_bound(n, conns)
        problem = hub_plan_problem(n, conns, plan)
        if problem is not None:
            self.fail(f"hub_upper_bound medium {problem} seed {SEED}")
        checked += 1

        # UnionFind against a list of sets, with random unions and finds.
        for n in (1, 2, 5, 9):
            uf = solution.UnionFind(n)
            model = UnionFindModel(n)
            same("UnionFind components start", uf.components, n, n)
            ops = []
            for _ in range(25):
                a, b = rng.randint(1, n), rng.randint(1, n)
                ops.append((a, b))
                same("UnionFind union", uf.union(a, b), model.union(a, b), (n, ops))
                same("UnionFind components", uf.components, len(model.groups), (n, ops))
                x, y = rng.randint(1, n), rng.randint(1, n)
                rx = uf.find(x)
                if rx not in model.group_of(x):
                    self.fail(f"UnionFind find({x}) = {rx} is outside its group seed {SEED} {(n, ops)!r}")
                same("UnionFind same group", uf.find(x) == uf.find(y), model.group_of(x) is model.group_of(y),
                     (n, ops, x, y))

        # Random small graphs with every ttl from 1 to n + 1 and no limit.
        while checked < 3000:
            n = rng.choice([2, 3, 4, 4, 5, 5, 5, 6])
            conns = random_connections(rng, n)
            compare_graph(n, conns, range(1, n + 2))


if __name__ == "__main__":
    unittest.main()
