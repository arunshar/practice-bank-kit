"""Tests for o001: infection spread on a grid, in five parts."""

import copy
import random
import unittest

from solution import (
    best_single_burn,
    days_until_no_change,
    min_deaths_daily_burn,
    outbreak_with_countdown,
    outbreak_with_marked_deaths,
    time_to_full_infection,
    time_to_full_infection_with_immunity,
    time_to_full_infection_with_threshold,
    time_to_stable_state,
    to_standard_grid,
)


# ---------------------------------------------------------------- brute force


def nearby(r, c, rows, cols, diagonal):
    found = []
    for i in range(rows):
        for j in range(cols):
            dr, dc = abs(i - r), abs(j - c)
            if dr + dc == 1 or (diagonal and dr == 1 and dc == 1):
                found.append((i, j))
    return found


def slow_run(grid, D=None, K=0, N=None, spread=1, diagonal=False, burns=()):
    """Rescan every cell on every day. Without D, stop at the first quiet day.

    Return (days, deaths, cells that are still healthy). burns[d - 1] is the
    set of cells that burn at the start of day d.
    """
    rows, cols = len(grid), len(grid[0]) if grid else 0
    look = {
        (r, c): nearby(r, c, rows, cols, diagonal)
        for r in range(rows)
        for c in range(cols)
    }
    kind = {cell: "HIM"[grid[cell[0]][cell[1]]] for cell in look}

    def sick_near(cell, now):
        return sum(now[other] == "I" for other in look[cell])

    since = {cell: 0 for cell in look if kind[cell] == "I"}
    fate = {cell: sick_near(cell, kind) >= K for cell in since}
    count_from = {}
    if N is not None:
        count_from = {cell: 0 for cell in since if fate[cell]}
    day = deaths = 0
    while "I" in kind.values():
        today = day + 1
        for cell in burns[day] if day < len(burns) else ():
            if kind[cell] != "D":
                kind[cell] = "D"
                deaths += 1
        for cell in look:
            if kind[cell] != "I" or D is None:
                continue
            if N is not None:
                if cell in count_from and today - count_from[cell] >= N:
                    kind[cell] = "D"
                    deaths += 1
                elif today - since[cell] >= D:
                    kind[cell] = "M"
            elif today - since[cell] >= D:
                kind[cell] = "D" if fate[cell] else "M"
                deaths += fate[cell]
        before = dict(kind)
        changed = False
        for cell in look:
            if before[cell] == "H" and sick_near(cell, before) >= spread:
                kind[cell] = "I"
                since[cell] = today
                fate[cell] = sick_near(cell, before) >= K
                changed = True
        if N is not None:
            for cell in look:
                if kind[cell] == "I" and cell not in count_from:
                    if sick_near(cell, kind) >= K:
                        count_from[cell] = today
        if D is None and not changed:
            break
        day = today
    return day, deaths, sum(value == "H" for value in kind.values())


def slow_full(grid, spread=1, diagonal=False):
    if not any(0 in row for row in grid):
        return 0
    days, _, healthy = slow_run(grid, spread=spread, diagonal=diagonal)
    return -1 if healthy else days


def lines_of(rows, cols):
    named = [(("row", r), {(r, c) for c in range(cols)}) for r in range(rows)]
    return named + [(("col", c), {(r, c) for r in range(rows)}) for c in range(cols)]


def slow_daily(grid, D, K, may_skip, plan=()):
    """Try every plan of burns, one day after the other."""
    # Follow the plan. Without a line to add, the run ends inside the plan.
    if not still_sick_after(grid, D, K, plan):
        return slow_run(grid, D=D, K=K, burns=plan)[1]
    moves = [cells for _, cells in lines_of(len(grid), len(grid[0]))]
    if may_skip:
        moves.append(set())
    return min(slow_daily(grid, D, K, may_skip, plan + (move,)) for move in moves)


def still_sick_after(grid, D, K, plan):
    """Return True when infected cells remain after the days in the plan."""
    if not any(1 in row for row in grid):
        return False
    return slow_run(grid, D=D, K=K, burns=plan)[0] > len(plan)


def random_grid(rng, most=5, values=(0, 0, 0, 1, 2)):
    rows, cols = rng.randint(1, most), rng.randint(1, most)
    return [[rng.choice(values) for _ in range(cols)] for _ in range(rows)]


def center_source(size):
    grid = [[0] * size for _ in range(size)]
    grid[size // 2][size // 2] = 1
    return grid


BAD_GRIDS = ([[0, 1], [0]], [[4]], [[3]], [[-1]], [["1"]], [[True]], [[1.0]], [[None]])


# ---------------------------------------------------------------- tests


class PartOneTests(unittest.TestCase):
    def test_source_examples(self):
        cases = [
            (center_source(3), 2),
            ([[1, 0, 0], [0, 0, 0], [0, 0, 1]], 2),
            ([[0, 0], [0, 0]], -1),
            ([[1, 0, 0, 0, 0]], 4),
            (center_source(5), 4),
            ([[1]], 0),
            ([[0]], -1),
        ]
        for grid, want in cases:
            with self.subTest(grid=grid):
                self.assertEqual(time_to_full_infection(grid), want)

    def test_edges(self):
        self.assertEqual(time_to_full_infection([[1, 1], [1, 1]]), 0)
        self.assertEqual(time_to_full_infection([[0], [0], [0], [1]]), 3)
        self.assertEqual(time_to_full_infection([[1, 0, 0, 0, 1]]), 2)
        for empty in ([], [[]]):
            self.assertEqual(time_to_full_infection(empty), 0)

    def test_eight_directions(self):
        self.assertEqual(time_to_full_infection(center_source(3), diagonal=True), 1)
        self.assertEqual(time_to_full_infection(center_source(5), diagonal=True), 2)
        self.assertEqual(time_to_full_infection([[1, 0], [0, 0]]), 2)
        self.assertEqual(time_to_full_infection([[1, 0], [0, 0]], diagonal=True), 1)

    def test_part_one_has_no_immune_value(self):
        with self.assertRaises(ValueError):
            time_to_full_infection([[1, 2]])

    def test_long_row(self):
        self.assertEqual(time_to_full_infection([[1] + [0] * 5000]), 5000)


class PartTwoTests(unittest.TestCase):
    def test_examples(self):
        full = time_to_full_infection_with_immunity
        self.assertEqual(full([[1, 2, 0], [0, 2, 0], [0, 0, 0]]), 6)
        self.assertEqual(full([[1, 2, 0]]), -1)
        self.assertEqual(full([[2, 2]]), 0)
        self.assertEqual(full([[1, 2]]), 0)
        self.assertEqual(full([[0, 2]]), -1)
        self.assertEqual(full([]), 0)

    def test_corner_gap(self):
        gap = [[1, 2], [2, 0]]
        self.assertEqual(time_to_full_infection_with_immunity(gap), -1)
        self.assertEqual(time_to_full_infection_with_immunity(gap, diagonal=True), 1)


class PartThreeTests(unittest.TestCase):
    def test_examples(self):
        for D, want in ((1, 1), (2, 4), (3, 5)):
            with self.subTest(D=D):
                self.assertEqual(time_to_stable_state([[1, 0, 0]], D), want)
        self.assertEqual(time_to_stable_state([[1, 2, 0]], 3), 3)
        self.assertEqual(time_to_stable_state([[0, 0]], 3), 0)
        self.assertEqual(time_to_stable_state([], 3), 0)

    def test_recovery_first_version_with_eight_directions(self):
        grid = [[1, 0, 0], [0, 0, 0], [0, 0, 0]]
        self.assertEqual(time_to_stable_state(grid, 2), 6)
        self.assertEqual(time_to_stable_state(grid, 2, diagonal=True), 4)

    def test_large_d(self):
        self.assertEqual(time_to_stable_state([[1, 0, 0]], 10**9), 10**9 + 2)


class AdversarialTests(unittest.TestCase):
    def test_long_corridor_through_walls(self):
        # A snake of healthy cells. A recursive search would go about 2,600 calls deep.
        size = 71
        grid = [[0] * size if r % 2 == 0 else [2] * size for r in range(size)]
        for r in range(1, size, 2):
            grid[r][-1 if r % 4 == 1 else 0] = 0
        grid[0][0] = 1
        steps = 36 * 70 + 35 * 2
        self.assertEqual(time_to_full_infection_with_immunity(grid), steps)
        self.assertEqual(time_to_stable_state(grid, 2), steps + 2)
        self.assertEqual(outbreak_with_marked_deaths(grid, 2, 9), (steps + 2, 0))

    def test_threshold_met_only_after_the_first_wave(self):
        grid = [[1, 1, 0], [1, 0, 0]]
        self.assertEqual(days_until_no_change(grid, 2), 1)
        # The lower middle cell has one infected neighbor on day 0 and two on day 1.
        grid = [[1, 0, 1], [1, 0, 2]]
        self.assertEqual(time_to_full_infection_with_threshold(grid, 2), 2)

    def test_sources_that_end_on_day_one_never_spread(self):
        # In each case, both sources are gone on day 1, before they can spread.
        self.assertEqual(outbreak_with_marked_deaths([[1, 1, 0]], 1, 1), (1, 2))
        self.assertEqual(outbreak_with_countdown([[1, 1, 0]], 1, 1, 1), (1, 2))
        self.assertEqual(outbreak_with_countdown([[1, 1, 0]], 9, 1, 1), (1, 2))


class PartFourATests(unittest.TestCase):
    def test_examples(self):
        full = time_to_full_infection_with_threshold
        corners = [[1, 0, 1], [0, 0, 0], [1, 0, 1]]
        self.assertEqual(full(corners, 2), 2)
        self.assertEqual(full(corners, 3), -1)
        self.assertEqual(full([[1, 1, 0], [0, 0, 0]], 2), -1)
        self.assertEqual(days_until_no_change([[1, 1, 0], [1, 0, 0]], 2), 1)

    def test_exactly_k_neighbors(self):
        plus = [[2, 1, 2], [1, 0, 1], [2, 1, 2]]
        self.assertEqual(time_to_full_infection_with_threshold(plus, 4), 1)
        self.assertEqual(time_to_full_infection_with_threshold(plus, 5), -1)
        ring = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        full = time_to_full_infection_with_threshold
        self.assertEqual(full(ring, 8, diagonal=True), 1)
        self.assertEqual(full(ring, 9, diagonal=True), -1)

    def test_no_change_variant(self):
        self.assertEqual(days_until_no_change([[1, 0, 2, 0]]), 1)
        self.assertEqual(days_until_no_change([[0, 0]]), 0)
        self.assertEqual(days_until_no_change([]), 0)


class PartFourDeathTests(unittest.TestCase):
    def test_marked_examples(self):
        run = outbreak_with_marked_deaths
        self.assertEqual(run([[1, 1, 1], [0, 0, 0]], 2, 2), (3, 1))
        self.assertEqual(run([[1, 0, 1], [2, 0, 0]], 2, 2), (4, 2))
        self.assertEqual(run([[1, 0, 1], [2, 0, 0]], 2, 2, 2), (3, 1))

    def test_countdown_examples(self):
        grid = [[1, 1, 1], [0, 0, 0]]
        wants = {1: (3, 4), 2: (3, 6), 3: (4, 4), 4: (4, 0)}
        for N, want in wants.items():
            with self.subTest(N=N):
                self.assertEqual(outbreak_with_countdown(grid, 3, 2, N), want)

    def test_tie_between_recovery_and_death_is_a_death(self):
        self.assertEqual(outbreak_with_countdown([[1, 1]], 3, 1, 3), (3, 2))
        self.assertEqual(outbreak_with_countdown([[1, 1]], 3, 1, 4), (3, 0))

    def test_neighbor_infected_on_the_same_day_starts_a_countdown_but_no_mark(self):
        # The two healthy cells are infected together on day 1. Each has one
        # infected neighbor before that day and two at the end of it.
        grid = [[1, 0, 0, 1]]
        self.assertEqual(outbreak_with_marked_deaths(grid, 9, 2), (10, 0))
        self.assertEqual(outbreak_with_countdown(grid, 9, 2, 1), (9, 2))

    def test_zero_death_threshold_and_no_sources(self):
        self.assertEqual(outbreak_with_marked_deaths([[1, 0]], 2, 0), (3, 2))
        self.assertEqual(outbreak_with_countdown([[1, 0]], 2, 0, 1), (1, 1))
        for grid in ([], [[]], [[0, 2]]):
            self.assertEqual(outbreak_with_marked_deaths(grid, 2, 0), (0, 0))
            self.assertEqual(outbreak_with_countdown(grid, 2, 0, 1), (0, 0))

    def test_recovered_neighbors_do_not_count(self):
        # Cell (0, 1) needs two infected neighbors. The left one is infected from
        # day 0 and the right one from day 1. With D = 2 they never overlap.
        grid = [[1, 0, 0, 1], [2, 2, 1, 2]]
        self.assertEqual(outbreak_with_marked_deaths(grid, 2, 2, 2), (3, 1))
        self.assertEqual(outbreak_with_marked_deaths(grid, 3, 2, 2), (5, 2))

    def test_long_timers(self):
        big = 10**9
        self.assertEqual(outbreak_with_marked_deaths([[1, 0]], big, 1), (big + 1, 1))
        self.assertEqual(outbreak_with_countdown([[1, 0]], big, 5, big), (big + 1, 0))
        self.assertEqual(outbreak_with_countdown([[1, 0]], big, 1, 7), (8, 2))


class PartFiveTests(unittest.TestCase):
    def test_examples(self):
        row = [[1, 0, 0, 0, 0]]
        self.assertEqual(best_single_burn(row, 2, 1), (1, ("col", 0)))
        middle = [[0, 0, 0], [1, 0, 0], [0, 0, 0]]
        self.assertEqual(best_single_burn(middle, 2, 1), (3, ("row", 1)))
        ends = [[1, 0, 0, 0, 0, 0, 1]]
        self.assertEqual(best_single_burn(ends, 2, 0), (7, None))
        self.assertEqual(min_deaths_daily_burn(ends, 2, 0), 3)

    def test_harmless_disease_needs_no_burn(self):
        grid = [[1, 0, 0]]
        self.assertEqual(best_single_burn(grid, 2, 9), (0, None))
        self.assertEqual(min_deaths_daily_burn(grid, 2, 9), 0)
        self.assertEqual(min_deaths_daily_burn(grid, 2, 9, may_skip=False), 1)

    def test_burning_kills_immune_cells(self):
        self.assertEqual(min_deaths_daily_burn([[1], [2]], 5, 9, may_skip=False), 1)
        self.assertEqual(min_deaths_daily_burn([[1, 2]], 1, 9, may_skip=False), 1)
        self.assertEqual(min_deaths_daily_burn([[1, 2], [2, 1]], 1, 9, False), 2)

    def test_no_sources(self):
        for grid in ([], [[]], [[0, 2]]):
            self.assertEqual(best_single_burn(grid, 2, 0), (0, None))
            self.assertEqual(min_deaths_daily_burn(grid, 2, 0), 0)
            self.assertEqual(min_deaths_daily_burn(grid, 2, 0, may_skip=False), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(150):
            grid = random_grid(rng, 3, (0, 0, 1, 2))
            D, K = rng.randint(1, 2), rng.randint(0, 3)
            with self.subTest(grid=grid, D=D, K=K):
                want = (slow_run(grid, D=D, K=K)[1], None)
                if any(1 in row for row in grid):
                    for name, cells in lines_of(len(grid), len(grid[0])):
                        deaths = slow_run(grid, D=D, K=K, burns=(cells,))[1]
                        if deaths < want[0]:
                            want = (deaths, name)
                self.assertEqual(best_single_burn(grid, D, K), want)
                self.assertLessEqual(min_deaths_daily_burn(grid, D, K), want[0])

    def test_daily_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(60):
            rows, cols = rng.choice([(1, 4), (2, 2), (2, 3), (3, 1)])
            grid = [[rng.choice((0, 0, 1, 2)) for _ in range(cols)] for _ in range(rows)]
            D, K = rng.randint(1, 2), rng.randint(0, 2)
            for skip in (True, False):
                with self.subTest(grid=grid, D=D, K=K, skip=skip):
                    self.assertEqual(
                        min_deaths_daily_burn(grid, D, K, skip),
                        slow_daily(grid, D, K, skip),
                    )


class LetterGridTests(unittest.TestCase):
    def test_mixed_symbols(self):
        self.assertEqual(to_standard_grid([".*XI", "X..I"]), [[0, 0, 1, 2], [1, 0, 0, 2]])
        self.assertEqual(to_standard_grid([[0, 1, -1, 2]]), [[0, 1, 2, 2]])
        self.assertEqual(to_standard_grid([]), [])

    def test_bad_symbols(self):
        for grid in (["x"], ["1"], [[3]], [[-2]], [[True]], [[None]], ["..", "."], [[""]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    to_standard_grid(grid)


class SharedTests(unittest.TestCase):
    def calls(self):
        return [
            time_to_full_infection,
            time_to_full_infection_with_immunity,
            days_until_no_change,
            lambda g: time_to_full_infection_with_threshold(g, 1),
            lambda g: time_to_stable_state(g, 2),
            lambda g: outbreak_with_countdown(g, 2, 1, 2),
            lambda g: outbreak_with_marked_deaths(g, 2, 1),
            lambda g: best_single_burn(g, 2, 1),
            lambda g: min_deaths_daily_burn(g, 2, 1),
        ]

    def test_bad_grids(self):
        for number, call in enumerate(self.calls()):
            for grid in BAD_GRIDS:
                with self.subTest(call=number, grid=grid):
                    with self.assertRaises(ValueError):
                        call(grid)

    def test_input_is_unchanged(self):
        grid = [[1, 0, 0], [0, 0, 0]]
        before = copy.deepcopy(grid)
        for call in self.calls():
            call(grid)
        self.assertEqual(grid, before)

    def test_bad_numbers(self):
        grid = [[1, 0]]
        for bad in (0, -1, 1.5, "1", None, True):
            calls = [
                lambda: time_to_full_infection_with_threshold(grid, bad),
                lambda: days_until_no_change(grid, bad),
                lambda: time_to_stable_state(grid, bad),
                lambda: outbreak_with_countdown(grid, bad, 1, 1),
                lambda: outbreak_with_countdown(grid, 1, 1, bad),
                lambda: outbreak_with_countdown(grid, 1, 1, 1, bad),
                lambda: outbreak_with_marked_deaths(grid, bad, 1),
                lambda: outbreak_with_marked_deaths(grid, 1, 1, bad),
                lambda: best_single_burn(grid, bad, 1),
                lambda: min_deaths_daily_burn(grid, bad, 1),
            ]
            if bad != 0 or isinstance(bad, bool):  # a death threshold may be 0
                calls += [
                    lambda: outbreak_with_countdown(grid, 1, bad, 1),
                    lambda: outbreak_with_marked_deaths(grid, 1, bad),
                    lambda: best_single_burn(grid, 1, bad),
                    lambda: min_deaths_daily_burn(grid, 1, bad),
                ]
            for number, call in enumerate(calls):
                with self.subTest(bad=bad, call=number):
                    with self.assertRaises(ValueError):
                        call()

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(1200):
            grid = random_grid(rng, 5, rng.choice([(0, 0, 0, 1, 2), (0, 0, 0, 0, 0, 1)]))
            D, K, N = rng.randint(1, 5), rng.randint(0, 4), rng.randint(1, 5)
            S, diagonal = rng.randint(1, 3), rng.random() < 0.5
            with self.subTest(grid=grid, D=D, K=K, N=N, S=S, diagonal=diagonal):
                if not any(2 in row for row in grid):
                    self.assertEqual(
                        time_to_full_infection(grid, diagonal), slow_full(grid, 1, diagonal)
                    )
                self.assertEqual(
                    time_to_full_infection_with_immunity(grid, diagonal),
                    slow_full(grid, 1, diagonal),
                )
                self.assertEqual(
                    time_to_full_infection_with_threshold(grid, S, diagonal),
                    slow_full(grid, S, diagonal),
                )
                self.assertEqual(
                    days_until_no_change(grid, S, diagonal),
                    slow_run(grid, spread=S, diagonal=diagonal)[0],
                )
                self.assertEqual(
                    time_to_stable_state(grid, D, diagonal),
                    slow_run(grid, D=D, diagonal=diagonal)[0],
                )
                self.assertEqual(
                    outbreak_with_marked_deaths(grid, D, K, S, diagonal),
                    slow_run(grid, D, K, None, S, diagonal)[:2],
                )
                self.assertEqual(
                    outbreak_with_countdown(grid, D, K, N, S, diagonal),
                    slow_run(grid, D, K, N, S, diagonal)[:2],
                )


if __name__ == "__main__":
    unittest.main()
