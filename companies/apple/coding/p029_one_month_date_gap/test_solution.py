import calendar
import random
import unittest
from datetime import date, timedelta

from solution import (
    EXACTLY_ONE_MONTH,
    OVER_ONE_MONTH,
    WITHIN_ONE_MONTH,
    classify,
    classify_any_order,
    classify_fixed_days,
    classify_lines,
    classify_month_end,
    classify_with_library,
    compare_to_months,
)

EXACT, WITHIN, OVER = "EXACTLY_ONE_MONTH", "WITHIN_ONE_MONTH", "OVER_ONE_MONTH"

BASE_CASES = [
    ("2026-01-31", "2026-02-28", WITHIN),  # the pair named in the source
    ("2026-03-15", "2026-04-15", EXACT),
    ("2026-03-15", "2026-04-14", WITHIN),
    ("2026-03-15", "2026-04-16", OVER),
    ("2026-03-01", "2026-03-31", WITHIN),
    ("2026-03-31", "2026-05-01", OVER),
    ("2025-12-20", "2026-01-20", EXACT),
    ("2025-12-20", "2026-01-19", WITHIN),
    ("2025-12-20", "2026-01-21", OVER),
    ("2025-04-10", "2026-04-10", OVER),
    ("2026-07-04", "2026-07-04", WITHIN),
]

BAD_DATES = [
    "", "2026-1-05", "2026-01-5", "2026/01/05", "20260105", "2026-W01-1",
    " 2026-01-05", "2026-01-05\n", "2026-01-05T00:00", "-026-01-05",
    "+026-01-05", "2026-00-10", "2026-13-10", "2026-01-00", "2026-01-32",
    "2026-04-31", "2026-02-29", "1900-02-29", "0000-01-01",
    "2026-01-0\u0665", "\u0662026-01-05", "2026-01-\u00b25", "2026-01--5",
]


def walk(date1, date2, months=1):
    """Step one day at a time and count how often a new month starts."""
    here, end = date.fromisoformat(date1), date.fromisoformat(date2)
    start_day, crossed = here.day, 0
    while here < end:
        here += timedelta(days=1)
        crossed += here.day == 1
    if crossed != months:
        return -1 if crossed < months else 1
    return (end.day > start_day) - (end.day < start_day)


def name(sign):
    return {-1: WITHIN, 0: EXACT, 1: OVER}[sign]


def random_pair(rng, max_gap):
    start = date(1890, 1, 1) + timedelta(days=rng.randrange(80000))
    if rng.random() < 0.4:  # push many starts to the end of a month
        start = start.replace(day=calendar.monthrange(start.year, start.month)[1])
    return start.isoformat(), (start + timedelta(days=rng.randint(0, max_gap))).isoformat()


class BaseRule(unittest.TestCase):
    def test_label_values(self):
        self.assertEqual(
            (EXACTLY_ONE_MONTH, WITHIN_ONE_MONTH, OVER_ONE_MONTH), (EXACT, WITHIN, OVER)
        )

    def test_examples(self):
        for date1, date2, want in BASE_CASES:
            with self.subTest(date1=date1, date2=date2):
                self.assertEqual(classify(date1, date2), want)
                self.assertEqual(classify_with_library(date1, date2), want)
                self.assertEqual(classify_any_order(date1, date2), want)
                self.assertEqual(classify_lines(f"{date1}\n{date2}\n"), want)

    def test_day_after_a_short_february_is_over(self):
        self.assertEqual(classify("2026-01-31", "2026-03-01"), OVER)

    def test_same_month_number_in_the_next_year_is_over(self):
        self.assertEqual(classify("2025-01-31", "2026-02-01"), OVER)

    def test_end_of_the_calendar_range(self):
        self.assertEqual(classify("9999-11-30", "9999-12-30"), EXACT)
        self.assertEqual(classify("9999-12-01", "9999-12-31"), WITHIN)
        self.assertEqual(classify("0001-01-01", "0001-02-01"), EXACT)
        self.assertEqual(classify("0001-01-01", "9999-12-31"), OVER)

    def test_random_against_day_walk(self):
        rng = random.Random(29)
        for _ in range(4000):
            date1, date2 = random_pair(rng, 75)
            want = name(walk(date1, date2))
            self.assertEqual(classify(date1, date2), want, (date1, date2))
            self.assertEqual(classify_with_library(date1, date2), want, (date1, date2))

    def test_start_dates_without_an_exact_partner(self):
        for year, count in ((2025, 7), (2024, 6)):
            missing, day = 0, date(year, 1, 1)
            while day.year == year:
                later = (day + timedelta(days=k) for k in range(63))
                labels = {classify(day.isoformat(), d.isoformat()) for d in later}
                missing += EXACT not in labels
                day += timedelta(days=1)
            self.assertEqual(missing, count)


class BadInput(unittest.TestCase):
    def test_bad_dates_in_either_position(self):
        functions = [
            classify, classify_any_order, classify_month_end,
            classify_fixed_days, classify_with_library,
        ]
        for bad in BAD_DATES:
            for function in functions:
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad, "9999-12-31")
                    with self.assertRaises(ValueError):
                        function("0001-01-01", bad)

    def test_wrong_order(self):
        functions = [
            classify, classify_month_end, classify_fixed_days, classify_with_library,
        ]
        for function in functions:
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function("2026-02-02", "2026-02-01")

    def test_input_that_is_not_text(self):
        for bad in (None, 20260105):
            for function in (classify, classify_month_end, classify_with_library):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function(bad, "9999-12-31")

    def test_last_day_of_every_month(self):
        for year in (1, 1900, 2000, 2023, 2024, 2100, 9998):
            for month in range(1, 13):
                last = date(year, month, calendar.monthrange(year, month)[1])
                following = (last + timedelta(days=1)).isoformat()
                with self.subTest(last=last):
                    self.assertEqual(
                        classify_fixed_days(last.isoformat(), following, 1), EXACT
                    )
                    with self.assertRaises(ValueError):
                        classify(f"{last.isoformat()[:8]}{last.day + 1}", "9999-12-31")

    def test_lines(self):
        self.assertEqual(classify_lines("2026-03-15\r\n 2026-04-15 \r\n\r\n"), EXACT)
        for text in ("", "2026-03-15\n", "2026-03-15 2026-04-15",
                     "2026-03-15\n2026-04-15\n2026-05-15"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                classify_lines(text)


class Variants(unittest.TestCase):
    def test_any_order(self):
        self.assertEqual(classify_any_order("2026-04-15", "2026-03-15"), EXACT)
        self.assertEqual(classify_any_order("2026-04-14", "2026-03-15"), WITHIN)
        self.assertEqual(classify_any_order("2026-02-28", "2026-01-31"), WITHIN)

    def test_month_end(self):
        cases = [
            ("2026-01-31", "2026-02-27", WITHIN),
            ("2026-01-31", "2026-02-28", EXACT),
            ("2026-01-29", "2026-02-28", EXACT),
            ("2026-01-31", "2026-03-01", OVER),
            ("2024-01-31", "2024-02-28", WITHIN),
            ("2024-01-31", "2024-02-29", EXACT),
            ("2026-02-28", "2026-03-28", EXACT),
            ("2026-02-28", "2026-03-31", OVER),
            ("2025-12-31", "2026-01-31", EXACT),
            ("2026-08-31", "2026-09-30", EXACT),
            ("9999-12-31", "9999-12-31", WITHIN),
        ]
        for date1, date2, want in cases:
            with self.subTest(date1=date1, date2=date2):
                self.assertEqual(classify_month_end(date1, date2), want)

    def test_month_end_random(self):
        rng = random.Random(290)
        for _ in range(4000):
            date1, date2 = random_pair(rng, 75)
            # Find the partner by stepping days: stop at the same day number
            # in the next month, or at that month's last day.
            start = date.fromisoformat(date1)
            partner = start + timedelta(days=1)
            while partner.month == start.month:
                partner += timedelta(days=1)
            while (partner.day < start.day
                   and (partner + timedelta(days=1)).month == partner.month):
                partner += timedelta(days=1)
            end = date.fromisoformat(date2)
            want = name((end > partner) - (end < partner))
            self.assertEqual(classify_month_end(date1, date2), want, (date1, date2))
            # The two rules may differ only on a month's last day.
            if classify(date1, date2) != want:
                self.assertEqual((want, classify(date1, date2)), (EXACT, WITHIN))
                self.assertGreater(start.day, end.day)

    def test_fixed_days(self):
        self.assertEqual(classify_fixed_days("2026-01-31", "2026-03-01"), WITHIN)
        self.assertEqual(classify_fixed_days("2026-01-31", "2026-03-02"), EXACT)
        self.assertEqual(classify_fixed_days("2026-01-31", "2026-03-03"), OVER)
        self.assertEqual(classify_fixed_days("2024-01-31", "2024-03-01"), EXACT)
        self.assertEqual(classify_fixed_days("2026-03-15", "2026-04-15"), OVER)
        self.assertEqual(classify_fixed_days("2026-03-15", "2026-04-15", 31), EXACT)
        for bad in (0, -1, 30.0, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                classify_fixed_days("2026-03-15", "2026-04-15", bad)

    def test_compare_to_months(self):
        self.assertEqual(compare_to_months("2025-11-30", "2026-02-28", 3), -1)
        self.assertEqual(compare_to_months("2025-11-30", "2026-03-01", 3), 1)
        self.assertEqual(compare_to_months("2024-02-29", "2028-02-29", 48), 0)
        for bad in (0, -1, 1.0, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare_to_months("2026-01-01", "2026-02-01", bad)
        rng = random.Random(2900)
        for _ in range(1500):
            date1, date2 = random_pair(rng, 500)
            months = rng.randint(1, 15)
            self.assertEqual(
                compare_to_months(date1, date2, months), walk(date1, date2, months)
            )


class Adversarial(unittest.TestCase):
    def test_every_pair_around_a_leap_february(self):
        # Rebuild the rule table from (year, month) counts alone.
        days = [date(2023, 11, 28) + timedelta(days=k) for k in range(130)]
        months = [(2023, 11), (2023, 12), (2024, 1), (2024, 2), (2024, 3), (2024, 4)]
        for i, first in enumerate(days):
            for second in days[i:]:
                gap = months.index((second.year, second.month)) - months.index(
                    (first.year, first.month)
                )
                if gap == 0 or (gap == 1 and second.day < first.day):
                    want = WITHIN
                elif gap == 1 and second.day == first.day:
                    want = EXACT
                else:
                    want = OVER
                pair = (first.isoformat(), second.isoformat())
                self.assertEqual(classify(*pair), want, pair)
                self.assertEqual(classify_with_library(*pair), want, pair)

    def test_month_end_in_century_years(self):
        self.assertEqual(classify_month_end("1900-01-31", "1900-02-28"), EXACT)
        self.assertEqual(classify_month_end("2000-01-31", "2000-02-28"), WITHIN)
        self.assertEqual(classify_month_end("2000-01-31", "2000-02-29"), EXACT)

    def test_other_digits_and_dashes(self):
        # Full-width digits, a Devanagari digit, a minus sign and an en dash.
        for bad in ("\uff12\uff10\uff12\uff16-01-05", "2026-0\u0967-05",
                    "2026\u221201\u221205", "2026\u201301\u201305"):
            for function in (classify, classify_with_library):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function(bad, "2026-12-31")


if __name__ == "__main__":
    unittest.main()
