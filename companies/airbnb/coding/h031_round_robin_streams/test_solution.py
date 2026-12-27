"""Tests for h031. They use only the public names of the module solution."""

import inspect
import io
import itertools
import random
import unittest

from solution import (
    IteratorStream,
    RoundRobinIterator,
    SentinelStream,
    Stream,
    WeightedRoundRobinIterator,
)


def drain(stream):
    result = []
    while stream.has_next():
        result.append(stream.next())
    return result


def merged(*sources):
    return RoundRobinIterator([IteratorStream(s) for s in sources])


def brute_force(sources, weights=None):
    """Read everything into lists, then walk round by round."""
    weights = weights or [1] * len(sources)
    left = [list(s) for s in sources]
    result = []
    while any(left):
        for i, weight in enumerate(weights):
            result.extend(left[i][:weight])
            left[i] = left[i][weight:]
    return result


class CountingStream(Stream):
    """A given stream that counts the calls it gets."""

    def __init__(self, items):
        self.items = list(items)
        self.position = 0
        self.has_next_calls = 0
        self.next_calls = 0

    def has_next(self):
        self.has_next_calls += 1
        return self.position < len(self.items)

    def next(self):
        self.next_calls += 1
        if self.position == len(self.items):
            raise StopIteration
        self.position += 1
        return self.items[self.position - 1]


class FlakyStream(CountingStream):
    """Raises OSError once, on the first read."""

    def next(self):
        if self.next_calls == 0:
            self.next_calls += 1
            raise OSError("one failed read")
        return super().next()


class ExamplesTest(unittest.TestCase):
    def test_example_1_different_lengths(self):
        self.assertEqual(drain(merged("abc", "d", "ef")), list("adebfc"))

    def test_example_2_empty_streams(self):
        self.assertEqual(drain(merged("", "xy", "", "z")), list("xzy"))

    def test_example_3_single_stream(self):
        self.assertEqual(drain(merged("abc")), list("abc"))

    def test_example_4_bytes(self):
        self.assertEqual(drain(merged(b"\x01\x02", b"\xff")), [1, 255, 2])

    def test_example_5_nothing_to_read(self):
        for iterator in (RoundRobinIterator([]), merged(""), merged("", "", "")):
            for _ in range(3):
                self.assertFalse(iterator.has_next())
                with self.assertRaises(StopIteration):
                    iterator.next()


class InterfaceTest(unittest.TestCase):
    def test_every_class_is_a_stream_with_the_given_signatures(self):
        for cls in (
            RoundRobinIterator,
            IteratorStream,
            SentinelStream,
            WeightedRoundRobinIterator,
        ):
            self.assertTrue(issubclass(cls, Stream))
            for name in ("has_next", "next"):
                expected = list(inspect.signature(getattr(Stream, name)).parameters)
                actual = list(inspect.signature(getattr(cls, name)).parameters)
                self.assertEqual(actual, expected)
            public = {n for n in dir(cls) if not n.startswith("_")}
            self.assertEqual(public, {"has_next", "next"})

    def test_result_can_be_an_input(self):
        inner = merged("ab", "c")  # a c b
        outer = RoundRobinIterator([inner, IteratorStream("xyz")])
        self.assertEqual(drain(outer), list("axcybz"))

    def test_wrong_item_type(self):
        with self.assertRaises(TypeError):
            RoundRobinIterator(["abc"])
        with self.assertRaises(TypeError):
            WeightedRoundRobinIterator([iter("abc")], [1])


class RoundRobinTest(unittest.TestCase):
    def test_next_without_has_next(self):
        iterator = merged("", "ab", "c", "")
        self.assertEqual([iterator.next() for _ in range(3)], list("acb"))
        with self.assertRaises(StopIteration):
            iterator.next()
        self.assertFalse(iterator.has_next())

    def test_has_next_is_repeatable(self):
        iterator = merged("ab", "c")
        result = []
        while iterator.has_next():
            self.assertTrue(iterator.has_next())
            self.assertTrue(iterator.has_next())
            result.append(iterator.next())
        self.assertEqual(result, list("acb"))

    def test_turn_after_a_stream_in_the_middle_ends(self):
        self.assertEqual(drain(merged("ad", "b", "ce")), list("abcde"))

    def test_last_stream_ends_first(self):
        self.assertEqual(drain(merged("adf", "beg", "c")), list("abcdefg"))

    def test_falsy_elements(self):
        self.assertEqual(
            drain(merged([None, 0], [False], ["", None])),
            [None, False, "", 0, None],
        )

    def test_same_stream_twice(self):
        shared = IteratorStream("abc")
        both = RoundRobinIterator([shared, IteratorStream("xyz"), shared])
        self.assertEqual(drain(both), list("axbcyz"))

    def test_input_list_is_independent(self):
        streams = [IteratorStream(""), IteratorStream("ab")]
        before = list(streams)
        iterator = RoundRobinIterator(streams)
        self.assertEqual(iterator.next(), "a")
        self.assertEqual(streams, before)
        streams.append(IteratorStream("zzz"))
        self.assertEqual(drain(iterator), ["b"])

    def test_nothing_is_read_early(self):
        streams = [CountingStream("ab"), CountingStream("cd")]
        iterator = RoundRobinIterator(streams)
        self.assertEqual([s.has_next_calls for s in streams], [0, 0])
        for _ in range(5):
            self.assertTrue(iterator.has_next())
        self.assertEqual([s.next_calls for s in streams], [0, 0])
        self.assertEqual(iterator.next(), "a")
        self.assertEqual([s.next_calls for s in streams], [1, 0])

    def test_endless_streams(self):
        iterator = merged(itertools.count(0, 2), "x", itertools.count(1, 2))
        first = [iterator.next() for _ in range(7)]
        self.assertEqual(first, [0, "x", 1, 2, 3, 4, 5])

    def test_finished_is_final(self):
        growing = CountingStream("")
        iterator = RoundRobinIterator([growing, IteratorStream("ab")])
        self.assertEqual(iterator.next(), "a")
        growing.items.append("late")
        self.assertEqual(drain(iterator), ["b"])

    def test_error_keeps_the_turn(self):
        for make in (
            RoundRobinIterator,
            lambda s: WeightedRoundRobinIterator(s, [1, 1]),
        ):
            iterator = make([FlakyStream("ac"), IteratorStream("bd")])
            with self.assertRaises(OSError):
                iterator.next()
            self.assertEqual(drain(iterator), list("abcd"))

    def test_many_finished_streams_stay_cheap(self):
        streams = [CountingStream([i]) for i in range(2000)]
        streams.append(CountingStream(range(3000)))
        total = 5000
        for make in (
            RoundRobinIterator,
            lambda s: WeightedRoundRobinIterator(s, [1] * len(s)),
        ):
            for stream in streams:
                stream.position = stream.has_next_calls = 0
            self.assertEqual(len(drain(make(streams))), total)
            calls = sum(s.has_next_calls for s in streams)
            self.assertLessEqual(calls, 4 * (total + len(streams)))


class ErrorTest(unittest.TestCase):
    def test_error_while_looking_ahead_reaches_the_caller(self):
        def broken():
            yield "a"
            raise OSError("lost connection")

        iterator = merged(broken(), "bc")
        self.assertEqual([iterator.next(), iterator.next()], ["a", "b"])
        with self.assertRaises(OSError):
            iterator.has_next()
        # A generator looks finished after an error, so stream 1 goes on.
        self.assertEqual(drain(iterator), ["c"])

    def test_error_inside_a_weighted_turn_keeps_the_count(self):
        class FailsOnSecondRead(CountingStream):
            def next(self):
                if self.next_calls == 1:
                    self.next_calls += 1
                    raise OSError("one failed read")
                return super().next()

        iterator = WeightedRoundRobinIterator(
            [FailsOnSecondRead("abc"), IteratorStream("xy")], [2, 1]
        )
        self.assertEqual(iterator.next(), "a")
        with self.assertRaises(OSError):
            iterator.next()
        self.assertEqual(drain(iterator), list("bxcy"))


class AdapterTest(unittest.TestCase):
    def test_iterator_stream_reads_only_when_asked(self):
        reads = []

        def source():
            for letter in "ab":
                reads.append(letter)
                yield letter

        stream = IteratorStream(source())
        self.assertEqual(reads, [])
        self.assertTrue(stream.has_next())
        self.assertTrue(stream.has_next())
        self.assertEqual(reads, ["a"])
        self.assertEqual([stream.next(), stream.next()], ["a", "b"])
        self.assertFalse(stream.has_next())
        with self.assertRaises(StopIteration):
            stream.next()

    def test_sentinel_stream_over_files(self):
        files = [io.BytesIO(b"abc"), io.BytesIO(b""), io.BytesIO(b"d")]
        streams = [SentinelStream(lambda f=f: f.read(1), b"") for f in files]
        self.assertEqual(drain(RoundRobinIterator(streams)), [b"a", b"d", b"b", b"c"])

    def test_sentinel_stream_stops_reading_at_the_end_value(self):
        values = [5, 0, -1, 7]
        calls = []

        def read():
            calls.append(1)
            return values[len(calls) - 1]

        stream = SentinelStream(read, -1)
        self.assertEqual(calls, [])
        self.assertEqual(drain(stream), [5, 0])
        for _ in range(3):
            self.assertFalse(stream.has_next())
            with self.assertRaises(StopIteration):
                stream.next()
        self.assertEqual(len(calls), 3)

    def test_sentinel_none(self):
        values = iter(["a", "", None])
        self.assertEqual(drain(SentinelStream(lambda: next(values), None)), ["a", ""])


class WeightedTest(unittest.TestCase):
    def weighted(self, sources, weights):
        return WeightedRoundRobinIterator([IteratorStream(s) for s in sources], weights)

    def test_example(self):
        self.assertEqual(drain(self.weighted(["abcde", "xyz"], [2, 1])), list("abxcdyez"))

    def test_stream_ends_inside_its_turn(self):
        # Stream 0 ends after one of three. Stream 1 must still get a full turn.
        self.assertEqual(drain(self.weighted(["a", "bcde", "xy"], [3, 2, 1])), list("abcxdey"))

    def test_nothing_to_read(self):
        for iterator in (self.weighted([], []), self.weighted(["", ""], [1, 2])):
            self.assertFalse(iterator.has_next())
            with self.assertRaises(StopIteration):
                iterator.next()

    def test_bad_weights(self):
        for weights in ([0], [-1], [True], [1.0], ["1"], [], [1, 1]):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                self.weighted(["abc"], weights)


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(3000):
            count = rng.randint(0, 6)
            sources = [
                [(i, j) for j in range(rng.choice([0, 0, 1, 2, 3, 8]))]
                for i in range(count)
            ]
            weights = [rng.randint(1, 4) for _ in range(count)]
            pairs = (
                (merged(*sources), brute_force(sources)),
                (WeightedTest().weighted(sources, weights), brute_force(sources, weights)),
            )
            for iterator, expected in pairs:
                result = []
                # Mix the call patterns: sometimes ask has_next first.
                for _ in range(len(expected)):
                    for _ in range(rng.randint(0, 2)):
                        self.assertTrue(iterator.has_next())
                    result.append(iterator.next())
                self.assertEqual(result, expected)
                self.assertFalse(iterator.has_next())


if __name__ == "__main__":
    unittest.main()
