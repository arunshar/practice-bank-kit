"""Tests for b025. Run with: practicebank test b025 --target solution"""
import random
import unittest

from solution import balanced_lines, justify, justify_breaking, justify_stream, layout_page

MAPS = ["maps", "help", "us", "find", "the", "way", "home"]


# ---------- independent slow versions, written only for the tests ----------

def slow_spread(line, width):
    """Hand out spaces one at a time from left to right until the line is full."""
    if len(line) == 1:
        return line[0] + " " * (width - len(line[0]))
    gaps = [""] * (len(line) - 1)
    k = 0
    while sum(map(len, line)) + sum(map(len, gaps)) < width:
        gaps[k % len(gaps)] += " "
        k += 1
    return "".join(w + g for w, g in zip(line, gaps + [""]))


def slow_left(line, width):
    text = " ".join(line)
    return text + " " * (width - len(text))


def slow_groups(words, width):
    """Join every candidate line as text and keep the longest one that fits."""
    groups, rest = [], list(words)
    while rest:
        take = max(k for k in range(1, len(rest) + 1) if len(" ".join(rest[:k])) <= width)
        groups.append(rest[:take])
        rest = rest[take:]
    return groups


def slow_render(groups, width):
    return [slow_left(g, width) if i == len(groups) - 1 else slow_spread(g, width)
            for i, g in enumerate(groups)]


def slow_justify(words, width):
    return slow_render(slow_groups(words, width), width)


def all_groupings(words):
    """Yield every way to cut the words into consecutive non-empty lines."""
    n = len(words)
    for mask in range(1 << (n - 1)):
        groups, line = [], [words[0]]
        for i in range(1, n):
            if mask >> (i - 1) & 1:
                groups.append(line)
                line = []
            line.append(words[i])
        yield groups + [line]


def slow_balanced(words, width):
    options = []
    for groups in all_groupings(words):
        used = [len(" ".join(g)) for g in groups]
        if max(used) <= width:
            penalty = sum((width - u) ** 2 for u in used[:-1])
            options.append((penalty, [-len(g) for g in groups], groups))
    return slow_render(min(options)[2], width)


def random_words(rng, count, longest):
    return ["".join(rng.choice("abcXYZ9,é中") for _ in range(rng.randint(1, longest)))
            for _ in range(count)]


# ---------- tests ----------

class TestJustify(unittest.TestCase):
    def test_uneven_gaps(self):
        self.assertEqual(justify(MAPS, 15),
                         ["maps   help  us", "find   the  way", "home           "])

    def test_lines_that_fit_exactly(self):
        self.assertEqual(justify(MAPS, 12), ["maps help us", "find the way", "home        "])

    def test_one_less_than_an_exact_fit(self):
        self.assertEqual(justify(MAPS, 11),
                         ["maps   help", "us find the", "way home   "])

    def test_single_word_line_in_the_middle(self):
        self.assertEqual(justify(["a", "longword", "b", "c"], 8),
                         ["a       ", "longword", "b c     "])

    def test_first_gaps_get_the_extra_spaces(self):
        self.assertEqual(justify(["a", "b", "c", "d", "eeee"], 9), ["a  b  c d", "eeee     "])

    def test_no_words(self):
        self.assertEqual(justify([], 5), [])

    def test_last_line_is_not_stretched(self):
        self.assertEqual(justify(["a", "b", "c"], 9), ["a b c    "])

    def test_last_line_that_fits_exactly(self):
        self.assertEqual(justify(["ab", "cd"], 5), ["ab cd"])

    def test_width_one(self):
        self.assertEqual(justify(["a", "b"], 1), ["a", "b"])

    def test_width_two_cannot_hold_two_words(self):
        self.assertEqual(justify(["a", "b"], 2), ["a ", "b "])

    def test_punctuation_and_other_scripts_count_as_characters(self):
        self.assertEqual(justify(["你好,", "é", "ok"], 6), ["你好,  é", "ok    "])

    def test_input_is_not_changed(self):
        words = list(MAPS)
        justify(words, 15)
        self.assertEqual(words, MAPS)

    def test_tuple_input(self):
        self.assertEqual(justify(("a", "b"), 3), ["a b"])

    def test_bad_width(self):
        for width in (0, -1, 2.0, "5", None, True):
            for words in (["a"], []):
                with self.subTest(width=width, words=words), self.assertRaises(ValueError):
                    justify(words, width)

    def test_bad_words(self):
        for words in (["toolong"], ["ok", "toolong"], ["ok", ""], ["a b"], ["a\n"],
                      ["a\u00a0b"], [3], [None], "abc"):
            with self.subTest(words=words), self.assertRaises(ValueError):
                justify(words, 6)

    def test_random_against_slow_version(self):
        rng = random.Random(25)
        for _ in range(3000):
            longest = rng.randint(1, 7)
            words = random_words(rng, rng.randint(0, 14), longest)
            width = rng.randint(longest, longest + 14)
            self.assertEqual(justify(words, width), slow_justify(words, width), (words, width))

    def test_random_properties(self):
        rng = random.Random(26)
        for _ in range(1000):
            words = random_words(rng, rng.randint(1, 40), 6)
            width = rng.randint(6, 30)
            lines = justify(words, width)
            self.assertTrue(all(len(line) == width for line in lines))
            self.assertEqual([w for line in lines for w in line.split()], words)
            # The size bound that solution.md proves.
            self.assertLess((len(lines) - 1) * width, 3 * sum(map(len, words)))

    def test_digits_from_other_scripts_count_once_each(self):
        self.assertEqual(justify(["\u0661\u0662", "\u0967", "12"], 5),
                         ["\u0661\u0662  \u0967", "12   "])

    def test_very_wide_page(self):
        lines = justify(["a", "b"], 1_000_000)
        self.assertEqual((len(lines), len(lines[0]), lines[0].rstrip()), (1, 1_000_000, "a b"))

    def test_long_input(self):
        lines = justify(["ab"] * 100_000, 11)
        self.assertEqual(len(lines), 25_000)
        self.assertEqual(lines[0], "ab ab ab ab")


class TestBreaking(unittest.TestCase):
    def test_long_word_is_cut(self):
        self.assertEqual(justify_breaking(["go", "abcdefghij", "is", "x"], 4),
                         ["go  ", "abcd", "efgh", "ij  ", "is x"])

    def test_remainder_shares_its_line(self):
        self.assertEqual(justify_breaking(["abcdefg", "hi", "k"], 6),
                         ["abcdef", "g hi k"])

    def test_multiple_of_the_width_leaves_no_empty_piece(self):
        self.assertEqual(justify_breaking(["abcdef", "z"], 3), ["abc", "def", "z  "])

    def test_word_of_exactly_the_width_is_kept(self):
        self.assertEqual(justify_breaking(["abc"], 3), ["abc"])

    def test_same_as_base_when_nothing_is_long(self):
        self.assertEqual(justify_breaking(MAPS, 15), justify(MAPS, 15))

    def test_empty_and_errors(self):
        self.assertEqual(justify_breaking([], 3), [])
        for words, width in ((["a"], 0), ([""], 3), (["a b"], 3), ("abc", 3)):
            with self.subTest(words=words, width=width), self.assertRaises(ValueError):
                justify_breaking(words, width)

    def test_random_against_slow_version(self):
        rng = random.Random(27)
        for _ in range(1500):
            words = random_words(rng, rng.randint(0, 8), 12)
            width = rng.randint(1, 9)
            pieces = []
            for word in words:
                while word:
                    pieces.append(word[:width])
                    word = word[width:]
            self.assertEqual(justify_breaking(words, width), slow_justify(pieces, width))


class TestLayoutPage(unittest.TestCase):
    def test_all_alignments(self):
        page = layout_page([["hi", "you"], ["to", "all"], ["odd"], ["a", "b", "c", "dddddd"]],
                           ["left", "right", "center", "justify"], 8)
        self.assertEqual(page, ["**********",
                                "*hi you  *",
                                "*  to all*",
                                "*  odd   *",
                                "*a   b  c*",
                                "*dddddd  *",
                                "**********"])

    def test_center_puts_the_odd_space_on_the_right(self):
        self.assertEqual(layout_page([["ab"]], ["center"], 5)[1], "* ab  *")
        self.assertEqual(layout_page([["abc"]], ["center"], 4)[1], "*abc *")

    def test_paragraphs_do_not_share_lines(self):
        self.assertEqual(layout_page([["a"], ["b"]], ["left", "left"], 5)[1:-1],
                         ["*a    *", "*b    *"])

    def test_empty_page_and_empty_paragraph(self):
        self.assertEqual(layout_page([], [], 2), ["****", "****"])
        self.assertEqual(layout_page([[]], ["left"], 2), ["****", "****"])

    def test_errors(self):
        for paragraphs, alignments, width in (
                ([["a"]], [], 3), ([["a"]], ["LEFT"], 3), ([["a"]], ["left"], 0), ([], [], 0),
                ([["long"]], ["left"], 3), ([["a", ""]], ["right"], 3), (["abc"], ["left"], 3)):
            with self.subTest(p=paragraphs, a=alignments, w=width), self.assertRaises(ValueError):
                layout_page(paragraphs, alignments, width)

    def test_random_against_slow_version(self):
        rng = random.Random(28)
        for _ in range(800):
            width = rng.randint(4, 15)
            paragraphs = [random_words(rng, rng.randint(0, 8), 4) for _ in range(3)]
            alignments = [rng.choice(["left", "right", "center", "justify"]) for _ in range(3)]
            expected = ["*" * (width + 2)]
            for words, alignment in zip(paragraphs, alignments):
                if alignment == "justify":
                    body = slow_justify(words, width)
                else:
                    body = []
                    for group in slow_groups(words, width):
                        text = " ".join(group)
                        turn = 0  # add spare spaces on alternating sides, right side first
                        while len(text) < width:
                            on_right = alignment == "left" or (alignment == "center" and turn % 2 == 0)
                            text = text + " " if on_right else " " + text
                            turn += 1
                        body.append(text)
                expected += ["*" + line + "*" for line in body]
            expected.append("*" * (width + 2))
            self.assertEqual(layout_page(paragraphs, alignments, width), expected)


def slow_page(paragraphs, alignments, width):
    """Left and right only: add one space at a time until each line is full."""
    rows = []
    for words, alignment in zip(paragraphs, alignments):
        for group in slow_groups(words, width):
            text = " ".join(group)
            while len(text) < width:
                text = text + " " if alignment == "left" else " " + text
            rows.append("*" + text + "*")
    edge = "".join("*" for _ in range(width + 2))
    return [edge] + rows + [edge]


class TestNewspaperPage(unittest.TestCase):
    def test_left_then_right(self):
        page = layout_page([["maps", "help", "us"], ["find", "the", "way", "home"]],
                           ["left", "right"], 9)
        self.assertEqual(page, ["***********", "*maps help*", "*us       *",
                                "* find the*", "* way home*", "***********"])

    def test_exact_fit_and_word_of_full_width(self):
        page = layout_page([["abc", "de"], ["abcdef"], ["a", "b"]],
                           ["right", "left", "right"], 6)
        self.assertEqual(page, ["********", "*abc de*", "*abcdef*", "*   a b*", "********"])

    def test_flag_changes_with_every_paragraph(self):
        page = layout_page([["a"], ["b"], ["c"]], ["right", "left", "right"], 3)
        self.assertEqual(page, ["*****", "*  a*", "*b  *", "*  c*", "*****"])

    def test_no_paragraphs(self):
        self.assertEqual(layout_page([], [], 4), ["******", "******"])

    def test_one_less_than_an_exact_fit(self):
        self.assertEqual(layout_page([["abc", "de"]], ["right"], 5)[1:-1], ["*  abc*", "*   de*"])

    def test_empty_paragraph_between_two_others(self):
        self.assertEqual(layout_page([["a"], [], ["b"]], ["left", "left", "right"], 2),
                         ["****", "*a *", "* b*", "****"])

    def test_center_and_justify_example(self):
        self.assertEqual(layout_page([["hi", "you"], ["to", "all"]], ["center", "justify"], 8),
                         ["**********", "* hi you *", "*to all  *", "**********"])

    def test_input_is_not_changed(self):
        paragraphs, alignments = [["a", "b"], ["c"]], ["right", "left"]
        layout_page(paragraphs, alignments, 3)
        self.assertEqual((paragraphs, alignments), ([["a", "b"], ["c"]], ["right", "left"]))

    def test_more_errors(self):
        for paragraphs, alignments, width in (
                ([], ["left"], 3), ([[]], ["up"], 3), ([["a"]], ["left"], True),
                ([["a b"]], ["right"], 5), ([["a"], ["toolong"]], ["left", "right"], 3)):
            with self.subTest(p=paragraphs, a=alignments, w=width), self.assertRaises(ValueError):
                layout_page(paragraphs, alignments, width)

    def test_many_paragraphs(self):
        page = layout_page([["ab"]] * 20_000, ["right"] * 20_000, 3)
        self.assertEqual((len(page), page[1], page[-2]), (20_002, "* ab*", "* ab*"))

    def test_random_against_slow_version(self):
        rng = random.Random(31)
        for _ in range(2000):
            longest = rng.randint(1, 5)
            count = rng.randint(0, 5)
            paragraphs = [random_words(rng, rng.randint(0, 9), longest) for _ in range(count)]
            alignments = [rng.choice(["left", "right"]) for _ in range(count)]
            width = rng.randint(longest, longest + 9)
            self.assertEqual(layout_page(paragraphs, alignments, width),
                             slow_page(paragraphs, alignments, width),
                             (paragraphs, alignments, width))


class TestStream(unittest.TestCase):
    def test_same_as_base(self):
        self.assertEqual(list(justify_stream(iter(MAPS), 15)), justify(MAPS, 15))

    def test_no_words(self):
        self.assertEqual(list(justify_stream(iter([]), 4)), [])

    def test_reads_only_one_word_past_the_line(self):
        seen = []

        def endless():
            while True:
                seen.append("ab")
                yield "ab"

        lines = justify_stream(endless(), 6)
        self.assertEqual(next(lines), "ab  ab")
        self.assertEqual(len(seen), 3)
        self.assertEqual(next(lines), "ab  ab")
        self.assertEqual(len(seen), 5)

    def test_width_is_checked_at_the_call(self):
        with self.assertRaises(ValueError):
            justify_stream(iter(["a"]), 0)

    def test_one_string_is_rejected_at_the_call(self):
        with self.assertRaises(ValueError):
            justify_stream("abc", 3)

    def test_bad_word_raises_after_the_finished_lines(self):
        lines = justify_stream(iter(["abc", "de", "toolong"]), 4)
        self.assertEqual(next(lines), "abc ")
        with self.assertRaises(ValueError):
            next(lines)

    def test_random_against_slow_version(self):
        rng = random.Random(29)
        for _ in range(1000):
            words = random_words(rng, rng.randint(0, 14), 5)
            width = rng.randint(5, 18)
            self.assertEqual(list(justify_stream(iter(words), width)), slow_justify(words, width))


class TestBalanced(unittest.TestCase):
    def test_moves_a_word_down(self):
        words = ["aaa", "bb", "cc", "ddddd"]
        self.assertEqual(justify(words, 6), ["aaa bb", "cc    ", "ddddd "])
        self.assertEqual(balanced_lines(words, 6), ["aaa   ", "bb  cc", "ddddd "])

    def test_cost_is_squared(self):
        # The chosen breaks cost 25 + 4 + 1 = 30. The other good choice puts
        # "aaa bbbb" first and costs 0 + 16 + 16 = 32, but it wins under cubes.
        words = ["aaa", "bbbb", "c", "dd", "eeee", "ffff"]
        self.assertEqual(balanced_lines(words, 8),
                         ["aaa     ", "bbbb   c", "dd  eeee", "ffff    "])

    def test_last_line_costs_nothing(self):
        self.assertEqual(balanced_lines(["a", "b"], 9), ["a b      "])

    def test_tie_keeps_the_longer_first_line(self):
        # Sizes (2, 1, 1) and (1, 2, 1) both cost 4.
        self.assertEqual(balanced_lines(["a", "b", "c", "ddd"], 3), ["a b", "c  ", "ddd"])

    def test_empty_and_errors(self):
        self.assertEqual(balanced_lines([], 3), [])
        for words, width in ((["a"], 0), ([], 0), (["long"], 3), ([""], 3), ("abc", 3)):
            with self.subTest(words=words, width=width), self.assertRaises(ValueError):
                balanced_lines(words, width)

    def test_random_against_every_grouping(self):
        rng = random.Random(30)
        for _ in range(700):
            words = random_words(rng, rng.randint(1, 8), 5)
            width = rng.randint(5, 14)
            self.assertEqual(balanced_lines(words, width), slow_balanced(words, width),
                             (words, width))

    def test_long_input(self):
        self.assertEqual(len(balanced_lines(["ab"] * 5_000, 11)), 1_250)


class TestAdversarialPage(unittest.TestCase):
    def test_one_character_over_then_an_exact_fit(self):
        self.assertEqual(layout_page([["aa", "bb", "c"]], ["left"], 4)[1:-1],
                         ["*aa  *", "*bb c*"])

    def test_non_ascii_digits_fill_a_right_line_exactly(self):
        self.assertEqual(layout_page([["\u0661\u0662", "\u0969"]], ["right"], 4)[1],
                         "*\u0661\u0662 \u0969*")

    def test_flag_never_changes_which_words_share_a_line(self):
        words = ["a", "bbb", "cc", "d", "eeee"]
        rows = {flag: [row.strip("* ") for row in layout_page([words], [flag], 5)[1:-1]]
                for flag in ("left", "right")}
        self.assertEqual(rows["left"], rows["right"])


if __name__ == "__main__":
    unittest.main()
