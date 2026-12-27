"""Tests for b056. Every test imports only from the module named solution."""
import enum
import itertools
import json
import random
import time
import unittest

from solution import (
    deserialize,
    deserialize_bytes,
    deserialize_escaped,
    iter_entries,
    run_request,
    serialize,
    serialize_bytes,
    serialize_escaped,
)

STORES = [
    {},
    {"": ""},
    {"": "1#a"},
    {"a": ""},
    {"b": "", "a": "x#"},
    {"#": "##", "1#": "2#", "12": "0"},
    {"10": "ten", "9": "nine", "1": "one"},
    {"B": "upper", "a": "lower", "ab": "longer"},
    {"line\nbreak": "tab\t\r\n", " ": "\x00"},
    {"\u00e9": "one character", "e\u0301": "two characters"},
    {"\U0001f600": "\u4f60\u597d", "\uffff": "\u0661"},
    {";": "\\", "\\;": ";;\\\\", "\\": ""},
    {"k" * 10: "v" * 100, "k" * 9: "v" * 99},
]


# ------------------------------------------------------------------ brute-force model
def slow_serialize(data):
    """Pick the smallest remaining key again and again, comparing lists of code points."""
    left = list(data.items())
    out = str(len(left)) + "#"
    while left:
        best = left[0]
        for item in left:
            if [ord(c) for c in item[0]] < [ord(c) for c in best[0]]:
                best = item
        left.remove(best)
        for text in best:
            out += str(sum(1 for _ in text)) + "#" + text
    return out


def slow_text(encoded, start):
    """Try every possible length. Return (content, next position) or None."""
    for length in range(len(encoded) - start + 1):
        prefix = str(length) + "#"
        end = start + len(prefix) + length
        if encoded.startswith(prefix, start) and end <= len(encoded):
            return encoded[start + len(prefix):end], end
    return None


def slow_entries(encoded):
    """Return the list of pairs in input order, or None when the input is malformed."""
    for count in range(len(encoded) + 1):
        if encoded.startswith(str(count) + "#"):
            break
    else:
        return None
    position = len(str(count)) + 1
    entries = []
    for _ in range(count):
        texts = []
        for _ in range(2):
            found = slow_text(encoded, position)
            if found is None:
                return None
            texts.append(found[0])
            position = found[1]
        entries.append(tuple(texts))
    keys = [key for key, _ in entries]
    if position != len(encoded) or len(set(keys)) != len(keys):
        return None
    return entries


def outcome(function, *args):
    """Return the result, or the text 'ValueError' when that error is raised."""
    try:
        return function(*args)
    except ValueError:
        return "ValueError"


def stream(chunks):
    return list(iter_entries(chunks))


def cut(rng, text):
    """Cut text into random chunks. Some of the chunks are empty."""
    chunks, position = [], 0
    while position < len(text):
        size = rng.choice([0, 1, 1, 2, 3, 7])
        chunks.append(text[position:position + size])
        position += size
    return chunks


def random_store(rng, alphabet="012#a;\\\n\u00e9\U0001f600", entries=5, longest=12):
    def text():
        return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))

    return {text(): text() for _ in range(rng.randint(0, entries))}


# ------------------------------------------------------------------ base problem
class TestSerialize(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(serialize({"a": "x"}), "1#1#a1#x")
        self.assertEqual(serialize({"b": "", "a": "x#"}), "2#1#a2#x#1#b0#")

    def test_own_examples(self):
        self.assertEqual(serialize({}), "0#")
        self.assertEqual(serialize({"": "1#a"}), "1#0#3#1#a")
        self.assertEqual(serialize({"": ""}), "1#0#0#")

    def test_length_counts_characters(self):
        self.assertEqual(serialize({"\u00e9": "\U0001f600"}), "1#1#\u00e91#\U0001f600")

    def test_two_digit_numbers(self):
        self.assertEqual(serialize({"k" * 9: "v" * 10}), "1#9#" + "k" * 9 + "10#" + "v" * 10)
        ten = {str(i): "" for i in range(10)}
        self.assertTrue(serialize(ten).startswith("10#1#00#1#10#"))

    def test_keys_are_in_code_point_order(self):
        self.assertEqual(
            serialize({"a": "", "B": "", "10": "", "9": "", "": "", "1": ""}),
            "6#0#0#1#10#2#100#1#90#1#B0#1#a0#",
        )
        # UTF-16 code units would order these two keys the other way round.
        self.assertEqual(
            serialize({"\U0001f600": "", "\uffff": ""}), "2#1#\uffff0#1#\U0001f6000#"
        )

    def test_insertion_order_does_not_matter_and_input_is_unchanged(self):
        data = {"b": "1", "a": "2"}
        self.assertEqual(serialize(data), serialize({"a": "2", "b": "1"}))
        self.assertEqual(list(data.items()), [("b", "1"), ("a", "2")])

    def test_wrong_types(self):
        bad = [None, [], "a", [("a", "b")], {"a": 1}, {1: "a"}, {"a": None}, {"a": b"x"}, {b"a": "x"}]
        for function in (serialize, serialize_bytes, serialize_escaped):
            for data in bad:
                with self.subTest(function=function.__name__, data=data):
                    self.assertRaises(ValueError, function, data)


    def test_str_subclasses_are_stored_by_their_characters(self):
        class Color(str, enum.Enum):
            RED = "r"

        class Loud(str):
            def __str__(self):
                return "something longer"

        for data in ({Color.RED: "x"}, {"k": Color.RED}, {Loud("r"): Loud("")}):
            plain = {str.__str__(k): str.__str__(v) for k, v in data.items()}
            with self.subTest(data=data):
                self.assertEqual(deserialize(serialize(data)), plain)
                self.assertEqual(deserialize_bytes(serialize_bytes(data)), plain)
                self.assertEqual(deserialize_escaped(serialize_escaped(data)), plain)


class TestDeserialize(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(deserialize("1#1#a1#x"), {"a": "x"})
        self.assertEqual(deserialize("2#1#a2#x#1#b0#"), {"a": "x#", "b": ""})
        self.assertEqual(deserialize("0#"), {})
        self.assertEqual(deserialize("1#0#3#1#a"), {"": "1#a"})

    def test_round_trip(self):
        for data in STORES:
            with self.subTest(data=data):
                self.assertEqual(deserialize(serialize(data)), data)

    def test_content_that_is_itself_an_encoded_store(self):
        data = {"a": "x"}
        for _ in range(6):
            data = {serialize(data): serialize(data), "#": "0#"}
            self.assertEqual(deserialize(serialize(data)), data)
            self.assertEqual(stream([serialize(data)]), sorted(data.items()))

    def test_every_length_across_the_digit_boundaries(self):
        """The number reader limits the digit count, so check 9/10, 99/100 and 999/1000."""
        for size in range(1100):
            for data in ({"": "#" * size}, {"1" * size: ""}):
                encoded = serialize(data)
                self.assertEqual(deserialize(encoded), data)
                self.assertRaises(ValueError, deserialize, encoded[:-1])
                self.assertRaises(ValueError, deserialize, encoded + "#")

    def test_text_format_keeps_a_lone_surrogate(self):
        data = {"\ud800": "\udc00"}
        self.assertEqual(deserialize(serialize(data)), data)

    def test_unsorted_entries_are_accepted_in_input_order(self):
        self.assertEqual(list(deserialize("2#1#b1#x1#a1#y").items()), [("b", "x"), ("a", "y")])

    def test_malformed(self):
        cases = {
            "nothing": "",
            "only a mark": "#",
            "no mark": "0",
            "extra after an empty store": "0#x",
            "extra after the last entry": "1#1#a1#xy",
            "count too small": "1#1#a1#x1#b1#y",
            "count too large": "2#1#a1#x",
            "missing value": "1#1#a",
            "value one short": "1#1#a2#x",
            "key one short": "1#1#",
            "missing number": "1##1#x",
            "letters in a number": "1#a#a1#x",
            "negative count": "-1#",
            "negative length": "1#1#a-1#x",
            "plus sign": "1#+1#a1#x",
            "space": "1# 1#a1#x",
            "underscore": "1#1_0#aaaaaaaaaa1#x",
            "leading zero in the count": "01#1#a1#x",
            "leading zero in a length": "1#01#a1#x",
            "double zero": "00#",
            "Arabic digit": "\u0661#1#a1#x",
            "Arabic digit in a length": "1#1#a\u0661#x",
            "superscript digit": "1#1#a\u00b2#xx",
            "repeated key": "2#1#a1#x1#a1#y",
            "repeated empty key": "2#0#0#0#0#",
            "huge number": "9" * 6000 + "#",
            "huge length": "1#" + "9" * 6000 + "#a0#",
        }
        for name, encoded in cases.items():
            with self.subTest(name):
                self.assertRaises(ValueError, deserialize, encoded)
                self.assertRaises(ValueError, stream, [encoded])
                self.assertRaises(ValueError, deserialize_bytes, encoded.encode())

    def test_every_strict_prefix_is_rejected(self):
        for data in STORES:
            encoded = serialize(data)
            for size in range(len(encoded)):
                self.assertRaises(ValueError, deserialize, encoded[:size])
                self.assertRaises(ValueError, stream, [encoded[:size]])

    def test_wrong_types(self):
        for value in (None, 1, b"0#", ["0#"]):
            self.assertRaises(ValueError, deserialize, value)
        for value in (None, 1, "0#", ["0#"]):
            self.assertRaises(ValueError, deserialize_bytes, value)
        self.assertRaises(ValueError, deserialize_escaped, b"")


class TestAgainstBruteForce(unittest.TestCase):
    def check_decoders(self, encoded, chunks):
        entries = slow_entries(encoded)
        expected = "ValueError" if entries is None else dict(entries)
        self.assertEqual(outcome(deserialize, encoded), expected, encoded)
        rising = entries is not None and all(
            a[0] < b[0] for a, b in zip(entries, entries[1:])
        )
        self.assertEqual(outcome(stream, chunks), entries if rising else "ValueError", encoded)

    def test_every_short_string(self):
        """Check every string of up to 6 characters over a small alphabet."""
        for size in range(7):
            for letters in itertools.product("01#a", repeat=size):
                encoded = "".join(letters)
                self.check_decoders(encoded, [encoded])

    def test_random_round_trips(self):
        rng = random.Random(56)
        for _ in range(1500):
            data = random_store(rng)
            encoded = serialize(data)
            self.assertEqual(encoded, slow_serialize(data))
            self.assertEqual(deserialize(encoded), data)
            self.assertEqual(dict(stream(cut(rng, encoded))), data)
            self.assertEqual(deserialize_bytes(serialize_bytes(data)), data)
            self.assertEqual(deserialize_escaped(serialize_escaped(data)), data)

    def test_random_damage(self):
        """Change a valid string in one or two places and compare with the slow decoder."""
        rng = random.Random(560)
        still_valid = 0
        for _ in range(6000):
            encoded = serialize(random_store(rng, "012#a", entries=3, longest=3))
            for _ in range(rng.randint(1, 2)):
                spot = rng.randint(0, len(encoded))
                insert = rng.choice(["", "0", "1", "2", "#", "a"])
                encoded = encoded[:spot] + insert + encoded[spot + rng.randint(0, 1):]
            still_valid += slow_entries(encoded) is not None
            self.check_decoders(encoded, cut(rng, encoded))
        self.assertGreater(still_valid, 300)  # both outcomes are covered


# ------------------------------------------------------------------ variants
class TestWrapper(unittest.TestCase):
    def test_source_example(self):
        request = '{"operation":"serialize","data":{"b":"","a":"x#"}}'
        self.assertEqual(run_request(request), '"2#1#a2#x#1#b0#"')

    def test_deserialize_request(self):
        request = '{"operation":"deserialize","data":"1#2#k\\n1#7"}'
        self.assertEqual(run_request(request), '{"k\\n": "7"}')

    def test_round_trip(self):
        for data in STORES:
            text = json.loads(run_request(json.dumps({"operation": "serialize", "data": data})))
            answer = run_request(json.dumps({"operation": "deserialize", "data": text}))
            self.assertEqual(json.loads(answer), data)

    def test_bad_requests(self):
        for request in (
            "", "[]", "{}", '"serialize"', '{"operation":"serialize"}', '{"data":{}}',
            '{"operation":"other","data":{}}', '{"operation":"serialize","data":{"a":1}}',
            '{"operation":"deserialize","data":{}}', '{"operation":"deserialize","data":"1#"}',
        ):
            with self.subTest(request):
                self.assertRaises(ValueError, run_request, request)


class TestBytes(unittest.TestCase):
    def test_length_counts_bytes(self):
        self.assertEqual(serialize_bytes({"a": "x#"}), b"1#1#a2#x#")
        self.assertEqual(
            serialize_bytes({"\u00e9": "\U0001f600"}), b"1#2#\xc3\xa94#\xf0\x9f\x98\x80"
        )

    def test_round_trip_and_key_order(self):
        for data in STORES:
            encoded = serialize_bytes(data)
            self.assertEqual(deserialize_bytes(encoded), data)
            keys = [key.encode() for key in deserialize_bytes(encoded)]
            self.assertEqual(keys, sorted(keys))

    def test_length_that_cuts_a_character(self):
        self.assertRaises(ValueError, deserialize_bytes, b"1#1#\xc31#\xa9")

    def test_lone_surrogate(self):
        self.assertRaises(ValueError, serialize_bytes, {"\ud800": ""})
        self.assertRaises(ValueError, deserialize_bytes, b"1#3#\xed\xa0\x800#")


class TestStream(unittest.TestCase):
    def test_every_cut_into_two(self):
        for data in STORES:
            encoded = serialize(data)
            expected = sorted(data.items())
            self.assertEqual(stream(list(encoded)), expected)
            for spot in range(len(encoded) + 1):
                self.assertEqual(stream([encoded[:spot], "", encoded[spot:]]), expected)

    def test_an_entry_comes_out_as_soon_as_it_is_complete(self):
        taken = []

        def source():
            for chunk in ("2#1#a", "1#x", "1#b0#", ""):
                taken.append(chunk)
                yield chunk

        entries = iter_entries(source())
        self.assertEqual(next(entries), ("a", "x"))
        self.assertEqual(taken, ["2#1#a", "1#x"])
        self.assertEqual(next(entries), ("b", ""))
        self.assertEqual(taken, ["2#1#a", "1#x", "1#b0#"])
        self.assertRaises(StopIteration, next, entries)

    def test_keys_must_rise(self):
        self.assertRaises(ValueError, stream, ["2#1#b0#1#a0#"])
        self.assertRaises(ValueError, stream, ["2#1#a0#1#a0#"])
        self.assertRaises(ValueError, stream, ["2#0#0#0#0#"])

    def test_no_chunks_and_wrong_chunks(self):
        for chunks in ([], [""], [b"0#"], [None]):
            self.assertRaises(ValueError, stream, chunks)

    def test_extra_data_in_a_later_chunk(self):
        self.assertRaises(ValueError, stream, ["0#", "", "x"])

    def test_limit(self):
        self.assertEqual(list(iter_entries(["1#5#aaaaa0#"], max_number=5)), [("aaaaa", "")])
        self.assertRaises(ValueError, list, iter_entries(["1#6#aaaaaa0#"], max_number=5))
        self.assertRaises(ValueError, next, iter_entries(itertools.repeat("9")))


class TestEscaped(unittest.TestCase):
    def test_known_outputs(self):
        self.assertEqual(serialize_escaped({}), "")
        self.assertEqual(serialize_escaped({"": ""}), ";;")
        self.assertEqual(serialize_escaped({"b": ";", "a": "\\"}), "a;\\\\;b;\\;;")

    def test_round_trip(self):
        for data in STORES:
            self.assertEqual(deserialize_escaped(serialize_escaped(data)), data)

    def test_malformed(self):
        for encoded in ("a", ";", "a;", "a;b", "a;b\\", "a;b\\;", "a;\\b;", "a;x;a;y;", ";;;;", "a;b;c;"):
            with self.subTest(encoded):
                self.assertRaises(ValueError, deserialize_escaped, encoded)

    def test_lost_entry_goes_unnoticed_without_a_count(self):
        whole = {"a": "1", "b": "2"}
        self.assertEqual(deserialize_escaped(serialize_escaped(whole)[:4]), {"a": "1"})
        self.assertRaises(ValueError, deserialize, serialize(whole)[:-6])


class TestSpeed(unittest.TestCase):
    def test_full_size_input(self):
        """Use 10^5 entries and 10^6 characters. Quadratic copying would take far longer."""
        rng = random.Random(7)
        names = [f"{i:06d}" for i in range(10**5)]
        rng.shuffle(names)
        data = {name: "#;\\1" for name in names}
        big = {"k": "#" * (10**6 - 1)}
        start = time.perf_counter()
        encoded = serialize(data)
        self.assertEqual(deserialize(encoded), data)
        self.assertEqual(deserialize_bytes(serialize_bytes(data)), data)
        self.assertEqual(dict(iter_entries([encoded])), data)
        self.assertEqual(deserialize_escaped(serialize_escaped(data)), data)
        self.assertEqual(deserialize(serialize(big)), big)
        self.assertEqual(dict(iter_entries(serialize(big))), big)
        self.assertLess(time.perf_counter() - start, 6)


if __name__ == "__main__":
    unittest.main()
