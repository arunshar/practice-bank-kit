import random
import unittest
from fractions import Fraction
from itertools import product

from solution import (
    probability_ends_inside,
    probability_inside,
    probability_inside_box,
    probability_inside_with_traps,
)


def brute(start, sizes, steps, traps=(), may_return=False):
    """Follow every sequence of directions and return an exact fraction."""
    def inside(cell):
        return all(0 <= v < s for v, s in zip(cell, sizes)) and cell not in traps

    moves = list(product((-1, 1), repeat=len(sizes)))
    good = 0
    for choice in product(moves, repeat=steps):
        cell = tuple(start)
        visited = [inside(cell)]
        for move in choice:
            cell = tuple(v + d for v, d in zip(cell, move))
            visited.append(inside(cell))
        good += visited[-1] if may_return else all(visited)
    return Fraction(good, len(moves) ** steps)


class BaseTests(unittest.TestCase):
    def test_source_checks(self):
        for start in ((0, 0, 0), (3, 4, 3), (7, 0, 7)):
            self.assertEqual(probability_inside(*start, 0), 1.0)
        self.assertEqual(probability_inside(0, 0, 0, 1), 0.125)

    def test_my_examples(self):
        cases = [
            ((0, 0, 0), 2, 0.125),
            ((0, 0, 0), 3, 27 / 512),
            ((7, 0, 3), 1, 0.25),
            ((3, 4, 3), 3, 1.0),
            ((3, 4, 3), 4, 3375 / 4096),
            ((2, 5, 1), 5, 0.3814697265625),
        ]
        for start, steps, expected in cases:
            with self.subTest(start=start, steps=steps):
                self.assertEqual(probability_inside(*start, steps), expected)

    def test_every_corner_is_the_same(self):
        for corner in product((0, 7), repeat=3):
            self.assertEqual(probability_inside(*corner, 1), 0.125)
            self.assertEqual(probability_inside(*corner, 3), 27 / 512)

    def test_each_axis_counts(self):
        # One step from an edge keeps half of the moves on that axis only.
        for start, expected in (((0, 3, 3), 0.5), ((3, 0, 3), 0.5), ((3, 3, 7), 0.5),
                                ((3, 7, 7), 0.25), ((1, 6, 1), 1.0)):
            self.assertEqual(probability_inside(*start, 1), expected)

    def test_largest_source_step_count(self):
        self.assertEqual(probability_inside(0, 0, 0, 19), 41317670351411 / 2**54)
        self.assertEqual(probability_inside(3, 3, 3, 19), 7960824122434217 / 2**57)

    def test_first_possible_exit(self):
        # From 3 the wall at -1 is four steps away.
        self.assertEqual(probability_inside(3, 3, 3, 3), 1.0)
        self.assertEqual(probability_inside(3, 3, 3, 4), (15 / 16) ** 3)

    def test_probability_never_grows(self):
        for start in ((0, 0, 0), (2, 5, 1), (3, 4, 4)):
            values = [probability_inside(*start, n) for n in range(20)]
            self.assertEqual(values, sorted(values, reverse=True))

    def test_many_steps(self):
        value = probability_inside(3, 3, 3, 2000)
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1e-100)

    def test_bad_input(self):
        functions = (
            probability_inside,
            probability_ends_inside,
            lambda x, y, z, n: probability_inside_with_traps(x, y, z, n, ()),
        )
        bad = [(-1, 0, 0, 1), (0, 8, 0, 1), (0, 0, 8, 0), (0, 0, -1, 0), (0, 0, 0, -1),
               (0, 0, 0, 1.0), (0, 0, 0, True), (1.0, 0, 0, 1), (True, 0, 0, 1),
               ("0", 0, 0, 1), (0, None, 0, 1)]
        for function in functions:
            for args in bad:
                with self.subTest(args=args):
                    with self.assertRaises(ValueError):
                        function(*args)


class BoxTests(unittest.TestCase):
    def test_matches_the_cube(self):
        rng = random.Random(1)
        for _ in range(60):
            start = tuple(rng.randrange(8) for _ in range(3))
            steps = rng.randrange(20)
            self.assertEqual(probability_inside_box(start, (8, 8, 8), steps),
                             probability_inside(*start, steps))

    def test_flat_board(self):
        self.assertEqual(probability_inside_box((0, 0), (8, 8), 1), 0.25)
        self.assertEqual(probability_inside_box((0, 3), (8, 8), 1), 0.5)

    def test_line_and_tiny_boxes(self):
        self.assertEqual(probability_inside_box((0,), (2,), 3), 0.125)
        self.assertEqual(probability_inside_box((0, 1), (1, 3), 0), 1.0)
        self.assertEqual(probability_inside_box((0, 1), (1, 3), 1), 0.0)

    def test_random_against_brute_force(self):
        rng = random.Random(109)
        for _ in range(250):
            dims = rng.randint(1, 3)
            sizes = tuple(rng.randint(1, 5) for _ in range(dims))
            start = tuple(rng.randrange(s) for s in sizes)
            steps = rng.randint(0, 8 // dims)
            with self.subTest(start=start, sizes=sizes, steps=steps):
                self.assertEqual(probability_inside_box(start, sizes, steps),
                                 float(brute(start, sizes, steps)))

    def test_bad_boxes(self):
        for start, sizes in (((), ()), ((0,), (8, 8)), ((0, 0), (8,)), ((0,), (0,)),
                             ((3,), (3,)), ((-1,), (3,)), ((0,), (2.0,))):
            with self.subTest(start=start, sizes=sizes):
                with self.assertRaises(ValueError):
                    probability_inside_box(start, sizes, 1)


class ReturnTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(probability_ends_inside(0, 0, 0, 1), 0.125)
        self.assertEqual(probability_ends_inside(0, 0, 0, 2), 27 / 64)
        self.assertEqual(probability_ends_inside(5, 5, 5, 0), 1.0)

    def test_random_against_brute_force(self):
        # A walk of at most four steps can leave and return only near a wall.
        rng = random.Random(2)
        for _ in range(40):
            start = tuple(rng.choice((0, 1, 6, 7, 3)) for _ in range(3))
            steps = rng.randint(0, 3)
            self.assertEqual(probability_ends_inside(*start, steps),
                             float(brute(start, (8, 8, 8), steps, may_return=True)))
        self.assertEqual(probability_ends_inside(0, 7, 1, 4),
                         float(brute((0, 7, 1), (8, 8, 8), 4, may_return=True)))

    def test_never_below_the_strict_rule(self):
        for start in ((0, 0, 0), (3, 4, 1), (7, 7, 2)):
            for steps in range(20):
                self.assertGreaterEqual(probability_ends_inside(*start, steps),
                                        probability_inside(*start, steps))


class TrapTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(probability_inside_with_traps(0, 0, 0, 1, [(1, 1, 1)]), 0.0)
        self.assertEqual(probability_inside_with_traps(3, 3, 3, 1, [(4, 4, 4)]), 0.875)

    def test_start_on_a_trap(self):
        for steps in (0, 1, 3):
            self.assertEqual(probability_inside_with_traps(2, 2, 2, steps, {(2, 2, 2)}), 0.0)

    def test_trap_that_is_out_of_reach(self):
        # Every step changes the parity of x, so x = 4 comes only at even times.
        self.assertEqual(probability_inside_with_traps(3, 3, 3, 1, [(3, 3, 4)]), 1.0)

    def test_no_traps_matches_the_cube_everywhere(self):
        for start in product(range(8), repeat=3):
            self.assertEqual(probability_inside_with_traps(*start, 6, ()),
                             probability_inside(*start, 6))
        for start in ((0, 0, 0), (3, 4, 3), (1, 6, 2)):
            for steps in (18, 19):
                self.assertEqual(probability_inside_with_traps(*start, steps, []),
                                 probability_inside(*start, steps))

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        cells = list(product(range(8), repeat=3))
        for _ in range(40):
            traps = {c for c in cells if rng.random() < 0.3}
            start = rng.choice(cells)
            steps = rng.randint(0, 3)
            self.assertEqual(probability_inside_with_traps(*start, steps, traps),
                             float(brute(start, (8, 8, 8), steps, traps)))

    def test_bad_traps(self):
        for trap in ((8, 0, 0), (0, -1, 0), (0, 0), (0, 0, 1.0)):
            with self.subTest(trap=trap):
                with self.assertRaises(ValueError):
                    probability_inside_with_traps(0, 0, 0, 1, [trap])


class CrossCheckTests(unittest.TestCase):
    def test_a_wall_of_traps_acts_like_a_smaller_box(self):
        # Traps on the whole layer x = 4 leave a box with 4 cells along x.
        wall = [(4, y, z) for y in range(8) for z in range(8)]
        for x in range(4):
            for y, z in ((0, 0), (3, 6), (7, 1)):
                for steps in (0, 1, 5, 19):
                    with self.subTest(start=(x, y, z), steps=steps):
                        self.assertEqual(
                            probability_inside_with_traps(x, y, z, steps, wall),
                            probability_inside_box((x, y, z), (4, 8, 8), steps))

    def test_sizes_belong_to_their_own_axis(self):
        self.assertEqual(probability_inside_box((2, 2), (3, 8), 1), 0.5)
        self.assertEqual(probability_inside_box((2, 2), (8, 3), 1), 0.5)
        self.assertEqual(probability_inside_box((0, 1), (2, 3), 2), 0.125)
        self.assertEqual(probability_inside_box((1, 0), (3, 2), 2), 0.125)

    def test_result_below_the_smallest_float_is_zero(self):
        self.assertEqual(probability_inside(3, 3, 3, 5_000), 0.0)
        self.assertGreater(probability_ends_inside(3, 3, 3, 2_000), 0.0)


if __name__ == "__main__":
    unittest.main()
