import random
import unittest

from solution import (KEEP_FIRST, KEEP_LATEST, LogStream, keep_first,
                      keep_latest, merge_outputs)

SAMPLE = [(5, "b"), (3, "a"), (1, "b"), (3, "c"), (9, "a")]


class SlowStream:
    """Brute force: plain dicts, with a full scan on every read."""

    def __init__(self, policy):
        self.policy, self.live, self.done, self.mark = policy, {}, {}, None

    def add(self, t, m):
        if self.mark is not None and t < self.mark:
            return False
        if m in self.done:
            return False
        if m in self.live and (self.policy == KEEP_FIRST or t <= self.live[m]):
            return False
        self.live[m] = t
        return True

    def get_next(self):
        return min(((t, m) for m, t in self.live.items()), default=None)

    def pop_next(self):
        log = self.get_next()
        if log:
            del self.live[log[1]]
            self.done[log[1]] = log[0]
        return log

    def remove(self, m):
        return self.live.pop(m, None) is not None

    def drain(self, mark, span):
        self.mark = mark
        out = []
        while self.get_next() and self.get_next()[0] + span < mark:
            out.append(self.pop_next())
        return out

    def expire(self, cutoff):
        old = [m for m, t in self.done.items() if t < cutoff]
        for m in old:
            del self.done[m]
        return len(old)


def brute_batch(logs, latest):
    out = []
    for message in {m for _, m in logs}:
        times = [t for t, m in logs if m == message]
        out.append((max(times) if latest else times[0], message))
    return sorted(out)


class BatchTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(keep_first(SAMPLE), [(3, "a"), (3, "c"), (5, "b")])
        self.assertEqual(keep_latest(SAMPLE), [(3, "c"), (5, "b"), (9, "a")])

    def test_empty_and_identical(self):
        for f in (keep_first, keep_latest):
            self.assertEqual(f([]), [])
            self.assertEqual(f([(1, "x"), (1, "x")]), [(1, "x")])

    def test_ties_ordered_by_text_not_arrival(self):
        for f in (keep_first, keep_latest):
            self.assertEqual(f([(2, "z"), (2, "a")]), [(2, "a"), (2, "z")])

    def test_exact_comparison_and_negative_times(self):
        self.assertEqual(keep_first([(0, "A"), (-4, "a"), (1, "a ")]),
                         [(-4, "a"), (0, "A"), (1, "a ")])

    def test_normalize_keeps_original_text(self):
        logs = [(4, "Disk"), (4, "disk"), (2, "DISK")]
        self.assertEqual(keep_first(logs, str.lower), [(4, "Disk")])
        self.assertEqual(keep_latest(logs, str.lower), [(4, "Disk")])

    def test_random_against_brute_force_and_sharding(self):
        rng = random.Random(1)
        for _ in range(500):
            logs = [(rng.randint(-3, 6), rng.choice("abcde"))
                    for _ in range(rng.randint(0, 12))]
            self.assertEqual(keep_first(logs), brute_batch(logs, False))
            self.assertEqual(keep_latest(logs), brute_batch(logs, True))
            parts = [keep_latest([x for x in logs if x[1] in group])
                     for group in ("ab", "cde")]
            self.assertEqual(merge_outputs(parts), brute_batch(logs, True))


class StreamTests(unittest.TestCase):
    def test_example(self):
        s = LogStream()
        s.add(5, "b")
        s.add(3, "a")
        self.assertEqual(s.get_next(), (3, "a"))
        self.assertEqual(s.get_next(), (3, "a"))  # reading does not remove
        self.assertTrue(s.add(9, "a"))
        self.assertEqual(s.get_next(), (5, "b"))
        self.assertFalse(s.add(1, "b"))
        self.assertEqual(s.get_next(), (5, "b"))

    def test_keep_first_ignores_later_arrivals(self):
        s = LogStream(KEEP_FIRST)
        s.add(5, "b")
        self.assertFalse(s.add(1, "b"))
        self.assertFalse(s.add(9, "b"))
        self.assertEqual(s.get_next(), (5, "b"))

    def test_equal_timestamp_keeps_first_arrival(self):
        s = LogStream(normalize=str.lower)
        s.add(1, "b")
        self.assertFalse(s.add(1, "B"))
        self.assertEqual(s.get_next(), (1, "b"))

    def test_empty_and_bad_policy(self):
        s = LogStream()
        self.assertIsNone(s.get_next())
        self.assertIsNone(s.pop_next())
        self.assertFalse(s.remove("x"))
        with self.assertRaises(ValueError):
            LogStream("newest")

    def test_pop_remembers_and_expire_forgets(self):
        s = LogStream()
        s.add(5, "a")
        self.assertEqual(s.pop_next(), (5, "a"))
        self.assertFalse(s.add(8, "a"))
        self.assertEqual(s.expire(5), 0)  # strictly below the cutoff only
        self.assertFalse(s.add(8, "a"))
        self.assertEqual(s.expire(6), 1)
        self.assertTrue(s.add(8, "a"))

    def test_remove_then_add_again(self):
        s = LogStream()
        s.add(2, "a")
        self.assertTrue(s.remove("a"))
        self.assertIsNone(s.get_next())
        self.assertTrue(s.add(2, "a"))
        self.assertEqual(s.pop_next(), (2, "a"))
        self.assertIsNone(s.pop_next())

    def test_drain_boundary(self):
        s = LogStream()
        s.add(4, "a")
        s.add(5, "b")
        self.assertEqual(s.drain(5), [(4, "a")])
        self.assertEqual(s.drain(5), [])
        self.assertFalse(s.add(4, "c"))  # late
        self.assertTrue(s.add(5, "c"))   # exactly at the watermark is on time
        self.assertEqual(s.drain(6), [(5, "b"), (5, "c")])

    def test_drain_with_duplicate_span(self):
        s = LogStream()
        s.add(4, "a")
        self.assertEqual(s.drain(7, 3), [])  # a log at time 7 may replace it
        self.assertTrue(s.add(7, "a"))
        self.assertEqual(s.drain(11, 3), [(7, "a")])

    def test_drain_rejects_bad_arguments(self):
        s = LogStream()
        s.drain(10)
        with self.assertRaises(ValueError):
            s.drain(9)
        with self.assertRaises(ValueError):
            s.drain(11, -1)

    def test_internal_state_stays_bounded(self):
        s = LogStream()
        for t in range(5000):
            s.add(t, "a")
            s.add(t, "b")
            self.assertLessEqual(s.stored_entries(), 2 * s.pending_count() + 16)
        self.assertEqual(s.pop_next(), (4999, "a"))
        self.assertEqual(s.pop_next(), (4999, "b"))
        for i in range(200):
            s.add(i, f"m{i}")
        for i in range(200):
            s.remove(f"m{i}")
        self.assertLessEqual(s.stored_entries(), 16)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for trial in range(600):
            policy = (KEEP_FIRST, KEEP_LATEST)[trial % 2]
            fast, slow, mark = LogStream(policy), SlowStream(policy), 0
            for _ in range(120):
                op = rng.choice(["add"] * 6 + ["get_next", "pop_next", "remove",
                                               "drain", "expire"])
                if op == "add":
                    args = (mark + rng.randint(-3, 12), rng.choice("abcdef"))
                elif op == "remove":
                    args = (rng.choice("abcdef"),)
                elif op == "drain":
                    mark += rng.randint(0, 3)
                    args = (mark, rng.randint(0, 3))
                elif op == "expire":
                    args = (mark + rng.randint(-4, 4),)
                else:
                    args = ()
                self.assertEqual(getattr(fast, op)(*args),
                                 getattr(slow, op)(*args), (trial, op, args))
                self.assertEqual(fast.pending_count(), len(slow.live))

    def test_settled_output_matches_batch(self):
        rng = random.Random(11)
        for _ in range(300):
            span = 3
            # All logs of one message lie within `span` of each other.
            base = {m: rng.randint(0, 30) for m in "abcdefgh"}
            logs = [(b + rng.randint(0, span), m)
                    for m, b in base.items() for _ in range(3)]
            logs.sort(key=lambda x: x[0] + rng.randint(0, 4))  # at most 4 late
            s, out, seen = LogStream(), [], 0
            for t, m in logs:
                s.add(t, m)
                seen = max(seen, t)
                out += s.drain(max(0, seen - 4), span)
            out += s.drain(10 ** 9, span)
            self.assertEqual(out, keep_latest(logs))

    def test_bound_holds_while_popping(self):
        # Many early logs plus many replaced late ones: popping the early logs
        # shrinks the live count while the outdated items stay behind.
        s = LogStream()
        for i in range(40):
            s.add(0, f"a{i:02d}")
        for t in range(10, 13):
            for i in range(40):
                s.add(t, f"b{i:02d}")
        while s.pop_next() is not None:
            self.assertLessEqual(s.stored_entries(), 2 * s.pending_count() + 16)

    def test_non_ascii_and_empty_messages_after_normalize(self):
        s = LogStream(normalize=str.casefold)
        self.assertTrue(s.add(-2, "Stra\u00dfe"))
        self.assertTrue(s.remove("STRASSE"))
        self.assertTrue(s.add(-2, "strasse"))
        self.assertTrue(s.add(-2, ""))
        self.assertEqual(s.pop_next(), (-2, ""))
        self.assertEqual(s.pop_next(), (-2, "strasse"))  # not the removed text
        self.assertIsNone(s.pop_next())


if __name__ == "__main__":
    unittest.main()
