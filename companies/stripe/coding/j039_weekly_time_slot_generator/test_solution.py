import copy
import random
import unittest
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from solution import (
    count_slots,
    generate_custom_slots,
    generate_free_slots,
    generate_overnight_slots,
    generate_slots,
    generate_slots_for_dates,
    generate_zoned_slots,
)

HALF = timedelta(minutes=30)
NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
UTC = timezone.utc


def at(day, clock="00:00", month=1, year=2027):
    """Datetime in January 2027 by default. 4 January 2027 is a Monday."""
    hour, minute = clock.split(":")
    return datetime(year, month, day, int(hour), int(minute))


def slot(day, clock, minutes=30):
    begin = at(day, clock)
    return (begin, begin + timedelta(minutes=minutes))


def utc(month, day, clock, year=2027):
    return at(day, clock, month, year).replace(tzinfo=UTC)


def text(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def brute(start, end, hours, length=30, step=30, align="window", overnight=False):
    """Try every minute of the range as a slot start."""
    result = []
    moment = start.replace(second=0, microsecond=0)
    while moment <= end:
        finish = moment + timedelta(minutes=length)
        if start <= moment and finish <= end:
            for back in (1, 0) if overnight else (0,):
                midnight = datetime(moment.year, moment.month, moment.day) - timedelta(days=back)
                for a, b in hours.get(NAMES[midnight.weekday()], []):
                    a = int(a[:2]) * 60 + int(a[3:])
                    b = int(b[:2]) * 60 + int(b[3:])
                    if overnight and b < a:
                        b += 1440
                    now = int((moment - midnight).total_seconds()) // 60
                    origin = a if align == "window" else 0
                    if a <= now and now + length <= b and (now - origin) % step == 0:
                        result.append((moment, finish))
        moment += timedelta(minutes=1)
    return result


def random_hours(rng):
    hours = {}
    for name in NAMES:
        if rng.random() < 0.3:
            continue
        cuts = sorted(rng.sample(range(0, 1441), 2 * rng.randint(0, 3)))
        windows = [(text(a), text(b)) for a, b in zip(cuts[::2], cuts[1::2])]
        rng.shuffle(windows)
        hours[name] = windows
    return hours


def random_range(rng, max_days=9):
    start = at(1) + timedelta(minutes=rng.randrange(14 * 1440), seconds=rng.choice([0, 0, 1, 59]))
    return start, start + timedelta(minutes=rng.randrange(max_days * 1440))


class BaseTests(unittest.TestCase):
    def test_example_1_both_days_cut(self):
        hours = {"monday": [("09:00", "11:00")], "tuesday": [("14:00", "15:00")]}
        self.assertEqual(
            generate_slots(at(4, "09:10"), at(5, "14:45"), hours),
            [slot(4, "09:30"), slot(4, "10:00"), slot(4, "10:30"), slot(5, "14:00")],
        )

    def test_example_2_exact_limits(self):
        hours = {"monday": [("09:00", "17:00")]}
        self.assertEqual(
            generate_slots(at(4, "10:00"), at(4, "11:00"), hours),
            [slot(4, "10:00"), slot(4, "10:30")],
        )

    def test_example_3_leftover_dropped(self):
        self.assertEqual(
            generate_slots(at(4), at(5), {"monday": [("09:15", "10:20")]}),
            [slot(4, "09:15"), slot(4, "09:45")],
        )

    def test_example_4_repeats_and_sorts(self):
        hours = {"monday": [("12:00", "12:30"), ("09:00", "09:30")]}
        self.assertEqual(
            generate_slots(at(4), at(12), hours),
            [slot(4, "09:00"), slot(4, "12:00"), slot(11, "09:00"), slot(11, "12:00")],
        )

    def test_example_5_nothing_fits(self):
        hours = {"monday": [("09:00", "17:00")]}
        self.assertEqual(generate_slots(at(4, "10:05"), at(4, "10:55"), hours), [])

    def test_one_second_matters(self):
        hours = {"monday": [("10:00", "11:00")]}
        second = timedelta(seconds=1)
        self.assertEqual(
            generate_slots(at(4, "10:00") + second, at(4, "11:00"), hours), [slot(4, "10:30")]
        )
        self.assertEqual(
            generate_slots(at(4, "10:00"), at(4, "11:00") - second, hours), [slot(4, "10:00")]
        )

    def test_one_microsecond_and_range_outside_the_window(self):
        hours = {"monday": [("10:00", "11:00")]}
        tiny = timedelta(microseconds=1)
        for start, end, expected in [
            (at(4, "10:00") + tiny, at(4, "11:00") - tiny, []),
            (at(4, "10:00") - tiny, at(4, "10:30"), [slot(4, "10:00")]),
            (at(4, "11:00"), at(4, "23:00"), []),
            (at(4, "08:00"), at(4, "10:00"), []),
        ]:
            with self.subTest(start=start, end=end):
                self.assertEqual(generate_slots(start, end, hours), expected)
                self.assertEqual(count_slots(start, end, hours), len(expected))

    def test_end_at_midnight_leaves_out_that_day(self):
        hours = {"monday": [("00:00", "01:00")], "tuesday": [("00:00", "01:00")]}
        self.assertEqual(
            generate_slots(at(4), at(5), hours), [slot(4, "00:00"), slot(4, "00:30")]
        )

    def test_whole_day_window(self):
        found = generate_slots(at(4), at(5), {"monday": [("00:00", "24:00")]})
        self.assertEqual(len(found), 48)
        self.assertEqual(found[-1], (at(4, "23:30"), at(5)))

    def test_touching_windows_keep_their_own_slots(self):
        hours = {"monday": [("09:00", "09:45"), ("09:45", "10:30")]}
        self.assertEqual(generate_slots(at(4), at(5), hours), [slot(4, "09:00"), slot(4, "09:45")])

    def test_no_slot_crosses_midnight(self):
        hours = {"monday": [("23:15", "24:00")], "tuesday": [("00:00", "00:45")]}
        self.assertEqual(generate_slots(at(4), at(6), hours), [slot(4, "23:15"), slot(5, "00:00")])

    def test_closed_empty_and_short(self):
        self.assertEqual(generate_slots(at(4), at(20), {}), [])
        self.assertEqual(generate_slots(at(4), at(20), {"monday": []}), [])
        self.assertEqual(generate_slots(at(4), at(5), {"monday": [("09:00", "09:29")]}), [])
        hours = {"monday": [("09:00", "17:00")]}
        self.assertEqual(generate_slots(at(4, "10:00"), at(4, "10:00"), hours), [])

    def test_leap_day(self):
        # 29 February 2028 is a Tuesday.
        found = generate_slots(
            datetime(2028, 2, 28), datetime(2028, 3, 1), {"tuesday": [("09:00", "09:30")]}
        )
        self.assertEqual(found, [(datetime(2028, 2, 29, 9), datetime(2028, 2, 29, 9, 30))])

    def test_bad_hours(self):
        bad = [
            {"Monday": [("09:00", "10:00")]},
            {"mon": []},
            {0: [("09:00", "10:00")]},
            {-1: [("09:00", "10:00")]},
            {"monday": [("9:00", "10:00")]},
            {"monday": [("09:60", "11:00")]},
            {"monday": [("09:00", "24:01")]},
            {"monday": [("09:00", "25:00")]},
            {"monday": [("24:00", "24:00")]},
            {"monday": [("-1:00", "10:00")]},
            {"monday": [("09-00", "10:00")]},
            {"monday": [("\u0660\u0669:00", "10:00")]},
            {"monday": [(900, 1000)]},
            {"monday": [("10:00", "09:00")]},
            {"monday": [("10:00", "10:00")]},
            {"monday": [("09:00", "11:00"), ("10:59", "12:00")]},
            {"sunday": [("09:00", "11:00"), ("09:00", "11:00")]},
        ]
        for hours in bad:
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                generate_slots(at(5), at(5, "01:00"), hours)

    def test_bad_range(self):
        aware = utc(1, 4, "00:00")
        for start, end in [
            (at(5), at(4)), (aware, aware), (at(4), aware), (date(2027, 1, 4), at(5)),
            (at(4), "2027-01-05"),
        ]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                generate_slots(start, end, {})

    def test_input_unchanged(self):
        hours = {"monday": [("12:00", "13:00"), ("09:00", "10:00")]}
        before = copy.deepcopy(hours)
        generate_slots(at(4), at(5), hours)
        self.assertEqual(hours, before)

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        nonempty = 0
        for _ in range(80):
            hours = random_hours(rng)
            start, end = random_range(rng)
            expected = brute(start, end, hours)
            nonempty += bool(expected)
            self.assertEqual(generate_slots(start, end, hours), expected)
            self.assertEqual(count_slots(start, end, hours), len(expected))
        self.assertGreater(nonempty, 40)


class DateTests(unittest.TestCase):
    def test_both_days_in_full(self):
        hours = {"monday": [("09:00", "09:30")], "tuesday": [("23:30", "24:00")]}
        self.assertEqual(
            generate_slots_for_dates(date(2027, 1, 4), date(2027, 1, 5), hours),
            [slot(4, "09:00"), slot(5, "23:30")],
        )
        self.assertEqual(
            generate_slots_for_dates(date(2027, 1, 4), date(2027, 1, 4), hours), [slot(4, "09:00")]
        )

    def test_bad_dates(self):
        for first, last in [(date(2027, 1, 5), date(2027, 1, 4)), (at(4), at(5))]:
            with self.assertRaises(ValueError):
                generate_slots_for_dates(first, last, {})


class CustomTests(unittest.TestCase):
    def test_clock_alignment(self):
        hours = {"monday": [("09:10", "10:40")]}
        self.assertEqual(
            generate_custom_slots(at(4), at(5), hours, 30, 30, "clock"),
            [slot(4, "09:30"), slot(4, "10:00")],
        )
        self.assertEqual(
            generate_custom_slots(at(4), at(5), hours, 30, 30, "window"),
            [slot(4, "09:10"), slot(4, "09:40"), slot(4, "10:10")],
        )

    def test_overlapping_slots(self):
        self.assertEqual(
            generate_custom_slots(at(4), at(5), {"monday": [("09:00", "10:30")]}, 60, 15),
            [slot(4, "09:00", 60), slot(4, "09:15", 60), slot(4, "09:30", 60)],
        )

    def test_bad_arguments(self):
        for args in [(0, 30, "window"), (30, 0, "window"), (-30, 30, "window"),
                     (30, 30, "hour"), (True, 30, "window"), (30, 1.5, "window")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                generate_custom_slots(at(4), at(5), {}, *args)

    def test_random_against_brute_force(self):
        rng = random.Random(390)
        for _ in range(60):
            hours = random_hours(rng)
            start, end = random_range(rng, 4)
            length, step = rng.randint(1, 90), rng.randint(5, 90)
            align = rng.choice(["window", "clock"])
            self.assertEqual(
                generate_custom_slots(start, end, hours, length, step, align),
                brute(start, end, hours, length, step, align),
            )


class FreeTests(unittest.TestCase):
    HOURS = {"monday": [("09:00", "11:00")]}

    def test_touching_is_free_and_overlap_is_not(self):
        busy = [(at(4, "09:30"), at(4, "10:00"))]
        self.assertEqual(
            generate_free_slots(at(4), at(5), self.HOURS, busy),
            [slot(4, "09:00"), slot(4, "10:00"), slot(4, "10:30")],
        )
        busy = [(at(4, "09:29"), at(4, "10:01"))]
        self.assertEqual(generate_free_slots(at(4), at(5), self.HOURS, busy), [slot(4, "10:30")])

    def test_long_period_hides_a_short_one(self):
        busy = [(at(4, "09:10"), at(4, "09:20")), (at(3), at(4, "10:30"))]
        self.assertEqual(generate_free_slots(at(4), at(5), self.HOURS, busy), [slot(4, "10:30")])

    def test_holiday_and_zero_length(self):
        self.assertEqual(
            generate_free_slots(at(4), at(12), self.HOURS, [(at(4), at(5))]),
            generate_slots(at(11), at(12), self.HOURS),
        )
        point = at(4, "09:15")
        self.assertEqual(len(generate_free_slots(at(4), at(5), self.HOURS, [(point, point)])), 4)

    def test_bad_period(self):
        with self.assertRaises(ValueError):
            generate_free_slots(at(4), at(5), self.HOURS, [(at(5), at(4))])

    def test_random_against_brute_force(self):
        rng = random.Random(391)
        for _ in range(60):
            hours = random_hours(rng)
            start, end = random_range(rng, 4)
            busy = []
            for _ in range(rng.randint(0, 12)):
                begin = start + timedelta(minutes=rng.randrange(-600, 5000))
                busy.append((begin, begin + timedelta(minutes=rng.randrange(0, 500))))
            expected = [
                (s, e) for s, e in brute(start, end, hours)
                if not any(a < b and a < e and s < b for a, b in busy)
            ]
            self.assertEqual(generate_free_slots(start, end, hours, busy), expected)


class OvernightTests(unittest.TestCase):
    HOURS = {"monday": [("23:15", "00:50")]}

    def test_slot_may_cross_midnight(self):
        self.assertEqual(
            generate_overnight_slots(at(4), at(6), self.HOURS),
            [slot(4, "23:15"), slot(4, "23:45"), slot(5, "00:15")],
        )

    def test_window_from_the_evening_before(self):
        self.assertEqual(generate_overnight_slots(at(5), at(6), self.HOURS), [slot(5, "00:15")])

    def test_close_at_midnight(self):
        hours = {"sunday": [("23:00", "00:00")], "monday": [("00:00", "00:30")]}
        self.assertEqual(
            generate_overnight_slots(at(3), at(5), hours),
            [slot(3, "23:00"), slot(3, "23:30"), slot(4, "00:00")],
        )

    def test_overlap_with_next_day(self):
        for hours in [
            {"sunday": [("22:00", "02:00")], "monday": [("01:59", "03:00")]},
            {"tuesday": [("22:00", "02:00")], "wednesday": [("01:59", "03:00")]},
            {"tuesday": [("22:00", "22:00")]},
        ]:
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                generate_overnight_slots(at(4), at(5), hours)

    def test_random_against_brute_force(self):
        rng = random.Random(392)
        for _ in range(50):
            hours = {}
            for name in NAMES:
                if rng.random() < 0.7:
                    # Night windows open after 12:00 and close before 12:00.
                    hours[name] = [(text(rng.randrange(720, 1440)), text(rng.randrange(0, 720)))]
            start, end = random_range(rng, 5)
            self.assertEqual(
                generate_overnight_slots(start, end, hours),
                brute(start, end, hours, overnight=True),
            )


class ZonedTests(unittest.TestCase):
    NEW_YORK = "America/New_York"

    def starts(self, start, end, hours, zone):
        found = generate_zoned_slots(start, end, hours, zone)
        for begin, finish in found:
            self.assertEqual(finish - begin, HALF)
            self.assertEqual(begin.utcoffset(), timedelta(0))
        return [begin for begin, _ in found]

    def test_plain_winter_day(self):
        hours = {"monday": [("09:00", "10:00")]}
        self.assertEqual(
            self.starts(utc(1, 4, "14:00"), utc(1, 4, "15:00"), hours, self.NEW_YORK),
            [utc(1, 4, "14:00"), utc(1, 4, "14:30")],
        )

    def test_local_day_differs_from_utc_day(self):
        # Monday 20:00 in New York is already Tuesday in UTC.
        hours = {"monday": [("20:00", "21:00")]}
        self.assertEqual(
            self.starts(utc(1, 5, "00:00"), utc(1, 5, "02:00"), hours, self.NEW_YORK),
            [utc(1, 5, "01:00"), utc(1, 5, "01:30")],
        )

    def test_clocks_go_forward(self):
        # On 14 March 2027 the hour from 02:00 to 03:00 does not happen.
        start, end = utc(3, 14, "05:00"), utc(3, 15, "04:00")
        self.assertEqual(
            self.starts(start, end, {"sunday": [("01:00", "04:00")]}, self.NEW_YORK),
            [utc(3, 14, t) for t in ("06:00", "06:30", "07:00", "07:30")],
        )
        self.assertEqual(
            self.starts(start, end, {"sunday": [("02:00", "03:00")]}, self.NEW_YORK), []
        )
        self.assertEqual(
            self.starts(start, end, {"sunday": [("02:15", "03:30")]}, self.NEW_YORK),
            [utc(3, 14, "07:00")],
        )

    def test_clocks_go_back(self):
        # On 7 November 2027 the hour from 01:00 to 02:00 happens twice.
        start, end = utc(11, 7, "04:00"), utc(11, 8, "05:00")
        self.assertEqual(
            self.starts(start, end, {"sunday": [("01:00", "02:00")]}, self.NEW_YORK),
            [utc(11, 7, t) for t in ("05:00", "05:30", "06:00", "06:30")],
        )
        self.assertEqual(
            self.starts(start, end, {"sunday": [("00:30", "01:30")]}, self.NEW_YORK),
            [utc(11, 7, t) for t in ("04:30", "05:00")],
        )

    def test_range_inside_the_repeated_hour(self):
        # 01:45 comes first and 01:15 comes 30 minutes later, after the clocks go back.
        zone = ZoneInfo(self.NEW_YORK)
        start = datetime(2027, 11, 7, 1, 45, tzinfo=zone, fold=0)
        end = datetime(2027, 11, 7, 1, 15, tzinfo=zone, fold=1)
        hours = {"sunday": [("00:15", "03:00")]}
        self.assertEqual(self.starts(start, end, hours, self.NEW_YORK), [utc(11, 7, "05:45")])
        with self.assertRaises(ValueError):
            generate_zoned_slots(end, start, hours, self.NEW_YORK)

    def test_skipped_day(self):
        # Samoa had no 30 December 2011, which would have been a Friday.
        found = self.starts(
            utc(12, 29, "00:00", 2011), utc(12, 31, "12:00", 2011),
            {"friday": [("09:00", "17:00")]}, "Pacific/Apia",
        )
        self.assertEqual(found, [])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            generate_zoned_slots(at(4), at(5), {}, self.NEW_YORK)
        with self.assertRaises(ValueError):
            generate_zoned_slots(utc(1, 5, "00:00"), utc(1, 4, "00:00"), {}, self.NEW_YORK)
        with self.assertRaises(ValueError):
            generate_zoned_slots(utc(1, 4, "00:00"), utc(1, 5, "00:00"), {}, "Mars/Base")

    def test_utc_matches_base(self):
        rng = random.Random(393)
        for _ in range(30):
            hours = random_hours(rng)
            start, end = random_range(rng, 5)
            expected = [
                (a.replace(tzinfo=UTC), b.replace(tzinfo=UTC)) for a, b in brute(start, end, hours)
            ]
            self.assertEqual(
                generate_zoned_slots(start.replace(tzinfo=UTC), end.replace(tzinfo=UTC), hours, "UTC"),
                expected,
            )


class CountTests(unittest.TestCase):
    def test_small(self):
        hours = {"monday": [("09:00", "17:00")]}
        self.assertEqual(count_slots(at(4, "10:05"), at(4, "10:55"), hours), 0)
        self.assertEqual(count_slots(at(4), at(12), hours), 32)

    def test_random_ranges_of_many_weeks(self):
        rng = random.Random(394)
        for _ in range(200):
            hours = random_hours(rng)
            start, end = random_range(rng, 60)
            self.assertEqual(count_slots(start, end, hours), len(generate_slots(start, end, hours)))

    def test_very_long_range(self):
        # 400 Gregorian years hold exactly 20871 weeks. The first Monday loses its 09:00 slot.
        hours = {"monday": [("09:00", "10:00")], "sunday": [("23:15", "24:00")]}
        begin = datetime(2000, 1, 3, 9, 10)
        self.assertEqual(count_slots(begin, begin.replace(year=2400), hours), 3 * 20871 - 1)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            count_slots(at(5), at(4), {})


if __name__ == "__main__":
    unittest.main()
