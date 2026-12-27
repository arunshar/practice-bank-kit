"""Tests for u011. Run with: practicebank test u011 --target solution"""
import random
import unittest
from heapq import heappop, heappush

from solution import (
    best_metrics_moves_before_capacity,
    best_route,
    best_route_metrics,
    fewest_moves_with_capacity,
)

DETOUR = [
    "S.....D",
    "...C...",
]
TWO_GATES = [
    "SC......D",
    ".#######.",
    "....C....",
]
JOIN = [
    "...C...####",
    "S#####C####",
    "C....C....D",
]
DEAD_END = [
    "S...D",
    "##C##",
]
UNREACHABLE = [
    "S.#.D",
    "C.#.C",
]


def find(grid, mark):
    """Return the only cell that holds mark."""
    return next(
        (r, c) for r, row in enumerate(grid) for c, cell in enumerate(row) if cell == mark
    )


def neighbours(grid, cell):
    """Yield the open cells next to cell."""
    for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        r, c = cell[0] + dr, cell[1] + dc
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] != "#":
            yield r, c


def measure(grid, route):
    """Check that route is legal and return its (charges, capacity, moves)."""
    assert route[0] == find(grid, "S") and route[-1] == find(grid, "D")
    charges = longest = since = 0
    for before, after in zip(route, route[1:]):
        assert after in set(neighbours(grid, before)), (before, after)
        since += 1
        longest = max(longest, since)
        if grid[after[0]][after[1]] == "C":
            charges += 1
            since = 0
    return charges, longest, len(route) - 1


def all_metrics(grid, distinct=False):
    """Return the metrics of every walk with at most cells + 2 moves. Cells may repeat.

    With distinct=True, a charger that is entered twice counts once.
    """
    start, goal = find(grid, "S"), find(grid, "D")
    limit = len(grid) * len(grid[0]) + 2
    states = {(start, frozenset() if distinct else 0, 0, 0)}
    results = set()
    for moves in range(1, limit + 1):
        reached = set()
        for cell, used, longest, since in states:
            for nxt in neighbours(grid, cell):
                need, now, step = used, since + 1, max(longest, since + 1)
                if nxt == goal:
                    results.add((len(used) if distinct else used, step, moves))
                    continue
                if grid[nxt[0]][nxt[1]] == "C":
                    need, now = (used | {nxt} if distinct else used + 1), 0
                reached.add((nxt, need, step, now))
        states = reached
    return results


def brute_with_capacity(grid, capacity):
    """Step through every (cell, battery) pair, one move at a time."""
    start, goal = find(grid, "S"), find(grid, "D")
    states = seen = {(start, capacity)}
    moves = 0
    while states:
        if any(cell == goal for cell, _ in states):
            return moves
        reached = set()
        for cell, left in states:
            if left:
                for nxt in neighbours(grid, cell):
                    charged = grid[nxt[0]][nxt[1]] == "C"
                    reached.add((nxt, capacity if charged else left - 1))
        states = reached - seen
        seen = seen | reached
        moves += 1
    return None


def state_search(grid):
    """Search (cell, moves since refill) twice: first for capacity, then for moves."""
    start, goal = find(grid, "S"), find(grid, "D")

    def run(limit, want_moves):
        heap, closed = [(0, 0, 0, start)], set()
        while heap:
            charges, value, since, cell = heappop(heap)
            if cell == goal:
                return charges, value
            if (cell, since) in closed or since == limit:
                continue
            closed.add((cell, since))
            for nxt in neighbours(grid, cell):
                charged = grid[nxt[0]][nxt[1]] == "C"
                score = value + 1 if want_moves else max(value, since + 1)
                heappush(heap, (charges + charged, score, 0 if charged else since + 1, nxt))
        return None

    first = run(len(grid) * len(grid[0]), False)
    return None if first is None else (*first, run(first[1], True)[1])


def random_grid(rng, max_cells, palette):
    rows = rng.randint(1, 4)
    cols = rng.randint(2, max(2, max_cells // rows))
    cells = [rng.choice(palette) for _ in range(rows * cols)]
    s, d = rng.sample(range(rows * cols), 2)
    cells[s], cells[d] = "S", "D"
    return ["".join(cells[r * cols:(r + 1) * cols]) for r in range(rows)]


class ExampleTests(unittest.TestCase):
    def test_no_charger_needed(self):
        self.assertEqual(best_route_metrics(["S..D"]), (0, 3, 3))

    def test_detour_that_adds_a_charge_loses(self):
        self.assertEqual(best_route_metrics(DETOUR), (0, 6, 6))

    def test_capacity_comes_before_moves(self):
        self.assertEqual(best_route_metrics(TWO_GATES), (1, 6, 12))

    def test_moves_break_the_last_tie(self):
        self.assertEqual(best_route_metrics(JOIN), (2, 5, 11))

    def test_unreachable(self):
        for function in (best_route_metrics, best_route, best_metrics_moves_before_capacity):
            self.assertIsNone(function(UNREACHABLE))
        self.assertIsNone(fewest_moves_with_capacity(UNREACHABLE, 100))

    def test_moves_before_capacity(self):
        self.assertEqual(best_metrics_moves_before_capacity(TWO_GATES), (1, 7, 8))
        self.assertEqual(best_metrics_moves_before_capacity(DETOUR), (0, 6, 6))

    def test_capacity_breaks_the_last_tie_when_moves_come_first(self):
        # Both ways around have 7 moves. Their longest stretches are 5 and 3.
        ring = ["SC..#", ".##.#", ".##.#", "C..CD"]
        flipped = ["S..C#", "C##.#", ".##.#", "...CD"]
        self.assertEqual(best_metrics_moves_before_capacity(ring), (2, 3, 7))
        self.assertEqual(best_metrics_moves_before_capacity(flipped), (2, 3, 7))
        self.assertEqual(best_route_metrics(ring), (2, 3, 7))

    def test_moves_tie_from_the_other_side(self):
        flipped = [row for row in reversed(JOIN)]
        self.assertEqual(best_route_metrics(flipped), (2, 5, 11))

    def test_fixed_capacity(self):
        self.assertEqual(fewest_moves_with_capacity(DEAD_END, 4), 4)
        self.assertEqual(fewest_moves_with_capacity(DEAD_END, 3), 6)
        self.assertIsNone(fewest_moves_with_capacity(DEAD_END, 2))
        self.assertEqual(best_route_metrics(DEAD_END), (0, 4, 4))


class EdgeTests(unittest.TestCase):
    def test_start_next_to_destination(self):
        self.assertEqual(best_route_metrics(["SD"]), (0, 1, 1))
        self.assertEqual(best_route(["SD"]), [(0, 0), (0, 1)])
        self.assertEqual(fewest_moves_with_capacity(["SD"], 1), 1)
        self.assertIsNone(fewest_moves_with_capacity(["SD"], 0))

    def test_charger_that_must_be_crossed(self):
        self.assertEqual(best_route_metrics(["S.C...D"]), (1, 4, 6))
        self.assertEqual(best_route_metrics(["SCCD"]), (2, 1, 3))

    def test_longest_stretch_can_be_first_middle_or_last(self):
        self.assertEqual(best_route_metrics(["S..C.CD"]), (2, 3, 6))
        self.assertEqual(best_route_metrics(["SC..C.D"]), (2, 3, 6))
        self.assertEqual(best_route_metrics(["SC.C..D"]), (2, 3, 6))

    def test_trip_ends_at_destination(self):
        # The charger behind D cannot be reached, because entering D ends the trip.
        self.assertEqual(best_route_metrics(["S..DC"]), (0, 3, 3))
        self.assertIsNone(fewest_moves_with_capacity(["S..DC"], 2))

    def test_start_may_be_crossed_again(self):
        self.assertEqual(fewest_moves_with_capacity(["CS..D"], 3), 3)
        self.assertEqual(fewest_moves_with_capacity([".CS...D"], 4), 4)
        self.assertIsNone(fewest_moves_with_capacity(["CS..D"], 2))
        # From the charger on the left, the only way right crosses S.
        self.assertIsNone(best_route_metrics(["CS#D"]))

    def test_invalid_input(self):
        bad = [
            [], [""], ["S.", "D"], ["S.X", "..D"], ["..D"], ["S.."],
            ["SSD"], ["SDD"], ["s.D"], ["S D"],
        ]
        for grid in bad:
            for function in (best_route_metrics, best_route, best_metrics_moves_before_capacity):
                with self.subTest(grid=grid, function=function.__name__):
                    self.assertRaises(ValueError, function, grid)
            with self.subTest(grid=grid, function="fewest_moves_with_capacity"):
                self.assertRaises(ValueError, fewest_moves_with_capacity, grid, 3)
        self.assertRaises(ValueError, fewest_moves_with_capacity, ["SD"], -1)

    def test_look_alike_marks_are_rejected(self):
        for grid in (["\u0405.D"], ["S\uff0eD"], ["S\u0421D"], ["S\nD"]):
            with self.subTest(grid=grid):
                self.assertRaises(ValueError, best_route_metrics, grid)

    def test_early_capacity_lead_is_lost_on_the_last_stretch(self):
        # The upper way has the shorter first stretches, but the last one has 5 moves.
        # Without the long tail, the upper way wins on capacity.
        self.assertEqual(best_route_metrics(JOIN), (2, 5, 11))
        short_tail = [row[:9] + end for row, end in zip(JOIN, ("#", "#", "D"))]
        self.assertEqual(best_route_metrics(short_tail), (2, 4, 12))

    def test_input_is_not_changed(self):
        grid = list(JOIN)
        best_route(grid)
        self.assertEqual(grid, JOIN)

    def test_large_grid(self):
        size = 120
        grid = [["."] * size for _ in range(size)]
        grid[0][0], grid[-1][-1] = "S", "D"
        self.assertEqual(
            best_route_metrics(["".join(row) for row in grid]), (0, 238, 238)
        )
        # One long corridor. A recursive search would go too deep here.
        corridor = "S" + "." * 5000 + "C" + "." * 4000 + "D"
        self.assertEqual(best_route_metrics([corridor]), (1, 5001, 9002))
        self.assertEqual(len(best_route([corridor])), 9003)


class RouteTests(unittest.TestCase):
    def test_route_matches_metrics(self):
        for grid in (["S..D"], DETOUR, TWO_GATES, JOIN, DEAD_END, ["SCCD"]):
            with self.subTest(grid=grid):
                self.assertEqual(measure(grid, best_route(grid)), best_route_metrics(grid))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(11)
        solved = 0
        for _ in range(500):
            grid = random_grid(rng, 12, "...CC#")
            walks = all_metrics(grid)
            with self.subTest(grid=grid):
                expected = min(walks, default=None)
                self.assertEqual(best_route_metrics(grid), expected)
                route = best_route(grid)
                if expected is None:
                    self.assertIsNone(route)
                    self.assertIsNone(best_metrics_moves_before_capacity(grid))
                    continue
                solved += 1
                self.assertEqual(measure(grid, route), expected)
                self.assertEqual(len(set(route)), len(route))
                k, m, t = min((k, t, m) for k, m, t in walks)
                self.assertEqual(best_metrics_moves_before_capacity(grid), (k, t, m))
        self.assertGreater(solved, 150)

    def test_larger_grids_against_state_search(self):
        rng = random.Random(14)
        solved = 0
        for _ in range(400):
            cells = [rng.choice("......CC##") for _ in range(56)]
            s, d = rng.sample(range(56), 2)
            cells[s], cells[d] = "S", "D"
            grid = ["".join(cells[i:i + 8]) for i in range(0, 56, 8)]
            with self.subTest(grid=grid):
                expected = state_search(grid)
                solved += expected is not None
                self.assertEqual(best_route_metrics(grid), expected)
        self.assertGreater(solved, 150)

    def test_counting_a_charger_once_gives_the_same_answer(self):
        rng = random.Random(12)
        for _ in range(100):
            grid = random_grid(rng, 9, "..CC#")
            with self.subTest(grid=grid):
                expected = min(all_metrics(grid, distinct=True), default=None)
                self.assertEqual(best_route_metrics(grid), expected)

    def test_fixed_capacity_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(400):
            grid = random_grid(rng, 20, "....C##")
            capacity = rng.randint(0, 7)
            with self.subTest(grid=grid, capacity=capacity):
                self.assertEqual(
                    fewest_moves_with_capacity(grid, capacity),
                    brute_with_capacity(grid, capacity),
                )


if __name__ == "__main__":
    unittest.main()
