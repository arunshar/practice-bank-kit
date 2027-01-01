import copy
import random
import unittest

from solution import (
    cheapest_gate_costs,
    fill_gate_distances,
    minutes_until_all_rotten,
    nearest_gates,
    nearest_zero_distances,
    open_gate,
)

E = 2147483647
INF = float("inf")


def first_example():
    return [[E, 0, E, E], [E, -1, -1, E], [E, E, E, 0]]


def relax(weights, sources):
    """Brute force: repeat full sweeps until no total gets smaller.

    weights uses -1 for a wall and otherwise the cost to leave the cell.
    """
    rows, cols = len(weights), len(weights[0])
    best = [[INF] * cols for _ in range(rows)]
    for r, c in sources:
        best[r][c] = 0
    moved = True
    while moved:
        moved = False
        for r in range(rows):
            for c in range(cols):
                if weights[r][c] == -1:
                    continue
                for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                    a, b = r + dr, c + dc
                    if 0 <= a < rows and 0 <= b < cols and weights[a][b] != -1:
                        if best[a][b] + weights[r][c] < best[r][c]:
                            best[r][c] = best[a][b] + weights[r][c]
                            moved = True
    return best


def cells_with(grid, wanted):
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == wanted
    ]


def brute_fill(rooms):
    unit = [[-1 if v == -1 else 1 for v in row] for row in rooms]
    best = relax(unit, cells_with(rooms, 0))
    return [
        [-1 if v == -1 else (E if d == INF else d) for v, d in zip(row, line)]
        for row, line in zip(rooms, best)
    ]


def brute_owner(rooms):
    unit = [[-1 if v == -1 else 1 for v in row] for row in rooms]
    tables = [(gate, relax(unit, [gate])) for gate in cells_with(rooms, 0)]
    result = []
    for r, row in enumerate(rooms):
        line = []
        for c in range(len(row)):
            options = [(t[r][c], g) for g, t in tables if t[r][c] != INF]
            line.append(min(options)[1] if options else None)
        result.append(line)
    return result


def random_rooms(rng):
    rows, cols = rng.randint(1, 6), rng.randint(1, 6)
    weights = rng.choice([(3, 1, 6), (5, 1, 5), (1, 3, 6), (1, 0, 4)])
    return [rng.choices([-1, 0, E], weights, k=cols) for _ in range(rows)]


def brute_zero(matrix):
    best = relax([[1] * len(row) for row in matrix], cells_with(matrix, 0))
    return [[None if d == INF else d for d in row] for row in best]


def brute_rot(grid):
    """Rebuild the whole grid once per minute until nothing changes."""
    minutes = 0
    while True:
        rotten = set(cells_with(grid, 2))
        following = [
            [
                2 if value == 1 and rotten & {(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)}
                else value
                for c, value in enumerate(row)
            ]
            for r, row in enumerate(grid)
        ]
        if following == grid:
            return -1 if cells_with(grid, 1) else minutes
        grid = following
        minutes += 1


class FillTests(unittest.TestCase):
    def check(self, rooms, expected):
        self.assertIsNone(fill_gate_distances(rooms))
        self.assertEqual(rooms, expected)

    def test_example_two_gates(self):
        self.check(
            first_example(), [[1, 0, 1, 2], [2, -1, -1, 1], [3, 2, 1, 0]]
        )

    def test_example_four_by_four(self):
        self.check(
            [[0, E, -1, E], [E, -1, E, E], [E, E, E, -1], [E, -1, E, 0]],
            [[0, 1, -1, 5], [1, -1, 3, 4], [2, 3, 2, -1], [3, -1, 1, 0]],
        )

    def test_example_walk_around_wall(self):
        self.check(
            [[0, -1, E], [E, -1, E], [E, E, E]],
            [[0, -1, 6], [1, -1, 5], [2, 3, 4]],
        )

    def test_example_cut_off(self):
        self.check([[0, -1, E]], [[0, -1, E]])

    def test_example_no_gate(self):
        self.check([[E, E], [E, E]], [[E, E], [E, E]])

    def test_corner_touch_is_not_a_step(self):
        self.check([[0, -1], [-1, E]], [[0, -1], [-1, E]])

    def test_empty_and_single_cells(self):
        for grid in ([], [[]], [[0]], [[-1]], [[E]]):
            self.check(copy.deepcopy(grid), grid)

    def test_no_wrap_around_the_edges(self):
        self.check([[0, E, E, E]], [[0, 1, 2, 3]])
        self.check([[0], [E], [E], [E]], [[0], [1], [2], [3]])

    def test_change_is_in_place(self):
        rooms = [[0, E]]
        row = rooms[0]
        fill_gate_distances(rooms)
        self.assertIs(rooms[0], row)
        self.assertEqual(row, [0, 1])

    def test_bad_input_raises_and_changes_nothing(self):
        for bad in (
            [[0, E], [E]],
            [[0, E], [E, 5]],
            [[0, E], [E, -2]],
            [[0, E], [E, None]],
            [[0, E], [E, False]],
            [[0, E], [E, "0"]],
        ):
            before = copy.deepcopy(bad)
            with self.assertRaises(ValueError):
                fill_gate_distances(bad)
            self.assertEqual(bad, before)

    def test_second_call_on_a_filled_grid_raises(self):
        rooms = first_example()
        fill_gate_distances(rooms)
        with self.assertRaises(ValueError):
            fill_gate_distances(rooms)

    def test_long_corridor(self):
        size = 50000
        rooms = [[0] + [E] * (size - 1)]
        fill_gate_distances(rooms)
        self.assertEqual(rooms, [list(range(size))])

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(500):
            rooms = random_rooms(rng)
            expected = brute_fill(rooms)
            fill_gate_distances(rooms)
            self.assertEqual(rooms, expected)


class NearestZeroTests(unittest.TestCase):
    def test_examples(self):
        matrix = [[1, 1, 1], [0, 1, 1], [1, 1, 1], [1, 1, 0]]
        before = copy.deepcopy(matrix)
        self.assertEqual(
            nearest_zero_distances(matrix), [[1, 2, 3], [0, 1, 2], [1, 2, 1], [2, 1, 0]]
        )
        self.assertEqual(matrix, before)

    def test_no_zero_all_zero_and_empty(self):
        self.assertEqual(nearest_zero_distances([[1, 1]]), [[None, None]])
        self.assertEqual(nearest_zero_distances([[0, 0], [0, 0]]), [[0, 0], [0, 0]])
        self.assertEqual(nearest_zero_distances([]), [])
        self.assertEqual(nearest_zero_distances([[]]), [[]])

    def test_bad_input(self):
        for bad in ([[0, 1], [1]], [[0, 2]], [[0, -1]], [[0, True]], [["0"]], [[None]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                nearest_zero_distances(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(542)
        for _ in range(400):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            matrix = [rng.choices([0, 1], [1, 5], k=cols) for _ in range(rows)]
            self.assertEqual(nearest_zero_distances(matrix), brute_zero(matrix))


class RottenTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([[2, 1, 1], [0, 1, 1], [1, 0, 1]], -1),
            ([[2, 1, 1], [0, 1, 1], [0, 0, 1]], 4),
            ([[2, 1, 1, 1, 2]], 2),
            ([[0, 2]], 0),
            ([[0, 1]], -1),
            ([[0, 0]], 0),
            ([], 0),
            ([[]], 0),
        ]
        for grid, expected in cases:
            before = copy.deepcopy(grid)
            with self.subTest(grid=grid):
                self.assertEqual(minutes_until_all_rotten(grid), expected)
                self.assertEqual(grid, before)

    def test_rotten_oranges_that_reach_nothing_do_not_add_time(self):
        self.assertEqual(minutes_until_all_rotten([[2, 1, 0, 2, 2]]), 1)
        self.assertEqual(minutes_until_all_rotten([[2, 2], [2, 2]]), 0)

    def test_corner_touch_does_not_spread(self):
        self.assertEqual(minutes_until_all_rotten([[2, 0], [0, 1]]), -1)

    def test_bad_input(self):
        for bad in ([[2, 1], [1]], [[3]], [[-1]], [[2, True]], [["2"]], [[1.0]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                minutes_until_all_rotten(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(994)
        for _ in range(500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            weights = rng.choice([(1, 6, 1), (2, 4, 1), (1, 9, 0)])
            grid = [rng.choices([0, 1, 2], weights, k=cols) for _ in range(rows)]
            self.assertEqual(minutes_until_all_rotten(grid), brute_rot(grid))


class NearestGateTests(unittest.TestCase):
    def test_example(self):
        rooms = first_example()
        a, b = (0, 1), (2, 3)
        self.assertEqual(
            nearest_gates(rooms), [[a, a, a, a], [a, None, None, b], [a, b, b, b]]
        )
        self.assertEqual(rooms, first_example())

    def test_ties(self):
        self.assertEqual(
            nearest_gates([[0, E, 0]]), [[(0, 0), (0, 0), (0, 2)]]
        )
        # The smaller row wins even when its column is larger.
        self.assertEqual(nearest_gates([[E, 0], [0, E]])[0][0], (0, 1))
        self.assertEqual(nearest_gates([[E, 0], [0, E]])[1][1], (0, 1))

    def test_unreachable_and_empty(self):
        self.assertEqual(nearest_gates([[0, -1, E]]), [[(0, 0), None, None]])
        self.assertEqual(nearest_gates([]), [])
        self.assertEqual(nearest_gates([[]]), [[]])

    def test_bad_input(self):
        for bad in ([[0, E], [E]], [[0, 7]], [[False, E]]):
            with self.assertRaises(ValueError):
                nearest_gates(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(400):
            rooms = random_rooms(rng)
            self.assertEqual(nearest_gates(rooms), brute_owner(rooms))


class OpenGateTests(unittest.TestCase):
    def test_example(self):
        rooms = [[1, 0, 1, 2], [2, -1, -1, 1], [3, 2, 1, 0]]
        self.assertEqual(open_gate(rooms, 2, 0), 3)
        self.assertEqual(rooms, [[1, 0, 1, 2], [1, -1, -1, 1], [0, 1, 1, 0]])

    def test_equal_distance_is_not_a_change(self):
        rooms = [[0, 1, 2]]
        self.assertEqual(open_gate(rooms, 0, 2), 1)
        self.assertEqual(rooms, [[0, 1, 0]])

    def test_opens_in_a_cut_off_area(self):
        rooms = [[0, -1, E, E]]
        self.assertEqual(open_gate(rooms, 0, 3), 2)
        self.assertEqual(rooms, [[0, -1, 1, 0]])

    def test_already_a_gate(self):
        rooms = [[0, 1]]
        self.assertEqual(open_gate(rooms, 0, 0), 0)
        self.assertEqual(rooms, [[0, 1]])

    def test_bad_cells_change_nothing(self):
        rooms = [[0, 1, 2], [-1, 2, 3]]
        before = copy.deepcopy(rooms)
        for cell in ((-1, 1), (0, -1), (2, 0), (0, 3), (1, 0)):
            with self.assertRaises(ValueError):
                open_gate(rooms, *cell)
            self.assertEqual(rooms, before)
        with self.assertRaises(ValueError):
            open_gate([], 0, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(500):
            start = random_rooms(rng)
            open_cells = cells_with(start, 0) + cells_with(start, E)
            if not open_cells:
                continue
            row, col = rng.choice(open_cells)
            rooms = brute_fill(start)
            before = copy.deepcopy(rooms)
            start[row][col] = 0
            expected = brute_fill(start)
            changes = sum(
                x != y
                for old, new in zip(before, expected)
                for x, y in zip(old, new)
            )
            self.assertEqual(open_gate(rooms, row, col), changes)
            self.assertEqual(rooms, expected)


class CostTests(unittest.TestCase):
    def test_example(self):
        costs = [[0, 9, 1], [1, -1, 1], [1, 1, 1]]
        before = copy.deepcopy(costs)
        self.assertEqual(
            cheapest_gate_costs(costs), [[0, 9, 6], [1, -1, 5], [2, 3, 4]]
        )
        self.assertEqual(costs, before)

    def test_unreachable_and_empty(self):
        self.assertEqual(cheapest_gate_costs([[0, -1, 4]]), [[0, -1, None]])
        self.assertEqual(cheapest_gate_costs([[4]]), [[None]])
        self.assertEqual(cheapest_gate_costs([]), [])
        self.assertEqual(cheapest_gate_costs([[]]), [[]])

    def test_bad_input(self):
        for bad in ([[0, 1], [1]], [[0, -2]], [[0, 1.5]], [[0, True]], [[None]]):
            with self.assertRaises(ValueError):
                cheapest_gate_costs(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            costs = [
                rng.choices([-1, 0, 1, 2, 5, 30], [4, 1, 4, 4, 4, 4], k=cols)
                for _ in range(rows)
            ]
            best = relax(costs, cells_with(costs, 0))
            expected = [
                [-1 if v == -1 else (None if d == INF else d) for v, d in zip(x, y)]
                for x, y in zip(costs, best)
            ]
            self.assertEqual(cheapest_gate_costs(costs), expected)


class AdversarialTests(unittest.TestCase):
    def test_winding_corridor(self):
        # Full walls with one gap at alternating ends force a walk through every open row.
        width, lanes = 7, 6
        rooms, expected, steps = [], [], 0
        for lane in range(lanes):
            if lane:
                gap = width - 1 if lane % 2 else 0
                rooms.append([E if c == gap else -1 for c in range(width)])
                expected.append([steps if c == gap else -1 for c in range(width)])
                steps += 1
            line = list(range(steps, steps + width))
            rooms.append([E] * width)
            expected.append(line[::-1] if lane % 2 else line)
            steps += width
        rooms[0][0] = 0
        fill_gate_distances(rooms)
        self.assertEqual(rooms, expected)

    def test_rot_from_both_ends_meets_in_the_middle(self):
        self.assertEqual(minutes_until_all_rotten([[2, 1, 1, 1, 1, 2]]), 2)
        self.assertEqual(minutes_until_all_rotten([[2, 1, 1, 1, 1, 1, 2]]), 3)
        # The hole in the ring holds no orange, so the rot walks around it both ways.
        self.assertEqual(minutes_until_all_rotten([[2, 1, 1], [1, 0, 1], [1, 1, 1]]), 4)

    def test_every_cell_is_a_gate(self):
        rooms = [[0] * 30 for _ in range(20)]
        fill_gate_distances(rooms)
        self.assertEqual(rooms, [[0] * 30 for _ in range(20)])

    def test_open_gate_updates_a_long_column_once_per_cell(self):
        size = 5001
        rooms = [[value] for value in range(size)]
        self.assertEqual(open_gate(rooms, size - 1, 0), size // 2)
        self.assertEqual(
            rooms, [[min(r, size - 1 - r)] for r in range(size)]
        )

    def test_open_gate_counts_a_cell_with_two_equal_paths_once(self):
        rooms = [[E, E], [E, E]]
        self.assertEqual(open_gate(rooms, 0, 0), 4)
        self.assertEqual(rooms, [[0, 1], [1, 2]])

    def test_cheap_trip_may_need_more_steps(self):
        costs = [[0, 100, 1], [1, 100, 1], [1, 1, 1]]
        self.assertEqual(
            cheapest_gate_costs(costs), [[0, 100, 6], [1, 101, 5], [2, 3, 4]]
        )


if __name__ == "__main__":
    unittest.main()
