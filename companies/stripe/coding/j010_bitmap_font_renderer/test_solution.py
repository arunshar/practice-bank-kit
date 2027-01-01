import random
import time
import unittest

from solution import (
    RAW_FACES,
    RLE_FACES,
    char_to_length,
    compress_font,
    decode_rle,
    encode_rle,
    read_word,
    render_character,
    render_phrase,
    render_phrase_by_words,
    render_text,
    render_word,
    render_word_rle,
)

H = ["10001", "10001", "11111", "10001", "10001"]
I = ["111", "010", "010", "010", "111"]
FONT = {"face": "Simple Font", "chars": {"H": H, "I": I}}
HI = ["#...####", "#...#.#.", "#####.#.", "#...#.#.", "#...####"]
RLE_FONT = {
    "face": "Compressed Font",
    "chars": {"H": ["0131", "0131", "05", "0131", "0131"], "I": ["03", "111", "111", "111", "03"]},
}
# One-row grids keep the layout tests readable. Widths: a=1, b=2, c=3, space=1.
TINY = {"face": "Simple Font", "chars": {"a": ["1"], "b": ["11"], "c": ["101"], " ": ["0"]}}


def font_of(**chars):
    return {"face": "Simple Font", "chars": chars}


def paint(font, lines, gap=0):
    """Brute force: put single cells on a blank canvas for each line."""
    chars = font["chars"]
    first = "".join(lines)[:1]
    rows = []
    for line in lines:
        width = sum(len(chars[ch][0]) for ch in line) + gap * (len(line) - 1)
        canvas = [["."] * width for _ in range(len(chars[first]))]
        x = 0
        for ch in line:
            for r, row in enumerate(chars[ch]):
                for c, cell in enumerate(row):
                    if cell == "1":
                        canvas[r][x + c] = "#"
            x += len(chars[ch][0]) + gap
        rows += ["".join(row) for row in canvas]
    return rows


def width_of(font, line, gap=0):
    return sum(len(font["chars"][ch][0]) for ch in line) + gap * max(0, len(line) - 1)


def longest_prefix_lines(font, text, width, gap=0):
    """Brute force: try every prefix length for each line."""
    lines = []
    while text:
        size = max(k for k in range(1, len(text) + 1)
                   if width_of(font, text[:k], gap) <= width)
        lines.append(text[:size])
        text = text[size:]
    return lines


def unpack(encoded):
    """Brute force: write one pixel at a time and flip after every code."""
    row, pixel = "", "0"
    for c in encoded:
        for _ in range("0123456789abcdefghijklmnopqrstuvwxyz".index(c)):
            row += pixel
        pixel = "1" if pixel == "0" else "0"
    return row


def all_readings(font, rows):
    """Brute force: every text whose picture is rows, by growing prefixes."""
    total = len(rows[0])
    found, open_texts = [], [""]
    while open_texts:
        grown = [text + ch for text in open_texts for ch in font["chars"]]
        open_texts = [t for t in grown if width_of(font, t) < total]
        found += [t for t in grown
                  if width_of(font, t) == total and paint(font, [t]) == rows]
    return found


def random_font(rng, letters, height, widths):
    return font_of(**{
        ch: ["".join(rng.choice("01") for _ in range(w)) for _ in range(height)]
        for ch in letters for w in [rng.choice(widths)]
    })


class CharacterTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(render_character(["0001000", "0101000"]), ["...#...", ".#.#..."])

    def test_any_size(self):
        self.assertEqual(render_character([]), [])
        self.assertEqual(render_character([""]), [""])
        self.assertEqual(render_character(["1"]), ["#"])
        self.assertEqual(render_character(["0" * 500]), ["." * 500])

    def test_bad_cells_and_ragged_rows(self):
        for grid in (["012"], ["0 1"], ["#."], ["0\u0661"], ["00", "0"], ["0", "01"]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                render_character(grid)

    def test_input_is_not_changed(self):
        grid = ["01", "10"]
        self.assertEqual(render_character(grid), [".#", "#."])
        self.assertEqual(grid, ["01", "10"])


class WordTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(render_word("HI", FONT), HI)

    def test_one_character_and_empty_text(self):
        self.assertEqual(render_word("I", FONT), ["###", ".#.", ".#.", ".#.", "###"])
        self.assertEqual(render_word("", FONT), [])

    def test_missing_characters(self):
        for text in ("h", "H?", "H\n", "H I"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_word(text, FONT)
        for font in ({}, {"face": "Simple Font"}):
            with self.subTest(font=font), self.assertRaises(ValueError):
                render_word("H", font)

    def test_shorter_glyph_is_padded_with_its_own_width(self):
        font = font_of(a=["1", "1", "1"], b=["101"], c=[])
        self.assertEqual(render_word("aba", font), ["##.##", "#...#", "#...#"])
        self.assertEqual(render_word("aca", font), ["##", "##", "##"])

    def test_glyph_taller_than_the_first_one(self):
        font = font_of(a=["1", "1", "1"], b=["101"])
        with self.assertRaises(ValueError):
            render_word("ba", font)

    def test_ragged_grids_do_not_hide_each_other(self):
        # Both joined rows would have 3 columns.
        with self.assertRaises(ValueError):
            render_word("ab", font_of(a=["1", "11"], b=["11", "1"]))

    def test_unused_bad_grid_does_not_matter(self):
        self.assertEqual(render_word("a", font_of(a=["1"], b=["x"])), ["#"])
        with self.assertRaises(ValueError):
            render_word("ab", font_of(a=["1"], b=["x"]))


class CompressedFontTest(unittest.TestCase):
    def test_lengths(self):
        codes = "0123456789abcdefghijklmnopqrstuvwxyz"
        self.assertEqual([char_to_length(c) for c in codes], list(range(36)))

    def test_bad_lengths(self):
        for c in ("", "A", "Z", "-", " ", "10", "ab", "\u0663", "\u00b2", "\u00e9", "`", "{", "/", ":"):
            with self.subTest(c=c), self.assertRaises(ValueError):
                char_to_length(c)

    def test_example(self):
        self.assertEqual(decode_rle(["532", "19"]), ["0000011100", "0111111111"])

    def test_zero_run_still_takes_its_turn(self):
        self.assertEqual(decode_rle(["05"]), ["11111"])
        self.assertEqual(decode_rle(["a0"]), ["0" * 10])
        self.assertEqual(decode_rle(["203"]), ["00000"])
        self.assertEqual(decode_rle(["1021", "0031"]), ["0001", "0001"])

    def test_several_zero_runs_in_a_row_and_a_generator(self):
        # The position of a run decides its pixel, and a run of 0 also has a position.
        rows = (row for row in ["2002", "20002", "0000121"])
        self.assertEqual(decode_rle(rows), ["0011", "0000", "0110"])

    def test_empty_rows(self):
        self.assertEqual(decode_rle([]), [])
        self.assertEqual(decode_rle(["", "0", "00"]), ["", "", ""])

    def test_rows_of_different_widths(self):
        with self.assertRaises(ValueError):
            decode_rle(["5", "6"])

    def test_word(self):
        self.assertEqual(render_word_rle("HI", RLE_FONT), HI)
        self.assertEqual(render_word_rle("", RLE_FONT), [])
        with self.assertRaises(ValueError):
            render_word_rle("h", RLE_FONT)

    def test_word_pads_a_shorter_glyph(self):
        font = {"face": "Compressed Font", "chars": {"a": ["01", "01"], "b": ["03"]}}
        self.assertEqual(render_word_rle("ab", font), ["####", "#..."])

    def test_random_rows(self):
        rng = random.Random(10)
        for _ in range(500):
            encoded = "".join(rng.choice("000123az") for _ in range(rng.randint(0, 8)))
            self.assertEqual(decode_rle([encoded]), [unpack(encoded)])


class PhraseTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            render_phrase("HIH", FONT, 8),
            HI + ["#...#", "#...#", "#####", "#...#", "#...#"],
        )

    def test_exact_fit_and_one_less(self):
        self.assertEqual(render_phrase("HI", FONT, 8), HI)
        self.assertEqual(len(render_phrase("HI", FONT, 7)), 10)
        self.assertEqual(render_phrase("a" * 72, TINY), ["#" * 72])
        self.assertEqual(render_phrase("a" * 73, TINY), ["#" * 72, "#"])

    def test_mixed_widths(self):
        # a + b is 3 columns, c fills a line, and a starts a new one.
        self.assertEqual(render_phrase("abca", TINY, 3), ["###", "#.#", "#"])

    def test_empty_text_and_spaces(self):
        self.assertEqual(render_phrase("", FONT, 5), [])
        self.assertEqual(render_phrase("a a", TINY, 2), ["#.", "#"])

    def test_letter_gap(self):
        self.assertEqual(render_phrase("HI", FONT, 9, gap=1)[0], "#...#.###")
        self.assertEqual(len(render_phrase("HI", FONT, 8, gap=1)), 10)
        self.assertEqual(render_phrase("aaa", TINY, 5, gap=1), ["#.#.#"])
        self.assertEqual(render_phrase("aaa", TINY, 4, gap=1), ["#.#", "#"])

    def test_huge_gap_costs_nothing_when_it_is_not_drawn(self):
        self.assertEqual(render_phrase("ab", TINY, 2, gap=10**15), ["#", "##"])

    def test_first_glyph_of_the_phrase_sets_the_height(self):
        font = font_of(a=["1", "1"], b=["1"])
        self.assertEqual(render_phrase("aba", font, 1), ["#", "#", "#", ".", "#", "#"])

    def test_glyph_without_columns_still_takes_a_gap(self):
        font = font_of(a=["1"], z=[""])
        self.assertEqual(render_phrase("aaz", font, 2), ["##"])
        self.assertEqual(render_phrase("aza", font, 4, gap=1), ["#..#"])
        self.assertEqual(render_phrase("aza", font, 3, gap=1), ["#.", "#"])

    def test_errors(self):
        with self.assertRaises(ValueError):
            render_phrase("H", FONT, 4)
        with self.assertRaises(ValueError):
            render_phrase("ac", TINY, 2)
        with self.assertRaises(ValueError):
            render_phrase("H?", FONT, 9)
        for kwargs in ({"max_width": 0}, {"max_width": -3}, {"gap": -1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                render_phrase("", FONT, **kwargs)
        self.assertEqual(render_phrase("a", TINY, 1), ["#"])

    def test_random_against_canvas(self):
        rng = random.Random(11)
        for _ in range(400):
            font = random_font(rng, "abcd", rng.randint(1, 3), [1, 2, 3, 4])
            text = "".join(rng.choice("abcd") for _ in range(rng.randint(1, 12)))
            self.assertEqual(render_word(text, font), paint(font, [text]))
            width, gap = rng.randint(4, 14), rng.randint(0, 2)
            lines = longest_prefix_lines(font, text, width, gap)
            self.assertEqual(render_phrase(text, font, width, gap), paint(font, lines, gap))

    def test_long_text(self):
        start = time.perf_counter()
        rows = render_phrase("HI" * 50_000, FONT, 400)
        self.assertEqual(len(rows), 1000 * 5)  # 100 glyphs take exactly 400 columns
        self.assertLess(time.perf_counter() - start, 5)


class EntryPointTest(unittest.TestCase):
    def test_face_decides(self):
        self.assertIn("Simple Font", RAW_FACES)
        self.assertIn("Compressed Font", RLE_FACES)
        self.assertEqual(render_text("HI", FONT), HI)
        self.assertEqual(render_text("HI", RLE_FONT), HI)

    def test_encoding_decides_first(self):
        self.assertEqual(render_text("HI", {**FONT, "face": "X", "encoding": "raw"}), HI)
        self.assertEqual(render_text("HI", {**RLE_FONT, "face": "Simple Font", "encoding": "rle"}), HI)

    def test_unknown_fonts(self):
        for font in (
            {**FONT, "face": "Other"}, {"chars": FONT["chars"]}, {**FONT, "encoding": "zip"},
            {**FONT, "encoding": None}, {**FONT, "face": "simple font"},
        ):
            for text in ("HI", ""):
                with self.subTest(font=font, text=text), self.assertRaises(ValueError):
                    render_text(text, font)


class EncoderTest(unittest.TestCase):
    def test_examples(self):
        for rows, encoded in (
            (["0000011100", "0111111111"], ["532", "19"]),
            (["11111"], ["05"]),
            (["0"], ["1"]),
            ([], []),
            (["", ""], ["", ""]),
            (["0" * 35], ["z"]),
            (["0" * 36], ["z01"]),
            (["1" * 36], ["0z01"]),
            (["0" * 70 + "1"], ["z0z1"]),
        ):
            with self.subTest(encoded=encoded):
                self.assertEqual(encode_rle(rows), encoded)
                self.assertEqual([unpack(row) for row in encoded], rows)
                self.assertEqual(decode_rle(encoded), rows)

    def test_errors(self):
        for rows in (["02"], ["0", "00"]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                encode_rle(rows)
        with self.assertRaises(ValueError):
            compress_font({"face": "Simple Font"})

    def test_random_round_trip(self):
        rng = random.Random(12)
        for _ in range(300):
            width = rng.randint(0, 90)
            rows = []
            for _ in range(rng.randint(0, 4)):
                row = ""
                while len(row) < width:
                    row += rng.choice("01") * rng.choice([1, 2, 34, 35, 36, 71])
                rows.append(row[:width])
            self.assertEqual([unpack(row) for row in encode_rle(rows)], rows)

    def test_compressed_font(self):
        expected = {**RLE_FONT, "face": "Simple Font", "encoding": "rle"}
        self.assertEqual(compress_font(FONT), expected)
        self.assertEqual(render_text("HI", expected), HI)
        self.assertEqual(FONT["chars"]["H"], H)
        self.assertNotIn("encoding", FONT)
        rng = random.Random(13)
        for _ in range(100):
            font = random_font(rng, "abc", 3, [1, 2, 5, 40])
            decoded = {
                ch: [unpack(row) for row in grid]
                for ch, grid in compress_font(font)["chars"].items()
            }
            self.assertEqual(decoded, font["chars"])


class WordWrapTest(unittest.TestCase):
    def check(self, text, width, lines):
        self.assertEqual(render_phrase_by_words(text, TINY, width), paint(TINY, lines))

    def test_breaks_between_words(self):
        self.check("bb a", 6, ["bb a"])
        self.check("bb a", 5, ["bb", "a"])
        self.check("a a a", 5, ["a a a"])
        self.check("a a a", 4, ["a a", "a"])

    def test_extra_spaces_are_dropped(self):
        self.check("  a   a ", 9, ["a a"])
        for text in ("", "   "):
            self.assertEqual(render_phrase_by_words(text, TINY, 5), [])

    def test_long_word_is_split(self):
        # The long word leaves the line of the first word, and "a" follows its tail.
        self.check("a aaaaa a", 4, ["a", "aaaa", "a a"])

    def test_only_the_space_separates_words(self):
        for text in ("a\na", "a\ta", "a\n", "\u00a0a"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_phrase_by_words(text, TINY, 9)
        font = {"face": "Simple Font", "chars": {"a": ["1"], "\t": ["00"]}}
        self.assertEqual(render_phrase_by_words("a\ta", font, 9), ["#..#"])

    def test_errors(self):
        for text, font, width in (
            ("a c", TINY, 2), ("a ?", TINY, 9), ("a a", font_of(a=["1"]), 9), ("a", TINY, 0),
        ):
            with self.subTest(text=text, width=width), self.assertRaises(ValueError):
                render_phrase_by_words(text, font, width)
        self.assertEqual(render_phrase_by_words(" a ", font_of(a=["1"]), 2), ["#"])

    def test_space_wider_than_a_line(self):
        font = {"face": "Simple Font", "chars": {"a": ["1"], " ": ["00000"]}}
        self.assertEqual(render_phrase_by_words("a a", font, 3), ["#", "#"])

    def test_random_against_simple_version(self):
        rng = random.Random(14)
        for _ in range(400):
            text = "".join(rng.choice("abc  ") for _ in range(rng.randint(0, 16)))
            width = rng.randint(3, 20)
            lines = []
            for word in text.split():
                if lines and width_of(TINY, lines[-1] + " " + word) <= width:
                    lines[-1] += " " + word
                else:
                    lines += longest_prefix_lines(TINY, word, width)
            self.check(text, width, lines)


class ReadWordTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(read_word(HI, FONT), "HI")
        self.assertEqual(read_word([], FONT), "")
        with self.assertRaises(ValueError):
            read_word(["##"], TINY)  # "aa" and "b" look the same

    def test_first_match_may_be_wrong(self):
        # Starting with "i" leaves two empty columns that no glyph explains.
        self.assertEqual(read_word(["#..#"], font_of(i=["1"], r=["100"])), "ri")

    def test_malformed_pictures(self):
        bad = {
            "unknown shape": ["..######"] + HI[1:],
            "short": HI[:4],
            "tall": HI + ["........"],
            "ragged": HI[:4] + ["#...###"],
            "extra column": [row + "." for row in HI],
            "no columns": [""] * 5,
            "other cells": ["0" * 8] * 5,
        }
        for name, rows in bad.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                read_word(rows, FONT)

    def test_malformed_fonts(self):
        for font in (
            {}, font_of(a=["1"], b=["1", "1"]), font_of(a=["1"], b=[""]), font_of(a=["1"], b=["x"]),
        ):
            with self.subTest(font=font), self.assertRaises(ValueError):
                read_word(["#"], font)

    def test_twin_shapes_fail_only_when_met(self):
        font = {"face": "Simple Font", "chars": {"O": ["11"], "0": ["11"], "a": ["10"]}}
        self.assertEqual(read_word(["#.#."], font), "aa")
        with self.assertRaises(ValueError):
            read_word(["#.##"], font)

    def test_long_ambiguous_and_long_clear(self):
        with self.assertRaises(ValueError):
            read_word(["#" * 3000], TINY)
        self.assertEqual(read_word(paint(FONT, ["HI" * 1000]), FONT), "HI" * 1000)

    def test_random_against_all_readings(self):
        rng = random.Random(15)
        seen = {0: 0, 1: 0, 2: 0}
        for _ in range(500):
            font = random_font(rng, "abc", rng.randint(1, 2), [1, 2, 3])
            if rng.random() < 0.7:
                text = "".join(rng.choice("abc") for _ in range(rng.randint(1, 4)))
                rows = paint(font, [text])
            else:
                width = rng.randint(1, 6)
                rows = ["".join(rng.choice("#.") for _ in range(width))
                        for _ in font["chars"]["a"]]
            readings = all_readings(font, rows)
            seen[min(2, len(readings))] += 1
            if len(readings) == 1:
                self.assertEqual(read_word(rows, font), readings[0])
            else:
                with self.assertRaises(ValueError):
                    read_word(rows, font)
        self.assertGreater(min(seen.values()), 20)


if __name__ == "__main__":
    unittest.main()
