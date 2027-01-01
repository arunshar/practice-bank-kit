"""Tests for b076. Run: practicebank test b076 --target solution"""
import random
import time
import unittest

from solution import (
    findWords,
    find_word_paths,
    find_words_with_reuse,
    words_worth_searching,
)

MAIN_BOARD = ["tree", "sapo", "lend"]
MAIN_WORDS = ["tree", "lend", "ape", "pond", "para", "rap", "tree"]


def touching(a, b, diagonal):
    """Independent neighbor rule based on distances."""
    rows, cols = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(rows, cols) == 1 if diagonal else rows + cols == 1


def brute_force_strings(board, longest, diagonal, reuse):
    """Every string that some trace of at most `longest` cells spells, by full enumeration."""
    cells = [(r, c) for r in range(len(board)) for c in range(len(board[0]))]
    spelled = set()
    level = [[cell] for cell in cells]
    for _ in range(longest):
        spelled.update("".join(board[r][c] for r, c in path) for path in level)
        level = [
            path + [cell]
            for path in level
            for cell in cells
            if touching(path[-1], cell, diagonal) and (reuse or cell not in path)
        ]
    return spelled


def expected_words(spelled, words):
    return [word for word in dict.fromkeys(words) if word in spelled]


def random_case(rng, max_rows, max_cols, longest):
    letters = "ab" if rng.random() < 0.5 else "abc"
    rows, cols = rng.randint(1, max_rows), rng.randint(1, max_cols)
    board = ["".join(rng.choice(letters) for _ in range(cols)) for _ in range(rows)]
    words = [
        "".join(rng.choice(letters) for _ in range(rng.randint(1, longest)))
        for _ in range(rng.randint(0, 25))
    ]
    return board, words


class ReportedFormTests(unittest.TestCase):
    def test_lists_of_characters_by_keyword(self):
        # The reported signature takes a list of lists and a list of strings.
        board = [list(row) for row in MAIN_BOARD]
        self.assertEqual(findWords(board=board, words=MAIN_WORDS), ["tree", "lend", "ape", "rap"])
        self.assertEqual(board, [list(row) for row in MAIN_BOARD])

    def test_one_word_with_many_traces_is_returned_once(self):
        self.assertEqual(findWords([["a", "b"], ["b", "a"]], ["ab", "aba", "ab"]), ["ab", "aba"])


class ExampleTests(unittest.TestCase):
    def test_main_example(self):
        self.assertEqual(findWords(MAIN_BOARD, MAIN_WORDS), ["tree", "lend", "ape", "rap"])

    def test_main_example_diagonal(self):
        self.assertEqual(
            findWords(MAIN_BOARD, MAIN_WORDS, diagonal=True),
            ["tree", "lend", "ape", "pond", "rap"],
        )

    def test_main_example_reuse(self):
        self.assertEqual(
            find_words_with_reuse(MAIN_BOARD, MAIN_WORDS),
            ["tree", "lend", "ape", "para", "rap"],
        )

    def test_prefixes_and_directions(self):
        words = ["abc", "ab", "cba", "a"]
        self.assertEqual(findWords(["abc"], words), words)

    def test_board_does_not_wrap(self):
        for board in (["abc"], ["a", "b", "c"]):
            for diagonal in (False, True):
                with self.subTest(board=board, diagonal=diagonal):
                    self.assertEqual(findWords(board, ["ca", "ac"], diagonal), [])
                    self.assertEqual(find_words_with_reuse(board, ["ca", "ac"], diagonal), [])

    def test_cell_used_once(self):
        self.assertEqual(findWords(["aa"], ["aa", "aaa"]), ["aa"])


class EdgeTests(unittest.TestCase):
    def test_empty_inputs(self):
        for board in ([], [[]], [""], [[], []]):
            with self.subTest(board=board):
                self.assertEqual(findWords(board, ["a"]), [])
                self.assertEqual(find_word_paths(board, ["a"]), {})
                self.assertEqual(find_words_with_reuse(board, ["a"]), [])
                self.assertEqual(words_worth_searching(board, ["a"]), [])
        self.assertEqual(findWords(["ab"], []), [])
        self.assertEqual(find_words_with_reuse(["ab"], []), [])

    def test_single_cell(self):
        self.assertEqual(findWords(["a"], ["b", "a", "aa"]), ["a"])
        # A trace must move, so reuse does not let one cell repeat its own letter.
        self.assertEqual(find_words_with_reuse(["a"], ["a", "aa"]), ["a"])

    def test_corner_contact(self):
        board = ["ax", "yb"]
        self.assertEqual(findWords(board, ["ab"]), [])
        self.assertEqual(findWords(board, ["ab"], diagonal=True), ["ab"])
        self.assertEqual(find_words_with_reuse(board, ["ab"]), [])
        self.assertEqual(find_words_with_reuse(board, ["ab"], diagonal=True), ["ab"])

    def test_word_that_fills_the_board(self):
        self.assertEqual(findWords(["abc", "fed"], ["abcdef", "abcdefa"]), ["abcdef"])

    def test_order_follows_first_appearance(self):
        self.assertEqual(findWords(["abc"], ["c", "b", "a", "c", "b"]), ["c", "b", "a"])
        self.assertEqual(
            find_words_with_reuse(["abc"], ["c", "b", "a", "c", "b"]), ["c", "b", "a"]
        )

    def test_longer_word_after_its_prefix_was_found(self):
        # "ab" is found from the first row, and "abc" exists only from the last row.
        self.assertEqual(findWords(["abx", "xxx", "abc"], ["ab", "abc"]), ["ab", "abc"])

    def test_exact_characters(self):
        self.assertEqual(findWords(["aB1", "é. "], ["ab", "aB1", "1 .é", "AB"]), ["aB1", "1 .é"])

    def test_digits_are_compared_exactly(self):
        # The Arabic-Indic digit three and the ASCII digit three are different characters.
        self.assertEqual(findWords(["3\u0663"], ["3\u0663", "33", "\u06633"]),
                         ["3\u0663", "\u06633"])

    def test_dead_end_is_undone_before_the_right_branch(self):
        # The search tries the upper "c" first. It must undo that step and use the lower "c".
        board = ["xcx", "abd", "xcx", "xex"]
        self.assertEqual(findWords(board, ["abce", "abcd", "cbce"]), ["abce", "cbce"])
        self.assertEqual(find_word_paths(board, ["abce"])["abce"], [(1, 0), (1, 1), (2, 1), (3, 1)])

    def test_inputs_are_not_changed(self):
        board = [list("abc"), list("fed")]
        words = ["abcdef", "zz"]
        for search in (findWords, find_word_paths, find_words_with_reuse, words_worth_searching):
            search(board, words)
            self.assertEqual(board, [list("abc"), list("fed")])
            self.assertEqual(words, ["abcdef", "zz"])

    def test_words_may_be_a_generator(self):
        self.assertEqual(findWords(["ab"], (w for w in ["ba", "aa"])), ["ba"])

    def test_invalid_inputs(self):
        cases = [
            (["ab"], ["a", ""]),
            (["ab"], [None]),
            (["ab"], [["a"]]),  # a list cannot be hashed, and it must still give ValueError
            (["ab", "a"], ["a"]),
            ([[], ["a"]], ["a"]),
            ([["a", "bc"]], ["a"]),
            ([["a", ""]], ["a"]),
            ([["a", None]], ["a"]),
            ([["a", 1]], ["a"]),
            (["ab", "a"], []),
        ]
        for search in (findWords, find_word_paths, find_words_with_reuse, words_worth_searching):
            for board, words in cases:
                with self.subTest(search=search.__name__, board=board, words=words):
                    with self.assertRaises(ValueError):
                        search(board, words)


class ScaleTests(unittest.TestCase):
    def test_trace_longer_than_the_recursion_limit(self):
        letters = "ab" * 750
        for board in ([letters], list(letters)):
            self.assertEqual(findWords(board, [letters]), [letters])
        # The missing longer word keeps the search going, so a shorter strip is enough here.
        letters = "ab" * 260
        self.assertEqual(findWords([letters], [letters, letters + "a"]), [letters])
        letters = "ab" * 750
        self.assertEqual(find_words_with_reuse(["ab"], [letters, letters + "b"]), [letters])

    def test_found_words_leave_the_trie(self):
        # Every word is found from the first cell. A search that keeps finished branches would
        # repeat millions of traces from the other 899 cells. This takes about a millisecond
        # with pruning, so the limit is loose on purpose.
        words = ["a" * n for n in range(1, 11)]
        started = time.perf_counter()
        self.assertEqual(findWords(["a" * 30] * 30, words), words)
        self.assertLess(time.perf_counter() - started, 2.0)

    def test_reuse_has_no_exponential_cost(self):
        self.assertEqual(find_words_with_reuse(["aaaa"] * 4, ["a" * 300 + "b"]), [])


class PathTests(unittest.TestCase):
    def check(self, board, words, diagonal):
        paths = find_word_paths(board, words, diagonal)
        for word, path in paths.items():
            for r, c in path:
                self.assertTrue(0 <= r < len(board) and 0 <= c < len(board[0]))
            self.assertEqual("".join(board[r][c] for r, c in path), word)
            self.assertEqual(len(set(path)), len(path))
            self.assertTrue(all(touching(a, b, diagonal) for a, b in zip(path, path[1:])))
        return paths

    def test_unique_path(self):
        self.assertEqual(
            find_word_paths(MAIN_BOARD, ["lend", "pond"]),
            {"lend": [(2, 0), (2, 1), (2, 2), (2, 3)]},
        )

    def test_random_paths_are_valid(self):
        rng = random.Random(7601)
        for _ in range(300):
            board, words = random_case(rng, 4, 4, 7)
            for diagonal in (False, True):
                paths = self.check(board, words, diagonal)
                self.assertEqual(list(paths), findWords(board, words, diagonal))


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(7602)
        for _ in range(150):
            board, words = random_case(rng, 3, 3, 6)
            for diagonal in (False, True):
                longest = 4 if diagonal else 6
                kept = [word for word in words if len(word) <= longest]
                spelled = brute_force_strings(board, longest, diagonal, reuse=False)
                with self.subTest(board=board, words=kept, diagonal=diagonal):
                    answer = expected_words(spelled, kept)
                    self.assertEqual(findWords(board, kept, diagonal), answer)
                    # The filter must never drop a word that has a trace.
                    self.assertLessEqual(set(answer), set(words_worth_searching(board, kept)))

    def test_reuse_against_brute_force(self):
        rng = random.Random(7603)
        for _ in range(150):
            board, words = random_case(rng, 3, 3, 4)
            for diagonal in (False, True):
                spelled = brute_force_strings(board, 4, diagonal, reuse=True)
                with self.subTest(board=board, words=words, diagonal=diagonal):
                    self.assertEqual(
                        find_words_with_reuse(board, words, diagonal),
                        expected_words(spelled, words),
                    )


class FilterTests(unittest.TestCase):
    def test_counts(self):
        words = ["aab", "aaab", "ba", "abz", "ba"]
        self.assertEqual(words_worth_searching(["aa", "xb"], words), ["aab", "ba"])

    def test_filter_keeps_words_without_a_trace(self):
        self.assertEqual(words_worth_searching(["axb"], ["ab"]), ["ab"])


class ReviewTests(unittest.TestCase):
    def test_turned_boards_hold_the_same_words(self):
        rng = random.Random(7604)
        for _ in range(150):
            board, words = random_case(rng, 4, 4, 7)
            turned = ["".join(row) for row in zip(*board[::-1])]
            mirrored = [row[::-1] for row in board]
            for diagonal in (False, True):
                answer = findWords(board, words, diagonal)
                for other in (turned, mirrored):
                    self.assertEqual(findWords(other, words, diagonal), answer, (board, words))
                # A trace can be read backwards, so the reversed words have the same answer.
                backwards = findWords(board, [word[::-1] for word in words], diagonal)
                self.assertEqual([word[::-1] for word in backwards], answer, (board, words))

    def test_words_that_share_a_prefix_and_end_at_different_depths(self):
        # "abab" is taken first, and its branch must stay in place for "ababc" and "abad".
        board = ["abad", "baba", "cxxx"]
        words = ["ababc", "abab", "ab", "abad", "ababab", "ababcx", "ababcab", "abadc"]
        want = ["ababc", "abab", "ab", "abad", "ababab", "ababcx"]
        self.assertEqual(findWords(board, words), want)
        self.assertEqual(findWords(board, words[::-1]), want[::-1])
        spelled = brute_force_strings(board, 7, False, reuse=False)
        self.assertEqual(expected_words(spelled, words), want)


if __name__ == "__main__":
    unittest.main()
