"""Exhaustive simple-path search and a plain flood fill, compared against every bottleneck API."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
BIG = 10 ** 12

SPIRAL = [
    [0, 1, 2, 3, 4],
    [24, 23, 22, 21, 5],
    [12, 13, 14, 15, 16],
    [11, 17, 18, 19, 20],
    [10, 9, 8, 7, 6],
]


def _inside(rows, cols, cell):
    return 0 <= cell[0] < rows and 0 <= cell[1] < cols


def _neighbors(rows, cols, cell):
    for dr, dc in STEPS:
        nxt = (cell[0] + dr, cell[1] + dc)
        if _inside(rows, cols, nxt):
            yield nxt


def oracle_grid(grid, start, end):
    """Walk every simple start-to-end path and keep the smallest largest height."""
    if not grid:
        return -1
    rows, cols = len(grid), len(grid[0])
    if not _inside(rows, cols, start) or not _inside(rows, cols, end):
        raise ValueError("cell outside the grid")
    best = None

    def walk(cell, seen, worst):
        nonlocal best
        # Growing a path never lowers its largest height, so a path that already
        # ties the best answer cannot lead to a better one.
        if best is not None and worst >= best:
            return
        if cell == end:
            best = worst
            return
        for nxt in _neighbors(rows, cols, cell):
            if nxt not in seen:
                seen.add(nxt)
                walk(nxt, seen, max(worst, grid[nxt[0]][nxt[1]]))
                seen.remove(nxt)

    walk(start, {start}, grid[start[0]][start[1]])
    return best


def oracle_safety(n, edges, source, target, threshold, strict):
    """Walk every simple path over the usable edges and keep the smallest largest value."""
    if source == target:
        return 0
    usable = [(u, v, w) for u, v, w in edges if (w < threshold if strict else w <= threshold)]
    best = None

    def walk(node, seen, worst):
        nonlocal best
        if node == target:
            if best is None or worst < best:
                best = worst
            return
        for u, v, w in usable:
            for a, b in ((u, v), (v, u)):
                if a == node and b not in seen:
                    seen.add(b)
                    walk(b, seen, w if worst is None else max(worst, w))
                    seen.remove(b)

    walk(source, {source}, None)
    return -1 if best is None else best


def _locate(grid, ch):
    for r, row in enumerate(grid):
        for c, x in enumerate(row):
            if x == ch:
                return (r, c)
    return None


def oracle_reach(grid):
    """Flood fill from S over every cell that is not water."""
    s, t = _locate(grid, "S"), _locate(grid, "T")
    if s is None or t is None:
        return False
    rows, cols = len(grid), len(grid[0])
    seen = {s}
    stack = [s]
    while stack:
        cell = stack.pop()
        if cell == t:
            return True
        for nxt in _neighbors(rows, cols, cell):
            if grid[nxt[0]][nxt[1]] != "#" and nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return False


def oracle_cat(grid):
    """Walk every simple land path from S to T and keep the largest smallest cat distance."""
    s, t, cat = _locate(grid, "S"), _locate(grid, "T"), _locate(grid, "C")
    if cat is None:
        raise ValueError("no cat")
    rows, cols = len(grid), len(grid[0])

    def score(cell):
        return abs(cell[0] - cat[0]) + abs(cell[1] - cat[1])

    best = -1

    def walk(cell, seen, worst):
        nonlocal best
        # Growing a path never raises its smallest distance, so a path that is
        # already no better than the best answer cannot lead to a better one.
        if worst <= best:
            return
        if cell == t:
            best = worst
            return
        for nxt in _neighbors(rows, cols, cell):
            if grid[nxt[0]][nxt[1]] != "#" and nxt not in seen:
                seen.add(nxt)
                walk(nxt, seen, min(worst, score(nxt)))
                seen.remove(nxt)

    walk(s, {s}, score(s))
    return best


def oracle_delay(times, n, k):
    """Walk every simple directed path from k and keep the shortest total per node."""
    shortest = {}

    def walk(node, seen, total):
        if node not in shortest or total < shortest[node]:
            shortest[node] = total
        for u, v, w in times:
            if u == node and v not in seen:
                seen.add(v)
                walk(v, seen, total + w)
                seen.remove(v)

    walk(k, {k}, 0)
    if len(shortest) < n:
        return -1
    return max(shortest.values())


def _outcome(fn, *args):
    """Return ("value", result) or ("raises", exception name) so both sides compare alike."""
    try:
        return ("value", fn(*args))
    except Exception as exc:  # the solution side may raise anything, and the test names it
        return ("raises", type(exc).__name__)


def _route_problem(grid, start, end, cost, route):
    """Describe what is wrong with a returned route, or return None when it is valid."""
    if not grid:
        return None if list(route) == [] else "route should be empty for an empty grid"
    rows, cols = len(grid), len(grid[0])
    cells = [tuple(cell) for cell in route]
    if not cells or cells[0] != tuple(start) or cells[-1] != tuple(end):
        return "route does not run from start to end"
    if not all(_inside(rows, cols, cell) for cell in cells):
        return "route leaves the grid"
    for (a, b), (c, d) in zip(cells, cells[1:]):
        if abs(a - c) + abs(b - d) != 1:
            return "route has a non-adjacent step"
    if max(grid[r][c] for r, c in cells) != cost:
        return "route maximum differs from the returned cost"
    return None


def _random_grid(rng):
    rows, cols = rng.randint(1, 5), rng.randint(1, 5)
    pool = [-4, -1, 0, 0, 1, 2, 2, 3, 5, 7, 9]
    if rng.random() < 0.15:
        pool = pool + [BIG, -BIG]
    grid = [[rng.choice(pool) for _ in range(cols)] for _ in range(rows)]
    start = (rng.randrange(rows), rng.randrange(cols))
    end = (rng.randrange(rows), rng.randrange(cols))
    if rng.random() < 0.08:
        end = start
    return grid, start, end


# Random edge values skip -1, because -1 is also the "no usable path" answer. An
# edge worth -1 would let a wrong "no path" reply match a real answer of -1, for
# example when a strict and an inclusive threshold are mixed up at -1.
SAFETY_VALUES = [v for v in range(-3, 10) if v != -1]


def _random_safety(rng):
    n = rng.randint(1, 7)
    edges = []
    for _ in range(rng.randint(0, 12)):
        u, v = rng.randrange(n), rng.randrange(n)
        edges.append((u, v, rng.choice(SAFETY_VALUES)))
    if edges and rng.random() < 0.3:
        u, v, w = rng.choice(edges)
        near = [x for x in SAFETY_VALUES if abs(x - w) <= 1]
        edges.append((u, v, rng.choice(near)))  # a parallel edge with a close value
    if edges and rng.random() < 0.4:
        threshold = rng.choice(edges)[2]  # a value sitting exactly at the threshold
    else:
        threshold = rng.randint(-4, 11)
    return n, edges, rng.randrange(n), rng.randrange(n), threshold, rng.random() < 0.5


def _random_mouse(rng, with_cat=True, with_cheese=True):
    rows, cols = rng.randint(1, 5), rng.randint(1, 5)
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    marks = ["S"] + (["T"] if with_cheese else []) + (["C"] if with_cat else [])
    if len(cells) < len(marks):
        return None
    grid = [["#" if rng.random() < 0.25 else "." for _ in range(cols)] for _ in range(rows)]
    for mark, (r, c) in zip(marks, rng.sample(cells, len(marks))):
        grid[r][c] = mark
    return ["".join(row) for row in grid]


def _random_delay(rng):
    n = rng.randint(1, 6)
    weights = [0, 1, 2, 3, 5, 9] if rng.random() < 0.85 else [0, 10 ** 9, 3 * 10 ** 9]
    times = [(rng.randint(1, n), rng.randint(1, n), rng.choice(weights))
             for _ in range(rng.randint(0, 12))]
    return times, n, rng.randint(1, n)


class BottleneckDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(label, got, want, inp):
            if got != want:
                self.fail(f"{label} got {got!r} want {want!r} seed {SEED} {inp!r}")

        def grid_case(grid, start, end):
            nonlocal checked
            inp = (grid, start, end)
            want = _outcome(oracle_grid, grid, start, end)
            same("min_max_path", _outcome(solution.min_max_path, [row[:] for row in grid], start, end),
                 want, inp)
            same("min_max_path_binary_search",
                 _outcome(solution.min_max_path_binary_search, [row[:] for row in grid], start, end),
                 want, inp)
            got = _outcome(solution.min_max_path_with_route, [row[:] for row in grid], start, end)
            if want[0] == "raises" or got[0] == "raises":
                same("min_max_path_with_route", got, want, inp)
            else:
                cost, route = got[1]
                same("min_max_path_with_route cost", ("value", cost), want, inp)
                problem = _route_problem(grid, start, end, cost, route)
                if problem is not None:
                    self.fail(f"min_max_path_with_route {problem}: {route!r} seed {SEED} {inp!r}")
            checked += 3

        def safety_case(n, edges, source, target, threshold, strict):
            nonlocal checked
            inp = (n, edges, source, target, threshold, strict)
            want = _outcome(oracle_safety, n, edges, source, target, threshold, strict)
            got = _outcome(solution.min_safety_path, n, list(edges), source, target, threshold, strict)
            same("min_safety_path", got, want, inp)
            checked += 1
            if strict:
                # The contract makes the strict test the default, so leaving the flag out must match.
                got = _outcome(solution.min_safety_path, n, list(edges), source, target, threshold)
                same("min_safety_path with the default flag", got, want, inp)
                checked += 1

        def reach_case(grid):
            nonlocal checked
            same("mouse_can_reach", _outcome(solution.mouse_can_reach, list(grid)),
                 _outcome(oracle_reach, grid), grid)
            checked += 1

        def cat_case(grid):
            nonlocal checked
            same("mouse_max_min_cat_distance", _outcome(solution.mouse_max_min_cat_distance, list(grid)),
                 _outcome(oracle_cat, grid), grid)
            checked += 1

        def delay_case(times, n, k):
            nonlocal checked
            same("network_delay_time", _outcome(solution.network_delay_time, list(times), n, k),
                 _outcome(oracle_delay, times, n, k), (times, n, k))
            checked += 1

        # Hand-picked edge cases first.
        for grid, start, end in [
            ([], (0, 0), (0, 0)),
            ([[7]], (0, 0), (0, 0)),
            ([[-5]], (0, 0), (0, 0)),
            ([[BIG]], (0, 0), (0, 0)),
            (SPIRAL, (0, 0), (4, 0)),
            (SPIRAL, (0, 0), (4, 4)),
            (SPIRAL, (4, 0), (0, 0)),
            (SPIRAL, (1, 1), (1, 1)),
            ([[0, 2], [1, 3]], (0, 0), (1, 1)),
            ([[5, 5], [5, 5]], (0, 0), (1, 1)),
            ([[1, BIG], [BIG, 2]], (0, 0), (1, 1)),
            ([[-3, -9], [-1, -2]], (0, 0), (1, 1)),
            ([[-BIG, BIG], [-BIG, -BIG]], (0, 0), (1, 1)),
            ([[0, 0, 0], [0, 0, 0], [0, 0, 50]], (0, 0), (2, 2)),
            ([[0, 0, 0], [0, 0, 0], [0, 0, 50]], (2, 2), (0, 0)),
            ([[3, 1, 4, 1, 5]], (0, 0), (0, 4)),
            ([[3], [1], [4], [1], [5]], (4, 0), (1, 0)),
            ([[1, 9, 1], [1, 9, 1], [1, 1, 1]], (0, 0), (0, 2)),
            ([[1]], (0, 0), (2, 2)),
            ([[1, 2]], (-1, 0), (0, 1)),
            ([[1, 2]], (0, 0), (0, 2)),
            ([[1], [2]], (0, 1), (0, 0)),
        ]:
            grid_case(grid, start, end)

        safety_edges = [(0, 1, 4), (1, 3, 6), (0, 2, 2), (2, 3, 9), (1, 2, 1)]
        negatives = [(0, 1, -5), (0, 1, 3), (1, 2, -7), (0, 2, 0)]
        for args in [
            (4, safety_edges, 0, 3, 10, True),
            (4, safety_edges, 0, 3, 6, True),
            (4, safety_edges, 0, 3, 6, False),
            (1, [], 0, 0, 0, True),
            (2, [(0, 1, 5)], 1, 1, 0, True),
            (4, [(0, 1, 1)], 0, 3, 100, True),
            (3, negatives, 0, 2, 10, True),
            (3, negatives, 0, 2, -5, True),
            (3, negatives, 0, 2, -5, False),
            (2, [(0, 0, 1), (0, 1, 4)], 0, 1, 5, True),
            (3, [(0, 1, 2), (1, 2, 2)], 2, 0, 2, False),
            (3, [(0, 1, 2), (1, 2, 2)], 2, 0, 2, True),
            (3, [(0, 1, 3), (1, 2, 3), (0, 2, 5)], 0, 2, 4, True),
        ]:
            safety_case(*args)

        for grid in [
            ["S.#", "..#", "#.T"],
            ["S#.", "##.", "..T"],
            ["S.."],
            ["..T"],
            ["ST"],
            ["S", "T"],
            ["SCT"],
            ["S#T"],
        ]:
            reach_case(grid)

        for grid in [
            ["S...T", "..C..", ".....", "....."],
            ["S.#", ".C.", "#.T"],
            ["S..", "#C#", "..T"],
            ["S...", "##.#", ".C..", "...T"],
            ["S#T", "C#."],
            ["S.T"],
            ["S#T"],
            ["SC", ".T"],
            ["S.#.T", "..#..", "....C"],
            ["SCT"],
            ["S", "C", "T"],
            ["CS.T"],
        ]:
            cat_case(grid)

        for args in [
            ([(2, 1, 1), (2, 3, 1), (3, 4, 1)], 4, 2),
            ([(1, 2, 1)], 2, 1),
            ([(1, 2, 1)], 2, 2),
            ([], 1, 1),
            ([(1, 1, 5), (1, 2, 7), (1, 2, 3)], 2, 1),
            ([(1, 2, 0), (2, 3, 0)], 3, 1),
            ([(1, 2, 10 ** 9), (2, 3, 10 ** 9), (1, 3, 3 * 10 ** 9)], 3, 1),
        ]:
            delay_case(*args)

        # Random small inputs. Each round feeds every function once, and the loop
        # runs at least 400 rounds so each function sees hundreds of random inputs,
        # not just enough rounds to reach 500 comparisons in total.
        rounds = 0
        while checked < 500 or rounds < 400:
            rounds += 1
            grid_case(*_random_grid(rng))
            safety_case(*_random_safety(rng))
            grid = _random_mouse(rng, with_cheese=rng.random() < 0.9)
            if grid is not None:
                reach_case(grid)
            grid = _random_mouse(rng, with_cat=rng.random() < 0.85)
            if grid is not None:
                cat_case(grid)
            delay_case(*_random_delay(rng))


if __name__ == "__main__":
    unittest.main()
