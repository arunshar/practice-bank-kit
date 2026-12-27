import itertools
import random
import time
import unittest

from solution import is_reachable, min_move_path, min_moves, min_moves_low_memory

SOLVED = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 0]]
ONE_AWAY = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 0, 15]]
SIX_AWAY = [[0, 1, 2, 3], [5, 6, 7, 4], [9, 10, 11, 8], [13, 14, 15, 12]]
SWAPPED = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 15, 14, 0]]


def default_goal(rows, cols):
    return tuple(range(1, rows * cols)) + (0,)


def to_board(state, cols):
    return [list(state[i:i + cols]) for i in range(0, len(state), cols)]


def slides(state, rows, cols):
    """Yield (tile, next state) for every legal move."""
    blank = state.index(0)
    row, col = divmod(blank, cols)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r, c = row + dr, col + dc
        if 0 <= r < rows and 0 <= c < cols:
            cell = r * cols + c
            cells = list(state)
            cells[blank], cells[cell] = cells[cell], 0
            yield state[cell], tuple(cells)


def brute_distances(goal, rows, cols, max_depth=None):
    """Level by level distances from goal. Moves are reversible."""
    dist = {goal: 0}
    level = [goal]
    depth = 0
    while level and (max_depth is None or depth < max_depth):
        depth += 1
        following = []
        for state in level:
            for _, other in slides(state, rows, cols):
                if other not in dist:
                    dist[other] = depth
                    following.append(other)
        level = following
    return dist


def scramble(state, rows, cols, steps, rng):
    for _ in range(steps):
        state = rng.choice([other for _, other in slides(state, rows, cols)])
    return state


class FifteenPuzzleTest(unittest.TestCase):
    def check_path(self, board, goal_state, expected):
        """Replay the returned tiles and confirm the end state and the length."""
        rows, cols = len(board), len(board[0])
        path = min_move_path(board, to_board(goal_state, cols))
        self.assertIsNotNone(path)
        state = tuple(v for row in board for v in row)
        for tile in path:
            options = dict(slides(state, rows, cols))
            self.assertIn(tile, options)
            state = options[tile]
        self.assertEqual(state, goal_state)
        self.assertEqual(len(path), expected)

    def check_all(self, board, expected):
        self.assertEqual(min_moves(board), expected)
        self.assertEqual(min_moves_low_memory(board), expected)
        self.assertEqual(is_reachable(board), expected != -1)

    def test_examples(self):
        self.check_all(SOLVED, 0)
        self.check_all(ONE_AWAY, 1)
        self.check_all(SIX_AWAY, 6)
        self.check_all(SWAPPED, -1)

    def test_example_paths(self):
        self.assertEqual(min_move_path(SOLVED), [])
        self.assertEqual(min_move_path(ONE_AWAY), [15])
        self.assertEqual(min_move_path(SIX_AWAY), [1, 2, 3, 4, 8, 12])
        self.assertIsNone(min_move_path(SWAPPED))

    def test_unreachable_4x4_is_fast(self):
        rng = random.Random(5)
        begin = time.perf_counter()
        for _ in range(200):
            cells = list(range(16))
            rng.shuffle(cells)
            board = to_board(cells, 4)
            if is_reachable(board):
                # Swapping two tiles, and not the blank, flips the answer.
                a, b = [i for i, v in enumerate(cells) if v][:2]
                cells[a], cells[b] = cells[b], cells[a]
                board = to_board(cells, 4)
            self.check_all(board, -1)
        self.assertLess(time.perf_counter() - begin, 2.0)

    def test_every_4x4_board_near_the_goal(self):
        dist = brute_distances(default_goal(4, 4), 4, 4, max_depth=9)
        for state, expected in dist.items():
            self.check_all(to_board(state, 4), expected)

    def test_random_4x4_boards_at_known_distance(self):
        rng = random.Random(57)
        goal = default_goal(4, 4)
        dist = brute_distances(goal, 4, 4, max_depth=14)
        for state in rng.sample(sorted(dist), 150):
            board = to_board(state, 4)
            self.check_all(board, dist[state])
            self.check_path(board, goal, dist[state])

    def test_longer_4x4_scrambles(self):
        rng = random.Random(15)
        goal = default_goal(4, 4)
        for steps in (20, 25, 30, 35, 40):
            board = to_board(scramble(goal, 4, 4, steps, rng), 4)
            answer = min_moves(board)
            self.assertLessEqual(answer, steps)
            self.assertEqual(answer % 2, steps % 2)
            self.assertEqual(min_moves_low_memory(board), answer)
            self.check_path(board, goal, answer)

    def test_every_small_board(self):
        for rows, cols in ((1, 1), (1, 2), (1, 4), (4, 1), (2, 2), (2, 3), (3, 2)):
            dist = brute_distances(default_goal(rows, cols), rows, cols)
            for state in itertools.permutations(range(rows * cols)):
                with self.subTest(rows=rows, cols=cols, state=state):
                    self.check_all(to_board(state, cols), dist.get(state, -1))

    def test_3x3_against_full_table(self):
        rng = random.Random(8)
        goal = default_goal(3, 3)
        dist = brute_distances(goal, 3, 3)
        self.assertEqual(len(dist), 181440)
        for _ in range(60):
            cells = list(range(9))
            rng.shuffle(cells)
            board = to_board(cells, 3)
            expected = dist.get(tuple(cells), -1)
            self.assertEqual(min_moves(board), expected)
            self.assertEqual(is_reachable(board), expected != -1)
        self.assertEqual(max(dist.values()), 31)
        hardest = max(dist, key=dist.get)
        self.check_path(to_board(hardest, 3), goal, 31)

    def test_custom_goal(self):
        rng = random.Random(99)
        for rows, cols in ((2, 3), (3, 2), (2, 2), (1, 4)):
            for _ in range(4):
                cells = list(range(rows * cols))
                rng.shuffle(cells)
                goal = tuple(cells)
                dist = brute_distances(goal, rows, cols)
                states = list(itertools.permutations(range(rows * cols)))
                for state in rng.sample(states, min(24, len(states))):
                    board, target = to_board(state, cols), to_board(goal, cols)
                    expected = dist.get(state, -1)
                    self.assertEqual(min_moves(board, target), expected)
                    self.assertEqual(min_moves_low_memory(board, target), expected)
                    self.assertEqual(is_reachable(board, target), expected != -1)

    def test_blank_first_goal_on_4x4(self):
        blank_first = to_board(tuple(range(16)), 4)
        moved = [[1, 0, 2, 3]] + blank_first[1:]
        self.assertEqual(min_moves(moved, blank_first), 1)
        self.assertEqual(min_move_path(moved, blank_first), [1])
        # The two usual goals lie in different halves of the 4x4 boards.
        self.assertFalse(is_reachable(SOLVED, blank_first))

    def test_long_single_row_does_not_hit_a_depth_limit(self):
        size = 1200
        board = [[0] + list(range(1, size))]
        self.assertEqual(min_moves(board), size - 1)
        self.assertEqual(min_moves_low_memory(board), size - 1)

    def test_random_4x4_goal(self):
        """Search outward from a shuffled goal and compare both searches."""
        rng = random.Random(1515)
        for _ in range(3):
            cells = list(range(16))
            rng.shuffle(cells)
            goal = tuple(cells)
            dist = brute_distances(goal, 4, 4, max_depth=11)
            for state in rng.sample(sorted(dist), 40):
                board, target = to_board(state, 4), to_board(goal, 4)
                self.assertEqual(min_moves(board, target), dist[state])
                self.assertEqual(min_moves_low_memory(board, target), dist[state])
                self.check_path(board, goal, dist[state])
                # Trading two tiles always lands in the unreachable half.
                a, b = rng.sample([i for i, v in enumerate(state) if v], 2)
                other = list(state)
                other[a], other[b] = other[b], other[a]
                self.assertEqual(min_moves(to_board(other, 4), target), -1)

    def test_input_is_not_changed(self):
        board = [row[:] for row in SIX_AWAY]
        min_moves(board)
        min_moves_low_memory(board)
        self.assertEqual(board, SIX_AWAY)

    def test_bad_input(self):
        bad = [
            [],
            [[]],
            [[1, 2], [0]],
            [[1, 2], [3, 3]],
            [[1, 2], [3, 4]],
            [[1, 2], [-1, 0]],
            [[1, 2], [3, None]],
            [[True, 2], [3, 0]],
            [["1", 2], [3, 0]],
            None,
            7,
            [1, 2, 3, 0],
            [[1, 2], None],
            ["12", "30"],
        ]
        for board in bad:
            for call in (min_moves, min_move_path, min_moves_low_memory, is_reachable):
                with self.subTest(board=board, call=call.__name__):
                    with self.assertRaises(ValueError):
                        call(board)
        with self.assertRaises(ValueError):
            min_moves([[1, 2, 3], [4, 5, 0]], [[1, 2], [3, 4], [5, 0]])
        with self.assertRaises(ValueError):
            min_moves([[1, 2], [3, 0]], [[1, 2], [3, 3]])


if __name__ == "__main__":
    unittest.main()
