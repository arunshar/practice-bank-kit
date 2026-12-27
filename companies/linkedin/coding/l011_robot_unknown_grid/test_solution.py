"""Tests for l011. The mock robots below hide the grid and refuse illegal jumps."""
import random
import unittest

from solution import (shortest_path, shortest_path_guided, shortest_path_no_jump,
                      shortest_path_turning)

STEP = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
CLOCKWISE = "URDL"
SOURCE_GRID = ["S.#",
               "#.T",
               "..."]


class World:
    """The hidden truth. `thin` holds pairs of open cells with a wall between them."""

    def __init__(self, rows, origin=(0, 0), thin=()):
        self.open = set()
        self.start = self.target = None
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                cell = (r + origin[0], c + origin[1])
                if ch != "#":
                    self.open.add(cell)
                if ch == "S":
                    self.start = cell
                if ch == "T":
                    self.target = cell
        self.thin = {frozenset(pair) for pair in thin}

    def step(self, cell, direction):
        """The cell one step away, or None at a wall or at the border."""
        dr, dc = STEP[direction]
        nxt = (cell[0] + dr, cell[1] + dc)
        if nxt in self.open and frozenset((cell, nxt)) not in self.thin:
            return nxt
        return None


class WalkingRobot:
    """can_move and move only. It also counts calls, so an endless loop fails fast."""

    def __init__(self, world):
        self._world = world
        self._cell = world.start
        self.explored = {world.start}
        self.probes = 0
        self.calls = 0

    def _tick(self):
        self.calls += 1
        if self.calls > 200 + 40 * len(self._world.open):
            raise AssertionError("too many robot calls")

    def can_move(self, direction):
        self._tick()
        self.probes += 1
        return self._world.step(self._cell, direction) is not None

    def move(self, direction):
        self._tick()
        nxt = self._world.step(self._cell, direction)
        if nxt is None:
            return False
        self._cell = nxt
        self.explored.add(nxt)
        return True


class JumpingRobot(WalkingRobot):
    def move_to(self, r, c):
        self._tick()
        if (r, c) not in self.explored:
            raise AssertionError(f"jump to unexplored cell {(r, c)}")
        self._cell = (r, c)


class TurningMock:
    """Has a heading and exposes no absolute direction."""

    def __init__(self, world, heading):
        self._body = JumpingRobot(world)
        self._heading = CLOCKWISE.index(heading)

    def turn_left(self):
        self._body._tick()
        self._heading = (self._heading + 3) % 4

    def turn_right(self):
        self._body._tick()
        self._heading = (self._heading + 1) % 4

    def wall_ahead(self):
        return not self._body.can_move(CLOCKWISE[self._heading])

    def move_forward(self):
        return self._body.move(CLOCKWISE[self._heading])

    def move_to(self, r, c):
        self._body.move_to(r, c)


def brute_distance(world):
    """Relax every open cell until nothing changes. Returns None when unreachable."""
    dist = {world.start: 0}
    changed = True
    while changed:
        changed = False
        for cell in world.open:
            if cell not in dist:
                continue
            for direction in STEP:
                nxt = world.step(cell, direction)
                if nxt is not None and dist[cell] + 1 < dist.get(nxt, 10 ** 9):
                    dist[nxt] = dist[cell] + 1
                    changed = True
    return dist.get(world.target)


def solve_all(world):
    """Run every version on a fresh robot and yield (name, path)."""
    s, t = world.start, world.target
    yield "base", shortest_path(JumpingRobot(world), s, t)
    yield "guided", shortest_path_guided(JumpingRobot(world), s, t)
    yield "no_jump", shortest_path_no_jump(WalkingRobot(world), s, t)
    for heading in CLOCKWISE:
        yield "turning " + heading, shortest_path_turning(TurningMock(world, heading), s, heading, t)


class Base(unittest.TestCase):
    def check(self, world, length):
        """length is the shortest length, or None when the target is unreachable."""
        for name, path in solve_all(world):
            with self.subTest(version=name):
                self.assertIsInstance(path, list)
                if length is None:
                    self.assertEqual(path, [])
                    continue
                cell = world.start
                for direction in path:
                    cell = world.step(cell, direction)
                    self.assertIsNotNone(cell, "the path hits a wall")
                self.assertEqual(cell, world.target)
                self.assertEqual(len(path), length)


class ExampleTests(Base):
    def test_source_example(self):
        world = World(SOURCE_GRID)
        for name, path in solve_all(world):
            with self.subTest(version=name):
                self.assertEqual(path, ["R", "D", "R"])  # the only path of length 3

    def test_unreachable(self):
        self.check(World(["S#.", "##T"]), None)

    def test_dead_end_and_branch(self):
        self.check(World(["S...#",
                          ".##.#",
                          ".#..#",
                          ".#.##",
                          "...T."]), 7)

    def test_must_first_move_away(self):
        self.check(World([".....",
                          ".###.",
                          ".S#T.",
                          ".###.",
                          "....."]), 10)


class EdgeTests(Base):
    def test_start_is_target(self):
        world = World(["S."])
        world.target = world.start
        self.check(world, 0)

    def test_single_neighbor_each_direction(self):
        for rows, move in ((["ST"], "R"), (["TS"], "L"), (["S", "T"], "D"), (["T", "S"], "U")):
            for name, path in solve_all(World(rows)):
                with self.subTest(move=move, version=name):
                    self.assertEqual(path, [move])

    def test_start_fully_enclosed(self):
        self.check(World(["###", "#S#", "##T"]), None)

    def test_negative_coordinates(self):
        world = World(SOURCE_GRID, origin=(-1, -2))
        self.assertEqual(world.start, (-1, -2))
        self.check(world, 3)

    def test_thin_wall_between_open_cells(self):
        # S and T touch, but a thin wall separates them. T is open from below only.
        self.check(World(["ST", ".."], thin=[((0, 0), (0, 1))]), 3)
        self.check(World(["ST"], thin=[((0, 0), (0, 1))]), None)

    def test_bad_cells(self):
        world = World(SOURCE_GRID)
        for bad in (None, (0,), (0, 1, 2), (0, "1"), (0.0, 1), (True, 0), [0, 0]):
            with self.subTest(bad=bad):
                for solve in (shortest_path, shortest_path_guided):
                    with self.assertRaises(ValueError):
                        solve(JumpingRobot(world), bad, (1, 2))
                    with self.assertRaises(ValueError):
                        solve(JumpingRobot(world), (0, 0), bad)
                with self.assertRaises(ValueError):
                    shortest_path_no_jump(WalkingRobot(world), (0, 0), bad)
                with self.assertRaises(ValueError):
                    shortest_path_turning(TurningMock(world, "U"), (0, 0), "U", bad)

    def test_bad_heading(self):
        world = World(SOURCE_GRID)
        for bad in ("N", "u", "", "UR", None, 0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                shortest_path_turning(TurningMock(world, "U"), (0, 0), bad, (1, 2))


class SizeTests(Base):
    def test_long_corridor(self):
        # A snake with more than 5000 open cells and one path.
        rows = []
        for r in range(101):
            if r % 2 == 0:
                rows.append("." * 100)
            else:
                rows.append("#" * 99 + "." if r % 4 == 1 else "." + "#" * 99)
        rows[0] = "S" + rows[0][1:]
        rows[100] = rows[100][:-1] + "T"
        self.check(World(rows), 100 * 1 + 51 * 99)

    def test_ten_thousand_cells_and_probe_count(self):
        rows = ["." * 100 for _ in range(100)]
        rows[0] = "S" + rows[0][1:]
        rows[99] = rows[99][:-1] + "T"
        world = World(rows)
        self.check(world, 198)
        robot = JumpingRobot(world)
        shortest_path(robot, world.start, world.target)
        self.assertLessEqual(robot.probes, 4 * 10_000)

    def test_guided_visits_fewer_cells(self):
        # An open field with the target 15 columns to the right of the center.
        rows = ["." * 41 for _ in range(41)]
        rows[20] = "." * 20 + "S" + "." * 14 + "T" + "." * 5
        world = World(rows)
        robot = JumpingRobot(world)
        path = shortest_path_guided(robot, world.start, world.target)
        self.assertEqual(path, ["R"] * 15)
        self.assertLess(len(robot.explored), 100)


class RobotContractTests(Base):
    def test_no_jump_walks_each_tree_edge_twice(self):
        for rows in (["S..", ".#.", "..T"], ["S.....T"], [".S.", "###", ".T."]):
            world = World(rows)
            robot = WalkingRobot(world)
            shortest_path_no_jump(robot, world.start, world.target)
            cells = len(robot.explored)
            self.assertEqual(robot.calls - robot.probes, 2 * (cells - 1))
            self.assertLessEqual(robot.probes, 4 * cells)

    def test_probe_bound_when_the_target_is_walled_off(self):
        rows = ["." * 30 for _ in range(30)]
        rows[15] = "." * 15 + "S" + "." * 14
        rows[28] = "." * 28 + "##"
        rows[29] = "." * 28 + "#T"
        world = World(rows)
        for solve in (shortest_path, shortest_path_guided):
            robot = JumpingRobot(world)
            self.assertEqual(solve(robot, world.start, world.target), [])
            self.assertEqual(robot.explored, world.open - {world.target})
            self.assertLessEqual(robot.probes, 4 * len(robot.explored))

    def test_passage_that_closes_raises(self):
        class Closing(JumpingRobot):
            def move(self, direction):
                self._tick()
                return False

        world = World(["S..T"])
        for solve in (shortest_path, shortest_path_guided, shortest_path_no_jump):
            with self.assertRaises(RuntimeError):
                solve(Closing(world), world.start, world.target)


class RandomTests(Base):
    def test_against_brute_force(self):
        rng = random.Random(11)
        unreachable = 0
        for _ in range(500):
            height, width = rng.randint(1, 8), rng.randint(2, 8)
            density = rng.choice((0.1, 0.25, 0.4))
            rows = [["#" if rng.random() < density else "." for _ in range(width)]
                    for _ in range(height)]
            cells = [(r, c) for r in range(height) for c in range(width)]
            (sr, sc), (tr, tc) = rng.sample(cells, 2)
            rows[sr][sc], rows[tr][tc] = "S", "T"
            thin = []
            if rng.random() < 0.5:
                thin = [((r, c), (r, c + 1)) for r, c in cells if rng.random() < 0.2]
                thin += [((r, c), (r + 1, c)) for r, c in cells if rng.random() < 0.2]
            origin = (rng.randint(-5, 5), rng.randint(-5, 5))
            thin = [tuple((r + origin[0], c + origin[1]) for r, c in pair) for pair in thin]
            world = World(rows, origin, thin)
            best = brute_distance(world)
            unreachable += best is None
            self.check(world, best)
        self.assertGreater(unreachable, 30)
        self.assertLess(unreachable, 400)


if __name__ == "__main__":
    unittest.main()
