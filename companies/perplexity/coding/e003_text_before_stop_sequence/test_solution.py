import random
import unittest

from solution import (
    StopSequenceFilter,
    stream_before_stop,
    stream_before_stop_relaxed,
    stream_bytes_before_stop,
    stream_token_ids_before_stop,
    text_before_stop,
)


def brute_begin(text, stops):
    """Return (start, stop) for the earliest start, shortest stop on a tie."""
    for start in range(len(text)):
        here = [s for s in stops if text[start : start + len(s)] == s]
        if here:
            return start, min(here, key=len)
    return None


def brute_end(text, stops):
    """Return (start, stop) for the earliest end, longest stop on a tie."""
    for end in range(1, len(text) + 1):
        here = [s for s in stops if text[:end].endswith(s)]
        if here:
            stop = max(here, key=len)
            return end - len(stop), stop
    return None


def brute_length(find, text, stops):
    match = find(text, stops)
    return len(text) if match is None else match[0]


def brute_safe_count(find, text, stops):
    """Characters of text that stay in the output whatever comes next.

    Only a stop that has begun inside text can take characters back, so it is
    enough to end the stream here and to complete each stop that has begun.
    """
    safe = brute_length(find, text, stops)
    if find is brute_end and find(text, stops):
        return safe
    for stop in stops:
        for size in range(1, len(stop)):
            if text.endswith(stop[:size]):
                safe = min(safe, brute_length(find, text + stop[size:], stops))
    return safe


def brute_settled(find, text, stops):
    match = find(text, stops)
    if match is None:
        return False
    if find is brute_end:
        return True
    return not any(s.startswith(text[p:]) for p in range(match[0]) for s in stops)


def split_randomly(rng, text):
    chunks, start = [], 0
    while start < len(text):
        size = rng.randint(0, 4)
        chunks.append(text[start : start + size])
        start += size
    return chunks


def recording(items, read):
    for item in items:
        read.append(item)
        yield item


class WholeTextTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("Hello <end> extra", ["<end>"], "Hello "),
            ("one STOP two ###", ["###", "STOP"], "one "),
            ("xabcd", ["bc", "abcd"], "x"),
            ("no marker", ["###"], "no marker"),
            ("###", ["###"], ""),
        ]
        for text, stops, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(text_before_stop(text, stops), expected)
                self.assertEqual(text_before_stop(text, stops[::-1]), expected)

    def test_edges(self):
        self.assertEqual(text_before_stop("", ["a"]), "")
        self.assertEqual(text_before_stop("abc", []), "abc")
        self.assertEqual(text_before_stop("ab", ["abc"]), "ab")
        self.assertEqual(text_before_stop("abc", ["c"]), "ab")
        self.assertEqual(text_before_stop("Stop", ["stop"]), "Stop")
        self.assertEqual(text_before_stop("sending", ["end"]), "s")
        self.assertEqual(text_before_stop("pab", iter(["ab", "ab"])), "p")
        # The starts are one apart, on both sides of the first match.
        self.assertEqual(text_before_stop("xab", ["b", "a"]), "x")
        self.assertEqual(text_before_stop("ab", ["b", "a"]), "")

    def test_bad_input(self):
        for stops in ("ab", b"ab", [""], ["a", ""], [3], [None], [b"a"]):
            with self.subTest(stops=stops), self.assertRaises(ValueError):
                text_before_stop("abc", stops)
        with self.assertRaises(ValueError):
            text_before_stop(b"abc", ["a"])


class StreamExampleTests(unittest.TestCase):
    def check(self, chunks, stops, pieces, **options):
        self.assertEqual(list(stream_before_stop(chunks, stops, **options)), pieces)

    def test_split_stop(self):
        self.check(["Hello <e", "nd> extra"], ["<end>"], ["Hello "])

    def test_false_alarm(self):
        self.check(["a<e", "m>b"], ["<end>"], ["a", "<em>b"])

    def test_overlapping_start(self):
        self.check(["aa", "ab", "z"], ["aab"], ["a"])

    def test_stream_ends_inside_a_partial_stop(self):
        self.check(["hi #", "#"], ["###"], ["hi ", "##"])

    def test_earlier_start_wins(self):
        self.check(["x", "a", "b", "c", "d"], ["bc", "abcd"], ["x"])

    def test_earlier_start_fails(self):
        self.check(["x", "a", "b", "c", "e"], ["bc", "abcd"], ["x", "a"])

    def test_first_to_end(self):
        self.check(["x", "a", "b", "c", "d"], ["bc", "abcd"], ["x", "a"], first_to_end=True)
        self.check(["xa", "bc"], ["bc", "abc"], ["x"], first_to_end=True)


class StreamEdgeTests(unittest.TestCase):
    def test_empty_things(self):
        for stream in (stream_before_stop, stream_before_stop_relaxed):
            with self.subTest(stream=stream.__name__):
                self.assertEqual(list(stream([], ["x"])), [])
                self.assertEqual(list(stream(["", "a", "", "b"], ["x"])), ["a", "b"])
                self.assertEqual(list(stream(["ab", "c"], [])), ["ab", "c"])
                self.assertEqual(list(stream(["a", "b"], ["ab"])), [])
                self.assertEqual(list(stream(["ab", "c.d"], ["."])), ["ab", "c"])

    def test_waiting_stop_is_settled_by_the_end_of_the_stream(self):
        f = StopSequenceFilter(["bc", "abcd"])
        self.assertEqual(f.feed("xabc"), "x")
        self.assertFalse(f.stopped)
        self.assertIsNone(f.matched)
        self.assertEqual(f.finish(), "a")
        self.assertTrue(f.stopped)
        self.assertEqual(f.matched, "bc")
        self.assertEqual(f.finish(), "")

    def test_waiting_stop_is_replaced_twice(self):
        # "d", then "cde", then "bcdef" are complete, each with an earlier start.
        f = StopSequenceFilter(["d", "cde", "bcdef", "abcdefgh"])
        self.assertEqual([f.feed(c) for c in "abcdefg"], [""] * 7)
        self.assertFalse(f.stopped)
        self.assertEqual(f.feed("x"), "a")
        self.assertEqual(f.matched, "bcdef")

    def test_two_possible_starts_after_a_mismatch(self):
        # After "aba", a stop may still start at 0 or at 2. The next "b" rules out 0.
        f = StopSequenceFilter(["abac", "ac"])
        self.assertEqual([f.feed(c) for c in "ababac"], ["", "", "", "ab", "", ""])
        self.assertTrue(f.stopped)
        self.assertEqual(f.matched, "abac")

    def test_wait_is_as_long_as_the_solution_states(self):
        # "b" is complete at once, but "abcdef" may still win for L - 2 = 4 characters.
        f = StopSequenceFilter(["b", "abcdef"])
        f.feed("ab")
        for char in "cde":
            self.assertEqual((f.feed(char), f.stopped), ("", False))
        self.assertEqual((f.feed("f"), f.stopped, f.matched), ("", True, "abcdef"))

    def test_later_start_does_not_delay_the_decision(self):
        # "bcz" begins after "ab", so "ab" is settled at once.
        f = StopSequenceFilter(["ab", "bcz"])
        self.assertEqual(f.feed("xab"), "x")
        self.assertTrue(f.stopped)

    def test_shortest_stop_is_reported_for_one_start(self):
        f = StopSequenceFilter(["abc", "ab"])
        self.assertEqual(f.feed("xabc"), "x")
        self.assertEqual(f.matched, "ab")

    def test_calls_after_stop_and_after_finish(self):
        f = StopSequenceFilter(["ab"])
        self.assertEqual(f.feed("xabq"), "x")
        self.assertEqual(f.feed("more"), "")
        self.assertEqual(f.finish(), "")
        with self.assertRaises(ValueError):
            f.feed("b")
        g = StopSequenceFilter(["ab"])
        self.assertEqual(g.feed("xa"), "x")
        self.assertEqual(g.finish(), "a")
        self.assertEqual(g.finish(), "")
        self.assertFalse(g.stopped)
        with self.assertRaises(ValueError):
            g.feed("b")

    def test_source_is_not_read_after_the_decision(self):
        read = []
        got = list(stream_before_stop(recording(["a", "<", ">", "never"], read), ["<>"]))
        self.assertEqual(got, ["a"])
        self.assertEqual(read, ["a", "<", ">"])

    def test_pieces_arrive_before_the_next_chunk_is_read(self):
        read = []
        stream = stream_before_stop(recording(["one", "two"], read), ["#"])
        self.assertEqual(next(stream), "one")
        self.assertEqual(read, ["one"])

    def test_endless_stream(self):
        def endless():
            while True:
                yield "ab"

        stream = stream_before_stop(endless(), ["abc"])
        self.assertEqual("".join(next(stream) for _ in range(1000)), "ab" * 1000)

    def test_bad_input(self):
        for build in (
            StopSequenceFilter,
            lambda stops: stream_before_stop([], stops),
            lambda stops: stream_before_stop_relaxed([], stops),
        ):
            for stops in ("ab", [""], ["a", ""], [3], [None]):
                with self.subTest(stops=stops), self.assertRaises(ValueError):
                    build(stops)
        with self.assertRaises(ValueError):
            StopSequenceFilter(["a"]).feed(b"a")
        with self.assertRaises(ValueError):
            list(stream_before_stop_relaxed([b"a"], ["a"]))

    def test_non_ascii_text(self):
        got = list(stream_before_stop(["caf\u00e9 \u505c", "\u6b62!"], ["\u505c\u6b62"]))
        self.assertEqual(got, ["caf\u00e9 "])
        # The Arabic digit one is not the ASCII digit one.
        self.assertEqual("".join(stream_before_stop(["\u0661"], ["1"])), "\u0661")

    def test_long_stop_and_long_stream(self):
        stop = "a" * 5000 + "b"
        chunks = ["a" * 1000] * 100 + ["b", "tail"]
        self.assertEqual(sum(map(len, stream_before_stop(chunks, [stop]))), 95000)


class VariantTests(unittest.TestCase):
    def test_relaxed_stream_waits_no_longer_than_allowed(self):
        # The longest stop has 3 characters, so at most 2 may be waiting.
        got = list(stream_before_stop_relaxed(["abcd", "e"], ["xyz"]))
        self.assertEqual(got, ["ab", "c", "de"])

    def test_first_to_end_does_not_wait_for_a_beaten_stop(self):
        f = StopSequenceFilter(["zabcd", "bc"], first_to_end=True)
        self.assertEqual([f.feed(c) for c in "zabc"], ["z", "a", "", ""])
        self.assertEqual(f.matched, "bc")

    def test_token_ids(self):
        got = list(stream_token_ids_before_stop([5, 7, 7, 9, 1], [[7, 9], [2]]))
        self.assertEqual(got, [5, 7])
        self.assertEqual(list(stream_token_ids_before_stop([5, 7], [[7, 9]])), [5, 7])
        # Id 79 must not look like id 7 followed by id 9.
        self.assertEqual(list(stream_token_ids_before_stop([79], [[7, 9]])), [79])

    def test_ids_are_not_read_after_the_stop(self):
        ids = iter([4, 0, 0, 8])
        self.assertEqual(list(stream_token_ids_before_stop(ids, [[0, 0]])), [4])
        self.assertEqual(next(ids), 8)

    def test_bad_token_ids(self):
        for stops in ([[]], [[-1]], [[True]], [["7"]], [7, 9], ["79"], [None]):
            with self.subTest(stops=stops), self.assertRaises(ValueError):
                stream_token_ids_before_stop([1], stops)
        with self.assertRaises(ValueError):
            list(stream_token_ids_before_stop([1, -2], [[3]]))

    def test_bytes_split_inside_a_character(self):
        data = "h\u00e9 \u505c\u6b62 x".encode("utf-8")
        chunks = [data[i : i + 1] for i in range(len(data))]
        self.assertEqual("".join(stream_bytes_before_stop(chunks, ["\u505c\u6b62"])), "h\u00e9 ")

    def test_truncated_bytes_and_wrong_type(self):
        self.assertEqual("".join(stream_bytes_before_stop([b"a\xe5\x81"], ["z"])), "a\ufffd")
        with self.assertRaises(ValueError):
            list(stream_bytes_before_stop(["a"], ["z"]))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(4000):
            alphabet = "ab" if rng.random() < 0.6 else "abc"

            def word(low, high):
                return "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))

            stops = [word(1, 6) for _ in range(rng.randint(0, 4))]
            text = word(0, 16)
            chunks = split_randomly(rng, text)
            case = (stops, chunks)
            expected = text[: brute_length(brute_begin, text, stops)]
            self.assertEqual(text_before_stop(text, stops), expected, case)
            relaxed = "".join(stream_before_stop_relaxed(chunks, stops))
            self.assertEqual(relaxed, expected, case)
            ids = stream_token_ids_before_stop(map(ord, text), [list(map(ord, s)) for s in stops])
            self.assertEqual("".join(map(chr, ids)), expected, case)
            for find in (brute_begin, brute_end):
                self.check_filter(find, text, chunks, stops, case)

    def check_filter(self, find, text, chunks, stops, case):
        f = StopSequenceFilter(stops, first_to_end=find is brute_end)
        seen = out = ""
        settled = False
        for chunk in chunks:
            for char in chunk:
                seen += char
                settled = settled or brute_settled(find, seen, stops)
            out += f.feed(chunk)
            # Exactly the safe text is out: nothing early and nothing late.
            self.assertEqual(len(out), brute_safe_count(find, seen, stops), case)
            self.assertEqual(f.stopped, settled, case)
        out += f.finish()
        match = find(text, stops)
        self.assertEqual(out, text[: brute_length(find, text, stops)], case)
        self.assertEqual(f.stopped, match is not None, case)
        self.assertEqual(f.matched, match[1] if match else None, case)


if __name__ == "__main__":
    unittest.main()
