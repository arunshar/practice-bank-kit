import random
import unittest

from solution import (
    DIRECTION_NAMES,
    first_time_lit,
    lit_cells,
    lit_cells_at_time,
    lit_cells_with_mirrors,
)

STEP = {
    "N": (-1, 0), "NE": (-1, 1), "E": (0, 1), "SE": (1, 1),
    "S": (1, 0), "SW": (1, -1), "W": (0, -1), "NW": (-1, -1),
}
ORDER = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def brute(grid, houses, turns=0):
    """Walk every beam for a fixed number of steps with no memory of states."""
    h, w = len(grid), len(grid[0])
    lit = set()
    for row, col, names in houses:
        lit.add((row, col))
        for name in names:
            r, c = row, col
            dr, dc = STEP[ORDER[(ORDER.index(name) + 2 * turns) % 8]]
            for _ in range(8 * h * w + 1):
                r, c = r + dr, c + dc
                if not (0 <= r < h and 0 <= c < w) or grid[r][c] == "#":
                    break
                lit.add((r, c))
                if grid[r][c] == "/":
                    dr, dc = -dc, -dr
                elif grid[r][c] == "\\":
                    dr, dc = dc, dr
    return sorted(lit)


def random_case(rng, symbols):
    h, w = rng.randint(1, 6), rng.randint(1, 6)
    grid = ["".join(rng.choice(symbols) for _ in range(w)) for _ in range(h)]
    open_cells = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == "."]
    houses = []
    if open_cells:
        for _ in range(rng.randint(0, 4)):
            r, c = rng.choice(open_cells)
            houses.append((r, c, rng.sample(ORDER, rng.randint(1, 3))))
    return grid, houses


class BaseTests(unittest.TestCase):
    def test_example_wall_stops_beam(self):
        grid = [".....", "..#..", ".....", "....."]
        self.assertEqual(
            lit_cells(grid, [(1, 0, ["E", "S"])]),
            [(1, 0), (1, 1), (2, 0), (3, 0)],
        )

    def test_example_crossing_beams_and_pass_through(self):
        grid = ["...", "...", "..."]
        houses = [(1, 0, ["E"]), (0, 1, ["S"]), (1, 1, ["E"])]
        self.assertEqual(
            lit_cells(grid, houses), [(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)]
        )

    def test_crossing_beam_is_not_cut_short(self):
        grid = ["...", "...", "..."]
        houses = [(1, 0, ["E"]), (0, 1, ["S"])]
        self.assertIn((2, 1), lit_cells(grid, houses))

    def test_example_diagonal_passes_between_two_walls(self):
        self.assertEqual(lit_cells([".#", "#."], [(0, 0, ["SE"])]), [(0, 0), (1, 1)])

    def test_every_direction_from_the_centre(self):
        grid = ["..."] * 3
        for name in ORDER:
            dr, dc = STEP[name]
            self.assertEqual(
                lit_cells(grid, [(1, 1, [name])]), sorted([(1, 1), (1 + dr, 1 + dc)])
            )
        self.assertEqual(list(DIRECTION_NAMES), ORDER)

    def test_own_cell_lit_when_beam_blocked_at_once(self):
        self.assertEqual(lit_cells([".#"], [(0, 0, ["E"])]), [(0, 0)])
        self.assertEqual(lit_cells(["."], [(0, 0, ["N"])]), [(0, 0)])

    def test_no_wrap_at_the_edges(self):
        self.assertEqual(lit_cells(["..."], [(0, 0, ["W"])]), [(0, 0)])
        self.assertEqual(lit_cells([".", ".", "."], [(0, 0, ["N"])]), [(0, 0)])

    def test_same_cell_twice_is_a_union(self):
        self.assertEqual(
            lit_cells(["..."], [(0, 1, ["E"]), (0, 1, ["W"])]), [(0, 0), (0, 1), (0, 2)]
        )

    def test_empty_inputs(self):
        self.assertEqual(lit_cells([], []), [])
        self.assertEqual(lit_cells([""], []), [])
        self.assertEqual(lit_cells([".."], []), [])

    def test_invalid_inputs(self):
        bad = [
            ([".."], [(-1, 0, ["E"])]),
            ([".."], [(0, -1, ["E"])]),
            ([".."], [(1, 0, ["E"])]),
            ([".."], [(0, 2, ["E"])]),
            ([".#"], [(0, 1, ["W"])]),
            ([".."], [(0, 0, [])]),
            (["..", ".."], [(0, 0, "SE")]),
            ([".."], [(0, 0, ["X"])]),
            (["..", "."], []),
            ([".x"], []),
            ([".\\"], []),
            ([], [(0, 0, ["E"])]),
        ]
        for grid, houses in bad:
            with self.subTest(grid=grid, houses=houses):
                with self.assertRaises(ValueError):
                    lit_cells(grid, houses)

    def test_large_grid_with_many_lighthouses(self):
        grid = ["." * 200] * 100
        houses = [(r, c, ["E", "W"]) for r in range(100) for c in range(200)]
        self.assertEqual(len(lit_cells(grid, houses)), 20000)

    def test_random_against_brute_force(self):
        rng = random.Random(58)
        for _ in range(600):
            grid, houses = random_case(rng, "...#")
            self.assertEqual(lit_cells(grid, houses), brute(grid, houses), (grid, houses))


class MirrorTests(unittest.TestCase):
    def test_example_one_turn(self):
        grid = ["..\\", "...", "..."]
        self.assertEqual(
            lit_cells_with_mirrors(grid, [(0, 0, ["E"])]),
            [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)],
        )

    def test_closed_loop_ends(self):
        grid = ["/.\\", "...", "\\./"]
        lit = lit_cells_with_mirrors(grid, [(0, 1, ["E"])])
        self.assertEqual(len(lit), 8)
        self.assertNotIn((1, 1), lit)

    def test_diagonal_beam_reverses(self):
        grid = ["...", "./.", "..."]
        self.assertEqual(
            lit_cells_with_mirrors(grid, [(0, 0, ["SE"])]), [(0, 0), (1, 1)]
        )

    def test_lighthouse_on_mirror_rejected(self):
        with self.assertRaises(ValueError):
            lit_cells_with_mirrors(["/."], [(0, 0, ["E"])])

    def test_random_against_brute_force(self):
        rng = random.Random(581)
        for _ in range(600):
            grid, houses = random_case(rng, "....#/\\")
            self.assertEqual(
                lit_cells_with_mirrors(grid, houses), brute(grid, houses), (grid, houses)
            )


class RotationTests(unittest.TestCase):
    GRID = ["...", "...", "..."]
    HOUSE = [(1, 1, ["N"])]

    def test_clockwise_order_and_period(self):
        expected = [(0, 1), (1, 2), (2, 1), (1, 0)]
        for t, cell in enumerate(expected * 2):
            self.assertEqual(
                lit_cells_at_time(self.GRID, self.HOUSE, t), sorted([(1, 1), cell])
            )

    def test_first_time(self):
        self.assertEqual(first_time_lit(self.GRID, self.HOUSE, (1, 1)), 0)
        self.assertEqual(first_time_lit(self.GRID, self.HOUSE, (2, 1)), 2)
        self.assertEqual(first_time_lit(self.GRID, self.HOUSE, (1, 0)), 3)
        self.assertIsNone(first_time_lit(self.GRID, self.HOUSE, (0, 0)))
        self.assertIsNone(first_time_lit([".#"], [(0, 0, ["E"])], (0, 1)))
        self.assertIsNone(first_time_lit(["."], [], (0, 0)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            lit_cells_at_time(self.GRID, self.HOUSE, -1)
        for target in [(-1, 0), (0, -1), (3, 0), (0, 3)]:
            with self.assertRaises(ValueError):
                first_time_lit(self.GRID, self.HOUSE, target)
        with self.assertRaises(ValueError):
            first_time_lit([], [], (0, 0))

    def test_random_against_brute_force(self):
        rng = random.Random(582)
        for _ in range(300):
            grid, houses = random_case(rng, "...#")
            t = rng.randint(0, 9)
            self.assertEqual(lit_cells_at_time(grid, houses, t), brute(grid, houses, t))
            target = (rng.randrange(len(grid)), rng.randrange(len(grid[0])))
            want = next(
                (k for k in range(4) if target in brute(grid, houses, k)), None
            )
            self.assertEqual(first_time_lit(grid, houses, target), want)


class AdversarialTests(unittest.TestCase):
    def test_directions_must_be_a_list_or_tuple(self):
        for names in ((n for n in ["E"]), {"E"}, None):
            with self.assertRaises(ValueError):
                lit_cells([".."], [(0, 0, names)])

    def test_very_long_beam_needs_no_recursion(self):
        lit = lit_cells(["." * 100_000], [(0, 0, ["E"])])
        self.assertEqual((len(lit), lit[0], lit[-1]), (100_000, (0, 0), (0, 99_999)))


if __name__ == "__main__":
    unittest.main()
