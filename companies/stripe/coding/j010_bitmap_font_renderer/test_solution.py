import random
import time
import unittest
from itertools import groupby

from solution import (
    MAX_CELLS,
    compress,
    decode,
    decode_message,
    decode_mixed,
    decompress,
    encode_message,
    render,
    render_word_wrapped,
    render_wrapped,
)

FONT = {
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    " ": ["...", "...", "...", "...", "..."],
}
MIXED = dict(FONT, **{"!": ["#", "#", "#", ".", "#"]})
HI = ["#.#.###", "#.#..#.", "###..#.", "#.#..#.", "#.#.###"]
# One-row fonts keep the layout tests readable.
TINY = {"a": ["#"], "b": ["##"], "c": ["#.#"], " ": ["."]}


def paint(font, lines, width, gap, line_gap):
    """Brute force: put single cells on a blank canvas."""
    height = len(next(iter(font.values())))
    total = len(lines) * height + max(0, len(lines) - 1) * line_gap
    canvas = [["."] * width for _ in range(total)]
    for n, line in enumerate(lines):
        x = 0
        for ch in line:
            for r in range(height):
                for c in range(len(font[ch][0])):
                    canvas[n * (height + line_gap) + r][x + c] = font[ch][r][c]
            x += len(font[ch][0]) + gap
    return ["".join(row) for row in canvas]


def width_of(font, line, gap):
    return sum(len(font[ch][0]) for ch in line) + gap * max(0, len(line) - 1)


def longest_prefix_lines(font, text, width, gap):
    """Brute force: try every prefix length for each line."""
    lines = []
    while text:
        size = max(k for k in range(1, len(text) + 1)
                   if width_of(font, text[:k], gap) <= width)
        lines.append(text[:size])
        text = text[size:]
    return lines


def draw(font, text, gap=1):
    """One line of text on a canvas that fits it exactly."""
    return paint(font, [text], width_of(font, text, gap), gap, 0)


def squeeze(rows):
    """The compressed form, written with groupby."""
    return "".join("".join(f"{len(list(run))}{cell}" for cell, run in groupby(row)) + "/"
                   for row in rows)


def all_readings(font, rows, gap):
    """Brute force: every text whose drawing is rows, by growing prefixes."""
    total = len(rows[0])
    found, open_texts = [], [""]
    while open_texts:
        grown = []
        for text in open_texts:
            width = width_of(font, text, gap)
            if width == total and paint(font, [text], total, gap, 0) == rows:
                found.append(text)
            if width < total:
                grown.extend(text + ch for ch in font)
        open_texts = [t for t in grown if width_of(font, t, gap) <= total]
    return found


def random_font(rng, letters, height, widths):
    return {ch: ["".join(rng.choice("#.") for _ in range(w)) for _ in range(height)]
            for ch in letters for w in [rng.choice(widths)]}


class RenderTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(render(FONT, "HI"), HI)
        self.assertEqual(render(FONT, "HI", gap=0),
                         ["#.####", "#.#.#.", "###.#.", "#.#.#.", "#.####"])
        self.assertEqual(render(MIXED, "I!"), ["###.#", ".#..#", ".#..#", ".#...", "###.#"])

    def test_one_character_has_no_gap(self):
        self.assertEqual(render(FONT, "H", gap=4), FONT["H"])

    def test_empty_text(self):
        self.assertEqual(render(FONT, ""), [""] * 5)

    def test_space_is_drawn_like_any_glyph(self):
        self.assertEqual(render(TINY, "a a"), ["#...#"])

    def test_missing_glyph(self):
        for text in ("h", "H?", "H\n"):
            with self.assertRaises(ValueError):
                render(FONT, text)

    def test_negative_gap(self):
        with self.assertRaises(ValueError):
            render(FONT, "HI", gap=-1)

    def test_bad_fonts(self):
        bad = [
            {},
            {"a": []},
            {"a": [""]},
            {"a": ["#"], "b": ["#", "#"]},
            {"a": ["##", "#"]},
            {"a": ["x"]},
            {"ab": ["#"]},
            {"": ["#"]},
        ]
        for font in bad:
            with self.subTest(font=font), self.assertRaises(ValueError):
                render(font, "")

    def test_font_is_not_changed(self):
        font = {"a": ["#."], "b": [".#"]}
        render(font, "abab")
        self.assertEqual(font, {"a": ["#."], "b": [".#"]})


class WrapTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(render_wrapped(FONT, "HIH", 8), [
            "#.#.###.", "#.#..#..", "###..#..", "#.#..#..", "#.#.###.",
            "........",
            "#.#.....", "#.#.....", "###.....", "#.#.....", "#.#.....",
        ])

    def test_exact_fit_and_one_less(self):
        self.assertEqual(render_wrapped(FONT, "HI", 7), HI)
        self.assertEqual(len(render_wrapped(FONT, "HI", 6)), 11)

    def test_mixed_widths(self):
        # a + gap + b is 4 columns, and c needs a line of its own.
        self.assertEqual(render_wrapped(TINY, "abca", 4), ["#.##", "....", "#.#.", "....", "#..."])

    def test_line_gap(self):
        self.assertEqual(render_wrapped(TINY, "bb", 3, line_gap=0), ["##.", "##."])
        self.assertEqual(render_wrapped(TINY, "bb", 3, line_gap=2), ["##.", "...", "...", "##."])

    def test_empty_text(self):
        self.assertEqual(render_wrapped(FONT, "", 5), [])

    def test_spaces_are_kept(self):
        self.assertEqual(render_wrapped(TINY, "a a", 3, line_gap=0), ["#..", "#.."])

    def test_errors(self):
        with self.assertRaises(ValueError):
            render_wrapped(FONT, "H", 2)
        with self.assertRaises(ValueError):
            render_wrapped(TINY, "ac", 2)
        for kwargs in ({"max_width": 0}, {"max_width": -3}, {"max_width": 5, "gap": -1},
                       {"max_width": 5, "line_gap": -1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                render_wrapped(FONT, "", **kwargs)
        with self.assertRaises(ValueError):
            render_wrapped(FONT, "H?", 9)

    def test_wide_glyph_matters_only_when_used(self):
        self.assertEqual(render_wrapped(TINY, "a", 1), ["#"])

    def test_random_against_canvas(self):
        rng = random.Random(10)
        for _ in range(400):
            font = random_font(rng, "abcd", rng.randint(1, 3), [1, 2, 3, 4])
            text = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 12)))
            gap, line_gap = rng.randint(0, 2), rng.randint(0, 2)
            self.assertEqual(render(font, text, gap),
                             draw(font, text, gap))
            width = rng.randint(4, 14)
            lines = longest_prefix_lines(font, text, width, gap)
            self.assertEqual(render_wrapped(font, text, width, gap, line_gap),
                             paint(font, lines, width, gap, line_gap))

    def test_long_text(self):
        start = time.perf_counter()
        rows = render_wrapped(FONT, "HI" * 50_000, 400)
        self.assertEqual(len(rows), 1000 * 6 - 1)  # 100 glyphs take 399 columns
        self.assertLess(time.perf_counter() - start, 5)


class DecodeTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(decode(FONT, HI), "HI")
        self.assertEqual(decode(FONT, [""] * 5), "")

    def test_leading_and_trailing_spaces_survive(self):
        self.assertEqual(decode(FONT, draw(FONT, " H  I ")), " H  I ")

    def test_malformed_bitmaps(self):
        bad = {
            "ink in gap": ["#.#####"] + HI[1:],
            "unknown shape": ["..#.###"] + HI[1:],
            "short bitmap": HI[:4],
            "tall bitmap": HI + ["......."],
            "ragged": HI[:4] + ["#.#.##"],
            "other cell": ["#.# ###"] + HI[1:],
            "trailing gap": [row + "." for row in HI],
            "cut glyph": [row[:-1] for row in HI],
            "no rows": [],
        }
        for name, rows in bad.items():
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    decode(FONT, rows)
                with self.assertRaises(ValueError):
                    decode_mixed(FONT, rows)

    def test_mixed_width_font_and_negative_gap(self):
        with self.assertRaises(ValueError):
            decode(MIXED, HI)
        with self.assertRaises(ValueError):
            decode(FONT, HI, gap=-1)

    def test_twin_shapes_fail_only_when_met(self):
        font = {"O": ["##"], "0": ["##"], "a": ["#."]}
        self.assertEqual(decode(font, ["#..#."]), "aa")
        with self.assertRaises(ValueError):
            decode(font, ["#..##"])

    def test_random_round_trip(self):
        rng = random.Random(11)
        for _ in range(300):
            width, height = rng.randint(1, 3), rng.randint(2, 4)
            shapes = {tuple("".join(rng.choice("#.") for _ in range(width))
                            for _ in range(height)) for _ in range(5)}
            font = {ch: list(s) for ch, s in zip("abcde", sorted(shapes))}
            text = "".join(rng.choice(sorted(font)) for _ in range(rng.randint(0, 10)))
            gap = rng.randint(0, 3)
            rows = draw(font, text, gap)
            self.assertEqual(decode(font, rows, gap), text)
            self.assertEqual(decode_mixed(font, rows, gap), text)


class CompressTest(unittest.TestCase):
    PAIRS = [
        (["###.", "...."], "3#1./4./"),
        (["#.#"], "1#1.1#/"),
        (["#" * 12], "12#/"),
        ([], ""),
        ([""], "/"),
        (["", ""], "//"),
    ]

    def test_examples(self):
        for rows, data in self.PAIRS:
            with self.subTest(data=data):
                self.assertEqual(compress(rows), data)
                self.assertEqual(decompress(data), rows)

    def test_other_accepted_forms(self):
        self.assertEqual(decompress("2#1#/"), ["###"])
        self.assertEqual(decompress("03#/"), ["###"])

    def test_malformed_data(self):
        for data in ("3#", "3", "3/", "#/", "0#/", "3#2/", "3x/", "3#/2#/", "-3#/",
                     "\u00b2#/", "\u0663#/", " 3#/", "3#//", "3#/3"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                decompress(data)

    def test_malformed_rows(self):
        for rows in (["##", "#"], ["#x"], ["3#"]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                compress(rows)

    def test_size_limit(self):
        self.assertEqual(decompress(f"{MAX_CELLS}#/"), ["#" * MAX_CELLS])
        for data in (f"{MAX_CELLS + 1}#/", f"{MAX_CELLS}#/1#/", "9" * 5000 + "#/"):
            with self.assertRaises(ValueError):
                decompress(data)

    def test_random_round_trip(self):
        rng = random.Random(12)
        for _ in range(300):
            width = rng.randint(0, 30)
            rows = ["".join(rng.choice("##...") for _ in range(width))
                    for _ in range(rng.randint(0, 5))]
            data = squeeze(rows)
            self.assertEqual(compress(rows), data)
            self.assertEqual(decompress(data), rows)


class MessageTest(unittest.TestCase):
    def test_example(self):
        data = "3#/1.1#1./1.1#1./1.1#1./3#/"
        self.assertEqual(encode_message(FONT, "I"), data)
        self.assertEqual(decode_message(FONT, data), "I")

    def test_round_trip(self):
        for text in ("", " ", "HI HI", "IIHH  "):
            for gap in (0, 1, 3):
                data = squeeze(draw(FONT, text, gap))
                self.assertEqual(encode_message(FONT, text, gap), data)
                self.assertEqual(decode_message(FONT, data, gap), text)

    def test_replacement(self):
        self.assertEqual(encode_message(FONT, "H?I\u00e9", replacement=" "),
                         squeeze(draw(FONT, "H I ")))
        with self.assertRaises(ValueError):
            encode_message(FONT, "H?I")
        with self.assertRaises(ValueError):
            encode_message(FONT, "HI", replacement="?")


class WordWrapTest(unittest.TestCase):
    def check(self, text, width, lines, gap=1, line_gap=0):
        self.assertEqual(render_word_wrapped(TINY, text, width, gap, line_gap),
                         paint(TINY, lines, width, gap, line_gap))

    def test_breaks_between_words(self):
        # "aa a" takes 1+1+1+1+1+1+1 = 7 columns.
        self.check("aa a", 7, ["aa a"])
        self.check("aa a", 6, ["aa", "a"])
        self.check("aa a", 6, ["aa", "a"], line_gap=2)

    def test_three_words_on_a_line(self):
        self.check("a a a", 9, ["a a a"])
        self.check("a a a", 8, ["a a", "a"])

    def test_extra_spaces_are_dropped(self):
        self.check("  a   a ", 9, ["a a"])
        self.check("   ", 5, [])
        self.check("", 5, [])

    def test_long_word_is_split(self):
        # The long word leaves the line of the first word, and "a" follows its tail.
        self.check("a aaaa a", 5, ["a", "aaa", "a a"])

    def test_errors(self):
        with self.assertRaises(ValueError):
            render_word_wrapped(TINY, "a c", 2)
        with self.assertRaises(ValueError):
            render_word_wrapped(TINY, "a ?", 9)
        with self.assertRaises(ValueError):
            render_word_wrapped({"a": ["#"]}, "a a", 9)
        with self.assertRaises(ValueError):
            render_word_wrapped(TINY, "a", 0)
        self.assertEqual(render_word_wrapped({"a": ["#"]}, " a ", 2), ["#."])

    def test_random_against_simple_version(self):
        rng = random.Random(13)
        for _ in range(400):
            text = "".join(rng.choice("abc  ") for _ in range(rng.randint(0, 16)))
            width, gap = rng.randint(3, 25), rng.randint(0, 2)
            lines = []
            for word in text.split():
                if lines and width_of(TINY, lines[-1] + " " + word, gap) <= width:
                    lines[-1] += " " + word
                else:
                    lines += longest_prefix_lines(TINY, word, width, gap)
            self.check(text, width, lines, gap, rng.randint(0, 2))


class DecodeMixedTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(decode_mixed(MIXED, draw(MIXED, "HI!")), "HI!")
        with self.assertRaises(ValueError):
            decode_mixed({"i": ["#"], "u": ["#.#"]}, ["#.#"])

    def test_first_match_may_be_wrong(self):
        # Starting with "i" leaves a blank column that no glyph can explain.
        font = {"i": ["#"], "r": ["#.."]}
        self.assertEqual(decode_mixed(font, ["#...#"]), "ri")

    def test_empty(self):
        self.assertEqual(decode_mixed(MIXED, [""] * 5), "")

    def test_negative_gap(self):
        with self.assertRaises(ValueError):
            decode_mixed(MIXED, HI, gap=-1)

    def test_long_ambiguous_and_long_clear(self):
        with self.assertRaises(ValueError):
            decode_mixed({"a": ["#"], "b": ["##"]}, ["#" * 3000], gap=0)
        self.assertEqual(decode_mixed(MIXED, draw(MIXED, "HI!" * 1000)), "HI!" * 1000)

    def test_random_against_all_readings(self):
        rng = random.Random(14)
        seen = {0: 0, 1: 0, 2: 0}
        for _ in range(500):
            font = random_font(rng, "abc", rng.randint(1, 2), [1, 2, 3])
            gap = rng.randint(0, 2)
            if rng.random() < 0.7:
                text = "".join(rng.choice("abc") for _ in range(rng.randint(1, 4)))
                rows = draw(font, text, gap)
            else:
                width = rng.randint(1, 6)
                rows = ["".join(rng.choice("#.") for _ in range(width))
                        for _ in font["a"]]
            readings = all_readings(font, rows, gap)
            seen[min(2, len(readings))] += 1
            if len(readings) == 1:
                self.assertEqual(decode_mixed(font, rows, gap), readings[0])
            else:
                with self.assertRaises(ValueError):
                    decode_mixed(font, rows, gap)
        self.assertGreater(min(seen.values()), 20)


class AdversarialTest(unittest.TestCase):
    def test_huge_gap_costs_nothing_when_it_is_not_drawn(self):
        gap = 10**15
        self.assertEqual(render(FONT, "H", gap), FONT["H"])
        self.assertEqual(render_wrapped(TINY, "ab", 2, gap=gap, line_gap=0), ["#.", "##"])
        self.assertEqual(decode(FONT, FONT["H"], gap), "H")
        self.assertEqual(decode_mixed(MIXED, FONT["H"], gap), "H")
        with self.assertRaises(ValueError):
            decode_mixed(MIXED, HI, gap)

    def test_mixed_decoder_rejects_a_trailing_gap(self):
        for gap in (1, 2, 3):
            with self.assertRaises(ValueError):
                decode_mixed({"a": ["#"]}, ["#" + "." * gap], gap)

    def test_space_wider_than_a_line(self):
        font = {"a": ["#"], " ": ["....."]}
        self.assertEqual(render_word_wrapped(font, "a a", 3, line_gap=0), ["#..", "#.."])
        with self.assertRaises(ValueError):
            render_wrapped(font, "a a", 3)

    def test_overlong_counts_and_empty_rows(self):
        with self.assertRaises(ValueError):
            decompress("9" * 100_000 + "#/")
        self.assertEqual(decompress("0" * 5000 + "1#/"), ["#"])
        self.assertEqual(decompress("///"), ["", "", ""])


if __name__ == "__main__":
    unittest.main()
