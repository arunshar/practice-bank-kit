import random
import unittest
from datetime import datetime, timedelta, timezone

from solution import (
    active_minutes,
    clean_events,
    courier_settlement,
    dasher_pay,
    dasher_pay_with_waits,
    parse_event,
    pay_all_dashers,
    peak_overlaps,
    settle_from_text,
)

DAY = "2026-11-04 "
PEAK = [(DAY + "17:00:00", DAY + "19:00:00")]
OPEN, DONE, GONE = "ACCEPTED", "FULFILLED", "CANCELED"


def ev(order, clock, status, dasher="d1"):
    """Build one tuple record. The clock may be "17:00" or "17:00:30"."""
    return (order, dasher, DAY + clock, status)


def at(minute):
    """Minutes after midnight as whole seconds, which is one of the accepted time shapes."""
    return minute * 60


class BasicRule(unittest.TestCase):
    def test_one_order(self):
        self.assertEqual(dasher_pay([ev("A", "09:00", OPEN), ev("A", "09:20", DONE)]), 600)

    def test_overlap_pays_each_minute_once_or_per_order(self):
        events = [ev("A", "09:00", OPEN), ev("B", "09:10", OPEN),
                  ev("A", "09:20", DONE), ev("B", "09:30", DONE)]
        self.assertEqual(dasher_pay(events), 900)
        self.assertEqual(dasher_pay(events, per_order=True), 1200)

    def test_three_open_orders_for_one_minute(self):
        events = [ev(o, "09:00", OPEN) for o in "ABC"] + [ev(o, "09:01", DONE) for o in "ABC"]
        self.assertEqual(dasher_pay(events, per_order=True), 90)
        self.assertEqual(dasher_pay(events), 30)

    def test_idle_time_is_unpaid(self):
        events = [ev("A", "09:00", OPEN), ev("A", "09:10", DONE),
                  ev("B", "11:00", OPEN), ev("B", "11:05", DONE)]
        self.assertEqual(dasher_pay(events), 450)

    def test_empty_day(self):
        self.assertEqual(dasher_pay([]), 0)
        self.assertEqual(dasher_pay([], day_end=DAY + "23:00:00"), 0)

    def test_zero_length_order(self):
        self.assertEqual(dasher_pay([ev("A", "09:00", OPEN), ev("A", "09:00", DONE)]), 0)

    def test_touching_orders_in_either_tie_order(self):
        a, b = ev("A", "09:10", DONE), ev("B", "09:10", OPEN)
        for middle in ([a, b], [b, a]):
            events = [ev("A", "09:00", OPEN), *middle, ev("B", "09:15", DONE)]
            for per_order in (False, True):
                self.assertEqual(dasher_pay(events, per_order=per_order), 450)

    def test_midnight_crossing(self):
        events = [("A", "d1", "2026-11-04 23:50:00", OPEN), ("A", "d1", "2026-11-05 00:10:00", DONE)]
        self.assertEqual(dasher_pay(events), 600)


class Rounding(unittest.TestCase):
    def test_half_a_cent_rounds_up(self):
        for clock, cents in (("09:00:01", 1), ("09:00:02", 1), ("09:00:03", 2), ("09:00:30", 15)):
            self.assertEqual(dasher_pay([ev("A", "09:00", OPEN), ev("A", clock, DONE)]), cents)

    def test_just_below_half_a_cent_rounds_down(self):
        events = [("A", "d1", datetime(2026, 11, 4, 9), OPEN),
                  ("A", "d1", datetime(2026, 11, 4, 9, 0, 0, 999_999), DONE)]
        self.assertEqual(dasher_pay(events), 0)

    def test_rounds_once_for_the_whole_day(self):
        # Three separate seconds are worth 1.5 cents together, and 3 cents if each is rounded.
        events = []
        for i, order in enumerate("ABC"):
            events += [ev(order, f"0{i}:00:00", OPEN), ev(order, f"0{i}:00:01", DONE)]
        self.assertEqual(dasher_pay(events), 2)


class Cancellation(unittest.TestCase):
    def setUp(self):
        self.events = [ev("A", "09:00", OPEN), ev("B", "09:05", OPEN),
                       ev("A", "09:10", GONE), ev("B", "09:15", DONE)]

    def test_paid_by_default(self):
        self.assertEqual(dasher_pay(self.events), 450)
        self.assertEqual(dasher_pay(self.events, per_order=True), 600)

    def test_unpaid_when_asked(self):
        self.assertEqual(dasher_pay(self.events, pay_canceled=False), 300)
        self.assertEqual(dasher_pay(self.events, per_order=True, pay_canceled=False), 300)

    def test_only_a_canceled_order(self):
        events = [ev("A", "09:00", OPEN), ev("A", "09:10", GONE)]
        self.assertEqual(dasher_pay(events), 300)
        self.assertEqual(dasher_pay(events, pay_canceled=False), 0)

    def test_unpaid_option_still_checks_the_canceled_order(self):
        with self.assertRaises(ValueError):
            dasher_pay([ev("A", "09:10", GONE)], pay_canceled=False)


class OpenAtDayEnd(unittest.TestCase):
    def test_day_end_closes_the_order(self):
        events = [ev("A", "22:30", OPEN)]
        self.assertEqual(dasher_pay(events, day_end=DAY + "23:00:00"), 900)
        self.assertEqual(dasher_pay(events, day_end=DAY + "22:30:00"), 0)

    def test_day_end_adds_nothing_when_all_orders_are_closed(self):
        events = [ev("A", "09:00", OPEN), ev("A", "09:10", DONE)]
        self.assertEqual(dasher_pay(events, day_end=DAY + "23:00:00"), 300)

    def test_errors(self):
        with self.assertRaises(ValueError):
            dasher_pay([ev("A", "22:30", OPEN)])
        with self.assertRaises(ValueError):
            dasher_pay([ev("A", "22:30", OPEN)], day_end=DAY + "22:00:00")


class PeakPay(unittest.TestCase):
    def one(self, start, end, windows=PEAK, **kw):
        return dasher_pay([ev("A", start, OPEN), ev("A", end, DONE)], peak_windows=windows, **kw)

    def test_split_at_the_edges(self):
        self.assertEqual(self.one("16:50", "17:10"), 300 + 600)
        self.assertEqual(self.one("18:50", "19:10"), 600 + 300)
        self.assertEqual(self.one("16:00", "20:00"), (60 + 240 + 60) * 30)

    def test_touching_the_window_gives_no_peak_pay(self):
        self.assertEqual(self.one("16:50", "17:00"), 300)
        self.assertEqual(self.one("19:00", "19:10"), 300)

    def test_exact_window(self):
        self.assertEqual(self.one("17:00", "19:00"), 7200)

    def test_three_overlapping_orders_across_an_edge(self):
        events = [ev("A", "16:50", OPEN), ev("B", "16:55", OPEN), ev("C", "17:05", OPEN),
                  ev("A", "17:10", DONE), ev("B", "17:20", DONE), ev("C", "17:30", DONE)]
        self.assertEqual(dasher_pay(events, peak_windows=PEAK), (10 + 60) * 30)
        # Order minutes: 5 + 10 before the edge, then 10 + 15 + 20 + 10 at double rate.
        self.assertEqual(dasher_pay(events, per_order=True, peak_windows=PEAK), (15 + 110) * 30)

    def test_many_windows_in_one_gap_and_windows_in_idle_time(self):
        windows = [(DAY + "07:00", DAY + "07:30"), (DAY + "09:10", DAY + "09:15"),
                   (DAY + "09:15", DAY + "09:20"), (DAY + "09:40", DAY + "10:30"),
                   (DAY + "20:00", DAY + "21:00")]
        self.assertEqual(self.one("09:00", "10:00", windows), (60 + 5 + 5 + 20) * 30)

    def test_one_window_spans_gaps_and_the_next_starts_inside_a_gap(self):
        windows = [(DAY + "09:05", DAY + "09:25"), (DAY + "09:28", DAY + "09:40")]
        events = [ev("A", "09:00", OPEN), ev("B", "09:10", OPEN), ev("B", "09:20", DONE),
                  ev("C", "09:25", OPEN), ev("A", "09:30", DONE)]
        # Normal order minutes: 10 + 20 + 5 + 10 + 10. Extra peak: 5 + 20 + 5 + 4 + 10.
        self.assertEqual(dasher_pay(events, per_order=True, peak_windows=windows,
                                    day_end=DAY + "09:40"), (55 + 44) * 30)

    def test_multiplier(self):
        self.assertEqual(self.one("16:50", "17:10", peak_multiplier=3), 300 + 900)
        self.assertEqual(self.one("16:50", "17:10", peak_multiplier=1), 600)

    def test_bad_windows(self):
        a, b, c = DAY + "17:00", DAY + "18:00", DAY + "19:00"
        for windows in ([(b, a)], [(a, a)], [(b, c), (a, b)], [(a, c), (b, c)]):
            with self.subTest(windows=windows), self.assertRaises(ValueError):
                dasher_pay([], peak_windows=windows)


class InputShapes(unittest.TestCase):
    def test_equivalent_shapes(self):
        shapes = ["2026-11-04 09:00:00", "2026-11-04T09:00:00", "2026-11-04T09:00",
                  datetime(2026, 11, 4, 9)]
        for start in shapes:
            events = [{"order_id": "A", "dasher_id": "d1", "timestamp": start, "status": OPEN},
                      ["A", "d1", DAY + "09:10", DONE]]
            self.assertEqual(dasher_pay(events), 300)
        self.assertEqual(dasher_pay([("A", "d1", at(0), OPEN), ("A", "d1", at(10), DONE)]), 300)

    def test_parsed_events_are_accepted(self):
        events = [parse_event(ev("A", "09:00", OPEN)), parse_event(ev("A", "09:10", DONE))]
        self.assertEqual(events[0].timestamp, datetime(2026, 11, 4, 9))
        self.assertEqual(dasher_pay(events), 300)

    def test_bad_records(self):
        good = ("A", "d1", DAY + "09:00", OPEN)
        aware = datetime(2026, 11, 4, 9, tzinfo=timezone.utc)
        bad = [None, "A", good[:3], {"order_id": "A"}, ("", *good[1:]), (7, *good[1:]),
               ("A", "", *good[2:]), (*good[:3], "accepted"), (*good[:3], None), (*good[:3], [])]
        for stamp in (-1, True, 1.5, None, "", "soon", "2026-13-01 09:00", "2026-11-04",
                      "2026-11-04 25:00", "2026-11-04 24:00", "2026-11-04T09:00:00Z", aware, 10 ** 30,
                      "\u0662\u0660\u0662\u0666-11-04 09:00"):
            bad.append(("A", "d1", stamp, OPEN))
        for record in bad:
            with self.subTest(record=record), self.assertRaises(ValueError):
                parse_event(record)

    def test_bad_options(self):
        for options in ({"base_rate_cents": -1}, {"base_rate_cents": 0.3}, {"base_rate_cents": True},
                        {"peak_multiplier": 0}, {"peak_multiplier": 1.5}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                dasher_pay([], **options)

    def test_illegal_logs(self):
        a, b, c = "09:00", "09:10", "09:20"
        logs = {
            "close unknown": [ev("A", a, DONE)],
            "accept twice": [ev("A", a, OPEN), ev("A", b, OPEN), ev("A", c, DONE)],
            "close twice": [ev("A", a, OPEN), ev("A", b, DONE), ev("A", c, GONE)],
            "reopen": [ev("A", a, OPEN), ev("A", b, GONE), ev("A", c, OPEN)],
            "backwards": [ev("A", b, OPEN), ev("A", a, DONE)],
            "two dashers": [ev("A", a, OPEN), ev("A", b, DONE, "d2")],
            "wait status in the base version": [ev("A", a, OPEN), ev("A", b, "ARRIVED")],
        }
        for name, log in logs.items():
            with self.subTest(name), self.assertRaises(ValueError):
                dasher_pay(log, day_end=DAY + "23:00")


class Cleaning(unittest.TestCase):
    def test_repeats_and_disorder(self):
        log = [ev("A", "09:00", OPEN), ev("A", "09:10", DONE),
               ev("B", "09:10", OPEN), ev("B", "09:20", DONE)]
        messy = log + log
        random.Random(1).shuffle(messy)
        self.assertEqual(clean_events(messy), clean_events(log))
        self.assertEqual(len(clean_events(messy)), 4)
        self.assertEqual(dasher_pay(clean_events(messy)), 600)

    def test_same_instant_lifecycle(self):
        log = [ev("A", "09:00", s) for s in (DONE, "PICKED_UP", OPEN, "ARRIVED")]
        self.assertEqual([e.status for e in clean_events(log)], [OPEN, "ARRIVED", "PICKED_UP", DONE])

    def test_conflicts_are_kept_and_then_refused(self):
        log = [ev("A", "09:00", OPEN), ev("A", "09:10", DONE), ev("A", "09:11", DONE)]
        self.assertEqual(len(clean_events(log)), 3)
        with self.assertRaises(ValueError):
            dasher_pay(clean_events(log))


class ActiveMinutes(unittest.TestCase):
    def test_source_sequence(self):
        self.assertEqual(active_minutes([
            ("8:30am", "pickup"), ("9:10am", "dropoff"), ("10:20am", "pickup"),
            ("12:15pm", "pickup"), ("12:45pm", "dropoff"), ("2:25pm", "dropoff")]), 285)

    def test_edges(self):
        self.assertEqual(active_minutes([]), 0)
        self.assertEqual(active_minutes([("12:00am", "pickup"), ("11:59pm", "dropoff")]), 1439)
        self.assertEqual(active_minutes([("9:00am", "pickup"), ("9:10am", "dropoff"),
                                         ("9:10am", "pickup"), ("9:15am", "dropoff")]), 15)
        self.assertEqual(active_minutes([("9:00am", "pickup"), ("9:00am", "dropoff")]), 0)

    def test_errors(self):
        up, down = ("9:00am", "pickup"), ("9:10am", "dropoff")
        for log in ([up], [down], [up, down, down], [("9:20am", "pickup"), down],
                    [("9:00am", "wait")], [("13:00pm", "pickup"), ("11:00pm", "dropoff")],
                    [("0:10am", "pickup"), down], [("9:60am", "pickup"), down],
                    [("\u0669:00am", "pickup"), down], [(540, "pickup"), down]):
            with self.subTest(log=log), self.assertRaises(ValueError):
                active_minutes(log)


class StoreWaits(unittest.TestCase):
    def setUp(self):
        self.events = [ev("A", "09:00", OPEN), ev("B", "09:05", OPEN),
                       ev("A", "09:10", "ARRIVED"), ev("A", "09:20", "PICKED_UP"),
                       ev("A", "09:30", DONE), ev("B", "09:40", DONE)]

    def test_wait_pays_only_the_waiting_order(self):
        # 5 (A) + 10 (A and B) + 10 (A waits) + 20 (A and B) + 10 (B) order minutes.
        self.assertEqual(dasher_pay_with_waits(self.events), 55 * 30)

    def test_wait_at_peak(self):
        windows = [(DAY + "09:15", DAY + "09:25")]  # 5 waiting minutes, then 5 with two orders
        self.assertEqual(dasher_pay_with_waits(self.events, peak_windows=windows), (55 + 5 + 10) * 30)

    def test_two_orders_waiting_at_once(self):
        events = [ev(o, "09:00", OPEN) for o in "ABC"] + [ev(o, "09:00", "ARRIVED") for o in "AB"]
        events += [ev("A", "09:10", "PICKED_UP"), ev("B", "09:15", "PICKED_UP")]
        events += [ev(o, "09:20", DONE) for o in "ABC"]
        self.assertEqual(dasher_pay_with_waits(events), (20 + 5 + 15) * 30)

    def test_cancel_ends_a_wait(self):
        events = [ev("A", "09:00", OPEN), ev("B", "09:00", OPEN), ev("A", "09:05", "ARRIVED"),
                  ev("A", "09:15", GONE), ev("B", "09:20", DONE)]
        self.assertEqual(dasher_pay_with_waits(events), (10 + 10 + 5) * 30)
        self.assertEqual(dasher_pay_with_waits(events, pay_canceled=False), 20 * 30)

    def test_day_end_during_a_wait(self):
        events = [ev("A", "09:00", OPEN), ev("B", "09:00", OPEN), ev("A", "09:05", "ARRIVED")]
        self.assertEqual(dasher_pay_with_waits(events, day_end=DAY + "09:15"), 20 * 30)

    def test_skipped_steps_match_the_per_order_rule(self):
        events = [ev("A", "09:00", OPEN), ev("B", "09:02", OPEN), ev("B", "09:04", "PICKED_UP"),
                  ev("A", "09:10", DONE), ev("B", "09:15", DONE)]
        self.assertEqual(dasher_pay_with_waits(events), 23 * 30)

    def test_illegal_steps(self):
        for steps in (["ARRIVED"], [OPEN, "ARRIVED", DONE], [OPEN, "PICKED_UP", "ARRIVED"],
                      [OPEN, "ARRIVED", "ARRIVED"]):
            log = [ev("A", f"09:0{i}", s) for i, s in enumerate(steps)]
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                dasher_pay_with_waits(log, day_end=DAY + "10:00")


class OverlapQueries(unittest.TestCase):
    def test_examples(self):
        got = peak_overlaps([(at(10), at(20)), (at(20), at(25)), (at(40), at(50))],
                            [(at(45), at(60)), (at(0), at(10)), (at(5), at(45)),
                             (at(12), at(12)), (at(25), at(40)), (at(0), at(99))])
        self.assertEqual(got, [timedelta(minutes=m) for m in (5, 0, 20, 0, 0, 25)])
        self.assertEqual(peak_overlaps([], [(at(0), at(9))]), [timedelta(0)])

    def test_reversed_interval(self):
        with self.assertRaises(ValueError):
            peak_overlaps([], [(at(9), at(0))])


class AllDashers(unittest.TestCase):
    def test_interleaved(self):
        events = [ev("A", "09:00", OPEN, "d1"), ev("B", "09:05", OPEN, "d2"),
                  ev("A", "09:10", DONE, "d1"), ev("B", "09:25", DONE, "d2")]
        self.assertEqual(pay_all_dashers(events), {"d1": 300, "d2": 600})
        self.assertEqual(pay_all_dashers(events, base_rate_cents=10), {"d1": 100, "d2": 200})
        self.assertEqual(pay_all_dashers([]), {})

    def test_every_dasher_gets_peak_pay_from_an_iterator(self):
        events = [ev(o, clock, s, d) for clock, s in (("17:00", OPEN), ("17:10", DONE))
                  for o, d in (("A", "d1"), ("B", "d2"))]
        self.assertEqual(pay_all_dashers(events, peak_windows=iter(PEAK)), {"d1": 600, "d2": 600})


class RandomAgainstMinuteLoop(unittest.TestCase):
    """The oracle looks at every single minute of a short day and applies the rules directly."""

    SPAN = 60

    def random_windows(self, rng):
        cuts = sorted(rng.sample(range(self.SPAN + 1), 2 * rng.randint(0, 4)))
        windows = [(a, b) for a, b in zip(cuts[::2], cuts[1::2])]
        if len(windows) > 1 and rng.random() < 0.3:  # make two windows touch
            windows[1] = (windows[0][1], windows[1][1])
        return windows

    def random_orders(self, rng, waits):
        """Each order is (accepted, arrived, picked up, closed, last status)."""
        orders = []
        for _ in range(rng.randint(0, 6)):
            a, b, c, d = sorted(rng.randint(0, self.SPAN) for _ in range(4))
            if not waits:
                b = c = None
            orders.append((a, b, c, d, rng.choice([DONE, DONE, GONE])))
        return orders

    def to_events(self, orders):
        rows = []
        for i, (a, b, c, d, last) in enumerate(orders):
            steps = [(a, OPEN)] + ([(b, "ARRIVED"), (c, "PICKED_UP")] if b is not None else [])
            rows += [(t, k, i, s) for k, (t, s) in enumerate(steps + [(d, last)])]
        rows.sort()
        return [(f"o{i}", "d1", at(t), s) for t, _k, i, s in rows]

    def test_random_days(self):
        rng = random.Random(20261104)
        for _ in range(1500):
            waits = rng.random() < 0.5
            orders = self.random_orders(rng, waits)
            windows = self.random_windows(rng)
            pay_canceled = rng.random() < 0.7
            kept = [o for o in orders if pay_canceled or o[4] == DONE]
            basic = stacked = 0
            for m in range(self.SPAN):
                factor = 2 if any(a <= m < b for a, b in windows) else 1
                is_open = [o for o in kept if o[0] <= m < o[3]]
                waiting = [o for o in kept if waits and o[1] <= m < o[2]]
                basic += factor * bool(is_open)
                stacked += factor * (len(waiting) or len(is_open))
            options = {"peak_windows": [(at(a), at(b)) for a, b in windows],
                       "pay_canceled": pay_canceled}
            events = self.to_events(orders)
            if waits:
                self.assertEqual(dasher_pay_with_waits(events, **options), 30 * stacked)
            else:
                self.assertEqual(dasher_pay(events, **options), 30 * basic)
                self.assertEqual(dasher_pay(events, per_order=True, **options), 30 * stacked)

    def test_random_overlap_queries(self):
        rng = random.Random(7)
        for _ in range(300):
            windows = self.random_windows(rng)
            queries = [sorted(rng.randint(0, self.SPAN) for _ in range(2)) for _ in range(10)]
            want = [timedelta(minutes=sum(any(a <= m < b for a, b in windows) for m in range(s, e)))
                    for s, e in queries]
            got = peak_overlaps([(at(a), at(b)) for a, b in windows],
                                [(at(s), at(e)) for s, e in queries])
            self.assertEqual(got, want)


def acc(delivery, minute):
    return (delivery, minute, "ACCEPTED")


def done(delivery, minute):
    return (delivery, minute, "DELIVERED")


def cancel(delivery, minute):
    return (delivery, minute, "CANCELLED")


SAMPLE = "4 3\nA 1 ACCEPTED\nB 3 ACCEPTED\nA 4 DELIVERED\nB 6 DELIVERED\n"


class CourierSettlement(unittest.TestCase):
    def test_source_sample(self):
        self.assertEqual(settle_from_text(SAMPLE), 24)
        events = [acc("A", 1), acc("B", 3), done("A", 4), done("B", 6)]
        self.assertEqual(courier_settlement(events, 3), 24)

    def test_both_end_minutes_count(self):
        self.assertEqual(courier_settlement([acc("A", 1), done("A", 4)], 10), 40)
        self.assertEqual(courier_settlement([acc("A", 7), done("A", 7)], 10), 10)

    def test_no_overlap_and_touching_minute(self):
        self.assertEqual(courier_settlement([acc("A", 1), done("A", 2), acc("B", 5), done("B", 6)], 1), 4)
        # Minute 4 belongs to both deliveries, so it is paid twice.
        self.assertEqual(courier_settlement([acc("A", 1), done("A", 4), acc("B", 4), done("B", 6)], 1), 7)

    def test_cancellation_ends_billing(self):
        self.assertEqual(courier_settlement([acc("A", 10), cancel("A", 12)], 5), 15)

    def test_incomplete_deliveries_are_ignored(self):
        events = [acc("A", 1), done("A", 2), acc("B", 0), done("C", 9), cancel("D", 3)]
        self.assertEqual(courier_settlement(events, 4), 8)
        self.assertEqual(courier_settlement([acc("B", 0)], 4), 0)
        self.assertEqual(courier_settlement([], 4), 0)

    def test_unsorted_events_and_exact_repeats(self):
        events = [done("B", 6), done("A", 4), acc("B", 3), acc("A", 1), acc("A", 1), done("B", 6)]
        self.assertEqual(courier_settlement(events, 3), 24)

    def test_limits(self):
        self.assertEqual(courier_settlement([acc("A", 0), done("A", 1440)], 10_000), 14_410_000)
        self.assertEqual(courier_settlement([["A", 0, "ACCEPTED"], ["A", 0, "DELIVERED"]], 1), 1)

    def test_bad_events(self):
        cases = {
            "negative minute": [acc("A", -1)],
            "minute too large": [acc("A", 1441)],
            "minute is a bool": [acc("A", True)],
            "minute is a float": [acc("A", 1.0)],
            "empty id": [acc("", 1)],
            "number as id": [acc(7, 1)],
            "one L spelling": [("A", 1, "CANCELED")],
            "other vocabulary": [("A", 1, "FULFILLED")],
            "short record": [("A", 1)],
            "record is a string": ["abc"],
            "two starts": [acc("A", 1), acc("A", 2)],
            "two end minutes": [done("A", 3), done("A", 4)],
            "two end statuses": [done("A", 3), cancel("A", 3)],
            "end before start": [acc("A", 5), done("A", 4)],
        }
        for name, events in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                courier_settlement(events, 1)

    def test_bad_rate(self):
        for rate in (0, -1, 10_001, 1.5, True, None):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                courier_settlement([], rate)

    def test_bad_text(self):
        row = "A 1 ACCEPTED"
        for text in ("", "1", "0 3", "2 3\n" + row, "1 3\n" + row + "\n" + row, "1 0\n" + row,
                     "1 3\nA 1", "1 3\nA -1 ACCEPTED", "1 3\nA \u0661 ACCEPTED",
                     "1 \u0663\n" + row, "1 3 4\n" + row):
            with self.subTest(text=text), self.assertRaises(ValueError):
                settle_from_text(text)

    def test_text_tolerates_outer_blank_space(self):
        self.assertEqual(settle_from_text("\n" + SAMPLE.replace("\n", "\r\n") + "\n\n"), 24)

    def test_event_count_limit(self):
        row = "\nA 1 ACCEPTED"
        self.assertEqual(settle_from_text("100000 1" + row * 100_000), 0)
        with self.assertRaises(ValueError):
            settle_from_text("100001 1" + row * 100_001)

    def test_random_days_against_a_minute_loop(self):
        rng = random.Random(1440)
        for _ in range(500):
            events, spans = [], []
            for i in range(rng.randint(0, 8)):
                start, end = sorted(rng.randint(0, 30) for _ in range(2))
                name, keep = f"d{i}", rng.random()
                closing = rng.choice([done, cancel])
                if keep < 0.15:
                    events.append(acc(name, start))
                elif keep < 0.3:
                    events.append(closing(name, end))
                else:
                    events += [acc(name, start), closing(name, end)]
                    spans.append((start, end))
            rng.shuffle(events)
            rate = rng.randint(1, 50)
            want = sum(rate for m in range(31) for s, e in spans if s <= m <= e)
            self.assertEqual(courier_settlement(events, rate), want)


class Adversarial(unittest.TestCase):
    def test_two_windows_inside_one_order_and_windows_that_only_touch_it(self):
        events = [ev("A", "09:00", OPEN), ev("A", "10:00", DONE)]
        windows = [(DAY + start, DAY + end) for start, end in
                   (("08:00", "09:00"), ("09:10", "09:20"), ("09:30", "09:35"), ("10:00", "11:00"))]
        self.assertEqual(dasher_pay(events, peak_windows=windows), (60 + 15) * 30)

    def test_thousands_of_nested_orders(self):
        n = 5_000
        events = [(f"o{i}", "d1", at(i), OPEN) for i in range(n)]
        events += [(f"o{i}", "d1", at(2 * n - i), DONE) for i in reversed(range(n))]
        # Order i is open for 2n - 2i minutes.
        self.assertEqual(dasher_pay(events, per_order=True), sum(2 * (n - i) for i in range(n)) * 30)
        self.assertEqual(dasher_pay(events), 2 * n * 30)

    def test_text_refuses_other_digit_shapes(self):
        for token in ("\uff14", "\u00b2", "+4", "4_0", "4.0"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                settle_from_text(f"1 3\nA {token} ACCEPTED")


if __name__ == "__main__":
    unittest.main()
