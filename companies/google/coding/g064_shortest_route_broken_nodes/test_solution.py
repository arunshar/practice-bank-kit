import itertools
import random
import unittest

from solution import (
    build_adjacency,
    fewest_broken_then_shortest,
    shortest_route_avoiding,
    shortest_route_ignoring_broken,
    shortest_route_path,
    shortest_route_with_budget,
    solve_from_text,
)


def brute_paths(n, edges, start, dest, max_len=7):
    """Enumerate all simple paths (as node lists) from start to dest by DFS."""
    adj = build_adjacency(n, edges)
    out = []

    def dfs(u, path, seen):
        if u == dest:
            out.append(list(path))
            return
        if len(path) >= max_len:
            return
        for v in set(adj[u]):
            if v not in seen:
                seen.add(v)
                path.append(v)
                dfs(v, path, seen)
                path.pop()
                seen.discard(v)

    dfs(start, [start], {start})
    return out


def brute_avoid(n, edges, broken, s, t):
    paths = [p for p in brute_paths(n, edges, s, t) if not any(x in broken for x in p)]
    return min((len(p) for p in paths), default=-1)


def brute_budget(n, edges, broken, s, t, k):
    paths = [p for p in brute_paths(n, edges, s, t) if sum(x in broken for x in p) <= k]
    return min((len(p) for p in paths), default=-1)


def brute_lex(n, edges, broken, s, t):
    costs = [(sum(x in broken for x in p), len(p)) for p in brute_paths(n, edges, s, t)]
    return min(costs, default=(-1, -1))


EXAMPLE_EDGES = [(0, 1), (1, 2), (0, 3), (3, 4), (4, 2)]


class TestBase(unittest.TestCase):
    def test_record_example(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_avoiding(adj, [1], 0, 2), 4)

    def test_record_example_text_format(self):
        text = "5 5\n0 1\n1 2\n0 3\n3 4\n4 2\n1\n1\n0 2\n"
        self.assertEqual(solve_from_text(text), 4)

    def test_text_format_empty_broken_line(self):
        text = "5 5\n0 1\n1 2\n0 3\n3 4\n4 2\n0\n\n0 2\n"
        self.assertEqual(solve_from_text(text), 3)

    def test_no_broken_takes_short_side(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_avoiding(adj, [], 0, 2), 3)

    def test_start_equals_dest(self):
        adj = build_adjacency(1, [])
        self.assertEqual(shortest_route_avoiding(adj, [], 0, 0), 1)

    def test_start_equals_dest_broken(self):
        adj = build_adjacency(1, [])
        self.assertEqual(shortest_route_avoiding(adj, [0], 0, 0), -1)

    def test_start_or_dest_broken(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_avoiding(adj, [0], 0, 2), -1)
        self.assertEqual(shortest_route_avoiding(adj, [2], 0, 2), -1)

    def test_no_edges(self):
        adj = build_adjacency(3, [])
        self.assertEqual(shortest_route_avoiding(adj, [], 0, 2), -1)

    def test_all_routes_blocked(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_avoiding(adj, [1, 4], 0, 2), -1)

    def test_self_loops_and_parallel_edges(self):
        adj = build_adjacency(3, [(0, 0), (0, 1), (0, 1), (1, 1), (1, 2), (2, 1)])
        self.assertEqual(shortest_route_avoiding(adj, [], 0, 2), 3)

    def test_duplicate_broken_ids(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_avoiding(adj, [1, 1, 1], 0, 2), 4)

    def test_large_path_graph(self):
        n = 200_000
        edges = [(i, i + 1) for i in range(n - 1)]
        adj = build_adjacency(n, edges)
        self.assertEqual(shortest_route_avoiding(adj, [], 0, n - 1), n)
        self.assertEqual(shortest_route_avoiding(adj, [n // 2], 0, n - 1), -1)

    def test_tie_two_equal_paths(self):
        # Two routes of 3 nodes each, plus one longer route.
        adj = build_adjacency(5, [(0, 1), (1, 4), (0, 2), (2, 4), (0, 3), (3, 4)])
        self.assertEqual(shortest_route_avoiding(adj, [1], 0, 4), 3)
        self.assertEqual(shortest_route_avoiding(adj, [1, 2], 0, 4), 3)
        self.assertEqual(shortest_route_avoiding(adj, [1, 2, 3], 0, 4), -1)


class TestPath(unittest.TestCase):
    def test_example_path(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_path(adj, [1], 0, 2), [0, 3, 4, 2])

    def test_none_cases(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertIsNone(shortest_route_path(adj, [1, 4], 0, 2))
        self.assertIsNone(shortest_route_path(adj, [0], 0, 2))
        self.assertEqual(shortest_route_path(adj, [], 3, 3), [3])


class TestFollowUps(unittest.TestCase):
    def test_ignoring_broken(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_ignoring_broken(adj, 0, 2), 3)

    def test_lexicographic_example(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(fewest_broken_then_shortest(adj, [1], 0, 2), (0, 4))
        self.assertEqual(fewest_broken_then_shortest(adj, [1, 4], 0, 2), (1, 3))
        self.assertEqual(fewest_broken_then_shortest(adj, [0], 0, 2), (1, 3))
        self.assertEqual(fewest_broken_then_shortest(build_adjacency(2, []), [], 0, 1), (-1, -1))

    def test_budget_example(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        self.assertEqual(shortest_route_with_budget(adj, [1], 0, 2, 0), 4)
        self.assertEqual(shortest_route_with_budget(adj, [1], 0, 2, 1), 3)
        self.assertEqual(shortest_route_with_budget(adj, [1, 4], 0, 2, 0), -1)
        self.assertEqual(shortest_route_with_budget(adj, [0], 0, 2, 0), -1)
        self.assertEqual(shortest_route_with_budget(adj, [0], 0, 0, 1), 1)

    def test_budget_needs_revisit_with_fewer_broken(self):
        # Short route through two broken nodes reaches 3 first, but with k=1
        # the solver must revisit 3 via the clean longer route.
        # 0-1(b)-3, 0-2-5-3, 3-4(b)-6
        edges = [(0, 1), (1, 3), (0, 2), (2, 5), (5, 3), (3, 4), (4, 6)]
        adj = build_adjacency(7, edges)
        self.assertEqual(shortest_route_with_budget(adj, [1, 4], 0, 6, 1), 6)
        self.assertEqual(shortest_route_with_budget(adj, [1, 4], 0, 6, 0), -1)
        self.assertEqual(shortest_route_with_budget(adj, [1, 4], 0, 6, 2), 5)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(400):
            n = rng.randint(1, 7)
            pairs = list(itertools.combinations_with_replacement(range(n), 2))
            m = rng.randint(0, min(len(pairs), 12))
            edges = [rng.choice(pairs) for _ in range(m)]
            broken = set(rng.sample(range(n), rng.randint(0, n)))
            s, t = rng.randrange(n), rng.randrange(n)
            adj = build_adjacency(n, edges)
            want = brute_avoid(n, edges, broken, s, t)
            self.assertEqual(shortest_route_avoiding(adj, broken, s, t), want)
            path = shortest_route_path(adj, broken, s, t)
            self.assertEqual(-1 if path is None else len(path), want)
            if path is not None:
                self.assertEqual((path[0], path[-1]), (s, t))
                for a, b in zip(path, path[1:]):
                    self.assertIn(b, adj[a])
                self.assertFalse(any(x in broken for x in path))
            self.assertEqual(
                fewest_broken_then_shortest(adj, broken, s, t),
                brute_lex(n, edges, broken, s, t),
            )
            k = rng.randint(0, 3)
            self.assertEqual(
                shortest_route_with_budget(adj, broken, s, t, k),
                brute_budget(n, edges, broken, s, t, k),
            )


class TestAdversarial(unittest.TestCase):
    def test_dest_adjacent_to_start(self):
        adj = build_adjacency(2, [(0, 1)])
        self.assertEqual(shortest_route_avoiding(adj, [], 0, 1), 2)
        self.assertEqual(shortest_route_path(adj, [], 0, 1), [0, 1])

    def test_lex_prefers_fewer_broken_over_shorter(self):
        # Short route 0-1(b)-5 versus a long clean route 0-2-3-4-5.
        edges = [(0, 1), (1, 5), (0, 2), (2, 3), (3, 4), (4, 5)]
        adj = build_adjacency(6, edges)
        self.assertEqual(fewest_broken_then_shortest(adj, [1], 0, 5), (0, 5))
        self.assertEqual(shortest_route_with_budget(adj, [1], 0, 5, 1), 3)

    def test_dense_star_with_broken_hub(self):
        n = 50_000
        edges = [(0, i) for i in range(1, n)] + [(1, 2)]
        adj = build_adjacency(n, edges)
        self.assertEqual(shortest_route_avoiding(adj, [], 1, n - 1), 3)
        self.assertEqual(shortest_route_avoiding(adj, [0], 1, 2), 2)
        self.assertEqual(shortest_route_avoiding(adj, [0], 1, n - 1), -1)

    def test_text_format_self_loop_and_parallel(self):
        text = "3 4\n0 0\n0 1\n0 1\n1 2\n0\n\n0 2\n"
        self.assertEqual(solve_from_text(text), 3)

if __name__ == "__main__":
    unittest.main()
