"""Tests for p033. They import only from the module solution."""

import random
import unittest
from decimal import ROUND_HALF_UP, Decimal

from solution import (
    FailureMetrics,
    LogEntry,
    merge_metrics,
    metrics_by_target,
    parse_log_line,
    solve,
    summarize_logs,
)

IP = "10.0.0.1"
TIME = "2026-07-01T10:00:00Z"


def make_line(status="200", ip=IP, time=TIME, target="/a"):
    return f"{ip} {time} {target} {status}"


# ---- A slow, separate reference written without solution.py ----

DIGITS = "0123456789"
OCTETS = {str(value) for value in range(256)}
STATUSES = {str(value) for value in range(100, 600)}


def reference_time_ok(text):
    if len(text) != 20:
        return False
    for ch, shape in zip(text, "dddd-dd-ddTdd:dd:ddZ"):
        if (shape == "d" and ch not in DIGITS) or (shape != "d" and ch != shape):
            return False
    year, month, day = int(text[:4]), int(text[5:7]), int(text[8:10])
    leap = year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)
    lengths = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if year < 1 or not 1 <= month <= 12 or not 1 <= day <= lengths[month - 1]:
        return False
    return int(text[11:13]) < 24 and int(text[14:16]) < 60 and int(text[17:19]) < 60


def reference_status(line):
    """Return the status of a valid line, or None."""
    fields, current = [], ""
    for ch in line:
        if ch == " ":
            fields.append(current)
            current = ""
        else:
            current += ch
    fields.append(current)
    if len(fields) != 4:
        return None
    ip, time, target, status = fields
    octets = ip.split(".")
    if len(octets) != 4 or any(octet not in OCTETS for octet in octets):
        return None
    if target[:1] != "/" or len(target.split()) != 1 or target.split()[0] != target:
        return None
    if status not in STATUSES or not reference_time_ok(time):
        return None
    return int(status)


def reference_output(lines):
    statuses = [s for s in map(reference_status, lines) if s is not None]
    c4 = sum(s // 100 == 4 for s in statuses)
    c5 = sum(s // 100 == 5 for s in statuses)
    share = Decimal("0.00")
    if statuses:
        share = (Decimal(100 * (c4 + c5)) / len(statuses)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    return f"{len(statuses)} {c4} {c5} {share}"


class ExampleTests(unittest.TestCase):
    def test_example_1_mixed_classes(self):
        text = (
            "6\n"
            "192.168.1.10 2026-07-01T10:00:00Z /index.html 200\n"
            "10.0.0.7 2026-07-01T10:00:01Z /api/users/42 404\n"
            "10.0.0.7 2026-07-01T10:00:02Z /api/orders 503\n"
            "256.0.0.1 2026-07-01T10:00:03Z /api/orders 500\n"
            "10.0.0.8 2026-02-30T10:00:04Z /api/orders 500\n"
            "10.0.0.9 2026-07-01T10:00:05Z /old 301\n"
        )
        self.assertEqual(solve(text), "4 1 1 50.00")

    def test_example_2_no_valid_line(self):
        text = (
            "3\n"
            "10.0.0.1  2026-07-01T10:00:00Z /a 200\n"
            "10.0.0.01 2026-07-01T10:00:00Z /a 404\n"
            "10.0.0.1 2026-07-01T10:00:00Z a 500\n"
        )
        self.assertEqual(solve(text), "0 0 0 0.00")

    def test_example_3_rounding(self):
        text = (
            "3\n"
            "0.0.0.0 2024-02-29T23:59:59Z / 599\n"
            "255.255.255.255 2026-01-01T00:00:00Z /a?x=1&y=2 400\n"
            "1.2.3.4 2026-12-31T00:00:00Z /b 399\n"
        )
        self.assertEqual(solve(text), "3 1 1 66.67")


class FieldTests(unittest.TestCase):
    def check(self, field, good, bad):
        for text in good:
            with self.subTest(good=text):
                self.assertIsNotNone(parse_log_line(make_line(**{field: text})))
        for text in bad:
            with self.subTest(bad=text):
                self.assertIsNone(parse_log_line(make_line(**{field: text})))

    def test_ipv4(self):
        self.check(
            "ip",
            ["0.0.0.0", "255.255.255.255", "10.20.30.40", "1.0.10.100"],
            ["", "1.2.3", "1.2.3.4.5", "256.1.1.1", "1.1.1.256", "01.2.3.4",
             "1.2.3.00", "1..2.3", "1.2.3.", ".1.2.3", "-1.2.3.4", "+1.2.3.4",
             "1.2.3.a", "1.2.3.4 ", "1.2.3.\u0664", "1.2.3.\u00b2", "1.2.3.4\n",
             "1.2.3." + "9" * 5000],
        )

    def test_timestamp(self):
        self.check(
            "time",
            [TIME, "2024-02-29T00:00:00Z", "2000-02-29T23:59:59Z",
             "0001-01-01T00:00:00Z", "9999-12-31T23:59:59Z"],
            ["", "2026-02-29T00:00:00Z", "1900-02-29T00:00:00Z",
             "2026-04-31T00:00:00Z", "2026-00-10T00:00:00Z",
             "2026-13-10T00:00:00Z", "2026-01-00T00:00:00Z",
             "2026-01-32T00:00:00Z", "2026-01-01T24:00:00Z",
             "2026-01-01T00:60:00Z", "2026-01-01T00:00:60Z",
             "0000-01-01T00:00:00Z", "2026-7-1T10:00:00Z",
             "2026-07-01T1:00:00Z", "2026-07-01t10:00:00Z",
             "2026-07-01T10:00:00z", "2026-07-01T10:00:00",
             "2026-07-01T10:00:00+00:00", "2026-07-01T10:00:00.5Z",
             "2026-07-01 10:00:00Z", TIME + "\n", " " + TIME,
             "202\u0666-07-01T10:00:00Z"],
        )

    def test_target(self):
        self.check(
            "target",
            ["/", "/a", "/a/b?x=1#y", "//", "/caf\u00e9"],
            ["", "a", "a/b", "http://x/y", "/a\tb", "/a b", "/a\u00a0b", "/a\n",
             " /a", "/a\x0c"],
        )

    def test_status(self):
        self.check(
            "status",
            ["100", "200", "399", "400", "499", "500", "599"],
            ["", "099", "99", "000", "600", "999", "1000", "0200", "+20", "-20",
             "2 0", "20x", "2.0", "2_0", "\u0662\u0660\u0660", "20\u00b2", "200\n"],
        )


class LineTests(unittest.TestCase):
    def test_fields_of_a_valid_line(self):
        self.assertEqual(
            parse_log_line("1.2.3.4 2026-07-01T10:00:00Z /x 404"),
            LogEntry("1.2.3.4", "2026-07-01T10:00:00Z", "/x", 404),
        )

    def test_each_field_can_reject_the_line(self):
        self.assertIsNotNone(parse_log_line(make_line()))
        for bad in (make_line(ip="1.2.3"), make_line(time="now"),
                    make_line(target="x"), make_line(status="600")):
            with self.subTest(line=bad):
                self.assertIsNone(parse_log_line(bad))

    def test_exactly_one_space(self):
        good = make_line()
        bad = ["", " ", "   ", " " + good, good + " ", good + " extra",
               good.replace(" ", "  ", 1), good.replace(" ", "\t"),
               good.replace(" /a", "\t/a"), good.rsplit(" ", 1)[0], good + "\n"]
        for line in bad:
            with self.subTest(line=line):
                self.assertIsNone(parse_log_line(line))


class SummaryTests(unittest.TestCase):
    def test_class_edges(self):
        lines = [make_line(s) for s in ("100", "399", "400", "499", "500", "599")]
        self.assertEqual(summarize_logs(lines), FailureMetrics(6, 2, 2))

    def test_invalid_failures_do_not_count(self):
        lines = [make_line("200"), make_line("500", ip="1.1.1.300")]
        self.assertEqual(summarize_logs(lines), FailureMetrics(1, 0, 0))

    def test_empty_and_one_pass_input(self):
        self.assertEqual(summarize_logs([]), FailureMetrics(0, 0, 0))
        stream = (make_line(s) for s in ("404", "200"))
        self.assertEqual(summarize_logs(stream), FailureMetrics(2, 1, 0))

    def test_duplicate_lines_each_count(self):
        self.assertEqual(summarize_logs([make_line("404")] * 3), FailureMetrics(3, 3, 0))


class PercentageTests(unittest.TestCase):
    def test_values(self):
        cases = [
            ((0, 0, 0), "0.00"), ((5, 0, 0), "0.00"), ((5, 2, 3), "100.00"),
            ((3, 1, 0), "33.33"), ((3, 1, 1), "66.67"), ((14, 0, 1), "7.14"),
            ((100_000, 1, 0), "0.00"), ((100_000, 99_999, 0), "100.00"),
            ((99, 1, 0), "1.01"),
        ]
        for counts, expected in cases:
            with self.subTest(counts=counts):
                self.assertEqual(FailureMetrics(*counts).failure_percentage, expected)

    def test_exact_half_rounds_up(self):
        for counts, expected in [((800, 1, 0), "0.13"), ((800, 1, 2), "0.38"),
                                 ((20_000, 1, 0), "0.01"), ((20_000, 0, 3), "0.02")]:
            with self.subTest(counts=counts):
                self.assertEqual(FailureMetrics(*counts).failure_percentage, expected)

    def test_bad_counts(self):
        for counts in [(-1, 0, 0), (1, -1, 0), (1, 0, -1), (1, 1, 1)]:
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                FailureMetrics(*counts)


class VariantTests(unittest.TestCase):
    def test_merge(self):
        self.assertEqual(merge_metrics([]), FailureMetrics(0, 0, 0))
        merged = merge_metrics([FailureMetrics(1, 1, 0), FailureMetrics(3, 0, 0)])
        self.assertEqual(merged, FailureMetrics(4, 1, 0))
        self.assertEqual(merged.failure_percentage, "25.00")

    def test_by_target(self):
        lines = [make_line("200", target="/a"), make_line("404", target="/a"),
                 make_line("500", target="/b"), make_line("200", target="/a?x=1"),
                 make_line("999", target="/c")]
        self.assertEqual(
            metrics_by_target(lines),
            {"/a": FailureMetrics(2, 1, 0), "/b": FailureMetrics(1, 0, 1),
             "/a?x=1": FailureMetrics(1, 0, 0)},
        )
        self.assertEqual(metrics_by_target([]), {})

    def test_by_target_class_edges(self):
        lines = [make_line(s) for s in ("100", "399", "400", "499", "500", "599")]
        self.assertEqual(metrics_by_target(lines), {"/a": FailureMetrics(6, 2, 2)})

    def test_by_target_adds_up_to_the_summary(self):
        rng = random.Random(330)
        lines = [make_line(str(rng.randint(95, 604)).zfill(3),
                           target=rng.choice(["/a", "/b", "/A", "b"]))
                 for _ in range(3000)]
        groups = metrics_by_target(lines)
        self.assertEqual(set(groups), {"/a", "/b", "/A"})
        self.assertEqual(merge_metrics(groups.values()), summarize_logs(lines))

    def test_metrics_default_to_zero_and_cannot_change(self):
        metrics = FailureMetrics()
        self.assertEqual(metrics, FailureMetrics(0, 0, 0))
        with self.assertRaises(AttributeError):
            metrics.total_requests = 5


class InputTextTests(unittest.TestCase):
    def test_line_endings(self):
        a, b = make_line("404"), make_line("200")
        for text in (f"2\n{a}\n{b}", f"2\n{a}\n{b}\n", f"2\r\n{a}\r\n{b}\r\n"):
            with self.subTest(text=text):
                self.assertEqual(solve(text), "2 1 0 50.00")

    def test_only_one_carriage_return_is_dropped(self):
        self.assertEqual(solve(f"1\n{make_line('404')}\r"), "1 1 0 100.00")
        self.assertEqual(solve(f"1\n{make_line('404')}\r\r\n"), "0 0 0 0.00")

    def test_huge_header(self):
        with self.assertRaises(ValueError):
            solve("9" * 5000 + "\n" + make_line())

    def test_blank_log_is_an_invalid_line(self):
        self.assertEqual(solve(f"2\n\n{make_line('500')}\n"), "1 0 1 100.00")

    def test_form_feed_does_not_end_a_line(self):
        text = f"2\n{make_line(target='/a' + chr(12))}\n{make_line('500')}\n"
        self.assertEqual(solve(text), "1 0 1 100.00")

    def test_lines_after_n_are_ignored(self):
        self.assertEqual(solve(f"1\n{make_line()}\n{make_line('500')}\n"), "1 0 0 0.00")

    def test_bad_header_or_missing_lines(self):
        line = make_line()
        for text in ("", "\n", f"0\n{line}\n", f"-1\n{line}\n", f"x\n{line}\n",
                     f"\u0661\n{line}\n", f"2\n{line}\n", "1\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class RandomTests(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(33)
        ips = ["0.0.0.0", "255.255.255.255", "1.2.3.4", "1.2.3.256", "1.2.3.04"]
        months = ["00", "01", "02", "04", "12", "13"]
        days = ["00", "01", "28", "29", "30", "31", "32"]
        clocks = ["00:00:00", "23:59:59", "24:00:00", "12:60:00", "12:00:60"]
        targets = ["/", "/a", "/b?x=1", "/c/d", "a"]
        statuses = ["099", "100", "200", "399", "400", "499", "500", "599", "600"]
        seen_valid = 0
        for _ in range(2500):
            lines = []
            for _ in range(rng.randint(1, 12)):
                if rng.random() < 0.6:
                    line = make_line(rng.choice(statuses[1:-1]), rng.choice(ips[:3]))
                else:
                    year = rng.choice(["0000", "1900", "2000", "2024", "2026"])
                    day = f"{year}-{rng.choice(months)}-{rng.choice(days)}"
                    line = make_line(rng.choice(statuses), rng.choice(ips),
                                     f"{day}T{rng.choice(clocks)}Z", rng.choice(targets))
                if rng.random() < 0.25:  # damage one character
                    at = rng.randrange(len(line))
                    new = rng.choice(["", " ", "  ", "\t", "0", "9", ".", "/", "Z", "\u0663"])
                    line = line[:at] + new + line[at + rng.randint(0, 1):]
                lines.append(line)
            expected = reference_output(lines)
            seen_valid += int(expected.split()[0])
            self.assertEqual(solve("\n".join([str(len(lines)), *lines])), expected, lines)
        self.assertGreater(seen_valid, 5000)

    def test_every_date_of_some_years(self):
        for year in (1900, 2000, 2023, 2024):
            for month in range(0, 14):
                for day in range(0, 33):
                    text = f"{year}-{month:02d}-{day:02d}T00:00:00Z"
                    accepted = parse_log_line(make_line(time=text)) is not None
                    self.assertEqual(accepted, reference_time_ok(text), text)

    def test_largest_n(self):
        lines = [make_line("404" if i % 4 == 0 else "200") for i in range(100_000)]
        self.assertEqual(solve("\n".join(["100000", *lines])), "100000 25000 0 25.00")


if __name__ == "__main__":
    unittest.main()
