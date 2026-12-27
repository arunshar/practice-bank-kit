"""Tests for f060. The brute force lists every path without using the words."""

import copy
import random
import time
import unittest

from solution import find_word_paths, find_words, word_exists


def all_strings(board):
    """Return every string that some path on a tiny board spells."""
    rows, cols = len(board), len(board[0])
    strings = set()

    def extend(row, col, used, text):
        text += board[row][col]
        used = used | {(row, col)}
        strings.add(text)
        for r in range(rows):
            for c in range(cols):
                if abs(r - row) + abs(c - col) == 1 and (r, c) not in used:
                    extend(r, c, used, text)

    for row in range(rows):
        for col in range(cols):
            extend(row, col, frozenset(), "")
    return strings


def snake_board(rows, cols):
    """Return a board of distinct characters and the word of its full snake."""
    board = [[chr(0x4E00 + r * cols + c) for c in range(cols)] for r in range(rows)]
    word = ""
    for r in range(rows):
        word += "".join(board[r] if r % 2 == 0 else reversed(board[r]))
    return board, word


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        words = ["TEAR", "REST", "RUN", "TREE", "ROT", "NET", "TEAR"]
        self.assertEqual(
            find_words(["TEAR", "SRUN", "POTE"], words),
            ["TEAR", "RUN", "ROT", "NET"],
        )

    def test_example_2_no_reuse(self):
        self.assertEqual(find_words(["AB"], ["ABA", "BA", "AB"]), ["BA", "AB"])

    def test_example_3_no_diagonal(self):
        self.assertEqual(
            find_words(["AB", "CD"], ["AD", "ABDC", "BC"]), ["ABDC"]
        )

    def test_example_4_duplicate_paths(self):
        self.assertEqual(
            find_words(["AA", "AA"], ["AAAA", "AA", "AAAAA"]), ["AAAA", "AA"]
        )


class EdgeTests(unittest.TestCase):
    def test_single_cell(self):
        self.assertEqual(find_words(["Q"], ["Q", "QQ", "R"]), ["Q"])

    def test_empty_word_list(self):
        self.assertEqual(find_words(["AB"], []), [])
        self.assertEqual(find_word_paths(["AB"], []), {})

    def test_no_word_found(self):
        self.assertEqual(find_words(["AB"], ["C", "AC"]), [])

    def test_prefix_words_in_both_orders(self):
        board = ["CARTS"]
        self.assertEqual(
            find_words(board, ["CAR", "CART", "CARTS", "C"]),
            ["CAR", "CART", "CARTS", "C"],
        )
        self.assertEqual(
            find_words(board, ["CARTS", "C", "CART", "CAR"]),
            ["CARTS", "C", "CART", "CAR"],
        )

    def test_prefix_found_but_longer_word_missing(self):
        self.assertEqual(find_words(["CAB", "XXT"], ["CAT", "CA"]), ["CA"])

    def test_longer_word_only_from_a_later_start(self):
        # The first A spells AB only. The second A also spells ABC.
        self.assertEqual(find_words(["ABXABC"], ["AB", "ABC"]), ["AB", "ABC"])

    def test_no_wrap_around(self):
        self.assertEqual(find_words(["ABC"], ["CA", "AC"]), [])
        self.assertEqual(find_words(["A", "B", "C"], ["CA", "AC", "CBA"]), ["CBA"])

    def test_all_four_directions(self):
        board = ["xUx", "LMR", "xDx"]
        words = ["MU", "MD", "ML", "MR", "Mx"]
        self.assertEqual(find_words(board, words), ["MU", "MD", "ML", "MR"])

    def test_exact_characters(self):
        self.assertEqual(find_words(["aB", "é7"], ["ab", "aB", "aé7", "A"]), ["aB", "aé7"])

    def test_words_share_cells(self):
        self.assertEqual(find_words(["AB"], ["A", "B", "AB", "BA"]), ["A", "B", "AB", "BA"])

    def test_inputs_are_unchanged(self):
        board = [list("TEAR"), list("SRUN")]
        words = ["TEAR", "RUN", "NOPE", "RUN"]
        before = copy.deepcopy((board, words))
        find_words(board, words)
        find_word_paths(board, words)
        word_exists(board, "RUN")
        self.assertEqual((board, words), before)

    def test_words_from_a_generator(self):
        # The words are needed twice, so a generator must not be used up early.
        self.assertEqual(find_words(["AB"], (w for w in ["BA", "C", "A"])), ["BA", "A"])
        self.assertEqual(find_word_paths(["AB"], iter(["B"])), {"B": [(0, 1)]})

    def test_digits_of_other_scripts(self):
        words = ["12", "\uff11\uff12", "\u0661"]
        self.assertEqual(find_words(["\uff11\uff12"], words), ["\uff11\uff12"])

    def test_found_branch_does_not_hide_its_siblings(self):
        # ABC is found first. The words that share AB must still be found later.
        board = ["CBA", "XXB", "XXD"]
        self.assertEqual(find_words(board, ["ABD", "ABC", "ABX"]), ["ABD", "ABC", "ABX"])

    def test_dead_end_gives_its_cells_back(self):
        # Going down first uses both B cells and misses D. Going right first
        # needs the lower B again, so the dead end must have released it.
        self.assertEqual(find_words(["ABX", "BCX", "DXX"], ["ABCBD"]), ["ABCBD"])

    def test_repeated_letters_need_enough_cells(self):
        self.assertEqual(
            find_words(["AAB"], ["AAB", "ABA", "BAA", "AABA", "BB"]), ["AAB", "BAA"]
        )

    def test_repeated_calls_agree(self):
        board, words = ["AB", "BA"], ["ABAB", "BB", "AB"]
        self.assertEqual(find_words(board, words), find_words(board, words))


class ErrorTests(unittest.TestCase):
    def test_bad_boards(self):
        for board in ([], [""], [[]], ["AB", "C"], ["A", "BC"], [["AB"]], [[""]], [[1]]):
            with self.subTest(board=board):
                with self.assertRaises(ValueError):
                    find_words(board, ["A"])
                with self.assertRaises(ValueError):
                    find_words(board, [])
                with self.assertRaises(ValueError):
                    word_exists(board, "A")
                with self.assertRaises(ValueError):
                    find_word_paths(board, ["A"])

    def test_bad_words(self):
        for words in ([""], ["A", ""], [None], [7], "A"):
            with self.subTest(words=words):
                with self.assertRaises(ValueError):
                    find_words(["A"], words)
                with self.assertRaises(ValueError):
                    find_word_paths(["A"], words)
        with self.assertRaises(ValueError):
            word_exists(["A"], "")


class VariantTests(unittest.TestCase):
    def check_path(self, board, word, path):
        self.assertEqual("".join(board[r][c] for r, c in path), word)
        self.assertEqual(len(set(path)), len(path))
        for r, c in path:
            self.assertTrue(0 <= r < len(board) and 0 <= c < len(board[0]))
        for (r1, c1), (r2, c2) in zip(path, path[1:]):
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)

    def test_word_exists(self):
        board = ["TEAR", "SRUN", "POTE"]
        self.assertIs(word_exists(board, "NET"), True)
        self.assertIs(word_exists(board, "REST"), False)
        self.assertIs(word_exists(["AB"], "ABA"), False)

    def test_paths_on_a_fixed_board(self):
        board = ["TEAR", "SRUN", "POTE"]
        paths = find_word_paths(board, ["ROT", "TREE", "NET"])
        self.assertEqual(
            paths, {"ROT": [(1, 1), (2, 1), (2, 2)], "NET": [(1, 3), (2, 3), (2, 2)]}
        )
        self.assertEqual(list(paths), ["ROT", "NET"])

    def test_random_against_brute_force(self):
        rng = random.Random(25)
        for trial in range(400):
            rows, cols = rng.randint(1, 3), rng.randint(1, 3)
            letters = "ABCD"[: rng.randint(1, 4)]
            board = ["".join(rng.choices(letters, k=cols)) for _ in range(rows)]
            strings = all_strings(board)
            present = sorted(strings)
            words = [
                "".join(rng.choices(letters, k=rng.randint(1, rows * cols + 1)))
                for _ in range(rng.randint(0, 15))
            ]
            words += rng.choices(present, k=rng.randint(0, 10))
            rng.shuffle(words)
            expected = [w for w in dict.fromkeys(words) if w in strings]
            with self.subTest(trial=trial, board=board, words=words):
                self.assertEqual(find_words(board, words), expected)
                paths = find_word_paths(board, words)
                self.assertEqual(list(paths), expected)
                for word, path in paths.items():
                    self.check_path(board, word, path)
                for word in words[:4]:
                    self.assertIs(word_exists(board, word), word in strings)


class ScaleTests(unittest.TestCase):
    def test_word_longer_than_the_recursion_limit(self):
        board, word = snake_board(50, 60)
        self.assertEqual(len(word), 3000)
        self.assertEqual(find_words(board, [word, word + "A"]), [word])

    def test_large_word_list(self):
        # The usual limits: a 12 by 12 board and 30,000 words of up to 10 letters.
        rng = random.Random(212)
        board = ["".join(rng.choices("ABCDEF", k=12)) for _ in range(12)]
        words = [
            "".join(rng.choices("ABCDEF", k=rng.randint(6, 10))) for _ in range(30000)
        ]
        started = time.perf_counter()
        result = find_words(board, words)
        self.assertLess(time.perf_counter() - started, 5.0)
        self.assertTrue(result)

    def test_uniform_board(self):
        words = ["A" * k for k in range(1, 13)]
        started = time.perf_counter()
        self.assertEqual(find_words(["A" * 12] * 12, words), words)
        self.assertLess(time.perf_counter() - started, 2.0)


if __name__ == "__main__":
    unittest.main()
