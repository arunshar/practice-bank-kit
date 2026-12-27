import random
import unittest

from solution import (
    min_moves,
    min_moves_from_text,
    min_moves_jumping,
    min_moves_with_turns,
    shortest_route,
)

DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0))
ALL = (min_moves, shortest_route, min_moves_with_turns, min_moves_jumping)


def is_free(grid, cell):
    r, c = cell
    return 1 <= r <= len(grid) and 1 <= c <= len(grid[0]) and grid[r - 1][c - 1] == "."


def straight(grid, k, cell):
    """All cells one base move away, checked one landing cell at a time."""
    out = set()
    for dr, dc in DIRECTIONS:
        for length in range(1, k + 1):
            path = [(cell[0] + dr * i, cell[1] + dc * i) for i in range(1, length + 1)]
            if all(is_free(grid, p) for p in path):
                out.add(path[-1])
    return out


def jumping(grid, k, cell):
    ends = {
        (cell[0] + dr * i, cell[1] + dc * i)
        for dr, dc in DIRECTIONS
        for i in range(1, k + 1)
    }
    return {p for p in ends if is_free(grid, p)}


def turning(grid, k, cell):
    seen = {cell}
    for _ in range(k):
        seen |= {q for p in seen for q in straight(grid, 1, p)}
    return seen


def brute(grid, k, start, target, one_move):
    """Grow the set of cells reachable within t moves until it stops growing."""
    reached, moves = {start}, 0
    while target not in reached:
        larger = reached | {q for p in reached for q in one_move(grid, k, p)}
        if larger == reached:
            return -1
        reached, moves = larger, moves + 1
    return moves


def random_case(rng, max_side=6):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    density = rng.choice([0.0, 0.15, 0.3, 0.5])
    grid = [
        "".join("#" if rng.random() < density else "." for _ in range(cols))
        for _ in range(rows)
    ]
    free = [
        (r, c)
        for r in range(1, rows + 1)
        for c in range(1, cols + 1)
        if grid[r - 1][c - 1] == "."
    ]
    if not free:
        return random_case(rng, max_side)
    return grid, rng.randint(1, max_side + 1), rng.choice(free), rng.choice(free)


class TestExamples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_moves(["...", "...", "..."], 2, (1, 1), (3, 3)), 2)

    def test_source_example_as_text(self):
        self.assertEqual(min_moves_from_text("3 3 2\n...\n...\n...\n1 1 3 3\n"), 2)

    def test_single_cell_moves(self):
        self.assertEqual(min_moves(["...", "...", "..."], 1, (1, 1), (3, 3)), 4)

    def test_detour(self):
        self.assertEqual(min_moves([".#.", ".#.", "..."], 2, (1, 1), (1, 3)), 3)

    def test_unreachable(self):
        grid = [".#.", ".#."]
        self.assertEqual(min_moves(grid, 5, (1, 1), (1, 3)), -1)
        self.assertIsNone(shortest_route(grid, 5, (1, 1), (1, 3)))
        self.assertEqual(min_moves_with_turns(grid, 5, (1, 1), (1, 3)), -1)

    def test_crossing_example(self):
        grid = ["#..", "...", "..#"]
        self.assertEqual(min_moves(grid, 2, (3, 1), (1, 3)), 3)

    def test_two_ways_into_the_same_cell(self):
        self.assertEqual(min_moves(["...", "..#"], 2, (2, 1), (1, 3)), 2)

    def test_variant_examples(self):
        open_grid = ["...", "...", "..."]
        self.assertEqual(min_moves_with_turns(open_grid, 4, (1, 1), (3, 3)), 1)
        self.assertEqual(min_moves_with_turns(open_grid, 3, (1, 1), (3, 3)), 2)
        self.assertEqual(min_moves_jumping([".#."], 2, (1, 1), (1, 3)), 1)
        self.assertEqual(min_moves_jumping([".#."], 1, (1, 1), (1, 3)), -1)
        self.assertEqual(min_moves([".#."], 2, (1, 1), (1, 3)), -1)


class TestEdges(unittest.TestCase):
    def test_start_is_target(self):
        for solve in (min_moves, min_moves_with_turns, min_moves_jumping):
            self.assertEqual(solve(["."], 1, (1, 1), (1, 1)), 0)
        self.assertEqual(shortest_route([".."], 3, (1, 2), (1, 2)), [(1, 2)])

    def test_move_length_boundary(self):
        row = ["......"]  # five cells from end to end
        self.assertEqual([min_moves(row, k, (1, 1), (1, 6)) for k in range(1, 8)],
                         [5, 3, 2, 2, 1, 1, 1])
        column = ["."] * 6
        self.assertEqual(min_moves(column, 4, (6, 1), (1, 1)), 2)
        self.assertEqual(min_moves(column, 5, (6, 1), (1, 1)), 1)

    def test_rows_come_first(self):
        # (1, 4) is inside this grid only when the row is the first number.
        self.assertEqual(min_moves(["....", "...."], 3, (1, 1), (1, 4)), 1)
        with self.assertRaises(ValueError):
            min_moves(["....", "...."], 3, (1, 1), (4, 1))

    def test_no_wrap_around_the_edge(self):
        self.assertEqual(min_moves([".#.", "###", ".#."], 9, (1, 1), (3, 3)), -1)
        self.assertEqual(min_moves(["..#", "#.."], 9, (1, 1), (2, 3)), 3)

    def test_input_is_not_changed(self):
        grid = [".#.", "..."]
        shortest_route(grid, 2, (1, 1), (1, 3))
        self.assertEqual(grid, [".#.", "..."])

    def test_cells_given_as_lists(self):
        self.assertEqual(shortest_route(["..."], 2, [1, 1], [1, 3]), [(1, 1), (1, 3)])
        self.assertEqual(shortest_route(["."], 2, [1, 1], [1, 1]), [(1, 1)])

    def test_jump_lands_exactly_k_away(self):
        self.assertEqual(min_moves_jumping([".###."], 4, (1, 1), (1, 5)), 1)
        self.assertEqual(min_moves_jumping([".###."], 3, (1, 1), (1, 5)), -1)
        self.assertEqual(min_moves_jumping([".#.#."], 3, (1, 1), (1, 5)), 2)

    def test_very_large_k(self):
        self.assertEqual(min_moves(["...", "..."], 10**30, (1, 1), (2, 3)), 2)

    def test_open_grid_needs_ceil_per_axis(self):
        grid = ["." * 400] * 300
        self.assertEqual(min_moves(grid, 7, (1, 1), (300, 400)), 43 + 57)
        self.assertEqual(min_moves(grid, 1000, (1, 1), (300, 400)), 2)

    def test_long_corridor(self):
        # Full rows joined by one free cell on alternating sides.
        side = 101
        grid = [
            "." * side if r % 2 == 0
            else ("#" * (side - 1) + "." if r % 4 == 1 else "." + "#" * (side - 1))
            for r in range(side)
        ]
        self.assertEqual(min_moves(grid, 1000, (1, 1), (side, side)), 101)
        self.assertEqual(min_moves(grid, 1, (1, 1), (side, side)), 51 * 100 + 100)


class TestInvalid(unittest.TestCase):
    def assert_rejected(self, *args):
        for solve in ALL:
            with self.subTest(solve=solve.__name__, args=args):
                with self.assertRaises(ValueError):
                    solve(*args)

    def test_grid(self):
        for grid in ([], [""], ["..", "."], ["..", ".x"], [". ", ".."]):
            self.assert_rejected(grid, 1, (1, 1), (1, 1))

    def test_k(self):
        for k in (0, -1, 1.0, True, "1"):
            self.assert_rejected([".."], k, (1, 1), (1, 2))

    def test_cells(self):
        grid = ["..", ".#"]
        for bad in ((0, 1), (1, 0), (-1, 1), (1, -1), (3, 1), (1, 3), (2, 2),
                    (1,), (1, 1, 1), (1.0, 1), (True, 1), None, 5, "11", {1, 2}):
            self.assert_rejected(grid, 1, bad, (1, 1))
            self.assert_rejected(grid, 1, (1, 1), bad)


class TestText(unittest.TestCase):
    def test_accepts_blank_lines_and_crlf(self):
        self.assertEqual(min_moves_from_text("2 3 1\r\n.#.\r\n...\r\n\r\n1 1 1 3\r\n"), 4)

    def test_rejects_malformed_text(self):
        for text in (
            "", "\n\n", "1 1 1", "1 1\n.\n1 1 1 1", "2 1 1\n.\n1 1 1 1",
            "1 2 1\n.\n1 1 1 1", "1 1 1\n.\n1 1 1", "1 1 0\n.\n1 1 1 1",
            "0 1 1\n1 1 1 1", "1 1 -1\n.\n1 1 1 1", "1 1 \u0661\n.\n1 1 1 1",
            "1 1 1_0\n.\n1 1 1 1", "1 1 1\n.\n0 1 1 1",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    min_moves_from_text(text)


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(85)
        for _ in range(1500):
            case = random_case(rng)
            with self.subTest(case=case):
                grid, k, start, target = case
                expected = brute(*case, straight)
                self.assertEqual(min_moves(*case), expected)
                text = "\n".join(
                    [f"{len(grid)} {len(grid[0])} {k}", *grid,
                     f"{start[0]} {start[1]} {target[0]} {target[1]}"]
                )
                self.assertEqual(min_moves_from_text(text), expected)
                self.assertEqual(min_moves_with_turns(*case), brute(*case, turning))
                self.assertEqual(min_moves_jumping(*case), brute(*case, jumping))

    def test_routes_are_valid_and_shortest(self):
        rng = random.Random(850)
        for _ in range(800):
            grid, k, start, target = random_case(rng)
            with self.subTest(grid=grid, k=k, start=start, target=target):
                expected = brute(grid, k, start, target, straight)
                route = shortest_route(grid, k, start, target)
                if expected == -1:
                    self.assertIsNone(route)
                    continue
                self.assertEqual(len(route), expected + 1)
                self.assertEqual((route[0], route[-1]), (start, target))
                for here, there in zip(route, route[1:]):
                    self.assertIn(there, straight(grid, k, here))


if __name__ == "__main__":
    unittest.main()
