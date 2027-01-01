import math
import random
import unittest
from fractions import Fraction as F

from solution import (
    check_from_text,
    is_visible,
    is_visible_from_pose,
    is_visible_in_depth_map,
    visible_points,
)

K = [[100, 0, 320], [0, 100, 240], [0, 0, 1]]
I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
ZERO = (0, 0, 0)
TURN_AROUND = [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]  # half a turn about the y axis

# (t, R, X, expected) for a 640 by 480 image and the matrix K above
CASES = [
    (ZERO, I, (0, 0, 5), True),      # the source example
    (ZERO, I, (0, 0, -5), False),    # behind, although u = 320 and v = 240
    (ZERO, I, (0, 0, 0), False),     # z = 0 is not in front
    (ZERO, I, (-16, 0, 5), True),    # u = 0
    (ZERO, I, (16, 0, 5), False),    # u = 640
    (ZERO, I, (0, -12, 5), True),    # v = 0
    (ZERO, I, (0, 12, 5), False),    # v = 480
    ((0, 0, 10), I, (0, 0, -5), True),
    (ZERO, TURN_AROUND, (0, 0, -5), True),
    (ZERO, TURN_AROUND, (0, 0, 5), False),
]


def multiply(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def transpose(A):
    return [[A[j][i] for j in range(3)] for i in range(3)]


def random_rotation(rng):
    """Return an exact rotation: a product of turns by a 3-4-5 angle or a right angle."""
    R = I
    for _ in range(rng.randint(0, 4)):
        c, s = rng.choice([(F(3, 5), F(4, 5)), (F(4, 5), F(-3, 5)), (F(0), F(1)), (F(-1), F(0))])
        i, j = rng.choice([(0, 1), (0, 2), (1, 2)])
        turn = [[F(a == b) for b in range(3)] for a in range(3)]
        turn[i][i] = turn[j][j] = c
        turn[i][j], turn[j][i] = -s, s
        R = multiply(turn, R)
    return R


def project(K, R, t, X):
    """Return camera z and the pixel (u, v), or None for the pixel when w is 0."""
    c = [sum(F(R[i][j]) * X[j] for j in range(3)) + t[i] for i in range(3)]
    p = [sum(F(K[i][j]) * c[j] for j in range(3)) for i in range(3)]
    return c[2], None if p[2] == 0 else (p[0] / p[2], p[1] / p[2])


def brute(width, height, K, R, t, X):
    z, pixel = project(K, R, t, X)
    return z > 0 and pixel is not None and 0 <= pixel[0] < width and 0 <= pixel[1] < height


def random_scene(rng):
    """Small numbers, so that points often land exactly on the image border."""
    width, height = rng.randint(1, 6), rng.randint(1, 6)
    if rng.random() < 0.7:
        K = [[rng.randint(1, 4), rng.randint(0, 1), rng.randint(0, 5)],
             [0, rng.randint(1, 4), rng.randint(0, 5)], [0, 0, 1]]
    else:  # any matrix, including one with w = 0 or w < 0
        K = [[rng.randint(-3, 3) for _ in range(3)] for _ in range(3)]
    t = [rng.randint(-3, 3) for _ in range(3)]
    return width, height, K, random_rotation(rng), t


def random_point(rng):
    return [rng.randint(-4, 4) for _ in range(3)]


def as_text(width, height, K, R, t, X):
    rows = [(width, height), *K, *R, t, X]
    return "\n".join(" ".join(str(x) for x in row) for row in rows)


class TestBase(unittest.TestCase):
    def test_source_example_as_text(self):
        text = "640 480\n100 0 320\n0 100 240\n0 0 1\n1 0 0\n0 1 0\n0 0 1\n0 0 0\n0 0 5\n"
        self.assertEqual(check_from_text(text), "True")

    def test_cases(self):
        for t, R, X, expected in CASES:
            with self.subTest(t=t, R=R, X=X):
                self.assertIs(is_visible(640, 480, K, R, t, X), expected)
                self.assertEqual(check_from_text(as_text(640, 480, K, R, t, X)), str(expected))

    def test_just_inside_and_outside(self):
        for x, expected in [("-16", True), ("-16.0001", False), ("15.9999", True), ("16", False)]:
            self.assertIs(is_visible(640, 480, K, I, ZERO, (F(x), 0, 5)), expected)
        for y, expected in [("-12", True), ("-12.0001", False), ("11.9999", True), ("12", False)]:
            self.assertIs(is_visible(640, 480, K, I, ZERO, (0, F(y), 5)), expected)
        for z, expected in [("0.0001", True), ("0", False), ("-0.0001", False)]:
            self.assertIs(is_visible(640, 480, K, I, ZERO, (0, 0, F(z))), expected)

    def test_decimals_on_the_border_are_exact(self):
        # The exact pixel is u = 0. Rounding in floats moves it below 0.
        text = "640 480\n100 0 320\n0 100 240\n0 0 1\n1 0 0\n0 1 0\n0 0 1\n0.1 0 0\n-4.9 0 1.5"
        self.assertEqual(check_from_text(text), "True")

    def test_distance_to_the_border_below_float_precision(self):
        # As floats, the two middle x values round to -16 and 16, so a float parser gets both wrong.
        tiny = "0000000000000000000001"
        for x, expected in [("-16", "True"), (f"-16.{tiny}", "False"),
                            ("15.9999999999999999999999", "True"), ("16", "False")]:
            with self.subTest(x=x):
                self.assertEqual(check_from_text(as_text(640, 480, K, I, ZERO, (x, 0, 5))), expected)

    def test_u_belongs_to_the_width_and_v_to_the_height(self):
        # The pixel (600, 240) is inside a 640 by 480 image, and (320, 600) is not.
        for X, wide, tall in [((14, 0, 5), True, False), ((0, 18, 5), False, True)]:
            self.assertIs(is_visible(640, 480, K, I, ZERO, X), wide)
            self.assertIs(is_visible(480, 640, K, I, ZERO, X), tall)
            self.assertEqual(visible_points(640, 480, K, I, ZERO, [X]), [wide])
            self.assertEqual(visible_points(480, 640, K, I, ZERO, [X]), [tall])

    def test_order_of_rotation_and_translation(self):
        # Xc = R X + t gives (0, 0, 1). R (X + t) would give z = -7.
        self.assertIs(is_visible(640, 480, K, TURN_AROUND, (0, 0, 4), (0, 0, 3)), True)

    def test_scaled_intrinsics_give_the_same_pixel(self):
        for factor in (2, -1, F(1, 3)):
            scaled = [[factor * x for x in row] for row in K]
            for t, R, X, expected in CASES:
                self.assertIs(is_visible(640, 480, scaled, R, t, X), expected)

    def test_w_zero_is_not_visible(self):
        self.assertIs(is_visible(640, 480, [[1, 0, 0], [0, 1, 0], [1, 0, 0]], I, ZERO, (0, 0, 5)),
                      False)

    def test_bad_shapes(self):
        for args in [(K[:2], I, ZERO, ZERO), (K, [[1, 0]] * 3, ZERO, ZERO),
                     (K, I, (0, 0), ZERO), (K, I, ZERO, (0, 0, 5, 1))]:
            with self.assertRaises(ValueError):
                is_visible(640, 480, *args)
        good = as_text(640, 480, K, I, ZERO, (0, 0, 5))
        for text in ("", good + "\n1 2 3", good.replace("640 480", "640"),
                     good.replace("640", "wide"), good.replace("640", "nan"),
                     good.replace("640", "1/0"), good.replace("640", "1/2"), good[:-2]):
            with self.assertRaises(ValueError):
                check_from_text(text)
        self.assertEqual(check_from_text("\n" + good + "\n\n"), "True")

    def test_random_against_definition(self):
        rng = random.Random(149)
        seen = {True: 0, False: 0}
        for _ in range(2000):
            scene, X = random_scene(rng), random_point(rng)
            expected = brute(*scene, X)
            seen[expected] += 1
            self.assertIs(is_visible(*scene, X), expected, (scene, X))
        self.assertGreater(seen[True], 100)


class TestManyPoints(unittest.TestCase):
    def test_cases(self):
        points = [X for t, R, X, _ in CASES if t == ZERO and R is I]
        answers = [e for t, R, _, e in CASES if t == ZERO and R is I]
        self.assertEqual(visible_points(640, 480, K, I, ZERO, points), answers)
        self.assertEqual(visible_points(640, 480, K, I, ZERO, []), [])
        with self.assertRaises(ValueError):
            visible_points(640, 480, K, I, ZERO, [(0, 0, 5), (0, 0)])

    def test_random(self):
        rng = random.Random(2)
        for _ in range(300):
            scene = random_scene(rng)
            points = [random_point(rng) for _ in range(10)]
            self.assertEqual(visible_points(*scene, points), [brute(*scene, X) for X in points])


class TestPose(unittest.TestCase):
    def test_camera_behind_the_origin(self):
        # The camera stands at z = -5 and looks along +z.
        self.assertIs(is_visible_from_pose(640, 480, K, I, (0, 0, -5), (0, 0, 0)), True)
        self.assertIs(is_visible_from_pose(640, 480, K, I, (0, 0, -5), (0, 0, -5)), False)
        self.assertIs(is_visible_from_pose(640, 480, K, TURN_AROUND, (0, 0, -5), (0, 0, 0)), False)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(1000):
            width, height, K_, R, t = random_scene(rng)
            X = random_point(rng)
            center = [-sum(R[k][i] * t[k] for k in range(3)) for i in range(3)]
            self.assertIs(is_visible_from_pose(width, height, K_, transpose(R), center, X),
                          brute(width, height, K_, R, t, X))


class TestDepthMap(unittest.TestCase):
    def test_wall_in_one_pixel(self):
        depth = [[math.inf, 3], [math.inf, math.inf]]
        camera = [[1, 0, 1], [0, 1, 1], [0, 0, 1]]  # the image center is (1, 1)
        for X, tolerance, expected in [
            ((0, -2, 4), 0, False),   # pixel column 1, row 0, behind the wall at 3
            ((0, -2, 4), 1, True),    # the tolerance just covers the gap
            ((0, F(-3, 2), 3), 0, True),  # on the wall itself
            ((-2, -2, 4), 0, True),   # column 0, no surface
            ((-2, 0, 4), 0, True),    # column 0, row 1, no surface
            ((0, 0, -4), 0, False),   # behind the camera
            ((9, 0, 4), 0, False),    # outside the image
        ]:
            with self.subTest(X=X, tolerance=tolerance):
                self.assertIs(is_visible_in_depth_map(depth, camera, I, ZERO, X, tolerance), expected)

    def test_float_quotient_that_rounds_up_to_the_border(self):
        # 3.9 < 3 * 1.3 holds in floats, but 3.9 / 1.3 gives exactly 3.0, which is no valid index.
        self.assertEqual(3.9 / 1.3, 3.0)
        for X in ((3.9, 0, 1.3), (0, 3.9, 1.3)):
            far = [[math.inf] * 3 for _ in range(3)]
            self.assertIs(is_visible_in_depth_map(far, I, I, ZERO, X), True)
            far[0][2] = far[2][0] = 1.0  # a surface in the last column and in the last row
            self.assertIs(is_visible_in_depth_map(far, I, I, ZERO, X), False)

    def test_bad_input(self):
        self.assertIs(is_visible_in_depth_map([], K, I, ZERO, (0, 0, 5)), False)
        for depth, tolerance in (([[1, 2], [3]], 0), ([[1]], -1)):
            with self.assertRaises(ValueError):
                is_visible_in_depth_map(depth, K, I, ZERO, (0, 0, 5), tolerance)

    def test_random(self):
        rng = random.Random(4)
        seen = {True: 0, False: 0}
        for _ in range(2000):
            width, height, K_, R, t = random_scene(rng)
            X = random_point(rng)
            depth = [[rng.choice([1, 2, 4, math.inf]) for _ in range(width)] for _ in range(height)]
            tolerance = rng.choice([0, 0, 1])
            expected = brute(width, height, K_, R, t, X)
            if expected:
                z, (u, v) = project(K_, R, t, X)
                expected = z <= depth[math.floor(v)][math.floor(u)] + tolerance
                seen[expected] += 1
            self.assertIs(is_visible_in_depth_map(depth, K_, R, t, X, tolerance), expected)
        self.assertGreater(min(seen.values()), 25)


if __name__ == "__main__":
    unittest.main()
