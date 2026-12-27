"""Tests for a056. They import only the public names of the solution."""

import itertools
import random
import unittest

from solution import EventStreamIterator, LiveEventMerger


class Opaque:
    """A payload that has no order and refuses every comparison."""

    def _refuse(self, other):
        raise AssertionError("payloads must not be compared")

    __lt__ = __gt__ = __le__ = __ge__ = __eq__ = _refuse
    __hash__ = None


class CountingStream:
    """An iterator that counts how many events were read from it."""

    def __init__(self, events):
        self._events = iter(events)
        self.reads = 0

    def __iter__(self):
        return self

    def __next__(self):
        event = next(self._events)
        self.reads += 1
        return event


def ticks(start, step, name):
    return ((t, name) for t in itertools.count(start, step))


def sorted_merge(streams):
    """Brute force: gather everything, then sort by (time, stream, place)."""
    tagged = [
        (event[0], s, place, event)
        for s, stream in enumerate(streams)
        for place, event in enumerate(stream)
    ]
    tagged.sort(key=lambda item: item[:3])
    return [item[3] for item in tagged]


class EventStreamIteratorTest(unittest.TestCase):
    def test_example_1(self):
        streams = [
            [(1, "a1"), (4, "a2"), (9, "a3")],
            [(2, "b1"), (4, "b2")],
            [],
        ]
        self.assertEqual(
            list(EventStreamIterator(streams)),
            [(1, "a1"), (2, "b1"), (4, "a2"), (4, "b2"), (9, "a3")],
        )

    def test_example_2_ties(self):
        streams = [[(5, "x"), (5, "y")], [(5, "z"), (6, "w")]]
        self.assertEqual(
            list(EventStreamIterator(streams)),
            [(5, "x"), (5, "y"), (5, "z"), (6, "w")],
        )

    def test_example_3_no_streams(self):
        it = EventStreamIterator([])
        for _ in range(3):
            with self.assertRaises(StopIteration):
                next(it)

    def test_example_4_endless(self):
        it = EventStreamIterator([ticks(0, 2, "even"), ticks(1, 2, "odd")])
        self.assertEqual(
            list(itertools.islice(it, 4)),
            [(0, "even"), (1, "odd"), (2, "even"), (3, "odd")],
        )

    def test_all_streams_empty(self):
        self.assertEqual(list(EventStreamIterator([[], iter(()), []])), [])

    def test_single_stream_and_negative_times(self):
        events = [(-7, "p"), (-7, "q"), (0, "r"), (3, "s")]
        self.assertEqual(list(EventStreamIterator([events])), events)

    def test_iter_returns_itself_and_partial_use_continues(self):
        it = EventStreamIterator([[(1, "a"), (3, "c")], [(2, "b")]])
        self.assertIs(iter(it), it)
        self.assertEqual(next(it), (1, "a"))
        self.assertEqual(list(it), [(2, "b"), (3, "c")])
        for _ in range(3):
            with self.assertRaises(StopIteration):
                next(it)

    def test_streams_can_come_from_a_generator(self):
        streams = ([(t, t)] for t in (3, 1, 2))
        self.assertEqual(list(EventStreamIterator(streams)), [(1, 1), (2, 2), (3, 3)])

    def test_tie_across_many_streams_uses_position(self):
        streams = [[(0, i)] for i in range(20)]
        self.assertEqual([p for _, p in EventStreamIterator(streams)], list(range(20)))

    def test_payloads_are_never_compared_and_objects_are_kept(self):
        streams = [[(1, Opaque()), (1, Opaque())] for _ in range(4)]
        expected = [event for stream in streams for event in stream]
        got = list(EventStreamIterator(streams))
        self.assertEqual(len(got), 8)
        for left, right in zip(got, expected):
            self.assertIs(left, right)

    def test_creation_reads_nothing(self):
        source = CountingStream([(1, "a")])
        EventStreamIterator([source])
        self.assertEqual(source.reads, 0)

    def test_held_events_stay_within_stream_count(self):
        k = 5
        sources = [CountingStream(ticks(i, i + 1, i)) for i in range(k)]
        it = EventStreamIterator(sources)
        for returned in range(1, 3001):
            next(it)
            held = sum(s.reads for s in sources) - returned
            self.assertLessEqual(held, k)

    def test_unsorted_stream_raises_after_correct_prefix(self):
        it = EventStreamIterator([[(1, "a"), (5, "b"), (4, "c")], [(2, "z")]])
        self.assertEqual([next(it), next(it)], [(1, "a"), (2, "z")])
        self.assertEqual(next(it), (5, "b"))
        for _ in range(2):
            with self.assertRaises(ValueError):
                next(it)

    def test_bad_events(self):
        for bad in [(True, "x"), (1.5, "x"), ("1", "x"), (None, "x"), (1,),
                    (1, 2, 3), [1, "x"], 7, None]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                next(EventStreamIterator([[bad]]))

    def test_stream_error_loses_nothing_and_stays(self):
        def broken():
            yield (1, "a")
            raise OSError("connection lost")

        it = EventStreamIterator([broken(), [(2, "b")]])
        self.assertEqual(next(it), (1, "a"))
        # The failed stream might have held an earlier event than (2, "b").
        for _ in range(3):
            with self.assertRaises(OSError):
                next(it)

    def test_interrupted_read_does_not_drop_a_stream(self):
        def interrupted():
            yield (1, "a")
            raise KeyboardInterrupt

        # Continuing after the interrupt would skip the rest of stream 0.
        it = EventStreamIterator([interrupted(), [(2, "b")]])
        self.assertEqual(next(it), (1, "a"))
        for _ in range(2):
            with self.assertRaises(KeyboardInterrupt):
                next(it)

    def test_each_call_reads_only_from_the_last_returned_stream(self):
        sources = [CountingStream([(t, s) for t in times])
                   for s, times in enumerate([(0, 0, 3), (0, 5), (4, 4)])]
        it = EventStreamIterator(sources)
        reads = []
        for _ in range(4):
            next(it)
            reads.append([s.reads for s in sources])
        self.assertEqual(reads, [[1, 1, 1], [2, 1, 1], [3, 1, 1], [3, 2, 1]])

    def test_many_streams(self):
        k = 3000
        streams = [[(k - i, i), (2 * k + i, i)] for i in range(k)]
        self.assertEqual(list(EventStreamIterator(streams)), sorted_merge(streams))

    def test_random_against_sorting(self):
        rng = random.Random(56)
        for _ in range(1500):
            streams = []
            for s in range(rng.randint(0, 6)):
                times = sorted(rng.randint(-4, 8) for _ in range(rng.randint(0, 7)))
                streams.append([(t, (s, i)) for i, t in enumerate(times)])
            got = list(EventStreamIterator([iter(s) for s in streams]))
            self.assertEqual(got, sorted_merge(streams))


class LiveEventMergerTest(unittest.TestCase):
    def test_question_example(self):
        m = LiveEventMerger(2)
        m.push(0, (3, "a"))
        self.assertEqual(m.pop_ready(), [])
        m.advance(1, 3)
        self.assertEqual(m.pop_ready(), [(3, "a")])
        m.push(1, (5, "b"))
        self.assertEqual(m.pop_ready(), [])
        m.close(0)
        self.assertEqual(m.pop_ready(), [(5, "b")])

    def test_equal_promise_blocks_a_later_stream(self):
        m = LiveEventMerger(2)
        m.push(1, (3, "b"))
        m.advance(0, 3)  # Stream 0 may still send time 3, and it wins ties.
        self.assertEqual(m.pop_ready(), [])
        m.push(0, (3, "a"))
        # Stream 0 may send another event at time 3, so "b" must wait.
        self.assertEqual(m.pop_ready(), [(3, "a")])
        m.advance(0, 4)
        self.assertEqual(m.pop_ready(), [(3, "b")])

    def test_single_stream_is_ready_at_once(self):
        m = LiveEventMerger(1)
        m.push(0, (2, "a"))
        m.push(0, (2, "b"))
        self.assertEqual(m.pop_ready(), [(2, "a"), (2, "b")])
        self.assertEqual(m.pop_ready(), [])

    def test_close_keeps_waiting_events(self):
        m = LiveEventMerger(2)
        m.push(0, (9, "late"))
        m.close(0)
        m.close(0)
        self.assertEqual(m.pop_ready(), [])
        m.close(1)
        self.assertEqual(m.pop_ready(), [(9, "late")])
        self.assertEqual(m.pop_ready(), [])

    def test_lower_promise_has_no_effect(self):
        m = LiveEventMerger(2)
        m.advance(1, 10)
        m.advance(1, 2)
        m.push(0, (8, "a"))
        self.assertEqual(m.pop_ready(), [(8, "a")])
        with self.assertRaises(ValueError):
            m.push(1, (9, "broken promise"))

    def test_rejected_push_changes_nothing(self):
        m = LiveEventMerger(1)
        m.push(0, (5, "a"))
        for bad in [(4, "x"), (True, "x"), (6.0, "x"), [6, "x"], (6,)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.push(0, bad)
        m.push(0, (5, "b"))
        self.assertEqual(m.pop_ready(), [(5, "a"), (5, "b")])

    def test_bad_arguments(self):
        for bad in (0, -1, True, 2.0, "2", None):
            with self.subTest(count=bad), self.assertRaises(ValueError):
                LiveEventMerger(bad)
        m = LiveEventMerger(2)
        for bad in (-1, 2, True, 0.0, "0", None):
            with self.subTest(stream=bad):
                with self.assertRaises(ValueError):
                    m.push(bad, (1, "x"))
                with self.assertRaises(ValueError):
                    m.advance(bad, 1)
                with self.assertRaises(ValueError):
                    m.close(bad)
        for bad in (True, 1.0, "1", None):
            with self.subTest(time=bad), self.assertRaises(ValueError):
                m.advance(0, bad)
        m.close(0)
        with self.assertRaises(ValueError):
            m.push(0, (1, "x"))
        with self.assertRaises(ValueError):
            m.advance(0, 1)

    def test_payloads_are_never_compared(self):
        m = LiveEventMerger(3)
        events = [(1, Opaque()) for _ in range(6)]
        for i, event in enumerate(events):
            m.push(i // 2, event)
        for s in range(3):
            m.close(s)
        got = m.pop_ready()
        self.assertEqual(len(got), 6)
        for left, right in zip(got, events):
            self.assertIs(left, right)

    def test_huge_negative_times_beside_a_silent_stream(self):
        m = LiveEventMerger(2)
        m.push(0, (-10**400, "a"))
        self.assertEqual(m.pop_ready(), [])
        m.advance(1, -10**400)
        self.assertEqual(m.pop_ready(), [(-10**400, "a")])

    def test_random_against_direct_rule(self):
        rng = random.Random(560)
        for _ in range(500):
            k = rng.randint(1, 4)
            m = LiveEventMerger(k)
            promise = [float("-inf")] * k
            is_open = [True] * k
            waiting, pushed, output = [], [[] for _ in range(k)], []

            def expected_ready():
                """Release the smallest event while no open stream can precede it."""
                result = []
                waiting.sort(key=lambda item: item[:3])
                while waiting:
                    time, s, _, event = waiting[0]
                    if any(is_open[j] and j != s and (promise[j], j) < (time, s)
                           for j in range(k)):
                        break
                    result.append(event)
                    waiting.pop(0)
                return result

            for step in range(40):
                s = rng.randrange(k)
                action = rng.random()
                base = 0 if promise[s] == float("-inf") else promise[s]
                if is_open[s] and action < 0.5:
                    time = base + rng.randint(0, 2)
                    event = (time, step)
                    m.push(s, event)
                    promise[s] = time
                    waiting.append((time, s, step, event))
                    pushed[s].append(event)
                elif is_open[s] and action < 0.75:
                    time = base + rng.randint(-1, 3)
                    m.advance(s, time)
                    promise[s] = max(promise[s], time)
                elif action > 0.98:
                    m.close(s)
                    is_open[s] = False
                if rng.random() < 0.6:
                    got = m.pop_ready()
                    self.assertEqual(got, expected_ready())
                    output += got
            for s in range(k):
                m.close(s)
            output += m.pop_ready()
            self.assertEqual(output, sorted_merge(pushed))


if __name__ == "__main__":
    unittest.main()
