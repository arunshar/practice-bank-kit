"""Tests for b061. The reference answers come from trying every choice of rows."""
import random
import unittest
from collections import Counter
from itertools import product

from solution import (
    count_word_squares,
    first_word_squares,
    is_word_square,
    word_rectangles,
    word_squares,
    word_squares_mixed_lengths,
    word_squares_no_reuse,
    word_squares_with_top,
)

ONE_LIST_FUNCTIONS = {
    "word_squares": word_squares,
    "word_squares_no_reuse": word_squares_no_reuse,
    "count_word_squares": count_word_squares,
    "first_word_squares": lambda words: first_word_squares(words, 5),
    "word_squares_with_top": lambda words: word_squares_with_top(words, "ab"),
    "word_rectangles rows": lambda words: word_rectangles(words, ["ab"]),
    "word_rectangles columns": lambda words: word_rectangles(["ab"], words),
}


def columns_of(rows):
    return ["".join(column) for column in zip(*rows)]


def brute_squares(words):
    """Try every ordered choice of L rows, in dictionary order."""
    distinct = sorted(set(words))
    if not distinct:
        return []
    picks = product(distinct, repeat=len(distinct[0]))
    return [list(rows) for rows in picks if columns_of(rows) == list(rows)]


def brute_no_reuse(words):
    supply = Counter(words)
    return [sq for sq in brute_squares(words) if not Counter(sq) - supply]


def brute_rectangles(row_words, column_words):
    if not row_words or not column_words:
        return []
    allowed = set(column_words)
    picks = product(sorted(set(row_words)), repeat=len(column_words[0]))
    return [list(rows) for rows in picks if set(columns_of(rows)) <= allowed]


def all_words(letters, length):
    return ["".join(p) for p in product(letters, repeat=length)]


def one_mark_words(letters, length):
    """Return the words that differ from 'aaa...' in at most one place."""
    words = {"a" * length}
    for place in range(length):
        for letter in letters:
            words.add("a" * place + letter + "a" * (length - place - 1))
    return sorted(words)


def random_words(rng, letters, length, most):
    size = rng.randint(0, most)
    return ["".join(rng.choice(letters) for _ in range(length)) for _ in range(size)]


class BaseExamples(unittest.TestCase):
    def test_three_letter_words(self):
        self.assertEqual(
            word_squares(["ten", "cat", "ate", "are"]),
            [["cat", "are", "ten"], ["cat", "ate", "ten"]],
        )

    def test_two_letter_words(self):
        self.assertEqual(
            word_squares(["ab", "ba", "aa"]),
            [["aa", "aa"], ["aa", "ab"], ["ab", "ba"], ["ba", "aa"], ["ba", "ab"]],
        )

    def test_one_word_fills_every_row(self):
        self.assertEqual(word_squares(["zzz"]), [["zzz", "zzz", "zzz"]])

    def test_no_square(self):
        self.assertEqual(word_squares(["abc", "def"]), [])

    def test_one_letter_words(self):
        self.assertEqual(word_squares(["b", "a"]), [["a"], ["b"]])

    def test_empty_list(self):
        self.assertEqual(word_squares([]), [])


class BaseEdges(unittest.TestCase):
    def test_repeated_input_word_gives_no_repeated_square(self):
        self.assertEqual(word_squares(["zz", "zz"]), [["zz", "zz"]])

    def test_last_column_is_checked(self):
        # Rows "ab" then "b?" need a word that starts with b.
        self.assertEqual(word_squares(["ab"]), [])

    def test_case_and_other_alphabets(self):
        self.assertEqual(word_squares(["ab", "Bc"]), [])
        self.assertEqual(word_squares(["é1", "1-"]), [["é1", "1-"]])

    def test_digit_characters_from_two_scripts_stay_different(self):
        # Both characters read as the digit 2, but they are not the same character.
        arabic_two = "\u0662"
        # Only one order works, because no word starts with the ordinary digit 2.
        other = arabic_two + "1"
        self.assertEqual(word_squares(["12", other]), [[other, "12"]])
        self.assertEqual(word_squares(["12", "21"]), [["12", "21"], ["21", "12"]])

    def test_every_word_of_a_small_alphabet(self):
        # Only the 6 cells on or above the diagonal are free.
        squares = word_squares(all_words("ab", 3))
        self.assertEqual(len(squares), 2**6)
        self.assertEqual(len({tuple(sq) for sq in squares}), 2**6)

    def test_long_words_pass_the_recursion_limit(self):
        word = "a" * 1200
        squares = word_squares([word])
        self.assertEqual(len(squares), 1)
        self.assertEqual(squares[0], [word] * 1200)

    def test_input_is_not_changed_and_any_iterable_works(self):
        words = ["ba", "ab", "aa"]
        word_squares(words)
        word_squares_no_reuse(words)
        self.assertEqual(words, ["ba", "ab", "aa"])
        self.assertEqual(word_squares(iter(words)), word_squares(words))

    def test_look_ahead_keeps_a_large_dead_end_small(self):
        # Every word ends in z and no word starts with z, so the last row never fits.
        # Without the look-ahead the search would place 8**10 groups of four rows.
        words = [word + "z" for word in all_words("abcdefgh", 4)]
        self.assertEqual(word_squares(words), [])


class BadInput(unittest.TestCase):
    def test_bad_word_lists(self):
        bad = ["ab", None, 7, ["ab", "abc"], ["abc", "ab"], ["ab", ""], [""], ["ab", 3]]
        for name, function in ONE_LIST_FUNCTIONS.items():
            for words in bad:
                with self.subTest(function=name, words=words):
                    with self.assertRaises(ValueError):
                        function(words)

    def test_bad_words_with_mixed_lengths(self):
        for words in ["ab", None, ["a", ""], ["a", 3]]:
            with self.subTest(words=words), self.assertRaises(ValueError):
                word_squares_mixed_lengths(words)

    def test_bad_limit(self):
        for limit in [-1, 1.0, True, None, "2"]:
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                first_word_squares(["aa"], limit)

    def test_bad_top(self):
        for top in ["", None, 5]:
            with self.subTest(top=top), self.assertRaises(ValueError):
                word_squares_with_top(["aa"], top)

    def test_bad_rows(self):
        for rows in ["ab", None, ["a", 1]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                is_word_square(rows)


class Variants(unittest.TestCase):
    def test_no_reuse(self):
        self.assertEqual(
            word_squares_no_reuse(["ab", "ba", "aa"]),
            [["aa", "ab"], ["ab", "ba"], ["ba", "aa"], ["ba", "ab"]],
        )
        self.assertEqual(word_squares_no_reuse(["zz"]), [])
        self.assertEqual(word_squares_no_reuse(["zz", "zz"]), [["zz", "zz"]])
        self.assertEqual(word_squares_no_reuse(["zzz", "zzz"]), [])
        self.assertEqual(word_squares_no_reuse([]), [])

    def test_rectangles(self):
        self.assertEqual(
            word_rectangles(["cat", "one"], ["co", "an", "te"]), [["cat", "one"]]
        )
        self.assertEqual(word_rectangles(["cat"], ["c", "a", "t"]), [["cat"]])
        self.assertEqual(word_rectangles(["c", "a", "t"], ["cat"]), [["c", "a", "t"]])
        self.assertEqual(word_rectangles(["cat"], ["c", "a"]), [])
        self.assertEqual(word_rectangles([], ["ab"]), [])
        self.assertEqual(word_rectangles(["ab"], []), [])

    def test_double_square_can_differ_across_and_down(self):
        words = ["ab", "cd", "ac", "bd"]
        self.assertEqual(word_squares(words), [["ab", "bd"], ["ac", "cd"]])
        self.assertEqual(
            word_rectangles(words, words),
            [["ab", "bd"], ["ab", "cd"], ["ac", "bd"], ["ac", "cd"]],
        )

    def test_mixed_lengths(self):
        words = ["ten", "a", "cat", "aa", "are"]
        self.assertEqual(
            word_squares_mixed_lengths(words),
            [["a"], ["aa", "aa"], ["cat", "are", "ten"]],
        )
        self.assertEqual(word_squares_mixed_lengths([]), [])

    def test_fixed_top(self):
        words = ["ab", "ba", "aa"]
        self.assertEqual(
            word_squares_with_top(words, "ba"), [["ba", "aa"], ["ba", "ab"]]
        )
        self.assertEqual(word_squares_with_top(words, "bb"), [])
        self.assertEqual(word_squares_with_top(words, "abc"), [])
        self.assertEqual(word_squares_with_top([], "ab"), [])

    def test_limit(self):
        words = ["ab", "ba", "aa"]
        self.assertEqual(first_word_squares(words, 0), [])
        self.assertEqual(first_word_squares(words, 2), [["aa", "aa"], ["aa", "ab"]])
        self.assertEqual(first_word_squares(words, 99), word_squares(words))

    def test_limit_far_above_the_total(self):
        # itertools.islice rejects a stop value above sys.maxsize.
        self.assertEqual(first_word_squares(["zz"], 10**30), [["zz", "zz"]])

    def test_limit_stops_early(self):
        # The full answer has 3**21 squares, so the search must stop on its own.
        words = all_words("abc", 6)
        self.assertEqual(first_word_squares(words, 1), [["aaaaaa"] * 6])

    def test_count(self):
        self.assertEqual(count_word_squares([]), 0)
        self.assertEqual(count_word_squares(["abc", "def"]), 0)
        self.assertEqual(count_word_squares(["zz", "zz"]), 1)
        self.assertEqual(count_word_squares(all_words("ab", 4)), 2**10)

    def test_count_on_a_family_with_a_known_total(self):
        # Row i is plain, has a mark on the diagonal, or shares a mark with one row j.
        letters, side = "abc", 8
        totals = [1, len(letters)]
        for n in range(2, side + 1):
            shared = (n - 1) * (len(letters) - 1) * totals[n - 2]
            totals.append(len(letters) * totals[n - 1] + shared)
        self.assertEqual(count_word_squares(one_mark_words(letters, side)), totals[side])
        self.assertEqual(len(word_squares(one_mark_words(letters, 4))), totals[4])

    def test_is_word_square(self):
        good = [[], ["a"], ["cat", "are", "ten"], ["abc", "bd", "c"], ["ab", "b"], ["a", ""]]
        bad = [["ab"], ["ab", "cd"], ["abc", "b", "c", "d"], ["ab", "ba", "a"], ["a", "b"], ["", "a"]]
        for rows in good:
            with self.subTest(rows=rows):
                self.assertTrue(is_word_square(rows))
        for rows in bad:
            with self.subTest(rows=rows):
                self.assertFalse(is_word_square(rows))


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(61)
        non_empty = 0
        for _ in range(500):
            length = rng.randint(1, 4)
            letters = "abc"[: rng.randint(1, 3)]
            words = random_words(rng, letters, length, 9 if length < 4 else 7)
            expected = brute_squares(words)
            non_empty += bool(expected)
            with self.subTest(words=words):
                self.assertEqual(word_squares(words), expected)
                self.assertEqual(word_squares_no_reuse(words), brute_no_reuse(words))
                self.assertEqual(count_word_squares(words), len(expected))
                limit = rng.randint(0, len(expected) + 1)
                self.assertEqual(first_word_squares(words, limit), expected[:limit])
                top = rng.choice(words) if words else "a" * length
                self.assertEqual(
                    word_squares_with_top(words, top),
                    [sq for sq in expected if sq[0] == top],
                )
                for square in expected:
                    self.assertTrue(is_word_square(square))
        self.assertGreater(non_empty, 100)

    def test_rectangles_against_brute_force(self):
        rng = random.Random(62)
        non_empty = 0
        for _ in range(500):
            width, height = rng.randint(1, 4), rng.randint(1, 4)
            rows = random_words(rng, "ab", width, 6)
            columns = random_words(rng, "ab", height, 6)
            expected = brute_rectangles(rows, columns)
            non_empty += bool(expected)
            with self.subTest(rows=rows, columns=columns):
                self.assertEqual(word_rectangles(rows, columns), expected)
        self.assertGreater(non_empty, 100)

    def test_mixed_lengths_against_brute_force(self):
        rng = random.Random(63)
        for _ in range(200):
            words = [w for size in (1, 2, 3) for w in random_words(rng, "ab", size, 4)]
            rng.shuffle(words)
            expected = []
            for size in (1, 2, 3):
                expected += brute_squares([w for w in words if len(w) == size])
            with self.subTest(words=words):
                self.assertEqual(word_squares_mixed_lengths(words), expected)

    def test_is_word_square_against_its_definition(self):
        rng = random.Random(64)
        seen = Counter()
        for _ in range(3000):
            rows = ["".join(rng.choice("ab") for _ in range(rng.randint(0, 3)))
                    for _ in range(rng.randint(0, 3))]
            size = max([len(rows), *map(len, rows)])
            grid = [[" "] * size for _ in range(size)]
            for r, row in enumerate(rows):
                grid[r][: len(row)] = row
            expected = grid == [list(column) for column in zip(*grid)]
            seen[expected] += 1
            with self.subTest(rows=rows):
                self.assertEqual(is_word_square(rows), expected)
        self.assertGreater(min(seen.values()), 100)


if __name__ == "__main__":
    unittest.main()
