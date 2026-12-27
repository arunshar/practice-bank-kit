import random
import unittest
from collections import deque

from solution import (
    MAX_EXACT_CANDIES,
    CandyGame,
    autoplay,
    fewest_moves_to_finish,
    nearest_candy_route,
    parse_game,
    play_commands,
)

SMALL = ["R.C", ".#.", "C.."]
LINE = ["C...C.R..C"]
STEPS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


def random_drawing(rng, max_rows=3, max_cols=4, max_candies=4):
    rows, cols = rng.randint(1, max_rows), rng.randint(1, max_cols)
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    grid = [["."] * cols for _ in range(rows)]
    r, c = cells.pop()
    grid[r][c] = "R"
    for _ in range(min(len(cells), rng.randint(0, max_candies))):
        r, c = cells.pop()
        grid[r][c] = "C"
    for _ in range(min(len(cells), rng.randint(0, 4))):
        r, c = cells.pop()
        grid[r][c] = "#"
    return ["".join(row) for row in grid]


def slow_find(lines, char):
    return [(r, c) for r, row in enumerate(lines) for c, x in enumerate(row) if x == char]


def slow_step(lines, cell, direction):
    r, c = cell[0] + STEPS[direction][0], cell[1] + STEPS[direction][1]
    if r < 0 or c < 0 or r >= len(lines) or c >= len(lines[0]) or lines[r][c] == "#":
        return None
    return (r, c)


def slow_play(lines, commands):
    """Redraw the whole picture after every command."""
    score = moves = 0
    for direction in commands:
        if not slow_find(lines, "C"):
            break
        old = slow_find(lines, "R")[0]
        new = slow_step(lines, old, direction)
        if new is None:
            continue
        moves += 1
        score += lines[new[0]][new[1]] == "C"
        grid = [list(row) for row in lines]
        grid[old[0]][old[1]] = "."
        grid[new[0]][new[1]] = "R"
        lines = ["".join(row) for row in grid]
    return score, moves, list(lines)


def slow_nearest(lines):
    """List every simple path in U, D, L, R order and pick by the stated tie rule."""
    candies = set(slow_find(lines, "C"))
    found = []

    def walk(cell, seen, route):
        if cell in candies:
            found.append((len(route), cell, ["UDLR".index(x) for x in route], route))
            return
        for direction in "UDLR":
            new = slow_step(lines, cell, direction)
            if new is not None and new not in seen:
                walk(new, seen | {new}, route + direction)

    start = slow_find(lines, "R")[0]
    walk(start, {start}, "")
    return min(found)[3] if found else None


def slow_fewest(lines):
    """Search over every (cell, remaining candies) state."""
    start = (slow_find(lines, "R")[0], frozenset(slow_find(lines, "C")))
    seen = {start}
    queue = deque([(start, 0)])
    while queue:
        (cell, left), used = queue.popleft()
        if not left:
            return used
        for direction in "UDLR":
            new = slow_step(lines, cell, direction)
            if new is not None:
                state = (new, left - {new})
                if state not in seen:
                    seen.add(state)
                    queue.append((state, used + 1))
    return None


class BaseGame(unittest.TestCase):
    def test_example_1_full_game(self):
        self.assertEqual(play_commands(SMALL, "RRDDLL"), (2, 6, ["...", ".#.", "R.."]))

    def test_example_2_blocked_moves(self):
        self.assertEqual(play_commands(SMALL, "UDRU"), (0, 2, SMALL))

    def test_every_edge_blocks(self):
        for direction in "UDLR":
            game = CandyGame(2, 2, (0, 0) if direction in "UL" else (1, 1), [(0, 1)])
            self.assertFalse(game.move(direction))
            self.assertEqual(game.moves, 0)

    def test_move_result_and_state(self):
        game = parse_game(["RC", "C."])
        self.assertTrue(game.move("R"))
        self.assertEqual((game.robot, game.score, game.moves), ((0, 1), 1, 1))
        self.assertEqual(game.candies, {(1, 0)})
        self.assertFalse(game.is_over)

    def test_candy_is_eaten_once(self):
        self.assertEqual(play_commands(["RC.C"], "RLR"), (1, 3, [".R.C"]))

    def test_moves_after_the_end_change_nothing(self):
        self.assertEqual(play_commands(["RC."], "RRL"), (1, 1, [".R."]))
        game = parse_game(["RC."])
        self.assertTrue(game.move("R"))
        self.assertTrue(game.is_over)
        self.assertFalse(game.move("R"))

    def test_no_candy_is_over_at_once(self):
        game = parse_game(["R."])
        self.assertTrue(game.is_over)
        self.assertFalse(game.move("R"))
        self.assertEqual(game.render(), ["R."])

    def test_bad_direction(self):
        for direction in ["X", "u", "", "UD"]:
            with self.assertRaises(ValueError):
                parse_game(SMALL).move(direction)
        with self.assertRaises(ValueError):
            parse_game(["R"]).move("X")

    def test_bad_games(self):
        bad = [
            (0, 1, (0, 0), [], []),
            (1, 0, (0, 0), [], []),
            (2, 2, (-1, 0), [], []),
            (2, 2, (0, 2), [], []),
            (2, 2, (0, 0), [(0, -1)], []),
            (2, 2, (0, 0), [(2, 0)], []),
            (2, 2, (0, 0), [], [(1, -1)]),
            (2, 2, (0, 0), [(0, 0)], []),
            (2, 2, (0, 0), [], [(0, 0)]),
            (2, 2, (0, 0), [(1, 1)], [(1, 1)]),
            (2, 2, (0, 0), [(1, 1), (1, 1)], []),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                CandyGame(*args)

    def test_bad_drawings(self):
        for lines in [[], [""], ["R.", "."], ["R?"], ["C."], ["RR"]]:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                parse_game(lines)

    def test_drawing_round_trip(self):
        self.assertEqual(parse_game(SMALL).render(), SMALL)

    def test_random_against_redraw(self):
        rng = random.Random(36)
        for _ in range(500):
            lines = random_drawing(rng)
            commands = "".join(rng.choice("UDLR") for _ in range(rng.randint(0, 25)))
            self.assertEqual(play_commands(lines, commands), slow_play(lines, commands))


class Planning(unittest.TestCase):
    def test_example_3_nearest_and_autoplay(self):
        game = parse_game(SMALL)
        self.assertEqual(nearest_candy_route(game), "RR")
        self.assertEqual(game.render(), SMALL)
        self.assertEqual(autoplay(game), "RRDDLL")
        self.assertTrue(game.is_over)

    def test_example_4_nearest_first_is_not_best(self):
        self.assertEqual(len(autoplay(parse_game(LINE))), 15)
        self.assertEqual(fewest_moves_to_finish(parse_game(LINE)), 12)

    def test_example_5_unreachable(self):
        game = parse_game(["CR#C"])
        self.assertIsNone(fewest_moves_to_finish(game))
        self.assertEqual(autoplay(game), "L")
        self.assertFalse(game.is_over)
        self.assertIsNone(nearest_candy_route(game))

    def test_nothing_left(self):
        self.assertIsNone(nearest_candy_route(parse_game(["R."])))
        self.assertEqual(autoplay(parse_game(["R."])), "")
        self.assertEqual(fewest_moves_to_finish(parse_game(["R."])), 0)

    def test_tie_rules(self):
        self.assertEqual(nearest_candy_route(parse_game([".C.", "CRC", ".C."])), "U")
        self.assertEqual(nearest_candy_route(parse_game(["CRC"])), "L")
        # Both candies are two moves away. The one in the smaller row wins,
        # although the route to the other one starts with D.
        self.assertEqual(nearest_candy_route(parse_game(["#C", "R.", ".#", "C#"])), "RU")
        self.assertEqual(nearest_candy_route(parse_game(["R.", ".C"])), "DR")

    def test_candy_limit(self):
        ok = parse_game(["R" + "C" * MAX_EXACT_CANDIES])
        self.assertEqual(fewest_moves_to_finish(ok), MAX_EXACT_CANDIES)
        with self.assertRaises(ValueError):
            fewest_moves_to_finish(parse_game(["R" + "C" * (MAX_EXACT_CANDIES + 1)]))

    def test_long_corridor(self):
        self.assertEqual(nearest_candy_route(parse_game(["R" + "." * 5000 + "C"])), "R" * 5001)

    def test_equal_routes_on_an_open_board(self):
        # Every shortest route has four moves, so only the tie rule picks one.
        self.assertEqual(nearest_candy_route(parse_game(["R..", "...", "..C"])), "DDRR")
        self.assertEqual(nearest_candy_route(parse_game(["C..", "...", "..R"])), "UULL")
        self.assertEqual(nearest_candy_route(parse_game(["..C", "...", "R.."])), "UURR")

    def test_wall_forces_a_long_way_round(self):
        lines = ["R#C", ".#.", "..."]
        self.assertEqual(nearest_candy_route(parse_game(lines)), "DDRRUU")
        self.assertEqual(fewest_moves_to_finish(parse_game(lines)), 6)

    def test_limit_counts_only_the_candies_that_are_left(self):
        game = parse_game(["R" + "C" * (MAX_EXACT_CANDIES + 1)])
        game.move("R")
        self.assertEqual(fewest_moves_to_finish(game), MAX_EXACT_CANDIES)

    def test_random_against_slow_search(self):
        rng = random.Random(63)
        for _ in range(400):
            lines = random_drawing(rng)
            game = parse_game(lines)
            self.assertEqual(nearest_candy_route(game), slow_nearest(lines), lines)
            fewest = fewest_moves_to_finish(game)
            self.assertEqual(fewest, slow_fewest(lines), lines)
            self.assertEqual(game.render(), lines)
            made = autoplay(game)
            self.assertEqual(game.is_over, fewest is not None)
            if fewest is not None:
                self.assertGreaterEqual(len(made), fewest)
            self.assertEqual(play_commands(lines, made)[2], game.render())


if __name__ == "__main__":
    unittest.main()
