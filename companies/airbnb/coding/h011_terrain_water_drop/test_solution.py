"""Tests for h011, terrain rendering and water drop simulation."""
import random
import time
import unittest

from solution import (
    AIR,
    GROUND,
    WATER,
    drop_water,
    drop_water_bulk,
    drop_water_lower_side,
    drop_water_open_edges,
    dump_water,
    render_terrain,
)

REPORTED = [5, 4, 3, 2, 1, 3, 4, 0, 3, 4]
DEMO = [4, 2, 1, 3, 2, 0, 2, 5]


def picture(*rows):
    """Turn readable rows ('+', 'W', '.') into the expected text."""
    table = {"+": GROUND, "W": WATER, ".": AIR}
    return "\n".join("".join(table[ch] for ch in row) for row in rows)


def can_fall(levels, start, step, open_edges):
    """True when a unit at start reaches a strictly lower place without going up."""
    here = start
    while True:
        nxt = here + step
        if not 0 <= nxt < len(levels):
            return open_edges
        if levels[nxt] > levels[here]:
            return False
        if levels[nxt] < levels[start]:
            return True
        here = nxt


def lowest_place(levels, column, step):
    """Move one column at a time while a lower place is ahead. Return where the unit stops."""
    here = column
    while can_fall(levels, here, step, False):
        here += step
    return here


def brute_lower_side(heights, units, column):
    levels = list(heights)
    for _ in range(units):
        left, right = (lowest_place(levels, column, step) for step in (-1, 1))
        levels[right if levels[right] < levels[left] else left] += 1
    return [a - b for a, b in zip(levels, heights)]


def brute(heights, units, column, open_edges=False):
    """Move every unit one column at a time, straight from the stated rule."""
    levels = list(heights)
    lost = 0
    for _ in range(units):
        here, gone = column, False
        for step in (-1, 1):
            while not gone and can_fall(levels, here, step, open_edges):
                here += step
                gone = not 0 <= here < len(levels)
            if gone or here != column:
                break
        if gone:
            lost += 1
        else:
            levels[here] += 1
    return [a - b for a, b in zip(levels, heights)], lost


class ReportedTests(unittest.TestCase):
    def test_characters(self):
        self.assertEqual((GROUND, WATER, AIR), ("+", "W", " "))

    def test_part_1(self):
        self.assertEqual(render_terrain(REPORTED), picture(
            "+.........",
            "++....+..+",
            "+++..++.++",
            "++++.++.++",
            "+++++++.++",
            "++++++++++"))

    def test_part_2(self):
        for function in (drop_water, drop_water_bulk, drop_water_lower_side):
            self.assertEqual(function(REPORTED, 8, 1), [0, 0, 1, 2, 3, 1, 0, 1, 0, 0])
        self.assertEqual(dump_water(terrain=REPORTED, water_amount=8, column=1), picture(
            "+.........",
            "++WWWW+..+",
            "+++WW++.++",
            "++++W++.++",
            "+++++++W++",
            "++++++++++"))

    def test_practice_trace(self):
        steps = [[0, 1, 0, 0, 0], [0, 1, 0, 1, 0], [0, 1, 1, 1, 0], [0, 2, 1, 1, 0]]
        for function in (drop_water, drop_water_bulk, drop_water_lower_side):
            for units, water in enumerate(steps, start=1):
                self.assertEqual(function([3, 1, 2, 1, 3], units, 2), water)


class RenderTests(unittest.TestCase):
    def test_dry_demo(self):
        self.assertEqual(render_terrain(DEMO), picture(
            ".......+",
            "+......+",
            "+..+...+",
            "++.++.++",
            "+++++.++",
            "++++++++"))

    def test_water_sits_on_ground(self):
        self.assertEqual(render_terrain([2, 0, 1], [0, 1, 2]), picture(
            "..W",
            "+.W",
            "+W+",
            "+++"))

    def test_water_can_be_the_top_row(self):
        self.assertEqual(render_terrain([0], [2]), picture("W", "W", "+"))

    def test_nothing_above_level_zero(self):
        self.assertEqual(render_terrain([]), "")
        self.assertEqual(render_terrain([0, 0]), GROUND * 2)  # only the base row

    def test_rows_keep_full_width(self):
        self.assertEqual(render_terrain([1, 0, 0]), GROUND + AIR + AIR + "\n" + GROUND * 3)

    def test_bad_input(self):
        for args in (([1, -1],), ([1.5],), ([True],), ([1, 2], [0]), ([1], [-1]), ([], [1])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                render_terrain(*args)


class DropTests(unittest.TestCase):
    CASES = [
        # heights, units, column, expected water
        (DEMO, 0, 3, [0, 0, 0, 0, 0, 0, 0, 0]),
        (DEMO, 1, 3, [0, 0, 1, 0, 0, 0, 0, 0]),
        (DEMO, 3, 3, [0, 1, 2, 0, 0, 0, 0, 0]),
        (DEMO, 6, 3, [0, 1, 2, 0, 1, 2, 0, 0]),
        ([1, 1, 1], 1, 1, [0, 1, 0]),            # flat ground: the unit stays
        ([1, 1, 1], 2, 1, [1, 1, 0]),            # then left before right
        ([1, 1, 1], 3, 1, [1, 1, 1]),
        ([0, 0, 1, 0, 0], 3, 2, [1, 1, 0, 1, 0]),  # nearest column of a flat valley
        ([0, 2, 2, 1], 1, 3, [0, 0, 0, 1]),      # a rise blocks the path
        ([0, 2, 2, 1], 2, 3, [1, 0, 0, 1]),      # flat after one unit, then downhill
        ([2, 2, 0], 1, 0, [0, 0, 1]),            # crosses a flat part to go down
        ([3, 1, 3], 5, 1, [1, 3, 1]),            # valley overflows, end walls hold
        ([7], 4, 0, [4]),
        # Water crosses the left wall before the right side is full again.
        ([3, 0, 1, 0, 0], 2, 3, [0, 1, 0, 1, 0]),
    ]

    def test_cases(self):
        for function in (drop_water, drop_water_bulk):
            for heights, units, column, expected in self.CASES:
                with self.subTest(f=function.__name__, h=heights, u=units, c=column):
                    before = list(heights)
                    self.assertEqual(function(heights, units, column), expected)
                    self.assertEqual(heights, before)

    def test_picture_after_drop(self):
        self.assertEqual(dump_water(DEMO, 6, 3), picture(
            ".......+",
            "+......+",
            "+WW+W..+",
            "++W++W++",
            "+++++W++",
            "++++++++"))

    def test_bad_input(self):
        bad = [([1, 2], 1, -1), ([1, 2], 1, 2), ([], 0, 0), ([1], -1, 0),
               ([-1], 1, 0), ([1], 1.0, 0), ([1], 1, 0.0), ([1], True, 0)]
        functions = (
            drop_water, drop_water_bulk, drop_water_lower_side, drop_water_open_edges, dump_water
        )
        for function in functions:
            for args in bad:
                with self.subTest(f=function.__name__, args=args):
                    with self.assertRaises(ValueError):
                        function(*args)

    def test_second_drop_continues_from_the_surface(self):
        first = drop_water(DEMO, 4, 3)
        surface = [h + w for h, w in zip(DEMO, first)]
        second = drop_water(surface, 5, 3)
        self.assertEqual([a + b for a, b in zip(first, second)], drop_water(DEMO, 9, 3))

    def test_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(20000):
            n = rng.randint(1, 9)
            heights = [rng.randint(0, rng.choice([1, 3, 6])) for _ in range(n)]
            units, column = rng.randint(0, 30), rng.randrange(n)
            expected, _ = brute(heights, units, column)
            self.assertEqual(sum(expected), units)
            args = (heights, units, column)
            self.assertEqual(drop_water(*args), expected, args)
            self.assertEqual(drop_water_bulk(*args), expected, args)

    def test_deep_basins_and_end_columns(self):
        # Many walls at different heights, with enough water to cross all of them.
        rng = random.Random(755)
        for _ in range(400):
            n = rng.randint(10, 30)
            heights = [rng.randint(0, rng.choice([2, 12])) for _ in range(n)]
            units = rng.randint(0, 14 * n)
            for column in (0, n // 2, n - 1):
                args = (heights, units, column)
                self.assertEqual(drop_water_bulk(*args), drop_water(*args), args)

    def test_nearest_low_place_after_a_flat_part(self):
        # The walk crosses a flat part first. After it, the nearest lowest column wins, and
        # a dip that is full lets the next unit pass to the column behind it.
        for function in (drop_water, drop_water_bulk):
            self.assertEqual(function([0, 0, 0, 1, 1], 1, 4), [0, 0, 1, 0, 0])
            self.assertEqual(function([0, 1, 0, 1, 1], 1, 4), [0, 0, 1, 0, 0])
            self.assertEqual(function([0, 1, 0, 1, 1], 2, 4), [1, 0, 1, 0, 0])


class LowerSideTests(unittest.TestCase):
    def test_the_lower_side_wins(self):
        self.assertEqual(drop_water([1, 2, 0], 1, 1), [1, 0, 0])
        self.assertEqual(drop_water_lower_side([1, 2, 0], 1, 1), [0, 0, 1])
        self.assertEqual(drop_water_lower_side([1, 2, 0], 2, 1), [1, 0, 1])  # a tie goes left

    def test_one_side_only_and_staying(self):
        self.assertEqual(drop_water_lower_side([2, 1, 0], 1, 1), [0, 0, 1])
        self.assertEqual(drop_water_lower_side([0, 1, 2], 1, 1), [1, 0, 0])
        self.assertEqual(drop_water_lower_side([1, 1, 1], 1, 1), [0, 1, 0])

    def test_against_brute_force(self):
        rng = random.Random(14)
        differs = 0
        for _ in range(4000):
            n = rng.randint(1, 9)
            heights = [rng.randint(0, 5) for _ in range(n)]
            args = (heights, rng.randint(0, 25), rng.randrange(n))
            water = drop_water_lower_side(*args)
            self.assertEqual(water, brute_lower_side(*args), args)
            differs += water != drop_water(*args)
        self.assertGreater(differs, 100)


class AdversarialTests(unittest.TestCase):
    def test_a_near_step_and_a_far_pit_fill_in_turn(self):
        # The left side has a pit behind a step, and the right side has a flat floor.
        heights = [0, 2, 3, 1, 1]
        self.assertEqual(drop_water(heights, 4, 2), [3, 1, 0, 0, 0])
        self.assertEqual(drop_water_lower_side(heights, 4, 2), [2, 0, 0, 1, 1])
        for function in (drop_water, drop_water_bulk, drop_water_lower_side):
            self.assertEqual(function(heights, 7, 2), [3, 1, 0, 2, 1])

    def test_water_rises_above_all_the_ground(self):
        for function in (drop_water, drop_water_bulk):
            self.assertEqual(function([0, 1], 5, 0), [3, 2])
        self.assertEqual(dump_water([0, 1], 5, 0), picture("WW", "WW", "W+", "++"))


class OpenEdgeTests(unittest.TestCase):
    def test_cases(self):
        cases = [
            ([1], 3, 0, [0], 3),                    # flat to the end: runs off
            ([2, 1, 2], 3, 1, [0, 1, 0], 2),        # one unit fits, the rest leaves
            ([1, 1, 2], 1, 1, [0, 0, 0], 1),        # flat ground does not hold water
            ([3, 0, 1, 2], 4, 1, [0, 2, 1, 0], 1),  # leaves over the lower right side
            ([2, 1, 2], 0, 1, [0, 0, 0], 0),
        ]
        for heights, units, column, water, lost in cases:
            with self.subTest(h=heights, u=units, c=column):
                self.assertEqual(drop_water_open_edges(heights, units, column), (water, lost))

    def test_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(10000):
            n = rng.randint(1, 9)
            heights = [rng.randint(0, 5) for _ in range(n)]
            args = (heights, rng.randint(0, 25), rng.randrange(n))
            water, lost = drop_water_open_edges(*args)
            self.assertEqual((water, lost), brute(*args, open_edges=True), args)
            self.assertEqual(sum(water) + lost, args[1])


class BulkTests(unittest.TestCase):
    def test_huge_amount(self):
        self.assertEqual(drop_water_bulk([3, 1, 3], 10**18 + 1, 1),
                         [(10**18 + 8) // 3 - 3, (10**18 + 8) // 3 - 1, (10**18 + 8) // 3 - 3])

    def test_large_terrain(self):
        rng = random.Random(13)
        shapes = {
            "random": [rng.randint(0, 10**9) for _ in range(100_000)],
            "valley": [abs(i - 50_000) for i in range(100_000)],
            "hill": [50_000 - abs(i - 50_000) for i in range(100_000)],
        }
        start = time.perf_counter()
        for name, heights in shapes.items():
            with self.subTest(shape=name):
                water = drop_water_bulk(heights, 10**18, 50_000)
                self.assertEqual(sum(water), 10**18)
                surface = [h + w for h, w in zip(heights, water)]
                self.assertLessEqual(max(surface) - min(surface), 1)
        self.assertLess(time.perf_counter() - start, 5)


if __name__ == "__main__":
    unittest.main()
