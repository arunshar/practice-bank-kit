import math
import random
import unittest
from fractions import Fraction
from functools import lru_cache

from solution import (
    GREEN,
    RED,
    drive,
    expected_waits,
    hidden_timer_wait,
    should_wait,
    start_wait,
)


def brute_start(rows, cols, p_green=0.5, max_time=1.0, slices=400, hidden=False):
    """Average the better choice over many evenly spaced times left, with no formula."""
    times = [(k + 0.5) * max_time / slices for k in range(slices)]

    @lru_cache(maxsize=None)
    def value(i, j):
        if (i, j) == (rows - 1, cols - 1):
            return 0.0
        down = value(i + 1, j) if i + 1 < rows else math.inf
        right = value(i, j + 1) if j + 1 < cols else math.inf

        def light(now, later):
            if hidden:
                return min(now, later + sum(times) / slices)
            return sum(min(now, t + later) for t in times) / slices

        return p_green * light(down, right) + (1 - p_green) * light(right, down)

    return value(0, 0)


class ExpectedWaits(unittest.TestCase):
    def test_one_cell(self):
        self.assertEqual(expected_waits(1), [[0.0]])

    def test_two_by_two(self):
        self.assertEqual(expected_waits(2), [[0.25, 0.25], [0.25, 0.0]])

    def test_three_by_three(self):
        self.assertEqual(
            expected_waits(3),
            [[23 / 64, 23 / 64, 0.5], [23 / 64, 0.25, 0.25], [0.5, 0.25, 0.0]],
        )

    def test_four_by_four_start_exact(self):
        # (1, 1) and (1, 2) both hold 23/64, as in the 3 by 3 table, and (0, 3) holds 3/4.
        inner = Fraction(23, 64)
        gap = Fraction(3, 4) - inner
        at_0_2 = inner + (gap - gap * gap / 2) / 2
        gap = at_0_2 - inner
        start = inner + (gap - gap * gap / 2) / 2       # (0, 1) and (0, 0) are equal.
        self.assertAlmostEqual(expected_waits(4)[0][0], float(start), places=12)
        self.assertAlmostEqual(expected_waits(4)[0][0], 0.431782512925565, places=12)

    def test_walls_cost_a_quarter_per_step(self):
        table = expected_waits(7)
        for k in range(7):
            self.assertAlmostEqual(table[6][k], (6 - k) / 4)
            self.assertAlmostEqual(table[k][6], (6 - k) / 4)

    def test_matches_brute_force(self):
        for n in range(1, 7):
            self.assertAlmostEqual(expected_waits(n)[0][0], brute_start(n, n), places=4)

    def test_smaller_grid_is_the_lower_right_part(self):
        big, small = expected_waits(9), expected_waits(4)
        self.assertEqual([row[5:] for row in big[5:]], small)

    def test_bad_n(self):
        for bad in (0, -1, 2.0, "3", None, True):
            for call in (expected_waits, hidden_timer_wait):
                with self.subTest(bad=bad, call=call.__name__), self.assertRaises(ValueError):
                    call(bad)


class ShouldWait(unittest.TestCase):
    def test_examples(self):
        self.assertIs(should_wait(3, 0, 1, RED, 0.125), True)
        self.assertIs(should_wait(3, 0, 1, RED, 0.5), False)
        self.assertIs(should_wait(3, 0, 2, RED, 1), True)

    def test_equal_costs_go_now(self):
        # Both choices at (0, 1) cost exactly 1/2 when red has 1/4 left.
        self.assertFalse(should_wait(3, 0, 1, RED, 0.25))
        self.assertTrue(should_wait(3, 0, 1, RED, math.nextafter(0.25, 0)))

    def test_walls(self):
        for k in range(3):
            for t in (0, 0.5, 1):
                self.assertTrue(should_wait(4, 3, k, GREEN, t))
                self.assertFalse(should_wait(4, 3, k, RED, t))
                self.assertTrue(should_wait(4, k, 3, RED, t))
                self.assertFalse(should_wait(4, k, 3, GREEN, t))

    def test_picks_the_cheaper_choice_inside(self):
        n = 6
        value = expected_waits(n)
        for i in range(n - 1):
            for j in range(n - 1):
                for t in (0, 0.01, 0.1, 0.3, 0.45, 0.7, 1):
                    down, right = value[i + 1][j], value[i][j + 1]
                    self.assertEqual(should_wait(n, i, j, GREEN, t), t + right < down)
                    self.assertEqual(should_wait(n, i, j, RED, t), t + down < right)

    def test_shape_of_the_policy(self):
        n = 14
        for i in range(n - 1):
            for j in range(n - 1):
                # Zero time left shows which color may wait at all.
                self.assertEqual(should_wait(n, i, j, GREEN, 0), i > j)
                self.assertEqual(should_wait(n, i, j, RED, 0), j > i)
                self.assertFalse(should_wait(n, i, j, GREEN, 1))
                self.assertFalse(should_wait(n, i, j, RED, 1))

    def test_bad_input(self):
        for args in ((0, 0, 0, RED, 0.5), (True, 0, 0, RED, 0.5), (1, 0, 0, RED, 0.5),
                     (3, 2, 2, RED, 0.5), (3, -1, 0, RED, 0.5), (3, 0, 3, RED, 0.5),
                     (3, 0, True, RED, 0.5), (3, 0, 1.0, RED, 0.5), (3, 0, 0, "blue", 0.5),
                     (3, 0, 0, RED, -0.1), (3, 0, 0, RED, 1.1), (3, 0, 0, RED, math.nan)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                should_wait(*args)


class Drive(unittest.TestCase):
    def test_one_cell_needs_no_light(self):
        self.assertEqual(drive(1, []), (0.0, [(0, 0)]))

    def test_example_waits_twice(self):
        lights = [(RED, 0.5), (RED, 0.125), (GREEN, 0.75), (GREEN, 0.5)]
        self.assertEqual(
            drive(3, lights), (0.625, [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)])
        )

    def test_tie_goes_now(self):
        # At (0, 1) of a 3 by 3 grid the red threshold is exactly 0.25.
        lights = [(RED, 0.9), (RED, 0.25), (GREEN, 0.5), (GREEN, 0.5)]
        self.assertEqual(
            drive(3, lights), (0.0, [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)])
        )

    def test_just_below_the_tie_waits(self):
        lights = [(RED, 0.9), (RED, 0.2499), (GREEN, 0.5), (RED, 0.5)]
        total, path = drive(3, lights)
        self.assertAlmostEqual(total, 0.2499)
        self.assertEqual(path, [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)])

    def test_zero_time_left(self):
        # The start never waits, even for zero time. The bottom wall still switches.
        self.assertEqual(drive(2, [(GREEN, 0), (GREEN, 0)]), (0, [(0, 0), (1, 0), (1, 1)]))

    def test_full_time_left_at_a_wall(self):
        self.assertEqual(drive(2, [(RED, 1), (RED, 1)]), (1, [(0, 0), (0, 1), (1, 1)]))

    def test_extra_lights_are_ignored(self):
        lights = [(GREEN, 0.5), (RED, 0.5), ("blue", 9)]
        self.assertEqual(drive(2, lights), (0.0, [(0, 0), (1, 0), (1, 1)]))

    def test_bad_input(self):
        ok = (GREEN, 0.5)
        for lights in ([], [ok], [ok, ("blue", 0.5)], [ok, (RED, -0.01)],
                       [ok, (RED, 1.01)], [ok, (RED, math.nan)]):
            with self.subTest(lights=lights), self.assertRaises(ValueError):
                drive(2, lights)
        with self.assertRaises(ValueError):
            drive(0, [])

    def test_average_matches_the_table(self):
        rng = random.Random(31)
        n, runs = 4, 20000
        total = 0.0
        for _ in range(runs):
            lights = [(rng.choice((GREEN, RED)), rng.random()) for _ in range(2 * (n - 1))]
            wait, path = drive(n, lights)
            total += wait
            self.assertEqual((len(path), path[-1]), (2 * n - 1, (n - 1, n - 1)))
        self.assertAlmostEqual(total / runs, expected_waits(n)[0][0], delta=0.015)


class StartWait(unittest.TestCase):
    def test_defaults_match_the_table(self):
        for n in (1, 2, 3, 10, 60):
            self.assertAlmostEqual(start_wait(n, n), expected_waits(n)[0][0], places=12)

    def test_single_row_and_column(self):
        self.assertAlmostEqual(start_wait(1, 4, 0.8), 1.2)   # Green blocks a right move.
        self.assertAlmostEqual(start_wait(4, 1, 0.8), 0.3)   # Red blocks a down move.

    def test_one_color_only(self):
        # Always green: go down for free, then wait 1/2 for each step to the right.
        self.assertAlmostEqual(start_wait(1, 3, 1.0), 1.0)
        self.assertAlmostEqual(start_wait(3, 1, 1.0), 0.0)
        self.assertAlmostEqual(start_wait(3, 1, 0.0), 1.0)

    def test_time_scale(self):
        self.assertAlmostEqual(start_wait(5, 7, 0.3, 4.0), 4 * start_wait(5, 7, 0.3), places=12)

    def test_extreme_time_scales(self):
        base = start_wait(3, 3)
        for top in (1e-300, 1e200, 1e308):
            self.assertTrue(math.isclose(start_wait(3, 3, 0.5, top), base * top, rel_tol=1e-12))

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(60):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            p, top = rng.choice((0.0, 1.0, rng.random())), rng.uniform(0.2, 3)
            with self.subTest(rows=rows, cols=cols, p=p, top=top):
                self.assertAlmostEqual(
                    start_wait(rows, cols, p, top), brute_start(rows, cols, p, top), places=4
                )

    def test_bad_input(self):
        for args in ((0, 2), (2, 0), (2, -1), (2.5, 2), (True, 2), (2, 2, -0.1), (2, 2, 1.1),
                     (2, 2, math.nan), (2, 2, 0.5, 0), (2, 2, 0.5, -1), (2, 2, 0.5, math.inf),
                     (2, 2, 0.5, math.nan)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                start_wait(*args)


class HiddenTimer(unittest.TestCase):
    def test_small_values(self):
        for n, want in ((1, 0.0), (2, 0.25), (3, 0.375), (4, 0.46875)):
            self.assertAlmostEqual(hidden_timer_wait(n), want, places=12)

    def test_matches_brute_force(self):
        for n in range(1, 13):
            self.assertAlmostEqual(hidden_timer_wait(n), brute_start(n, n, hidden=True), places=9)

    def test_seeing_the_timer_helps_from_three_up(self):
        self.assertAlmostEqual(hidden_timer_wait(2), start_wait(2, 2))
        for n in range(3, 30):
            self.assertLess(start_wait(n, n), hidden_timer_wait(n))

    def test_large_grid_stays_finite(self):
        self.assertAlmostEqual(hidden_timer_wait(100_001), math.sqrt(100_000 / math.pi) / 2, delta=0.001)


if __name__ == "__main__":
    unittest.main()
