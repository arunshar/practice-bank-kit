"""Tests for w012. They import only from the module `solution`."""

import random
import unittest

from solution import (
    format_hexdump,
    format_hexdump_table,
    iter_hexdump,
    parse_hexdump,
    render_input,
)

DIGITS = "0123456789abcdef"
# The 95 printable characters in code order, starting at 0x20.
PRINTABLE = (
    " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~"
)
WAYMO = b"Waymo driver\n\x00\x7f\x80##"
WAYMO_ROWS = [
    "00000000  57 61 79 6d 6f 20 64 72 69 76 65 72 0a 00 7f 80  Waymo driver....",
    "00000010  23 23  ##",
]


def brute_rows(data, width=16, group=1, align=False):
    """Build each row one character at a time, without format codes."""
    rows = []
    for index, value in enumerate(data):
        column = index % width
        if column == 0:
            offset, rest = "", index
            for _ in range(8):
                offset = DIGITS[rest % 16] + offset
                rest //= 16
            rows.append([offset, "", ""])
        if column and column % group == 0:
            rows[-1][1] += " "
        rows[-1][1] += DIGITS[value // 16] + DIGITS[value % 16]
        printable = 32 <= value < 32 + len(PRINTABLE)
        rows[-1][2] += PRINTABLE[value - 32] if printable else "."
    if align:
        full = 0
        for column in range(width):
            full += 2 + (1 if column and column % group == 0 else 0)
        for row in rows:
            while len(row[1]) < full:
                row[1] += " "
    return ["  ".join(row) for row in rows]


def random_bytes(rng, size):
    return bytes(rng.randrange(256) for _ in range(size))


class BaseFormatTest(unittest.TestCase):
    def test_source_example_1(self):
        self.assertEqual(render_input("2\n23 23\n"), "00000000  23 23  ##")

    def test_source_example_2(self):
        self.assertEqual(
            render_input("5\n41 00 20 7e ff\n"),
            "00000000  41 00 20 7e ff  A. ~.",
        )

    def test_added_example_two_rows(self):
        text = "18\n57 61 79 6d 6f 20 64 72 69 76 65 72 0a 00 7f 80 23 23\n"
        self.assertEqual(render_input(text), "\n".join(WAYMO_ROWS))
        self.assertEqual(format_hexdump(WAYMO), WAYMO_ROWS)

    def test_accepts_a_list_of_integers(self):
        self.assertEqual(format_hexdump([0x23, 0x23]), ["00000000  23 23  ##"])

    def test_empty(self):
        self.assertEqual(format_hexdump(b""), [])
        self.assertEqual(render_input("0\n\n"), "")
        self.assertEqual(render_input("0"), "")

    def test_printable_range_edges(self):
        self.assertEqual(
            format_hexdump(b"\x1f\x20\x7e\x7f"), ["00000000  1f 20 7e 7f  . ~."]
        )

    def test_row_borders(self):
        for size, count in ((1, 1), (15, 1), (16, 1), (17, 2), (32, 2), (33, 3)):
            with self.subTest(size=size):
                rows = format_hexdump(b"a" * size)
                self.assertEqual(len(rows), count)
                self.assertEqual(rows, brute_rows(b"a" * size))

    def test_preview_keeps_trailing_spaces(self):
        self.assertEqual(format_hexdump(b"a  "), ["00000000  61 20 20  a  "])

    def test_offsets_are_lowercase_hex_positions(self):
        rows = format_hexdump(bytes(0xB0))
        self.assertEqual(rows[1][:10], "00000010  ")
        self.assertEqual(rows[10][:10], "000000a0  ")

    def test_every_byte_value(self):
        self.assertEqual(format_hexdump(bytes(range(256))), brute_rows(range(256)))

    def test_invalid_values(self):
        for bad in (-1, 256, 1.5, "a", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                format_hexdump([0, bad])

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(300):
            data = random_bytes(rng, rng.randrange(70))
            self.assertEqual(format_hexdump(data), brute_rows(data))

    def test_largest_input(self):
        rows = format_hexdump(b"~" * 100_000)
        self.assertEqual(len(rows), 6250)
        self.assertEqual(rows[-1][:8], "00018690")


class RenderInputTest(unittest.TestCase):
    def test_uppercase_input_gives_lowercase_output(self):
        self.assertEqual(render_input("2\nFF 4A"), "00000000  ff 4a  .J")

    def test_malformed_input(self):
        bad_texts = (
            "", "  \n", "x\n23", "-1\n", "+1\n23", "\u0662\n23 23",
            "2\n23", "1\n23 23", "0\n23",
            "1\n3", "1\n023", "1\n+f", "1\n0x", "1\ngg", "1\n\u0661\u0662",
        )
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_input(text)


class TableTest(unittest.TestCase):
    def test_defaults_match_the_base_format(self):
        self.assertEqual(format_hexdump_table(WAYMO), WAYMO_ROWS)

    def test_reported_sample_row_with_pairs(self):
        rows = format_hexdump_table(bytes(16) + b"\x23\x23", group_size=2)
        self.assertEqual(rows[1], "00000010  2323  ##")

    def test_aligned_short_row(self):
        rows = format_hexdump_table(WAYMO, align=True)
        self.assertEqual(rows[0], WAYMO_ROWS[0])
        self.assertEqual(rows[1], "00000010  23 23" + " " * 42 + "  ##")
        self.assertEqual(rows[0].index("Waymo"), rows[1].index("##"))

    def test_group_that_does_not_divide_the_row(self):
        self.assertEqual(
            format_hexdump_table(b"abcdef", bytes_per_row=5, group_size=2, align=True),
            ["00000000  6162 6364 65  abcde", "00000005  66            f"],
        )

    def test_group_larger_than_the_row(self):
        self.assertEqual(
            format_hexdump_table(b"abc", bytes_per_row=2, group_size=9, align=True),
            ["00000000  6162  ab", "00000002  63    c"],
        )

    def test_empty_and_invalid(self):
        self.assertEqual(format_hexdump_table(b"", align=True), [])
        for options in (
            {"bytes_per_row": 0}, {"bytes_per_row": -1},
            {"group_size": 0}, {"group_size": -2},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                format_hexdump_table(b"abc", **options)
        with self.assertRaises(ValueError):
            format_hexdump_table([256])
        with self.assertRaises(ValueError):
            format_hexdump_table([-1])

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(400):
            data = random_bytes(rng, rng.randrange(60))
            width, group = rng.randint(1, 20), rng.randint(1, 8)
            align = rng.random() < 0.5
            self.assertEqual(
                format_hexdump_table(data, width, group, align),
                brute_rows(data, width, group, align),
            )


class StreamTest(unittest.TestCase):
    def test_no_bytes(self):
        self.assertEqual(list(iter_hexdump([])), [])
        self.assertEqual(list(iter_hexdump([b"", b""])), [])

    def test_random_chunk_borders(self):
        rng = random.Random(56)
        for _ in range(300):
            chunks = [random_bytes(rng, rng.randrange(40)) for _ in range(rng.randrange(8))]
            self.assertEqual(
                list(iter_hexdump(chunks)), brute_rows(b"".join(chunks))
            )

    def test_full_row_comes_before_the_next_chunk_is_read(self):
        read = []

        def source():
            for name, chunk in (("first", b"a" * 16), ("second", b"b")):
                read.append(name)
                yield chunk

        rows = iter_hexdump(source())
        self.assertEqual(next(rows), brute_rows(b"a" * 16)[0])
        self.assertEqual(read, ["first"])
        self.assertEqual(list(rows), ["00000010  62  b"])

    def test_invalid_value(self):
        with self.assertRaises(ValueError):
            list(iter_hexdump([[1, 2], [300]]))


    def test_one_byte_chunks_and_one_large_chunk(self):
        data = bytes(range(256)) + b"  "
        self.assertEqual(list(iter_hexdump(data[i:i + 1] for i in range(258))), brute_rows(data))
        self.assertEqual(list(iter_hexdump([data])), brute_rows(data))

    def test_reused_buffer(self):
        # A reader may fill the same buffer again for each chunk.
        def source():
            buffer = bytearray(10)
            for value in (0x41, 0x42, 0x43):
                buffer[:] = bytes([value]) * 10
                yield buffer

        expected = brute_rows(b"A" * 10 + b"B" * 10 + b"C" * 10)
        self.assertEqual(list(iter_hexdump(source())), expected)


class ParseTest(unittest.TestCase):
    def test_round_trip(self):
        rng = random.Random(78)
        for size in list(range(50)) + [500]:
            data = random_bytes(rng, size)
            self.assertEqual(parse_hexdump(brute_rows(data)), data)

    def test_preview_made_of_spaces(self):
        for size in (1, 2, 5, 16, 20):
            data = b" " * size
            self.assertEqual(parse_hexdump(brute_rows(data)), data)

    def test_preview_that_looks_like_a_row(self):
        data = b"  61  a 00000000"
        self.assertEqual(parse_hexdump(brute_rows(data)), data)

    def test_rejects_non_ascii_and_loose_hex_digits(self):
        for hex_part in ("\u0666\u0661", "6_1", "0x61", "+61", "-61", "61 "):
            with self.subTest(hex_part=hex_part), self.assertRaises(ValueError):
                parse_hexdump([f"00000000  {hex_part}  a"])

    def test_rejects_rows_that_are_not_a_dump(self):
        short, full = "00000000  61  a", brute_rows(b"a" * 16)[0]
        bad_dumps = (
            [""],
            ["00000000  61"],                      # The preview is missing.
            ["00000001  61  a"],                   # The offset is wrong.
            ["00000000  61  b"],                   # The preview is wrong.
            ["00000000  6A  j"],                   # Hex digits must be lowercase.
            ["00000000  zz  .."],
            ["00000000  161  a"],
            ["00000000    "],                      # The row has no bytes.
            [short, "00000001  61  a"],            # A short row is not last.
            [full + "a"],
            [full, full],
            ["00000000  " + " ".join(["61"] * 17) + "  " + "a" * 17],
        )
        for lines in bad_dumps:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                parse_hexdump(lines)


if __name__ == "__main__":
    unittest.main()
