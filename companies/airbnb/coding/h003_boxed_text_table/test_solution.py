"""Tests for h003. Run with: practicebank test h003 --target solution"""
import random
import unittest
from itertools import product

from solution import (
    ARTICLE_SEPARATOR,
    LINE_START_PUNCTUATION,
    box_sentence,
    format_articles,
    justify,
    render_columns,
    render_grid,
    render_mixed_box,
    render_table,
    render_tiled_box,
    wrap_article,
    wrap_overflow,
    wrap_words,
)

HOST = "The host left fresh towels , coffee and a map near the door ."


def is_punctuation(token):
    return token[0] in ".,;:!?"


def lone_lines(lines):
    """Count the lines that hold exactly one word. Loose punctuation is not a word."""
    count = 0
    for line in lines:
        words = [t for i, t in enumerate(line.split()) if i == 0 or not is_punctuation(t)]
        count += len(words) == 1
    return count


def every_wrap(tokens, width):
    """Try every set of line breaks and keep the wraps that obey the hard rules."""
    if not tokens:
        return [[]]
    good = []
    for breaks in product([False, True], repeat=len(tokens) - 1):
        lines = [[tokens[0]]]
        for token, cut in zip(tokens[1:], breaks):
            if cut:
                lines.append([token])
            else:
                lines[-1].append(token)
        if any(is_punctuation(line[0]) for line in lines[1:]):
            continue
        text = [" ".join(line) for line in lines]
        if all(len(line) <= width for line in text):
            good.append(text)
    return good


def random_article(rng, most_tokens=9):
    tokens = []
    for _ in range(rng.randint(0, most_tokens)):
        if rng.random() < 0.2:
            tokens.append(rng.choice(".,;:!?"))
        else:
            tokens.append(rng.choice("abcxyz") * rng.randint(1, 5))
    return " ".join(tokens)


class TestWrap(unittest.TestCase):
    def test_width_30_example(self):
        self.assertEqual(wrap_words(HOST, 30), [
            "The host left fresh towels ,", "coffee and a map near the", "door ."])
        self.assertEqual(wrap_article(HOST, 30), [
            "The host left fresh towels ,", "coffee and a map near", "the door ."])

    def test_exact_fit_and_one_less(self):
        self.assertEqual(wrap_words("ab cd ef", 5), ["ab cd", "ef"])
        self.assertEqual(wrap_words("ab cd ef", 4), ["ab", "cd", "ef"])
        self.assertEqual(wrap_article("ab cd", 5), ["ab cd"])
        self.assertEqual(wrap_article("abcde", 5), ["abcde"])

    def test_punctuation_brings_its_word_down(self):
        self.assertEqual(wrap_words("Hello world !", 13), ["Hello world !"])
        self.assertEqual(wrap_words("Hello world !", 12), ["Hello", "world !"])
        self.assertEqual(wrap_words("aa bb , . cc", 6), ["aa", "bb , .", "cc"])

    def test_every_default_mark(self):
        self.assertEqual(set(LINE_START_PUNCTUATION), set(".,;:!?"))
        for mark in ".,;:!?":
            self.assertEqual(wrap_words(f"aa bb {mark}", 6), ["aa", f"bb {mark}"])

    def test_custom_punctuation(self):
        self.assertEqual(wrap_words("aa bb )", 5), ["aa bb", ")"])
        self.assertEqual(wrap_words("aa bb )", 5, ".)"), ["aa", "bb )"])
        self.assertEqual(wrap_article("aa bb !", 5, ""), ["aa bb", "!"])

    def test_article_that_starts_with_punctuation(self):
        self.assertEqual(wrap_article("... hello", 5), ["...", "hello"])
        self.assertEqual(wrap_article(", . a", 5), [", . a"])

    def test_leading_mark_counts_as_a_word(self):
        self.assertEqual(wrap_article(", a b c", 3), [", a", "b c"])
        self.assertEqual(wrap_article(", bb cc", 5), [", bb", "cc"])
        with self.assertRaises(ValueError):
            wrap_article("a . !", 3)  # one word and its marks need five characters

    def test_two_wide_words_force_a_choice_between_lone_words(self):
        # One lone word is needed. The longer first line must win among equal costs.
        self.assertEqual(wrap_article("aa bb cc", 5), ["aa bb", "cc"])
        self.assertEqual(wrap_article("aa bb , cc", 5), ["aa", "bb ,", "cc"])

    def test_lone_word_is_avoided(self):
        self.assertEqual(wrap_words("We like the red door", 15), ["We like the red", "door"])
        self.assertEqual(wrap_article("We like the red door", 15), ["We like the", "red door"])

    def test_change_reaches_the_first_line(self):
        self.assertEqual(wrap_words("a b c d ee ff", 6), ["a b c", "d ee", "ff"])
        self.assertEqual(wrap_article("a b c d ee ff", 6), ["a b", "c d", "ee ff"])

    def test_lone_word_that_cannot_be_avoided(self):
        self.assertEqual(wrap_article("Bye", 10), ["Bye"])
        self.assertEqual(wrap_article("Bye !", 10), ["Bye !"])
        self.assertEqual(wrap_article("a b wwwwwwww c d", 8), ["a b", "wwwwwwww", "c d"])

    def test_whitespace_and_empty(self):
        self.assertEqual(wrap_article("  a \n b\tc ", 9), ["a b c"])
        for text in ("", "  \n "):
            self.assertEqual(wrap_words(text, 5), [])
            self.assertEqual(wrap_article(text, 5), [])
            self.assertEqual(wrap_overflow(text, 5), [])

    def test_too_long(self):
        for wrap in (wrap_words, wrap_article):
            with self.assertRaises(ValueError):
                wrap("abcdef", 5)
            with self.assertRaises(ValueError):
                wrap("Hello !", 6)
        with self.assertRaises(ValueError):
            wrap_overflow("abcdef", 5)

    def test_bad_arguments(self):
        for wrap in (wrap_words, wrap_article, wrap_overflow):
            for width in (0, -3, 2.5, "7", True, None):
                with self.assertRaises(ValueError):
                    wrap("", width)
            for article in (None, 5, ["a"]):
                with self.assertRaises(ValueError):
                    wrap(article, 9)

    def test_against_every_wrap(self):
        rng = random.Random(303)
        solved = refused = 0
        for _ in range(2500):
            article, width = random_article(rng), rng.randint(3, 12)
            wraps = every_wrap(article.split(), width)
            if not wraps:
                refused += 1
                for wrap in (wrap_words, wrap_article):
                    with self.assertRaises(ValueError):
                        wrap(article, width)
                continue
            solved += 1

            def sizes(lines):
                return [-len(line) for line in lines]

            self.assertEqual(wrap_article(article, width), min(
                wraps, key=lambda w: (lone_lines(w), len(w), sizes(w))))
            self.assertEqual(wrap_words(article, width), min(wraps, key=sizes))
            self.assertEqual(len(wrap_words(article, width)), min(map(len, wraps)))
        self.assertGreater(solved, 500)
        self.assertGreater(refused, 100)

    def test_long_article(self):
        article = " ".join(["word"] * 50_001)
        lines = wrap_article(article, 80)
        self.assertEqual(" ".join(lines), article)
        self.assertEqual(lone_lines(lines), 0)
        self.assertLessEqual(max(map(len, lines)), 80)


class TestOverflow(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(wrap_overflow("Hello world !", 11), ["Hello world !"])
        self.assertEqual(wrap_overflow("aa bb , . cc", 5), ["aa bb , .", "cc"])
        self.assertEqual(wrap_overflow("ab cd ef", 5), ["ab cd", "ef"])
        self.assertEqual(wrap_overflow("Hello !", 5), ["Hello !"])

    def test_only_punctuation_sticks_out(self):
        rng = random.Random(7)
        for _ in range(1000):
            article, width = random_article(rng), rng.randint(5, 12)
            lines = [line.split() for line in wrap_overflow(article, width)]
            self.assertEqual([t for line in lines for t in line], article.split())
            for i, line in enumerate(lines):
                self.assertTrue(i == 0 or not is_punctuation(line[0]))
                core = list(line)
                while len(core) > 1 and is_punctuation(core[-1]):
                    core.pop()
                self.assertLessEqual(len(" ".join(core)), width)
                if i + 1 < len(lines):
                    self.assertGreater(len(" ".join(line + lines[i + 1][:1])), width)


class TestFormatArticles(unittest.TestCase):
    def test_separator(self):
        self.assertEqual(ARTICLE_SEPARATOR, "----")
        self.assertEqual(format_articles([HOST, "Late checkout is fine"], 30), [
            "The host left fresh towels ,",
            "coffee and a map near",
            "the door .",
            "----",
            "Late checkout is fine",
        ])

    def test_counts(self):
        self.assertEqual(format_articles([], 9), [])
        self.assertEqual(format_articles(["a"], 9), ["a"])
        self.assertEqual(format_articles(["a", "", "b"], 9), ["a", "----", "----", "b"])

    def test_bad_arguments(self):
        for articles, width in (("a b", 9), ([], 0), (["a", None], 9), (["toolong"], 6)):
            with self.assertRaises(ValueError):
                format_articles(articles, width)


class TestTable(unittest.TestCase):
    def test_source_example(self):
        rule = "+" + "-" * 55 + "+"
        self.assertEqual(render_table(["Hello world", "How are you today", "Bye"], 55), [
            rule,
            "| Hello world" + " " * 43 + "|",
            rule,
            "| How are you today" + " " * 37 + "|",
            rule,
            "| Bye" + " " * 51 + "|",
            rule,
        ])

    def test_wrapped_rows_share_a_cell(self):
        self.assertEqual(render_table([HOST, "Late checkout is fine"], 32), [
            "+--------------------------------+",
            "| The host left fresh towels ,   |",
            "| coffee and a map near          |",
            "| the door .                     |",
            "+--------------------------------+",
            "| Late checkout is fine          |",
            "+--------------------------------+",
        ])

    def test_margins_at_the_exact_fit(self):
        self.assertEqual(render_table(["ab cd"], 7), ["+-------+", "| ab cd |", "+-------+"])
        self.assertEqual(render_table(["ab cd"], 6), [
            "+------+", "| ab   |", "| cd   |", "+------+"])

    def test_empty(self):
        self.assertEqual(render_table([], 9), [])
        self.assertEqual(render_table([""], 3), ["+---+", "|   |", "+---+"])

    def test_bad_arguments(self):
        for articles, width in (("a b", 9), ([], 2), (["a"], 2), (["a"], -1),
                                (["a"], True), (["abcd"], 5), ([None], 9)):
            with self.assertRaises(ValueError):
                render_table(articles, width)

    def test_random_shape_and_text(self):
        rng = random.Random(11)
        for _ in range(500):
            articles = [random_article(rng) for _ in range(rng.randint(1, 4))]
            width = rng.randint(16, 30)
            rows = render_table(articles, width)
            self.assertEqual({len(row) for row in rows}, {width + 2})
            rule = "+" + "-" * width + "+"
            self.assertEqual(rows.count(rule), len(articles) + 1)
            blocks = "\n".join(rows).split(rule)[1:-1]
            for block, article in zip(blocks, articles):
                body = [row[1:-1] for row in block.strip("\n").split("\n")]
                self.assertTrue(all(row[0] == " " == row[-1] for row in body))
                self.assertEqual([row.strip() for row in body],
                                 wrap_article(article, width - 2) or [""])


class TestBoxes(unittest.TestCase):
    PETS = "Pets are welcome here"
    QUIET = "Quiet hours start at ten"
    KEYS = "Please leave the keys in the box by the door"

    def test_box_sentence(self):
        self.assertEqual(box_sentence("Hello world", 15), [
            "+---------------+", "| Hello world   |", "+---------------+"])
        self.assertEqual(box_sentence("Hello world", 13)[1], "| Hello world |")
        self.assertEqual(box_sentence("", 3), ["+---+", "|   |", "+---+"])
        for sentence, width in (("Hello world", 12), ("", 2), (None, 9)):
            with self.assertRaises(ValueError):
                box_sentence(sentence, width)

    def test_mixed_box(self):
        self.assertEqual(render_mixed_box([self.PETS, self.QUIET, self.KEYS], [15, 16, 32]), [
            "+--------------------------------+",
            "| Pets are                       |",
            "| welcome here                   |",
            "+--------------------------------+",
            "| Quiet hours                    |",
            "| start at ten                   |",
            "+--------------------------------+",
            "| Please leave the keys in the   |",
            "| box by the door                |",
            "+--------------------------------+",
        ])
        self.assertEqual(render_mixed_box([], []), [])
        for sentences, widths in ((["a"], []), (["a"], [2]), ("a", [5])):
            with self.assertRaises(ValueError):
                render_mixed_box(sentences, widths)

    def test_tiled_box(self):
        self.assertEqual(render_tiled_box([[(self.PETS, 15), (self.QUIET, 16)],
                                           [(self.KEYS, 32)]]), [
            "+---------------+----------------+",
            "| Pets are      | Quiet hours    |",
            "| welcome here  | start at ten   |",
            "+---------------+----------------+",
            "| Please leave the keys in the   |",
            "| box by the door                |",
            "+--------------------------------+",
        ])

    def test_corner_marks_from_both_sides(self):
        self.assertEqual(render_tiled_box([[("a", 3), ("b", 5)], [("c", 5), ("d", 3)]]), [
            "+---+-----+",
            "| a | b   |",
            "+---+-+---+",
            "| c   | d |",
            "+-----+---+",
        ])

    def test_tiled_box_errors(self):
        self.assertEqual(render_tiled_box([]), [])
        for rows in ([[]], [[("a", 5)], [("a", 6)]], [[("a", 2)]],
                     [[("a", 15), ("b", 16)], [("c", 31)]]):
            with self.assertRaises(ValueError):
                render_tiled_box(rows)

    def test_grid(self):
        rows = [["Title", "Year"], ["A Room of One's Own", "1929"], ["Dune", "1965"]]
        self.assertEqual(render_grid(rows, [14, 6]), [
            "+--------------+------+",
            "| Title        | Year |",
            "+--------------+------+",
            "| A Room of    | 1929 |",
            "| One's Own    |      |",
            "+--------------+------+",
            "| Dune         | 1965 |",
            "+--------------+------+",
        ])
        self.assertEqual(render_grid([], [5]), [])
        for bad_rows, widths in (([["a", "b"]], [5]), (["ab"], [5, 5]), ([[]], [])):
            with self.assertRaises(ValueError):
                render_grid(bad_rows, widths)


class TestColumns(unittest.TestCase):
    TEXT = "Check in after three and leave the key under the mat when you go"

    def test_uneven_split(self):
        self.assertEqual(render_columns(self.TEXT, 3, 14), [
            "+--------------+--------------+--------------+",
            "| Check in     | the key      | mat when     |",
            "| after three  | under the    | you go       |",
            "| and leave    |              |              |",
            "+--------------+--------------+--------------+",
        ])

    def test_more_columns_than_lines(self):
        self.assertEqual(render_columns("a", 2, 3), ["+---+---+", "| a |   |", "+---+---+"])
        self.assertEqual(render_columns("", 1, 3), ["+---+", "|   |", "+---+"])

    def test_one_column_is_the_table(self):
        self.assertEqual(render_columns(self.TEXT, 1, 20), render_table([self.TEXT], 20))

    def test_reading_order_and_heights(self):
        rng = random.Random(5)
        for _ in range(300):
            article, n, width = random_article(rng, 20), rng.randint(1, 5), rng.randint(15, 20)
            body = render_columns(article, n, width)[1:-1]
            columns = [[row[1 + c * (width + 1):][:width].strip() for row in body]
                       for c in range(n)]
            columns = [[text for text in column if text] for column in columns]
            self.assertEqual([t for column in columns for t in column],
                             wrap_article(article, width - 2))
            heights = [len(column) for column in columns]
            self.assertEqual(heights, sorted(heights, reverse=True))
            self.assertLessEqual(heights[0] - heights[-1], 1)

    def test_bad_arguments(self):
        for n, width in ((0, 9), (-1, 9), (True, 9), (2, 2), (1.0, 9)):
            with self.assertRaises(ValueError):
                render_columns("a", n, width)


class TestJustify(unittest.TestCase):
    def test_examples(self):
        words = ["maps", "help", "us", "find", "the", "way", "home"]
        self.assertEqual(justify(words, 15), [
            "maps   help  us", "find   the  way", "home           "])
        self.assertEqual(justify(words, 12), ["maps help us", "find the way", "home        "])
        self.assertEqual(justify(["a", "longword", "b", "c"], 8),
                         ["a       ", "longword", "b c     "])
        self.assertEqual(justify([], 5), [])

    def test_random_lines(self):
        rng = random.Random(25)
        for _ in range(500):
            width = rng.randint(4, 15)
            words = ["w" * rng.randint(1, 4) for _ in range(rng.randint(1, 12))]
            lines = justify(words, width)
            self.assertEqual({len(line) for line in lines}, {width})
            self.assertEqual([line.split() for line in lines],
                             [line.split() for line in wrap_words(" ".join(words), width)])
            for line in lines[:-1]:
                if len(line.split()) > 1:
                    self.assertEqual(line, line.strip())
                    gaps = [len(g) for g in line.replace("w", "|").split("|") if g]
                    self.assertEqual(gaps, sorted(gaps, reverse=True))
                    self.assertLessEqual(gaps[0] - gaps[-1], 1)

    def test_bad_arguments(self):
        for words, width in (("ab", 5), ([""], 5), (["a b"], 5), (["abc"], 2), ([], 0)):
            with self.assertRaises(ValueError):
                justify(words, width)


if __name__ == "__main__":
    unittest.main()
