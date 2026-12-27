"""Tests for f015. Every test imports only from the module named solution.

The tests for encode and decode never look at the encoded text, because the
question leaves the format free. Variants 1 to 3 fix a format and are checked exactly.
"""
import enum
import itertools
import random
import time
import unittest

from solution import (
    decode,
    decode_bytes,
    decode_scheme_2,
    decode_scheme_3,
    encode,
    encode_bytes,
    encode_scheme_2,
    encode_scheme_3,
    iter_decode,
)

LISTS = [
    ["snow", "flake"],
    [],
    [""],
    ["", ""],
    ["", "", "a", ""],
    ["a,b", "#", ";;", "\\"],
    ["12", "3#abc", "0"],
    ["\u00e9", "\u96ea", "\U0001f600"],
    ["\u00e9", "e\u0301"],
    ["same", "same", "same"],
    ["b", "a", "c", "a"],
    ["0", "00", "0#", "0#0#", "1#", "#1"],
    ["\u0661", "\u00b2", "\uff11#x"],
    ["line\nbreak", "\t\r\n", "\x00", " ", "  "],
    ["\\;", "\\\\", ";\\", "a\\", ";"],
    ["None", "[]", '["x"]', "null"],
    ["x" * 9, "x" * 10, "x" * 99, "x" * 100, "x" * 101],
]

WRONG_LISTS = [None, 5, "abc", "", ("a", "b"), {"a": 1}, {"a"}, b"ab", iter(["a"]),
               [None], [1], [b"a"], ["a", ["b"]], ["a", None]]

ENCODERS = (encode, encode_scheme_2, encode_scheme_3, encode_bytes)
PAIRS = (
    (encode, decode),
    (encode_scheme_2, decode_scheme_2),
    (encode_scheme_3, decode_scheme_3),
    (encode_bytes, decode_bytes),
)


def outcome(function, *args):
    """Return the result, or the text 'ValueError' when that error is raised."""
    try:
        return function(*args)
    except ValueError:
        return "ValueError"


def stream(chunks):
    return list(iter_decode(chunks))


def cut(rng, text):
    """Cut text into random chunks. Some of the chunks are empty."""
    chunks, position = [], 0
    while position < len(text):
        size = rng.choice([0, 1, 1, 2, 3, 7])
        chunks.append(text[position:position + size])
        position += size
    return chunks


def random_list(rng, alphabet="0129#a;\\\n\u00e9\u0661\U0001f600", items=6, longest=13):
    return ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))
            for _ in range(rng.randint(0, items))]


def small_lists(alphabet, items, longest):
    """Return every list with at most `items` strings of at most `longest` letters."""
    words = ["".join(letters) for size in range(longest + 1)
             for letters in itertools.product(alphabet, repeat=size)]
    return [list(choice) for count in range(items + 1)
            for choice in itertools.product(words, repeat=count)]


# ------------------------------------------------------------------ slow reference decoders
def slow_scheme_2(text):
    """Try every place to cut off the first string. Return the list or None."""
    if text == "":
        return []
    for end in range(len(text)):
        if text[end] != ";":
            continue
        raw, content, position = text[:end], "", 0
        while position < len(raw):
            if raw[position:position + 2] in ("\\\\", "\\;"):
                content += raw[position + 1]
                position += 2
            elif raw[position] in "\\;":
                break
            else:
                content += raw[position]
                position += 1
        else:
            rest = slow_scheme_2(text[end + 1:])
            return None if rest is None else [content] + rest
    return None


def slow_scheme_3(text, width):
    """Try every possible length for the first string. Return the list or None."""
    if text == "":
        return []
    for length in range(len(text) + 1):
        header = str(length)
        header = "0" * (width - len(header)) + header
        if len(header) == width and text.startswith(header) and width + length <= len(text):
            rest = slow_scheme_3(text[width + length:], width)
            return None if rest is None else [text[width:width + length]] + rest
    return None


def slow_bytes(data):
    """Try every possible size for the first string. Return the list or None."""
    if data == b"":
        return []
    for size in range(len(data) + 1):
        prefix = str(size).encode() + b"#"
        end = len(prefix) + size
        if data.startswith(prefix) and end <= len(data):
            try:
                text = data[len(prefix):end].decode("utf-8")
            except ValueError:
                return None
            rest = slow_bytes(data[end:])
            return None if rest is None else [text] + rest
    return None


# ------------------------------------------------------------------ base problem
class TestRoundTrip(unittest.TestCase):
    def test_all_lists_in_all_formats(self):
        for encoder, decoder in PAIRS:
            for strs in LISTS:
                with self.subTest(encoder=encoder.__name__, strs=strs):
                    result = decoder(encoder(strs))
                    self.assertIsInstance(result, list)
                    self.assertEqual(result, strs)

    def test_output_types(self):
        for strs in LISTS:
            self.assertIs(type(encode(strs)), str)
            self.assertIs(type(encode_bytes(strs)), bytes)

    def test_empty_list_differs_from_empty_strings(self):
        for encoder in ENCODERS:
            outputs = {encoder([""] * count) for count in range(5)}
            self.assertEqual(len(outputs), 5)

    def test_every_single_character(self):
        """Every character up to U+FFFF, so no choice of a special character can hide."""
        strs = [chr(code) for code in range(0x10000)]
        self.assertEqual(decode(encode(strs)), strs)
        self.assertEqual(decode_scheme_2(encode_scheme_2(strs)), strs)
        self.assertEqual(decode_scheme_3(encode_scheme_3(strs)), strs)
        self.assertEqual(stream([encode(strs)]), strs)

    def test_content_that_is_itself_encoded(self):
        for encoder, decoder in PAIRS[:3]:
            strs = ["a", "", "7"]
            for _ in range(6):
                strs = [encoder(strs), "", encoder(strs)]
                self.assertEqual(decoder(encoder(strs)), strs)

    def test_lengths_around_powers_of_ten(self):
        for size in [*range(0, 130), *range(990, 1012), 9999, 10000, 10001]:
            for fill in ("#", "1", "\\"):
                strs = [fill * size, "", fill * size]
                for encoder, decoder in PAIRS:
                    self.assertEqual(decoder(encoder(strs)), strs)

    def test_input_is_unchanged(self):
        for encoder in ENCODERS:
            strs = ["b", "", "a;"]
            encoder(strs)
            self.assertEqual(strs, ["b", "", "a;"])

    def test_lone_surrogate(self):
        strs = ["\ud800", "\udc00x"]
        for encoder, decoder in PAIRS[:3]:
            self.assertEqual(decoder(encoder(strs)), strs)
        self.assertRaises(ValueError, encode_bytes, strs)

    def test_str_subclasses_are_stored_by_their_characters(self):
        class Color(str, enum.Enum):
            RED = "r"

        class Loud(str):
            def __str__(self):
                return "something longer"

        for encoder, decoder in PAIRS:
            result = decoder(encoder([Color.RED, Loud("x"), Loud("")]))
            self.assertEqual(result, ["r", "x", ""])
            self.assertEqual({type(text) for text in result}, {str})

    def test_wrong_types(self):
        for encoder in ENCODERS:
            for value in WRONG_LISTS:
                with self.subTest(encoder=encoder.__name__, value=value):
                    self.assertRaises(ValueError, encoder, value)
        for decoder in (decode, decode_scheme_2, decode_scheme_3):
            for value in (None, 1, b"", ["a"], []):
                self.assertRaises(ValueError, decoder, value)
        for value in (None, 1, "", ["a"], bytearray()):
            self.assertRaises(ValueError, decode_bytes, value)


class TestAgainstBruteForce(unittest.TestCase):
    def test_random_round_trips(self):
        rng = random.Random(15)
        for _ in range(2500):
            strs = random_list(rng)
            for encoder, decoder in PAIRS:
                self.assertEqual(decoder(encoder(strs)), strs)
            self.assertEqual(stream(cut(rng, encode(strs))), strs)

    def test_different_lists_never_share_an_encoding(self):
        """Encode every small list and use the table as a reference decoder."""
        for encoder, decoder in PAIRS:
            table = {}
            for strs in small_lists("1#;\\", items=3, longest=2):
                encoded = encoder(strs)
                self.assertNotIn(encoded, table)
                table[encoded] = strs
            for encoded, strs in table.items():
                self.assertEqual(decoder(encoded), strs)

    def check_strict(self, text):
        """decode must refuse text, or return a list that encode turns into text."""
        result = outcome(decode, text)
        if result != "ValueError":
            self.assertEqual(encode(result), text)
        self.assertEqual(outcome(stream, [text]), result, text)
        self.assertEqual(outcome(stream, list(text)), result, text)

    def test_every_short_text_is_refused_or_is_a_real_encoding(self):
        for size in range(7):
            for letters in itertools.product("01#a", repeat=size):
                self.check_strict("".join(letters))
        for size in range(5):
            for letters in itertools.product("0129#;\\ +-_\u0661\u00b2", repeat=size):
                self.check_strict("".join(letters))

    def test_damaged_text(self):
        """Change real encodings in one or two places."""
        rng = random.Random(150)
        for _ in range(4000):
            text = encode(random_list(rng, "012#a", items=4, longest=12))
            for _ in range(rng.randint(1, 2)):
                spot = rng.randint(0, len(text))
                insert = rng.choice(["", "0", "1", "2", "#", "a", "\u0661"])
                text = text[:spot] + insert + text[spot + rng.randint(0, 1):]
            self.check_strict(text)

    def test_huge_numbers_are_refused(self):
        for text in ("9" * 6000, "9" * 6000 + "#", "999999999#a", "9" * 6000 + ";"):
            self.check_strict(text)

    def test_fixed_formats_on_every_short_input(self):
        for size in range(7):
            for letters in itertools.product("a;\\", repeat=size):
                text = "".join(letters)
                expected = slow_scheme_2(text)
                self.assertEqual(outcome(decode_scheme_2, text),
                                 "ValueError" if expected is None else expected, text)
            for letters in itertools.product("012a", repeat=size):
                text = "".join(letters)
                for width in (1, 2):
                    expected = slow_scheme_3(text, width)
                    self.assertEqual(outcome(decode_scheme_3, text, width),
                                     "ValueError" if expected is None else expected, text)
        for size in range(6):
            for values in itertools.product(b"012#\xc3\xa9", repeat=size):
                data = bytes(values)
                expected = slow_bytes(data)
                self.assertEqual(outcome(decode_bytes, data),
                                 "ValueError" if expected is None else expected, data)


# ------------------------------------------------------------------ variants
class TestScheme2(unittest.TestCase):
    def test_known_outputs(self):
        cases = [([], ""), ([""], ";"), (["", ""], ";;"), (["a;b", ""], "a\\;b;;"),
                 (["\\"], "\\\\;"), (["\\;"], "\\\\\\;;"), (["id", "name"], "id;name;")]
        for strs, encoded in cases:
            with self.subTest(strs):
                self.assertEqual(encode_scheme_2(strs), encoded)
                self.assertEqual(decode_scheme_2(encoded), strs)

    def test_malformed(self):
        for text in ("a", "a;b", "\\", "a\\", "a\\;", "\\a;", ";x"):
            with self.subTest(text):
                self.assertRaises(ValueError, decode_scheme_2, text)


class TestScheme3(unittest.TestCase):
    def test_known_outputs(self):
        self.assertEqual(encode_scheme_3([]), "")
        self.assertEqual(encode_scheme_3(["ab"]), "00000002ab")
        self.assertEqual(encode_scheme_3(["ab", ""], width=3), "002ab000")
        self.assertEqual(encode_scheme_3(["\U0001f600"], width=1), "1\U0001f600")
        self.assertEqual(decode_scheme_3("002ab000", width=3), ["ab", ""])

    def test_longest_string_that_fits(self):
        for width in (1, 2, 3):
            longest = "x" * (10**width - 1)
            self.assertEqual(decode_scheme_3(encode_scheme_3([longest], width), width), [longest])
            self.assertRaises(ValueError, encode_scheme_3, [longest + "x"], width)

    def test_malformed(self):
        for text in ("0", "00", "001", "002a", "001ab", "00", "+01a", " 1a", "0_1a",
                     "00\u0661a", "00\u00b2ab", "-01", "000x"):
            with self.subTest(text):
                self.assertRaises(ValueError, decode_scheme_3, text, 3)

    def test_bad_width(self):
        for width in (0, -1, None, "3", 2.0, True):
            self.assertRaises(ValueError, encode_scheme_3, ["a"], width)
            self.assertRaises(ValueError, encode_scheme_3, [], width)
            self.assertRaises(ValueError, decode_scheme_3, "1a", width)
            self.assertRaises(ValueError, decode_scheme_3, "", width)


class TestBytes(unittest.TestCase):
    def test_size_counts_bytes(self):
        self.assertEqual(encode_bytes([]), b"")
        self.assertEqual(encode_bytes(["", "a#"]), b"0#2#a#")
        self.assertEqual(encode_bytes(["\u00e9", "\U0001f600"]),
                         b"2#\xc3\xa94#\xf0\x9f\x98\x80")

    def test_malformed(self):
        for data in (b"1", b"#", b"2#a", b"01#a", b"00#", b"+1#a", b"0#x", b"-1#",
                     b"1#\xc3", b"1#\xc31#\xa9", b"3#\xed\xa0\x80", b"9" * 6000 + b"#"):
            with self.subTest(data[:20]):
                self.assertRaises(ValueError, decode_bytes, data)


class TestStream(unittest.TestCase):
    def test_every_cut_into_two(self):
        for strs in LISTS:
            text = encode(strs)
            self.assertEqual(stream(list(text)), strs)
            for spot in range(len(text) + 1):
                self.assertEqual(stream([text[:spot], "", text[spot:]]), strs)

    def test_no_chunks_and_wrong_chunks(self):
        self.assertEqual(stream([]), decode(encode([])))
        for chunks in ([None], [b""], [1], [encode(["a"]), None]):
            self.assertRaises(ValueError, stream, chunks)

    def test_strings_come_out_early(self):
        strs = ["first", "", "third"] * 20
        text = encode(strs)
        taken = []

        def source():
            for character in text:
                taken.append(character)
                yield character
            raise AssertionError("another chunk was requested after the last character")

        reader = iter_decode(source())
        self.assertEqual(next(reader), "first")
        self.assertLess(len(taken), len(text) // 4)
        self.assertEqual([next(reader) for _ in strs[1:]], strs[1:])

    def test_last_empty_string_needs_no_more_input(self):
        def source():
            yield encode(["a", ""])
            raise AssertionError("another chunk was requested")

        reader = iter_decode(source())
        self.assertEqual([next(reader), next(reader)], ["a", ""])

    def test_limit(self):
        fits = encode(["", "aaaaa"])
        self.assertEqual(list(iter_decode([fits], max_length=5)), ["", "aaaaa"])
        self.assertEqual(list(iter_decode(fits, max_length=5)), ["", "aaaaa"])
        too_long = encode(["a" * 6])
        self.assertRaises(ValueError, list, iter_decode([too_long], max_length=5))
        self.assertRaises(ValueError, list, iter_decode(too_long, max_length=5))

    def test_limit_stops_reading_early(self):
        taken = []

        def source():
            for character in encode(["a" * 5000]):
                taken.append(character)
                yield character

        self.assertRaises(ValueError, list, iter_decode(source(), max_length=20))
        self.assertLess(len(taken), 100)


class TestSpeed(unittest.TestCase):
    def test_full_size_input(self):
        """Use 10^5 strings and 10^6 characters. Quadratic copying would take far longer."""
        many = ["#;\\1234567"] * 10**5
        one = ["#" * 10**6]
        start = time.perf_counter()
        for strs in (many, one):
            for encoder, decoder in PAIRS:
                self.assertEqual(decoder(encoder(strs)), strs)
            self.assertEqual(stream([encode(strs)]), strs)
            self.assertEqual(stream(encode(strs)), strs)
        self.assertLess(time.perf_counter() - start, 6)


class TestAdversarial(unittest.TestCase):
    def test_header_wider_than_the_int_conversion_limit(self):
        # int() refuses more than 4300 digits, and leading zeros count as digits.
        for width in (4300, 4301, 5000):
            strs = ["ab", "", "0" * 12]
            self.assertEqual(decode_scheme_3(encode_scheme_3(strs, width), width), strs)
            self.assertRaises(ValueError, decode_scheme_3, "9" * width + "a", width)

    def test_scheme_3_content_that_ends_exactly_or_one_short(self):
        for size in (9, 10, 11, 99, 100):
            text = encode_scheme_3(["7" * size], 3)
            self.assertEqual(decode_scheme_3(text, 3), ["7" * size])
            self.assertRaises(ValueError, decode_scheme_3, text[:-1], 3)

    def test_stream_keeps_early_strings_before_a_late_error(self):
        reader = iter_decode(["1#a0", "#2#b"])
        self.assertEqual([next(reader), next(reader)], ["a", ""])
        self.assertRaises(ValueError, next, reader)


if __name__ == "__main__":
    unittest.main()
