import itertools
import random
import unittest

from solution import (
    build_adjacency,
    can_reach,
    distances_after_failures,
    fewest_broken_then_shortest,
    healthy_distances,
    shortest_distance,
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


# ---------------------------------------------------------------------------
# Main problem: the four server parts
# ---------------------------------------------------------------------------

# Servers 1-3-4-8 form the short side of a ring, 1-2-5-6-7-8 form the long side,
# and server 9 has no link.
NETWORK = {
    1: [3, 2],
    2: [1, 5],
    3: [1, 4],
    4: [3, 8],
    5: [2, 6],
    6: [5, 7],
    7: [6, 8],
    8: [4, 7],
    9: [],
}
LINE = {0: [1], 1: [0, 2], 2: [1, 3], 3: [2, 4], 4: [3, 5], 5: [4]}


def all_pair_hops(connections, allowed):
    """Floyd-Warshall on the allowed servers. Missing pairs have no route."""
    inf = float("inf")
    hops = {(a, b): 0 if a == b else inf for a in allowed for b in allowed}
    for a in allowed:
        for b in connections[a]:
            if b in allowed and a != b:
                hops[a, b] = 1
    for mid in allowed:
        for a in allowed:
            for b in allowed:
                hops[a, b] = min(hops[a, b], hops[a, mid] + hops[mid, b])
    return {pair: h for pair, h in hops.items() if h < inf}


class TestServerDistance(unittest.TestCase):
    def test_source_path(self):
        path_only = {1: [3], 3: [1, 4], 4: [3, 8], 8: [4]}
        self.assertEqual(shortest_distance(path_only, 1, 8), 3)
        self.assertEqual(shortest_distance(NETWORK, 1, 8), 3)
        self.assertEqual(shortest_distance(NETWORK, 8, 1), 3)

    def test_neighbor_same_server_and_no_route(self):
        self.assertEqual(shortest_distance(NETWORK, 1, 3), 1)
        self.assertEqual(shortest_distance(NETWORK, 1, 1), 0)
        self.assertEqual(shortest_distance(NETWORK, 9, 9), 0)
        self.assertEqual(shortest_distance(NETWORK, 1, 9), -1)
        self.assertEqual(shortest_distance(NETWORK, 9, 1), -1)

    def test_ids_that_are_not_in_the_network(self):
        self.assertEqual(shortest_distance(NETWORK, 1, 42), -1)
        self.assertEqual(shortest_distance(NETWORK, 42, 1), -1)
        self.assertEqual(shortest_distance(NETWORK, 42, 42), -1)
        self.assertEqual(shortest_distance({}, 1, 1), -1)
        # Server 5 is named in a list but has no entry, so it is not in the network.
        dangling = {1: [5, 2], 2: [1]}
        self.assertEqual(shortest_distance(dangling, 1, 5), -1)
        self.assertEqual(healthy_distances(dangling, 1, []), {1: 0, 2: 1})

    def test_repeated_and_self_links(self):
        self.assertEqual(shortest_distance({1: [1, 2, 2], 2: [1, 1, 3], 3: [2]}, 1, 3), 2)


class TestReachability(unittest.TestCase):
    def test_detour_and_cut(self):
        self.assertIs(can_reach(NETWORK, 1, 8, {4}), True)
        self.assertIs(can_reach(NETWORK, 1, 8, {4, 6}), False)
        self.assertIs(can_reach(NETWORK, 1, 8, set()), True)
        self.assertIs(can_reach(NETWORK, 1, 9, set()), False)

    def test_failed_server_on_the_only_path(self):
        self.assertIs(can_reach(LINE, 0, 5, {3}), False)
        self.assertIs(can_reach(LINE, 0, 2, {3}), True)

    def test_broken_server_does_not_reach_itself(self):
        self.assertIs(can_reach(NETWORK, 1, 1, {1}), False)
        self.assertIs(can_reach(NETWORK, 1, 1, {2}), True)
        self.assertIs(can_reach(NETWORK, 42, 42, set()), False)

    def test_broken_or_missing_end_points(self):
        self.assertIs(can_reach(NETWORK, 1, 3, {1}), False)
        self.assertIs(can_reach(NETWORK, 1, 3, {3}), False)
        self.assertIs(can_reach(NETWORK, 1, 42, set()), False)
        self.assertIs(can_reach(NETWORK, 1, 3, {42}), True)


class TestHealthyDistances(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            healthy_distances(NETWORK, 1, {4}), {1: 0, 2: 1, 3: 1, 5: 2, 6: 3, 7: 4, 8: 5}
        )

    def test_failed_server_on_the_only_path(self):
        self.assertEqual(healthy_distances(LINE, 0, {3}), {0: 0, 1: 1, 2: 2})

    def test_start_missing_or_broken(self):
        self.assertEqual(healthy_distances(NETWORK, 42, set()), {})
        self.assertEqual(healthy_distances(NETWORK, 1, {1}), {})
        self.assertEqual(healthy_distances(NETWORK, 9, {1}), {9: 0})

    def test_long_line(self):
        n = 100_000
        line = {i: [j for j in (i - 1, i + 1) if 0 <= j < n] for i in range(n)}
        self.assertEqual(healthy_distances(line, 0, [n - 1]), {i: i for i in range(n - 1)})
        self.assertEqual(shortest_distance(line, 0, n - 1), n - 1)


class TestFailureRadius(unittest.TestCase):
    def test_radius_zero_is_only_the_failed_server(self):
        want = {1: 0, 2: 1, 3: 1, 5: 2, 6: 3, 7: 4, 8: 5}
        self.assertEqual(distances_after_failures(NETWORK, 1, [4], 0), want)

    def test_radius_one(self):
        self.assertEqual(
            distances_after_failures(NETWORK, 1, [4], 1), {1: 0, 2: 1, 5: 2, 6: 3, 7: 4}
        )

    def test_start_inside_the_radius(self):
        # Server 1 is exactly 2 hops from server 4.
        self.assertEqual(distances_after_failures(NETWORK, 1, [4], 2), {})
        self.assertEqual(distances_after_failures(NETWORK, 4, [4], 0), {})

    def test_failed_server_that_does_not_exist(self):
        full = {1: 0, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 4, 8: 3}
        self.assertEqual(distances_after_failures(NETWORK, 1, [42], 3), full)
        self.assertEqual(distances_after_failures(NETWORK, 1, [], 3), full)
        self.assertEqual(distances_after_failures(NETWORK, 42, [], 3), {})

    def test_damage_does_not_cascade(self):
        # Failure at 5 with radius 2 stops at server 3. Server 3 is not a new source.
        self.assertEqual(distances_after_failures(LINE, 0, [5], 2), {0: 0, 1: 1, 2: 2})

    def test_two_failed_servers_each_have_a_radius(self):
        self.assertEqual(distances_after_failures(LINE, 0, [5, 4], 1), {0: 0, 1: 1, 2: 2})
        self.assertEqual(distances_after_failures(LINE, 0, [5, 4], 2), {0: 0, 1: 1})

    def test_negative_radius(self):
        with self.assertRaises(ValueError):
            distances_after_failures(NETWORK, 1, [4], -1)


    def test_failed_leaf_takes_down_the_hub(self):
        # Every route uses the hub. A failure at a leaf reaches the hub at radius 1
        # and every other leaf at radius 2.
        n = 50_000
        star = {0: list(range(1, n))}
        star.update({leaf: [0] for leaf in range(1, n)})
        self.assertEqual(distances_after_failures(star, 2, [1], 0), {2: 0, 0: 1, **{i: 2 for i in range(3, n)}})
        self.assertEqual(distances_after_failures(star, 2, [1], 1), {2: 0})
        self.assertEqual(distances_after_failures(star, 2, [1], 2), {})

    def test_inputs_that_can_be_read_only_once(self):
        # The code may read the broken ids one time only, and ids may repeat.
        self.assertIs(can_reach(NETWORK, 1, 8, iter([4, 4, 6])), False)
        self.assertEqual(healthy_distances(LINE, 0, iter([3, 3])), {0: 0, 1: 1, 2: 2})
        self.assertEqual(distances_after_failures(LINE, 0, iter([5, 5, 42]), 1), {0: 0, 1: 1, 2: 2, 3: 3})


class TestServerPartsRandomized(unittest.TestCase):
    def test_against_floyd_warshall(self):
        rng = random.Random(640)
        for _ in range(500):
            ids = rng.sample(range(-5, 30), rng.randint(0, 8))
            connections = {x: [] for x in ids}
            for _ in range(rng.randint(0, 11) if ids else 0):
                a, b = rng.choice(ids), rng.choice(ids)
                connections[a].append(b)
                connections[b].append(a)
            pool = ids + [99]  # 99 is never in the network
            start, end = rng.choice(pool), rng.choice(pool)
            broken = {x for x in pool if rng.random() < 0.25}

            full = all_pair_hops(connections, set(ids))
            self.assertEqual(shortest_distance(connections, start, end), full.get((start, end), -1))

            clean = all_pair_hops(connections, set(ids) - broken)
            self.assertIs(can_reach(connections, start, end, broken), (start, end) in clean)
            want = {b: h for (a, b), h in clean.items() if a == start}
            self.assertEqual(healthy_distances(connections, start, broken), want)

            radius = rng.randint(0, 3)
            failed = rng.sample(pool, rng.randint(0, min(2, len(pool))))
            down = {b for (a, b), h in full.items() if a in failed and h <= radius}
            left = all_pair_hops(connections, set(ids) - down)
            want = {b: h for (a, b), h in left.items() if a == start}
            self.assertEqual(distances_after_failures(connections, start, failed, radius), want)


# ---------------------------------------------------------------------------
# Reported variant: minimum-node route
# ---------------------------------------------------------------------------

EXAMPLE_EDGES = [(0, 1), (1, 2), (0, 3), (3, 4), (4, 2)]


class TestMinimumNodeRoute(unittest.TestCase):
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

    def test_labels_outside_the_graph(self):
        adj = build_adjacency(5, EXAMPLE_EDGES)
        # A negative label must not wrap around to the end of the list.
        for broken, start, dest in [([-1], 0, 2), ([5], 0, 2), ([], -1, 2), ([], 0, 5)]:
            with self.subTest(broken=broken, start=start, dest=dest):
                with self.assertRaises(ValueError):
                    shortest_route_avoiding(adj, broken, start, dest)
                with self.assertRaises(ValueError):
                    shortest_route_path(adj, broken, start, dest)
                with self.assertRaises(ValueError):
                    fewest_broken_then_shortest(adj, broken, start, dest)
                with self.assertRaises(ValueError):
                    shortest_route_with_budget(adj, broken, start, dest, 1)
        for edge in [(0, 5), (-1, 0)]:
            with self.subTest(edge=edge), self.assertRaises(ValueError):
                build_adjacency(5, [edge])


if __name__ == "__main__":
    unittest.main()
