"""Try every simple path, or every short walk when zero weights appear, and keep the smallest product."""
from __future__ import annotations

import itertools
import math
import random
import unittest

SEED = 20261211
PRIMES = (2, 3, 7, 13, 97, 1009, 10 ** 9 + 7)
REAL_WEIGHTS = (1.0, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.75, 10.0)


def _arcs(edges, undirected=False):
    """Map each ordered pair (u, v) to the weights of the edges that go from u to v."""
    arcs = {}
    for u, v, w in edges:
        arcs.setdefault((u, v), []).append(w)
        if undirected:
            arcs.setdefault((v, u), []).append(w)
    return arcs


def _vertex_sequences(n, s, t):
    """Yield every list of distinct vertices that starts at s and ends at t."""
    if s == t:
        yield [s]
        return
    others = [x for x in range(n) if x not in (s, t)]
    for k in range(len(others) + 1):
        for middle in itertools.permutations(others, k):
            yield [s, *middle, t]


def sequence_cost(path, arcs):
    """Product of the cheapest edge for each step of path, or None if a step has no edge."""
    cost = 1
    for a, b in zip(path, path[1:]):
        if (a, b) not in arcs:
            return None
        cost *= min(arcs[(a, b)])
    return cost


def oracle_simple(n, edges, s, t, undirected=False):
    """Smallest product over every simple s-to-t path, or -1 when there is none.

    Every weight is at least 1, so walking around a cycle multiplies the cost by at
    least 1 and never helps. The empty path [s] costs 1 when s equals t.
    """
    arcs = _arcs(edges, undirected)
    costs = [c for c in (sequence_cost(p, arcs) for p in _vertex_sequences(n, s, t)) if c is not None]
    return min(costs) if costs else -1


def oracle_walks(n, edges, s, t):
    """Smallest product over every s-to-t walk with at most 2n edges, or -1 when there is none.

    Weights are integers of at least 0. A walk through a zero edge needs at most n - 1 steps
    to reach it and at most n - 1 steps after it, and with no zero edge a simple path is
    cheapest, so 2n edges are always enough. Each layer keeps every product it can reach.
    """
    layer = {s: {1}}
    seen_at_t = set(layer.get(t, ()))
    for _ in range(2 * n):
        nxt = {}
        for u, v, w in edges:
            if u in layer:
                nxt.setdefault(v, set()).update(p * w for p in layer[u])
        layer = nxt
        seen_at_t |= layer.get(t, set())
    return min(seen_at_t) if seen_at_t else -1


def practice_text(n, edges, s, t):
    lines = [f"{n} {len(edges)} {s} {t}"] + [f"{u} {v} {w}" for u, v, w in edges]
    return "\n".join(lines) + "\n"


def random_edges(rng, n, m, weights):
    return [(rng.randrange(n), rng.randrange(n), rng.choice(weights)) for _ in range(m)]


class MinProductDifferential(unittest.TestCase):
    def check_positive(self, solution, n, edges, s, t, mod):
        """Compare every exact-integer API on one graph with weights from 1 to 10."""
        case = (n, edges, s, t)
        expected = oracle_simple(n, edges, s, t)
        expected_und = oracle_simple(n, edges, s, t, undirected=True)
        if solution.min_product_path(n, list(edges), s, t) != expected:
            self.fail(f"min_product_path seed {SEED} {case!r} expected {expected}")
        if solution.min_product_path_undirected(n, list(edges), s, t) != expected_und:
            self.fail(f"min_product_path_undirected seed {SEED} {case!r} expected {expected_und}")
        for undirected, want in ((False, expected), (True, expected_und)):
            got = solution.min_product_path_with_route(n, list(edges), s, t, undirected=undirected)
            cost, path = got
            if want == -1:
                ok = cost == -1 and list(path) == []
            else:
                path = list(path)
                ok = (
                    cost == want
                    and len(path) >= 1
                    and path[0] == s
                    and path[-1] == t
                    and all(0 <= x < n for x in path)
                    and sequence_cost(path, _arcs(edges, undirected)) == want
                )
            if not ok:
                self.fail(
                    f"min_product_path_with_route undirected={undirected} seed {SEED} {case!r} "
                    f"expected cost {want} got {got!r}"
                )
        want_mod = -1 if expected == -1 else expected % solution.MOD
        if solution.min_product_path_mod(n, list(edges), s, t) != want_mod:
            self.fail(f"min_product_path_mod seed {SEED} {case!r} expected {want_mod}")
        want_mod = -1 if expected == -1 else expected % mod
        if solution.min_product_path_mod(n, list(edges), s, t, mod) != want_mod:
            self.fail(f"min_product_path_mod mod={mod} seed {SEED} {case!r} expected {want_mod}")
        text = practice_text(n, edges, s, t)
        if solution.solve(text) != str(expected):
            self.fail(f"solve seed {SEED} {text!r} expected {expected}")
        return 7

    def check_log(self, solution, n, edges, s, t):
        """Compare the real-weight API with a float product over every simple path."""
        expected = oracle_simple(n, edges, s, t)
        got = solution.min_product_path_log(n, list(edges), s, t)
        if expected == -1:
            ok = got == -1.0
        else:
            ok = math.isclose(got, expected, rel_tol=1e-9)
        if not ok:
            self.fail(f"min_product_path_log seed {SEED} {(n, edges, s, t)!r} expected {expected} got {got}")
        return 1

    def check_zeros(self, solution, n, edges, s, t):
        """Compare the zero-weight API with the bounded walk search."""
        expected = oracle_walks(n, edges, s, t)
        got = solution.min_product_path_with_zeros(n, list(edges), s, t)
        if got != expected:
            self.fail(f"min_product_path_with_zeros seed {SEED} {(n, edges, s, t)!r} expected {expected} got {got}")
        return 1

    def expect(self, label, got, want, case):
        if got != want:
            self.fail(f"{label} seed {SEED} {case!r} expected {want!r} got {got!r}")

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        self.expect("MOD", solution.MOD, 10 ** 9 + 7, "the module constant")

        # Hand-picked graphs with weights from 1 to 10, with the answer worked out by hand.
        positive_samples = [
            (4, [(0, 1, 2), (1, 3, 3), (0, 2, 3), (2, 3, 3)], 0, 3, 6),
            (3, [(0, 1, 5)], 0, 2, -1),
            (1, [], 0, 0, 1),
            (2, [], 0, 1, -1),
            (2, [], 1, 1, 1),
            (1, [(0, 0, 3)], 0, 0, 1),
            (2, [(0, 0, 1), (0, 1, 4)], 0, 0, 1),
            (2, [(1, 0, 2)], 0, 1, -1),
            (2, [(0, 1, 9), (0, 1, 2), (0, 1, 5)], 0, 1, 2),
            (4, [(0, 3, 9), (0, 1, 2), (1, 2, 2), (2, 3, 2)], 0, 3, 8),
            (5, [(0, 1, 1), (1, 2, 1), (2, 3, 10), (0, 4, 5), (4, 3, 5)], 0, 3, 10),
            (3, [(0, 1, 1), (1, 2, 1), (0, 2, 1)], 0, 2, 1),
            (3, [(0, 1, 2), (1, 0, 1), (1, 2, 3), (2, 0, 1)], 0, 2, 6),
            (4, [(0, 1, 3), (1, 0, 3), (2, 3, 2)], 0, 3, -1),
            (4, [(0, 3, 10), (0, 1, 1), (1, 2, 2), (2, 3, 3)], 0, 3, 6),
            (3, [(0, 1, 10), (1, 2, 10), (0, 2, 10)], 0, 2, 10),
        ]
        for n, edges, s, t, hand in positive_samples:
            self.assertEqual(oracle_simple(n, edges, s, t), hand, (n, edges, s, t))
            checked += self.check_positive(solution, n, edges, s, t, rng.choice(PRIMES))
            checked += self.check_log(solution, n, [(u, v, float(w)) for u, v, w in edges], s, t)
            checked += self.check_zeros(solution, n, edges, s, t)

        # The near tie 1000 against 1024: the residues mod 1009 are 1000 and 15, so the
        # minimum must be chosen on the true product.
        tie = [(0, 1, 10), (1, 2, 10), (2, 12, 10), (0, 3, 2)]
        tie += [(i, i + 1, 2) for i in range(3, 11)] + [(11, 12, 2)]
        case = (13, tie, 0, 12)
        self.expect("min_product_path", solution.min_product_path(13, tie, 0, 12), 1000, case)
        self.expect("min_product_path_mod 1009", solution.min_product_path_mod(13, tie, 0, 12, 1009), 1000, case)
        self.expect("solve", solution.solve(practice_text(*case)), "1000", case)
        checked += 3

        # The largest values: a chain of 200 vertices with weight 10 costs exactly 10**199.
        n = 200
        chain = [(i, i + 1, 10) for i in range(n - 1)]
        reverse_chain = [(i + 1, i, 10) for i in range(n - 1)]
        ones = [(i, i + 1, 1) for i in range(n - 1)]
        case = "chain 0 -> 1 -> ... -> 199 with weight 10, s=0, t=199"
        rcase = "chain 199 -> 198 -> ... -> 0 with weight 10, s=0, t=199"
        self.expect("min_product_path", solution.min_product_path(n, chain, 0, n - 1), 10 ** 199, case)
        self.expect(
            "min_product_path_with_route",
            solution.min_product_path_with_route(n, chain, 0, n - 1),
            (10 ** 199, list(range(n))),
            case,
        )
        self.expect("min_product_path", solution.min_product_path(n, reverse_chain, 0, n - 1), -1, rcase)
        self.expect(
            "min_product_path_undirected",
            solution.min_product_path_undirected(n, reverse_chain, 0, n - 1),
            10 ** 199,
            rcase,
        )
        self.expect(
            "min_product_path_mod", solution.min_product_path_mod(n, chain, 0, n - 1), pow(10, 199, 10 ** 9 + 7), case
        )
        self.expect("solve", solution.solve(practice_text(n, chain, 0, n - 1)), str(10 ** 199), case)
        self.expect("min_product_path_with_zeros", solution.min_product_path_with_zeros(n, chain, 0, n - 1),
                    10 ** 199, case)
        got = solution.min_product_path_log(n, chain, 0, n - 1)
        if not math.isclose(got, 1e199, rel_tol=1e-9):
            self.fail(f"min_product_path_log seed {SEED} {case!r} expected about 1e199 got {got}")
        self.expect("min_product_path", solution.min_product_path(n, ones, 0, n - 1), 1,
                    "chain 0 -> ... -> 199 with weight 1, s=0, t=199")
        checked += 9

        # The real-weight variant returns infinity once the product overflows a float, and
        # it rejects a reachable weight below 1 with ValueError.
        long_chain = [(i, i + 1, 10.0) for i in range(399)]
        self.expect("min_product_path_log", solution.min_product_path_log(400, long_chain, 0, 399), math.inf,
                    "chain 0 -> ... -> 399 with weight 10.0, s=0, t=399")
        for case in ((2, [(0, 1, 0.5)], 0, 1), (3, [(0, 1, 2.0), (0, 2, 0.9)], 0, 1)):
            with self.assertRaises(ValueError, msg=f"min_product_path_log seed {SEED} {case!r}"):
                solution.min_product_path_log(*case)
        case = (3, [(0, 1, 1.5), (1, 2, 1.5), (0, 2, 2.5)], 0, 2)
        got = solution.min_product_path_log(*case)
        if not math.isclose(got, 2.25, rel_tol=1e-9):
            self.fail(f"min_product_path_log seed {SEED} {case!r} expected 2.25 got {got}")
        checked += 4

        # Hand-picked graphs with zero weights.
        zero_samples = [
            (4, [(0, 1, 7), (1, 2, 0), (2, 3, 9), (0, 3, 2)], 0, 3, 0),
            (3, [(0, 1, 3), (0, 2, 0)], 0, 1, 3),
            (2, [(0, 1, 5), (1, 0, 0)], 0, 0, 0),
            (2, [(0, 1, 5)], 0, 0, 1),
            (4, [(0, 1, 2), (1, 0, 0), (2, 3, 5)], 0, 1, 0),
            (4, [(0, 1, 2), (1, 0, 0), (2, 3, 5)], 0, 3, -1),
            (1, [(0, 0, 0)], 0, 0, 0),
            (3, [(0, 1, 0)], 0, 2, -1),
            (3, [(1, 2, 0)], 0, 2, -1),
            (3, [(0, 1, 4), (1, 1, 0), (1, 2, 9)], 0, 2, 0),
            (2, [(0, 1, 0), (0, 1, 3)], 0, 1, 0),
        ]
        for n, edges, s, t, hand in zero_samples:
            self.assertEqual(oracle_walks(n, edges, s, t), hand, (n, edges, s, t))
            checked += self.check_zeros(solution, n, edges, s, t)

        # Random small graphs: self-loops, parallel edges, cycles, s equal to t and
        # disconnected parts all appear at these sizes.
        graphs = 0
        while checked < 500 or graphs < 1000:
            graphs += 1
            n = rng.randint(1, 8)
            m = rng.randint(0, 14)
            weights = rng.choice([range(1, 11), (1, 1, 2, 2, 3), (2, 3, 4, 5, 6, 8, 9, 10)])
            edges = random_edges(rng, n, m, weights)
            s, t = rng.randrange(n), rng.randrange(n)
            checked += self.check_positive(solution, n, edges, s, t, rng.choice(PRIMES))

            real = random_edges(rng, n, m, REAL_WEIGHTS)
            checked += self.check_log(solution, n, real, s, t)

            zn = rng.randint(1, 6)
            zero_edges = random_edges(rng, zn, rng.randint(0, 10), (0, 1, 1, 2, 3, 4))
            checked += self.check_zeros(solution, zn, zero_edges, rng.randrange(zn), rng.randrange(zn))


if __name__ == "__main__":
    unittest.main()
