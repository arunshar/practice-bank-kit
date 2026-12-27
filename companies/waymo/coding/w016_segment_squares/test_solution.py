"""Tests for w016: count squares formed by line segments."""

import random
import unittest
from itertools import combinations

from solution import (
    SquareDetector,
    count_squares,
    count_squares_without_joining,
    intersection_points,
    list_squares,
    min_area_rectangle,
    solve_text,
)

# Each example is (vertical, horizontal, joined count, count without joining).
EXAMPLES = {
    "1 source": (
        [(0, 0, 0, 2), (2, 0, 2, 2)],
        [(0, 0, 2, 0), (0, 2, 2, 2)],
        1,
        1,
    ),
    "2 hash shape": (
        [(1, 0, 1, 3), (2, 3, 2, 0)],
        [(0, 1, 3, 1), (3, 2, 0, 2)],
        1,
        1,
    ),
    "3 three by three": (
        [(0, 0, 0, 2), (1, 0, 1, 2), (2, 0, 2, 2)],
        [(0, 0, 2, 0), (0, 1, 2, 1), (0, 2, 2, 2)],
        5,
        5,
    ),
    "4 touching pieces": (
        [(0, 0, 0, 1), (0, 2, 0, 1), (2, 0, 2, 2), (2, 0, 2, 2)],
        [(0, 0, 2, 0), (0, 2, 2, 2)],
        1,
        0,
    ),
    "5 gap": (
        [(0, 0, 0, 1), (0, 2, 0, 3), (3, 0, 3, 3)],
        [(0, 0, 3, 0), (0, 3, 3, 3)],
        0,
        0,
    ),
}


def full_grid(xs, ys):
    vertical = [(x, ys[0], x, ys[-1]) for x in xs]
    horizontal = [(xs[0], y, xs[-1], y) for y in ys]
    return vertical, horizontal


def brute_joined(vertical, horizontal, size):
    """Mark every covered unit edge, then test every square on the board."""
    up, right = set(), set()
    for x, y1, _, y2 in vertical:
        up.update((x, y) for y in range(min(y1, y2), max(y1, y2)))
    for x1, y, x2, _ in horizontal:
        right.update((x, y) for x in range(min(x1, x2), max(x1, x2)))
    found = []
    for a in range(size):
        for b in range(size):
            for d in range(1, size - max(a, b)):
                if all(
                    (a, b + k) in up
                    and (a + d, b + k) in up
                    and (a + k, b) in right
                    and (a + k, b + d) in right
                    for k in range(d)
                ):
                    found.append((a, b, a + d, b + d))
    return sorted(found)


def brute_single(vertical, horizontal, size):
    def v_side(x, low, high):
        return any(
            s[0] == x and min(s[1], s[3]) <= low and max(s[1], s[3]) >= high
            for s in vertical
        )

    def h_side(y, low, high):
        return any(
            s[1] == y and min(s[0], s[2]) <= low and max(s[0], s[2]) >= high
            for s in horizontal
        )

    return sum(
        v_side(a, b, b + d)
        and v_side(a + d, b, b + d)
        and h_side(b, a, a + d)
        and h_side(b + d, a, a + d)
        for a in range(size)
        for b in range(size)
        for d in range(1, size - max(a, b))
    )


def brute_points(vertical, horizontal):
    return sorted(
        {
            (v[0], h[1])
            for v in vertical
            for h in horizontal
            if min(v[1], v[3]) <= h[1] <= max(v[1], v[3])
            and min(h[0], h[2]) <= v[0] <= max(h[0], h[2])
        }
    )


def random_board(rng, size, most):
    vertical, horizontal = [], []
    for _ in range(rng.randint(0, most)):
        x = rng.randrange(size)
        vertical.append((x, rng.randrange(size), x, rng.randrange(size)))
    for _ in range(rng.randint(0, most)):
        y = rng.randrange(size)
        horizontal.append((rng.randrange(size), y, rng.randrange(size), y))
    return vertical, horizontal


class ExampleTests(unittest.TestCase):
    def test_joined(self):
        for name, (vertical, horizontal, joined, _) in EXAMPLES.items():
            with self.subTest(name):
                self.assertEqual(count_squares(vertical, horizontal), joined)
                self.assertEqual(len(list_squares(vertical, horizontal)), joined)

    def test_without_joining(self):
        for name, (vertical, horizontal, _, single) in EXAMPLES.items():
            with self.subTest(name):
                self.assertEqual(
                    count_squares_without_joining(vertical, horizontal), single
                )

    def test_list_for_three_by_three(self):
        vertical, horizontal, _, _ = EXAMPLES["3 three by three"]
        self.assertEqual(
            list_squares(vertical, horizontal),
            [(0, 0, 1, 1), (0, 0, 2, 2), (0, 1, 1, 2), (1, 0, 2, 1), (1, 1, 2, 2)],
        )

    def test_points_of_hash_shape(self):
        vertical, horizontal, _, _ = EXAMPLES["2 hash shape"]
        self.assertEqual(
            intersection_points(vertical, horizontal),
            [(1, 1), (1, 2), (2, 1), (2, 2)],
        )


class EdgeTests(unittest.TestCase):
    def test_empty_sides(self):
        self.assertEqual(count_squares([], []), 0)
        self.assertEqual(count_squares([(0, 0, 0, 1)], []), 0)
        self.assertEqual(count_squares([], [(0, 0, 1, 0)]), 0)
        self.assertEqual(list_squares([], []), [])
        self.assertEqual(intersection_points([], []), [])

    def test_rectangle_is_not_a_square(self):
        vertical, horizontal = full_grid([0, 3], [0, 2])
        self.assertEqual(count_squares(vertical, horizontal), 0)

    def test_side_one_short(self):
        whole = [(0, 0, 0, 3), (3, 0, 3, 3)], [(0, 0, 3, 0), (0, 3, 3, 3)]
        self.assertEqual(count_squares(*whole), 1)
        short = [
            ([(0, 0, 0, 2), (3, 0, 3, 3)], whole[1]),
            ([(0, 0, 0, 3), (3, 1, 3, 3)], whole[1]),
            (whole[0], [(0, 0, 2, 0), (0, 3, 3, 3)]),
            (whole[0], [(0, 0, 3, 0), (1, 3, 3, 3)]),
        ]
        for vertical, horizontal in short:
            with self.subTest(vertical=vertical, horizontal=horizontal):
                self.assertEqual(count_squares(vertical, horizontal), 0)

    def test_duplicates_count_once(self):
        vertical, horizontal, _, _ = EXAMPLES["1 source"]
        self.assertEqual(count_squares(vertical * 3, horizontal * 2), 1)
        self.assertEqual(count_squares_without_joining(vertical * 3, horizontal * 2), 1)
        self.assertEqual(len(intersection_points(vertical * 3, horizontal * 2)), 4)

    def test_overlap_versus_single_segment(self):
        vertical = [(0, 0, 0, 2), (0, 1, 0, 3), (3, 0, 3, 3)]
        horizontal = [(0, 0, 3, 0), (0, 3, 3, 3)]
        self.assertEqual(count_squares(vertical, horizontal), 1)
        self.assertEqual(count_squares_without_joining(vertical, horizontal), 0)

    def test_nested_segment_does_not_hide_the_long_one(self):
        vertical = [(0, 0, 0, 3), (0, 1, 0, 2), (3, 0, 3, 3)]
        horizontal = [(0, 0, 3, 0), (0, 3, 3, 3)]
        self.assertEqual(count_squares_without_joining(vertical, horizontal), 1)

    def test_neighbor_integers_leave_a_gap(self):
        # [0, 1] and [2, 3] are neighbors on the integers but not on the line.
        self.assertEqual(count_squares(*EXAMPLES["5 gap"][:2]), 0)

    def test_zero_length_segments(self):
        vertical = [(0, 0, 0, 0), (1, 1, 1, 1)]
        horizontal = [(0, 0, 1, 0), (1, 1, 1, 1)]
        self.assertEqual(count_squares(vertical, horizontal), 0)
        self.assertEqual(count_squares_without_joining(vertical, horizontal), 0)
        self.assertEqual(intersection_points(vertical, horizontal), [(0, 0), (1, 1)])

    def test_endpoints_belong_to_segments(self):
        self.assertEqual(
            intersection_points([(2, 0, 2, 5)], [(0, 0, 2, 0), (2, 5, 4, 5)]),
            [(2, 0), (2, 5)],
        )
        self.assertEqual(intersection_points([(2, 0, 2, 5)], [(0, 6, 4, 6)]), [])
        self.assertEqual(intersection_points([(2, 0, 2, 5)], [(3, 1, 4, 1)]), [])

    def test_extreme_coordinates(self):
        big = 10**9
        vertical, horizontal = full_grid([-big, 0, big], [-big, 0, big])
        self.assertEqual(count_squares(vertical, horizontal), 5)
        self.assertIn((-big, -big, big, big), list_squares(vertical, horizontal))

    def test_bad_segments(self):
        bad = [
            ([(0, 0, 1, 1)], []),
            ([(0, 0, 1, 0)], []),
            ([], [(0, 0, 0, 1)]),
            ([(0, 0, 0)], []),
            ([], [(0, 0, 1.5, 0)]),
            ([(True, 0, True, 1)], []),
        ]
        functions = (
            count_squares,
            count_squares_without_joining,
            list_squares,
            intersection_points,
        )
        for function in functions:
            for vertical, horizontal in bad:
                with self.subTest(function=function.__name__, vertical=vertical):
                    with self.assertRaises(ValueError):
                        function(vertical, horizontal)


class AdversarialTests(unittest.TestCase):
    def test_squares_that_share_one_corner(self):
        # All four corners lie on one diagonal, but no big square is covered.
        vertical = [(0, 0, 0, 1), (1, 0, 1, 2), (2, 1, 2, 2)]
        horizontal = [(0, 0, 1, 0), (0, 1, 2, 1), (1, 2, 2, 2)]
        self.assertEqual(
            list_squares(vertical, horizontal), [(0, 0, 1, 1), (1, 1, 2, 2)]
        )
        self.assertEqual(count_squares(vertical, horizontal), 2)

    def test_shift_scale_and_swap_keep_the_count(self):
        rng = random.Random(161)
        for _ in range(300):
            vertical, horizontal = random_board(rng, 6, 16)
            joined = len(brute_joined(vertical, horizontal, 6))
            single = brute_single(vertical, horizontal, 6)
            k, dx, dy = rng.randint(1, 10**8), rng.randint(-9, 9), -(10**9)

            def move(segments):
                return [
                    (k * a + dx, k * b + dy, k * c + dx, k * d + dy)
                    for a, b, c, d in segments
                ]

            def swap(segments):
                return [(b, a, d, c) for a, b, c, d in segments]

            for v, h in (
                (move(vertical), move(horizontal)),
                (swap(horizontal), swap(vertical)),
            ):
                self.assertEqual(count_squares(v, h), joined)
                self.assertEqual(len(list_squares(v, h)), joined)
                self.assertEqual(count_squares_without_joining(v, h), single)


class TextTests(unittest.TestCase):
    def test_source_text(self):
        text = "2 2\n0 0 0 2\n2 0 2 2\n0 0 2 0\n0 2 2 2\n"
        self.assertEqual(solve_text(text), "1")

    def test_no_segments(self):
        self.assertEqual(solve_text("0 0"), "0")

    def test_bad_text(self):
        for text in (
            "",
            "1",
            "-1 1 0 0 1 0",
            "-1 1",
            "1 1 0 0 0 1",
            "1 0 0 0 0 1 9",
            "1 0 0 0 0 x",
            "1 0 0 0 0 1_0",
            "1 0 0 0 0 1.0",
            "1 0 0 0 0 \u0663",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(16)
        found = 0
        joined_differs = 0
        for _ in range(2500):
            size = rng.randint(1, 7)
            vertical, horizontal = random_board(rng, size, rng.choice([4, 12, 24]))
            expected = brute_joined(vertical, horizontal, size)
            single = brute_single(vertical, horizontal, size)
            found += len(expected)
            joined_differs += single != len(expected)
            self.assertEqual(count_squares(vertical, horizontal), len(expected))
            self.assertEqual(list_squares(vertical, horizontal), expected)
            self.assertEqual(count_squares_without_joining(vertical, horizontal), single)
            self.assertEqual(
                intersection_points(vertical, horizontal),
                brute_points(vertical, horizontal),
            )
        # The random boards must exercise both rules.
        self.assertGreater(found, 1000)
        self.assertGreater(joined_differs, 100)

    def test_inputs_are_not_changed(self):
        vertical = [(2, 2, 2, 0), (0, 0, 0, 2)]
        horizontal = [(2, 2, 0, 2), (0, 0, 2, 0)]
        count_squares(vertical, horizontal)
        self.assertEqual(vertical, [(2, 2, 2, 0), (0, 0, 0, 2)])
        self.assertEqual(horizontal, [(2, 2, 0, 2), (0, 0, 2, 0)])

    def test_full_grid_formula(self):
        n = 200
        lines = list(range(n))
        expected = sum((n - side) ** 2 for side in range(1, n))
        self.assertEqual(count_squares(*full_grid(lines, lines)), expected)


class PointProblemTests(unittest.TestCase):
    def test_detector_example(self):
        detector = SquareDetector()
        for point in [(0, 5), (4, 1), (0, 1)]:
            detector.add(point)
        self.assertEqual(detector.count((4, 5)), 1)
        self.assertEqual(detector.count((9, 3)), 0)
        detector.add((4, 1))
        self.assertEqual(detector.count((4, 5)), 2)

    def test_detector_ignores_zero_area(self):
        detector = SquareDetector()
        for _ in range(3):
            detector.add((1, 1))
        self.assertEqual(detector.count((1, 1)), 0)

    def test_detector_random(self):
        rng = random.Random(17)
        detector = SquareDetector()
        stored = []
        for _ in range(60):
            point = (rng.randrange(-3, 4), rng.randrange(-3, 4))
            detector.add(point)
            stored.append(point)
            x, y = rng.randrange(-3, 4), rng.randrange(-3, 4)
            expected = 0
            for a, b in stored:  # the corner opposite to the query
                if abs(a - x) == abs(b - y) != 0:
                    expected += stored.count((a, y)) * stored.count((x, b))
            self.assertEqual(detector.count((x, y)), expected)

    def test_rectangle_examples(self):
        square = [(1, 1), (1, 3), (3, 1), (3, 3)]
        self.assertEqual(min_area_rectangle(square + [(2, 2)]), 4)
        self.assertEqual(min_area_rectangle(square + [(4, 1), (4, 3)]), 2)
        self.assertEqual(min_area_rectangle(square[:3]), 0)
        self.assertEqual(min_area_rectangle([(0, 0)] * 4), 0)
        self.assertEqual(min_area_rectangle([]), 0)

    def test_rectangle_random(self):
        rng = random.Random(18)
        for _ in range(300):
            points = [
                (rng.randrange(7), rng.randrange(7)) for _ in range(rng.randint(0, 14))
            ]
            stored = set(points)
            areas = [
                abs((a - c) * (b - d))
                for (a, b), (c, d) in combinations(stored, 2)
                if a != c and b != d and (a, d) in stored and (c, b) in stored
            ]
            self.assertEqual(min_area_rectangle(points), min(areas, default=0))

    def test_bad_points(self):
        detector = SquareDetector()
        for point in [(1,), (1, 2, 3), (1.0, 2)]:
            with self.subTest(point=point):
                with self.assertRaises(ValueError):
                    detector.add(point)
                with self.assertRaises(ValueError):
                    detector.count(point)
                with self.assertRaises(ValueError):
                    min_area_rectangle([point])


if __name__ == "__main__":
    unittest.main()
