"""Tests for d026. Run with: practicebank test d026 --target solution"""

import random
import unittest
from typing import List, Tuple

from solution import (
    codes_every,
    count_five_minute_codes,
    encode_day_time,
    five_minute_codes,
    five_minute_codes_without_wrap,
    is_code_in_range,
)

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
Moment = Tuple[int, int, int]  # day 1 to 7, hour 0 to 23, minute 0 to 59

BAD_TEXTS = [
    "",
    "Mon",
    "10:00 AM",
    "Mon 10:00",
    "Mon 0:30 AM",
    "Mon 00:30 AM",
    "Mon 13:00 PM",
    "Mon 10:60 AM",
    "Mon 10:5 AM",
    "Mon 100:00 AM",
    "Mon -1:00 AM",
    "Mon 10:00 XM",
    "Mon 10:00 am",
    "mon 10:00 AM",
    "Abc 10:00 AM",
    "Monday 10:00 AM",
    "Mon  10:00 AM",
    " Mon 10:00 AM",
    "Mon 10:00 AM ",
    "Mon 10:00 AM\n",
    "Mon 10:00AM",
    "Mon \u0661\u0660:00 AM",  # Arabic-Indic digits
    "Mon 1\u00b2:00 AM",  # superscript two
    "Mon \uff11\uff10:00 AM",  # full-width digits
    "Mon 10:\u0660\u0660 AM",  # digits of another script in the minute
    "Mon\u00a010:00 AM",  # no-break space
    "\uff2don 10:00 AM",  # full-width letter
]


def write_text(moment: Moment) -> str:
    """Write a moment in the input form."""
    day, hour, minute = moment
    half = "AM" if hour < 12 else "PM"
    hour_12 = 12 if hour in (0, 12) else (hour if hour < 12 else hour - 12)
    return f"{DAY_NAMES[day - 1]} {hour_12}:{minute:02d} {half}"


def write_code(moment: Moment) -> int:
    """Write a moment as an integer by joining its digits as text."""
    day, hour, minute = moment
    return int(f"{day}{hour:02d}{minute:02d}")


def next_minute(moment: Moment) -> Moment:
    """Advance a clock by one minute with explicit carries."""
    day, hour, minute = moment
    minute += 1
    if minute == 60:
        minute, hour = 0, hour + 1
    if hour == 24:
        hour, day = 0, day + 1
    if day == 8:
        day = 1
    return day, hour, minute


def walk(start: Moment, end: Moment) -> List[Moment]:
    """List every minute from start to end, both included."""
    moments = [start]
    while moments[-1] != end:
        moments.append(next_minute(moments[-1]))
    return moments


def random_moment(rng: random.Random) -> Moment:
    return rng.randint(1, 7), rng.randint(0, 23), rng.randint(0, 59)


class EncodeTests(unittest.TestCase):
    def test_examples(self) -> None:
        self.assertEqual(encode_day_time("Mon 10:00 AM"), 11000)
        self.assertEqual(encode_day_time("Tue 11:00 PM"), 22300)
        self.assertEqual(encode_day_time("Mon 12:00 AM"), 10000)
        self.assertEqual(encode_day_time("Mon 12:00 PM"), 11200)
        self.assertEqual(encode_day_time("Sun 11:59 PM"), 72359)
        self.assertEqual(encode_day_time("Mon 10:05 AM"), 11005)
        self.assertEqual(encode_day_time("Mon 12:30 PM"), 11230)
        self.assertEqual(encode_day_time("Mon 1:00 PM"), 11300)

    def test_minutes_after_midnight_and_noon(self) -> None:
        self.assertEqual(encode_day_time("Wed 12:59 AM"), 30059)
        self.assertEqual(encode_day_time("Wed 1:00 AM"), 30100)
        self.assertEqual(encode_day_time("Wed 12:59 PM"), 31259)
        self.assertEqual(encode_day_time("Wed 1:00 PM"), 31300)

    def test_no_rounding_and_leading_zero(self) -> None:
        self.assertEqual(encode_day_time("Mon 10:02 AM"), 11002)
        self.assertEqual(encode_day_time("Fri 09:07 AM"), 50907)
        self.assertEqual(encode_day_time("Fri 9:07 AM"), 50907)

    def test_every_minute_of_the_week(self) -> None:
        for moment in walk((1, 0, 0), (7, 23, 59)):
            self.assertEqual(encode_day_time(write_text(moment)), write_code(moment))

    def test_bad_text(self) -> None:
        for text in BAD_TEXTS:
            with self.subTest(text=text), self.assertRaises(ValueError):
                encode_day_time(text)


class FiveMinuteCodesTests(unittest.TestCase):
    def test_source_range(self) -> None:
        codes = five_minute_codes("Mon 10:00 AM", "Tue 11:00 PM")
        self.assertEqual(len(codes), 445)
        self.assertEqual(codes[:3], [11000, 11005, 11010])
        self.assertEqual(codes[-3:], [22250, 22255, 22300])

    def test_hour_and_day_carry(self) -> None:
        self.assertEqual(
            five_minute_codes("Mon 10:50 AM", "Mon 11:05 AM"),
            [11050, 11055, 11100, 11105],
        )
        self.assertEqual(
            five_minute_codes("Wed 11:55 PM", "Thu 12:05 AM"),
            [32355, 40000, 40005],
        )

    def test_equal_ends(self) -> None:
        self.assertEqual(five_minute_codes("Fri 9:00 AM", "Fri 9:00 AM"), [50900])
        self.assertEqual(five_minute_codes("Fri 9:01 AM", "Fri 9:01 AM"), [])

    def test_ends_that_are_not_marks(self) -> None:
        self.assertEqual(
            five_minute_codes("Mon 10:02 AM", "Mon 10:14 AM"), [11005, 11010]
        )
        self.assertEqual(
            five_minute_codes("Mon 10:01 AM", "Mon 10:05 AM"), [11005]
        )
        self.assertEqual(five_minute_codes("Mon 10:01 AM", "Mon 10:04 AM"), [])

    def test_wrap_past_sunday(self) -> None:
        self.assertEqual(
            five_minute_codes("Sun 11:55 PM", "Mon 12:05 AM"), [72355, 10000, 10005]
        )
        self.assertEqual(five_minute_codes("Sun 11:58 PM", "Mon 12:04 AM"), [10000])
        self.assertEqual(five_minute_codes("Sun 11:58 PM", "Sun 11:59 PM"), [])

    def test_nearly_a_full_week(self) -> None:
        for start, end, first, last in [
            ("Mon 12:00 AM", "Sun 11:55 PM", 10000, 72355),
            ("Mon 10:00 AM", "Mon 9:59 AM", 11000, 10955),
            ("Mon 10:02 AM", "Mon 10:01 AM", 11005, 11000),
        ]:
            with self.subTest(start=start):
                codes = five_minute_codes(start, end)
                self.assertEqual(len(codes), 2016)
                self.assertEqual(len(set(codes)), 2016)
                self.assertEqual((codes[0], codes[-1]), (first, last))

    def test_bad_text_in_either_place(self) -> None:
        for text in BAD_TEXTS:
            for call in (
                five_minute_codes,
                count_five_minute_codes,
                five_minute_codes_without_wrap,
            ):
                with self.subTest(text=text, call=call.__name__):
                    with self.assertRaises(ValueError):
                        call(text, "Mon 10:00 AM")
                    with self.assertRaises(ValueError):
                        call("Mon 10:00 AM", text)


class VariantTests(unittest.TestCase):
    def test_without_wrap(self) -> None:
        for start, end, expected in [
            ("Sun 11:50 PM", "Mon 12:05 AM", [72350, 72355]),
            ("Sun 11:56 PM", "Mon 12:05 AM", []),
            ("Sun 11:55 PM", "Sun 11:50 PM", [72355]),
            ("Mon 12:00 AM", "Mon 12:05 AM", [10000, 10005]),
            ("Fri 9:00 AM", "Fri 9:00 AM", [50900]),
            ("Fri 9:01 AM", "Fri 9:01 AM", []),
        ]:
            with self.subTest(start=start, end=end):
                self.assertEqual(five_minute_codes_without_wrap(start, end), expected)

    def test_without_wrap_when_end_is_one_minute_earlier(self) -> None:
        codes = five_minute_codes_without_wrap("Mon 12:01 AM", "Mon 12:00 AM")
        self.assertEqual((len(codes), codes[0], codes[-1]), (2015, 10005, 72355))

    def test_count(self) -> None:
        for start, end, expected in [
            ("Mon 10:00 AM", "Tue 11:00 PM", 445),
            ("Fri 9:00 AM", "Fri 9:00 AM", 1),
            ("Fri 9:01 AM", "Fri 9:01 AM", 0),
            ("Mon 10:01 AM", "Mon 10:04 AM", 0),
            ("Mon 12:00 AM", "Mon 12:00 AM", 1),
            ("Sun 11:55 PM", "Mon 12:05 AM", 3),
            ("Mon 10:00 AM", "Mon 9:59 AM", 2016),
        ]:
            with self.subTest(start=start, end=end):
                self.assertEqual(count_five_minute_codes(start, end), expected)

    def test_codes_every(self) -> None:
        self.assertEqual(
            codes_every("Mon 10:02 AM", "Mon 10:15 AM", 5), [11002, 11007, 11012]
        )
        self.assertEqual(
            codes_every("Mon 10:02 AM", "Mon 10:12 AM", 5), [11002, 11007, 11012]
        )
        self.assertEqual(
            codes_every("Sun 11:30 PM", "Mon 12:30 AM", 30), [72330, 10000, 10030]
        )
        self.assertEqual(codes_every("Mon 10:02 AM", "Mon 10:02 AM", 5), [11002])
        self.assertEqual(codes_every("Mon 10:00 AM", "Tue 9:00 AM", 99999), [11000])

    def test_codes_every_bad_input(self) -> None:
        for step in (0, -5, 2.5, "5", True, None):
            with self.subTest(step=step), self.assertRaises(ValueError):
                codes_every("Mon 10:00 AM", "Mon 11:00 AM", step)
        with self.assertRaises(ValueError):
            codes_every("Mon 10:60 AM", "Mon 11:00 AM", 5)
        with self.assertRaises(ValueError):
            codes_every("Mon 10:00 AM", "Mon 13:00 AM", 5)

    def test_membership(self) -> None:
        start, end = "Sat 10:00 PM", "Mon 2:00 AM"
        for code in (62200, 70000, 72355, 10000, 10200):
            self.assertIs(is_code_in_range(code, start, end), True)
        for code in (62155, 10205, 30000, 62201, 10001):
            self.assertIs(is_code_in_range(code, start, end), False)

    def test_membership_equal_ends(self) -> None:
        self.assertTrue(is_code_in_range(50900, "Fri 9:00 AM", "Fri 9:00 AM"))
        self.assertFalse(is_code_in_range(50905, "Fri 9:00 AM", "Fri 9:00 AM"))
        self.assertFalse(is_code_in_range(50901, "Fri 9:01 AM", "Fri 9:01 AM"))

    def test_membership_bad_input(self) -> None:
        for code in (0, 5, 1000, 80000, 11060, 12400, -11000, 111000, 11000.0,
                     "11000", True, None):
            with self.subTest(code=code), self.assertRaises(ValueError):
                is_code_in_range(code, "Mon 12:00 AM", "Sun 11:59 PM")
        with self.assertRaises(ValueError):
            is_code_in_range(11000, "Mon", "Sun 11:59 PM")
        with self.assertRaises(ValueError):
            is_code_in_range(11000, "Mon 12:00 AM", "Sun")


class AdversarialTests(unittest.TestCase):
    def test_input_that_is_not_text(self) -> None:
        for bad in (None, 11000, b"Mon 10:00 AM", ["Mon 10:00 AM"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    encode_day_time(bad)
                with self.assertRaises(ValueError):
                    five_minute_codes("Mon 10:00 AM", bad)

    def test_noon_boundary_and_a_step_longer_than_any_week(self) -> None:
        self.assertEqual(
            five_minute_codes("Mon 11:55 AM", "Mon 12:05 PM"), [11155, 11200, 11205]
        )
        self.assertEqual(
            codes_every("Sun 12:00 PM", "Mon 12:00 PM", 10**30), [71200]
        )


class SundayMidnightTests(unittest.TestCase):
    def test_all_short_ranges_around_the_end_of_the_week(self) -> None:
        moments = walk((7, 23, 48), (1, 0, 12))
        for i, start in enumerate(moments):
            for j in range(i, len(moments)):
                a, b = write_text(start), write_text(moments[j])
                inside = moments[i : j + 1]
                marks = [write_code(m) for m in inside if m[2] % 5 == 0]
                with self.subTest(start=a, end=b):
                    self.assertEqual(five_minute_codes(a, b), marks)
                    self.assertEqual(count_five_minute_codes(a, b), len(marks))
                    for m in moments:
                        code = write_code(m)
                        self.assertIs(is_code_in_range(code, a, b), code in marks)

    def test_one_minute_short_of_a_full_week(self) -> None:
        # The step lands on the end, 10079 minutes after the start.
        self.assertEqual(
            codes_every("Wed 12:00 PM", "Wed 11:59 AM", 10079), [31200, 31159]
        )
        self.assertEqual(codes_every("Wed 12:00 PM", "Wed 11:59 AM", 10080), [31200])


class RandomTests(unittest.TestCase):
    def test_against_a_minute_by_minute_walk(self) -> None:
        rng = random.Random(26)
        for trial in range(300):
            start = random_moment(rng)
            if trial % 2:  # half of the trials use a short range
                end = start
                for _ in range(rng.randint(0, 20)):
                    end = next_minute(end)
            else:
                end = random_moment(rng)
            moments = walk(start, end)
            marks = [write_code(m) for m in moments if m[2] % 5 == 0]
            a, b = write_text(start), write_text(end)
            step = rng.randint(1, 200)
            with self.subTest(start=a, end=b, step=step):
                self.assertEqual(five_minute_codes(a, b), marks)
                self.assertEqual(count_five_minute_codes(a, b), len(marks))
                self.assertEqual(
                    codes_every(a, b, step), [write_code(m) for m in moments[::step]]
                )
                kept = moments
                if (end[0], end[1], end[2]) < start:  # end is earlier in the week
                    kept = walk(start, (7, 23, 59))
                self.assertEqual(
                    five_minute_codes_without_wrap(a, b),
                    [write_code(m) for m in kept if m[2] % 5 == 0],
                )
                inside = set(marks)
                probes = [random_moment(rng) for _ in range(20)]
                probes += [(d, h, m - m % 5) for d, h, m in probes]
                probes += [start, end, next_minute(end)]
                for probe in probes:
                    code = write_code(probe)
                    self.assertIs(is_code_in_range(code, a, b), code in inside)


if __name__ == "__main__":
    unittest.main()
