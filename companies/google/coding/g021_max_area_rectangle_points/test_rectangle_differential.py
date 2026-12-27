"""Try every set of four distinct points in every cyclic order and keep those with four right angles."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211
RANDOM_CASES = 500
FLOAT_EXACT = 2 ** 53

# Lattice points on the circles x^2 + y^2 = 25 and x^2 + y^2 = 65. Many pairs of
# them share a midpoint and a length, so they make many rectangles at once.
CIRCLE_25 = [(5, 0), (-5, 0), (0, 5), (0, -5), (3, 4), (-3, -4), (4, 3), (-4, -3),
             (3, -4), (-3, 4), (4, -3), (-4, 3)]
CIRCLE_65 = sorted({(sx * a, sy * b) for a, b in ((1, 8), (8, 1), (4, 7), (7, 4))
                    for sx in (1, -1) for sy in (1, -1)})


def twice_area_in_order(quad):
    """Return twice the area when quad, read in this cyclic order, is a rectangle, else 0.

    A closed four-sided path whose every corner joins two nonzero, perpendicular
    edges is a rectangle, and its area is the product of two adjacent side lengths.
    """
    for i in range(4):
        cur = quad[i]
        before = quad[i - 1]
        after = quad[(i + 1) % 4]
        ux, uy = before[0] - cur[0], before[1] - cur[1]
        vx, vy = after[0] - cur[0], after[1] - cur[1]
        if (ux, uy) == (0, 0) or (vx, vy) == (0, 0):
            return 0
        if ux * vx + uy * vy != 0:
            return 0
    a, b, d = quad[0], quad[1], quad[3]
    return 2 * abs((b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]))


def oracle_rectangles(points):
    """Return (twice area, axis aligned) for every four-point subset that forms a rectangle."""
    pts = sorted(set(points))
    found = []
    for quad in itertools.combinations(pts, 4):
        for rest in itertools.permutations(quad[1:]):
            order = (quad[0],) + rest
            twice = twice_area_in_order(order)
            if twice:
                axis = all(order[i][0] == order[i - 1][0] or order[i][1] == order[i - 1][1]
                           for i in range(4))
                found.append((twice, axis))
                break
    return found


class RectangleDifferential(unittest.TestCase):
    def compare(self, solution, pts):
        """Compare every public function against the enumeration. Return the comparison count."""
        rects = oracle_rectangles(pts)
        best = max((t for t, _ in rects), default=0)
        low = min((t for t, _ in rects), default=0)
        axis_best = max((t // 2 for t, axis in rects if axis), default=0)
        float_ok = best // 2 <= FLOAT_EXACT
        checked = 0

        got = solution.max_area_rectangle_twice(list(pts))
        if type(got) is not int or got != best:
            self.fail(f"max_area_rectangle_twice got {got!r} want {best} seed {SEED} {pts!r}")
        checked += 1

        got = solution.count_rectangles(list(pts))
        if type(got) is not int or got != len(rects):
            self.fail(f"count_rectangles got {got!r} want {len(rects)} seed {SEED} {pts!r}")
        checked += 1

        got = solution.max_area_axis_aligned(list(pts))
        if type(got) is not int or got != axis_best:
            self.fail(f"max_area_axis_aligned got {got!r} want {axis_best} seed {SEED} {pts!r}")
        checked += 1

        if float_ok:
            got = solution.max_area_rectangle(list(pts))
            if not isinstance(got, float) or got != best / 2:
                self.fail(f"max_area_rectangle got {got!r} want {best / 2} seed {SEED} {pts!r}")
            checked += 1

            got = solution.min_area_rectangle(list(pts))
            if not isinstance(got, float) or got != low / 2:
                self.fail(f"min_area_rectangle got {got!r} want {low / 2} seed {SEED} {pts!r}")
            checked += 1

            got = solution.max_area_rectangle_cubic(list(pts))
            if got != best / 2:
                self.fail(f"max_area_rectangle_cubic got {got!r} want {best / 2} seed {SEED} {pts!r}")
            checked += 1

        res = solution.max_area_rectangle_corners(list(pts))
        if best == 0:
            if res is not None:
                self.fail(f"max_area_rectangle_corners got {res!r} want None seed {SEED} {pts!r}")
        else:
            if res is None or len(res) != 2:
                self.fail(f"max_area_rectangle_corners got {res!r} seed {SEED} {pts!r}")
            area, corners = res
            if float_ok and area != best / 2:
                self.fail(f"corners area got {area!r} want {best / 2} seed {SEED} {pts!r}")
            corners = [tuple(c) for c in corners]
            if (len(corners) != 4 or len(set(corners)) != 4
                    or not set(corners) <= set(pts)
                    or twice_area_in_order(corners) != best):
                self.fail(f"corners {corners!r} are not a largest rectangle seed {SEED} {pts!r}")
        checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        big = 10 ** 9
        wide = 2 ** 53 + 1
        samples = [
            [],
            [(0, 0)],
            [(3, -2), (3, -2)],
            [(0, 0), (1, 1)],
            [(0, 0), (1, 0), (0, 1)],
            [(0, 0), (0, 0), (0, 0), (0, 0)],
            [(0, 0), (0, 0), (1, 0), (1, 1), (0, 1), (1, 1)],
            [(i, 0) for i in range(6)],
            [(i, i) for i in range(-3, 4)],
            [(1, 2), (2, 1), (1, 0), (0, 1)],
            [(0, 1), (2, 1), (1, 1), (1, 0), (2, 0)],
            [(0, 3), (1, 2), (3, 1), (1, 3), (2, 1)],
            [(0, 0), (2, 0), (2, 2), (0, 2), (1, -1), (3, 1), (-1, 1), (1, 3)],
            [(0, 0), (2, 1), (1, 3), (-1, 2)],
            [(0, 0), (2, 1), (1, 3), (-1, 2), (5, 5)],
            [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)],
            [(0, 0), (2, 1), (4, 0), (2, -1)],
            [(-3, -3), (-1, -3), (-1, -5), (-3, -5), (-7, -2)],
            [(0, 0), (3, 0), (3, 1), (0, 1), (10, 10), (11, 10), (11, 13), (10, 13)],
            [(x, y) for x in range(3) for y in range(3)],
            list(CIRCLE_25),
            [(x + 7, y - 4) for x, y in CIRCLE_25[:9]],
            CIRCLE_65[:10],
            [(-big, -big), (big, -big), (big, big), (-big, big)],
            [(0, 0), (wide, 0), (0, 1), (wide, 1)],
            [(big + 1, big + 2), (big + 2, big + 1), (big + 1, big), (big, big + 1)],
            [(-big, 0), (0, -big), (big, 0), (0, big), (0, 0)],
        ]
        for pts in samples:
            checked += self.compare(solution, pts)

        random_cases = 0
        while random_cases < RANDOM_CASES:
            kind = rng.randrange(4)
            if kind == 0:
                span = rng.choice([1, 2, 3])
                pts = [(rng.randint(-span, span), rng.randint(-span, span))
                       for _ in range(rng.randint(0, 10))]
            elif kind == 1:
                a, b = rng.randint(-3, 3), rng.randint(-3, 3)
                if (a, b) == (0, 0):
                    a = 1
                k = rng.choice([1, 2, -1])
                px, py = rng.randint(-3, 3), rng.randint(-3, 3)
                vx, vy = -b * k, a * k
                pts = [(px, py), (px + a, py + b), (px + a + vx, py + b + vy), (px + vx, py + vy)]
                for _ in range(rng.randint(0, 5)):
                    pts.append((rng.randint(-5, 5), rng.randint(-5, 5)))
                if rng.random() < 0.3:
                    pts.append(rng.choice(pts))
            elif kind == 2:
                circle = rng.choice([CIRCLE_25, CIRCLE_65])
                pts = rng.sample(circle, rng.randint(3, 10))
                if rng.random() < 0.3:
                    pts.append((0, 0))
            else:
                x_values = rng.sample(range(-4, 5), rng.randint(1, 4))
                y_values = rng.sample(range(-4, 5), rng.randint(1, 4))
                grid = [(x, y) for x in x_values for y in y_values]
                pts = rng.sample(grid, min(len(grid), rng.randint(0, 10)))
            shift = rng.choice([0, 0, 0, 7, -big, big * 1000])
            if shift:
                dx, dy = shift, rng.choice([shift, -shift, 3])
                pts = [(x + dx, y + dy) for x, y in pts]
            rng.shuffle(pts)
            checked += self.compare(solution, pts)
            random_cases += 1

        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
