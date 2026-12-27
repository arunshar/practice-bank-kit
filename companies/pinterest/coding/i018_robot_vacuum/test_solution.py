"""Tests for i018: Robot vacuum on an eight-direction grid."""

import itertools
import random
import unittest

from solution import (
    DIRECTIONS,
    MAX_PLAN_CELLS,
    coverage_plan,
    final_matrix,
    reachable_cells,
    union_reachable_cells,
)


def all_cells(rows, cols):
    return [(r, c) for r in range(rows) for c in range(cols)]


def can_step(a, b, blocked, squeeze=True):
    """Say whether one move joins the open cells a and b."""
    if a == b or max(abs(a[0] - b[0]), abs(a[1] - b[1])) != 1:
        return False
    if not squeeze and a[0] != b[0] and a[1] != b[1]:
        return not ((a[0], b[1]) in blocked and (b[0], a[1]) in blocked)
    return True


def slow_reachable(rows, cols, starts, blocked, squeeze=True):
    """Grow the set over all cell pairs until nothing changes."""
    cells = [c for c in all_cells(rows, cols) if c not in blocked]
    found = set(starts)
    changed = True
    while changed:
        changed = False
        for a in cells:
            for b in cells:
                if a in found and b not in found and can_step(a, b, blocked, squeeze):
                    found.add(b)
                    changed = True
    return sorted(found)


def tick_is_legal(a, next_a, b, next_b, blocked):
    """Check one tick of a schedule, rule by rule."""
    for old, new in ((a, next_a), (b, next_b)):
        if old != new and not can_step(old, new, blocked):
            return False
    if next_a == next_b:
        return False
    if (next_a, next_b) == (b, a):
        return False
    square = {a, next_a, b, next_b}
    diagonal_a = a[0] != next_a[0] and a[1] != next_a[1]
    diagonal_b = b[0] != next_b[0] and b[1] != next_b[1]
    if diagonal_a and diagonal_b and len(square) == 4:
        if len({r for r, _ in square}) == 2 and len({c for _, c in square}) == 2:
            return False
    return True


def slow_cover_time(rows, cols, first, second, blocked):
    """Try every pair of walks of length 0, 1, 2 and so on."""
    target = set(slow_reachable(rows, cols, [first, second], blocked))

    def walks(cell, length):
        if length == 0:
            return [(cell,)]
        nexts = [cell] + [c for c in target if can_step(cell, c, blocked)]
        return [(cell,) + rest for n in nexts for rest in walks(n, length - 1)]

    for ticks in itertools.count():
        second_walks = [(w, set(w)) for w in walks(second, ticks)]
        for walk_a in walks(first, ticks):
            missing = target - set(walk_a)
            for walk_b, cells_b in second_walks:
                if missing <= cells_b and all(
                    tick_is_legal(walk_a[t], walk_a[t + 1], walk_b[t], walk_b[t + 1], blocked)
                    for t in range(ticks)
                ):
                    return ticks


def slow_final_matrix(grid, start, stop_everything, order):
    """Follow the walk rule with plain recursion."""
    visited = set()

    def walk(cell):
        """Return True when the whole walk has ended."""
        visited.add(cell)
        for d in order:
            r, c = cell[0] + d[0], cell[1] + d[1]
            if r < 0 or c < 0 or r >= len(grid) or c >= len(grid[0]) or (r, c) in visited:
                continue
            if grid[r][c] == "#":
                if stop_everything:
                    return True
            elif walk((r, c)):
                return True
        return False

    walk(start)
    return [
        "".join("V" if (r, c) in visited else mark for c, mark in enumerate(line))
        for r, line in enumerate(grid)
    ]


class OpenGridTests(unittest.TestCase):
    def test_example_open_grid(self):
        self.assertEqual(
            reachable_cells(2, 3, (0, 0)),
            [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)],
        )

    def test_one_cell(self):
        self.assertEqual(reachable_cells(1, 1, (0, 0)), [(0, 0)])

    def test_single_row_and_single_column(self):
        self.assertEqual(reachable_cells(1, 4, (0, 2)), [(0, 0), (0, 1), (0, 2), (0, 3)])
        self.assertEqual(reachable_cells(4, 1, (3, 0)), [(0, 0), (1, 0), (2, 0), (3, 0)])

    def test_every_start_reaches_every_cell(self):
        for start in all_cells(3, 4):
            self.assertEqual(reachable_cells(3, 4, start), all_cells(3, 4))

    def test_large_grid(self):
        self.assertEqual(len(reachable_cells(1, 20000, (0, 0))), 20000)
        self.assertEqual(len(reachable_cells(200, 200, (199, 0))), 40000)


class ObstacleTests(unittest.TestCase):
    def test_example_cut_row(self):
        self.assertEqual(reachable_cells(1, 5, (0, 1), [(0, 2)]), [(0, 0), (0, 1)])

    def test_example_center_blocked(self):
        expected = [c for c in all_cells(3, 3) if c != (1, 1)]
        self.assertEqual(reachable_cells(3, 3, (0, 0), [(1, 1)]), expected)

    def test_example_diagonal_gap(self):
        blocked = [(0, 1), (1, 0)]
        self.assertEqual(reachable_cells(2, 2, (0, 0), blocked), [(0, 0), (1, 1)])
        self.assertEqual(reachable_cells(2, 2, (0, 0), blocked, allow_squeeze=False), [(0, 0)])

    def test_diagonal_needs_one_open_side(self):
        # The center can leave only over diagonals, and each one has two blocked sides.
        blocked = [(0, 1), (1, 0), (1, 2), (2, 0), (2, 1)]
        self.assertEqual(
            reachable_cells(3, 3, (1, 1), blocked, allow_squeeze=False), [(1, 1)]
        )
        blocked.remove((1, 2))
        self.assertEqual(
            reachable_cells(3, 3, (1, 1), blocked, allow_squeeze=False),
            [(0, 2), (1, 1), (1, 2), (2, 2)],
        )
        self.assertEqual(
            reachable_cells(2, 2, (0, 0), [(0, 1)], allow_squeeze=False),
            [(0, 0), (1, 0), (1, 1)],
        )

    def test_no_squeeze_equals_four_directions(self):
        rng = random.Random(1800)
        for _ in range(150):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            cells = all_cells(rows, cols)
            start = rng.choice(cells)
            blocked = [c for c in cells if c != start and rng.random() < 0.4]
            found, todo = {start}, [start]
            while todo:
                r, c = todo.pop()
                for cell in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    if cell in cells and cell not in blocked and cell not in found:
                        found.add(cell)
                        todo.append(cell)
            self.assertEqual(
                reachable_cells(rows, cols, start, blocked, allow_squeeze=False), sorted(found)
            )

    def test_all_neighbors_blocked(self):
        ring = [c for c in all_cells(3, 3) if c != (1, 1)]
        self.assertEqual(reachable_cells(3, 3, (1, 1), ring), [(1, 1)])

    def test_repeated_blocked_cell(self):
        self.assertEqual(reachable_cells(1, 3, (0, 0), [(0, 1), (0, 1)]), [(0, 0)])

    def test_one_obstacle_never_cuts_a_grid_with_two_rows_and_columns(self):
        for rows, cols in itertools.product(range(2, 5), repeat=2):
            for wall in all_cells(rows, cols):
                for start in all_cells(rows, cols):
                    if start != wall:
                        self.assertEqual(
                            len(reachable_cells(rows, cols, start, [wall])), rows * cols - 1
                        )

    def test_random_against_slow_search(self):
        rng = random.Random(18)
        for _ in range(400):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            cells = all_cells(rows, cols)
            start = rng.choice(cells)
            density = rng.choice([0.2, 0.45, 0.7])
            blocked = [c for c in cells if c != start and rng.random() < density]
            squeeze = rng.random() < 0.5
            self.assertEqual(
                reachable_cells(rows, cols, start, blocked, squeeze),
                slow_reachable(rows, cols, [start], blocked, squeeze),
            )


class UnionTests(unittest.TestCase):
    def test_example_two_sides_of_a_wall(self):
        self.assertEqual(
            union_reachable_cells(1, 5, [(0, 0), (0, 4)], [(0, 2)]),
            [(0, 0), (0, 1), (0, 3), (0, 4)],
        )

    def test_connected_grid_gains_nothing_from_a_second_vacuum(self):
        self.assertEqual(
            union_reachable_cells(3, 3, [(0, 0), (2, 2)], [(1, 1)]),
            reachable_cells(3, 3, (0, 0), [(1, 1)]),
        )

    def test_equal_starts_are_allowed(self):
        self.assertEqual(union_reachable_cells(1, 2, [(0, 0), (0, 0)]), [(0, 0), (0, 1)])

    def test_random_union(self):
        rng = random.Random(180)
        for _ in range(200):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            cells = all_cells(rows, cols)
            starts = [rng.choice(cells) for _ in range(rng.randint(1, 3))]
            blocked = [c for c in cells if c not in starts and rng.random() < 0.55]
            squeeze = rng.random() < 0.5
            self.assertEqual(
                union_reachable_cells(rows, cols, starts, blocked, squeeze),
                slow_reachable(rows, cols, starts, blocked, squeeze),
            )


class CoveragePlanTests(unittest.TestCase):
    def check(self, rows, cols, first, second, blocked, ticks):
        plan = coverage_plan(rows, cols, first, second, blocked)
        self.assertEqual(plan[0], (first, second))
        for (a, b), (next_a, next_b) in zip(plan, plan[1:]):
            self.assertTrue(tick_is_legal(a, next_a, b, next_b, blocked), plan)
        visited = {cell for pair in plan for cell in pair}
        self.assertEqual(sorted(visited), slow_reachable(rows, cols, [first, second], blocked))
        self.assertEqual(len(plan) - 1, ticks, plan)

    def test_example_row_from_the_middle(self):
        self.check(1, 6, (0, 2), (0, 3), [], 2)

    def test_example_row_from_one_end(self):
        self.check(1, 5, (0, 0), (0, 1), [], 3)

    def test_example_open_square(self):
        self.check(3, 3, (0, 0), (2, 2), [], 4)

    def test_example_moving_into_a_cell_that_the_other_leaves(self):
        # Without that move, the shortest schedule would need 4 ticks.
        self.check(2, 4, (0, 3), (1, 3), [(0, 0), (0, 2)], 3)

    def test_nothing_left_to_visit(self):
        self.check(1, 2, (0, 0), (0, 1), [], 0)

    def test_vacuums_in_separate_parts(self):
        self.check(1, 7, (0, 0), (0, 6), [(0, 3)], 2)

    def test_unreachable_cells_are_not_required(self):
        self.check(1, 6, (0, 0), (0, 1), [(0, 3)], 1)

    def test_size_limit(self):
        self.check(1, MAX_PLAN_CELLS, (0, 0), (0, MAX_PLAN_CELLS - 1), [], 4)
        with self.assertRaises(ValueError):
            coverage_plan(1, MAX_PLAN_CELLS + 1, (0, 0), (0, 1))
        # Only the cells that must be visited count toward the limit.
        self.check(1, 50, (0, 0), (0, 1), [(0, 3)], 1)

    def test_equal_starts_raise(self):
        with self.assertRaises(ValueError):
            coverage_plan(2, 2, (0, 0), (0, 0))

    def test_every_small_grid_against_all_walks(self):
        for rows, cols in ((1, 4), (1, 5), (2, 2), (2, 3), (3, 2)):
            cells = all_cells(rows, cols)
            for size in range(0, 3):
                for blocked in itertools.combinations(cells, size):
                    free = [c for c in cells if c not in blocked]
                    for first, second in itertools.permutations(free, 2):
                        ticks = slow_cover_time(rows, cols, first, second, blocked)
                        self.check(rows, cols, first, second, blocked, ticks)


class FinalMatrixTests(unittest.TestCase):
    def test_example_stop_at_the_first_blocker(self):
        self.assertEqual(final_matrix(["...", ".#.", "..."], (0, 0)), ["VVV", ".#V", ".VV"])

    def test_example_skip_blockers(self):
        self.assertEqual(
            final_matrix(["...", ".#.", "..."], (0, 0), stop_everything=False),
            ["VVV", "V#V", "VVV"],
        )

    def test_row_with_a_blocker(self):
        self.assertEqual(final_matrix(["...#."], (0, 1)), [".VV#."])
        self.assertEqual(final_matrix(["...#."], (0, 1), stop_everything=False), ["VVV#."])

    def test_order_changes_the_result(self):
        reverse = tuple(reversed(DIRECTIONS))
        self.assertEqual(final_matrix(["...#."], (0, 1), order=reverse), ["VVV#."])
        self.assertEqual(final_matrix(["..", ".#"], (0, 0)), ["VV", ".#"])
        self.assertEqual(final_matrix(["..", ".#"], (0, 0), order=reverse), ["V.", "V#"])

    def test_blocker_beside_the_start(self):
        self.assertEqual(final_matrix(["#..", "..."], (1, 0)), ["#..", "V.."])

    def test_no_blocker_visits_everything(self):
        self.assertEqual(final_matrix(["....", "...."], (1, 2)), ["VVVV", "VVVV"])
        self.assertEqual(final_matrix(["."], (0, 0)), ["V"])

    def test_input_is_not_changed(self):
        grid = [".#", ".."]
        final_matrix(grid, (0, 0))
        self.assertEqual(grid, [".#", ".."])

    def test_long_walk(self):
        self.assertEqual(final_matrix(["." * 20000], (0, 0)), ["V" * 20000])

    def test_random_against_recursion(self):
        rng = random.Random(81)
        for _ in range(500):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            density = rng.choice([0.05, 0.2, 0.5])
            marks = [["#" if rng.random() < density else "." for _ in range(cols)] for _ in range(rows)]
            start = (rng.randrange(rows), rng.randrange(cols))
            marks[start[0]][start[1]] = "."
            grid = ["".join(line) for line in marks]
            order = list(DIRECTIONS)
            rng.shuffle(order)
            for stop in (True, False):
                self.assertEqual(
                    final_matrix(grid, start, stop, order),
                    slow_final_matrix(grid, start, stop, order),
                )

    def test_bad_input(self):
        shorter = DIRECTIONS[:7]
        for grid, start, order in (
            ([], (0, 0), DIRECTIONS),
            ([""], (0, 0), DIRECTIONS),
            (["..", "."], (0, 0), DIRECTIONS),
            ([".x"], (0, 0), DIRECTIONS),
            ([".V"], (0, 0), DIRECTIONS),
            (["#."], (0, 0), DIRECTIONS),
            ([".."], (0, -1), DIRECTIONS),
            ([".."], (0, 2), DIRECTIONS),
            ([".."], (0, 0), shorter),
            ([".."], (0, 0), shorter + shorter[:1]),
            ([".."], (0, 0), [list(d) for d in DIRECTIONS]),
        ):
            with self.subTest(grid=grid, start=start), self.assertRaises(ValueError):
                final_matrix(grid, start, order=order)


class AdversarialTests(unittest.TestCase):
    def test_long_corridor_that_doubles_back(self):
        # Full walls with one gap at alternating ends force a very long path.
        rows, cols = 101, 60
        blocked = [
            (r, c) for r in range(1, rows, 2) for c in range(cols)
            if c != (cols - 1 if r % 4 == 1 else 0)
        ]
        open_cells = sorted(set(all_cells(rows, cols)) - set(blocked))
        self.assertEqual(reachable_cells(rows, cols, (0, 0), blocked), open_cells)
        blocked.append((rows - 2, 0 if (rows - 2) % 4 == 3 else cols - 1))
        self.assertEqual(
            reachable_cells(rows, cols, (0, 0), blocked),
            [c for c in open_cells if c[0] < rows - 2],
        )

    def test_plan_may_need_a_tight_diagonal(self):
        plan = coverage_plan(2, 3, (0, 0), (0, 2), [(0, 1), (1, 0), (1, 2)])
        self.assertEqual(len(plan), 2)
        self.assertIn((1, 1), plan[1])

    def test_plan_with_both_vacuums_at_one_end(self):
        # The front vacuum must do all the work: 8 cells are left, one per tick.
        plan = coverage_plan(1, 10, (0, 0), (0, 1))
        self.assertEqual(len(plan) - 1, 8)

    def test_walk_that_must_go_back(self):
        grid = [".#.", ".#.", "..."]
        self.assertEqual(final_matrix(grid, (2, 1), False), ["V#V", "V#V", "VVV"])


class ValidationTests(unittest.TestCase):
    def test_directions(self):
        self.assertEqual(len(DIRECTIONS), 8)
        self.assertEqual(
            set(DIRECTIONS), set(itertools.product((-1, 0, 1), repeat=2)) - {(0, 0)}
        )
        self.assertEqual(DIRECTIONS[:3], ((-1, 0), (-1, 1), (0, 1)))

    def test_bad_input(self):
        for rows, cols, start, blocked in (
            (0, 3, (0, 0), []),
            (3, 0, (0, 0), []),
            (-1, 3, (0, 0), []),
            (True, 3, (0, 0), []),
            (2, 2, (-1, 0), []),
            (2, 2, (0, -1), []),
            (2, 2, (2, 0), []),
            (2, 2, (0, 2), []),
            (2, 2, (0, 0, 0), []),
            (2, 2, (0, 1.0), []),
            (2, 2, (False, 0), []),
            (2, 2, (0, 0), [(0, 0)]),
            (2, 2, (0, 0), [(-1, 1)]),
            (2, 2, (0, 0), [(1, 2)]),
        ):
            with self.subTest(rows=rows, cols=cols, start=start, blocked=blocked):
                with self.assertRaises(ValueError):
                    reachable_cells(rows, cols, start, blocked)
                with self.assertRaises(ValueError):
                    union_reachable_cells(rows, cols, [start], blocked)
                with self.assertRaises(ValueError):
                    coverage_plan(rows, cols, start, (1, 1), blocked)

    def test_no_starts(self):
        with self.assertRaises(ValueError):
            union_reachable_cells(2, 2, [])

    def test_blocked_can_be_a_one_shot_iterable(self):
        self.assertEqual(reachable_cells(1, 3, (0, 0), iter([(0, 1)])), [(0, 0)])
        self.assertEqual(len(coverage_plan(1, 4, (0, 0), (0, 1), iter([(0, 3)]))), 2)


if __name__ == "__main__":
    unittest.main()
