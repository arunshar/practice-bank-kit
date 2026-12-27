import random
import unittest
from itertools import product

from solution import (
    final_cell,
    is_universal_sequence,
    shortest_universal_sequence,
    universal_sequence_for_large_maze,
)

MOVES = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

# (maze, shortest length, shortest length when the robot stops at the exit)
EXAMPLES = [
    ([".E."], 3, 2),
    ([".#.", "...", "#E#"], 5, 5),
    (["...", "...", "..E"], 4, 4),
    (["...", ".E.", "..."], 6, 5),
    (["...", ".#.", ".E."], 7, 6),
]


def walk(maze, cell, commands, stop=False):
    """Independent simulation on coordinates."""
    r, c = cell
    for name in commands:
        if stop and maze[r][c] == "E":
            break
        dr, dc = MOVES[name]
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(maze) and 0 <= nc < len(maze[0]) and maze[nr][nc] != "#":
            r, c = nr, nc
    return r, c


def find(maze, char):
    return [(r, c) for r, row in enumerate(maze) for c, x in enumerate(row) if x == char]


def works(maze, commands, starts=None, stop=False):
    goal = find(maze, "E")[0]
    starts = find(maze, ".") if starts is None else starts
    return all(walk(maze, s, commands, stop) == goal for s in starts)


def brute_length(maze, limit, starts=None, stop=False):
    """Try every string, shortest first. Return None when none has length <= limit."""
    for length in range(limit + 1):
        for word in product("UDLR", repeat=length):
            if works(maze, word, starts, stop):
                return length
    return None


def random_maze(rng, rows, cols, size):
    """Grow one connected region of open cells and put the exit in it."""
    cells = [(rng.randrange(rows), rng.randrange(cols))]
    while len(cells) < size:
        r, c = rng.choice(cells)
        dr, dc = rng.choice(list(MOVES.values()))
        cell = (r + dr, c + dc)
        if 0 <= cell[0] < rows and 0 <= cell[1] < cols and cell not in cells:
            cells.append(cell)
    goal = rng.choice(cells)
    return ["".join("E" if (r, c) == goal else "." if (r, c) in cells else "#"
                    for c in range(cols)) for r in range(rows)]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for maze, length, stop_length in EXAMPLES:
            with self.subTest(maze=maze):
                word = shortest_universal_sequence(maze)
                self.assertEqual(len(word), length)
                self.assertTrue(works(maze, word))
                word = shortest_universal_sequence(maze, stop_at_exit=True)
                self.assertEqual(len(word), stop_length)
                self.assertTrue(works(maze, word, stop=True))
                self.assertTrue(works(maze, universal_sequence_for_large_maze(maze)))

    def test_two_known_starts(self):
        maze = [".#.", "...", "#E#"]
        starts = [(0, 0), (0, 2)]
        word = shortest_universal_sequence(maze, starts)
        self.assertEqual(len(word), 5)
        self.assertTrue(works(maze, word, starts))
        self.assertTrue(is_universal_sequence(maze, "DLDRD", starts))

    def test_start_on_exit_can_need_a_longer_sequence(self):
        maze = ["##.#", "..E.", "..##"]
        self.assertEqual(len(shortest_universal_sequence(maze)), 5)
        everything = find(maze, ".") + find(maze, "E")
        word = shortest_universal_sequence(maze, everything)
        self.assertEqual(len(word), 6)
        self.assertTrue(works(maze, word, everything))


class EdgeTests(unittest.TestCase):
    def test_no_move_needed(self):
        for solve in (shortest_universal_sequence, universal_sequence_for_large_maze):
            self.assertEqual(solve(["E"]), "")
            self.assertEqual(solve(["#E#"]), "")
            self.assertEqual(solve([".E."], []), "")
            self.assertEqual(solve([".E."], [(0, 1)]), "")

    def test_single_neighbor(self):
        self.assertEqual(shortest_universal_sequence([".E"]), "R")
        self.assertEqual(shortest_universal_sequence(["E", "."]), "U")

    def test_one_known_start_is_a_plain_shortest_path(self):
        maze = ["..#", "#..", "E.#"]
        self.assertEqual(shortest_universal_sequence(maze, [(0, 0)]), "RDDL")
        self.assertEqual(universal_sequence_for_large_maze(maze, [(0, 0)]), "RDDL")

    def test_duplicate_starts_count_once(self):
        self.assertEqual(shortest_universal_sequence([".E."], [(0, 0), (0, 0)]), "R")
        self.assertEqual(universal_sequence_for_large_maze([".E."], [(0, 0), (0, 0)]), "R")

    def test_long_corridor(self):
        self.assertEqual(shortest_universal_sequence(["." * 30 + "E"]), "R" * 30)
        maze = ["." * 1500 + "E"]
        self.assertEqual(shortest_universal_sequence(maze, [(0, 0)]), "R" * 1500)
        self.assertTrue(works(maze, universal_sequence_for_large_maze(maze),
                              [(0, 0), (0, 700), (0, 1499)]))

    def test_final_cell(self):
        self.assertEqual(final_cell([".E."], (0, 2), "LLR"), (0, 1))
        self.assertEqual(final_cell([".E."], (0, 2), "LL"), (0, 0))
        self.assertEqual(final_cell([".E."], (0, 2), "LL", stop_at_exit=True), (0, 1))
        self.assertEqual(final_cell([".E."], (0, 0), "LUD"), (0, 0))
        self.assertEqual(final_cell([".#", "E."], (0, 0), "R"), (0, 0))
        self.assertEqual(final_cell([".E."], (0, 0), ""), (0, 0))

    def test_checker_judges_the_last_cell_only(self):
        # Every robot visits the exit, but not all of them end there.
        self.assertFalse(is_universal_sequence([".E."], "LR"))
        self.assertTrue(is_universal_sequence([".E."], "LR", stop_at_exit=True))
        self.assertTrue(is_universal_sequence([".E."], "LLR"))
        self.assertFalse(is_universal_sequence([".E."], ""))
        self.assertTrue(is_universal_sequence(["E"], ""))


class AdversarialTests(unittest.TestCase):
    def test_printed_answers(self):
        words = ["LLR", "DLDRD", "DDRR", "UUDLLR", "UULLDDR"]
        for (maze, length, _), word in zip(EXAMPLES, words):
            self.assertEqual(len(word), length)
            self.assertTrue(works(maze, word))
            self.assertTrue(is_universal_sequence(maze, word))
        self.assertTrue(is_universal_sequence([".E."], "RRL"))

    def test_starts_can_be_a_one_time_iterator(self):
        cells = [(0, 0), (0, 2)]
        for solve in (shortest_universal_sequence, universal_sequence_for_large_maze):
            self.assertTrue(works([".E."], solve([".E."], iter(cells)), cells))
        self.assertFalse(is_universal_sequence([".E."], "R", iter(cells)))

    def test_stop_rule_with_the_exit_among_the_starts(self):
        # Without the stop rule, the robot on E must leave it and come back.
        cells = [(0, 0), (0, 1)]
        self.assertEqual(shortest_universal_sequence([".E"], cells), "R")
        self.assertEqual(len(shortest_universal_sequence([".E."], cells)), 2)
        self.assertEqual(shortest_universal_sequence([".E."], cells, True), "R")

    def test_long_winding_maze_does_not_recurse(self):
        rows = []
        for r in range(41):
            if r % 2 == 0:
                rows.append("." * 60)
            else:
                rows.append("#" * 59 + "." if r % 4 == 1 else "." + "#" * 59)
        rows[-1] = "." * 59 + "E"
        word = shortest_universal_sequence(rows, [(0, 0)])
        self.assertEqual(len(word), 21 * 59 + 40)
        self.assertEqual(walk(rows, (0, 0), word), (40, 59))


class ValidationTests(unittest.TestCase):
    def test_bad_mazes(self):
        bad = [[], [""], [".E", "."], [".."], ["E.E"], [".e"], [".E "], [".#E"],
               [".#", "#E"]]
        for maze in bad:
            for solve in (shortest_universal_sequence, universal_sequence_for_large_maze):
                with self.subTest(maze=maze, solve=solve.__name__):
                    with self.assertRaises(ValueError):
                        solve(maze)

    def test_bad_starts(self):
        for start in [(-1, 0), (0, -1), (0, 3), (1, 0), (0, 2)]:
            with self.subTest(start=start):
                with self.assertRaises(ValueError):
                    shortest_universal_sequence([".E#"], [start])
                with self.assertRaises(ValueError):
                    universal_sequence_for_large_maze([".E#"], [start])
                with self.assertRaises(ValueError):
                    final_cell([".E#"], start, "R")

    def test_bad_commands(self):
        for commands in ("X", "r", "R L"):
            with self.assertRaises(ValueError):
                final_cell([".E"], (0, 0), commands)
            with self.assertRaises(ValueError):
                is_universal_sequence(["E"], commands)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(31)
        solved = 0
        for _ in range(150):
            rows, cols = rng.choice([(1, 4), (2, 2), (2, 3), (3, 3)])
            maze = random_maze(rng, rows, cols, rng.randint(1, min(6, rows * cols)))
            stop = rng.random() < 0.5
            starts = None
            if rng.random() < 0.5:
                cells = find(maze, ".") + find(maze, "E")
                starts = rng.sample(cells, rng.randint(1, len(cells)))
            word = shortest_universal_sequence(maze, starts, stop)
            self.assertTrue(works(maze, word, starts, stop), (maze, word))
            self.assertTrue(is_universal_sequence(maze, word, starts, stop))
            expected = brute_length(maze, 5, starts, stop)
            if expected is None:
                self.assertGreater(len(word), 5, (maze, starts, stop))
            else:
                solved += 1
                self.assertEqual(len(word), expected, (maze, starts, stop))
        self.assertGreater(solved, 75)

    def test_large_maze_method_on_small_mazes(self):
        rng = random.Random(32)
        for _ in range(200):
            maze = random_maze(rng, 4, 4, rng.randint(2, 12))
            word = universal_sequence_for_large_maze(maze)
            self.assertTrue(works(maze, word), (maze, word))
            shortest = len(shortest_universal_sequence(maze))
            stopping = len(shortest_universal_sequence(maze, stop_at_exit=True))
            self.assertLessEqual(stopping, shortest)
            self.assertLessEqual(shortest, len(word))
            n = len(find(maze, ".")) + 1
            self.assertLessEqual(len(word), n ** 3)

    def test_large_mazes(self):
        rng = random.Random(33)
        for _ in range(3):
            maze = random_maze(rng, 16, 16, 150)
            self.assertTrue(works(maze, universal_sequence_for_large_maze(maze)))

    def test_simulation_matches(self):
        rng = random.Random(34)
        for _ in range(200):
            maze = random_maze(rng, 4, 5, rng.randint(2, 14))
            start = rng.choice(find(maze, "."))
            commands = "".join(rng.choice("UDLR") for _ in range(12))
            for stop in (False, True):
                self.assertEqual(final_cell(maze, start, commands, stop),
                                 walk(maze, start, commands, stop))


if __name__ == "__main__":
    unittest.main()
