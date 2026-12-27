import random
import unittest

from solution import (
    find_starts,
    find_starts_with_gaps,
    find_words,
    word_on_line,
    word_on_line_with_gaps,
    word_on_path,
)

SOURCE_GRID = ["ABCD", "EFGH", "IJKL"]
STEPS = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]


def brute_starts(grid, word, max_gap=0):
    """Try every start, direction and gap choice. None means any gap."""
    rows, cols = len(grid), len(grid[0])
    limit = max(rows, cols) if max_gap is None else max_gap

    def reads(r, c, dr, dc, k):
        if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] != word[k]:
            return False
        if k == len(word) - 1:
            return True
        return any(
            reads(r + dr * s, c + dc * s, dr, dc, k + 1)
            for s in range(1, limit + 2)
        )

    return [
        (r, c)
        for r in range(rows)
        for c in range(cols)
        if any(reads(r, c, dr, dc, 0) for dr, dc in STEPS)
    ]


def brute_path(grid, word):
    rows, cols = len(grid), len(grid[0])

    def walk(r, c, k, used):
        if not (0 <= r < rows and 0 <= c < cols) or (r, c) in used:
            return False
        if grid[r][c] != word[k]:
            return False
        if k == len(word) - 1:
            return True
        used = used | {(r, c)}
        return any(
            walk(r + dr, c + dc, k + 1, used)
            for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
        )

    return any(
        walk(r, c, 0, frozenset()) for r in range(rows) for c in range(cols)
    )


def random_grid(rng, letters, biggest):
    rows, cols = rng.randint(1, biggest), rng.randint(1, biggest)
    return ["".join(rng.choice(letters) for _ in range(cols)) for _ in range(rows)]


class SourceExamples(unittest.TestCase):
    def test_word_that_needs_a_turn(self):
        self.assertFalse(word_on_line(SOURCE_GRID, "ABF"))

    def test_source_example_with_wrong_answer(self):
        # The source says True, but F to G to K turns. See solution.md.
        self.assertFalse(word_on_line(SOURCE_GRID, "FGK"))
        self.assertTrue(word_on_path(SOURCE_GRID, "FGK"))

    def test_uber_with_single_gaps(self):
        self.assertTrue(word_on_line_with_gaps(["u_b_e_r"], "uber"))
        self.assertFalse(word_on_line(["u_b_e_r"], "uber"))

    def test_turning_path_examples(self):
        board = ["ABCE", "SFCS", "ADEE"]
        self.assertTrue(word_on_path(board, "ABCCED"))
        self.assertFalse(word_on_path(board, "ABCB"))


class BaseProblem(unittest.TestCase):
    def test_all_eight_directions(self):
        cases = {
            "FGH": (1, 1), "HGF": (1, 3), "BFJ": (0, 1), "JFB": (2, 1),
            "AFK": (0, 0), "KFA": (2, 2), "DGJ": (0, 3), "JGD": (2, 1),
        }
        for word, start in cases.items():
            with self.subTest(word=word):
                self.assertTrue(word_on_line(SOURCE_GRID, word))
                self.assertEqual(find_starts(SOURCE_GRID, word), [start])

    def test_no_wrap_around(self):
        self.assertFalse(word_on_line(SOURCE_GRID, "CDA"))
        self.assertFalse(word_on_line(SOURCE_GRID, "DE"))
        self.assertFalse(word_on_line(SOURCE_GRID, "EIA"))

    def test_one_character_word(self):
        self.assertTrue(word_on_line(["Q"], "Q"))
        self.assertFalse(word_on_line(["Q"], "R"))
        self.assertEqual(find_starts(["ABA", "BBA"], "A"), [(0, 0), (0, 2), (1, 2)])

    def test_word_length_against_grid(self):
        self.assertTrue(word_on_line(SOURCE_GRID, "ABCD"))
        self.assertFalse(word_on_line(SOURCE_GRID, "ABCDE"))
        self.assertFalse(word_on_line(["AA", "AA"], "AAA"))

    def test_palindrome_lists_both_ends(self):
        self.assertEqual(find_starts(["ABA"], "ABA"), [(0, 0), (0, 2)])

    def test_overlapping_matches(self):
        self.assertEqual(
            find_starts(["ABABA"], "ABA"), [(0, 0), (0, 2), (0, 4)]
        )

    def test_restart_inside_a_partial_match(self):
        self.assertEqual(find_starts(["AABAABAAB" + "C"], "AABAABC"), [(0, 3)])

    def test_start_listed_once(self):
        self.assertEqual(find_starts(["AB", "BB"], "AB"), [(0, 0)])

    def test_single_row_and_single_column(self):
        self.assertEqual(find_starts(["XCAT"], "TAC"), [(0, 3)])
        self.assertEqual(find_starts(["X", "C", "A", "T"], "CAT"), [(1, 0)])

    def test_long_word_in_a_narrow_grid(self):
        # The word fits only along the longer side, at its last possible start.
        grid = ["XX", "XA", "XB", "XC"]
        self.assertEqual(find_starts(grid, "ABC"), [(1, 1)])
        self.assertEqual(find_starts(grid, "XABC"), [(0, 1)])
        self.assertEqual(find_starts(grid, "CBAXX"), [])

    def test_combining_mark_and_wide_digit_are_exact(self):
        self.assertFalse(word_on_line(["e\u0301"], "\u00e9"))
        self.assertTrue(word_on_line(["e\u0301"], "\u0301e"))
        self.assertFalse(word_on_line(["\u0661"], "1"))

    def test_match_does_not_join_two_lines(self):
        self.assertFalse(word_on_line(["XXC", "ATX"], "CAT"))

    def test_case_and_other_characters(self):
        self.assertFalse(word_on_line(["cat"], "CAT"))
        self.assertTrue(word_on_line([["é", " ", "7"]], "7 é"))

    def test_list_rows_and_unchanged_input(self):
        grid = [["A", "B"], ["C", "D"]]
        self.assertTrue(word_on_line(grid, "AD"))
        self.assertEqual(grid, [["A", "B"], ["C", "D"]])

    def test_largest_size_with_repeated_letters(self):
        grid = ["A" * 200] * 200
        self.assertFalse(word_on_line(grid, "A" * 199 + "B"))
        grid = ["A" * 200] * 199 + ["A" * 199 + "B"]
        self.assertEqual(
            find_starts(grid, "A" * 199 + "B"), [(0, 0), (0, 199), (199, 0)]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(1500):
            grid = random_grid(rng, "AB", 5)
            word = "".join(rng.choice("AB") for _ in range(rng.randint(1, 5)))
            expected = brute_starts(grid, word)
            self.assertEqual(find_starts(grid, word), expected, (grid, word))
            self.assertEqual(word_on_line(grid, word), bool(expected))


class Gaps(unittest.TestCase):
    def test_any_gap_size_and_order(self):
        self.assertTrue(word_on_line_with_gaps(["uxxbeyr"], "uber"))
        self.assertTrue(word_on_line_with_gaps(["uber"], "uber"))
        self.assertTrue(word_on_line_with_gaps(["r_e_b_u"], "uber"))
        self.assertFalse(word_on_line_with_gaps(["ubre"], "uber"))

    def test_diagonal_with_gaps(self):
        self.assertEqual(
            find_starts_with_gaps(["u....", ".....", "..b..", "...e.", "....r"], "uber"),
            [(0, 0)],
        )

    def test_all_starts(self):
        self.assertEqual(
            find_starts_with_gaps(["uubxeru"], "uber"), [(0, 0), (0, 1)]
        )

    def test_one_cell_cannot_serve_two_letters(self):
        self.assertFalse(word_on_line_with_gaps(["xax"], "aa"))
        self.assertEqual(find_starts_with_gaps(["axa"], "aa"), [(0, 0), (0, 2)])

    def test_gap_limit_boundary(self):
        self.assertTrue(word_on_line_with_gaps(["a..b"], "ab", 2))
        self.assertFalse(word_on_line_with_gaps(["a..b"], "ab", 1))

    def test_limit_needs_the_later_copy(self):
        # The first b is too far from c, but the second one is close enough.
        self.assertTrue(word_on_line_with_gaps(["abb.c"], "abc", 1))
        self.assertFalse(word_on_line_with_gaps(["ab..c"], "abc", 1))

    def test_bad_limit(self):
        for bad in (-1, 1.5, "1", True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                word_on_line_with_gaps(["ab"], "ab", bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                find_starts_with_gaps(["ab"], "ab", bad)

    def test_random_against_brute_force(self):
        rng = random.Random(4600)
        for _ in range(1200):
            grid = random_grid(rng, "AB.", 5)
            word = "".join(rng.choice("AB") for _ in range(rng.randint(1, 4)))
            for limit in (None, 0, 1, 2):
                expected = brute_starts(grid, word, limit)
                context = (grid, word, limit)
                self.assertEqual(
                    find_starts_with_gaps(grid, word, limit), expected, context
                )
                self.assertEqual(
                    word_on_line_with_gaps(grid, word, limit), bool(expected), context
                )


class Turns(unittest.TestCase):
    def test_no_diagonal_and_no_reuse(self):
        self.assertFalse(word_on_path(SOURCE_GRID, "AF"))
        self.assertFalse(word_on_path(["AB"], "ABA"))

    def test_word_longer_than_recursion_limit(self):
        self.assertTrue(word_on_path(["A" * 3000], "A" * 3000))
        self.assertFalse(word_on_path(["A" * 5], "A" * 6))

    def test_random_against_brute_force(self):
        rng = random.Random(79)
        for _ in range(600):
            grid = random_grid(rng, "AB", 4)
            word = "".join(rng.choice("AB") for _ in range(rng.randint(1, 6)))
            self.assertEqual(
                word_on_path(grid, word), brute_path(grid, word), (grid, word)
            )


class ManyWords(unittest.TestCase):
    def test_order_repeats_and_shared_prefixes(self):
        words = ["KG", "ABF", "AB", "ABCD", "KG", "ABC", "LGB"]
        self.assertEqual(
            find_words(SOURCE_GRID, words), ["KG", "AB", "ABCD", "ABC", "LGB"]
        )

    def test_empty_list_and_generator(self):
        self.assertEqual(find_words(SOURCE_GRID, []), [])
        self.assertEqual(find_words(SOURCE_GRID, (w for w in ["EA"])), ["EA"])

    def test_bad_words(self):
        for bad in ("AB", [""], ["A", 3]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                find_words(SOURCE_GRID, bad)

    def test_random_against_one_word_brute_force(self):
        rng = random.Random(212)
        for _ in range(300):
            grid = random_grid(rng, "ABC", 5)
            words = [
                "".join(rng.choice("ABC") for _ in range(rng.randint(1, 5)))
                for _ in range(6)
            ]
            expected = [w for w in dict.fromkeys(words) if brute_starts(grid, w)]
            self.assertEqual(find_words(grid, words), expected)


class BadInput(unittest.TestCase):
    def test_every_function_rejects_bad_grids_and_words(self):
        functions = [
            word_on_line, find_starts, word_on_line_with_gaps,
            find_starts_with_gaps, word_on_path,
        ]
        bad_grids = [
            [], [""], "ABC", ["AB", "A"], ["A", "AB"], [["AB"]], [[1]],
            None, 5, [5], [None], ["A", None],
        ]
        for function in functions:
            for grid in bad_grids:
                with self.subTest(function=function.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid, "A")
            for word in ("", None, ["A"]):
                with self.subTest(function=function.__name__, word=word):
                    with self.assertRaises(ValueError):
                        function(["A"], word)
        for grid in bad_grids:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                find_words(grid, ["A"])


if __name__ == "__main__":
    unittest.main()
