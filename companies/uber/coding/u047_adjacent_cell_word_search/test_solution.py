"""Tests for u047. They import only from the module solution."""

import itertools
import random
import unittest

from solution import find_word_path, find_words, word_exists

NOTE = ["NOTE", "LAST", "PINE"]
UNDO = ["AAB", "ACB"]
CAT = [["A", "B", "C", "D"], ["S", "A", "A", "T"], ["A", "C", "A", "E"]]
ABC = [["A", "B", "C", "E"], ["S", "F", "C", "S"], ["A", "D", "E", "E"]]


def brute_force(board, max_len):
    """Map each spellable string of up to max_len letters to its least path."""
    cells = [(r, c) for r in range(len(board)) for c in range(len(board[0]))]
    paths = [[cell] for cell in cells]
    best = {}
    for _ in range(max_len):
        for path in paths:
            text = "".join(board[r][c] for r, c in path)
            best[text] = min(best.get(text, path), path)
        paths = [
            path + [cell]
            for path in paths
            for cell in cells
            if cell not in path
            and abs(cell[0] - path[-1][0]) + abs(cell[1] - path[-1][1]) == 1
        ]
    return best


def snake(rows, cols):
    """Return a board of distinct characters, its snake word and its path."""
    board = [[""] * cols for _ in range(rows)]
    path = []
    for r in range(rows):
        order = range(cols) if r % 2 == 0 else range(cols - 1, -1, -1)
        path.extend((r, c) for c in order)
    for i, (r, c) in enumerate(path):
        board[r][c] = chr(0x4E00 + i)
    return board, "".join(board[r][c] for r, c in path), path


class ExampleTests(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            (CAT, "CAT", True),
            (CAT, "BAT", False),
            (ABC, "ABCCED", True),
            (ABC, "ABCB", False),
            (["Q"], "Q", True),
            (NOTE, "NOASTE", True),
            (NOTE, "NON", False),
            (NOTE, "NA", False),
            (UNDO, "AACAB", True),
        ]
        for board, word, expected in cases:
            with self.subTest(board=board, word=word):
                self.assertIs(word_exists(board, word), expected)

    def test_path_examples(self):
        self.assertEqual(find_word_path(CAT, "CAT"), [(0, 2), (1, 2), (1, 3)])
        self.assertIsNone(find_word_path(CAT, "BAT"))
        self.assertEqual(
            find_word_path(ABC, "ABCCED"),
            [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1)],
        )
        self.assertEqual(
            find_word_path(NOTE, "NOASTE"),
            [(0, 0), (0, 1), (1, 1), (1, 2), (0, 2), (0, 3)],
        )
        self.assertEqual(
            find_word_path(UNDO, "AACAB"),
            [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2)],
        )
        self.assertIsNone(find_word_path(NOTE, "NON"))

    def test_many_words_example(self):
        words = ["PINE", "NON", "LAST", "NOTE", "LAST", "NA"]
        self.assertEqual(find_words(NOTE, words), ["PINE", "LAST", "NOTE"])


class EdgeTests(unittest.TestCase):
    def test_single_cell(self):
        self.assertFalse(word_exists(["Q"], "R"))
        self.assertFalse(word_exists(["Q"], "QQ"))
        self.assertEqual(find_word_path(["Q"], "Q"), [(0, 0)])

    def test_one_row_and_one_column(self):
        self.assertTrue(word_exists(["ABC"], "CBA"))
        self.assertTrue(word_exists(["A", "B", "C"], "ABC"))
        self.assertFalse(word_exists(["ABC"], "AC"))

    def test_largest_reported_board(self):
        board, word, path = snake(20, 20)
        self.assertTrue(word_exists(board, word))
        self.assertEqual(find_word_path(board, word), path)
        self.assertFalse(word_exists(board, word + word[0]))

    def test_no_wrap_around_the_border(self):
        self.assertFalse(word_exists(["ABC"], "CA"))
        self.assertFalse(word_exists(["A", "B", "C"], "AC"))
        self.assertFalse(word_exists(["ABC", "DEF"], "CD"))
        self.assertEqual(find_words(["ABC"], ["CA", "AC"]), [])

    def test_repeated_letters_fill_the_board(self):
        board = ["AAA", "AAA", "AAA"]
        self.assertTrue(word_exists(board, "A" * 9))
        self.assertFalse(word_exists(board, "A" * 10))

    def test_enough_letters_but_no_path(self):
        # An A-only path of 4 cells would have to use the center twice.
        self.assertFalse(word_exists(["XAX", "AAA"], "AAAA"))

    def test_mark_from_a_failed_start_is_removed(self):
        # The walk from (0, 0) uses up (0, 1) and fails, and the last start needs it.
        self.assertEqual(
            find_word_path(["ABA", "XXC"], "CAB"), [(1, 2), (0, 2), (0, 1)]
        )
        self.assertEqual(
            find_word_path(["ABXX", "XCBA"], "ABCB"),
            [(0, 0), (0, 1), (1, 1), (1, 2)],
        )
        self.assertEqual(
            find_word_path(["ABXX", "XCBA"], "ABCBA"),
            [(0, 0), (0, 1), (1, 1), (1, 2), (1, 3)],
        )

    def test_many_words_that_differ_only_at_the_end(self):
        # Trimming one finished word must not remove a sibling or a longer word.
        words = ["AAB", "AAC", "AA", "AACB", "AAD"]
        self.assertEqual(find_words(["AAB", "XCB"], words), ["AAB", "AAC", "AA", "AACB"])

    def test_smallest_path_wins(self):
        self.assertEqual(find_word_path(["AB", "BA"], "AB"), [(0, 0), (0, 1)])
        self.assertEqual(
            find_word_path(["BAB", "XBX"], "AB"), [(0, 1), (0, 0)]
        )
        self.assertEqual(
            find_word_path(["XB", "BA"], "AB"), [(1, 1), (0, 1)]
        )

    def test_case_and_other_characters_are_exact(self):
        self.assertFalse(word_exists(["ab"], "AB"))
        self.assertTrue(word_exists([["1", "-"], ["é", " "]], "1é -"))

    def test_combining_mark_is_its_own_character(self):
        # The decomposed letter fills two cells, and it differs from the composed one.
        self.assertTrue(word_exists(["e\u0301"], "e\u0301"))
        self.assertFalse(word_exists(["e\u0301"], "\u00e9"))

    def test_board_is_not_changed(self):
        board = [list(row) for row in NOTE]
        word_exists(board, "NOASTE")
        word_exists(board, "NOASTL")
        find_word_path(board, "NOASTE")
        find_words(board, ["NOASTE", "PINE", "NON"])
        self.assertEqual(board, [list(row) for row in NOTE])

    def test_path_longer_than_the_default_recursion_limit(self):
        board, word, path = snake(40, 40)
        self.assertTrue(word_exists(board, word))
        self.assertEqual(find_word_path(board, word), path)
        self.assertEqual(find_words(board, [word, word[5:9]]), [word, word[5:9]])


class ManyWordTests(unittest.TestCase):
    def test_reported_examples(self):
        board = [list("abcd"), list("saat"), list("acke"), list("acdn")]
        words = ["bat", "cat", "back", "backend", "stack"]
        self.assertEqual(find_words(board, words), ["cat", "back", "backend"])
        self.assertEqual(find_words([["x", "o"], ["x", "o"]], ["xoxo"]), [])

    def test_shared_prefix_and_prefix_of_another_word(self):
        board = ["cart", "xxse"]
        words = ["care", "carts", "car", "cart", "cars"]
        self.assertEqual(find_words(board, words), ["car", "cart", "cars"])

    def test_word_with_several_walks_is_listed_once(self):
        self.assertEqual(find_words(["aa", "aa"], ["aa", "aaaa", "aaaaa"]), ["aa", "aaaa"])

    def test_reported_limits(self):
        # 12 rows, 12 columns and 30,000 different words of 1 to 10 letters.
        rng = random.Random(30)
        board = ["".join(rng.choice("abcdefgh") for _ in range(12)) for _ in range(12)]
        words = set()
        while len(words) < 30_000:
            words.add("".join(rng.choice("abcdefgh") for _ in range(rng.randint(1, 10))))
        words = sorted(words)
        best = brute_force(board, 4)
        got = find_words(board, words)
        self.assertEqual(
            [w for w in got if len(w) <= 4],
            [w for w in words if len(w) <= 4 and w in best],
        )
        for word in rng.sample(words, 60):
            self.assertIs(word in got, word_exists(board, word), word)

    def test_nested_prefixes_on_a_board_of_one_letter(self):
        # A search that keeps finished words and prefixes repeats millions of walks here.
        words = ["a" * n for n in range(10, 0, -1)]
        self.assertEqual(find_words(["a" * 12] * 12, words), words)

    def test_word_whose_prefix_returns_to_the_start(self):
        # abab goes around the square, and ababa would have to end on its first cell.
        words = ["ababa", "abab", "abba", "aba", "baba", "bab"]
        self.assertEqual(find_words(["ab", "ba"], words), ["abab", "aba", "baba", "bab"])
        # The middle a is free again after the first start fails.
        self.assertEqual(find_words(["bac"], ["bab", "cab", "bac"]), ["cab", "bac"])

    def test_empty_list(self):
        self.assertEqual(find_words(NOTE, []), [])

    def test_one_shot_iterable_of_words(self):
        self.assertEqual(find_words(NOTE, iter(["PINE", "NON", "NOTE"])), ["PINE", "NOTE"])

    def test_prefixes_and_shared_cells(self):
        words = ["NOTES", "NOT", "NOTE", "N", "NO", "NOTE"]
        self.assertEqual(find_words(["NOTE"], words), ["NOT", "NOTE", "N", "NO"])

    def test_word_that_only_a_later_start_completes(self):
        self.assertEqual(find_words(["ABXABC"], ["AB", "ABC"]), ["AB", "ABC"])


class ValidationTests(unittest.TestCase):
    def test_bad_boards(self):
        bad = [
            [], [""], [[]], "ABC", ["AB", "A"], ["A", "AB"],
            [["AB"]], [[""]], [[1]], [["A", None]],
            None, 5, [5], [None], ["A", None],
        ]
        for board in bad:
            with self.subTest(board=board):
                with self.assertRaises(ValueError):
                    word_exists(board, "A")
                with self.assertRaises(ValueError):
                    find_word_path(board, "A")
                with self.assertRaises(ValueError):
                    find_words(board, ["A"])

    def test_bad_words(self):
        for word in ("", None, 5, ["A"]):
            with self.subTest(word=word):
                with self.assertRaises(ValueError):
                    word_exists(["A"], word)
                with self.assertRaises(ValueError):
                    find_word_path(["A"], word)
                with self.assertRaises(ValueError):
                    find_words(["A"], ["A", word])
        with self.assertRaises(ValueError):
            find_words(["A"], "A")


class ExhaustiveTests(unittest.TestCase):
    def test_every_small_two_letter_board(self):
        words = ["".join(w) for n in range(1, 7) for w in itertools.product("AB", repeat=n)]
        for cells in itertools.product("AB", repeat=6):
            text = "".join(cells)
            for board in ([text[:3], text[3:]], [text[:2], text[2:4], text[4:]]):
                best = brute_force(board, 6)
                self.assertEqual(find_words(board, words), [w for w in words if w in best])
                for word in words:
                    self.assertIs(word_exists(board, word), word in best, (board, word))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(13)
        hits = misses = 0
        for _ in range(250):
            rows, cols = rng.randint(1, 3), rng.randint(1, 4)
            letters = "ABC"[: rng.randint(1, 3)]
            board = [
                "".join(rng.choice(letters) for _ in range(cols))
                for _ in range(rows)
            ]
            best = brute_force(board, 6)
            words = [
                "".join(rng.choice(letters) for _ in range(rng.randint(1, 6)))
                for _ in range(12)
            ]
            for word in words:
                self.assertIs(word_exists(board, word), word in best, (board, word))
                self.assertEqual(
                    find_word_path(board, word), best.get(word), (board, word)
                )
                hits += word in best
                misses += word not in best
            expected = [w for w in dict.fromkeys(words) if w in best]
            self.assertEqual(find_words(board, words), expected, (board, words))
        self.assertGreater(hits, 200)
        self.assertGreater(misses, 200)


if __name__ == "__main__":
    unittest.main()
