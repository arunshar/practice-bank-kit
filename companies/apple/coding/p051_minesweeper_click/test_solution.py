"""Tests for p051. Run with: practicebank test p051 --target solution"""

import copy
import random
import unittest

from solution import (
    LOST,
    PLAYING,
    WON,
    min_clicks_to_win,
    play_clicks,
    reveal_click,
    reveal_click_with_flags,
)


def grid(text):
    """Turn "EEM/EEE" into a list of lists with one symbol per cell."""
    return [list(row) for row in text.split("/")]


def text(board):
    return "/".join("".join(row) for row in board)


def brute_mines(board, row, col):
    total = 0
    for r in range(len(board)):
        for c in range(len(board[0])):
            if max(abs(r - row), abs(c - col)) == 1 and board[r][c] in "MX":
                total += 1
    return total


def brute_reveal(board, click, flags=()):
    """Scan the whole board again and again until a full pass changes nothing."""
    board = [list(row) for row in board]
    row, col = click
    if tuple(click) in flags:
        return board
    if board[row][col] == "M":
        board[row][col] = "X"
        return board
    if board[row][col] != "E":
        return board
    opened_blank = set()

    def open_cell(r, c):
        count = brute_mines(board, r, c)
        board[r][c] = str(count) if count else "B"
        if not count:
            opened_blank.add((r, c))

    open_cell(row, col)
    changed = True
    while changed:
        changed = False
        for r in range(len(board)):
            for c in range(len(board[0])):
                if board[r][c] != "E" or (r, c) in flags:
                    continue
                if any(max(abs(r - a), abs(c - b)) == 1 for a, b in opened_blank):
                    open_cell(r, c)
                    changed = True
    return board


def brute_min_clicks(board):
    """Breadth-first search over whole board states, clicking safe cells only."""
    level, seen, clicks = {text(board)}, set(), 0
    while True:
        if any("E" not in state for state in level):
            return clicks
        seen |= level
        following = set()
        for state in level:
            current = grid(state)
            for r, row in enumerate(current):
                for c, cell in enumerate(row):
                    if cell == "E":
                        following.add(text(brute_reveal(current, (r, c))))
        level = following - seen
        clicks += 1


def random_board(rng, max_side, mine_rate):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    return [
        ["M" if rng.random() < mine_rate else "E" for _ in range(cols)]
        for _ in range(rows)
    ]


CORNER = "EEEE/EEEE/EEEE/EEEM"


class RevealClickTest(unittest.TestCase):
    def check(self, before, click, after):
        self.assertEqual(text(reveal_click(grid(before), click)), after)

    def test_example_one_row(self):
        self.check("EEM", (0, 0), "B1M")

    def test_example_spread_stops_at_numbers(self):
        self.check(CORNER, (0, 0), "BBBB/BBBB/BB11/BB1M")

    def test_example_click_on_number_opens_one_cell(self):
        self.check(CORNER, (2, 2), "EEEE/EEEE/EE1E/EEEM")

    def test_example_click_on_mine(self):
        self.check(CORNER, (3, 3), "EEEE/EEEE/EEEE/EEEX")

    def test_example_far_side_stays_hidden(self):
        self.check("EEMEE", (0, 0), "B1MEE")

    def test_single_cell_boards(self):
        self.check("E", (0, 0), "B")
        self.check("M", (0, 0), "X")

    def test_all_counts_from_one_to_eight(self):
        ring = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)]
        for count in range(1, 9):
            board = grid("EEE/EEE/EEE")
            for r, c in ring[:count]:
                board[r][c] = "M"
            self.assertEqual(reveal_click(board, (1, 1))[1][1], str(count))

    def test_diagonal_mine_counts(self):
        self.check("EE/EM", (0, 0), "1E/EM")

    def test_whole_board_opens_without_mines(self):
        self.check("EEE/EEE/EEE", (2, 2), "BBB/BBB/BBB")

    def test_spread_opens_corner_neighbors(self):
        # Cell (1, 1) touches the clicked corner only diagonally.
        self.check("EEE/EEE/EEM", (0, 0), "BBB/B11/B1M")

    def test_blank_regions_joined_only_by_a_corner(self):
        # Search small boards for a case where a 4-direction spread would differ.
        rng = random.Random(4)
        found = 0
        for _ in range(3000):
            board = random_board(rng, 7, 0.12)
            click = (0, 0)
            if board[0][0] == "M":
                continue
            expected = brute_reveal(board, click)
            if expected != four_direction_reveal(board, click):
                found += 1
                self.assertEqual(reveal_click(board, click), expected)
        self.assertGreater(found, 0)

    def test_hit_mine_still_counts(self):
        self.check("EEX", (0, 1), "E1X")
        self.check("EEX", (0, 0), "B1X")

    def test_revealed_cells_do_not_react(self):
        for before, click in [("B1M", (0, 0)), ("B1M", (0, 1)), ("EEX", (0, 2)), ("BEE", (0, 0))]:
            self.check(before, click, before)

    def test_every_digit_from_one_to_eight_is_a_legal_symbol(self):
        # Digits already on the board are trusted, so they stay as they are.
        self.check("12345678/EEEEEEEE", (1, 0), "12345678/BBBBBBBB")

    def test_spread_does_not_cross_old_blanks(self):
        self.check("EBE", (0, 0), "BBE")

    def test_input_is_not_changed_and_rows_are_new(self):
        for click in [(0, 0), (3, 3)]:
            board = grid(CORNER)
            before = copy.deepcopy(board)
            result = reveal_click(board, click)
            self.assertEqual(board, before)
            result[0][0] = "?"
            self.assertEqual(board, before)

    def test_click_can_be_a_list(self):
        self.assertEqual(text(reveal_click(grid("EEM"), [0, 1])), "E1M")

    def test_rectangular_board_uses_row_then_column(self):
        self.check("EEEM/EEEE", (0, 2), "EE1M/EEEE")
        self.check("E/E/M", (0, 0), "B/1/M")

    def test_large_empty_board(self):
        result = reveal_click([["E"] * 300 for _ in range(300)], (0, 0))
        self.assertTrue(all(cell == "B" for row in result for cell in row))

    def test_bad_clicks(self):
        board = grid("EEM/EEE")
        for click in [(-1, 0), (0, -1), (2, 0), (0, 3), (0,), (0, 0, 0), (0.0, 0),
                      (True, 0), (0, False), ("0", 0), None, "00"]:
            with self.subTest(click=click), self.assertRaises(ValueError):
                reveal_click(board, click)

    def test_bad_boards(self):
        for board in [[], [[]], [["E", "E"], ["E"]], [["e"]], [["0"]], [["9"]], [[""]],
                      None, 5, [1], [None], [["E"], None],
                      [["EM"]], [[1]], [[None]], [["\u0661"]], [["\uff11"]], "E"]:
            with self.subTest(board=board), self.assertRaises(ValueError):
                reveal_click(board, (0, 0))

    def test_two_mines_one_cell_apart_and_board_edges(self):
        # Cell (0, 0) and the last cell of row 0 must not count as neighbors.
        self.check("EEEEM/EEEEE", (0, 0), "BBB1M/BBB1E")
        self.check("MEEEE/EEEEE", (1, 4), "M1BBB/E1BBB")
        self.check("EMEME", (0, 2), "EM2ME")

    def test_rows_given_as_strings(self):
        self.assertEqual(reveal_click(["EEM"], (0, 0)), [["B", "1", "M"]])

    def test_random_against_brute_force(self):
        rng = random.Random(529)
        for _ in range(1500):
            board = random_board(rng, 7, rng.choice([0.0, 0.05, 0.15, 0.4]))
            # A few earlier clicks give boards that are already partly revealed.
            for _ in range(rng.randint(1, 4)):
                click = (rng.randrange(len(board)), rng.randrange(len(board[0])))
                expected = brute_reveal(board, click)
                self.assertEqual(reveal_click(board, click), expected)
                board = expected


def four_direction_reveal(board, click):
    """A deliberately wrong spread that ignores corners. It only selects test cases."""
    board = [list(row) for row in board]
    todo = [click]
    while todo:
        r, c = todo.pop()
        if not (0 <= r < len(board) and 0 <= c < len(board[0])) or board[r][c] != "E":
            continue
        count = brute_mines(board, r, c)
        board[r][c] = str(count) if count else "B"
        if not count:
            todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return board


class PlayClicksTest(unittest.TestCase):
    def check(self, before, clicks, after, status):
        result, got = play_clicks(grid(before), clicks)
        self.assertEqual((text(result), got), (after, status))

    def test_examples(self):
        self.check("EEMEE", [(0, 0)], "B1MEE", PLAYING)
        self.check("EEMEE", [(0, 0), (0, 4)], "B1M1B", WON)
        self.check("EEMEE", [(0, 0), (0, 2), (0, 4)], "B1XEE", LOST)

    def test_clicks_after_a_win_have_no_effect(self):
        self.check("EM", [(0, 0), (0, 1)], "1M", WON)

    def test_repeated_click_does_not_count_twice(self):
        self.check("EEMEE", [(0, 1), (0, 1), (0, 0), (0, 0)], "B1MEE", PLAYING)

    def test_start_states(self):
        self.check("EM", [], "EM", PLAYING)
        self.check("MM", [(0, 0)], "MM", WON)
        self.check("1M", [], "1M", WON)
        self.check("EX", [(0, 0)], "EX", LOST)
        self.check("1X", [], "1X", LOST)

    def test_every_click_is_checked(self):
        for clicks in [[(0, 2)], [(0, 1), (0, -1)], [(0, 0), (5, 5)]]:
            with self.subTest(clicks=clicks), self.assertRaises(ValueError):
                play_clicks(grid("EM"), clicks)
        with self.assertRaises(ValueError):
            play_clicks(grid("EX"), [(1, 0)])

    def test_input_is_not_changed(self):
        board = grid("EEMEE")
        play_clicks(board, [(0, 0), (0, 2)])
        self.assertEqual(text(board), "EEMEE")

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        statuses = set()
        for _ in range(800):
            board = random_board(rng, 5, 0.15)
            clicks = [(rng.randrange(len(board)), rng.randrange(len(board[0])))
                      for _ in range(rng.randint(0, 8))]
            expected = board
            for click in clicks:
                if not any(cell == "E" for row in expected for cell in row):
                    break
                if any("X" in row for row in expected):
                    break
                expected = brute_reveal(expected, click)
            flat = text(expected)
            status = LOST if "X" in flat else PLAYING if "E" in flat else WON
            statuses.add(status)
            self.assertEqual(play_clicks(board, clicks), (expected, status))
        self.assertEqual(statuses, {WON, LOST, PLAYING})


class FlagTest(unittest.TestCase):
    def check(self, before, click, flags, after):
        self.assertEqual(text(reveal_click_with_flags(grid(before), click, flags)), after)

    def test_examples(self):
        self.check("EEE", (0, 0), [(0, 1)], "BEE")
        self.check("EEM", (0, 2), [(0, 2)], "EEM")
        self.check("EEM", (0, 1), [(0, 2)], "E1M")

    def test_no_flags_matches_base(self):
        self.check(CORNER, (0, 0), [], "BBBB/BBBB/BB11/BB1M")

    def test_flag_on_click_and_wrong_flag(self):
        self.check("EEE", (0, 1), [(0, 1)], "EEE")
        self.check("EEE/EEE/EEE", (0, 0), [(1, 1)], "BBB/BEB/BBB")

    def test_flag_on_revealed_cell_changes_nothing(self):
        self.check("BEE", (0, 1), [(0, 0)], "BBB")

    def test_bad_flags(self):
        for flags in [[(0, 3)], [(-1, 0)], [(0,)], [0]]:
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                reveal_click_with_flags(grid("EEE"), (0, 0), flags)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(800):
            board = random_board(rng, 6, 0.08)
            cells = [(r, c) for r in range(len(board)) for c in range(len(board[0]))]
            flags = {cell for cell in cells if rng.random() < 0.2}
            click = rng.choice(cells)
            self.assertEqual(
                reveal_click_with_flags(board, click, flags),
                brute_reveal(board, click, flags),
            )


class MinClicksTest(unittest.TestCase):
    def test_examples(self):
        for board, expected in [("EEM", 1), ("EEMEE", 2), ("EME", 2), (CORNER, 1), ("MM", 0)]:
            with self.subTest(board=board):
                self.assertEqual(min_clicks_to_win(grid(board)), expected)

    def test_numbers_away_from_any_blank(self):
        self.assertEqual(min_clicks_to_win(grid("EEE/EME/EEE")), 8)
        self.assertEqual(min_clicks_to_win(grid("E")), 1)

    def test_rejects_revealed_cells_and_bad_boards(self):
        for board in ["B1M", "EX", "E1M"]:
            with self.subTest(board=board), self.assertRaises(ValueError):
                min_clicks_to_win(grid(board))
        with self.assertRaises(ValueError):
            min_clicks_to_win([])

    def test_input_is_not_changed(self):
        board = grid(CORNER)
        min_clicks_to_win(board)
        self.assertEqual(text(board), CORNER)

    def test_random_against_state_search(self):
        rng = random.Random(3)
        done = 0
        while done < 150:
            rows, cols = rng.choice([(1, 7), (2, 4), (3, 3), (2, 5), (3, 4)])
            board = [["M" if rng.random() < 0.3 else "E" for _ in range(cols)]
                     for _ in range(rows)]
            if sum(row.count("E") for row in board) > 8:
                continue
            done += 1
            self.assertEqual(min_clicks_to_win(board), brute_min_clicks(board), text(board))


if __name__ == "__main__":
    unittest.main()
