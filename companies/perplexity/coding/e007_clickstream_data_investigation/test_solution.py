import gzip
import io
import json
import random
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from functools import cmp_to_key
from pathlib import Path

from solution import (
    DayCtr,
    LoadReport,
    daily_ctr,
    extract_jsonl,
    flag_days,
    line_chart_svg,
    low_ctr_days,
    missing_days,
    profile_columns,
    read_events,
    recover_fields,
    sort_topics,
    suspicious_columns,
    utc_day,
    without_days,
)

# The example dataset of question.md (it is ours, not the source's).
EXAMPLE_LINES = [
    '{"timestamp": "2026-10-01T08:00:00Z", "event_type": 1, "dwell": 10, "blob": "ok"}',
    '{"timestamp": "2026-10-01T09:00:00Z", "event_type": 0, "dwell": 12, "blob": "ok"}',
    '{"timestamp": "2026-10-02T08:00:00Z", "event_type": 1, "dwell": 11, "blob": "a"b"}',
    '{"timestamp": "2026-10-02T09:00:00Z", "event_type": 0, "dwell": 13, "blob": "ok"}',
    '{"timestamp": "2026-10-03T08:00:00Z", "event_type": 0, "dwell": 90, "blob": "ok"}',
    '{"timestamp": "2026-10-03T09:00:00Z", "event_type": 0, "dwell": 92, "blob": "ok"}',
    '{"timestamp": "2026-10-04T08:00:00Z", "event_type": 1, "dwell": 12, "blob": "ok"}',
    '{"timestamp": "2026-10-04T09:00:00Z", "event_type": 0, "dwell": 10, "blob": "ok"}',
    '{"timestamp": "2026-10-04T10:0',
]


def rows(day, clicks, events, **extra):
    return [
        {"timestamp": f"{day}T12:00:00Z", "event_type": 1 if i < clicks else 0, **extra}
        for i in range(events)
    ]


class TopicSort(unittest.TestCase):
    def test_source_example(self):
        want = ["aaa_2", "aaa_5", "aaa_10", "bbb_1"]
        self.assertEqual(sort_topics(["aaa_2", "aaa_5", "aaa_10", "bbb_1"]), want)
        self.assertEqual(sort_topics(["bbb_1", "aaa_10", "aaa_5", "aaa_2"]), want)

    def test_prefix_decides_first_and_short_prefix_comes_first(self):
        self.assertEqual(sort_topics(["b_1", "ab_3", "a_99"]), ["a_99", "ab_3", "b_1"])

    def test_uppercase_sorts_before_lowercase(self):
        self.assertEqual(sort_topics(["a_1", "B_2"]), ["B_2", "a_1"])

    def test_ties_keep_input_order(self):
        self.assertEqual(sort_topics(["a_2", "a_02", "a_1"]), ["a_1", "a_2", "a_02"])
        self.assertEqual(sort_topics(["a_02", "a_2", "a_02"]), ["a_02", "a_2", "a_02"])

    def test_zero_and_huge_numbers(self):
        big, bigger = "a_" + "9" * 5000, "a_1" + "0" * 5000
        self.assertEqual(sort_topics([bigger, big, "a_1", "a_000"]), ["a_000", "a_1", big, bigger])

    def test_empty_and_input_not_changed(self):
        self.assertEqual(sort_topics([]), [])
        names = ["b_1", "a_1"]
        sort_topics(names)
        self.assertEqual(names, ["b_1", "a_1"])

    def test_non_ascii_letters_are_letters(self):
        self.assertEqual(sort_topics(["é_10", "é_9"]), ["é_9", "é_10"])

    def test_bad_names(self):
        for bad in ["", "abc", "_1", "a_", "a_-1", "a_1.5", "a_²", "a_٣", "a1_2", "a_b_1",
                    "a_1 ", "a_1\n", " a_1", "a_+1", "a_1_0"]:
            with self.subTest(bad), self.assertRaises(ValueError):
                sort_topics(["a_1", bad])

    def test_random_against_pairwise_comparison(self):
        rng = random.Random(7)

        def compare(p, q):
            (a, m), (b, n) = p.split("_"), q.split("_")
            if a != b:
                return -1 if a < b else 1
            return int(m) - int(n)

        for _ in range(300):
            names = [
                rng.choice(["a", "b", "ab", "Z"]) + "_" + "0" * rng.randrange(3)
                + str(rng.randrange(120))
                for _ in range(rng.randrange(12))
            ]
            slow = []  # stable insertion sort
            for name in names:
                i = len(slow)
                while i and cmp_to_key(compare)(name) < cmp_to_key(compare)(slow[i - 1]):
                    i -= 1
                slow.insert(i, name)
            self.assertEqual(sort_topics(names), slow)


class Unpack(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)

    def make_tar(self, members):
        path = self.root / "data.tar"
        with tarfile.open(path, "w") as archive:
            for name, data in members.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        return path

    def test_only_jsonl_files_are_unpacked(self):
        path = self.make_tar({"in/b.jsonl": b"{}\n", "a.jsonl": b"[]\n", "note.txt": b"x"})
        out = self.root / "out" / "deep"
        self.assertEqual(extract_jsonl(path, out), [out / "a.jsonl", out / "in" / "b.jsonl"])
        self.assertEqual((out / "in" / "b.jsonl").read_bytes(), b"{}\n")
        self.assertFalse((out / "note.txt").exists())

    def test_cut_download(self):
        path = self.make_tar({"a.jsonl": b"x" * 50_000})
        path.write_bytes(path.read_bytes()[:20_000])
        with self.assertRaises(ValueError):
            extract_jsonl(path, self.root / "out")

    def test_cut_between_two_members(self):
        path = self.make_tar({"a.jsonl": b"x" * 512, "b.jsonl": b"y" * 512})
        whole = path.read_bytes()
        for size in (1024, 1100, 2048):  # after a, inside the header of b, after b
            path.write_bytes(whole[:size])
            with self.subTest(size=size), self.assertRaises(ValueError):
                extract_jsonl(path, self.root / "out")

    def test_damaged_compressed_archive(self):
        path = self.make_tar({"a.jsonl": random.Random(1).randbytes(50_000)})
        whole = gzip.compress(path.read_bytes())
        path.write_bytes(whole)
        self.assertEqual(len(extract_jsonl(path, self.root / "out")), 1)
        flipped = bytearray(whole)
        flipped[25_000] ^= 255
        for data in (bytes(flipped), whole[:25_000], whole[:-4]):
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                extract_jsonl(path, self.root / "out")

    def test_not_an_archive_and_no_jsonl(self):
        junk = self.root / "junk.tar"
        junk.write_bytes(b"<html>error page</html>" * 100)
        with self.assertRaises(ValueError):
            extract_jsonl(junk, self.root / "out")
        with self.assertRaises(ValueError):
            extract_jsonl(self.make_tar({"note.txt": b"x"}), self.root / "out")

    def test_member_outside_dest(self):
        path = self.make_tar({"../evil.jsonl": b"{}"})
        with self.assertRaises(ValueError):
            extract_jsonl(path, self.root / "out")
        self.assertFalse((self.root / "evil.jsonl").exists())


class Reading(unittest.TestCase):
    def read(self, lines, **kwargs):
        report = LoadReport()
        records = list(read_events(lines, report=report, **kwargs))
        return records, (report.parsed, report.recovered, report.rejected)

    def test_drop_and_recover(self):
        records, counts = self.read(
            EXAMPLE_LINES, drop_columns=["blob"], recover_columns=["timestamp", "event_type"]
        )
        self.assertEqual(counts, (7, 1, 1))
        self.assertEqual(len(records), 8)
        self.assertEqual(records[2], {"timestamp": "2026-10-02T08:00:00Z", "event_type": 1})
        self.assertTrue(all("blob" not in r for r in records))

    def test_without_recovery_bad_lines_are_rejected(self):
        records, counts = self.read(EXAMPLE_LINES)
        self.assertEqual(counts, (7, 0, 2))
        self.assertEqual(records[0]["blob"], "ok")

    def test_blank_lines_and_non_objects(self):
        records, counts = self.read(["", "  \n", "[1]", "3", "null", '{"a": 1}\n'])
        self.assertEqual((records, counts), ([{"a": 1}], (1, 0, 3)))

    def test_bytes_with_bad_utf8_do_not_stop_the_read(self):
        records, counts = self.read([b'{"a": 1, "b": "\xff"}\n', b'{"a": 2}\n'])
        self.assertEqual(records, [{"a": 1, "b": "\ufffd"}, {"a": 2}])
        self.assertEqual(counts, (2, 0, 0))

    def test_huge_integer_and_deep_nesting_are_survivable(self):
        huge = '{"a": 1, "b": ' + "9" * 5000 + "}"
        deep = '{"a": 1, "b": ' + "[" * 200_000 + "}"
        records, counts = self.read([huge, deep], recover_columns=["a"])
        self.assertEqual(records, [{"a": 1}, {"a": 1}])
        self.assertEqual(counts, (0, 2, 0))

    def test_reads_one_line_at_a_time(self):
        def endless():
            while True:
                yield '{"a": 1}'

        self.assertEqual(next(read_events(endless())), {"a": 1})

    def test_recover_fields_values(self):
        line = '{"t": "x\\"y", "n": -1.5e2, "f": false, "z": null, "bad": @@}'
        self.assertEqual(
            recover_fields(line, ["t", "n", "f", "z"]),
            {"t": 'x"y', "n": -150.0, "f": False, "z": None},
        )

    def test_recover_fields_refuses_doubt(self):
        self.assertIsNone(recover_fields('{"e": 1, "bad": @, "e": 0}', ["e"]))
        self.assertIsNone(recover_fields('{"e": 1, "bad": @, "e": @@}', ["e"]))
        self.assertIsNone(recover_fields('{"e": @@, "bad": @, "e": 1}', ["e"]))
        self.assertIsNone(recover_fields('{"bad": @, "e": 1', ["e"]))
        self.assertIsNone(recover_fields('{"bad": @, "e": [1]}', ["e"]))
        self.assertIsNone(recover_fields('{"e": 1, "bad": @}', ["e", "t"]))
        self.assertIsNone(recover_fields('{"xe": 1, "bad": @}', ["e"]))

    def test_column_name_is_taken_literally(self):
        self.assertIsNone(recover_fields('{"axb": 1, @}', ["a.b"]))
        self.assertEqual(recover_fields('{"a.b": 1, @}', ["a.b"]), {"a.b": 1})


class Days(unittest.TestCase):
    def test_midnight_boundary(self):
        self.assertEqual(utc_day("2026-10-01T23:59:59Z"), "2026-10-01")
        self.assertEqual(utc_day("2026-10-02T00:00:00Z"), "2026-10-02")
        self.assertEqual(utc_day(86399), "1970-01-01")
        self.assertEqual(utc_day(86400.0), "1970-01-02")

    def test_offset_is_converted_and_no_offset_is_utc(self):
        self.assertEqual(utc_day("2026-10-01T20:00:00-05:00"), "2026-10-02")
        self.assertEqual(utc_day("2026-10-01T20:00:00"), "2026-10-01")
        self.assertEqual(utc_day("2026-10-01"), "2026-10-01")

    def test_bad_timestamps(self):
        for bad in [None, True, "", "soon", [], float("nan"), float("inf"), 1_790_000_000_000, 10**400,
                    "1791012341234", "1790000000", "0001-01-01T00:00:00+10:00"]:
            with self.subTest(repr(bad)[:40]), self.assertRaises(ValueError):
                utc_day(bad)

    def test_missing_days(self):
        self.assertEqual(missing_days([]), [])
        self.assertEqual(missing_days(["2026-10-01"]), [])
        self.assertEqual(missing_days(["2026-03-02", "2026-02-27", "2026-02-27"]),
                         ["2026-02-28", "2026-03-01"])


class Ctr(unittest.TestCase):
    def test_example(self):
        records = read_events(EXAMPLE_LINES, ["blob"], ["timestamp", "event_type"])
        report = daily_ctr(records)
        self.assertEqual([(d.day, d.clicks, d.events, d.ctr) for d in report.days], [
            ("2026-10-01", 1, 2, 0.5), ("2026-10-02", 1, 2, 0.5),
            ("2026-10-03", 0, 2, 0.0), ("2026-10-04", 1, 2, 0.5)])
        self.assertEqual(low_ctr_days(report.days), ["2026-10-03"])

    def test_rejecting_damaged_rows_changes_the_example_answer(self):
        # The damaged row of 2 October is its only click, so losing it hides the click.
        report = daily_ctr(read_events(EXAMPLE_LINES, ["blob"]))
        self.assertEqual([d.ctr for d in report.days], [0.5, 0.0, 0.0, 0.5])

    def test_invalid_event_values_stay_out_of_the_ratio(self):
        values = [1, 0, 1.0, 0.0, 2, -1, 0.5, "1", True, None, [1]]
        records = [{"timestamp": 0, "event_type": v} for v in values] + [{"timestamp": 0}]
        (day,) = daily_ctr(records).days
        self.assertEqual((day.events, day.clicks, day.invalid), (4, 2, 8))
        self.assertIs(type(day.clicks), int)

    def test_day_with_only_invalid_rows_has_no_ctr(self):
        (day,) = daily_ctr([{"timestamp": 0, "event_type": "x"}]).days
        self.assertIsNone(day.ctr)
        self.assertEqual(low_ctr_days([day] * 5), [])

    def test_undated_and_empty(self):
        report = daily_ctr([{"event_type": 1}, {"timestamp": "x", "event_type": 1}])
        self.assertEqual((report.days, report.undated), ([], 2))
        self.assertEqual(daily_ctr([]).days, [])

    def test_other_column_names(self):
        report = daily_ctr([{"ts": 0, "click": 1}], time_column="ts", event_column="click")
        self.assertEqual(report.days, [DayCtr("1970-01-01", 1, 1, 0)])

    def test_random_against_rescan(self):
        rng = random.Random(11)
        start = datetime(2026, 10, 1, tzinfo=timezone.utc)
        for _ in range(60):
            records = [
                {"timestamp": (start + timedelta(seconds=rng.randrange(5 * 86400))).isoformat(),
                 "event_type": rng.choice([0, 0, 1, None, 7])}
                for _ in range(rng.randrange(60))
            ]
            want = []
            for i in range(5):
                day = (start + timedelta(days=i)).date().isoformat()
                mine = [r["event_type"] for r in records if r["timestamp"].startswith(day)]
                if mine:
                    want.append(DayCtr(day, mine.count(0) + mine.count(1), mine.count(1),
                                       mine.count(None) + mine.count(7)))
            self.assertEqual(daily_ctr(records).days, want)


class FarDays(unittest.TestCase):
    @staticmethod
    def series(*values):
        return {f"2026-10-{i + 1:02d}": v for i, v in enumerate(values)}

    def test_direction(self):
        values = self.series(10, 11, 1, 10, 9, 40, 10)
        self.assertEqual(flag_days(values, "low"), ["2026-10-03"])
        self.assertEqual(flag_days(values, "high"), ["2026-10-06"])
        self.assertEqual(flag_days(values), ["2026-10-03", "2026-10-06"])

    def test_equal_values_and_zero_spread(self):
        self.assertEqual(flag_days(self.series(5, 5, 5, 5)), [])
        self.assertEqual(flag_days(self.series(0, 0, 0, 0), min_change=0), [])
        self.assertEqual(flag_days(self.series(0, 0, 0, 0.5)), ["2026-10-04"])
        # With no spread the relative change alone decides, and touching counts.
        self.assertEqual(flag_days(self.series(10, 10, 10, 8)), ["2026-10-04"])
        self.assertEqual(flag_days(self.series(10, 10, 10, 8.5)), [])

    def test_rounding_does_not_move_the_limits(self):
        # 0.5 - 0.4 is slightly below 0.1 in floats, but it is exactly 20% here.
        self.assertEqual(flag_days(self.series(0.5, 0.5, 0.5, 0.4)), ["2026-10-04"])
        # The distance and the limit are both 0.44478 here, so the day is not beyond it.
        values = self.series(0.0, 0.1, -0.1, 0.1, -0.1 * 3 * 1.4826)
        self.assertEqual(flag_days(values, threshold=3), [])

    def test_threshold_must_be_exceeded(self):
        # median 0, distances 1, 1, 0, 1, 1.4826: s = 1
        values = self.series(-1, 1, 0, 1, -1.4826)
        self.assertEqual(flag_days(values, threshold=1), [])
        self.assertEqual(flag_days(values, threshold=0.99), ["2026-10-05"])

    def test_scale_constant(self):
        # median 0, s = 1, so the default limit is 3.5 * 1.4826 = 5.1891
        self.assertEqual(flag_days(self.series(-1, 1, 0, 1, -5.18)), [])
        self.assertEqual(flag_days(self.series(-1, 1, 0, 1, -5.20)), ["2026-10-05"])

    def test_negative_median_uses_its_size(self):
        self.assertEqual(flag_days(self.series(-10, -10, -10, -9)), [])
        self.assertEqual(flag_days(self.series(-10, -10, -10, -5)), ["2026-10-04"])

    def test_two_bad_days_do_not_hide_each_other(self):
        values = self.series(0.30, 0.31, 0.02, 0.29, 0.30, 0.03, 0.31, 0.30)
        self.assertEqual(flag_days(values, "low"), ["2026-10-03", "2026-10-06"])

    def test_needs_three_days(self):
        self.assertEqual(flag_days({}), [])
        self.assertEqual(flag_days(self.series(1, 100)), [])
        self.assertEqual(flag_days(self.series(1, 1, 100)), ["2026-10-03"])

    def test_bad_arguments(self):
        for kwargs in [{"direction": "down"}, {"threshold": -1}, {"min_change": -0.1},
                       {"threshold": float("nan")}]:
            with self.subTest(kwargs), self.assertRaises(ValueError):
                flag_days(self.series(1, 2, 3), **kwargs)
        with self.assertRaises(ValueError):
            flag_days(self.series(1, 2, float("nan")))
        with self.assertRaises(ValueError):
            low_ctr_days([], min_events=0)

    def test_small_days_can_be_left_out(self):
        days = [DayCtr(f"2026-10-0{i}", 1000, 100) for i in range(1, 6)]
        days.append(DayCtr("2026-10-06", 5, 0))
        self.assertEqual(low_ctr_days(days), ["2026-10-06"])
        self.assertEqual(low_ctr_days(days, min_events=5), ["2026-10-06"])
        self.assertEqual(low_ctr_days(days, min_events=6), [])

    def test_high_ctr_is_not_low(self):
        days = [DayCtr(f"2026-10-0{i}", 100, 10) for i in range(1, 6)]
        self.assertEqual(low_ctr_days(days + [DayCtr("2026-10-06", 100, 90)]), [])

    def test_planted_bad_day_is_found_in_noise(self):
        rng = random.Random(5)
        for _ in range(20):
            bad = rng.randrange(1, 15)
            records = []
            for d in range(1, 15):
                p = 0.03 if d == bad else 0.30
                clicks = sum(rng.random() < p for _ in range(1000))
                records += rows(f"2026-10-{d:02d}", clicks, 1000)
            rng.shuffle(records)
            self.assertEqual(low_ctr_days(daily_ctr(records).days), [f"2026-10-{bad:02d}"])


class Chart(unittest.TestCase):
    NS = "{http://www.w3.org/2000/svg}"

    def circles(self, *args, **kwargs):
        return list(ET.fromstring(line_chart_svg(*args, **kwargs)).iter(self.NS + "circle"))

    def test_dip_is_lowest_and_marked(self):
        values = {"2026-10-03": 0.3, "2026-10-01": 0.3, "2026-10-02": 0.01}
        points = self.circles(values, "CTR", flagged=["2026-10-02"])
        self.assertEqual([p.get("class") for p in points], ["ok", "bad", "ok"])
        self.assertEqual(points[1].find(self.NS + "title").text, "2026-10-02: 0.01")
        ys = [float(p.get("cy")) for p in points]
        self.assertGreater(ys[1], ys[0])  # y grows downward in SVG
        xs = [float(p.get("cx")) for p in points]
        self.assertEqual(xs, sorted(set(xs)))

    def test_axis_includes_zero(self):
        # 10 and 9 are both far above zero, so the two points stay close together.
        ys = [float(p.get("cy")) for p in self.circles({"a": 10, "b": 9}, "t", height=300)]
        self.assertLess(ys[1] - ys[0], 30)

    def test_odd_inputs(self):
        self.assertEqual(len(self.circles({"a": 0}, "one <&> day")), 1)
        self.assertEqual(len(self.circles({"a": -1, "b": 2}, "t")), 2)
        with self.assertRaises(ValueError):
            line_chart_svg({}, "t")
        with self.assertRaises(ValueError):
            line_chart_svg({"a": float("inf")}, "t")


class OtherColumns(unittest.TestCase):
    def test_example(self):
        records = read_events(EXAMPLE_LINES, ["blob"], ["timestamp", "event_type", "dwell"])
        self.assertEqual(suspicious_columns(profile_columns(records)), [
            ("dwell", "mean", "2026-10-03"),
            ("event_type", "mean", "2026-10-03"),
            ("event_type", "distinct", "2026-10-03"),
        ])

    def test_summary_values(self):
        records = [
            {"timestamp": 0, "a": 1, "b": "x"},
            {"timestamp": 1, "a": 4, "b": None},
            {"timestamp": 2, "a": "bad"},
            {"timestamp": 3, "a": True, "b": "x"},
            {"timestamp": 86400, "b": {"k": [1]}},
            {"timestamp": None, "a": 99, "only_undated": 1},
        ]
        profile = profile_columns(records)
        self.assertEqual(list(profile), ["a", "b"])
        a, b = profile["a"], profile["b"]
        first, second = "1970-01-01", "1970-01-02"
        self.assertEqual((a[first].rows, a[first].present, a[first].numbers), (4, 4, 2))
        self.assertEqual((a[first].mean, a[first].distinct, a[first].other_rate), (2.5, 4, 0.5))
        self.assertEqual((a[second].missing_rate, a[second].mean, a[second].other_rate), (1, None, None))
        self.assertEqual((b[first].missing_rate, b[first].distinct), (0.5, 1))
        self.assertEqual((b[second].distinct, b[second].other_rate), (1, 1))

    def test_always_null_column_is_reported(self):
        profile = profile_columns([{"timestamp": 0, "a": None}])
        self.assertEqual(profile["a"]["1970-01-01"].missing_rate, 1)

    def test_numbers_that_do_not_fit(self):
        values = [10**400, float("nan"), float("inf"), 2]
        day = profile_columns([{"timestamp": 0, "a": v} for v in values])["a"]["1970-01-01"]
        self.assertEqual((day.numbers, day.mean, day.other_rate), (1, 2, 0.75))

    def test_distinct_cap(self):
        records = [{"timestamp": 0, "a": i} for i in range(1005)]
        self.assertEqual(profile_columns(records)["a"]["1970-01-01"].distinct, 1000)
        exact = profile_columns(records[:999])["a"]["1970-01-01"]
        self.assertEqual(exact.distinct, 999)

    def test_each_kind_of_problem_is_found(self):
        records = []
        for d in range(1, 8):
            day = f"2026-10-{d:02d}"
            for i in range(20):
                row = {"timestamp": f"{day}T00:00:00Z", "gone": 1, "kind": 1,
                       "shift": 5, "stuck": i}
                if d == 2:
                    del row["gone"]
                if d == 3:
                    row["kind"] = "1"
                if d == 4:
                    row["shift"] = 5000
                if d == 5:
                    row["stuck"] = 9.5
                records.append(row)
        found = suspicious_columns(profile_columns(records))
        # A column that is wholly absent also has no distinct values that day.
        self.assertEqual(found, [
            ("gone", "missing_rate", "2026-10-02"), ("gone", "distinct", "2026-10-02"),
            ("kind", "other_rate", "2026-10-03"),
            ("shift", "mean", "2026-10-04"),
            ("stuck", "distinct", "2026-10-05"),
        ])

    def test_healthy_data_is_quiet(self):
        records = [r for d in range(1, 8) for r in rows(f"2026-10-{d:02d}", 3, 10, dwell=4)]
        self.assertEqual(suspicious_columns(profile_columns(records)), [])


class Cleaning(unittest.TestCase):
    def test_bad_days_and_undated_rows_are_left_out(self):
        good, bad = rows("2026-10-01", 1, 2), rows("2026-10-02", 0, 2)
        kept = list(without_days(good + bad + [{"event_type": 1}], ["2026-10-02"]))
        self.assertEqual(kept, good)

    def test_nothing_excluded(self):
        records = rows("2026-10-01", 1, 2)
        self.assertEqual(list(without_days(records, [])), records)

    def test_whole_path_from_archive_to_clean_ctr(self):
        with tempfile.TemporaryDirectory() as folder:
            lines = []
            for d in range(1, 8):
                lines += [json.dumps(r) for r in rows(f"2026-10-{d:02d}", 0 if d == 4 else 3, 10)]
            data = "\n".join(lines).encode()
            with tarfile.open(Path(folder) / "d.tar", "w") as archive:
                info = tarfile.TarInfo("clicks.jsonl")
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
            (path,) = extract_jsonl(Path(folder) / "d.tar", folder)
            with open(path, "rb") as handle:
                bad = low_ctr_days(daily_ctr(read_events(handle)).days)
            self.assertEqual(bad, ["2026-10-04"])
            with open(path, "rb") as handle:
                days = daily_ctr(without_days(read_events(handle), bad)).days
            self.assertEqual({d.ctr for d in days}, {0.3})
            self.assertEqual(missing_days(d.day for d in days), bad)


if __name__ == "__main__":
    unittest.main()
