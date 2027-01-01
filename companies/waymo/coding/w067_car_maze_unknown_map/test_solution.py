"""Tests for w067. They import only public names from the solution module."""

import random
import unittest

from solution import VisitLimitReached, drive_to_goal, find_path, find_path_within, find_shortest_path

STEP = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


class HiddenMaze:
    """Implements the maze interface and rejects questions that the rules forbid."""

    def __init__(self, links, start, goals):
        self.links, self.start, self.goals = links, start, set(goals)
        self.revealed = {start}
        self.visited = []  # positions whose neighbors were asked

    def current_position(self):
        return self.start

    def is_goal(self, position):
        assert position in self.revealed, f"{position} was not revealed yet"
        return position in self.goals

    def neighbors(self, position):
        assert position in self.revealed, f"{position} was not revealed yet"
        assert position not in self.visited[-50:], f"{position} was visited twice"
        self.visited.append(position)
        found = list(self.links(position))
        self.revealed.update(found)
        return found


class HiddenCar(HiddenMaze):
    """The same maze with a real car. It answers only about the cell of the car."""

    def __init__(self, links, start, goals):
        super().__init__(links, start, goals)
        self.cell, self.moves = start, 0

    def current_position(self):
        return self.cell

    def is_goal(self, position):
        assert position == self.cell, "the car is not there"
        return position in self.goals

    def neighbors(self, position):
        assert position == self.cell, "the car is not there"
        return super().neighbors(position)

    def move(self, direction):
        dr, dc = STEP[direction]
        target = self.cell[0] + dr, self.cell[1] + dc
        assert target in self.links(self.cell), "the car hit a wall"
        self.cell = target
        self.moves += 1


def grid(*rows):
    """Turn a picture into (links, start, goals). Only # is a wall."""
    cells = {(r, c): x for r, row in enumerate(rows) for c, x in enumerate(row) if x != "#"}

    def links(cell):
        return [n for dr, dc in STEP.values() if (n := (cell[0] + dr, cell[1] + dc)) in cells]

    start = next(cell for cell, x in cells.items() if x in "SB")  # B is start and goal at once
    return links, start, [cell for cell, x in cells.items() if x in "GB"]


def distances(links, start):
    """Steps to every reachable position, by growing a set until it stops changing."""
    known, steps, layer = {start: 0}, 0, {start}
    while layer:
        steps += 1
        layer = {n for cell in layer for n in links(cell)} - known.keys()
        known.update(dict.fromkeys(layer, steps))
    return known


UNIQUE = ("S.#", "#.#", "G..")
LOOP = ("S...G", ".#.##", "...#.")
CLOSED = ("S.#.", "..#G")


class SearchTests(unittest.TestCase):
    functions = (find_path, find_shortest_path, lambda maze: find_path_within(maze, 10**9))

    def check(self, world):
        """Run every function on a fresh maze and compare it with the true distances."""
        links, start, goals = world
        steps = distances(links, start)
        reachable = [steps[g] for g in goals if g in steps]
        for index, function in enumerate(self.functions):
            maze = HiddenMaze(*world)
            path = function(maze)
            self.assertEqual(len(maze.visited), len(set(maze.visited)))
            if not reachable:
                self.assertIsNone(path)
                self.assertEqual(set(maze.visited), set(steps))
                continue
            self.assertEqual(path[0], start)
            self.assertIn(path[-1], goals)
            self.assertEqual(len(path), len(set(path)))
            for a, b in zip(path, path[1:]):
                self.assertIn(b, links(a))
            if index > 0:
                self.assertEqual(len(path) - 1, min(reachable))

    def test_example_1(self):
        for function in self.functions:
            maze = HiddenMaze(*grid(*UNIQUE))
            self.assertEqual(function(maze), [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)])

    def test_example_2_and_3(self):
        for rows in (CLOSED, ("S.", "..")):
            for function in self.functions:
                self.assertIsNone(function(HiddenMaze(*grid(*rows))))

    def test_example_4(self):
        world = grid(*LOOP)
        self.check(world)
        self.assertEqual(find_shortest_path(HiddenMaze(*world)), [(0, c) for c in range(5)])

    def test_start_is_goal(self):
        for function in self.functions:
            self.assertEqual(function(HiddenMaze(*grid("B."))), [(0, 0)])

    def test_one_way_links_and_text_positions(self):
        roads = {"depot": ["a", "b"], "a": ["depot", "c"], "b": ["a"], "c": ["b", "gate"], "gate": []}
        self.check((roads.__getitem__, "depot", ["gate"]))
        self.assertEqual(find_path(HiddenMaze(roads.__getitem__, "depot", ["gate"]))[-2:], ["c", "gate"])
        self.check((roads.__getitem__, "gate", ["depot"]))
        odd = {"s": ["s", "x", "x"], "x": ["s"]}  # a self link and a repeated neighbor
        self.check((odd.__getitem__, "s", ["nowhere"]))

    def test_random(self):
        rng = random.Random(67)
        for _ in range(400):
            size = rng.randrange(1, 9)
            links = {v: rng.sample(range(size), rng.randrange(min(size, 3) + 1)) for v in range(size)}
            self.check((links.__getitem__, 0, rng.sample(range(size), rng.randrange(min(size, 2) + 1))))

    def test_long_corridor(self):
        world = grid("S" + "." * 20000 + "G")
        for function in (find_path, find_shortest_path):
            self.assertEqual(len(function(HiddenMaze(*world))), 20002)


class LimitTests(unittest.TestCase):
    def test_limit_boundaries(self):
        world = grid("S..G")  # the goal is the fourth position on every search order
        self.assertEqual(len(find_path_within(HiddenMaze(*world), 4)), 4)
        with self.assertRaises(VisitLimitReached):
            find_path_within(HiddenMaze(*world), 3)
        world = grid("S..")
        self.assertIsNone(find_path_within(HiddenMaze(*world), 3))
        maze = HiddenMaze(*world)
        with self.assertRaises(VisitLimitReached):
            find_path_within(maze, 2)
        self.assertEqual(len(maze.visited), 2)

    def test_endless_map(self):
        def links(cell):
            return [(cell[0] + dr, cell[1] + dc) for dr, dc in STEP.values()]

        for goal in ((5, 0), (-5, 0), (0, 5), (0, -5), (2, -3)):
            path = find_path_within(HiddenMaze(links, (0, 0), [goal]), 100)
            self.assertEqual(len(path), 6)
        with self.assertRaises(VisitLimitReached):
            find_path_within(HiddenMaze(links, (0, 0), []), 500)

    def test_bad_limit(self):
        for limit in (0, -1, 2.0, True, "5", None):
            with self.assertRaises(ValueError):
                find_path_within(HiddenMaze(*grid("SG")), limit)


class DriveTests(unittest.TestCase):
    def check(self, world):
        links, start, goals = world
        steps = distances(links, start)
        car = HiddenCar(*world)
        path = drive_to_goal(car)
        if not any(g in steps for g in goals):
            self.assertIsNone(path)
            self.assertEqual(car.cell, start)
            self.assertEqual(car.moves, 2 * (len(steps) - 1))
            return
        self.assertEqual((path[0], path[-1]), (start, car.cell))
        self.assertIn(car.cell, goals)
        self.assertEqual(len(path), len(set(path)))
        for a, b in zip(path, path[1:]):
            self.assertIn(b, links(a))
        self.assertGreaterEqual(car.moves, len(path) - 1)
        self.assertLessEqual(car.moves, 2 * (len(steps) - 1))

    def test_examples(self):
        for rows in (UNIQUE, LOOP, CLOSED, ("S.", ".."), ("B.",), ("S",)):
            with self.subTest(rows=rows):
                self.check(grid(*rows))
        self.assertEqual(
            drive_to_goal(HiddenCar(*grid(*UNIQUE))), [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)]
        )

    def test_random(self):
        rng = random.Random(1)
        for _ in range(400):
            height, width = rng.randrange(1, 7), rng.randrange(1, 7)
            cells = [(r, c) for r in range(height) for c in range(width)]
            rows = [[rng.choice("...#") for _ in range(width)] for _ in range(height)]
            for letter in "GS":  # the start is written last, so it always exists
                r, c = rng.choice(cells)
                rows[r][c] = letter
            self.check(grid(*("".join(row) for row in rows)))

    def test_long_corridor(self):
        self.check(grid("S" + "." * 5000 + "G"))
        self.check(grid("S" + "." * 5000))

    def test_car_that_slips(self):
        class Slipping(HiddenCar):
            def move(self, direction):
                self.moves += 1  # the wheels turn, but the car stays

        with self.assertRaises(RuntimeError):
            drive_to_goal(Slipping(*grid("S.G")))


class AdversarialTests(unittest.TestCase):
    def test_every_position_sees_every_other(self):
        # A late change of a parent would lead through many positions here.
        size = 60
        maze = HiddenMaze(lambda v: [u for u in range(size) if u != v], 0, [size - 1])
        self.assertEqual(find_shortest_path(maze), [0, size - 1])
        maze = HiddenMaze(lambda v: [u for u in range(size) if u != v], 0, [])
        self.assertIsNone(find_path(maze))
        self.assertEqual(len(maze.visited), size)

    def test_neighbors_that_are_read_late(self):
        class LazyCar(HiddenCar):
            """Gives the neighbors one by one, and only while the car is still there."""

            def neighbors(self, position):
                for neighbor in super().neighbors(position):
                    assert self.cell == position, "the car has left this cell"
                    yield neighbor

        for rows in (("G.S..", "#.#.#", "..#.."), LOOP, CLOSED, ("S.", "..")):
            links, start, goals = grid(*rows)
            car = LazyCar(links, start, goals)
            path = drive_to_goal(car)
            if any(goal in distances(links, start) for goal in goals):
                self.assertEqual((path[0], path[-1]), (start, car.cell))
                self.assertEqual(len(path), len(set(path)))
            else:
                self.assertIsNone(path)
                self.assertEqual(car.cell, start)


if __name__ == "__main__":
    unittest.main()
