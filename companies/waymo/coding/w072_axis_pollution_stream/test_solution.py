"""Tests for w072. They import only public names from the solution module."""

import random
import unittest
from fractions import Fraction

from solution import FastPollutedAxis, GridPollutedAxis, PollutedAxis

HALF = Fraction(1, 2)


def brute_pieces(ranges, length, tolerance=Fraction(1, 10**9)):
    """Clip, sort and join every range from scratch with exact fractions."""
    clipped = []
    for start, end in ranges:
        start, end = max(Fraction(start), Fraction(0)), min(Fraction(end), Fraction(length))
        if start < end:
            clipped.append((start, end))
    pieces = []
    for start, end in sorted(clipped):
        if pieces and start - pieces[-1][1] <= tolerance:
            pieces[-1] = (pieces[-1][0], max(pieces[-1][1], end))
        else:
            pieces.append((start, end))
    return pieces


def brute_covered(ranges, length, tolerance=Fraction(1, 10**9)):
    pieces = brute_pieces(ranges, length, tolerance)
    return (
        len(pieces) == 1
        and pieces[0][0] <= tolerance
        and length - pieces[0][1] <= tolerance
    )


def around(point):
    return (Fraction(point) - HALF, Fraction(point) + HALF)


def both(length=50):
    """One empty object of each class that accepts real-valued points."""
    return [PollutedAxis(length), FastPollutedAxis(length)]


class ExampleTests(unittest.TestCase):
    def test_short_axis_step_by_step(self):
        steps = [
            (0.5, False, [(0.0, 1.0)]),
            (2.25, False, [(0.0, 1.0), (1.75, 2.75)]),
            (0.5, False, [(0.0, 1.0), (1.75, 2.75)]),
            (1.25, False, [(0.0, 2.75)]),
            (7, False, [(0.0, 2.75)]),
            (3.25, True, [(0.0, 3.0)]),
            (1, True, [(0.0, 3.0)]),
        ]
        axis, fast = both(3)
        for point, covered, ranges in steps:
            with self.subTest(point=point):
                self.assertIs(axis.ingest(point), covered)
                self.assertEqual(axis.polluted_ranges(), ranges)
                self.assertIs(fast.ingest(point), covered)

    def test_fifty_half_points_cover_the_default_axis(self):
        for axis in both():
            with self.subTest(version=type(axis).__name__):
                answers = [axis.ingest(i + 0.5) for i in range(50)]
                self.assertEqual(answers, [False] * 49 + [True])

    def test_whole_points_need_both_ends(self):
        for axis in both():
            with self.subTest(version=type(axis).__name__):
                answers = [axis.ingest(i) for i in range(51)]
                self.assertEqual(answers, [False] * 50 + [True])

    def test_decimal_steps_touch_in_spite_of_rounding(self):
        self.assertLess(0.1 + 0.5, 1.1 - 0.5)  # the float ends leave a tiny false gap
        for axis in both():
            with self.subTest(version=type(axis).__name__):
                answers = [axis.ingest(i + 0.1) for i in range(51)]
                self.assertEqual(answers, [False] * 50 + [True])

    def test_ranges_example(self):
        axis = PollutedAxis(10)
        self.assertFalse(axis.ingest_range(0, 4))
        self.assertFalse(axis.ingest_range(6, 12))
        self.assertEqual(axis.polluted_length(), 8.0)
        self.assertFalse(axis.ingest_range(4.5, 5))
        self.assertTrue(axis.ingest_range(3, 6))
        self.assertEqual(axis.polluted_ranges(), [(0.0, 10.0)])

    def test_grid_example(self):
        axis = GridPollutedAxis(4, length=2)
        self.assertEqual([axis.ingest(s) for s in (2, 7, 5, 6)], [False, False, True, True])


class EdgeTests(unittest.TestCase):
    def test_clean_axis(self):
        axis = PollutedAxis()
        self.assertFalse(axis.is_covered())
        self.assertEqual(axis.polluted_ranges(), [])
        self.assertEqual(axis.polluted_length(), 0)

    def test_points_outside_the_axis(self):
        axis = PollutedAxis()
        for point in (-0.5, 50.5, -7, 60, 1e300, -1e300):
            self.assertFalse(axis.ingest(point))
            self.assertEqual(axis.polluted_ranges(), [])
        axis.ingest(-0.25)
        axis.ingest(50.25)
        self.assertEqual(axis.polluted_ranges(), [(0.0, 0.25), (49.75, 50.0)])
        fast = FastPollutedAxis(1)
        for point in (-0.5, 1.5, -7, 60, 1e300, -1e300):
            self.assertFalse(fast.ingest(point))
        self.assertFalse(fast.ingest(-0.25))
        self.assertTrue(fast.ingest(0.75))

    def test_one_point_on_a_unit_axis(self):
        for axis in both(1):
            self.assertTrue(axis.ingest(0.5))
        for axis in both(1):
            self.assertFalse(axis.ingest(0.49))
            self.assertTrue(axis.ingest(0.51))

    def test_gap_sizes_around_the_tolerance(self):
        for gap, covered in ((5e-10, True), (4e-9, False)):
            for axis in both(2):
                with self.subTest(gap=gap, version=type(axis).__name__):
                    axis.ingest(0.25)
                    axis.ingest(1.25 + gap)
                    self.assertIs(axis.ingest(1.75), covered)
        for gap, covered in ((5e-10, True), (4e-9, False)):
            for axis in both(1):
                with self.subTest(edge_gap=gap, version=type(axis).__name__):
                    self.assertIs(axis.ingest(0.5 + gap), covered)
                for other in both(1):
                    self.assertIs(other.ingest(0.5 - gap), covered)

    def test_piece_count_does_not_grow_with_the_stream(self):
        axis = PollutedAxis()
        spaced = [-0.49 + i * 1.0196 for i in range(51)]
        for point in spaced:
            axis.ingest(point)
        self.assertEqual(len(axis.polluted_ranges()), 51)
        rng = random.Random(1)
        for _ in range(2000):
            axis.ingest(rng.choice(spaced))
        self.assertEqual(len(axis.polluted_ranges()), 51)

    def test_one_range_swallows_many(self):
        axis = PollutedAxis(100)
        for i in range(0, 100, 4):
            axis.ingest_range(i, i + 1)
        self.assertEqual(len(axis.polluted_ranges()), 25)
        self.assertEqual(axis.polluted_length(), 25)
        axis.ingest_range(4.5, 88.5)
        expected = [(0, 1), (4, 89), (92, 93), (96, 97)]
        self.assertEqual(axis.polluted_ranges(), expected)
        self.assertEqual(axis.polluted_length(), 88)

    def test_empty_range(self):
        axis = PollutedAxis(5)
        self.assertFalse(axis.ingest_range(2, 2))
        self.assertEqual(axis.polluted_ranges(), [])

    def test_returned_list_is_a_copy(self):
        axis = PollutedAxis()
        axis.ingest(3)
        axis.polluted_ranges().clear()
        self.assertEqual(axis.polluted_ranges(), [(2.5, 3.5)])

    def test_grid_edges(self):
        axis = GridPollutedAxis(1, length=2)
        self.assertEqual([axis.ingest(s) for s in (-1, 3, 0, 1, 1, 2)],
                         [False, False, False, False, False, True])

    def test_invalid_input(self):
        bad = [float("nan"), float("inf"), -float("inf"), "3", None, True, 10**400]
        for value in bad:
            for axis in both():
                with self.subTest(value=value), self.assertRaises(ValueError):
                    axis.ingest(value)
            with self.subTest(length=value), self.assertRaises(ValueError):
                PollutedAxis(value)
        axis = PollutedAxis()
        axis.ingest(3)
        for args in ((4, 3), (float("nan"), 3), (1, "2")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                axis.ingest_range(*args)
        self.assertEqual(axis.polluted_ranges(), [(2.5, 3.5)])
        for make in (
            lambda: PollutedAxis(0),
            lambda: PollutedAxis(-1),
            lambda: FastPollutedAxis(0),
            lambda: FastPollutedAxis(2.5),
            lambda: GridPollutedAxis(0),
            lambda: GridPollutedAxis(2, 1.5),
            lambda: GridPollutedAxis(True),
            lambda: GridPollutedAxis(2).ingest(1.0),
            lambda: GridPollutedAxis(2).ingest(False),
        ):
            with self.assertRaises(ValueError):
                make()


class RandomTests(unittest.TestCase):
    def test_eighths_against_brute_force(self):
        # Multiples of 1/8 are exact floats, so touching ends are common and exact.
        rng = random.Random(72)
        reached = 0
        for _ in range(250):
            length = rng.randint(1, 5)
            axis, fast = both(length)
            grid = GridPollutedAxis(8, length)
            ranges = []
            for _ in range(rng.randint(1, 30)):
                step = rng.randint(-8, 8 * length + 8)
                ranges.append(around(Fraction(step, 8)))
                expected = brute_covered(ranges, length)
                self.assertIs(axis.ingest(step / 8), expected)
                self.assertIs(fast.ingest(step / 8), expected)
                self.assertIs(grid.ingest(step), expected)
                pieces = brute_pieces(ranges, length)
                self.assertEqual(axis.polluted_ranges(), pieces)
                self.assertEqual(axis.polluted_length(), sum(e - s for s, e in pieces))
            reached += expected
        self.assertGreater(reached, 50)

    def test_any_floats_against_brute_force(self):
        rng = random.Random(7272)
        reached = 0
        for _ in range(150):
            length = rng.randint(1, 4)
            axis, fast = both(length)
            ranges = []
            for _ in range(rng.randint(1, 30)):
                point = rng.uniform(-1, length + 1)
                ranges.append(around(point))
                expected = brute_covered(ranges, length)
                self.assertIs(axis.ingest(point), expected)
                self.assertIs(fast.ingest(point), expected)
                self.assertEqual(len(axis.polluted_ranges()), len(brute_pieces(ranges, length)))
            reached += expected
        self.assertGreater(reached, 40)

    def test_ranges_of_any_width_against_brute_force(self):
        rng = random.Random(727272)
        for _ in range(250):
            length = rng.randint(1, 6)
            axis = PollutedAxis(length)
            ranges = []
            for _ in range(rng.randint(1, 25)):
                start = rng.randint(-8, 8 * length + 8)
                end = start + rng.choice((0, 1, 2, 5, 12))
                ranges.append((Fraction(start, 8), Fraction(end, 8)))
                covered = axis.ingest_range(start / 8, end / 8)
                self.assertIs(covered, brute_covered(ranges, length))
                self.assertEqual(axis.polluted_ranges(), brute_pieces(ranges, length))

    def test_arrival_order_does_not_matter(self):
        rng = random.Random(5)
        points = [rng.uniform(0, 50) for _ in range(60)]
        results = []
        for _ in range(5):
            rng.shuffle(points)
            axis = PollutedAxis()
            for point in points:
                axis.ingest(point)
            results.append(axis.polluted_ranges())
        self.assertTrue(all(result == results[0] for result in results))


class AdversarialTests(unittest.TestCase):
    def test_gap_around_a_whole_number(self):
        # The clean gap has one half on each side of the number 1.
        for half, covered in ((1e-10, True), (3e-9, False)):
            for axis in both(2):
                with self.subTest(half=half, version=type(axis).__name__):
                    axis.ingest(0.25)
                    axis.ingest(0.5 - half)
                    axis.ingest(1.75)
                    self.assertIs(axis.ingest(1.5 + half), covered)
                    self.assertTrue(axis.ingest(1))

    def test_axis_whose_length_is_not_whole(self):
        axis = PollutedAxis(1.5)
        for point in (-0.375, 0.75, 1.9375):
            self.assertFalse(axis.ingest(point))
        pieces = [(0.0, 0.125), (0.25, 1.25), (1.4375, 1.5)]
        self.assertEqual(axis.polluted_ranges(), pieces)
        self.assertFalse(axis.ingest(0.5))
        self.assertTrue(axis.ingest(1))
        self.assertEqual(axis.polluted_ranges(), [(0.0, 1.5)])


if __name__ == "__main__":
    unittest.main()
