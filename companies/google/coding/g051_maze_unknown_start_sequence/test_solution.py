import itertools
import random
import unittest
from collections import deque

from solution import (
    BeliefMaze,
    greedy_escape_sequence,
    is_escapable,
    is_valid_sequence,
    parse_maze,
    shortest_escape_sequence,
    shortest_synchronizing_sequence,
    simulate,
    solve,
)

EXAMPLE = [
    "##########",
    "#..#..E..#",
    "#..#.....#",
    "#..##..#.#",
    "#......#.#",
    "##########",
]

DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


def brute_step(grid, cell, ch):
    r, c = cell
    dr, dc = DIRS[ch]
    nr, nc = r + dr, c + dc
    if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]) and grid[nr][nc] != "#":
        return (nr, nc)
    return cell


def brute_shortest_length(grid, max_len=7):
    """Try every command string in order of length. None if none up to max_len."""
    starts = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == "."]
    if not starts:
        return 0
    for length in range(1, max_len + 1):
        for seq in itertools.product("UDLR", repeat=length):
            if all(simulate(grid, s, "".join(seq)) for s in starts):
                return length
    return None


def frozenset_bfs_length(grid):
    """Independent belief BFS on frozensets, used as a reference."""
    start = frozenset(
        (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == "."
    )
    dist = {start: 0}
    q = deque([start])
    while q:
        s = q.popleft()
        if not s:
            return dist[s]
        for ch in "UDLR":
            nxt = set()
            for cell in s:
                n = brute_step(grid, cell, ch)
                if grid[n[0]][n[1]] != "E":
                    nxt.add(n)
            t = frozenset(nxt)
            if t not in dist:
                dist[t] = dist[s] + 1
                q.append(t)
    return None


def random_grid(rng, h, w, wall_p=0.3, exits=1):
    cells = [[("#" if rng.random() < wall_p else ".") for _ in range(w)] for _ in range(h)]
    open_cells = [(r, c) for r in range(h) for c in range(w)]
    for r, c in rng.sample(open_cells, min(exits, len(open_cells))):
        cells[r][c] = "E"
    return ["".join(row) for row in cells]


class TestExample(unittest.TestCase):
    def test_example_valid_and_shortest(self):
        seq = shortest_escape_sequence(EXAMPLE)
        self.assertIsNotNone(seq)
        self.assertTrue(is_valid_sequence(EXAMPLE, seq))
        self.assertEqual(len(seq), frozenset_bfs_length(EXAMPLE))
        self.assertEqual(len(seq), 13)

    def test_example_via_text(self):
        text = "6 10\n" + "\n".join(EXAMPLE) + "\n"
        out = solve(text)
        self.assertTrue(is_valid_sequence(EXAMPLE, out))
        self.assertEqual(len(out), 13)

    def test_greedy_valid_on_example(self):
        seq = greedy_escape_sequence(EXAMPLE)
        self.assertTrue(is_valid_sequence(EXAMPLE, seq))
        self.assertGreaterEqual(len(seq), 13)


class TestEdgeCases(unittest.TestCase):
    def test_only_exit(self):
        self.assertEqual(shortest_escape_sequence(["E"]), "")
        self.assertEqual(solve("1 1\nE"), "")

    def test_single_start_next_to_exit(self):
        self.assertEqual(shortest_escape_sequence([".E"]), "R")
        self.assertEqual(shortest_escape_sequence(["E."]), "L")
        self.assertEqual(shortest_escape_sequence(["E", "."]), "U")

    def test_unreachable_returns_minus_one(self):
        self.assertEqual(solve("1 3\n.#E"), "-1")
        self.assertFalse(is_escapable([".#E"]))

    def test_corridor_push(self):
        # Every start is in a line; pushing right repeatedly is optimal.
        self.assertEqual(shortest_escape_sequence(["....E"]), "RRRR")

    def test_parse_rejects_bad_size(self):
        with self.assertRaises(ValueError):
            parse_maze("2 3\n...\n..")

    def test_known_subset_variant(self):
        grid = ["....E"]
        self.assertEqual(shortest_escape_sequence(grid, starts=[(0, 3)]), "R")
        self.assertEqual(shortest_escape_sequence(grid, starts=[]), "")
        self.assertEqual(shortest_escape_sequence(grid, starts=[(0, 4)]), "")
        with self.assertRaises(ValueError):
            shortest_escape_sequence(["#.E"], starts=[(0, 0)])

    def test_multiple_exits(self):
        seq = shortest_escape_sequence(["E...E"])
        self.assertTrue(is_valid_sequence(["E...E"], seq))
        self.assertEqual(len(seq), frozenset_bfs_length(["E...E"]))

    def test_synchronizing_variant(self):
        self.assertEqual(shortest_synchronizing_sequence(["..."]), "LL")
        self.assertEqual(shortest_synchronizing_sequence(["#"]), "")
        self.assertIsNone(shortest_synchronizing_sequence([".#."]))
        seq = shortest_synchronizing_sequence(EXAMPLE)
        bm = BeliefMaze([row.replace("E", ".") for row in EXAMPLE])
        mask = bm.full_mask
        for ch in seq:
            mask = bm.apply(mask, "UDLR".index(ch))
        self.assertEqual(bin(mask).count("1"), 1)

    def test_large_open_grid_twenty_cells(self):
        # 4 by 5 open room with the exit in a corner: 19 starts plus E.
        grid = ["E....", ".....", ".....", "....."]
        seq = shortest_escape_sequence(grid)
        self.assertTrue(is_valid_sequence(grid, seq))
        self.assertEqual(len(seq), 7)  # 3 ups and 4 lefts in some order


class TestRandomized(unittest.TestCase):
    def test_against_exhaustive_search_tiny(self):
        rng = random.Random(51)
        checked = 0
        for _ in range(120):
            g = random_grid(rng, rng.randint(1, 3), rng.randint(1, 3))
            expected = brute_shortest_length(g, max_len=6)
            got = shortest_escape_sequence(g)
            if expected is None:
                # Either impossible, or longer than the brute force limit.
                if got is not None:
                    self.assertGreater(len(got), 6)
                    self.assertTrue(is_valid_sequence(g, got))
                continue
            self.assertIsNotNone(got, g)
            self.assertEqual(len(got), expected, g)
            self.assertTrue(is_valid_sequence(g, got))
            checked += 1
        self.assertGreater(checked, 50)

    def test_against_frozenset_bfs(self):
        rng = random.Random(2026)
        for _ in range(150):
            g = random_grid(rng, rng.randint(1, 5), rng.randint(1, 5), exits=rng.randint(1, 2))
            ref = frozenset_bfs_length(g)
            got = shortest_escape_sequence(g)
            self.assertEqual(ref is None, got is None, g)
            self.assertEqual(is_escapable(g), got is not None, g)
            if got is not None:
                self.assertEqual(len(got), ref, g)
                self.assertTrue(is_valid_sequence(g, got))
                greedy = greedy_escape_sequence(g)
                self.assertTrue(is_valid_sequence(g, greedy))
                self.assertGreaterEqual(len(greedy), len(got))
            else:
                self.assertIsNone(greedy_escape_sequence(g))


class TestAdversarial(unittest.TestCase):
    def test_documented_example_answer_is_valid(self):
        self.assertTrue(is_valid_sequence(EXAMPLE, "DDDRRRRUUURLL"))

    def test_no_exit_single_floor(self):
        self.assertEqual(solve("1 1\n."), "-1")

    def test_two_starts_need_wall_merge(self):
        # Starts at both ends of a corridor around a central exit.
        grid = [".E."]
        seq = shortest_escape_sequence(grid)
        self.assertEqual(len(seq), 2)
        self.assertTrue(is_valid_sequence(grid, seq))

    def test_twenty_cell_snake_matches_reference(self):
        grid = [
            "E....",
            "####.",
            ".....",
            ".####",
            ".....",
        ]
        got = shortest_escape_sequence(grid)
        self.assertTrue(is_valid_sequence(grid, got))
        self.assertEqual(len(got), frozenset_bfs_length(grid))


if __name__ == "__main__":
    unittest.main()
