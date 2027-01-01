"""Tests for h021: board score from connected areas and crowns."""
import copy
import random
import unittest

from solution import (
    board_score,
    board_score_eight_way,
    board_score_from_rows,
    parse_board,
    region_report,
    scores_after_placements,
)

REPORTED = [
    ["G1", "G2", "W0", "W1", "S1"],
    ["G2", "G3", "W0", "W1", "S1"],
    ["S2", "S3", "S1", "G1", "S1"],
    ["G1", "G2", "W0", "W1", "S1"],
    ["G1", "G2", "W0", "W1", "S1"],
]
EXAMPLE = [["G2", "G0", "W1"], ["F0", "G1", "W0"], ["F3", "F0", "G1"]]


def brute_regions(cells, corners=False):
    """Merge sets of cells until no two sets touch. Slow and simple.

    cells maps (row, col) to a tile. Return the sets in first-cell order.
    """
    groups = [{cell} for cell in cells]

    def touch(a, b):
        for r1, c1 in a:
            for r2, c2 in b:
                dr, dc = abs(r1 - r2), abs(c1 - c2)
                near = dr + dc == 1 or (corners and max(dr, dc) == 1)
                if near and cells[r1, c1][0] == cells[r2, c2][0]:
                    return True
        return False

    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if touch(groups[i], groups[j]):
                    groups[i] |= groups.pop(j)
                    merged = True
                    break
            if merged:
                break
    return sorted(groups, key=min)


def brute_report(cells, corners=False):
    report = []
    for group in brute_regions(cells, corners):
        crowns = sum(int(cells[cell][1]) for cell in group)
        area_type = cells[min(group)][0]
        report.append((area_type, len(group), crowns, len(group) * crowns))
    return report


def brute_score(cells, corners=False):
    return sum(entry[3] for entry in brute_report(cells, corners))


def as_cells(board):
    return {(r, c): t for r, row in enumerate(board) for c, t in enumerate(row)}


def random_board(rng, max_side=5):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    types = rng.choice(("G", "GW", "GWF", "Gg7*"))
    return [
        [rng.choice(types) + str(rng.randint(0, 9)) for _ in range(cols)]
        for _ in range(rows)
    ]


BOARD_FUNCTIONS = (
    board_score,
    region_report,
    board_score_eight_way,
    board_score_from_rows,
)


class TestBase(unittest.TestCase):
    def test_reported_board(self):
        # The source prints this board without an answer. The value is worked out by hand.
        self.assertEqual(board_score(REPORTED), 116)
        self.assertEqual(
            region_report(REPORTED),
            [
                ("G", 4, 8, 32),
                ("W", 4, 2, 8),
                ("S", 5, 5, 25),
                ("S", 3, 6, 18),
                ("G", 1, 1, 1),
                ("G", 4, 6, 24),
                ("W", 4, 2, 8),
            ],
        )

    def test_question_examples(self):
        cases = [
            (EXAMPLE, 21),
            ([["G2"]], 2),
            ([["G0", "G0"], ["G0", "G0"]], 0),
            ([["G1", "W1", "G1"]], 3),
            ([["G1", "G1", "G1"]], 9),
            ([], 0),
        ]
        for board, expected in cases:
            with self.subTest(board=board):
                self.assertEqual(board_score(board), expected)

    def test_corner_touch_does_not_connect(self):
        self.assertEqual(board_score([["G1", "W0"], ["W0", "G1"]]), 2)

    def test_no_wrap_around(self):
        self.assertEqual(board_score([["G1", "W0", "G1"]]), 2)
        self.assertEqual(board_score([["G1"], ["W0"], ["G1"]]), 2)

    def test_crownless_cells_still_count(self):
        self.assertEqual(board_score([["G0", "G0", "G5"]]), 15)

    def test_same_crowns_do_not_connect_types(self):
        self.assertEqual(board_score([["G3", "W3"]]), 6)

    def test_type_is_case_sensitive_and_any_character(self):
        self.assertEqual(board_score([["G1", "g1"]]), 2)
        self.assertEqual(board_score([["31", "31"], ["*2", "\u00e92"]]), 8)

    def test_ring_around_another_type(self):
        board = [["G1", "G1", "G1"], ["G1", "W9", "G1"], ["G1", "G1", "G1"]]
        self.assertEqual(board_score(board), 64 + 9)

    def test_large_region(self):
        self.assertEqual(board_score([["G9"] * 200 for _ in range(200)]), 9 * 40000**2)

    def test_long_winding_region(self):
        side = 101  # full even rows joined at alternating ends
        board = [["G1" if r % 2 == 0 else "W0"] * side for r in range(side)]
        for r in range(1, side, 2):
            board[r][side - 1 if r % 4 == 1 else 0] = "G1"
        length = 51 * side + 50
        self.assertEqual(board_score(board), length * length)
        self.assertEqual(board_score_from_rows(iter(board)), length * length)


class TestAdversarial(unittest.TestCase):
    def test_comb_joins_only_in_the_last_row(self):
        teeth = 60  # the teeth stay separate regions until the final row
        width = 2 * teeth - 1
        board = [["G1" if c % 2 == 0 else "W0" for c in range(width)] for _ in range(4)]
        self.assertEqual(board_score_from_rows(iter(board)), teeth * 16)
        board.append(["G0"] * width)
        expected = (4 * teeth + width) * 4 * teeth
        self.assertEqual(board_score_from_rows(iter(board)), expected)
        self.assertEqual(board_score(board), expected)

    def test_long_diagonal(self):
        side = 150
        board = [["G1" if r == c else "W0" for c in range(side)] for r in range(side)]
        self.assertEqual(board_score(board), side)
        self.assertEqual(board_score_eight_way(board), side * side)

    def test_two_arms_that_meet_twice_are_joined_once(self):
        # The second row closes a loop, so a join that runs twice would count too much.
        board = [["G1", "G2"], ["G3", "G4"]]
        self.assertEqual(board_score(board), 40)
        self.assertEqual(board_score_from_rows(iter(board)), 40)
        placements = [(0, 0, "G1"), (1, 1, "G4"), (0, 1, "G2"), (1, 0, "G3")]
        self.assertEqual(scores_after_placements(2, 2, placements), [1, 5, 21, 40])

    def test_interlocked_spirals_stay_apart(self):
        # Two regions wind around each other and touch on many sides.
        board = [
            ["G1", "G0", "G0", "G0", "G0"],
            ["W1", "W0", "W0", "W0", "G0"],
            ["W0", "G0", "G2", "W0", "G0"],
            ["W0", "G0", "W0", "W0", "G0"],
            ["W0", "G0", "G0", "G0", "G0"],
        ]
        expected = [("G", 15, 3, 45), ("W", 10, 1, 10)]
        self.assertEqual(region_report(board), expected)
        self.assertEqual(board_score_from_rows(iter(board)), 55)
        self.assertEqual(parse_board("\n".join(" ".join(row) for row in board)), board)

    def test_one_long_row_and_one_long_column(self):
        size = 50_000
        self.assertEqual(board_score([["G1"] * size]), size * size)
        self.assertEqual(board_score([["G1"]] * size), size * size)
        self.assertEqual(board_score_from_rows(["G1"] for _ in range(size)), size * size)

    def test_a_row_given_as_one_string_is_refused(self):
        for function in BOARD_FUNCTIONS:
            with self.subTest(function=function.__name__), self.assertRaises(ValueError):
                function(["G1W2"])


class TestInputRules(unittest.TestCase):
    def test_empty_shapes(self):
        for function in BOARD_FUNCTIONS:
            for board in ([], [[]], [[], []]):
                with self.subTest(function=function.__name__, board=board):
                    expected = [] if function is region_report else 0
                    self.assertEqual(function(board), expected)

    def test_bad_input(self):
        bad = (
            [["G1", "G1"], ["G1"]],
            [["G1"], ["G1", "G1"]],
            [[], ["G1"]],
            [["G1"], []],
            [["G"]],
            [[""]],
            [["G12"]],
            [["GG"]],
            [["2G"]],
            [["G-"]],
            [["G "]],
            [["G\u0662"]],  # an Arabic-Indic digit
            [["G\u00b2"]],  # a superscript digit
            [[None]],
            [[("G", "2")]],
            [["G1", "G1"], ["G1", "G?"]],
        )
        for function in BOARD_FUNCTIONS:
            for board in bad:
                with self.subTest(function=function.__name__, board=board):
                    with self.assertRaises(ValueError):
                        function(board)

    def test_input_is_unchanged(self):
        board = copy.deepcopy(EXAMPLE)
        for function in BOARD_FUNCTIONS:
            with self.subTest(function=function.__name__):
                function(board)
                self.assertEqual(board, EXAMPLE)

    def test_tuples_are_accepted(self):
        self.assertEqual(board_score((("G1", "G1"), ("W0", "G1"))), 9)


class TestReport(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            region_report([["G1", "W0"], ["G2", "W3"]]),
            [("G", 2, 3, 6), ("W", 2, 3, 6)],
        )
        self.assertEqual(
            region_report(EXAMPLE),
            [("G", 3, 3, 9), ("W", 2, 1, 2), ("F", 3, 3, 9), ("G", 1, 1, 1)],
        )

    def test_zero_score_region_is_listed(self):
        self.assertEqual(region_report([["G0", "G0"]]), [("G", 2, 0, 0)])


class TestParse(unittest.TestCase):
    def test_question_examples(self):
        board = [["G1", "W0"], ["G2", "W3"]]
        for text in (
            '[["G1", "W0"], ["G2", "W3"]]',
            "[[G1 'W0',], [\"G2\" W3]",
            "G1 W0\nG2 W3",
            "G1W0;G2W3",
            "\r\n G1,\tW0 \r\n\r\nG2,,W3;\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(parse_board(text), board)

    def test_reported_board_as_text(self):
        lines = ",\n ".join(str(row).replace("'", '"') for row in REPORTED)
        self.assertEqual(parse_board("[" + lines + "]"), REPORTED)

    def test_empty_text(self):
        for text in ("", " \n ", "[]", "[[]]", "[[], []]"):
            with self.subTest(text=text):
                self.assertEqual(parse_board(text), [])

    def test_case_is_kept(self):
        self.assertEqual(parse_board("g1G1"), [["g1", "G1"]])

    def test_text_that_cannot_be_read(self):
        bad = (
            "G1 G\nG2 W3",  # a tile without its digit
            "G1 7",
            "G1 G12",  # two digits
            "G12W0",
            "1G",
            "G1 W0\nG2",  # a short row is not filled in
            "G2\nG1 W0",
            "G1 ?? W0",
            "*1",
            "G1\u00a0W0",  # a non-breaking space
            "G\u0662",  # an Arabic-Indic digit
            "\u00e91",  # a letter outside A to Z
            None,
            ["G1"],
        )
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_board(text)

    def test_error_names_the_row(self):
        with self.assertRaisesRegex(ValueError, "row 2"):
            parse_board("G1 W0\n\nG2 W")
        with self.assertRaisesRegex(ValueError, "row 3"):
            parse_board("G1 W0\nG2 W1\nG2")

    def test_random_layouts(self):
        rng = random.Random(210)
        for _ in range(200):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            board = [
                [rng.choice("GWfS") + str(rng.randint(0, 9)) for _ in range(cols)]
                for _ in range(rows)
            ]
            text = ""
            for row in board:
                for tile in row:
                    text += rng.choice(["", " ", ",", "[", "'", '"', "\t", ", "]) + tile
                text += rng.choice(["\n", ";", "]", "],\n", "\r\n", " ;\n "])
            with self.subTest(text=text):
                self.assertEqual(parse_board(text), board)


class TestEightWay(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(board_score_eight_way(EXAMPLE), 27)

    def test_both_diagonals(self):
        self.assertEqual(board_score_eight_way([["G1", "W0"], ["F0", "G1"]]), 4)
        self.assertEqual(board_score_eight_way([["W0", "G1"], ["G1", "F0"]]), 4)

    def test_gap_does_not_connect(self):
        self.assertEqual(board_score_eight_way([["G1", "W0", "G1"]]), 2)


class TestRows(unittest.TestCase):
    def test_example_read_once(self):
        rows = iter([["G1", "W1", "G1"], ["G0", "G0", "G0"]])
        self.assertEqual(board_score_from_rows(rows), 11)
        self.assertEqual(board_score_from_rows(iter([])), 0)

    def test_late_join_then_growth(self):
        board = [["G1", "W0", "G1"], ["G1", "G0", "G1"], ["W2", "G3", "W0"]]
        self.assertEqual(board_score_from_rows(iter(board)), 6 * 7 + 2)

    def test_same_type_after_a_gap_row(self):
        self.assertEqual(board_score_from_rows([["G2"], ["W1"], ["G3"]]), 6)

    def test_rows_are_not_kept(self):
        class Row(list):
            alive = 0
            peak = 0

            def __init__(self, values):
                super().__init__(values)
                Row.alive += 1
                Row.peak = max(Row.peak, Row.alive)

            def __del__(self):
                Row.alive -= 1

        result = board_score_from_rows(Row(["G1", "W0"]) for _ in range(500))
        self.assertEqual(result, 250000)
        self.assertLessEqual(Row.peak, 10)


class TestPlacements(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            scores_after_placements(1, 3, [(0, 0, "G1"), (0, 2, "G2"), (0, 1, "G0")]),
            [1, 3, 9],
        )

    def test_one_tile_joins_four_regions(self):
        around = [(0, 1, "G1"), (1, 0, "G1"), (1, 2, "G1"), (2, 1, "G1")]
        self.assertEqual(
            scores_after_placements(3, 3, around + [(1, 1, "G1")]), [1, 2, 3, 4, 25]
        )
        self.assertEqual(
            scores_after_placements(3, 3, around + [(1, 1, "W1")]), [1, 2, 3, 4, 5]
        )

    def test_no_placements(self):
        self.assertEqual(scores_after_placements(0, 0, []), [])

    def test_bad_placements(self):
        bad = (
            [(-1, 0, "G1")],
            [(0, -1, "G1")],
            [(2, 0, "G1")],
            [(0, 3, "G1")],
            [(0, 0, "G1"), (0, 0, "G1")],
            [(0, 0, "G")],
            [(0, 0, "G\u0662")],
        )
        for placements in bad:
            with self.subTest(placements=placements):
                with self.assertRaises(ValueError):
                    scores_after_placements(2, 3, placements)

    def test_bad_size(self):
        for rows, cols in ((-1, 2), (2, -1)):
            with self.assertRaises(ValueError):
                scores_after_placements(rows, cols, [])


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(300):
            board = random_board(rng)
            cells = as_cells(board)
            with self.subTest(board=board):
                report = brute_report(cells)
                score = sum(entry[3] for entry in report)
                self.assertEqual(region_report(board), report)
                self.assertEqual(board_score(board), score)
                self.assertEqual(board_score_from_rows(iter(board)), score)
                self.assertEqual(board_score_eight_way(board), brute_score(cells, True))

    def test_placements_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(60):
            board = random_board(rng, 4)
            placements = [(r, c, t) for (r, c), t in as_cells(board).items()]
            rng.shuffle(placements)
            placed, expected = {}, []
            for row, col, tile in placements:
                placed[row, col] = tile
                expected.append(brute_score(placed))
            with self.subTest(placements=placements):
                self.assertEqual(
                    scores_after_placements(len(board), len(board[0]), placements),
                    expected,
                )

    def test_all_methods_agree_on_wider_boards(self):
        rng = random.Random(23)
        for _ in range(30):
            board = [
                [rng.choice("GGW") + str(rng.randint(0, 3)) for _ in range(25)]
                for _ in range(25)
            ]
            score = board_score(board)
            self.assertEqual(board_score_from_rows(iter(board)), score)
            placements = [(r, c, t) for (r, c), t in as_cells(board).items()]
            rng.shuffle(placements)
            self.assertEqual(scores_after_placements(25, 25, placements)[-1], score)


if __name__ == "__main__":
    unittest.main()
