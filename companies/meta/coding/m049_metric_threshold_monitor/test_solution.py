import contextlib
import io
import os
import random
import subprocess
import sys
import unittest
from decimal import Decimal

from solution import (
    find_alert_line,
    find_recent_alert_line,
    find_streak_alert_line,
    main,
    parse_number,
    warning_text,
)

HEADER = [
    "procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------\n",
    " r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu\n",
]
SOURCE_LINES = HEADER + ["2 0 101 5630832\n", "1 0  99 5630832\n", "2 0 200 5630832\n"]
REPORT_ROW = " 2  0 16777204 5630832  11664 31419024    9   26   245  1775 10371   11  4  1 94  1  0  0\n"


def run_main(argv, text):
    """Run main on a text and return (status, stdout)."""
    out = io.StringIO()
    status = main(argv, io.StringIO(text), out)
    return status, out.getvalue()


def then_fail(lines):
    """Yield the lines, then fail if the caller asks for one more."""
    yield from lines
    raise AssertionError("read past the line that decided the answer")


def readings_of(lines, column):
    """Brute-force readings for lines whose numbers are plain small integers."""
    found = []
    for number, line in enumerate(lines, start=1):
        fields = line.split()
        if len(fields) >= column and fields[column - 1].lstrip("-").isdecimal():
            found.append((number, int(fields[column - 1])))
    return found


def brute(lines, column, threshold, good_prefix):
    """Try every prefix of the readings and return the first line where the rule holds."""
    readings = readings_of(lines, column)
    for end in range(1, len(readings) + 1):
        flags = [value > threshold for _, value in readings[:end]]
        if good_prefix(flags):
            return readings[end - 1][0]
    return None


class SourceExamples(unittest.TestCase):
    def test_example_with_settings_on_first_line(self):
        status, out = run_main([], "3 100 2\n" + "".join(SOURCE_LINES))
        self.assertEqual((status, out), (0, "WARNING: column 3 exceeded 100 at least 2 times\n"))

    def test_example_with_flags(self):
        argv = ["--column", "3", "--threshold", "100", "--count", "2"]
        status, out = run_main(argv, "".join(SOURCE_LINES))
        self.assertEqual((status, out), (0, "WARNING: column 3 exceeded 100 at least 2 times\n"))

    def test_example_line_number(self):
        self.assertEqual(find_alert_line(SOURCE_LINES, 3, 100, 2), 5)

    def test_report_row_with_short_flag_and_no_count(self):
        status, out = run_main(["--col", "4", "--threshold", "100"], "".join(HEADER) + REPORT_ROW)
        self.assertEqual((status, out), (0, "WARNING: column 4 exceeded 100 at least 1 times\n"))

    def test_report_row_first_and_last_columns(self):
        lines = HEADER + [REPORT_ROW]
        self.assertEqual(find_alert_line(lines, 1, 1, 1), 3)
        self.assertEqual(find_alert_line(lines, 18, -1, 1), 3)
        self.assertIsNone(find_alert_line(lines, 19, -1, 1))


class BaseProblem(unittest.TestCase):
    def test_equal_value_is_not_a_breach(self):
        self.assertIsNone(find_alert_line(["5", "5.0", "4"], 1, 5, 1))
        self.assertEqual(find_alert_line(["5", "5.01"], 1, 5, 1), 2)

    def test_breaches_need_not_be_consecutive(self):
        self.assertEqual(find_alert_line(["9", "1", "9", "1", "9"], 1, 5, 3), 5)

    def test_one_breach_short(self):
        self.assertIsNone(find_alert_line(["9", "1", "9"], 1, 5, 3))

    def test_empty_and_blank_input(self):
        self.assertIsNone(find_alert_line([], 1, 0, 1))
        self.assertIsNone(find_alert_line(["\n", "   \n"], 1, -1, 1))

    def test_short_lines_are_skipped(self):
        self.assertEqual(find_alert_line(["9", "9 9", "9 9 9"], 3, 5, 1), 3)

    def test_text_fields_are_skipped(self):
        lines = ["x nan", "x inf", "x 1_000", "x 99%", "x 0x99", "x \u0669\u0669", "x 99"]
        self.assertEqual(find_alert_line(lines, 2, 5, 1), 7)

    def test_negative_and_fractional_values(self):
        self.assertEqual(find_alert_line(["-3", "-1.5"], 1, -2, 1), 2)
        self.assertEqual(find_alert_line(["0.1", "0.3"], 1, Decimal("0.2"), 1), 2)

    def test_large_integers_are_compared_exactly(self):
        # Both sides round to the same float.
        self.assertEqual(find_alert_line(["9007199254740993"], 1, 9007199254740992, 1), 1)

    def test_tabs_and_repeated_spaces(self):
        self.assertEqual(find_alert_line(["\t1 \t  9\r\n"], 2, 5, 1), 1)

    def test_very_large_column(self):
        self.assertIsNone(find_alert_line(["1 2 3"], 10**30, 0, 1))

    def test_stops_reading_at_the_deciding_line(self):
        self.assertEqual(find_alert_line(then_fail(["9", "1", "9"]), 1, 5, 2), 3)

    def test_does_not_keep_old_lines(self):
        class Line(str):
            alive = 0
            peak = 0

            def __new__(cls, text):
                cls.alive += 1
                cls.peak = max(cls.peak, cls.alive)
                return super().__new__(cls, text)

            def __del__(self):
                Line.alive -= 1

        self.assertIsNone(find_alert_line((Line("1 2") for _ in range(2000)), 1, 5, 1))
        self.assertLess(Line.peak, 100)

    def test_bad_settings(self):
        for column in (0, -1, True, 1.0):
            with self.subTest(column=column), self.assertRaises(ValueError):
                find_alert_line(["9"], column, 5, 1)
        for count in (0, -1, True, 1.0):
            with self.subTest(count=count), self.assertRaises(ValueError):
                find_alert_line(["9"], 1, 5, count)
        for threshold in (float("nan"), float("inf"), Decimal("nan"), "5", True):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                find_alert_line(["9"], 1, threshold, 1)

    def test_many_lines_and_long_lines(self):
        lines = ("1 2 3 4 5" for _ in range(200_000))
        self.assertIsNone(find_alert_line(lines, 5, 5, 1))
        long_line = "7 " * 5_000
        self.assertEqual(find_alert_line([long_line] * 500, 5_000, 6, 500), 500)


class ParseNumber(unittest.TestCase):
    def test_accepted(self):
        cases = {"0": "0", "-7": "-7", "+7": "7", "1.50": "1.5", ".5": "0.5", "5.": "5", "1e3": "1000", "2E-1": "0.2"}
        for text, value in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_number(text), Decimal(value))

    def test_rejected(self):
        for text in ("", "-", ".", "e3", "1e", "1.2.3", "nan", "inf", "Infinity", "1_0", "1,000", "5%",
                     "0x1f", " 5", "5\n", "\u0665", "1e99999999999999999999"):
            with self.subTest(text=text):
                self.assertIsNone(parse_number(text))


class MainFunction(unittest.TestCase):
    def assert_usage_error(self, argv, text):
        out = io.StringIO()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main(argv, io.StringIO(text), out)
        self.assertEqual(caught.exception.code, 2)
        self.assertEqual(out.getvalue(), "")

    def test_prints_nothing_without_enough_breaches(self):
        self.assertEqual(run_main([], "1 5 2\n9\n5\n"), (0, ""))
        self.assertEqual(run_main(["--column", "1", "--threshold", "5"], ""), (0, ""))

    def test_prints_only_one_warning(self):
        status, out = run_main(["--column", "1", "--threshold", "5", "--count", "2"], "9\n" * 10)
        self.assertEqual((status, out), (0, "WARNING: column 1 exceeded 5 at least 2 times\n"))

    def test_first_line_is_data_when_flags_are_given(self):
        status, out = run_main(["--column", "2", "--threshold", "50"], "1 99 1\n")
        self.assertEqual((status, out), (0, "WARNING: column 2 exceeded 50 at least 1 times\n"))

    def test_first_line_is_not_data_when_it_holds_the_settings(self):
        self.assertEqual(run_main([], "1 0 1\n"), (0, ""))

    def test_threshold_keeps_its_digits(self):
        self.assertEqual(run_main([], "1 2.50 1\n3")[1], "WARNING: column 1 exceeded 2.50 at least 1 times\n")
        argv = ["--column", "1", "--threshold", "-5"]
        self.assertEqual(run_main(argv, "-4\n")[1], "WARNING: column 1 exceeded -5 at least 1 times\n")

    def test_threshold_is_printed_as_typed(self):
        for text in ("1e3", "0.0000001", "+7", "-1e3"):
            with self.subTest(text=text):
                expected = f"WARNING: column 1 exceeded {text} at least 1 times\n"
                self.assertEqual(run_main([], f"1 {text} 1\n2000\n")[1], expected)
                self.assertEqual(run_main(["--column=1", f"--threshold={text}"], "2000\n")[1], expected)

    def test_main_stops_reading_and_flushes(self):
        class Output(io.StringIO):
            flushed = ""

            def flush(self):
                self.flushed = self.getvalue()

        out = Output()
        main(["--column", "1", "--threshold", "5"], then_fail(["9\n"]), out)
        self.assertEqual(out.flushed, "WARNING: column 1 exceeded 5 at least 1 times\n")

    def test_real_script_survives_undecodable_bytes(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solution.py")
        done = subprocess.run(
            [sys.executable, "-B", script, "--col", "2", "--threshold", "5"],
            input=b"\xff\xfe 5\nx 9\n",
            capture_output=True,
            env={**os.environ, "PYTHONIOENCODING": "utf-8:strict"},
            timeout=60,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), b"WARNING: column 2 exceeded 5 at least 1 times".split())

    def test_warning_text(self):
        self.assertEqual(warning_text(4, 0.5, 3), "WARNING: column 4 exceeded 0.5 at least 3 times")

    def test_missing_flags(self):
        self.assert_usage_error(["--column", "1"], "9\n")
        self.assert_usage_error(["--threshold", "1"], "9\n")
        self.assert_usage_error(["--count", "1"], "9\n")

    def test_bad_flag_values(self):
        for column, threshold, count in (("0", "5", "1"), ("-1", "5", "1"), ("1", "5", "0"), ("1.5", "5", "1"),
                                         ("1", "nan", "1"), ("1", "high", "1"), ("\u0661", "5", "1"), ("1_0", "5", "1")):
            with self.subTest(column=column, threshold=threshold, count=count):
                self.assert_usage_error([f"--column={column}", f"--threshold={threshold}", f"--count={count}"], "9\n")

    def test_bad_settings_line(self):
        for text in ("", "\n", "3 100\n", "3 100 2 1\n", "0 100 2\n", "3 x 2\n", "3 100 -2\n"):
            with self.subTest(text=text):
                self.assert_usage_error([], text + "1 2 300\n" * 3 if text else text)


class Variants(unittest.TestCase):
    def test_streak(self):
        lines = ["9", "9", "1", "9", "9", "9"]
        self.assertEqual(find_streak_alert_line(lines, 1, 5, 2), 2)
        self.assertEqual(find_streak_alert_line(lines, 1, 5, 3), 6)
        self.assertIsNone(find_streak_alert_line(lines, 1, 5, 4))

    def test_streak_equal_value_breaks_it(self):
        self.assertIsNone(find_streak_alert_line(["9", "5", "9"], 1, 5, 2))

    def test_streak_survives_a_repeated_header(self):
        self.assertEqual(find_streak_alert_line(["9", "swpd", "", "9"], 1, 5, 2), 4)

    def test_recent(self):
        lines = ["9", "1", "1", "9", "1", "9"]
        self.assertEqual(find_recent_alert_line(lines, 1, 5, 2, 3), 6)
        self.assertEqual(find_recent_alert_line(lines, 1, 5, 2, 4), 4)
        self.assertIsNone(find_recent_alert_line(lines, 1, 5, 2, 2))

    def test_recent_ignores_unusable_lines(self):
        self.assertEqual(find_recent_alert_line(["9", "swpd", "", "9"], 1, 5, 2, 2), 4)

    def test_variants_stop_reading(self):
        self.assertEqual(find_streak_alert_line(then_fail(["9", "9"]), 1, 5, 2), 2)
        self.assertEqual(find_recent_alert_line(then_fail(["9", "9"]), 1, 5, 2, 2), 2)

    def test_variant_bad_settings(self):
        with self.assertRaises(ValueError):
            find_streak_alert_line(["9"], 0, 5, 1)
        with self.assertRaises(ValueError):
            find_streak_alert_line(["9"], 1, 5, 0)
        for count, recent in ((2, 1), (1, 0), (0, 1), (1, True)):
            with self.subTest(count=count, recent=recent), self.assertRaises(ValueError):
                find_recent_alert_line(["9"], 1, 5, count, recent)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_random(self):
        rng = random.Random(49)
        for _ in range(3000):
            lines = [
                " ".join(rng.choice(["-2", "0", "1", "2", "3", "3", "cs", "--"]) for _ in range(rng.randint(0, 3)))
                for _ in range(rng.randint(0, 12))
            ]
            column, threshold = rng.randint(1, 3), rng.randint(-2, 3)
            count = rng.randint(1, 4)
            recent = rng.randint(count, 6)
            with self.subTest(lines=lines, column=column, threshold=threshold, count=count, recent=recent):
                self.assertEqual(
                    find_alert_line(lines, column, threshold, count),
                    brute(lines, column, threshold, lambda flags: sum(flags) >= count),
                )
                self.assertEqual(
                    find_streak_alert_line(lines, column, threshold, count),
                    brute(lines, column, threshold, lambda flags: len(flags) >= count and all(flags[-count:])),
                )
                self.assertEqual(
                    find_recent_alert_line(lines, column, threshold, count, recent),
                    brute(lines, column, threshold, lambda flags: sum(flags[-recent:]) >= count),
                )


if __name__ == "__main__":
    unittest.main()
