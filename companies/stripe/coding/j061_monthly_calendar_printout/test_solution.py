"""Tests for j061. The brute force below walks the calendar one step at a time."""

import random
import subprocess
import sys
import unittest
from pathlib import Path

from solution import (
    calendar_from_line,
    day_of_week,
    days_in_month,
    is_leap_year,
    month_calendar,
    month_calendar_starting,
)

DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
MONTHS = (
    "January February March April May June "
    "July August September October November December"
).split()

FEB_2023 = "\n".join([
    "       February 2023",
    "Sun Mon Tue Wed Thu Fri Sat",
    "              1   2   3   4",
    "  5   6   7   8   9  10  11",
    " 12  13  14  15  16  17  18",
    " 19  20  21  22  23  24  25",
    " 26  27  28",
])

FEB_2024 = "\n".join([
    "       February 2024",
    "Sun Mon Tue Wed Thu Fri Sat",
    "                  1   2   3",
    "  4   5   6   7   8   9  10",
    " 11  12  13  14  15  16  17",
    " 18  19  20  21  22  23  24",
    " 25  26  27  28  29",
])


def brute_leap(year):
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def brute_length(year, month):
    if month == 2:
        return 29 if brute_leap(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def brute_months():
    """Yield (year, month, weekday index of day 1, length) from January 1900."""
    weekday = 1  # Monday
    for year in range(1900, 10000):
        for month in range(1, 13):
            length = brute_length(year, month)
            yield year, month, weekday, length
            weekday = (weekday + length) % 7


def brute_calendar(year, month, weekday, length, first=0):
    """Lay the month out by writing characters into fixed column positions."""
    title = f"{MONTHS[month - 1]} {year}"
    pad = 27 - len(title)
    left = pad // 2 + (pad % 2)  # str.center puts the odd space on the left here.
    lines = [" " * left + title]
    lines.append(" ".join(DAYS[(first + i) % 7] for i in range(7)))
    row = [" "] * 27
    column = (weekday - first) % 7
    for day in range(1, length + 1):
        text = str(day)
        end = column * 4 + 3
        row[end - len(text):end] = list(text)
        column += 1
        if column == 7 or day == length:
            lines.append("".join(row).rstrip())
            row = [" "] * 27
            column = 0
    return "\n".join(lines)


class SourceExamples(unittest.TestCase):
    def test_february_2023(self):
        self.assertEqual(month_calendar(2023, 2), FEB_2023)
        self.assertEqual(calendar_from_line("2023 2"), FEB_2023)

    def test_february_2024(self):
        self.assertEqual(month_calendar(2024, 2), FEB_2024)
        self.assertEqual(calendar_from_line("2024 2\n"), FEB_2024)


class Weekdays(unittest.TestCase):
    def test_anchor(self):
        self.assertEqual(day_of_week(1900, 1, 1), "Mon")

    def test_known_dates(self):
        self.assertEqual(day_of_week(1900, 1, 7), "Sun")
        self.assertEqual(day_of_week(1900, 3, 1), "Thu")  # 1900 is not leap.
        self.assertEqual(day_of_week(2000, 2, 29), "Tue")
        self.assertEqual(day_of_week(2000, 3, 1), "Wed")
        self.assertEqual(day_of_week(9999, 12, 31), "Fri")

    def test_random_days_against_a_day_by_day_walk(self):
        rng = random.Random(61)
        starts = {(y, m): (w, n) for y, m, w, n in brute_months()}
        for _ in range(3000):
            year, month = rng.randint(1900, 9999), rng.randint(1, 12)
            first, length = starts[(year, month)]
            day = rng.randint(1, length)
            self.assertEqual(day_of_week(year, month, day), DAYS[(first + day - 1) % 7])

    def test_bad_dates_raise(self):
        bad = [
            (1899, 12, 31), (10000, 1, 1), (2023, 0, 1), (2023, -1, 1),
            (2023, 13, 1), (2023, 1, 0), (2023, 1, -1), (2023, 1, 32),
            (2023, 2, 29), (1900, 2, 29), (2023, 4, 31),
            (True, 1, 1), (2023, 1.0, 1), ("2023", 1, 1),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                day_of_week(*args)


class LeapYears(unittest.TestCase):
    def test_rule(self):
        for year, expected in [(1900, False), (1996, True), (2000, True),
                               (2023, False), (2024, True), (2100, False),
                               (2400, True)]:
            with self.subTest(year=year):
                self.assertEqual(is_leap_year(year), expected)
                self.assertEqual(days_in_month(year, 2), 29 if expected else 28)

    def test_bad_labels_raise(self):
        for args in [(2023, 0), (2023, -3), (2023, 13), (1899, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                days_in_month(*args)
        with self.assertRaises(ValueError):
            is_leap_year(1899)


class Layout(unittest.TestCase):
    def test_every_month_in_range(self):
        for year, month, weekday, length in brute_months():
            expected = brute_calendar(year, month, weekday, length)
            actual = month_calendar(year, month)
            if actual != expected:  # Avoid 97,200 costly assert calls.
                self.assertEqual(actual, expected, (year, month))

    def test_odd_title_padding(self):
        # "May 2023" leaves 19 spaces, and 10 of them go on the left.
        self.assertEqual(month_calendar(2023, 5).split("\n")[0], " " * 10 + "May 2023")

    def test_four_full_weeks(self):
        lines = month_calendar(2026, 2).split("\n")
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[2], "  1   2   3   4   5   6   7")

    def test_six_weeks(self):
        lines = month_calendar(2023, 7).split("\n")
        self.assertEqual(len(lines), 8)
        self.assertEqual(lines[2], " " * 26 + "1")
        self.assertEqual(lines[-1], " 30  31")

    def test_no_trailing_spaces_or_final_newline(self):
        text = month_calendar(2023, 2)
        self.assertFalse(text.endswith("\n"))
        for line in text.split("\n"):
            self.assertEqual(line, line.rstrip())

    def test_bad_month_raises(self):
        for args in [(2023, 0), (2023, -1), (2023, 13), (1899, 12), (10000, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                month_calendar(*args)


class OtherWeekStart(unittest.TestCase):
    def test_random_months_and_first_columns(self):
        rng = random.Random(1185)
        months = list(brute_months())
        for year, month, weekday, length in rng.sample(months, 700):
            first = rng.randrange(7)
            self.assertEqual(
                month_calendar_starting(year, month, DAYS[first]),
                brute_calendar(year, month, weekday, length, first),
            )

    def test_bad_first_day_raises(self):
        for label in ["", "sun", "Sunday", 0, -1, None]:
            with self.subTest(label=label), self.assertRaises(ValueError):
                month_calendar_starting(2023, 2, label)


class InputLine(unittest.TestCase):
    def test_extra_spaces_and_leading_zero(self):
        self.assertEqual(calendar_from_line("  2023   02  "), FEB_2023)

    def test_bad_lines_raise(self):
        arabic_two = "\u0662"
        for line in ["", "2023", "2023 2 1", "2023 -2", "2023 +2", "2023 0",
                     "2023 13", "1899 1", "year month", "2023 " + arabic_two]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                calendar_from_line(line)

    def test_script_reads_standard_input(self):
        script = Path(sys.modules[calendar_from_line.__module__].__file__)
        result = subprocess.run(
            [sys.executable, "-B", str(script)],
            input="2023 2\n", capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout, FEB_2023 + "\n")


class Adversarial(unittest.TestCase):
    def test_sunday_start_with_monday_first_column(self):
        # January 2023 begins on a Sunday, so day 1 sits in the last column.
        lines = month_calendar_starting(2023, 1, "Mon").split("\n")
        self.assertEqual(lines[1], "Mon Tue Wed Thu Fri Sat Sun")
        self.assertEqual(lines[2], " " * 26 + "1")
        self.assertEqual(lines[-1], " 30  31")

    def test_last_month_in_range(self):
        lines = month_calendar(9999, 12).split("\n")
        self.assertEqual(lines[0], "       December 9999")
        self.assertTrue(lines[-1].endswith(" 31"))

    def test_hostile_tokens(self):
        fullwidth = "\uff12\uff10\uff12\uff13 2"
        for line in [fullwidth, "1" * 5000 + " 2", "2023 " + "1" * 5000, "2023.0 2"]:
            with self.subTest(line=line[:20]), self.assertRaises(ValueError):
                calendar_from_line(line)


if __name__ == "__main__":
    unittest.main()
