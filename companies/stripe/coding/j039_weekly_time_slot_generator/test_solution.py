import copy
import random
import unittest
from datetime import date, datetime, timedelta

from solution import (
    count_slots,
    generate_custom_slots,
    generate_free_slots,
    generate_shift_slots,
    generate_slots_for_dates,
    generate_slots_with_exceptions,
    generate_time_slots,
    generate_zoned_slots,
)

MON, TUE, WED, THU, FRI, SAT, SUN = range(7)
MINUTE = timedelta(minutes=1)


def row(day, start, end):
    return {"day_of_week": day, "start_time": start, "end_time": end}


def span(start, end):
    return {"start_time": start, "end_time": end}


def slots(day, *starts, minutes=30):
    """Text pairs on one date for the given start times."""
    result = []
    for clock in starts:
        begin = datetime.fromisoformat(f"{day} {clock}")
        result.append((show(begin), show(begin + timedelta(minutes=minutes))))
    return result


def show(moment):
    return moment.strftime("%Y-%m-%d %H:%M")


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def minutes_of(text):
    return int(text[:2]) * 60 + int(text[3:])


def open_minutes(windows):
    """For each minute of a day, give the first minute and the end of its open stretch.

    Overlapping and touching rows join here without any sorting. Closed minutes give None."""
    is_open = [False] * 1441  # the last entry stays closed and ends a stretch at midnight
    for a, b in windows:
        for minute in range(minutes_of(a), minutes_of(b)):
            is_open[minute] = True
    result, first = [None] * 1440, None
    for minute in range(1441):
        if is_open[minute]:
            first = minute if first is None else first
        elif first is not None:
            result[first:minute] = [(first, minute)] * (minute - first)
            first = None
    return result


def brute(start, end, hours_on, length=30, step=30, align="window"):
    """Try every minute of the range as a slot start. hours_on gives the texts of a date."""
    result = []
    moment, last = datetime.fromisoformat(start), datetime.fromisoformat(end)
    days = {}
    while moment + timedelta(minutes=length) <= last:
        day = moment.date()
        if day not in days:
            days[day] = open_minutes(hours_on(day))
        now = moment.hour * 60 + moment.minute
        stretch = days[day][now]
        if stretch and now + length <= stretch[1]:
            if (now - (stretch[0] if align == "window" else 0)) % step == 0:
                result.append((show(moment), show(moment + timedelta(minutes=length))))
        moment += MINUTE
    return result


def weekly(rows):
    return lambda day: [(r["start_time"], r["end_time"]) for r in rows
                        if r["day_of_week"] == day.weekday()]


def random_rows(rng, most=3):
    """Rows that often overlap or touch, in random order."""
    rows = []
    for day in range(7):
        for _ in range(rng.randint(0, most)):
            a, b = sorted(rng.sample(range(0, 97), 2))
            shift = rng.choice([0, 0, 0, 5]) if b < 96 else 0
            rows.append(row(day, clock(a * 15 + shift), clock(b * 15 + shift)))
    rng.shuffle(rows)
    return rows


def random_range(rng, max_days=9):
    start = datetime(2027, 1, 1) + rng.randrange(14 * 1440) * MINUTE
    return show(start), show(start + rng.randrange(max_days * 1440) * MINUTE)


NINE_TO_FIVE = [row(MON, "09:00", "17:00")]


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        hours = [row(MON, "09:00", "12:00"), row(TUE, "13:00", "14:00"), row(WED, "10:00", "12:00")]
        self.assertEqual(
            generate_time_slots("2026-03-02 10:15", "2026-03-04 11:45", hours),
            [("2026-03-02 10:30", "2026-03-02 11:00"),
             ("2026-03-02 11:00", "2026-03-02 11:30"),
             ("2026-03-02 11:30", "2026-03-02 12:00"),
             ("2026-03-03 13:00", "2026-03-03 13:30"),
             ("2026-03-03 13:30", "2026-03-03 14:00"),
             ("2026-03-04 10:00", "2026-03-04 10:30"),
             ("2026-03-04 10:30", "2026-03-04 11:00"),
             ("2026-03-04 11:00", "2026-03-04 11:30")])

    def test_source_boundary_cases(self):
        hours = [row(MON, "09:00", "10:00")]
        day = "2026-03-02"
        for start, end, starts in [
            ("09:01", "23:00", ["09:30"]),
            ("09:00", "23:00", ["09:00", "09:30"]),
            ("00:00", "09:59", ["09:00"]),
            ("00:00", "10:00", ["09:00", "09:30"]),
            ("09:01", "09:59", []),
        ]:
            with self.subTest(start=start, end=end):
                found = generate_time_slots(f"{day} {start}", f"{day} {end}", hours)
                self.assertEqual(found, slots(day, *starts))
        # Tuesday to Sunday holds no Monday.
        self.assertEqual(generate_time_slots("2026-03-03 00:00", "2026-03-08 23:59", hours), [])

    def test_example_2_merged_rows(self):
        day = "2027-01-04"
        for rows, starts in [
            ([row(MON, "09:45", "10:30"), row(MON, "09:00", "09:45")], ["09:00", "09:30", "10:00"]),
            ([row(MON, "09:00", "10:00"), row(MON, "09:15", "11:00")],
             ["09:00", "09:30", "10:00", "10:30"]),
            ([row(MON, "09:00", "11:00"), row(MON, "09:10", "09:50")],
             ["09:00", "09:30", "10:00", "10:30"]),
            ([row(MON, "09:00", "10:00")] * 2, ["09:00", "09:30"]),
            ([row(MON, "09:00", "09:45"), row(MON, "09:46", "10:30")], ["09:00", "09:46"]),
        ]:
            with self.subTest(rows=rows):
                found = generate_time_slots(f"{day} 00:00", "2027-01-05 00:00", rows)
                self.assertEqual(found, slots(day, *starts))

    def test_lunch_break_cuts_the_range(self):
        hours = [row(MON, "13:00", "17:00"), row(MON, "09:00", "12:00"), row(MON, "10:10", "10:20")]
        for start, end, starts in [("11:31", "13:29", []), ("11:30", "13:30", ["11:30", "13:00"]),
                                   ("12:00", "13:30", ["13:00"]), ("12:05", "12:55", [])]:
            with self.subTest(start=start, end=end):
                args = f"2027-01-04 {start}", f"2027-01-04 {end}", hours
                self.assertEqual(generate_time_slots(*args), slots("2027-01-04", *starts))
                self.assertEqual(count_slots(*args), len(starts))

    def test_touching_row_moves_the_end_but_not_the_grid(self):
        hours = [row(MON, "09:10", "12:00"), row(MON, "12:00", "12:15"), row(MON, "12:16", "12:46")]
        found = generate_time_slots("2027-01-04 11:10", "2027-01-04 23:00", hours)
        self.assertEqual(found, slots("2027-01-04", "11:10", "11:40", "12:16"))

    def test_example_3_leftover_dropped(self):
        self.assertEqual(
            generate_time_slots("2027-01-04 00:00", "2027-01-05 00:00", [row(MON, "09:15", "10:20")]),
            slots("2027-01-04", "09:15", "09:45"))

    def test_example_4_repeats_and_sorts(self):
        hours = [row(MON, "12:00", "12:30"), row(MON, "09:00", "09:30")]
        self.assertEqual(
            generate_time_slots("2027-01-04 00:00", "2027-01-12 00:00", hours),
            slots("2027-01-04", "09:00", "12:00") + slots("2027-01-11", "09:00", "12:00"))

    def test_start_at_or_after_end(self):
        for start, end in [("2027-01-04 10:00",) * 2, ("2027-01-05 00:00", "2027-01-04 00:00"),
                           ("2027-01-04 12:00", "2027-01-04 09:00")]:
            self.assertEqual(generate_time_slots(start, end, NINE_TO_FIVE), [])
            self.assertEqual(count_slots(start, end, NINE_TO_FIVE), 0)

    def test_range_outside_the_window(self):
        for start, end in [("17:00", "23:00"), ("00:00", "09:00"), ("10:05", "10:55")]:
            found = generate_time_slots(f"2027-01-04 {start}", f"2027-01-04 {end}", NINE_TO_FIVE)
            self.assertEqual(found, [])

    def test_end_at_midnight_leaves_out_that_day(self):
        hours = [row(MON, "00:00", "01:00"), row(TUE, "00:00", "01:00")]
        self.assertEqual(generate_time_slots("2027-01-04 00:00", "2027-01-05 00:00", hours),
                         slots("2027-01-04", "00:00", "00:30"))

    def test_whole_day_and_midnight(self):
        found = generate_time_slots("2027-01-04 00:00", "2027-01-05 00:00", [row(MON, "00:00", "24:00")])
        self.assertEqual(len(found), 48)
        self.assertEqual(found[-1], ("2027-01-04 23:30", "2027-01-05 00:00"))
        # Rows merge within one weekday only, so no slot crosses midnight.
        hours = [row(MON, "23:15", "24:00"), row(TUE, "00:00", "00:45")]
        self.assertEqual(generate_time_slots("2027-01-04 00:00", "2027-01-06 00:00", hours),
                         slots("2027-01-04", "23:15") + slots("2027-01-05", "00:00"))

    def test_closed_and_short(self):
        for hours in ([], [row(MON, "09:00", "09:29")]):
            self.assertEqual(generate_time_slots("2027-01-04 00:00", "2027-01-20 00:00", hours), [])

    def test_leap_day_and_early_year(self):
        # 29 February 2028 is a Tuesday, and so is 2 January in the year 900.
        self.assertEqual(
            generate_time_slots("2028-02-28 00:00", "2028-03-01 00:00", [row(TUE, "09:00", "09:30")]),
            slots("2028-02-29", "09:00"))
        weekday = date(900, 1, 2).weekday()
        found = generate_time_slots("0900-01-02 00:00", "0900-01-03 00:00", [row(weekday, "09:00", "09:30")])
        self.assertEqual(found, [("0900-01-02 09:00", "0900-01-02 09:30")])

    def test_bad_rows(self):
        bad = [
            row(7, "09:00", "10:00"), row(-1, "09:00", "10:00"), row("0", "09:00", "10:00"),
            row(True, "09:00", "10:00"), row(1.0, "09:00", "10:00"), row(None, "09:00", "10:00"),
            row(MON, "9:00", "10:00"), row(MON, "09:60", "11:00"), row(MON, "09:00", "24:01"),
            row(MON, "09:00", "25:00"), row(MON, "24:00", "24:00"), row(MON, "-1:00", "10:00"),
            row(MON, "09-00", "10:00"), row(MON, "\u0660\u0669:00", "10:00"), row(MON, 900, 1000),
            row(MON, "10:00", "09:00"), row(MON, "10:00", "10:00"), row(MON, "09:00", "10:00\n"),
        ]
        for item in bad:
            with self.subTest(item=item):
                with self.assertRaises(ValueError):
                    generate_time_slots("2027-01-05 00:00", "2027-01-05 01:00", [item])
                with self.assertRaises(ValueError):  # the rows are checked first
                    generate_time_slots("2027-01-05 00:00", "2027-01-05 00:00", NINE_TO_FIVE + [item])

    def test_bad_range(self):
        good = "2027-01-04 00:00"
        for bad in ("2027-01-04", "2027-01-04T00:00", "2027-1-4 00:00", "2027-02-29 00:00",
                    "2027-13-01 00:00", "2027-01-04 24:00", "2027-01-04 00:60", "2027-01-04 00:00:00",
                    " 2027-01-04 00:00", "", None, datetime(2027, 1, 4), "\u0662027-01-04 00:00"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    generate_time_slots(bad, good, [])
                with self.assertRaises(ValueError):
                    generate_time_slots(good, bad, [])

    def test_input_unchanged(self):
        hours = [row(MON, "12:00", "13:00"), row(MON, "09:00", "12:00")]
        before = copy.deepcopy(hours)
        generate_time_slots("2027-01-04 00:00", "2027-01-05 00:00", hours)
        self.assertEqual(hours, before)

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        nonempty = 0
        for _ in range(80):
            rows = random_rows(rng)
            start, end = random_range(rng)
            expected = brute(start, end, weekly(rows))
            nonempty += bool(expected)
            self.assertEqual(generate_time_slots(start, end, rows), expected)
            self.assertEqual(count_slots(start, end, rows), len(expected))
        self.assertGreater(nonempty, 40)


class ZonedTests(unittest.TestCase):
    NEW_YORK = "America/New_York"

    def starts(self, start, end, hours, zone=NEW_YORK):
        found = generate_zoned_slots(start, end, hours, zone)
        for begin, finish in found:
            gap = datetime.fromisoformat(finish) - datetime.fromisoformat(begin)
            self.assertEqual(gap, timedelta(minutes=30))
        return [begin for begin, _ in found]

    def test_example_5_clocks_go_forward(self):
        # On 14 March 2027 the hour from 02:00 to 03:00 does not happen.
        start, end = "2027-03-14 05:00", "2027-03-15 04:00"
        self.assertEqual(self.starts(start, end, [row(SUN, "01:00", "04:00")]),
                         [f"2027-03-14 {t}" for t in ("06:00", "06:30", "07:00", "07:30")])
        self.assertEqual(self.starts(start, end, [row(SUN, "02:00", "03:00")]), [])
        self.assertEqual(self.starts(start, end, [row(SUN, "02:15", "03:30")]), ["2027-03-14 07:00"])

    def test_clocks_go_back(self):
        # On 7 November 2027 the hour from 01:00 to 02:00 happens twice.
        start, end = "2027-11-07 04:00", "2027-11-08 05:00"
        self.assertEqual(self.starts(start, end, [row(SUN, "01:00", "02:00")]),
                         [f"2027-11-07 {t}" for t in ("05:00", "05:30", "06:00", "06:30")])
        self.assertEqual(self.starts(start, end, [row(SUN, "00:30", "01:30")]),
                         [f"2027-11-07 {t}" for t in ("04:30", "05:00")])

    def test_plain_day_and_local_date(self):
        self.assertEqual(
            self.starts("2027-01-04 14:00", "2027-01-04 15:00", [row(MON, "09:00", "10:00")]),
            ["2027-01-04 14:00", "2027-01-04 14:30"])
        # Monday 20:00 in New York is already Tuesday in UTC.
        self.assertEqual(
            self.starts("2027-01-05 00:00", "2027-01-05 02:00", [row(MON, "20:00", "21:00")]),
            ["2027-01-05 01:00", "2027-01-05 01:30"])

    def test_skipped_day(self):
        # Samoa had no 30 December 2011, which would have been a Friday.
        self.assertEqual(self.starts("2011-12-29 00:00", "2011-12-31 12:00",
                                     [row(FRI, "09:00", "17:00")], "Pacific/Apia"), [])

    def test_bad_zone_and_empty_range(self):
        for zone in ("Mars/Base", "", None):
            with self.subTest(zone=zone), self.assertRaises(ValueError):
                generate_zoned_slots("2027-01-04 00:00", "2027-01-05 00:00", [], zone)
        self.assertEqual(self.starts("2027-01-05 00:00", "2027-01-04 00:00", NINE_TO_FIVE), [])

    def test_utc_matches_base(self):
        rng = random.Random(393)
        for _ in range(30):
            rows = random_rows(rng)
            start, end = random_range(rng, 5)
            self.assertEqual(generate_zoned_slots(start, end, rows, "UTC"),
                             brute(start, end, weekly(rows)))


class ExceptionTests(unittest.TestCase):
    def test_example_6(self):
        hours = [row(day, "09:00", "10:00") for day in range(7)]
        exceptions = {"12-25": [], "2026-12-24": [span("09:00", "09:30")]}
        found = generate_slots_with_exceptions("2026-12-24 00:00", "2026-12-27 00:00", hours, exceptions)
        self.assertEqual(found, slots("2026-12-24", "09:00") + slots("2026-12-26", "09:00", "09:30"))

    def test_full_date_wins_and_rows_merge(self):
        exceptions = {"01-04": [], "2027-01-04": [span("10:15", "10:45"), span("10:00", "10:15")]}
        found = generate_slots_with_exceptions("2027-01-04 00:00", "2028-01-05 00:00", NINE_TO_FIVE, exceptions)
        self.assertEqual(found[0], slots("2027-01-04", "10:00")[0])
        self.assertEqual(found[1], slots("2027-01-11", "09:00")[0])
        # 4 January 2028 is a Tuesday, which has no weekly hours anyway.
        opened = generate_slots_with_exceptions(
            "2028-01-04 00:00", "2028-01-05 00:00", NINE_TO_FIVE, {"01-04": [span("08:00", "08:30")]})
        self.assertEqual(opened, slots("2028-01-04", "08:00"))

    def test_leap_day_key(self):
        found = generate_slots_with_exceptions(
            "2027-02-27 00:00", "2028-03-02 00:00", [], {"02-29": [span("08:00", "08:30")]})
        self.assertEqual(found, slots("2028-02-29", "08:00"))

    def test_bad_keys_and_rows(self):
        for bad in ({"02-30": []}, {"13-01": []}, {"1-4": []}, {"2027-02-29": []}, {5: []}, {"": []},
                    {"01-04": [span("10:00", "10:00")]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                generate_slots_with_exceptions("2027-01-04 00:00", "2027-01-05 00:00", [], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(395)
        for _ in range(40):
            rows = random_rows(rng, 2)
            start, end = random_range(rng, 6)
            special = {}
            for day in rng.sample(range(1, 21), 5):
                windows = [span(r["start_time"], r["end_time"]) for r in random_rows(rng, 1)[:2]]
                special[rng.choice(["01", "2027-01"]) + f"-{day:02d}"] = windows

            def hours_on(day):
                for key in (day.isoformat(), day.isoformat()[5:]):
                    if key in special:
                        return [(s["start_time"], s["end_time"]) for s in special[key]]
                return weekly(rows)(day)

            self.assertEqual(generate_slots_with_exceptions(start, end, rows, special),
                             brute(start, end, hours_on))


class DateTests(unittest.TestCase):
    def test_both_days_in_full(self):
        hours = [row(MON, "09:00", "09:30"), row(TUE, "23:30", "24:00")]
        self.assertEqual(generate_slots_for_dates("2027-01-04", "2027-01-05", hours),
                         slots("2027-01-04", "09:00") + slots("2027-01-05", "23:30"))
        self.assertEqual(generate_slots_for_dates("2027-01-04", "2027-01-04", hours),
                         slots("2027-01-04", "09:00"))
        self.assertEqual(generate_slots_for_dates("2027-01-05", "2027-01-04", hours), [])

    def test_bad_dates(self):
        for bad in ("2027-01-04 00:00", "2027-02-30", date(2027, 1, 4)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                generate_slots_for_dates(bad, "2027-03-05", [])


class CustomTests(unittest.TestCase):
    RANGE = ("2027-01-04 00:00", "2027-01-05 00:00")

    def test_clock_alignment(self):
        hours = [row(MON, "09:10", "10:40")]
        self.assertEqual(generate_custom_slots(*self.RANGE, hours, 30, 30, "clock"),
                         slots("2027-01-04", "09:30", "10:00"))
        self.assertEqual(generate_custom_slots(*self.RANGE, hours, 30, 30, "window"),
                         slots("2027-01-04", "09:10", "09:40", "10:10"))

    def test_overlapping_slots(self):
        self.assertEqual(generate_custom_slots(*self.RANGE, [row(MON, "09:00", "10:30")], 60, 15),
                         slots("2027-01-04", "09:00", "09:15", "09:30", minutes=60))

    def test_bad_arguments(self):
        for args in [(0, 30, "window"), (30, 0, "window"), (-30, 30, "window"),
                     (30, 30, "hour"), (True, 30, "window"), (30, 1.5, "window")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                generate_custom_slots(*self.RANGE, [], *args)

    def test_random_against_brute_force(self):
        rng = random.Random(390)
        for _ in range(60):
            rows = random_rows(rng)
            start, end = random_range(rng, 4)
            length, step = rng.randint(1, 90), rng.randint(5, 90)
            align = rng.choice(["window", "clock"])
            self.assertEqual(generate_custom_slots(start, end, rows, length, step, align),
                             brute(start, end, weekly(rows), length, step, align))


class FreeTests(unittest.TestCase):
    HOURS = [row(MON, "09:00", "11:00")]
    RANGE = ("2027-01-04 00:00", "2027-01-05 00:00")

    def free(self, *busy):
        return [a[11:] for a, _ in generate_free_slots(*self.RANGE, self.HOURS, busy)]

    def test_touching_is_free_and_overlap_is_not(self):
        self.assertEqual(self.free(("2027-01-04 09:30", "2027-01-04 10:00")), ["09:00", "10:00", "10:30"])
        self.assertEqual(self.free(("2027-01-04 09:29", "2027-01-04 10:01")), ["10:30"])

    def test_long_period_hides_a_short_one(self):
        self.assertEqual(self.free(("2027-01-04 09:10", "2027-01-04 09:20"),
                                   ("2027-01-03 00:00", "2027-01-04 10:30")), ["10:30"])

    def test_zero_length_and_bad_period(self):
        self.assertEqual(len(self.free(("2027-01-04 09:15",) * 2)), 4)
        with self.assertRaises(ValueError):
            self.free(("2027-01-05 00:00", "2027-01-04 00:00"))

    def test_random_against_brute_force(self):
        rng = random.Random(391)
        for _ in range(60):
            rows = random_rows(rng)
            start, end = random_range(rng, 4)
            busy = []
            for _ in range(rng.randint(0, 12)):
                begin = datetime.fromisoformat(start) + rng.randrange(-600, 5000) * MINUTE
                busy.append((show(begin), show(begin + rng.randrange(0, 500) * MINUTE)))
            # The fixed text format sorts like time, so plain text comparison is enough.
            expected = [(s, e) for s, e in brute(start, end, weekly(rows))
                        if not any(a < b and a < e and s < b for a, b in busy)]
            self.assertEqual(generate_free_slots(start, end, rows, busy), expected)


class ShiftTests(unittest.TestCase):
    def test_touching_shifts_keep_their_own_slots(self):
        hours = [row(MON, "09:45", "10:30"), row(MON, "09:00", "09:45")]
        self.assertEqual(generate_shift_slots("2027-01-04 00:00", "2027-01-05 00:00", hours),
                         slots("2027-01-04", "09:00", "09:45"))

    def test_night_shift(self):
        hours = [row(MON, "23:15", "00:50")]
        self.assertEqual(generate_shift_slots("2027-01-04 00:00", "2027-01-06 00:00", hours),
                         slots("2027-01-04", "23:15", "23:45") + slots("2027-01-05", "00:15"))
        self.assertEqual(generate_shift_slots("2027-01-05 00:00", "2027-01-06 00:00", hours),
                         slots("2027-01-05", "00:15"))
        self.assertEqual(generate_shift_slots("2027-01-05 00:00", "2027-01-05 00:00", hours), [])

    def test_end_at_midnight(self):
        for end in ("00:00", "24:00"):
            hours = [row(SUN, "23:00", end), row(MON, "00:00", "00:30")]
            self.assertEqual(generate_shift_slots("2027-01-03 00:00", "2027-01-05 00:00", hours),
                             slots("2027-01-03", "23:00", "23:30") + slots("2027-01-04", "00:00"))

    def test_bad_shifts(self):
        for hours in [
            [row(SUN, "22:00", "02:00"), row(MON, "01:59", "03:00")],
            [row(TUE, "22:00", "02:00"), row(WED, "01:59", "03:00")],
            [row(MON, "09:00", "11:00"), row(MON, "10:59", "12:00")],
            [row(TUE, "22:00", "22:00")], [row(TUE, "24:00", "02:00")], [row(7, "09:00", "10:00")],
        ]:
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                generate_shift_slots("2027-01-04 00:00", "2027-01-05 00:00", hours)

    def test_random_against_brute_force(self):
        rng = random.Random(392)
        for _ in range(60):
            rows = []
            for day in range(7):
                if rng.random() < 0.7:  # opens after 12:00 and closes before 12:00 on the next day
                    rows.append(row(day, clock(rng.randrange(720, 1440)), clock(rng.randrange(0, 720))))
            start, end = random_range(rng, 5)
            expected = []
            low, high = datetime.fromisoformat(start), datetime.fromisoformat(end)
            for offset in range(-1, 8):
                day = datetime(low.year, low.month, low.day) + timedelta(days=offset)
                for r in rows:
                    if r["day_of_week"] == day.weekday():
                        begin = day + minutes_of(r["start_time"]) * MINUTE
                        close = day + timedelta(days=1) + minutes_of(r["end_time"]) * MINUTE
                        while begin + 30 * MINUTE <= min(close, high):
                            if begin >= low:
                                expected.append((show(begin), show(begin + 30 * MINUTE)))
                            begin += 30 * MINUTE
            self.assertEqual(generate_shift_slots(start, end, rows), expected)


class CountTests(unittest.TestCase):
    def test_small(self):
        self.assertEqual(count_slots("2027-01-04 10:05", "2027-01-04 10:55", NINE_TO_FIVE), 0)
        self.assertEqual(count_slots("2027-01-04 00:00", "2027-01-12 00:00", NINE_TO_FIVE), 32)

    def test_random_ranges_of_many_weeks(self):
        rng = random.Random(394)
        for _ in range(200):
            rows = random_rows(rng)
            start, end = random_range(rng, 60)
            self.assertEqual(count_slots(start, end, rows), len(generate_time_slots(start, end, rows)))

    def test_very_long_range(self):
        # 400 Gregorian years hold exactly 20871 weeks. The first Monday loses its 09:00 slot.
        hours = [row(MON, "09:00", "10:00"), row(SUN, "23:15", "24:00")]
        self.assertEqual(count_slots("2000-01-03 09:10", "2400-01-03 09:10", hours), 3 * 20871 - 1)


if __name__ == "__main__":
    unittest.main()
