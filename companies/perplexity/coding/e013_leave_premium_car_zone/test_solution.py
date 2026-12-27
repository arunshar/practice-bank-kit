import math
import random
import unittest

from solution import (
    SearchLimitReached,
    any_outside_point,
    escape_geohashes,
    escape_path,
    shortest_escape_path,
    tighten_exit,
)

STRAIGHT = [(0, 1), (1, 0), (0, -1), (-1, 0)]
DIAGONAL = [(1, 1), (1, -1), (-1, -1), (-1, 1)]


def box(west, east, south, north):
    return lambda p: west <= p[0] <= east and south <= p[1] <= north


class Counter:
    """Wraps a zone check and records each call."""

    def __init__(self, zone):
        self.zone = zone
        self.calls = []

    def __call__(self, point):
        self.calls.append(point)
        return self.zone(point)


def everywhere(_point):
    return True


def nowhere(_point):
    return False


def random_cells(rng, size, density):
    """Return a random set of whole-degree cells that holds (0, 0)."""
    cells = {
        (x, y)
        for x in range(-size, size + 1)
        for y in range(-size, size + 1)
        if rng.random() < density
    }
    cells.add((0, 0))
    return cells


def brute_moves(cells, moves):
    """Grow whole layers as sets until a layer holds an outside cell."""
    layer, seen, depth = {(0, 0)}, {(0, 0)}, 0
    while all(cell in cells for cell in layer):
        layer = {(x + a, y + b) for x, y in layer for a, b in moves} - seen
        seen |= layer
        depth += 1
    return depth


def ground_meters(a, b):
    """Return the distance on a sphere, from the angle between two unit vectors."""
    def vector(point):
        lon, lat = map(math.radians, point)
        return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)

    return 2 * 6_371_008.8 * math.asin(min(1.0, math.dist(vector(a), vector(b)) / 2))


def brute_meters(cells, moves, allowed):
    """Relax every edge until nothing changes, then take the best exit."""
    best = {(0, 0): 0.0}
    changed = True
    while changed:
        changed = False
        for x, y in cells:
            if (x, y) not in best:
                continue
            for a, b in moves:
                there = (x + a, y + b)
                if not allowed((x, y), there):
                    continue
                length = best[(x, y)] + ground_meters((x, y), there)
                if length < best.get(there, math.inf) - 1e-7:
                    best[there] = length
                    changed = True
    return min((v for c, v in best.items() if c not in cells), default=None)


def length_m(path):
    return sum(ground_meters(a, b) for a, b in zip(path, path[1:]))


class EscapePathTest(unittest.TestCase):
    def check_path(self, path, start, zone, step, moves):
        self.assertEqual(path[0], start)
        self.assertTrue(all(zone(p) for p in path[:-1]))
        self.assertFalse(zone(path[-1]))
        for a, b in zip(path, path[1:]):
            d_lon = (b[0] - a[0] + 180) % 360 - 180
            move = (round(d_lon / step), round((b[1] - a[1]) / step))
            self.assertIn(move, moves)
            self.assertAlmostEqual(d_lon, move[0] * step, places=7)

    def test_example_start_outside(self):
        zone = Counter(nowhere)
        self.assertEqual(escape_path((5.0, 5.0), zone, 1.0), [(5.0, 5.0)])
        self.assertEqual(len(zone.calls), 1)

    def test_example_box(self):
        got = escape_path((0.0, 0.0), box(-3, 1, -3, 3), 1.0)
        self.assertEqual(got, [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)])

    def test_example_crosses_longitude_180(self):
        zone = lambda p: p[0] >= 178 and -5 <= p[1] <= 5
        self.assertEqual(escape_path((179.0, 0.0), zone, 1.0), [(179.0, 0.0), (-180.0, 0.0)])

    def test_example_irregular(self):
        cells = {(0, 0), (0, 1), (1, 1), (1, 0), (0, -1), (-1, 0), (-1, 1), (0, 2)}
        zone = lambda p: p in cells
        got = escape_path((0.0, 0.0), zone, 1.0)
        self.assertEqual(len(got), 3)
        self.check_path(got, (0.0, 0.0), zone, 1.0, STRAIGHT)

    def test_crosses_longitude_180_westward(self):
        zone = lambda p: p[0] < -178
        self.assertEqual(escape_path((-180.0, 0.0), zone, 1.0), [(-180.0, 0.0), (179.0, 0.0)])

    def test_start_at_longitude_180_is_returned_as_given(self):
        zone = lambda p: abs(p[0]) == 180
        self.assertEqual(escape_path((180.0, 0.0), zone, 1.0), [(180.0, 0.0), (-179.0, 0.0)])

    def test_tie_order(self):
        zone = lambda p: p == (0, 0)
        self.assertEqual(escape_path((0.0, 0.0), zone, 1.0)[-1], (0.0, 1.0))

    def test_edge_point_follows_the_check(self):
        closed = box(-2, 2, -9, 9)
        open_edge = lambda p: -2 < p[0] < 2 and -9 < p[1] < 9
        self.assertEqual(len(escape_path((0.0, 0.0), closed, 1.0)), 4)
        self.assertEqual(len(escape_path((0.0, 0.0), open_edge, 1.0)), 3)

    def test_diagonals(self):
        cells = {(0, 0), (0, 1), (1, 0), (0, -1), (-1, 0)}
        zone = lambda p: p in cells
        self.assertEqual(len(escape_path((0.0, 0.0), zone, 1.0)), 3)
        got = escape_path((0.0, 0.0), zone, 1.0, diagonals=True)
        self.assertEqual(got, [(0.0, 0.0), (1.0, 1.0)])

    def test_pole_is_reached_but_not_passed(self):
        zone = lambda p: p[1] > 87
        got = escape_path((0.0, 89.0), zone, 1.0)
        self.assertEqual(got[-1], (0.0, 87.0))
        only_pole_out = lambda p: p[1] < 90
        self.assertEqual(escape_path((0.0, 88.0), only_pole_out, 1.0)[-1], (0.0, 90.0))
        only_south_out = lambda p: p[1] > -90
        self.assertEqual(escape_path((0.0, -88.0), only_south_out, 1.0)[-1], (0.0, -90.0))

    def test_whole_globe_inside(self):
        zone = Counter(everywhere)
        # Four columns and the rows -90, 0 and 90 make 12 points.
        self.assertIsNone(escape_path((0.0, 0.0), zone, 90.0, max_checks=12))
        self.assertEqual(len(zone.calls), 12)
        self.assertTrue(all(-180 <= x < 180 and -90 <= y <= 90 for x, y in zone.calls))
        with self.assertRaises(SearchLimitReached):
            escape_path((0.0, 0.0), everywhere, 90.0, max_checks=11)

    def test_limit_is_exact(self):
        zone = Counter(box(-3, 3, -3, 3))
        want = escape_path((0.0, 0.0), zone, 1.0)
        used = len(zone.calls)
        self.assertEqual(escape_path((0.0, 0.0), zone, 1.0, max_checks=used), want)
        limited = Counter(zone.zone)
        with self.assertRaises(SearchLimitReached):
            escape_path((0.0, 0.0), limited, 1.0, max_checks=used - 1)
        self.assertEqual(len(limited.calls), used - 1)

    def test_no_point_is_checked_twice_and_calls_are_bounded(self):
        zone = Counter(box(-10, 10, -10, 10))
        path = escape_path((0.0, 0.0), zone, 1.0)
        d = len(path) - 1
        self.assertEqual(d, 11)
        self.assertEqual(len(zone.calls), len(set(zone.calls)))
        self.assertGreaterEqual(len(zone.calls), 2 * d * d - 2 * d + 1)
        self.assertLessEqual(len(zone.calls), 2 * d * d + 2 * d + 1)

    def test_small_step_gives_clean_numbers(self):
        got = escape_path((-93.2, 44.9), box(-93.2025, -93.1, 44.0, 45.9), 0.001)
        self.assertEqual(got, [(-93.2, 44.9), (-93.201, 44.9), (-93.202, 44.9), (-93.203, 44.9)])

    def test_long_corridor(self):
        # The only way out is a corridor of 3000 points along latitude 0.
        def zone(p):
            return p[1] != 0 or p[0] < 30
        got = shortest_escape_path((0.0, 0.0), zone, 0.01, diagonals=False,
                                   can_move=lambda a, b: b[1] == 0 and b[0] >= 0)
        self.assertEqual(len(got), 3001)

    def test_bad_input(self):
        bad_starts = [(181.0, 0.0), (-180.5, 0.0), (0.0, 90.1), (0.0, -91.0),
                      (math.nan, 0.0), (0.0, math.inf)]
        for call in (escape_path, any_outside_point, shortest_escape_path):
            for start in bad_starts:
                with self.subTest(call=call.__name__, start=start), self.assertRaises(ValueError):
                    call(start, nowhere, 1.0)
            for step in (0.0, -1.0, 7.0, 91.0, 120.0, 1e-7, math.nan, math.inf):
                with self.subTest(call=call.__name__, step=step), self.assertRaises(ValueError):
                    call((0.0, 0.0), nowhere, step)
            for limit in (0, -1, 1.5, True):
                with self.subTest(call=call.__name__, limit=limit), self.assertRaises(ValueError):
                    call((0.0, 0.0), nowhere, 1.0, max_checks=limit)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(400):
            cells = random_cells(rng, rng.randint(1, 5), rng.choice([0.6, 0.8, 0.95]))
            diagonals = rng.random() < 0.5
            moves = STRAIGHT + DIAGONAL if diagonals else STRAIGHT
            zone = lambda p: p in cells
            got = escape_path((0.0, 0.0), zone, 1.0, diagonals=diagonals)
            self.assertEqual(len(got) - 1, brute_moves(cells, moves))
            self.check_path(got, (0.0, 0.0), zone, 1.0, moves)


class AnyOutsidePointTest(unittest.TestCase):
    def test_start_outside(self):
        self.assertEqual(any_outside_point((5.0, 5.0), nowhere, 1.0), (5.0, 5.0))

    def test_uses_few_checks_on_a_large_zone(self):
        zone = Counter(box(-10, 10, -10, 10))
        got = any_outside_point((0.0, 0.0), zone, 0.001)
        self.assertFalse(zone.zone(got))
        # 10 degrees is 10,000 steps, and 2 ** 14 is the first jump past it.
        self.assertLessEqual(len(zone.calls), 1 + 4 * 15)

    def test_finds_a_hole_that_the_jumps_miss(self):
        zone = lambda p: p != (3.0, 5.0)
        self.assertEqual(any_outside_point((0.0, 0.0), zone, 1.0), (3.0, 5.0))

    def test_whole_globe_and_limit(self):
        self.assertIsNone(any_outside_point((0.0, 0.0), everywhere, 90.0, max_checks=12))
        with self.assertRaises(SearchLimitReached):
            any_outside_point((0.0, 0.0), everywhere, 90.0, max_checks=11)

    def test_zone_that_only_ends_far_south(self):
        zone = Counter(lambda p: p[1] > -20)
        got = any_outside_point((0.0, 85.0), zone, 1.0)
        self.assertFalse(zone.zone(got))
        self.assertLessEqual(len(zone.calls), 1 + 4 * 8)

    def test_random(self):
        rng = random.Random(14)
        for _ in range(200):
            cells = random_cells(rng, 5, 0.9)
            self.assertNotIn(any_outside_point((0.0, 0.0), lambda p: p in cells, 1.0), cells)


class ShortestEscapePathTest(unittest.TestCase):
    def test_distance_across_longitude_180(self):
        # Three moves east cross longitude 180, and every other exit takes more meters.
        zone = lambda p: (p[0] >= 171 or p[0] <= -179) and -5 <= p[1] <= 5
        got = shortest_escape_path((179.0, 0.0), zone, 1.0)
        self.assertEqual(got, [(179.0, 0.0), (-180.0, 0.0), (-179.0, 0.0), (-178.0, 0.0)])

    def test_prefers_two_short_moves_to_one_long_move(self):
        # At latitude 70 one degree of longitude is about a third of a degree north.
        zone = box(-9, 1, 70, 70)
        self.assertEqual(escape_path((0.0, 70.0), zone, 1.0)[-1], (0.0, 71.0))
        got = shortest_escape_path((0.0, 70.0), zone, 1.0)
        self.assertEqual(got, [(0.0, 70.0), (1.0, 70.0), (2.0, 70.0)])

    def test_start_outside(self):
        self.assertEqual(shortest_escape_path((1.0, 1.0), nowhere, 1.0), [(1.0, 1.0)])

    def test_blocked_moves(self):
        zone = box(-1, 1, -1, 1)
        no_way = shortest_escape_path((0.0, 0.0), zone, 1.0, can_move=lambda a, b: False)
        self.assertIsNone(no_way)
        west_only = shortest_escape_path(
            (0.0, 0.0), zone, 1.0, can_move=lambda a, b: b[0] < a[0] and a[1] == b[1])
        self.assertEqual(west_only[-1], (-2.0, 0.0))

    def test_limit(self):
        zone = Counter(box(-2, 2, -2, 2))
        want = shortest_escape_path((0.0, 0.0), zone, 1.0)
        used = len(zone.calls)
        self.assertEqual(used, len(set(zone.calls)))
        self.assertEqual(shortest_escape_path((0.0, 0.0), zone, 1.0, max_checks=used), want)
        with self.assertRaises(SearchLimitReached):
            shortest_escape_path((0.0, 0.0), zone, 1.0, max_checks=used - 1)

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(150):
            cells = random_cells(rng, 4, rng.choice([0.7, 0.9]))
            diagonals = rng.random() < 0.5
            moves = STRAIGHT + DIAGONAL if diagonals else STRAIGHT
            blocked = {
                ((x, y), (x + a, y + b))
                for x, y in cells for a, b in moves if rng.random() < 0.5
            }
            allowed = lambda a, b: (a, b) not in blocked
            got = shortest_escape_path(
                (0.0, 0.0), lambda p: p in cells, 1.0, diagonals=diagonals, can_move=allowed)
            want = brute_meters(cells, moves, allowed)
            if want is None:
                self.assertIsNone(got)
                continue
            self.assertAlmostEqual(length_m(got), want, places=3)
            self.assertTrue(all(p in cells for p in got[:-1]))
            self.assertNotIn(got[-1], cells)
            self.assertTrue(all(allowed(a, b) for a, b in zip(got, got[1:])))


class TightenExitTest(unittest.TestCase):
    def test_close_to_the_edge(self):
        zone = lambda p: p[0] <= 0.3
        got = tighten_exit((0.0, 0.0), (1.0, 0.0), zone, 1e-6)
        self.assertFalse(zone(got))
        self.assertLessEqual(got[0] - 0.3, 1e-6)
        self.assertEqual(got[1], 0.0)

    def test_across_longitude_180(self):
        zone = lambda p: p[0] > 0 or p[0] < -179.75
        got = tighten_exit((179.0, 0.0), (-179.0, 0.0), zone, 1e-6)
        self.assertFalse(zone(got))
        self.assertAlmostEqual(got[0], -179.75, places=5)

    def test_already_close_returns_the_outside_point(self):
        zone = Counter(lambda p: p[0] <= 0)
        self.assertEqual(tighten_exit((0.0, 0.0), (0.5, 0.0), zone, 0.5), (0.5, 0.0))
        self.assertEqual(len(zone.calls), 2)

    def test_half_turn_goes_west(self):
        got = tighten_exit((90.0, 0.0), (-90.0, 0.0), lambda p: p[0] > 10, 1e-6)
        self.assertAlmostEqual(got[0], 10.0, places=5)

    def test_bad_input(self):
        zone = lambda p: p[0] <= 0
        for args in [((1.0, 0.0), (2.0, 0.0), zone), ((-1.0, 0.0), (0.0, 0.0), zone),
                     ((0.0, 0.0), (1.0, 0.0), zone, 0.0), ((0.0, 0.0), (1.0, 95.0), zone),
                     ((0.0, 0.0), (1.0, 0.0), zone, math.nan)]:
            with self.subTest(args=args[:2]), self.assertRaises(ValueError):
                tighten_exit(*args)


def decode(code):
    """Return (column, row, columns, rows) of a geohash, written independently."""
    bits = "".join(format("0123456789bcdefghjkmnpqrstuvwxyz".index(c), "05b") for c in code)
    lon, lat = bits[0::2], bits[1::2]
    return int(lon, 2), int(lat, 2), 2 ** len(lon), 2 ** len(lat)


class GeohashTest(unittest.TestCase):
    def center(self, code):
        column, row, columns, rows = decode(code)
        return (column + 0.5) * 360 / columns - 180, (row + 0.5) * 180 / rows - 90

    def test_known_codes(self):
        for point, code in (
            ((-5.6, 42.6), "ezs42"),
            ((10.40744, 57.64911), "u4pruydqqvj"),
            ((-180.0, -90.0), "000"),
            ((180.0, 90.0), "zzz"),
        ):
            with self.subTest(code=code):
                self.assertEqual(escape_geohashes(point, nowhere, len(code)), [code])

    def test_path(self):
        zone = box(-93.4, -93.0, 44.8, 45.1)
        start = (-93.23, 44.97)
        for precision in (4, 5, 6):
            got = escape_geohashes(start, zone, precision)
            column, row, columns, rows = decode(got[0])
            self.assertEqual(column, int((start[0] + 180) * columns / 360))
            self.assertEqual(row, int((start[1] + 90) * rows / 180))
            self.assertFalse(zone(self.center(got[-1])))
            self.assertTrue(all(zone(self.center(code)) for code in got[1:-1]))
            for a, b in zip(got, got[1:]):
                xa, ya, columns, _ = decode(a)
                xb, yb, _, _ = decode(b)
                self.assertIn(((xb - xa) % columns, yb - ya),
                              [(0, 1), (1, 0), (0, -1), (columns - 1, 0)])

    def test_wraps_and_picks_the_near_side(self):
        # Precision 2 has 32 columns of 11.25 degrees, so the last center is 174.375.
        zone = lambda p: p[0] > 150
        got = escape_geohashes((179.0, 0.0), zone, 2)
        self.assertEqual(len(got), 2)
        self.assertEqual(decode(got[1])[0], 0)

    def test_start_judged_by_itself(self):
        start = (1.0, 1.0)
        self.assertEqual(escape_geohashes(start, lambda p: p != start, 3), ["s00"])
        got = escape_geohashes(start, lambda p: p == start, 3)
        self.assertEqual((got[0], len(got)), ("s00", 2))

    def test_whole_globe(self):
        self.assertIsNone(escape_geohashes((0.0, 0.0), everywhere, 1, max_checks=32))
        with self.assertRaises(SearchLimitReached):
            escape_geohashes((0.0, 0.0), everywhere, 1, max_checks=31)

    def test_bad_input(self):
        for precision in (0, -1, 13, 2.0, True):
            with self.subTest(precision=precision), self.assertRaises(ValueError):
                escape_geohashes((0.0, 0.0), nowhere, precision)
        with self.assertRaises(ValueError):
            escape_geohashes((0.0, 91.0), nowhere, 5)
        with self.assertRaises(ValueError):
            escape_geohashes((0.0, 0.0), nowhere, 5, max_checks=0)


class WholeGlobeTest(unittest.TestCase):
    """Small worlds near the poles and longitude 180, checked with plain sets."""

    def test_random_wrapped_grids(self):
        rng = random.Random(16)
        step, columns = 45.0, 8
        for _ in range(400):
            row0 = rng.randint(-2, 2)
            start = (rng.randrange(columns) * step - 180, row0 * step)
            world = [(x * step - 180, y * step) for x in range(columns) for y in range(-2, 3)]
            inside = {p for p in world if rng.random() < rng.choice([0.7, 0.9, 1.0])}
            inside.add(start)
            diagonals = rng.random() < 0.5
            moves = STRAIGHT + DIAGONAL if diagonals else STRAIGHT
            layer, seen, depth = {start}, {start}, 0
            while layer and layer <= inside:
                layer = {
                    ((x + a * step + 180) % 360 - 180, y + b * step)
                    for x, y in layer for a, b in moves if abs(y + b * step) <= 90
                } - seen
                seen |= layer
                depth += 1
            zone = Counter(lambda p: p in inside)
            got = escape_path(start, zone, step, diagonals=diagonals)
            self.assertLessEqual(set(zone.calls), set(world))
            self.assertEqual(len(zone.calls), len(set(zone.calls)))
            if not layer:
                self.assertIsNone(got)
                self.assertIsNone(any_outside_point(start, zone, step))
                continue
            self.assertEqual(len(got) - 1, depth)
            self.assertNotIn(got[-1], inside)
            self.assertNotIn(any_outside_point(start, zone, step), inside)

    def test_start_between_grid_lines_near_longitude_180(self):
        zone = lambda p: p[0] > 179 or p[0] < -179.96
        got = escape_path((179.95, 0.0), zone, 0.1)
        self.assertEqual(got, [(179.95, 0.0), (-179.95, 0.0)])

    def test_jumps_to_a_wall_at_an_exact_power_of_two(self):
        for wall, calls in ((8, 1 + 4 * 4), (9, 1 + 4 * 5)):
            zone = Counter(lambda p: p[1] > -wall)
            got = any_outside_point((0.0, 0.0), zone, 1.0)
            self.assertLessEqual(got[1], -wall)
            self.assertLessEqual(len(zone.calls), calls)


if __name__ == "__main__":
    unittest.main()
