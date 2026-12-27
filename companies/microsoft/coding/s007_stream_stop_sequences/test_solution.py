import random
import unittest

from solution import (
    StopSequenceFilter,
    stream_bytes_until_stop,
    stream_token_ids_until_stop,
    stream_until_stop,
)


def brute_match(text, stops):
    """Return (end, length) of the first stop to end, longest on a tie."""
    for end in range(1, len(text) + 1):
        lengths = [len(s) for s in stops if text[:end].endswith(s)]
        if lengths:
            return end, max(lengths)
    return None


def brute_output(text, stops):
    match = brute_match(text, stops)
    return text if match is None else text[: match[0] - match[1]]


def brute_safe_count(text, stops):
    """Characters of text that stay in the output whatever comes next.

    Only a stop that begins inside text can take characters back, so it is
    enough to try each way to complete a stop that has already begun.
    """
    if brute_match(text, stops):
        return len(brute_output(text, stops))
    safe = len(text)
    for stop in stops:
        for size in range(1, len(stop)):
            if text.endswith(stop[:size]):
                safe = min(safe, len(brute_output(text + stop[size:], stops)))
    return safe


def split_randomly(rng, text):
    chunks, start = [], 0
    while start < len(text):
        size = rng.randint(0, 4)
        chunks.append(text[start : start + size])
        start += size
    return chunks


class ExampleTests(unittest.TestCase):
    def check(self, chunks, stops, pieces):
        self.assertEqual(list(stream_until_stop(chunks, stops)), pieces)

    def test_split_stop(self):
        self.check(["Hello <e", "nd> extra"], ["<end>"], ["Hello "])

    def test_false_alarm(self):
        self.check(["a<e", "m>b"], ["<end>"], ["a", "<em>b"])

    def test_first_to_end_wins(self):
        self.check(["x", "a", "b", "c", "d"], ["abcd", "bc"], ["x", "a"])

    def test_longest_wins_when_both_end_together(self):
        self.check(["xa", "bc"], ["bc", "abc"], ["x"])

    def test_overlapping_start(self):
        self.check(["aa", "ab", "z"], ["aab"], ["a"])

    def test_stream_ends_inside_a_partial_stop(self):
        self.check(["hi #", "#"], ["###"], ["hi ", "##"])

    def test_include_stop(self):
        got = list(stream_until_stop(["Hello <e", "nd> extra"], ["<end>"], include_stop=True))
        self.assertEqual(got, ["Hello <e", "nd>"])


class EdgeTests(unittest.TestCase):
    def test_no_chunks_and_empty_chunks(self):
        self.assertEqual(list(stream_until_stop([], ["x"])), [])
        self.assertEqual(list(stream_until_stop(["", "a", "", "b"], ["x"])), ["a", "b"])

    def test_no_stops(self):
        self.assertEqual(list(stream_until_stop(["ab", "c"], [])), ["ab", "c"])

    def test_stop_at_very_start_and_whole_stream(self):
        self.assertEqual(list(stream_until_stop(["a", "b"], ["ab"])), [])

    def test_single_character_stop_never_delays(self):
        self.assertEqual(list(stream_until_stop(["ab", "c.d"], ["."])), ["ab", "c"])

    def test_two_stops_in_one_chunk(self):
        self.assertEqual(list(stream_until_stop(["pYqXr"], ["X", "Y"])), ["p"])

    def test_duplicate_stops(self):
        self.assertEqual(list(stream_until_stop(["pab"], ["ab", "ab"])), ["p"])

    def test_fallback_to_another_stop(self):
        # "abcx" fails at "d", and "bcd" is already three characters in.
        self.assertEqual(list(stream_until_stop(["ab", "cd"], ["abcx", "bcd"])), ["a"])

    def test_source_is_not_read_after_the_stop(self):
        read = []

        def source():
            for chunk in ["a", "<", ">", "never"]:
                read.append(chunk)
                yield chunk

        self.assertEqual(list(stream_until_stop(source(), ["<>"])), ["a"])
        self.assertEqual(read, ["a", "<", ">"])

    def test_pieces_arrive_before_the_next_chunk_is_read(self):
        read = []

        def source():
            for chunk in ["one", "two"]:
                read.append(chunk)
                yield chunk

        stream = stream_until_stop(source(), ["#"])
        self.assertEqual(next(stream), "one")
        self.assertEqual(read, ["one"])

    def test_non_ascii_text(self):
        self.assertEqual(list(stream_until_stop(["caf\u00e9 \u505c", "\u6b62!"], ["\u505c\u6b62"])), ["caf\u00e9 "])

    def test_matching_is_exact(self):
        self.assertEqual("".join(stream_until_stop(["Stop"], ["stop"])), "Stop")

    def test_long_stop_and_long_stream(self):
        stop = "a" * 5000 + "b"
        chunks = ["a" * 1000] * 100 + ["b", "tail"]
        self.assertEqual(sum(map(len, stream_until_stop(chunks, [stop]))), 95000)


class FilterTests(unittest.TestCase):
    def test_state_and_calls_after_stop(self):
        f = StopSequenceFilter(["bc", "abc"])
        self.assertEqual(f.feed("xab"), "x")
        self.assertFalse(f.stopped)
        self.assertIsNone(f.matched)
        self.assertEqual(f.feed("cq"), "")
        self.assertTrue(f.stopped)
        self.assertEqual(f.matched, "abc")
        self.assertEqual(f.feed("more"), "")
        self.assertEqual(f.finish(), "")

    def test_finish(self):
        f = StopSequenceFilter(["ab"])
        self.assertEqual(f.feed("xa"), "x")
        self.assertEqual(f.finish(), "a")
        self.assertEqual(f.finish(), "")
        self.assertFalse(f.stopped)
        with self.assertRaises(ValueError):
            f.feed("b")

    def test_finish_with_include_stop_does_not_repeat_text(self):
        f = StopSequenceFilter(["ab"], include_stop=True)
        self.assertEqual(f.feed("xa"), "xa")
        self.assertEqual(f.finish(), "")

    def test_bad_input(self):
        for stops in ("ab", [""], ["a", ""], [3], [None]):
            with self.subTest(stops=stops), self.assertRaises(ValueError):
                StopSequenceFilter(stops)
        with self.assertRaises(ValueError):
            StopSequenceFilter(["a"]).feed(b"a")


class VariantTests(unittest.TestCase):
    def test_token_ids(self):
        got = list(stream_token_ids_until_stop([5, 7, 7, 9, 1], [[7, 9], [2]]))
        self.assertEqual(got, [5, 7])
        self.assertEqual(list(stream_token_ids_until_stop([5, 7], [[7, 9]])), [5, 7])
        # Id 79 must not look like id 7 followed by id 9.
        self.assertEqual(list(stream_token_ids_until_stop([79], [[7, 9]])), [79])

    def test_bad_token_ids(self):
        for stops in ([[]], [[-1]], [[True]], [["7"]]):
            with self.subTest(stops=stops), self.assertRaises(ValueError):
                stream_token_ids_until_stop([1], stops)
        with self.assertRaises(ValueError):
            list(stream_token_ids_until_stop([1, -2], [[3]]))

    def test_bytes_split_inside_a_character(self):
        data = "h\u00e9 \u505c\u6b62 x".encode("utf-8")
        chunks = [data[i : i + 1] for i in range(len(data))]
        self.assertEqual("".join(stream_bytes_until_stop(chunks, ["\u505c\u6b62"])), "h\u00e9 ")

    def test_truncated_bytes(self):
        self.assertEqual("".join(stream_bytes_until_stop([b"a\xe5\x81"], ["z"])), "a\ufffd")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(4000):
            alphabet = "ab" if rng.random() < 0.6 else "abc"
            word = lambda low, high: "".join(
                rng.choice(alphabet) for _ in range(rng.randint(low, high)))
            stops = [word(1, 6) for _ in range(rng.randint(0, 4))]
            text = word(0, 16)
            chunks = split_randomly(rng, text)
            case = (stops, chunks)
            f = StopSequenceFilter(stops)
            seen = out = ""
            for chunk in chunks:
                seen += chunk
                out += f.feed(chunk)
                # Exactly the safe text is out: nothing early, nothing late.
                self.assertEqual(len(out), brute_safe_count(seen, stops), case)
            out += f.finish()
            self.assertEqual(out, brute_output(text, stops), case)
            match = brute_match(text, stops)
            self.assertEqual(f.matched, text[match[0] - match[1] : match[0]] if match else None, case)
            shown = "".join(stream_until_stop(chunks, stops, include_stop=True))
            self.assertEqual(shown, text[: match[0]] if match else text, case)
            ids = stream_token_ids_until_stop(map(ord, text), [list(map(ord, s)) for s in stops])
            self.assertEqual("".join(map(chr, ids)), out, case)


class AdversarialTests(unittest.TestCase):
    def test_stop_with_another_stop_inside_never_delays_text(self):
        # "bc" always ends first, so "a" and "z" must not wait for "zabcd".
        f = StopSequenceFilter(["zabcd", "bc"])
        self.assertEqual([f.feed(c) for c in "zab"], ["z", "a", ""])
        self.assertEqual(f.feed("c"), "")
        self.assertEqual(f.matched, "bc")

    def test_several_fallbacks_on_one_character(self):
        # The last "b" keeps "aab" held. The "c" then follows failure links to the root.
        f = StopSequenceFilter(["aabaaa"])
        self.assertEqual(f.feed("aabaab"), "aab")
        self.assertEqual(f.feed("c"), "aabc")
        self.assertEqual(f.finish(), "")

    def test_digits_that_look_alike_and_astral_characters(self):
        arabic_one = "\u0661"
        text = arabic_one + "\U0001f600\U0001f601"
        self.assertEqual("".join(stream_until_stop([text], ["1"])), text)
        got = list(stream_until_stop(list(text), ["\U0001f600\U0001f601"]))
        self.assertEqual(got, [arabic_one])

    def test_ids_are_not_read_after_the_stop(self):
        ids = iter([4, 0, 0, 8])
        self.assertEqual(list(stream_token_ids_until_stop(ids, [[0, 0]])), [4])
        self.assertEqual(next(ids), 8)


if __name__ == "__main__":
    unittest.main()
