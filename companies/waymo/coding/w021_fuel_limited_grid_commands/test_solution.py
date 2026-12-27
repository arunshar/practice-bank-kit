"""Tests for w021. They import only from the module `solution`."""

import itertools
import random
import unittest

from solution import (
    Rules,
    center,
    drive,
    find_program,
    find_program_wide_map,
    smallest_memory,
)

R, L, U, D, F = "right", "left", "up", "down", "refuel"
ALL = (R, L, U, D, F)
FINDERS = (find_program, find_program_wide_map)


def slow_drive(grid, program, start, amount, capacity, strict):
    """A plain simulator with a generous cycle cap, written separately."""
    height, width = len(grid), len(grid[0])
    r, c, fuel, count = height // 2, width // 2, start, 0
    if c == width - 1:
        return 0
    for _ in range(4 * width + 8):
        for command in program:
            count += 1
            if command == F:
                if grid[r][c] == "G":
                    fuel += amount
                    if capacity is not None and fuel > capacity:
                        fuel = capacity
                elif strict:
                    return None
                continue
            if fuel == 0:
                return None
            fuel -= 1
            r += {U: -1, D: 1}.get(command, 0)
            c += {L: -1, R: 1}.get(command, 0)
            if r < 0 or c < 0 or r >= height or c >= width or grid[r][c] == "#":
                return None
            if c == width - 1:
                return count
    return None


def random_grid(rng, max_rows, max_cols):
    rows, cols = rng.randint(1, max_rows), rng.randint(1, max_cols)
    wall, station = rng.choice((0, 0.15, 0.3)), rng.choice((0, 0.15, 0.4))
    grid = [["#" if (x := rng.random()) < wall
             else "G" if x < wall + station else "."
             for _ in range(cols)] for _ in range(rows)]
    if grid[rows // 2][cols // 2] == "#":
        grid[rows // 2][cols // 2] = "."
    return ["".join(row) for row in grid]


class CenterTest(unittest.TestCase):
    def test_odd_and_even(self):
        self.assertEqual(center(["...", "...", "..."]), (1, 1))
        self.assertEqual(center(["....", "...."]), (1, 2))

    def test_bad_grids(self):
        for grid in ([], [""], ["..", "."], [".x."], [".#."]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                center(grid)


class DriveTest(unittest.TestCase):
    def test_example_detour(self):
        grid = [".......", "....#..", "......."]
        self.assertIsNone(drive(grid, [R] * 10))
        self.assertEqual(drive(grid, [U, R, R, R]), 4)

    def test_example_cycle_repeats(self):
        self.assertEqual(drive(["......."] * 7, [R, D]), 5)

    def test_fuel_boundary(self):
        # The gap is 100 columns, then 101 columns.
        self.assertEqual(drive(["." * 201], [R] * 10), 100)
        self.assertIsNone(drive(["." * 203], [R] * 10))

    def test_arrive_with_zero_fuel_then_refuel(self):
        # The vehicle is on the station with 0 units left, and it can refuel.
        rules = Rules(start_fuel=1, refuel_amount=2)
        self.assertEqual(drive(["....G.."], [R, F, R, R], rules), 4)
        self.assertIsNone(drive(["....G.."], [R, R, F, R], rules))

    def test_refuel_off_station(self):
        self.assertEqual(drive(["....."], [F, R]), 4)
        self.assertIsNone(drive(["....."], [F, R], Rules(strict_refuel=True)))

    def test_refuel_off_station_adds_nothing(self):
        self.assertIsNone(drive(["....."], [F, R], Rules(start_fuel=1)))

    def test_station_is_reusable(self):
        rules = Rules(start_fuel=0, refuel_amount=1)
        self.assertEqual(drive(["..G.."], [F, F, R, R], rules), 4)

    def test_capacity(self):
        grid = ["..G.."]
        self.assertIsNone(
            drive(grid, [F, F, R, R], Rules(0, 1, capacity=1)))
        self.assertEqual(
            drive(grid, [F, F, R, R], Rules(0, 1, capacity=2)), 4)

    def test_never_arrives(self):
        for program in ([L, R], [U, D], [F], [L], [R, L, L, R]):
            with self.subTest(program=program):
                self.assertIsNone(drive(["......."] * 3, program))

    def test_edges_do_not_wrap(self):
        # A wrapped index would put the vehicle in the last column or row.
        self.assertIsNone(drive(["...", "...", "..."], [L, L, R]))
        self.assertIsNone(drive(["...", "...", "..."], [U, U, R]))
        self.assertIsNone(drive(["...", "...", "..."], [D, D, R]))

    def test_start_in_last_column(self):
        self.assertEqual(drive(["."], [L]), 0)
        self.assertEqual(drive([".."], [L]), 0)

    def test_bad_programs(self):
        for program in ([], ["north"], [R, ""]):
            with self.subTest(program=program), self.assertRaises(ValueError):
                drive(["..."], program)


class RulesTest(unittest.TestCase):
    def test_bad_rules(self):
        for arguments in ({"start_fuel": -1}, {"refuel_amount": -1},
                          {"capacity": 99}):
            with self.subTest(arguments), self.assertRaises(ValueError):
                Rules(**arguments)
        self.assertEqual(Rules(capacity=100).capacity, 100)


class FindProgramTest(unittest.TestCase):
    def check(self, grid, memory, rules, expected):
        for finder in FINDERS:
            with self.subTest(finder=finder.__name__, grid=grid,
                              memory=memory, rules=rules):
                program = finder(grid, memory, rules)
                if not expected:
                    self.assertIsNone(program)
                else:
                    self.assertIsNotNone(program)
                    self.assertEqual(len(program), memory)
                    self.assertIsNotNone(slow_drive(
                        grid, program, rules.start_fuel, rules.refuel_amount,
                        rules.capacity, rules.strict_refuel))

    def test_examples(self):
        self.check([".......", "....#..", "......."], 10, Rules(), True)
        self.check(["...#."], 10, Rules(), False)
        self.check(["." * 201], 10, Rules(), True)

    def test_station_extends_the_range(self):
        # The gap is 104 columns, so 100 units are not enough. The only
        # station is 51 columns after the start.
        row = ["."] * 209
        row[104 + 51] = "G"
        # Nine moves per cycle jump from column offset 45 to 54.
        self.assertIsNone(drive(["".join(row)], [F] + [R] * 9))
        # Three moves per cycle start a cycle exactly on the station.
        self.assertEqual(drive(["".join(row)], [F] + [R] * 3 + [F] * 6), 343)
        self.check(["".join(row)], 10, Rules(), True)

    def test_memory_too_small_for_the_detour(self):
        # The wall forces one step down, and one command cannot do both.
        grid = [".....", "...#.", "....."]
        self.check(grid, 1, Rules(), False)
        self.check(grid, 3, Rules(), True)

    def test_start_in_last_column(self):
        self.check([".."], 10, Rules(start_fuel=0), True)

    def test_no_fuel_at_all(self):
        self.check(["..."], 4, Rules(start_fuel=0), False)
        self.check([".G."], 4, Rules(start_fuel=0), True)
        self.check([".G."], 1, Rules(start_fuel=0), False)

    def test_refuel_timing_matters(self):
        # The same refuel helps early in the cycle and comes too late or
        # misses the station elsewhere.
        self.check(["...GG.", ".##...", ".....#"], 4, Rules(1, 2), True)
        self.check([".GG..", "GG.G.", "....#", "GGGGG"], 5, Rules(1, 1), True)
        self.check(["...G.G.", "..#...#", "...G#G."], 6, Rules(2, 1), True)

    def test_refuel_in_the_last_cycle_counts(self):
        # The tank is empty after every full cycle, so the winning cycle
        # depends on its own refuel.
        self.check(["G" * 7], 2, Rules(0, 1), True)
        self.check(["G" * 7], 2, Rules(0, 0), False)

    def test_refuel_after_the_goal_slot_still_feeds_the_next_cycle(self):
        # Only right, refuel, down fits the stairs. The last right wins, and
        # the refuel after it was needed one cycle earlier.
        grid = ["#######", "#######", "#...G##", "####.G#", "#####.."]
        for strict in (False, True):
            self.check(grid, 3, Rules(1, 2, strict_refuel=strict), True)
            self.check(grid, 3, Rules(1, 1, strict_refuel=strict), False)

    def test_exact_fuel_on_a_staircase(self):
        grid = ["#####", "#####", "##..#", "##...", "###.."]
        self.check(grid, 2, Rules(3), True)
        self.check(grid, 2, Rules(2), False)

    def test_wide_map_with_stations_and_a_closed_column(self):
        rng = random.Random(5)
        grid = ["".join(rng.choice("G..") for _ in range(201)) + "#."
                for _ in range(21)]
        self.assertIsNone(find_program_wide_map(grid))

    def test_wide_map_without_an_answer(self):
        self.assertIsNone(find_program_wide_map(["." * 203] * 21))

    def test_wide_map_with_an_answer(self):
        grid = ["." * 241] * 10 + ["." * 120 + "G" * 121] + ["." * 241] * 10
        program = find_program_wide_map(grid)
        self.assertEqual(len(program), 10)
        self.assertIsNotNone(slow_drive(grid, program, 100, 50, None, False))

    def test_bad_arguments(self):
        for finder in FINDERS:
            with self.assertRaises(ValueError):
                finder(["..."], 0)
            with self.assertRaises(ValueError):
                finder([".#."])

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        solved = 0
        for _ in range(700):
            memory = rng.randint(1, 4)
            grid = random_grid(rng, 5, 13 if memory == 4 else 21)
            start = rng.choice((0, 1, 2, 3, 5, 8, 100))
            rules = Rules(start, rng.randint(0, 4),
                          rng.choice((None, None, start, start + 1)),
                          rng.random() < 0.4)
            expected = any(
                slow_drive(grid, program, rules.start_fuel,
                           rules.refuel_amount, rules.capacity,
                           rules.strict_refuel) is not None
                for program in itertools.product(ALL, repeat=memory))
            solved += expected
            self.check(grid, memory, rules, expected)
        self.assertTrue(50 < solved < 650)

    def test_random_drive_against_slow_drive(self):
        rng = random.Random(22)
        for _ in range(4000):
            grid = random_grid(rng, 4, 11)
            program = rng.choices(ALL, weights=(5, 1, 1, 1, 2),
                                  k=rng.randint(1, 6))
            start = rng.randint(0, 6)
            rules = Rules(start, rng.randint(0, 4),
                          rng.choice((None, start, start + 2)),
                          rng.random() < 0.3)
            self.assertEqual(
                drive(grid, program, rules),
                slow_drive(grid, program, rules.start_fuel,
                           rules.refuel_amount, rules.capacity,
                           rules.strict_refuel))


class SmallestMemoryTest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(smallest_memory(["....."]), 1)
        self.assertEqual(smallest_memory([".....", "...#.", "....."]), 3)
        self.assertIsNone(smallest_memory(["...#."]))
        self.assertIsNone(smallest_memory([".....", "...#.", "....."], 2))

    def test_strict_rule_is_not_monotone(self):
        # The stairs accept down, right, down, right. Three slots break the
        # rhythm, and the strict rule leaves no idle command.
        stairs = ["#" * 11 for _ in range(11)]
        cells = [list(row) for row in stairs]
        for i in range(5, 11):
            cells[i][i] = "."
            if i < 10:
                cells[i + 1][i] = "."
        grid = ["".join(row) for row in cells]
        strict = Rules(strict_refuel=True)
        self.check_sizes(grid, strict, {1: False, 2: True, 3: False, 4: True})
        self.check_sizes(grid, Rules(), {1: False, 2: True, 3: True, 4: True})
        self.assertEqual(smallest_memory(grid, 10, strict), 2)

    def check_sizes(self, grid, rules, expected):
        for memory, works in expected.items():
            for finder in FINDERS:
                with self.subTest(memory=memory, finder=finder.__name__):
                    self.assertEqual(
                        finder(grid, memory, rules) is not None, works)

    def test_bad_limit(self):
        with self.assertRaises(ValueError):
            smallest_memory(["..."], 0)


if __name__ == "__main__":
    unittest.main()
