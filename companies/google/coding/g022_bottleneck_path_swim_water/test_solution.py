import itertools
import random
import unittest
from collections import deque

from solution import (
    min_max_path,
    min_max_path_binary_search,
    min_max_path_with_route,
    min_safety_path,
    mouse_can_reach,
    mouse_max_min_cat_distance,
    network_delay_time,
)

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))

SPIRAL = [
    [0, 1, 2, 3, 4],
    [24, 23, 22, 21, 5],
    [12, 13, 14, 15, 16],
    [11, 17, 18, 19, 20],
    [10, 9, 8, 7, 6],
]


# ---------------------------------------------------------------- brute force
def brute_grid(grid, start, end):
    """Try every threshold from small to large and check BFS reachability."""
    rows, cols = len(grid), len(grid[0])
    for limit in sorted({v for row in grid for v in row}):
        if grid[start[0]][start[1]] > limit:
            continue
        seen = {start}
        q = deque([start])
        while q:
            r, c = q.popleft()
            if (r, c) == end:
                return limit
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if (0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in seen
                        and grid[nr][nc] <= limit):
                    seen.add((nr, nc))
                    q.append((nr, nc))
    raise AssertionError("unreachable")


def brute_safety(n, edges, s, t, threshold, strict):
    """Enumerate all simple paths by DFS and take the best bottleneck."""
    if s == t:
        return 0
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        if (w < threshold) if strict else (w <= threshold):
            adj[u].append((v, w))
            adj[v].append((u, w))
    best = [None]

    def dfs(u, seen, cur):
        if u == t:
            if best[0] is None or cur < best[0]:
                best[0] = cur
            return
        for v, w in adj[u]:
            if v not in seen:
                seen.add(v)
                dfs(v, seen, max(cur, w))
                seen.remove(v)

    dfs(s, {s}, float("-inf"))
    return -1 if best[0] is None else best[0]


def brute_mouse(grid):
    """Simple-path DFS over all land paths from S to T."""
    rows, cols = len(grid), len(grid[0])
    find = lambda ch: next(((r, row.index(ch)) for r, row in enumerate(grid) if ch in row), None)
    s, t, cat = find("S"), find("T"), find("C")
    sc = lambda r, c: abs(r - cat[0]) + abs(c - cat[1])
    best = [-1]

    def dfs(cell, seen, cur):
        if cell == t:
            best[0] = max(best[0], cur)
            return
        r, c = cell
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#"
                    and (nr, nc) not in seen):
                seen.add((nr, nc))
                dfs((nr, nc), seen, min(cur, sc(nr, nc)))
                seen.remove((nr, nc))

    dfs(s, {s}, sc(*s))
    return best[0]


def brute_delay(times, n, k):
    """Bellman-Ford."""
    INF = float("inf")
    dist = [INF] * (n + 1)
    dist[k] = 0
    for _ in range(n):
        for u, v, w in times:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    ans = max(dist[1:])
    return -1 if ans == INF else ans


# ---------------------------------------------------------------- tests
class TestGrid(unittest.TestCase):
    def test_reported_example(self):
        self.assertEqual(min_max_path(SPIRAL, (0, 0), (4, 0)), 16)
        self.assertEqual(min_max_path_binary_search(SPIRAL, (0, 0), (4, 0)), 16)

    def test_route_is_valid_and_matches_cost(self):
        cost, route = min_max_path_with_route(SPIRAL, (0, 0), (4, 0))
        self.assertEqual(route[0], (0, 0))
        self.assertEqual(route[-1], (4, 0))
        for (a, b), (c, d) in zip(route, route[1:]):
            self.assertEqual(abs(a - c) + abs(b - d), 1)
        self.assertEqual(max(SPIRAL[r][c] for r, c in route), cost)

    def test_swim_classic_corner_to_corner(self):
        self.assertEqual(min_max_path(SPIRAL, (0, 0), (4, 4)), 16)
        self.assertEqual(min_max_path([[0, 2], [1, 3]], (0, 0), (1, 1)), 3)

    def test_single_cell_and_start_equals_end(self):
        self.assertEqual(min_max_path([[7]], (0, 0), (0, 0)), 7)
        self.assertEqual(min_max_path(SPIRAL, (1, 1), (1, 1)), 23)

    def test_empty_grid(self):
        self.assertEqual(min_max_path([], (0, 0), (0, 0)), -1)
        self.assertEqual(min_max_path_binary_search([], (0, 0), (0, 0)), -1)

    def test_out_of_range_cell(self):
        with self.assertRaises(ValueError):
            min_max_path([[1]], (0, 0), (2, 2))

    def test_ties_and_large_values(self):
        big = 10 ** 12
        self.assertEqual(min_max_path([[5, 5], [5, 5]], (0, 0), (1, 1)), 5)
        self.assertEqual(min_max_path([[1, big], [big, 2]], (0, 0), (1, 1)), big)
        self.assertEqual(min_max_path([[-3, -9], [-1, -2]], (0, 0), (1, 1)), -2)

    def test_random_against_brute(self):
        rng = random.Random(22)
        for _ in range(300):
            r, c = rng.randint(1, 6), rng.randint(1, 6)
            g = [[rng.randint(0, 9) for _ in range(c)] for _ in range(r)]
            s = (rng.randrange(r), rng.randrange(c))
            e = (rng.randrange(r), rng.randrange(c))
            want = brute_grid(g, s, e)
            self.assertEqual(min_max_path(g, s, e), want)
            self.assertEqual(min_max_path_binary_search(g, s, e), want)


class TestSafety(unittest.TestCase):
    EDGES = [(0, 1, 4), (1, 3, 6), (0, 2, 2), (2, 3, 9), (1, 2, 1)]

    def test_basic(self):
        self.assertEqual(min_safety_path(4, self.EDGES, 0, 3, 10), 6)

    def test_threshold_strict_vs_inclusive(self):
        self.assertEqual(min_safety_path(4, self.EDGES, 0, 3, 6, strict=True), -1)
        self.assertEqual(min_safety_path(4, self.EDGES, 0, 3, 6, strict=False), 6)

    def test_threshold_removes_best_edge(self):
        edges = [(0, 1, 3), (1, 2, 3), (0, 2, 5)]
        self.assertEqual(min_safety_path(3, edges, 0, 2, 4), 3)
        self.assertEqual(min_safety_path(3, edges, 0, 2, 3), -1)
        self.assertEqual(min_safety_path(3, edges, 0, 2, 3, strict=False), 3)

    def test_disconnected_and_same_node(self):
        self.assertEqual(min_safety_path(4, [(0, 1, 1)], 0, 3, 100), -1)
        self.assertEqual(min_safety_path(1, [], 0, 0, 0), 0)

    def test_random_against_brute(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(1, 7)
            pairs = list(itertools.combinations(range(n), 2))
            edges = [(u, v, rng.randint(0, 9)) for u, v in pairs if rng.random() < 0.5]
            s, t = rng.randrange(n), rng.randrange(n)
            th = rng.randint(0, 11)
            strict = rng.random() < 0.5
            self.assertEqual(min_safety_path(n, edges, s, t, th, strict),
                             brute_safety(n, edges, s, t, th, strict))


class TestMouse(unittest.TestCase):
    def test_warmup(self):
        self.assertTrue(mouse_can_reach(["S.#", "..#", "#.T"]))
        self.assertFalse(mouse_can_reach(["S#.", "##.", "..T"]))
        self.assertFalse(mouse_can_reach(["S.."]))

    def test_detour_away_from_cat(self):
        grid = [
            "S...T",
            "..C..",
            ".....",
            ".....",
        ]
        # The top row passes next to the cat (distance 1). Every neighbor of S
        # is at distance 2, so the long way round the bottom scores 2.
        self.assertEqual(mouse_max_min_cat_distance(grid), 2)

    def test_water_forces_path_through_cat(self):
        # Water at the two other corners means every path crosses the cat cell.
        grid = [
            "S.#",
            ".C.",
            "#.T",
        ]
        self.assertEqual(mouse_max_min_cat_distance(grid), 0)

    def test_water_forces_close_pass(self):
        grid = [
            "S..",
            "#C#",
            "..T",
        ]
        self.assertEqual(mouse_max_min_cat_distance(grid), 0)
        grid2 = [
            "S...",
            "##.#",
            ".C..",
            "...T",
        ]
        # The only gap in the wall is (1,2). The mouse must then step down to
        # (2,2), which is at distance 1 from the cat.
        self.assertEqual(mouse_max_min_cat_distance(grid2), 1)

    def test_unreachable_and_no_cat(self):
        self.assertEqual(mouse_max_min_cat_distance(["S#T", "C#."]), -1)
        with self.assertRaises(ValueError):
            mouse_max_min_cat_distance(["S.T"])

    def test_start_equals_endpoint_score_counts(self):
        # S is adjacent to the cat, so the answer is capped at 1.
        self.assertEqual(mouse_max_min_cat_distance(["SC", ".T"]), 1)

    def test_random_against_brute(self):
        rng = random.Random(1234)
        for _ in range(200):
            r, c = rng.randint(1, 4), rng.randint(2, 4)
            cells = [(i, j) for i in range(r) for j in range(c)]
            if len(cells) < 3:
                continue
            s, t, cat = rng.sample(cells, 3)
            g = [["#" if rng.random() < 0.25 else "." for _ in range(c)] for _ in range(r)]
            g[s[0]][s[1]], g[t[0]][t[1]], g[cat[0]][cat[1]] = "S", "T", "C"
            g = ["".join(row) for row in g]
            self.assertEqual(mouse_max_min_cat_distance(g), brute_mouse(g), g)


class TestNetworkDelay(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(network_delay_time([(2, 1, 1), (2, 3, 1), (3, 4, 1)], 4, 2), 2)
        self.assertEqual(network_delay_time([(1, 2, 1)], 2, 1), 1)
        self.assertEqual(network_delay_time([(1, 2, 1)], 2, 2), -1)
        self.assertEqual(network_delay_time([], 1, 1), 0)

    def test_random_against_bellman_ford(self):
        rng = random.Random(99)
        for _ in range(300):
            n = rng.randint(1, 7)
            times = [(rng.randint(1, n), rng.randint(1, n), rng.randint(0, 9))
                     for _ in range(rng.randint(0, 15))]
            k = rng.randint(1, n)
            self.assertEqual(network_delay_time(times, n, k), brute_delay(times, n, k))


class TestAdversarial(unittest.TestCase):
    def test_large_grid_snake_wall(self):
        # A 120 x 120 grid where low cells form one long snake path.
        n = 120
        g = [[1000] * n for _ in range(n)]
        for r in range(0, n, 2):
            for c in range(n):
                g[r][c] = 1
        for r in range(1, n, 2):
            g[r][n - 1 if (r // 2) % 2 == 0 else 0] = 2
        self.assertEqual(min_max_path(g, (0, 0), (n - 2, 0)), 2)
        self.assertEqual(min_max_path_binary_search(g, (0, 0), (n - 2, 0)), 2)
        cost, route = min_max_path_with_route(g, (0, 0), (n - 2, 0))
        self.assertEqual(max(g[r][c] for r, c in route), cost)

    def test_end_cell_is_the_bottleneck(self):
        g = [[0, 0, 0], [0, 0, 0], [0, 0, 50]]
        self.assertEqual(min_max_path(g, (0, 0), (2, 2)), 50)
        self.assertEqual(min_max_path(g, (2, 2), (0, 0)), 50)

    def test_safety_negative_values_and_parallel_edges(self):
        edges = [(0, 1, -5), (0, 1, 3), (1, 2, -7), (0, 2, 0)]
        self.assertEqual(min_safety_path(3, edges, 0, 2, 10), -5)
        self.assertEqual(min_safety_path(3, edges, 0, 2, -5), -1)
        self.assertEqual(min_safety_path(3, edges, 0, 2, -5, strict=False), -5)

    def test_mouse_forced_next_to_cat(self):
        # The wall forces the mouse through (2, 3), which is next to the cat.
        grid = ["S.#.T", "..#..", "....C"]
        self.assertEqual(mouse_max_min_cat_distance(grid), 1)
        self.assertEqual(mouse_max_min_cat_distance(grid), brute_mouse(grid))


if __name__ == "__main__":
    unittest.main()
