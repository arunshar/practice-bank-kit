"""Tests for b093. Run with: practicebank test b093 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    count_traces,
    find_trace,
    find_words,
    word_exists,
    word_exists_bitset,
    word_exists_no_reuse,
)

BOARD = ["COD", "ATE", "RSE"]
ALL_RULES = [
    {"diagonal": d, "allow_stay": s} for d in (False, True) for s in (False, True)
]


def may_follow(a, b, diagonal, allow_stay):
    """State the move rule directly, with no neighbor table."""
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    if (dr, dc) == (0, 0):
        return allow_stay
    if dr + dc == 1:
        return True
    return diagonal and (dr, dc) == (1, 1)


def brute_traces(board, word, diagonal=False, allow_stay=False, reuse=True):
    """List every trace, in sorted order, by extending partial traces."""
    cells = [(r, c) for r in range(len(board)) for c in range(len(board[r]))]
    partial = [()]
    for ch in word:
        partial = [
            trace + (cell,)
            for trace in partial
            for cell in cells
            if board[cell[0]][cell[1]] == ch
            and (not trace or may_follow(trace[-1], cell, diagonal, allow_stay))
            and (reuse or cell not in trace)
        ]
    return partial


def random_board(rng, max_side, alphabet):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    return [[rng.choice(alphabet) for _ in range(cols)] for _ in range(rows)]


class ExampleTests(unittest.TestCase):
    CASES = [
        ("CATS", True),
        ("DODO", True),
        ("COCOCOCOCOC", True),
        ("ODD", False),
        ("SEES", False),
        ("DEED", False),
        ("CAB", False),
    ]

    def test_examples(self):
        for solve in (word_exists, word_exists_bitset):
            for word, expected in self.CASES:
                with self.subTest(solve=solve.__name__, word=word):
                    self.assertIs(solve(BOARD, word), expected)

    def test_rows_can_be_lists(self):
        board = [["C", "O", "D"], ["A", "T", "E"], ["R", "S", "E"]]
        self.assertTrue(word_exists(board, "DODO"))
        self.assertTrue(word_exists_bitset(board, "DODO"))

    def test_move_rule_examples(self):
        for solve in (word_exists, word_exists_bitset):
            with self.subTest(solve=solve.__name__):
                self.assertTrue(solve(BOARD, "SEES", diagonal=True))
                self.assertTrue(solve(BOARD, "SEES", allow_stay=True))
                self.assertTrue(solve(BOARD, "CT", diagonal=True))
                self.assertFalse(solve(BOARD, "CT", allow_stay=True))
                self.assertFalse(solve(BOARD, "DEED", diagonal=True))
                self.assertTrue(solve(BOARD, "DEED", allow_stay=True))
                self.assertTrue(solve(BOARD, "ODD", allow_stay=True))

    def test_trace_examples(self):
        self.assertEqual(find_trace(BOARD, "DODO"), [(0, 2), (0, 1), (0, 2), (0, 1)])
        self.assertEqual(find_trace(["AB", "BA"], "ABA"), [(0, 0), (0, 1), (0, 0)])
        self.assertIsNone(find_trace(BOARD, "ODD"))

    def test_count_examples(self):
        self.assertEqual(count_traces(["AB", "BA"], "ABA"), 8)
        self.assertEqual(count_traces(BOARD, "TEE"), 1)
        self.assertEqual(count_traces(BOARD, "ODD"), 0)

    def test_many_words_example(self):
        words = ["DODO", "ODD", "CATS", "CAR", "DODO", "CAB"]
        self.assertEqual(find_words(BOARD, words), ["DODO", "CATS", "CAR"])

    def test_no_reuse_examples(self):
        self.assertTrue(word_exists_no_reuse(BOARD, "CATS"))
        self.assertFalse(word_exists_no_reuse(BOARD, "DODO"))
        self.assertTrue(word_exists_no_reuse(["AB", "BA"], "ABAB"))
        self.assertFalse(word_exists_no_reuse(["AB", "BA"], "ABABA"))


class EdgeTests(unittest.TestCase):
    def test_empty_word(self):
        for board in ([], [[]], ["A"]):
            with self.subTest(board=board):
                self.assertIs(word_exists(board, ""), True)
                self.assertIs(word_exists_bitset(board, ""), True)
                self.assertIs(word_exists_no_reuse(board, ""), True)
                self.assertEqual(find_trace(board, ""), [])
                self.assertEqual(count_traces(board, ""), 1)
                self.assertEqual(find_words(board, [""]), [""])

    def test_board_without_cells(self):
        for board in ([], [[]], [[], []], [""]):
            for word in ("A", "AB"):
                with self.subTest(board=board, word=word):
                    self.assertIs(word_exists(board, word), False)
                    self.assertIs(word_exists_bitset(board, word), False)
                    self.assertIs(word_exists_no_reuse(board, word), False)
                    self.assertIsNone(find_trace(board, word))
                    self.assertEqual(count_traces(board, word), 0)
                    self.assertEqual(find_words(board, [word]), [])

    def test_single_cell(self):
        for solve in (word_exists, word_exists_bitset):
            with self.subTest(solve=solve.__name__):
                self.assertTrue(solve(["A"], "A"))
                self.assertFalse(solve(["A"], "B"))
                self.assertFalse(solve(["A"], "AA"))
                self.assertFalse(solve(["A"], "AA", diagonal=True))
                self.assertTrue(solve(["A"], "AAAA", allow_stay=True))

    def test_rows_do_not_wrap(self):
        # B ends row 0 and C starts row 1, so their ids are consecutive.
        for solve in (word_exists, word_exists_bitset):
            for rule in ALL_RULES:
                with self.subTest(solve=solve.__name__, rule=rule):
                    self.assertFalse(solve(["AXB", "CXD"], "BC", **rule))
                    self.assertFalse(solve(["AXB", "CXD"], "CB", **rule))

    def test_board_does_not_wrap_top_to_bottom(self):
        for solve in (word_exists, word_exists_bitset):
            for rule in ALL_RULES:
                with self.subTest(solve=solve.__name__, rule=rule):
                    self.assertFalse(solve(["A", "X", "B"], "AB", **rule))
                    self.assertFalse(solve(["AXB"], "AB", **rule))

    def test_last_letter_matters(self):
        for solve in (word_exists, word_exists_bitset):
            self.assertFalse(solve(["AB"], "ABABX"))
            self.assertFalse(solve(["AB"], "XABAB"))

    def test_case_and_other_characters(self):
        self.assertFalse(word_exists(["aB"], "AB"))
        self.assertTrue(word_exists(["1-", "\u00e9 "], "1-1\u00e9 \u00e9"))
        self.assertTrue(word_exists_bitset(["1-", "\u00e9 "], "1-1\u00e9 \u00e9"))

    def test_input_is_not_changed(self):
        board = [["A", "B"], ["B", "A"]]
        for solve in (word_exists, word_exists_bitset, word_exists_no_reuse,
                      find_trace, count_traces):
            solve(board, "ABAB")
        find_words(board, ["ABAB"])
        self.assertEqual(board, [["A", "B"], ["B", "A"]])

    def test_find_words_order_prefix_and_empty(self):
        words = ["TATA", "", "T", "TA", "TAX", "", "T"]
        self.assertEqual(find_words(BOARD, words), ["TATA", "", "T", "TA"])
        self.assertEqual(find_words(BOARD, []), [])
        self.assertEqual(find_words(BOARD, iter(["CAR"])), ["CAR"])

    def test_find_words_move_rules(self):
        words = ["CT", "DEED"]
        self.assertEqual(find_words(BOARD, words), [])
        self.assertEqual(find_words(BOARD, words, diagonal=True), ["CT"])
        self.assertEqual(find_words(BOARD, words, allow_stay=True), ["DEED"])


class ValidationTests(unittest.TestCase):
    SOLVERS = (word_exists, word_exists_bitset, word_exists_no_reuse,
               find_trace, count_traces)

    def test_bad_boards(self):
        bad = [["AB", "C"], [["A"], ["B", "C"]], [["AB"]], [[""]], [[7]],
               [[None]], "AB"]
        for board in bad:
            for solve in self.SOLVERS:
                with self.subTest(board=board, solve=solve.__name__):
                    with self.assertRaises(ValueError):
                        solve(board, "A")
                    with self.assertRaises(ValueError):
                        solve(board, "")
            with self.subTest(board=board, solve="find_words"):
                with self.assertRaises(ValueError):
                    find_words(board, ["A"])

    def test_bad_words(self):
        for word in (None, 5, ["A"]):
            for solve in self.SOLVERS:
                with self.subTest(word=word, solve=solve.__name__):
                    with self.assertRaises(ValueError):
                        solve(["A"], word)
            with self.subTest(word=word, solve="find_words"):
                with self.assertRaises(ValueError):
                    find_words(["A"], ["A", word])
        with self.assertRaises(ValueError):
            find_words(["A"], "A")


class ScaleTests(unittest.TestCase):
    def test_equal_letters_with_a_miss_at_the_end(self):
        # Plain search would try more than 2 ** 200 traces here.
        board = ["A" * 12] * 12
        word = "A" * 200 + "B"
        self.assertFalse(word_exists(board, word))
        self.assertFalse(word_exists_bitset(board, word))
        self.assertIsNone(find_trace(board, word))
        self.assertEqual(count_traces(board, word), 0)
        self.assertEqual(find_words(board, [word, "A" * 200]), ["A" * 200])

    def test_word_longer_than_the_recursion_limit(self):
        word = "AB" * 5000
        self.assertTrue(word_exists(["AB"], word))
        self.assertTrue(word_exists_bitset(["AB"], word))
        self.assertEqual(find_trace(["AB"], word), [(0, 0), (0, 1)] * 5000)
        self.assertEqual(count_traces(["AB"], word), 1)
        self.assertEqual(find_words(["AB"], [word, word + "B"]), [word])

    def test_no_reuse_has_no_recursion_limit(self):
        self.assertTrue(word_exists_no_reuse(["A" * 3000], "A" * 3000))
        self.assertFalse(word_exists_no_reuse(["A" * 3000], "A" * 3001))

    def test_large_count_is_exact(self):
        # Each cell of a 2 by 2 board has two side neighbors.
        self.assertEqual(count_traces(["AA", "AA"], "A" * 101), 4 * 2 ** 100)
        # With corners and stays, each move can reach all four cells.
        self.assertEqual(
            count_traces(["AA", "AA"], "A" * 50, diagonal=True, allow_stay=True),
            4 ** 50,
        )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(93)
        yes = no = 0
        for _ in range(1200):
            board = random_board(rng, 3, "ABC")
            word = "".join(rng.choice("ABC") for _ in range(rng.randint(1, 5)))
            rule = rng.choice(ALL_RULES)
            traces = brute_traces(board, word, **rule)
            yes += bool(traces)
            no += not traces
            with self.subTest(board=board, word=word, rule=rule):
                self.assertIs(word_exists(board, word, **rule), bool(traces))
                self.assertIs(word_exists_bitset(board, word, **rule), bool(traces))
                self.assertEqual(count_traces(board, word, **rule), len(traces))
                expected = list(min(traces)) if traces else None
                self.assertEqual(find_trace(board, word, **rule), expected)
        self.assertGreater(yes, 200)
        self.assertGreater(no, 200)

    def test_no_reuse_against_brute_force(self):
        rng = random.Random(930)
        yes = no = 0
        for _ in range(600):
            board = random_board(rng, 3, "AB")
            word = "".join(rng.choice("AB") for _ in range(rng.randint(1, 6)))
            diagonal = rng.random() < 0.5
            expected = bool(brute_traces(board, word, diagonal, False, reuse=False))
            yes += expected
            no += not expected
            with self.subTest(board=board, word=word, diagonal=diagonal):
                self.assertIs(
                    word_exists_no_reuse(board, word, diagonal=diagonal), expected
                )
        self.assertGreater(yes, 100)
        self.assertGreater(no, 100)

    def test_many_words_against_brute_force(self):
        rng = random.Random(9300)
        for _ in range(150):
            board = random_board(rng, 3, "ABC")
            words = ["".join(rng.choice("ABC") for _ in range(rng.randint(0, 4)))
                     for _ in range(12)]
            rule = rng.choice(ALL_RULES)
            expected = []
            for word in words:
                if word not in expected and brute_traces(board, word, **rule):
                    expected.append(word)
            with self.subTest(board=board, words=words, rule=rule):
                self.assertEqual(find_words(board, words, **rule), expected)

    def test_reversed_word_has_the_same_count(self):
        rng = random.Random(39)
        for _ in range(100):
            board = random_board(rng, 6, "AB")
            word = "".join(rng.choice("AB") for _ in range(rng.randint(1, 30)))
            rule = rng.choice(ALL_RULES)
            with self.subTest(board=board, word=word, rule=rule):
                self.assertEqual(count_traces(board, word, **rule),
                                 count_traces(board, word[::-1], **rule))


class AdversarialTests(unittest.TestCase):
    def test_extra_space_does_not_grow_with_the_word(self):
        # The trace fails at letter 2, so only a copy of the word could use memory.
        word = "AC" + "A" * 1_000_000
        for solve in (word_exists, word_exists_bitset, count_traces):
            with self.subTest(solve=solve.__name__):
                tracemalloc.start()
                try:
                    self.assertFalse(solve(["AB"], word))
                    _, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 100_000)

    def test_one_column_and_one_row_boards_against_brute_force(self):
        # A board with one column has the smallest stride, so shifts can collide.
        rng = random.Random(1093)
        for _ in range(300):
            letters = [rng.choice("AB") for _ in range(rng.randint(1, 6))]
            word = "".join(rng.choice("AB") for _ in range(rng.randint(1, 5)))
            for board in ([letters], [[ch] for ch in letters]):
                for rule in ALL_RULES:
                    with self.subTest(board=board, word=word, rule=rule):
                        expected = bool(brute_traces(board, word, **rule))
                        self.assertIs(word_exists(board, word, **rule), expected)
                        self.assertIs(word_exists_bitset(board, word, **rule), expected)

    def test_characters_that_look_alike_stay_different(self):
        # U+0661 is the Arabic-Indic digit one, and U+0410 is the Cyrillic capital A.
        for solve in (word_exists, word_exists_bitset):
            self.assertFalse(solve(["12"], "\u06612"))
            self.assertFalse(solve(["AB"], "\u0410B"))
            self.assertTrue(solve(["\u06612"], "\u06612\u0661"))


if __name__ == "__main__":
    unittest.main()
