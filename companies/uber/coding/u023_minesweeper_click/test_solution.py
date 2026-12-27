"""Tests for u023. Run with: practicebank test u023 --target solution"""

import copy
import random
import unittest

from solution import (
    LOST,
    PLAYING,
    WON,
    count_adjacent_mines,
    min_area,
    min_clicks_to_win,
    play_clicks,
    reveal_click,
    reveal_click_from_text,
    reveal_click_with_flags,
    reveal_steps,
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

    def test_source_example(self):
        self.check("EEEEE/EEMEE/EEEEE/EEEEE", (3, 0), "B1E1B/B1M1B/B111B/BBBBB")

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


SOURCE_TEXT = "4 5\nEEEEE\nEEMEE\nEEEEE\nEEEEE\n3 0\n"


class TextFormatTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(reveal_click_from_text(SOURCE_TEXT), "B1E1B\nB1M1B\nB111B\nBBBBB")

    def test_mine_and_row_before_column(self):
        self.assertEqual(reveal_click_from_text("1 3\nEEM\n0 2"), "EEX")
        self.assertEqual(reveal_click_from_text("2 1\nE\nM\n0 0"), "1\nM")

    def test_bad_text(self):
        for bad in ["", "1", "1 1", "1 1\nE", "1 1\nE\n0", "1 1\nE\n0 0 0", "2 1\nE\n0 0",
                    "1 2\nE\n0 0", "1 1\nEE\n0 0", "1 1\nB\n0 0", "1 1\n1\n0 0",
                    "0 0\n0 0", "1 1\nE\n-1 0", "1 1\nE\n0 1", "1 1\nE\n1 0",
                    "1 1\nE\n\u0660 0", "\u0661 1\nE\n0 0", "x 1\nE\n0 0"]:
            with self.subTest(text=bad), self.assertRaises(ValueError):
                reveal_click_from_text(bad)


class CountAdjacentMinesTest(unittest.TestCase):
    def test_examples_and_own_cell(self):
        self.assertEqual(count_adjacent_mines(grid("EEM"), (0, 1)), 1)
        self.assertEqual(count_adjacent_mines(grid("EEM"), (0, 0)), 0)
        self.assertEqual(count_adjacent_mines(grid("EEM"), (0, 2)), 0)
        self.assertEqual(count_adjacent_mines(grid("MMM/MMM/MXM"), (1, 1)), 8)

    def test_bad_cells(self):
        for cell in [(-1, 0), (0, 3), (1, 0), (0,), (True, 0)]:
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                count_adjacent_mines(grid("EEM"), cell)

    def test_random_against_full_scan(self):
        rng = random.Random(8)
        for _ in range(300):
            board = random_board(rng, 6, 0.4)
            for r in range(len(board)):
                for c in range(len(board[0])):
                    self.assertEqual(count_adjacent_mines(board, (r, c)), brute_mines(board, r, c))


def brute_steps(board, click):
    """Build each step by a scan of the whole board against the step before."""
    if board[click[0]][click[1]] == "M":
        return [[click]]
    if board[click[0]][click[1]] != "E":
        return []
    steps, used = [[click]], {click}
    while True:
        blanks = [(r, c) for r, c in steps[-1] if brute_mines(board, r, c) == 0]
        found = [
            (r, c)
            for r, row in enumerate(board)
            for c, cell in enumerate(row)
            if cell == "E" and (r, c) not in used
            and any(max(abs(r - a), abs(c - b)) == 1 for a, b in blanks)
        ]
        if not found:
            return steps
        steps.append(found)
        used.update(found)


class RevealStepsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(reveal_steps(grid("EEEM"), (0, 0)), [[(0, 0)], [(0, 1)], [(0, 2)]])
        self.assertEqual(reveal_steps(grid("EEEM"), (0, 3)), [[(0, 3)]])
        self.assertEqual(reveal_steps(grid("EEEM"), (0, 2)), [[(0, 2)]])
        self.assertEqual(reveal_steps(grid("B1M"), (0, 0)), [])

    def test_two_blank_parents_reach_one_cell_once(self):
        steps = reveal_steps(grid("EEE/EEE/EEE"), (0, 1))
        self.assertEqual(
            steps, [[(0, 1)], [(0, 0), (0, 2), (1, 0), (1, 1), (1, 2)], [(2, 0), (2, 1), (2, 2)]]
        )

    def test_input_is_not_changed(self):
        board = grid(CORNER)
        reveal_steps(board, (0, 0))
        self.assertEqual(text(board), CORNER)

    def test_bad_click(self):
        with self.assertRaises(ValueError):
            reveal_steps(grid("EEM"), (0, -1))

    def test_random_against_scan_and_base(self):
        rng = random.Random(6)
        for _ in range(800):
            board = random_board(rng, 7, rng.choice([0.0, 0.08, 0.2]))
            click = (rng.randrange(len(board)), rng.randrange(len(board[0])))
            steps = reveal_steps(board, click)
            self.assertEqual(steps, brute_steps(board, click))
            after = reveal_click(board, click)
            changed = {(r, c) for r, row in enumerate(board)
                       for c, cell in enumerate(row) if after[r][c] != cell}
            self.assertEqual({cell for step in steps for cell in step}, changed)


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


def random_region(rng, rows, cols):
    """Grow one connected region and return its set of cells."""
    region = {(rng.randrange(rows), rng.randrange(cols))}
    for _ in range(rng.randint(0, rows * cols)):
        r, c = rng.choice(sorted(region))
        dr, dc = rng.choice([(0, 1), (1, 0), (0, -1), (-1, 0)])
        if 0 <= r + dr < rows and 0 <= c + dc < cols:
            region.add((r + dr, c + dc))
    return region


class CountingRow:
    """A row that counts how many of its cells are read."""

    reads = 0

    def __init__(self, cells):
        self.cells = cells

    def __len__(self):
        return len(self.cells)

    def __getitem__(self, index):
        CountingRow.reads += 1
        return self.cells[index]


class MinAreaTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_area(["0010", "0110", "0100"], 0, 2), 6)
        self.assertEqual(min_area(["000", "010", "000"], 1, 1), 1)
        self.assertEqual(min_area(["111", "101", "111"], 2, 0), 9)

    def test_thin_images(self):
        self.assertEqual(min_area(["1"], 0, 0), 1)
        self.assertEqual(min_area(["0011100"], 0, 4), 3)
        self.assertEqual(min_area([["0"], ["1"], ["1"], ["0"]], 1, 0), 2)

    def test_bad_input(self):
        for image, row, col in [([], 0, 0), ([""], 0, 0), (["01"], 0, 0), (["01"], 0, 2),
                                (["01"], 1, 1), (["01"], 0, -1), (["01"], -1, 1),
                                (["01", "1"], 0, 1)]:
            with self.subTest(image=image, row=row, col=col), self.assertRaises(ValueError):
                min_area(image, row, col)

    def test_random_from_every_black_cell(self):
        rng = random.Random(302)
        for _ in range(300):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            region = random_region(rng, rows, cols)
            image = ["".join("1" if (r, c) in region else "0" for c in range(cols))
                     for r in range(rows)]
            used_rows = [r for r, _ in region]
            used_cols = [c for _, c in region]
            expected = (max(used_rows) - min(used_rows) + 1) * (max(used_cols) - min(used_cols) + 1)
            for r, c in region:
                self.assertEqual(min_area(image, r, c), expected, image)

    def test_reads_few_cells_of_a_large_image(self):
        size = 1000
        line = "0" * 50 + "1" * 750 + "0" * 200
        dot = "0" * 450 + "1" + "0" * 549
        image = [CountingRow(line if r == 350 else dot if 25 <= r < 900 else "0" * size)
                 for r in range(size)]
        CountingRow.reads = 0
        self.assertEqual(min_area(image, 350, 450), 875 * 750)
        self.assertLess(CountingRow.reads, size * size * 5 // 100)


class AdversarialTests(unittest.TestCase):
    def test_long_winding_opening(self):
        # Mine walls leave corridors 3 cells wide, whose middle line is blank.
        size = 23
        board = [["E"] * size for _ in range(size)]
        for row in range(3, size, 4):
            gap = range(size - 3, size) if row % 8 == 3 else range(0, 3)
            for col in range(size):
                if col not in gap:
                    board[row][col] = "M"
        expected = brute_reveal(board, (0, 0))
        self.assertEqual(reveal_click(board, (0, 0)), expected)
        self.assertNotEqual(expected[size - 1][0], "E")

    def test_flag_on_a_mine_keeps_the_count(self):
        result = reveal_click_with_flags(grid("EEM/EEE"), (0, 0), [(0, 2), (0, 2)])
        self.assertEqual(text(result), "B1M/B1E")

    def test_clicks_and_flags_may_be_one_pass_iterables(self):
        board, status = play_clicks(grid("EME"), (c for c in [(0, 0), (0, 2)]))
        self.assertEqual((text(board), status), ("1M1", WON))
        result = reveal_click_with_flags(grid("EEE"), (0, 0), (c for c in [(0, 2)]))
        self.assertEqual(text(result), "BBE")

    def test_min_area_rejects_non_integer_positions(self):
        for row, col in [(0.0, 1), (0, 1.0), (False, 1), (0, True), (None, 1)]:
            with self.subTest(row=row, col=col), self.assertRaises(ValueError):
                min_area(["01"], row, col)


if __name__ == "__main__":
    unittest.main()
