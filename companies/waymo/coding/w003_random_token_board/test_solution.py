import itertools
import random
import unittest

from solution import (
    attempt_success_rate,
    is_valid_board,
    random_board,
    random_board_free_sizes,
    random_board_with_quotas,
    try_build_board,
)


def freeze(board):
    return tuple(tuple(row) for row in board)


def brute_connected(board, token):
    """Merge touching cells of one token until nothing changes, then count groups."""
    groups = [
        {(r, c)}
        for r, row in enumerate(board)
        for c, value in enumerate(row)
        if value == token
    ]
    merged = True
    while merged:
        merged = False
        for a, b in itertools.combinations(groups, 2):
            if any(abs(r - x) + abs(c - y) == 1 for r, c in a for x, y in b):
                a |= b
                groups.remove(b)
                merged = True
                break
    return len(groups) == 1


def brute_valid(board, quotas):
    flat = [value for row in board for value in row]
    return all(
        flat.count(t) == q and brute_connected(board, t)
        for t, q in enumerate(quotas, start=1)
    ) and len(flat) == sum(quotas)


def all_arrangements(rows, cols, quotas):
    """Yield every board with the right token counts, connected or not."""
    left = list(quotas)
    flat = []

    def fill():
        if len(flat) == rows * cols:
            yield tuple(tuple(flat[r * cols : (r + 1) * cols]) for r in range(rows))
            return
        for i in range(len(left)):
            if left[i]:
                left[i] -= 1
                flat.append(i + 1)
                yield from fill()
                flat.pop()
                left[i] += 1

    yield from fill()


class ValidatorTests(unittest.TestCase):
    def test_question_examples(self):
        quarters = [[1, 1, 2, 2], [1, 1, 2, 2], [3, 3, 4, 4], [3, 3, 4, 4]]
        winding = [[1, 1, 1, 1], [2, 2, 2, 3], [2, 4, 3, 3], [4, 4, 4, 3]]
        split = [[1, 1, 2, 2], [1, 3, 2, 2], [3, 1, 4, 4], [3, 3, 4, 4]]
        uneven = [[1, 1, 1, 2], [1, 1, 2, 2], [3, 3, 4, 4], [3, 3, 4, 4]]
        self.assertTrue(is_valid_board(quarters, [4, 4, 4, 4]))
        self.assertTrue(is_valid_board(winding, [4, 4, 4, 4]))
        self.assertFalse(is_valid_board(split, [4, 4, 4, 4]))
        self.assertFalse(is_valid_board(uneven, [4, 4, 4, 4]))
        self.assertTrue(is_valid_board(uneven, [5, 3, 4, 4]))

    def test_corner_contact_does_not_connect(self):
        self.assertFalse(is_valid_board([[1, 2], [2, 1]], [2, 2]))
        self.assertTrue(is_valid_board([[1, 2], [1, 2]], [2, 2]))

    def test_row_end_does_not_touch_next_row_start(self):
        self.assertFalse(is_valid_board([[2, 2, 1], [1, 2, 2]], [2, 4]))

    def test_bad_boards_are_false(self):
        self.assertFalse(is_valid_board([], [1]))
        self.assertFalse(is_valid_board([[]], [1]))
        self.assertFalse(is_valid_board([[1, 1], [1]], [3]))
        for label in (0, -1, 3, None):
            self.assertFalse(is_valid_board([[1, 2, label]], [1, 2]))

    def test_bad_quotas_raise(self):
        for quotas in ([], [0, 4], [-1, 5], [1.5, 2.5]):
            with self.assertRaises(ValueError):
                is_valid_board([[1, 1], [1, 1]], quotas)

    def test_matches_brute_force_on_every_arrangement(self):
        for rows, cols, quotas in ((2, 4, [2, 2, 2, 2]), (3, 3, [5, 3, 1])):
            for board in all_arrangements(rows, cols, quotas):
                self.assertEqual(
                    is_valid_board(board, quotas), brute_valid(board, quotas), board
                )


class EqualBoardTests(unittest.TestCase):
    def check(self, rows, cols, **options):
        board = random_board(rows, cols, **options)
        self.assertEqual((len(board), {len(row) for row in board}), (rows, {cols}))
        self.assertTrue(is_valid_board(board, [rows * cols // 4] * 4))
        return board

    def test_many_shapes_against_brute_checker(self):
        rng = random.Random(3)
        shapes = [(r, c) for r in range(1, 9) for c in range(1, 9) if r * c % 4 == 0]
        for rows, cols in shapes:
            for max_attempts in (0, 1, 50):
                board = self.check(rows, cols, rng=rng, max_attempts=max_attempts)
                self.assertTrue(brute_valid(board, [rows * cols // 4] * 4))

    def test_long_narrow_boards(self):
        rng = random.Random(4)
        for rows, cols in ((1, 400), (400, 1), (2, 150), (150, 2), (3, 100)):
            self.check(rows, cols, rng=rng)

    def test_single_row_is_four_blocks_in_any_order(self):
        rng = random.Random(5)
        for max_attempts in (0, 50):
            orders = set()
            for _ in range(200):
                row = self.check(1, 8, rng=rng, max_attempts=max_attempts)[0]
                orders.add(tuple(token for token, _ in itertools.groupby(row)))
            self.assertEqual(orders, set(itertools.permutations((1, 2, 3, 4))))

    def test_medium_board(self):
        self.check(30, 30, rng=random.Random(6))

    def test_runs_differ_without_a_seed(self):
        self.assertGreater(len({freeze(random_board(4, 4)) for _ in range(20)}), 1)

    def test_zero_attempts_still_gives_varied_boards(self):
        # Two walks and 24 token orders alone would give at most 48 boards.
        rng = random.Random(16)
        seen = {freeze(random_board(4, 4, rng, 0)) for _ in range(300)}
        self.assertGreater(len(seen), 100)

    def test_zero_attempts_reaches_every_valid_board(self):
        valid = {
            board
            for board in all_arrangements(2, 4, [2] * 4)
            if brute_valid(board, [2] * 4)
        }
        rng = random.Random(17)
        self.assertEqual({freeze(random_board(2, 4, rng, 0)) for _ in range(4000)}, valid)

    def test_no_label_is_favored_in_a_corner(self):
        rng = random.Random(7)
        for max_attempts, draws in ((50, 1000), (0, 400)):
            counts = [0] * 5
            for _ in range(draws):
                counts[random_board(4, 4, rng, max_attempts)[0][0]] += 1
            for token in (1, 2, 3, 4):
                self.assertGreater(counts[token], 0.17 * draws)
                self.assertLess(counts[token], 0.33 * draws)

    def test_same_seed_gives_same_board(self):
        for max_attempts in (0, 50):
            first = random_board(4, 6, random.Random(8), max_attempts)
            second = random_board(4, 6, random.Random(8), max_attempts)
            self.assertEqual(first, second)

    def test_bad_input(self):
        for rows, cols in ((0, 4), (4, 0), (-2, -2), (3, 3), (1, 2), (2.0, 2), (True, 4)):
            with self.assertRaises(ValueError):
                random_board(rows, cols)
        for bad in (-1, 1.5, 0.0, False, True, None):
            with self.assertRaises(ValueError):
                random_board(2, 2, max_attempts=bad)


class QuotaBoardTests(unittest.TestCase):
    def test_random_quotas(self):
        rng = random.Random(9)
        for _ in range(100):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            k = rng.randint(1, min(6, rows * cols))
            cuts = sorted(rng.sample(range(1, rows * cols), k - 1))
            quotas = [b - a for a, b in zip([0] + cuts, cuts + [rows * cols])]
            for max_attempts in (0, 20):
                board = random_board_with_quotas(rows, cols, quotas, rng, max_attempts)
                self.assertTrue(brute_valid(board, quotas), (board, quotas))

    def test_many_small_regions(self):
        rng = random.Random(15)
        for rows, cols, quota in ((6, 8, 3), (8, 6, 3), (10, 9, 6), (9, 10, 6)):
            quotas = [quota] * (rows * cols // quota)
            for _ in range(8):
                board = random_board_with_quotas(rows, cols, quotas, rng, 0)
                self.assertTrue(is_valid_board(board, quotas), board)

    def test_one_token_and_one_cell_each(self):
        self.assertEqual(random_board_with_quotas(2, 3, [6]), [[1, 1, 1], [1, 1, 1]])
        for max_attempts in (0, 50):
            board = random_board_with_quotas(2, 3, [1] * 6, None, max_attempts)
            self.assertEqual(sorted(sum(board, [])), [1, 2, 3, 4, 5, 6])

    def test_bad_quotas_raise(self):
        rng = random.Random(0)
        for quotas in ([], [4, 0], [5, -1], [3], [3, 2], [2.0, 2]):
            with self.assertRaises(ValueError):
                random_board_with_quotas(2, 2, quotas)
            with self.assertRaises(ValueError):
                try_build_board(2, 2, quotas, rng)


class AttemptTests(unittest.TestCase):
    def test_attempts_reach_exactly_the_valid_layouts(self):
        rng = random.Random(10)
        for rows, cols, quotas in ((2, 4, [2, 2, 2, 2]), (3, 3, [5, 3, 1])):
            valid = {
                board
                for board in all_arrangements(rows, cols, quotas)
                if brute_valid(board, quotas)
            }
            seen = set()
            for _ in range(60000):
                board = try_build_board(rows, cols, quotas, rng)
                if board is not None:
                    seen.add(freeze(board))
                    if len(seen) >= len(valid):
                        break
            self.assertEqual(seen, valid)

    def test_rate(self):
        rng = random.Random(11)
        self.assertEqual(attempt_success_rate(2, 2, [1] * 4, 50, rng), 1.0)
        rate = attempt_success_rate(1, 12, [3] * 4, 300, random.Random(12))
        rng = random.Random(12)
        wins = [try_build_board(1, 12, [3] * 4, rng) is not None for _ in range(300)]
        self.assertAlmostEqual(rate, sum(wins) / 300)
        for trials in (0, -5, 2.5):
            with self.assertRaises(ValueError):
                attempt_success_rate(2, 2, [1] * 4, trials, rng)


class FreeSizeTests(unittest.TestCase):
    def test_connected_and_every_token_present(self):
        rng = random.Random(13)
        for rows, cols, k in ((1, 4, 4), (1, 30, 4), (5, 7, 4), (6, 6, 1), (3, 3, 9)):
            for _ in range(30):
                board = random_board_free_sizes(rows, cols, k, rng)
                self.assertEqual([len(row) for row in board], [cols] * rows)
                flat = [value for row in board for value in row]
                self.assertEqual(set(flat), set(range(1, k + 1)))
                sizes = [flat.count(t) for t in range(1, k + 1)]
                self.assertTrue(brute_valid(board, sizes))

    def test_reaches_every_layout_of_a_tiny_board(self):
        valid = set()
        for a in range(1, 6):
            valid |= {
                board
                for board in all_arrangements(2, 3, [a, 6 - a])
                if brute_valid(board, [a, 6 - a])
            }
        rng = random.Random(14)
        seen = {freeze(random_board_free_sizes(2, 3, 2, rng)) for _ in range(5000)}
        self.assertEqual(seen, valid)

    def test_default_is_four_tokens(self):
        flat = sum(random_board_free_sizes(4, 5), [])
        self.assertEqual(set(flat), {1, 2, 3, 4})

    def test_bad_input(self):
        for rows, cols, k in ((1, 3, 4), (0, 5, 1), (2, 2, 0), (2, 2, -1), (2, 2, 1.5)):
            with self.assertRaises(ValueError):
                random_board_free_sizes(rows, cols, k)


if __name__ == "__main__":
    unittest.main()
