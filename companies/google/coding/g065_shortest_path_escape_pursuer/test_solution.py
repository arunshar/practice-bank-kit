"""Tests for g065. Run: practicebank test g065 --target solution"""
import random
import unittest

from solution import (
    build_adjacency,
    can_escape,
    can_escape_any_route,
    can_escape_fast,
    count_shortest_paths,
    escape_route,
    nodes_on_shortest_paths,
    shortest_path_length,
)

G1 = (6, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 5)])
G1B = (7, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 6), (6, 5)])
G2 = (7, [(0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 3), (6, 4)])


# ---------------------------------------------------------------------------
# Brute force written independently of solution.py.
# ---------------------------------------------------------------------------
def all_simple_paths(n, edges, s, t):
    adj = build_adjacency(n, edges)
    out, path, seen = [], [s], {s}

    def dfs(u):
        if u == t:
            out.append(list(path))
            return
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                path.append(v)
                dfs(v)
                path.pop()
                seen.remove(v)

    dfs(s)
    return out


def brute_shortest_paths(n, edges, s, t):
    paths = all_simple_paths(n, edges, s, t)
    if not paths:
        return []
    m = min(len(p) for p in paths)
    return [p for p in paths if len(p) == m]


def bob_reach_sets(n, edges, bob, horizon):
    """reach[t] = nodes Bob can occupy at time t (he may wait)."""
    adj = build_adjacency(n, edges)
    reach = [{bob}]
    for _ in range(horizon):
        cur = set(reach[-1])
        for u in reach[-1]:
            cur.update(adj[u])
        reach.append(cur)
    return reach


def caught_at(x, t, reach, target, ties_safe, target_safe):
    if t >= 1 and x in reach[t - 1]:
        return True  # Bob got there strictly earlier and waited.
    if x in reach[t]:
        return not (ties_safe or (target_safe and x == target))
    return False


def brute_path_safe(path, reach, target, ties_safe, target_safe):
    for t, x in enumerate(path):
        if caught_at(x, t, reach, target, ties_safe, target_safe):
            return False
        if t + 1 < len(path) and path[t + 1] in reach[t]:
            return False  # Meeting on the edge path[t] -> path[t+1].
    return True


def brute_can_escape(n, edges, s, t, bob, ties_safe=False, target_safe=False):
    paths = brute_shortest_paths(n, edges, s, t)
    reach = bob_reach_sets(n, edges, bob, n + 2)
    return any(brute_path_safe(p, reach, t, ties_safe, target_safe) for p in paths)


def brute_any_route(n, edges, s, t, bob, ties_safe=False, target_safe=False):
    """Search over (node, time) states; Alice may move or wait."""
    horizon = 2 * n + 2
    adj = build_adjacency(n, edges)
    reach = bob_reach_sets(n, edges, bob, horizon + 1)
    if caught_at(s, 0, reach, t, ties_safe, target_safe):
        return False
    frontier = {s}
    for time in range(horizon):
        if t in frontier:
            return True
        nxt = set()
        for u in frontier:
            for v in list(adj[u]) + [u]:
                if v != u and v in reach[time]:
                    continue  # Edge meeting.
                if not caught_at(v, time + 1, reach, t, ties_safe, target_safe):
                    nxt.add(v)
        frontier = nxt
    return t in frontier


def random_graph(rng, n, p):
    return [(u, v) for u in range(n) for v in range(u + 1, n) if rng.random() < p]


# ---------------------------------------------------------------------------
class TestExamples(unittest.TestCase):
    def test_example1_length(self):
        self.assertEqual(shortest_path_length(*G1, 0, 4), 3)

    def test_example2_on_path_nodes(self):
        self.assertEqual(nodes_on_shortest_paths(*G1, 0, 4), {0, 1, 2, 3, 4})
        self.assertEqual(count_shortest_paths(*G1, 0, 4), 2)

    def test_example3_caught(self):
        self.assertFalse(can_escape(*G1, 0, 4, 5))
        self.assertFalse(can_escape_fast(*G1, 0, 4, 5))

    def test_example4_escape(self):
        self.assertTrue(can_escape(*G1B, 0, 4, 5))
        self.assertTrue(can_escape_fast(*G1B, 0, 4, 5))
        self.assertIn(escape_route(*G1B, 0, 4, 5), ([0, 1, 3, 4], [0, 2, 3, 4]))

    def test_example5_safe_target(self):
        self.assertFalse(can_escape(*G2, 0, 3, 6))
        self.assertEqual(escape_route(*G2, 0, 3, 6, target_safe=True), [0, 1, 2, 3])

    def test_example6_disconnected(self):
        n, edges = 5, [(0, 1), (2, 3)]
        self.assertEqual(shortest_path_length(n, edges, 0, 3), -1)
        self.assertEqual(nodes_on_shortest_paths(n, edges, 0, 3), set())
        self.assertFalse(can_escape(n, edges, 0, 3, 4))
        self.assertFalse(can_escape_any_route(n, edges, 0, 3, 4))
        self.assertEqual(count_shortest_paths(n, edges, 0, 3), 0)

    def test_example6_bob_on_target(self):
        self.assertFalse(can_escape(*G1, 0, 4, 4))
        self.assertFalse(can_escape(*G1, 0, 4, 4, ties_safe=True))


class TestEdgeCases(unittest.TestCase):
    def test_single_node(self):
        self.assertEqual(shortest_path_length(1, [], 0, 0), 0)
        self.assertEqual(nodes_on_shortest_paths(1, [], 0, 0), {0})
        self.assertFalse(can_escape(1, [], 0, 0, 0))

    def test_start_equals_target_bob_elsewhere(self):
        self.assertTrue(can_escape(2, [(0, 1)], 0, 0, 1))
        self.assertEqual(escape_route(2, [(0, 1)], 0, 0, 1), [0])

    def test_bob_on_start(self):
        self.assertFalse(can_escape(*G1B, 0, 4, 0))
        self.assertFalse(can_escape_any_route(*G1B, 0, 4, 0))
        # Under Variant 2 a shared start is only a tie, so it is not a catch.
        self.assertTrue(can_escape(*G1B, 0, 4, 0, ties_safe=True))

    def test_bob_unreachable_from_alice(self):
        n, edges = 4, [(0, 1), (1, 2)]
        self.assertEqual(escape_route(n, edges, 0, 2, 3), [0, 1, 2])

    def test_self_loops_and_parallel_edges(self):
        edges = [(0, 0), (0, 1), (0, 1), (1, 2)]
        self.assertEqual(shortest_path_length(3, edges, 0, 2), 2)
        self.assertEqual(count_shortest_paths(3, edges, 0, 2), 2)

    def test_head_on_edge_meeting(self):
        # Path 0-1-2-3, Bob at 3 walks toward Alice. Ties safe still loses.
        edges = [(0, 1), (1, 2), (2, 3)]
        self.assertFalse(can_escape(4, edges, 0, 3, 3, ties_safe=True))

    def test_ties_safe_variant(self):
        # Alice 0->2 via 1, Bob at 3 adjacent to 1: both reach 1 at time 1.
        n, edges = 5, [(0, 1), (1, 2), (3, 1), (3, 4)]
        self.assertFalse(can_escape(n, edges, 0, 2, 3))
        self.assertTrue(can_escape(n, edges, 0, 2, 3, ties_safe=True))

    def test_large_path_graph(self):
        n = 200_000
        edges = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(shortest_path_length(n, edges, 0, n - 1), n - 1)
        # Bob hangs off the start, one step behind Alice the whole way.
        self.assertTrue(can_escape(n + 1, edges + [(0, n)], 0, n - 1, n))
        self.assertFalse(can_escape_fast(n + 1, edges + [(n - 1, n)], 0, n - 1, n))


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(400):
            n = rng.randint(1, 8)
            edges = random_graph(rng, n, rng.choice([0.2, 0.35, 0.5]))
            s, t, b = rng.randrange(n), rng.randrange(n), rng.randrange(n)
            paths = brute_shortest_paths(n, edges, s, t)
            exp_len = len(paths[0]) - 1 if paths else -1
            self.assertEqual(shortest_path_length(n, edges, s, t), exp_len)
            self.assertEqual(nodes_on_shortest_paths(n, edges, s, t),
                             {v for p in paths for v in p})
            self.assertEqual(count_shortest_paths(n, edges, s, t), len(paths))
            for ts in (False, True):
                for tg in (False, True):
                    exp = brute_can_escape(n, edges, s, t, b, ts, tg)
                    route = escape_route(n, edges, s, t, b, ties_safe=ts, target_safe=tg)
                    self.assertEqual(route is not None, exp, (n, edges, s, t, b, ts, tg))
                    if route is not None:
                        reach = bob_reach_sets(n, edges, b, n + 2)
                        self.assertIn(route, paths)
                        self.assertTrue(brute_path_safe(route, reach, t, ts, tg))
                    self.assertEqual(
                        can_escape_any_route(n, edges, s, t, b, ties_safe=ts, target_safe=tg),
                        brute_any_route(n, edges, s, t, b, ts, tg))
            self.assertEqual(can_escape_fast(n, edges, s, t, b),
                             brute_can_escape(n, edges, s, t, b))
            # Variant 2 collapse: escape iff distB[target] >= distA[target].
            if paths:
                reach = bob_reach_sets(n, edges, b, n + 2)
                exp_len = len(paths[0]) - 1
                bob_t = next((i for i, r in enumerate(reach) if t in r), None)
                collapse = bob_t is None or bob_t >= exp_len
                self.assertEqual(brute_can_escape(n, edges, s, t, b, True, False), collapse)


class TestAdversarial(unittest.TestCase):
    def test_only_some_routes_safe_under_safe_target(self):
        # In G2 the route through node 4 is caught at an inner node.
        route = escape_route(*G2, 0, 3, 6, target_safe=True)
        self.assertNotIn(4, route)
        self.assertTrue(can_escape(*G2, 0, 3, 6, target_safe=True))
        self.assertFalse(can_escape_fast(*G2, 0, 3, 6))

    def test_same_level_edge_not_in_dag(self):
        # 1 and 2 are both on shortest paths and share an edge, but the edge
        # 1-2 is not on any shortest path. Route must not use it.
        edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)]
        route = escape_route(4, edges, 0, 3, 3, target_safe=False)
        self.assertIsNone(route)
        self.assertEqual(count_shortest_paths(4, edges, 0, 3), 2)
        # Bob two steps from the target ties Alice there, which is safe under ties_safe.
        r2 = escape_route(6, edges + [(3, 4), (4, 5)], 0, 3, 5, ties_safe=True)
        self.assertIn(r2, ([0, 1, 3], [0, 2, 3]))

    def test_ladder_many_paths(self):
        # The shortest-path count on a ladder grows quickly with the number of rungs.
        k = 40
        edges = []
        for i in range(k):
            a, b = 2 * i, 2 * i + 1
            edges += [(a, b), (a, a + 2), (b, b + 2)]
        n = 2 * k + 2
        edges.append((n - 2, n - 1))
        self.assertGreater(count_shortest_paths(n, edges, 0, n - 1), 10)
        self.assertEqual(len(nodes_on_shortest_paths(n, edges, 0, n - 1)), n)

if __name__ == "__main__":
    unittest.main()
