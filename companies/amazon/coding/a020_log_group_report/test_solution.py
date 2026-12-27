import random
import unittest
from datetime import datetime, timedelta

from solution import (
    EventHistory, LiveReport, build_report, build_report_between, build_report_by_events,
    build_report_latest, build_report_short_memory, check_quality, count_by_user,
    keep_latest, merge_counts, parse_line, split_counts, summarize_by_user,
    summarize_groups, to_epoch_seconds,
)

LOG = [
    "100 e1 ana search 5",
    "101 e2 bob search 7",
    "102 e1 ana search 5",
    "103 e3 ana search 4",
    "104 e4 cal search 7",
    "105 e5 bob checkout 2",
    "disk error, line lost",
]


def brute_entries(lines):
    """Read lines that are known to be either valid or short."""
    out = []
    for line in lines:
        parts = line.split()
        if len(parts) == 5:
            out.append((int(parts[0]), parts[1], parts[2], parts[3], int(parts[4])))
    return out


def brute_first(entries):
    """Keep an entry when no earlier entry has its id."""
    return [e for i, e in enumerate(entries) if all(p[1] != e[1] for p in entries[:i])]


def brute_latest(entries):
    """Keep an entry when no other line for its id beats it on (timestamp, position)."""
    return [e for i, e in enumerate(entries)
            if not any(o[1] == e[1] and (o[0], j) > (e[0], i) for j, o in enumerate(entries))]


def brute_window(entries, window):
    """Compare each entry with every counted entry so far."""
    kept = []
    for e in entries:
        if not any(p[1] == e[1] and e[0] - p[0] <= window for p in kept):
            kept.append(e)
    return kept


def brute_report(entries, k, column=3):
    """Rescan all entries for each (category, user) pair, then rank by the chosen column."""
    out = []
    for category in sorted({e[3] for e in entries}):
        rows = []
        for user in {e[2] for e in entries if e[3] == category}:
            amounts = [e[4] for e in entries if e[3] == category and e[2] == user]
            rows.append((category, user, len(amounts), sum(amounts)))
        rows.sort(key=lambda r: r[1])
        rows.sort(key=lambda r: r[column], reverse=True)
        out.extend(rows[:k])
    return out


def random_lines(rng, ordered=False):
    """Small names and amounts, so repeats and ties are common."""
    n = rng.randint(0, 25)
    times = [rng.randint(0, 20) for _ in range(n)]
    if ordered:
        times.sort()
    lines = []
    for t in times:
        if rng.random() < 0.1:
            lines.append(rng.choice(["", "broken", "1 e1 ana"]))
        else:
            lines.append(f"{t} e{rng.randint(1, 12)} u{rng.randint(1, 5)} "
                         f"c{rng.randint(1, 3)} {rng.randint(0, 3)}")
    return lines


class ParseTests(unittest.TestCase):
    def test_valid_line(self):
        entry = parse_line("  12\te9  ana search 030\n")
        self.assertEqual(tuple(entry), (12, "e9", "ana", "search", 30))
        self.assertEqual(entry.event_id, "e9")

    def test_zero_is_valid(self):
        self.assertEqual(tuple(parse_line("0 e1 ana search 0")), (0, "e1", "ana", "search", 0))

    def test_damaged_lines(self):
        for line in ["", "   ", "1 e1 ana search", "1 e1 ana search 5 6", "x e1 ana search 5",
                     "1 e1 ana search -5", "-1 e1 ana search 5", "1 e1 ana search +5",
                     "1 e1 ana search 1.5", "1 e1 ana search 1_0", "1 e1 ana search \u0665",
                     "\u00b2 e1 ana search 5"]:
            with self.subTest(line):
                self.assertIsNone(parse_line(line))

    def test_digit_limit(self):
        self.assertEqual(parse_line("1 e1 ana search " + "9" * 18).amount, 10**18 - 1)
        self.assertIsNone(parse_line("1 e1 ana search " + "9" * 19))
        self.assertIsNone(parse_line("9" * 5000 + " e1 ana search 1"))


class ReportTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(build_report(LOG, 2), [
            ("checkout", "bob", 1, 2), ("search", "ana", 2, 9), ("search", "bob", 1, 7)])

    def test_field_names(self):
        row = build_report(LOG, 1)[1]
        self.assertEqual((row.category, row.user, row.events, row.total), ("search", "ana", 2, 9))

    def test_small_examples(self):
        self.assertEqual(build_report([], 3), [])
        self.assertEqual(build_report(["7 e1 ana search 0"], 1), [("search", "ana", 1, 0)])
        self.assertEqual(build_report(["1 e1 ana search -5"], 1), [])

    def test_k_above_group_size(self):
        self.assertEqual(len(build_report(LOG, 100)), 4)

    def test_tie_at_the_cut_keeps_smaller_name(self):
        lines = ["1 e1 cal s 5", "2 e2 bob s 5", "3 e3 ana s 5"]
        self.assertEqual([r.user for r in build_report(lines, 2)], ["ana", "bob"])

    def test_first_line_wins_even_when_fields_differ(self):
        lines = ["5 e1 ana s 1", "9 e1 bob t 8", "1 e1 cal s 9"]
        self.assertEqual(build_report(lines, 5), [("s", "ana", 1, 1)])

    def test_damaged_line_does_not_use_up_the_id(self):
        self.assertEqual(build_report(["1 e1 ana s oops", "2 e1 ana s 3"], 1), [("s", "ana", 1, 3)])

    def test_case_matters(self):
        lines = ["1 e1 ana s 5", "2 E1 Ana s 5"]
        self.assertEqual([r.user for r in build_report(lines, 2)], ["Ana", "ana"])

    def test_accepts_a_generator(self):
        self.assertEqual(build_report((line for line in LOG), 2), build_report(LOG, 2))

    def test_bad_arguments(self):
        for k in (0, -1, True, 1.0, "2", None):
            for call in (lambda: build_report(LOG, k), lambda: build_report_by_events(LOG, k),
                         lambda: build_report_latest(LOG, k), lambda: build_report_between(LOG, k, 0, 9),
                         lambda: build_report_short_memory(LOG, k, 5), lambda: LiveReport(k)):
                with self.subTest(k=k), self.assertRaises(ValueError):
                    call()
        for call in (lambda: build_report("1 e1 ana s 5", 1), lambda: summarize_by_user("1 e1 ana s 5"),
                     lambda: check_quality("1 e1 ana s 5")):
            with self.assertRaises(ValueError):
                call()


class VariantTests(unittest.TestCase):
    def test_summarize_by_user(self):
        self.assertEqual(summarize_by_user(LOG), [("ana", 2, 9), ("bob", 2, 9), ("cal", 1, 7)])
        self.assertEqual(summarize_by_user([]), [])

    def test_by_events_ignores_total_on_ties(self):
        lines = ["1 e1 bob s 100", "2 e2 ana s 1", "3 e3 cal s 0", "4 e4 cal s 0"]
        self.assertEqual(build_report_by_events(lines, 2), [("s", "cal", 2, 0), ("s", "ana", 1, 1)])

    def test_latest_uses_the_largest_timestamp(self):
        lines = ["5 e1 ana s 1", "9 e1 bob t 8", "7 e1 cal s 9"]
        self.assertEqual(build_report_latest(lines, 5), [("t", "bob", 1, 8)])

    def test_latest_tie_goes_to_the_later_line(self):
        self.assertEqual(build_report_latest(["5 e1 ana s 1", "5 e1 ana s 2"], 1), [("s", "ana", 1, 2)])

    def test_between_edges(self):
        lines = ["1 e1 ana s 1", "2 e2 ana s 10", "3 e3 ana s 100"]
        self.assertEqual(build_report_between(lines, 1, 1, 3), [("s", "ana", 2, 11)])
        self.assertEqual(build_report_between(lines, 1, 2, 2), [])
        with self.assertRaises(ValueError):
            build_report_between(lines, 1, 3, 2)

    def test_between_removes_repeats_before_the_range(self):
        self.assertEqual(build_report_between(["1 e1 ana s 5", "4 e1 ana s 5"], 1, 3, 9), [])


class FollowUpTests(unittest.TestCase):
    def test_live_report(self):
        live = LiveReport(2)
        self.assertEqual(live.report(), [])
        self.assertEqual([live.add(line) for line in LOG], [True, True, False, True, True, True, False])
        self.assertFalse(live.add(""))
        self.assertEqual(live.report(), build_report(LOG, 2))
        self.assertEqual(live.report(), build_report(LOG, 2), "a query must not change the data")

    def test_short_memory_edges(self):
        self.assertEqual(build_report_short_memory(["1 e1 ana s 5", "4 e1 ana s 5"], 1, 3), [("s", "ana", 1, 5)])
        self.assertEqual(build_report_short_memory(["1 e1 ana s 5", "5 e1 ana s 5"], 1, 3), [("s", "ana", 2, 10)])
        self.assertEqual(build_report_short_memory(["1 e1 ana s 5", "1 e1 ana s 5"], 1, 0), [("s", "ana", 1, 5)])

    def test_ignored_repeat_does_not_extend_the_window(self):
        lines = ["1 e1 ana s 5", "3 e1 ana s 5", "5 e1 ana s 5"]
        self.assertEqual(build_report_short_memory(lines, 1, 3), [("s", "ana", 2, 10)])

    def test_short_memory_bad_input(self):
        with self.assertRaises(ValueError):
            build_report_short_memory(LOG, 1, -1)
        with self.assertRaises(ValueError):
            build_report_short_memory(["5 e1 ana s 5", "4 e2 ana s 5"], 1, 3)

    def test_quality(self):
        self.assertEqual(check_quality(LOG + ["", " \n"]), (5, 1, 1, 2))
        self.assertEqual(check_quality([]), (0, 0, 0, 0))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(600):
            lines = random_lines(rng)
            k = rng.randint(1, 6)
            entries = brute_entries(lines)
            first = brute_first(entries)
            with self.subTest(lines=lines, k=k):
                self.assertEqual(build_report(lines, k), brute_report(first, k))
                self.assertEqual(build_report_by_events(lines, k), brute_report(first, k, column=2))
                self.assertEqual(build_report_latest(lines, k), brute_report(brute_latest(entries), k))
                start = rng.randint(0, 20)
                end = rng.randint(start, 21)
                inside = [e for e in first if start <= e[0] < end]
                self.assertEqual(build_report_between(lines, k, start, end), brute_report(inside, k))
                # One shared category turns the per-category report into the per-user one.
                merged = brute_report([(*e[:3], "all", e[4]) for e in first], len(first) + 1)
                self.assertEqual(summarize_by_user(lines), [row[1:] for row in merged])
                quality = check_quality(lines)
                self.assertEqual(sum(quality), len(lines))
                self.assertEqual(quality[:2], (len(first), len(entries) - len(first)))

    def test_short_memory_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(600):
            lines = random_lines(rng, ordered=True)
            k, window = rng.randint(1, 6), rng.randint(0, 12)
            with self.subTest(lines=lines, k=k, window=window):
                want = brute_report(brute_window(brute_entries(lines), window), k)
                self.assertEqual(build_report_short_memory(lines, k, window), want)

    def test_live_report_matches_every_prefix(self):
        rng = random.Random(22)
        for _ in range(60):
            lines = random_lines(rng)
            live = LiveReport(2)
            for i, line in enumerate(lines, 1):
                live.add(line)
                self.assertEqual(live.report(), brute_report(brute_first(brute_entries(lines[:i])), 2))

    def test_large_input(self):
        lines = [f"{i} e{i} u{i % 5000} c{i % 3} 1" for i in range(100_000)]
        report = build_report(lines, 3)
        self.assertEqual(len(report), 9)
        self.assertEqual(check_quality(lines).kept, 100_000)


class AdversarialTests(unittest.TestCase):
    def test_all_zero_totals_still_rank_by_name(self):
        lines = ["0 e1 cal s 0", "0 e2 ana s 0", "0 e3 bob s 0"]
        self.assertEqual([r.user for r in build_report(lines, 2)], ["ana", "bob"])

    def test_non_ascii_digits_are_damaged_in_both_fields(self):
        lines = ["\u0661 e1 ana s 5", "1 e1 ana s \u0665", "1 e1 ana s \uff15", "1 e1 ana s 5"]
        self.assertEqual(build_report(lines, 1), [("s", "ana", 1, 5)])
        self.assertEqual(check_quality(lines), (1, 0, 3, 0))

    def test_same_user_in_two_categories_is_kept_apart(self):
        lines = ["1 e1 ana b 1", "2 e2 ana B 2", "3 e3 ana a 3"]
        self.assertEqual(build_report(lines, 1),
                         [("B", "ana", 1, 2), ("a", "ana", 1, 3), ("b", "ana", 1, 1)])

    def test_huge_k_and_exact_sums(self):
        big = "9" * 18
        lines = [f"1 e{i} ana s {big}" for i in range(20)] + ["1 x bob s 1"]
        self.assertEqual(build_report(lines, 10**30),
                         [("s", "ana", 20, 20 * (10**18 - 1)), ("s", "bob", 1, 1)])

    def test_older_correction_does_not_replace_a_newer_one(self):
        lines = ["9 e1 ana s 1", "2 e1 bob s 7", "9 e1 cal s 0", "8 e1 bob s 7"]
        self.assertEqual(build_report_latest(lines, 3), [("s", "cal", 1, 0)])

    def test_window_restarts_at_the_newly_counted_line(self):
        # Counted at 0 and at 4. The line at 7 is 3 after the second one.
        lines = ["0 e1 ana s 1", "4 e1 ana s 1", "7 e1 ana s 1", "8 e1 ana s 1"]
        self.assertEqual(build_report_short_memory(lines, 1, 3), [("s", "ana", 3, 3)])

    def test_control_whitespace_and_tabs_split_fields(self):
        lines = ["1\te1\tana\ts\t5\r\n", "2 e2 ana s 1\x00", "3 e3 ana s \u00bd"]
        self.assertEqual(build_report(lines, 1), [("s", "ana", 1, 5)])
        self.assertEqual(check_quality(lines), (1, 0, 2, 0))

    def test_damaged_original_lets_the_later_copy_count_in_range(self):
        lines = ["1 e1 ana s -5", "4 e1 ana s 5"]
        self.assertEqual(build_report_between(lines, 1, 3, 9), [("s", "ana", 1, 5)])


class SourceVariantTests(unittest.TestCase):
    ACTIONS = ["u1 click", "u1 view", "u2 click"]

    def test_keep_latest_source_example(self):
        self.assertEqual(keep_latest([("e1", 10), ("e2", 12), ("e1", 15)]), [("e1", 15), ("e2", 12)])

    def test_keep_latest_edges(self):
        self.assertEqual(keep_latest([]), [])
        self.assertEqual(keep_latest([("b", 9), ("a", 1), ("b", 3)]), [("b", 9), ("a", 1)])
        self.assertEqual(keep_latest([("e1", -5), ("e1", -9)]), [("e1", -5)])
        self.assertEqual(keep_latest(iter([("e1", 4), ("e1", 4)])), [("e1", 4)])

    def test_count_by_user_source_example(self):
        self.assertEqual(count_by_user(self.ACTIONS),
                         {"u1": {"click": 1, "view": 1}, "u2": {"click": 1}})

    def test_count_by_user_edges(self):
        self.assertEqual(count_by_user([]), {})
        self.assertEqual(count_by_user(["", "u1", "u1 click now", " u1\tclick\n", "u1 click"]),
                         {"u1": {"click": 2}})
        with self.assertRaises(ValueError):
            count_by_user("u1 click")

    def test_groups_by_count_and_by_recency(self):
        rows = summarize_groups(LOG)
        self.assertEqual(rows, [("ana", 2, 103), ("bob", 2, 105), ("cal", 1, 104)])
        self.assertEqual((rows[0].name, rows[0].events, rows[0].last_seen), ("ana", 2, 103))
        self.assertEqual(summarize_groups(LOG, sort_by="recent"),
                         [("bob", 2, 105), ("cal", 1, 104), ("ana", 2, 103)])
        self.assertEqual(summarize_groups(LOG, "category"), [("search", 4, 104), ("checkout", 1, 105)])
        self.assertEqual(summarize_groups(LOG, "category", "recent"),
                         [("checkout", 1, 105), ("search", 4, 104)])

    def test_groups_ties_go_by_name(self):
        lines = ["0 e1 cal s 1", "0 e2 ana s 9", "0 e3 bob s 5"]
        for sort_by in ("count", "recent"):
            self.assertEqual([r.name for r in summarize_groups(lines, sort_by=sort_by)],
                             ["ana", "bob", "cal"])

    def test_groups_count_a_repeat_once_and_reject_bad_options(self):
        self.assertEqual(summarize_groups(["1 e1 ana s 1", "9 e1 ana s 1"]), [("ana", 1, 1)])
        for args in (("amount",), ("user", "total")):
            with self.assertRaises(ValueError):
                summarize_groups(LOG, *args)

    def test_history_and_rollback(self):
        h = EventHistory()
        self.assertIsNone(h.current("e1"))
        self.assertFalse(h.rollback("e1"))
        self.assertEqual(h.history("e1"), [])
        h.add("e1", 10, "a")
        h.add("e1", 15, "b")
        h.add("e1", 12, "late")
        self.assertEqual(h.current("e1"), (15, "b"))
        self.assertEqual(h.history("e1"), [(10, "a"), (15, "b"), (12, "late")])
        h.add("e1", 15, "tie")
        self.assertEqual(h.current("e1"), (15, "tie"))
        self.assertTrue(h.rollback("e1"))
        self.assertTrue(h.rollback("e1"))
        self.assertEqual(h.current("e1"), (15, "b"))
        self.assertTrue(h.rollback("e1"))
        self.assertEqual(h.current("e1"), (10, "a"))
        self.assertTrue(h.rollback("e1"))
        self.assertIsNone(h.current("e1"))
        self.assertFalse(h.rollback("e1"))

    def test_history_returns_a_copy(self):
        h = EventHistory()
        h.add("e1", 1, "a")
        h.history("e1").append((9, "z"))
        self.assertEqual(h.history("e1"), [(1, "a")])
        self.assertEqual(h.current("e1"), (1, "a"))

    def test_time_zones(self):
        for text in ("1970-01-01T00:00:00Z", "1970-01-01T05:30:00+05:30", "1969-12-31T19:00:00-05:00",
                     "1970-01-01T00:00:00-00:00"):
            with self.subTest(text):
                self.assertEqual(to_epoch_seconds(text), 0)
        self.assertEqual(to_epoch_seconds("1970-01-02T00:00:01Z"), 86401)
        self.assertEqual(to_epoch_seconds("1969-12-31T23:59:59Z"), -1)
        self.assertEqual(to_epoch_seconds("2024-02-29T00:00:00+23:59"),
                         to_epoch_seconds("2024-02-28T00:01:00Z"))

    def test_bad_timestamps(self):
        for text in ("", "1970-01-01T00:00:00", "1970-01-01 00:00:00Z", "1970-01-01T00:00:00z",
                     "2026-02-29T00:00:00Z", "2026-13-01T00:00:00Z", "2026-01-01T24:00:00Z",
                     "2026-01-01T00:00:60Z", "2026-01-01T00:00:00+24:00", "2026-01-01T00:00:00+05:60",
                     "2026-01-01T00:00:00+0530", "2026-01-01T00:00:00Zx", "2026-01-01T00:00:00Z\n",
                     "\u0662026-01-01T00:00:00Z"):
            with self.subTest(text):
                self.assertIsNone(to_epoch_seconds(text))

    def test_split_and_merge(self):
        logs = ["u1 click"] * 9 + ["u2 view", "u3 view", "bad line here"]
        for hot in ((), ("u1",)):
            tables = list(split_counts(logs, 4, hot))
            self.assertEqual(len(tables), 4)
            self.assertEqual(merge_counts(tables), count_by_user(logs))
        plain = list(split_counts(logs, 4))
        self.assertEqual(sum("u1" in table for table in plain), 1)
        spread = list(split_counts(logs, 4, ["u1"]))
        self.assertEqual([table["u1"]["click"] for table in spread], [3, 2, 2, 2])
        for user in ("u2", "u3"):
            self.assertEqual(sum(user in table for table in spread), 1)

    def test_each_hot_user_is_dealt_separately(self):
        logs = ["a x", "b x"] * 2
        self.assertEqual(split_counts(logs, 2, {"a", "b"}),
                         [{"a": {"x": 1}, "b": {"x": 1}}, {"a": {"x": 1}, "b": {"x": 1}}])

    def test_merge_leaves_inputs_alone(self):
        first, second = {"u": {"x": 1}}, {"u": {"x": 2}}
        self.assertEqual(merge_counts([first, second]), {"u": {"x": 3}})
        self.assertEqual((first, second), ({"u": {"x": 1}}, {"u": {"x": 2}}))
        self.assertEqual(merge_counts([]), {})

    def test_split_bad_arguments(self):
        for parts in (0, -1, True, 2.0):
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                split_counts(["u x"], parts)
        for call in (lambda: split_counts("u x", 2), lambda: split_counts(["u x"], 2, "u")):
            with self.assertRaises(ValueError):
                call()


class SourceVariantRandomTests(unittest.TestCase):
    def test_keep_latest_and_counts(self):
        rng = random.Random(23)
        for _ in range(500):
            events = [(f"e{rng.randint(1, 5)}", rng.randint(-3, 6)) for _ in range(rng.randint(0, 20))]
            ids = [e for i, (e, _) in enumerate(events) if all(p != e for p, _ in events[:i])]
            want = [(e, max(t for other, t in events if other == e)) for e in ids]
            self.assertEqual(keep_latest(events), want)
            logs = [f"u{rng.randint(1, 4)} a{rng.randint(1, 3)}" for _ in range(rng.randint(0, 20))]
            direct = {}
            for line in logs:
                user, action = line.split()
                direct.setdefault(user, {})[action] = logs.count(line)
            self.assertEqual(count_by_user(logs), direct)
            hot = [f"u{i}" for i in range(1, 5) if rng.random() < 0.4]
            tables = list(split_counts(logs, rng.randint(1, 5), hot))
            self.assertEqual(merge_counts(tables), direct)
            for user in set(direct) - set(hot):
                self.assertEqual(sum(user in table for table in tables), 1)
            for user in set(direct) & set(hot):
                loads = [sum(table.get(user, {}).values()) for table in tables]
                self.assertLessEqual(max(loads) - min(loads), 1)

    def test_groups(self):
        rng = random.Random(24)
        for _ in range(400):
            lines = random_lines(rng)
            first = brute_first(brute_entries(lines))
            for group_by, column in (("user", 2), ("category", 3)):
                rows = [(name, sum(e[column] == name for e in first),
                         max(e[0] for e in first if e[column] == name))
                        for name in sorted({e[column] for e in first})]
                for sort_by, rank in (("count", 1), ("recent", 2)):
                    want = sorted(rows, key=lambda r: r[rank], reverse=True)
                    self.assertEqual(summarize_groups(lines, group_by, sort_by), want)

    def test_history(self):
        rng = random.Random(25)
        for _ in range(300):
            h, model = EventHistory(), {}
            for step in range(30):
                key = rng.choice("ab")
                versions = model.setdefault(key, [])
                if rng.random() < 0.6:
                    stamp = rng.randint(0, 5)
                    h.add(key, stamp, str(step))
                    versions.append((stamp, str(step)))
                else:
                    self.assertEqual(h.rollback(key), bool(versions))
                    if versions:
                        versions.pop()
                best = max(enumerate(versions), key=lambda p: (p[1][0], p[0]), default=(0, None))[1]
                self.assertEqual(h.current(key), best)
                self.assertEqual(h.history(key), versions)

    def test_time_zone_round_trip(self):
        rng = random.Random(26)
        base = datetime(1970, 1, 1)
        for _ in range(2000):
            seconds = rng.randint(-2_000_000_000, 4_000_000_000)
            minutes = rng.randint(-(23 * 60 + 59), 23 * 60 + 59)
            local = base + timedelta(seconds=seconds, minutes=minutes)
            sign = "-" if minutes < 0 else "+"
            hours, rest = divmod(abs(minutes), 60)
            text = f"{local:%Y-%m-%dT%H:%M:%S}{sign}{hours:02d}:{rest:02d}"
            self.assertEqual(to_epoch_seconds(text), seconds, text)


if __name__ == "__main__":
    unittest.main()
