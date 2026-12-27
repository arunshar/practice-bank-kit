"""Tests for k015: Parse a log file and group entries by thread."""
import random
import time
import unittest
from datetime import datetime, timedelta, timezone

from solution import (
    LiveLog,
    LogEntry,
    ThreadGroup,
    bad_line_numbers,
    group_between,
    group_by_thread,
    group_with_continuations,
    group_with_offsets,
    longest_gaps,
    merge_sources,
    parse_line,
)

LOG = [
    "2026-05-01T10:00:00.250Z [worker-2] INFO load wallet 17",
    "2026-05-01T10:00:00.100Z [main] INFO start",
    "2026-05-01T10:00:00.900Z [worker-1] ERROR price feed timed out",
    "2026-05-01T10:00:00.200Z [worker-1] INFO connect to price feed",
    "connection reset by peer",
    "2026-05-01T10:00:01.000Z [main] INFO stop",
    "2026-05-01T10:00:00.250Z [worker-2] WARN wallet 17 is locked",
]


def stamp(millis):
    """Text for a time that lies `millis` after 10:00 on 1 May 2026."""
    seconds, milli = divmod(millis, 1000)
    minutes, second = divmod(seconds, 60)
    return f"2026-05-01T10:{minutes:02d}:{second:02d}.{milli:03d}Z"


def make_line(millis, thread, message):
    return f"{stamp(millis)} [{thread}] INFO {message}"


def shape(groups):
    """Reduce groups to (thread id, messages) pairs."""
    return [(g.thread_id, [e.message for e in g.entries]) for g in groups]


def brute_group(records):
    """Repeatedly take the earliest record that is left. Records are (millis, thread, message)."""
    left = list(records)
    result = []
    while left:
        best = 0
        for i in range(1, len(left)):
            if left[i][0] < left[best][0]:
                best = i
        _, thread, message = left.pop(best)
        for name, messages in result:
            if name == thread:
                messages.append(message)
                break
        else:
            result.append((thread, [message]))
    return result


class ParseLineTest(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(
            parse_line("2026-05-01T10:00:00.250Z [worker-2] WARN wallet 17 is locked"),
            LogEntry("2026-05-01T10:00:00.250Z", "worker-2", "WARN", "wallet 17 is locked"))

    def test_line_end_is_removed(self):
        for end in ("", "\n", "\r\n"):
            entry = parse_line("2026-05-01T10:00:00.250Z [a] INFO hi" + end)
            self.assertEqual(entry.message, "hi")

    def test_message_keeps_brackets_and_spaces(self):
        entry = parse_line("2026-05-01T10:00:00.250Z [a] INFO  [b] ERROR  x ")
        self.assertEqual((entry.thread_id, entry.message), ("a", " [b] ERROR  x "))

    def test_empty_message(self):
        for text in ("2026-05-01T10:00:00.250Z [a] INFO", "2026-05-01T10:00:00.250Z [a] INFO "):
            self.assertEqual(parse_line(text).message, "")

    def test_thread_id_may_hold_spaces_and_other_scripts(self):
        self.assertEqual(parse_line("2026-05-01T10:00:00.250Z [pool 1 é] INFO x").thread_id,
                         "pool 1 é")

    def test_bad_lines(self):
        good = "2026-05-01T10:00:00.250Z [a] INFO x"
        self.assertIsNotNone(parse_line(good))
        for bad in (
            "", "   ", "hello",
            " " + good,
            good.replace("Z [", "Z  ["),
            good.replace("] I", "]  I"),
            good.replace("[a]", "[]"),
            good.replace("[a]", "a"),
            good.replace("[a]", "[a[b]"),
            good.replace("INFO", "Info"),
            good.replace("INFO", "INFO:"),
            good.replace(".250", ""),
            good.replace(".250", ".25"),
            good.replace("Z", ""),
            good.replace("Z", "+00:00"),
            good.replace("05-01", "5-1"),
            good.replace("05-01", "02-29"),
            good.replace("05-01", "13-01"),
            good.replace("05-01", "00-01"),
            good.replace("2026", "0000"),
            good.replace("T10", "T24"),
            good.replace("10:00:00", "10:60:00"),
            good.replace("10:00:00", "10:00:60"),
            good.replace("2026", "\u0662\u0660\u0662\u0666"),
            good + "\nsecond",
        ):
            self.assertIsNone(parse_line(bad), bad)

    def test_limits_of_the_clock_are_valid(self):
        for text in ("2024-02-29T23:59:59.999Z", "0001-01-01T00:00:00.000Z"):
            self.assertEqual(parse_line(text + " [a] INFO x").timestamp, text)


class GroupTest(unittest.TestCase):
    def test_example_1(self):
        groups = group_by_thread(LOG)
        self.assertEqual(shape(groups), [
            ("main", ["start", "stop"]),
            ("worker-1", ["connect to price feed", "price feed timed out"]),
            ("worker-2", ["load wallet 17", "wallet 17 is locked"]),
        ])
        self.assertIsInstance(groups[0], ThreadGroup)
        self.assertEqual(groups[0].entries[0],
                         LogEntry("2026-05-01T10:00:00.100Z", "main", "INFO", "start"))

    def test_example_2_ties_keep_file_order(self):
        lines = [make_line(5, "b", "z"), make_line(5, "a", "m"), make_line(5, "b", "c")]
        self.assertEqual(shape(group_by_thread(lines)), [("b", ["z", "c"]), ("a", ["m"])])

    def test_example_3_nothing_valid(self):
        self.assertEqual(group_by_thread([]), [])
        self.assertEqual(group_by_thread(["", "oops"]), [])

    def test_ids_are_text(self):
        lines = [make_line(3, "7", "x"), make_line(1, "07", "y"), make_line(2, "A", "p"),
                 make_line(4, "a", "q")]
        self.assertEqual(shape(group_by_thread(lines)),
                         [("07", ["y"]), ("A", ["p"]), ("7", ["x"]), ("a", ["q"])])

    def test_repeated_line_is_kept(self):
        line = make_line(1, "a", "x")
        self.assertEqual(shape(group_by_thread([line, line])), [("a", ["x", "x"])])

    def test_every_part_of_the_time_counts(self):
        stamps = ["2025-12-31T23:59:59.999Z", "2026-01-01T00:00:00.000Z",
                  "2026-01-01T00:00:00.001Z", "2026-01-01T00:00:01.000Z",
                  "2026-01-01T00:01:00.000Z", "2026-01-01T01:00:00.000Z",
                  "2026-01-02T00:00:00.000Z", "2026-02-01T00:00:00.000Z"]
        lines = [f"{s} [a] INFO x" for s in reversed(stamps)]
        self.assertEqual([e.timestamp for e in group_by_thread(lines)[0].entries], stamps)

    def test_accepts_any_iterable_but_not_one_string(self):
        self.assertEqual(group_by_thread(iter(LOG)), group_by_thread(LOG))
        for function in (group_by_thread, bad_line_numbers, group_with_continuations,
                         group_with_offsets, longest_gaps):
            with self.assertRaises(ValueError):
                function("\n".join(LOG))

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(400):
            records = [(rng.randrange(12), rng.choice("abcd"), f"m{rng.randrange(1000)}")
                       for _ in range(rng.randrange(25))]
            lines = [make_line(*r) for r in records]
            for _ in range(rng.randrange(4)):
                lines.insert(rng.randrange(len(lines) + 1), rng.choice(["", "junk", "[a] INFO"]))
            self.assertEqual(shape(group_by_thread(lines)), brute_group(records))

    def test_large_input(self):
        rng = random.Random(1)
        lines = [make_line(rng.randrange(3_000_000), f"t{rng.randrange(20_000)}", "x")
                 for _ in range(60_000)]
        begin = time.perf_counter()
        groups = group_by_thread(lines)
        self.assertLess(time.perf_counter() - begin, 4)
        self.assertEqual(sum(len(g.entries) for g in groups), 60_000)


    def test_ties_across_a_late_first_entry(self):
        # Thread b is first in the file, but thread a holds the earliest entry.
        lines = [make_line(7, "b", "p"), make_line(7, "a", "q"), make_line(6, "a", "r"),
                 make_line(6, "c", "s")]
        self.assertEqual(shape(group_by_thread(lines)),
                         [("a", ["r", "q"]), ("c", ["s"]), ("b", ["p"])])

    def test_carriage_return_inside_a_message_is_text(self):
        self.assertEqual(shape(group_by_thread([make_line(1, "a", "x\ry") + "\r\n"])),
                         [("a", ["x\ry"])])


class BadLineTest(unittest.TestCase):
    def test_numbers_start_at_one_and_skip_blanks(self):
        self.assertEqual(bad_line_numbers(LOG), [5])
        self.assertEqual(bad_line_numbers(["bad", "", "  \n", LOG[0], "bad"]), [1, 5])
        self.assertEqual(bad_line_numbers([]), [])


class VariantTest(unittest.TestCase):
    def test_example_4_continuations(self):
        lines = ["lost start", make_line(20, "a", "failed"), "  at pay()", "", "  at main()\n",
                 make_line(10, "b", "ok"), make_line(5, "a", "begin")]
        self.assertEqual(shape(group_with_continuations(lines)), [
            ("a", ["begin", "failed\n  at pay()\n\n  at main()"]),
            ("b", ["ok"]),
        ])
        self.assertEqual(group_with_continuations(["x", "y"]), [])

    def test_continuations_match_base_on_clean_lines(self):
        clean = [line for line in LOG if parse_line(line)]
        self.assertEqual(group_with_continuations(clean), group_by_thread(clean))

    def test_example_5_range_is_half_open(self):
        self.assertEqual(shape(group_between(LOG, stamp(200), stamp(900))), [
            ("worker-1", ["connect to price feed"]),
            ("worker-2", ["load wallet 17", "wallet 17 is locked"]),
        ])
        self.assertEqual(group_between(LOG, stamp(200), stamp(200)), [])

    def test_range_checks(self):
        offset = "2026-05-01T12:00:00.000+02:00"
        for start, end in ((stamp(2), stamp(1)), ("now", stamp(1)), (stamp(1), ""),
                           (None, stamp(1)), (stamp(1), 5), (offset, stamp(1)),
                           (stamp(1) + "\n", stamp(2))):
            with self.assertRaises(ValueError):
                group_between(LOG, start, end)

    def test_example_6_offsets(self):
        lines = ["2026-05-01T12:00:00.000+02:00 [a] INFO first",
                 "2026-05-01T06:30:00.000-04:00 [a] INFO third",
                 "2026-05-01T10:15:00.000Z [a] INFO second"]
        groups = group_with_offsets(lines)
        self.assertEqual(shape(groups), [("a", ["first", "second", "third"])])
        self.assertEqual(groups[0].entries[0].timestamp, "2026-05-01T12:00:00.000+02:00")
        self.assertEqual(shape(group_by_thread(lines)), [("a", ["second"])])

    def test_offset_limits(self):
        for offset, count in (("+23:59", 1), ("-00:00", 1), ("+24:00", 0), ("+01:60", 0),
                              ("+0100", 0)):
            line = f"0001-01-01T00:00:00.000{offset} [a] INFO x"
            self.assertEqual(len(group_with_offsets([line])), count, offset)

    def test_offsets_random(self):
        rng = random.Random(7)
        base = datetime(2026, 5, 1, tzinfo=timezone.utc)
        for _ in range(100):
            records = []
            for i in range(12):
                zone = timezone(timedelta(minutes=rng.randrange(-720, 721, 15)))
                moment = (base + timedelta(minutes=rng.randrange(60))).astimezone(zone)
                records.append((moment, i))
            lines = [f"{m.isoformat(timespec='milliseconds')} [a] INFO {i}" for m, i in records]
            expected = [str(i) for _, i in sorted(records)]
            self.assertEqual(shape(group_with_offsets(lines)), [("a", expected)])


class FollowUpTest(unittest.TestCase):
    def test_longest_gaps(self):
        self.assertEqual(longest_gaps(LOG), {"main": 900, "worker-1": 700, "worker-2": 0})
        lines = [make_line(t, "a", "x") for t in (90, 0, 10, 60)] + [make_line(5, "b", "x")]
        self.assertEqual(longest_gaps(lines), {"a": 50, "b": 0})
        self.assertEqual(longest_gaps([]), {})

    def test_merge_sources(self):
        first = [make_line(1, "a", "p"), "junk", make_line(4, "a", "q"), make_line(4, "a", "r")]
        second = [make_line(1, "a", "s"), make_line(3, "b", "t"), make_line(4, "a", "u")]
        merged = merge_sources([first, [], iter(second)])
        self.assertEqual([e.message for e in merged], list("pstqru"))
        self.assertEqual(list(merge_sources([])), [])

    def test_merge_rejects_bad_sources(self):
        with self.assertRaises(ValueError):
            list(merge_sources([[make_line(2, "a", "x"), make_line(1, "a", "y")]]))
        with self.assertRaises(ValueError):
            merge_sources("abc")
        with self.assertRaises(ValueError):
            merge_sources(["abc"])

    def test_merge_random(self):
        rng = random.Random(3)
        for _ in range(100):
            sources, everything = [], []
            for _ in range(rng.randrange(5)):
                times = sorted(rng.randrange(10) for _ in range(rng.randrange(8)))
                lines = [make_line(t, "a", str(rng.random())) for t in times]
                sources.append(lines)
                everything += lines
            merged = [e.message for e in merge_sources(sources)]
            expected = shape(group_by_thread(everything))
            self.assertEqual([("a", merged)] if merged else [], expected)

    def test_live_log_steps(self):
        log = LiveLog(10)
        self.assertEqual(log.add(make_line(100, "a", "p")), [])
        self.assertEqual(log.add("junk"), [])
        self.assertEqual(log.add(make_line(95, "b", "q")), [])
        # 105 - 10 = 95, so the entry at 95 is released and the one at 100 waits.
        self.assertEqual([e.message for e in log.add(make_line(105, "a", "r"))], ["q"])
        # Exactly at the limit is in time. One millisecond older is too late.
        self.assertEqual([e.message for e in log.add(make_line(95, "a", "s"))], ["s"])
        self.assertEqual(log.too_late, 0)
        self.assertEqual(log.add(make_line(94, "a", "t")), [])
        self.assertEqual(log.too_late, 1)
        self.assertEqual([e.message for e in log.finish()], ["p", "r"])
        self.assertEqual(log.finish(), [])
        with self.assertRaises(ValueError):
            log.add(make_line(200, "a", "x"))

    def test_live_log_checks(self):
        for bad in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                LiveLog(bad)

    def test_live_log_random(self):
        rng = random.Random(9)
        for _ in range(200):
            late = rng.randrange(6)
            log, newest, kept, out, dropped = LiveLog(late), None, [], [], 0
            for i in range(30):
                moment = max(0, i + rng.randrange(-5, 6))
                line = make_line(moment, rng.choice("ab"), str(i))
                if newest is not None and moment < newest - late:
                    dropped += 1
                else:
                    kept.append((moment, i))
                    newest = moment if newest is None else max(newest, moment)
                out += log.add(line)
                self.assertEqual(len(out), sum(m <= newest - late for m, _ in kept))
            out += log.finish()
            self.assertEqual([e.message for e in out], [str(i) for _, i in sorted(kept)])
            self.assertEqual(log.too_late, dropped)


if __name__ == "__main__":
    unittest.main()
