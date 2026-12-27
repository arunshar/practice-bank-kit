"""Tests for m010. All data here is constructed. SQL runs through sqlite3 in memory."""
import random
import sqlite3
import unittest
from datetime import date, datetime, timedelta

from solution import (
    BROKEN_DAILY_TIP_SQL,
    SCHEMA_SQL,
    Alert,
    Tip,
    first_overspend_alerts,
    fixed_daily_tip_sql,
    values_only_current_user_has,
)

CREATORS = [(1, "US", 0), (2, None, None), (3, "BR", 1)]
TIPS = [
    (101, 11, 1, "2026-08-26 10:00:00", 500, "settled"),
    (102, 11, 1, "2026-09-01 09:00:00", 1000, "settled"),
    (103, 11, 1, "2026-09-01 23:59:59", 400, "settled"),
    (104, 12, 1, "2026-09-01 12:00:00", 700, "failed"),
    (105, 12, 3, "2026-09-02 08:00:00", 900, "settled"),
    (106, 12, 1, "2026-09-02 00:00:00", 250, "settled"),
]
REFUNDS = [
    (1, 102, "2026-09-01 10:00:00", 200),
    (2, 102, "2026-09-05 10:00:00", 300),
]


def days(first, last):
    a, b = date.fromisoformat(first), date.fromisoformat(last)
    return [(a + timedelta(days=i)).isoformat() for i in range((b - a).days + 1)]


def run_sql(sql, calendar, creators, tips, refunds, start, end):
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA_SQL)
        conn.executemany("INSERT INTO dim_date VALUES (?)", [(d,) for d in calendar])
        conn.executemany("INSERT INTO dim_creator VALUES (?,?,?)", creators)
        conn.executemany("INSERT INTO fact_tip VALUES (?,?,?,?,?,?)", tips)
        conn.executemany("INSERT INTO fact_refund VALUES (?,?,?,?)", refunds)
        return conn.execute(sql, {"start_day": start, "end_day": end}).fetchall()
    finally:
        conn.close()


def brute_report(creators, tips, refunds, start, end):
    """Recompute every cell of the report from the raw rows."""
    def cell(creator_id, day):
        rows = [t for t in tips if t[2] == creator_id and t[3][:10] == day and t[5] == "settled"]
        ids = [t[0] for t in rows]
        gross = sum(t[4] for t in rows)
        back = sum(r[3] for r in refunds if r[1] in ids)
        return gross, back, len({t[1] for t in rows})

    out = []
    for day in days(start, end) if start <= end else []:
        for creator_id, country, is_test in sorted(creators):
            if is_test == 1:
                continue
            gross, back, tippers = cell(creator_id, day)
            week = 0
            for k in range(7):
                g, b, _ = cell(creator_id, (date.fromisoformat(day) - timedelta(days=k)).isoformat())
                week += g - b
            out.append((day, creator_id, country or "unknown", gross, back, gross - back, tippers, week))
    return out


def brute_alerts(tips, limit, hours):
    """Try every settled tip time of every sender and add up the window from the raw rows."""
    fmt = "%Y-%m-%d %H:%M:%S"
    out = []
    for sender in {t.sender_id for t in tips}:
        rows = [(datetime.strptime(t.sent_at, fmt), t.amount_cents) for t in tips
                if t.sender_id == sender and t.status == "settled"]
        for now in sorted({r[0] for r in rows}):
            total = sum(a for s, a in rows if timedelta(0) <= now - s < timedelta(hours=hours))
            if total > limit:
                out.append(Alert(sender, now.strftime(fmt), total))
                break
    return sorted(out, key=lambda a: (a.alert_at, a.sender_id))


class DailyTipSql(unittest.TestCase):
    CAL = days("2026-08-20", "2026-09-10")

    def report(self, tips, refunds=(), creators=((1, "US", 0),), start="2026-09-01", end="2026-09-01"):
        return run_sql(fixed_daily_tip_sql(), self.CAL, creators, tips, refunds, start, end)

    def test_question_example(self):
        self.assertEqual(self.report(TIPS, REFUNDS, CREATORS, end="2026-09-02"), [
            ("2026-09-01", 1, "US", 1400, 500, 900, 1, 1400),
            ("2026-09-01", 2, "unknown", 0, 0, 0, 0, 0),
            ("2026-09-02", 1, "US", 250, 0, 250, 1, 1150),
            ("2026-09-02", 2, "unknown", 0, 0, 0, 0, 0),
        ])

    def test_broken_query_output_in_question(self):
        rows = run_sql(BROKEN_DAILY_TIP_SQL, self.CAL, CREATORS, TIPS, REFUNDS, "2026-09-01", "2026-09-02")
        self.assertEqual(rows, [
            ("2026-09-01", 1, "US", 2400, 500, 1900, 3, 1900),
            ("2026-09-02", 1, "US", 250, None, None, 1, 1900),
        ])

    def test_no_tips_at_all_gives_zero_rows_not_missing_rows(self):
        self.assertEqual(self.report([]), [("2026-09-01", 1, "US", 0, 0, 0, 0, 0)])

    def test_only_unsettled_tips(self):
        tips = [(1, 5, 1, "2026-09-01 01:00:00", 10, "pending"), (2, 5, 1, "2026-09-01 02:00:00", 10, "failed")]
        self.assertEqual(self.report(tips), [("2026-09-01", 1, "US", 0, 0, 0, 0, 0)])

    def test_two_refunds_do_not_double_the_tip(self):
        tips = [(1, 5, 1, "2026-09-01 01:00:00", 100, "settled")]
        refunds = [(1, 1, "2026-09-02 01:00:00", 30), (2, 1, "2026-09-03 01:00:00", 30)]
        self.assertEqual(self.report(tips, refunds), [("2026-09-01", 1, "US", 100, 60, 40, 1, 40)])

    def test_same_sender_counts_once_per_day(self):
        tips = [(i, 5, 1, f"2026-09-01 0{i}:00:00", 100, "settled") for i in range(1, 4)]
        tips.append((9, 6, 1, "2026-09-01 09:00:00", 100, "settled"))
        self.assertEqual(self.report(tips)[0][6], 2)

    def test_window_edge_is_seven_days(self):
        inside = [(1, 5, 1, "2026-08-26 00:00:00", 100, "settled")]
        outside = [(1, 5, 1, "2026-08-25 23:59:59", 100, "settled")]
        self.assertEqual(self.report(inside)[0][7], 100)
        self.assertEqual(self.report(outside)[0][7], 0)

    def test_creators_do_not_share_a_window(self):
        tips = [(1, 5, 1, "2026-09-01 01:00:00", 100, "settled"), (2, 5, 2, "2026-09-01 01:00:00", 7, "settled")]
        rows = self.report(tips, creators=[(1, "US", 0), (2, "US", 0)])
        self.assertEqual([r[7] for r in rows], [100, 7])

    def test_missing_test_flag_means_real(self):
        rows = self.report([], creators=[(1, "US", None), (2, "US", 1), (3, "US", 0)])
        self.assertEqual([r[1] for r in rows], [1, 3])

    def test_full_refund_gives_zero_net(self):
        tips = [(1, 5, 1, "2026-09-01 01:00:00", 100, "settled")]
        self.assertEqual(self.report(tips, [(1, 1, "2026-09-02 01:00:00", 100)])[0][3:], (100, 100, 0, 1, 0))

    def test_equal_amounts_are_separate_tips(self):
        tips = [(1, 5, 1, "2026-09-01 01:00:00", 100, "settled"), (2, 6, 1, "2026-09-01 01:00:00", 100, "settled")]
        refunds = [(1, 1, "2026-09-02 01:00:00", 40), (2, 1, "2026-09-02 01:00:00", 40), (3, 2, "2026-09-02 01:00:00", 80)]
        self.assertEqual(self.report(tips, refunds)[0][3:], (200, 160, 40, 2, 40))

    def test_refund_of_an_unsettled_tip_is_ignored(self):
        tips = [(1, 5, 1, "2026-09-01 01:00:00", 100, "pending")]
        self.assertEqual(self.report(tips, [(1, 1, "2026-09-01 02:00:00", 50)])[0][3:], (0, 0, 0, 0, 0))

    def test_reversed_range_is_empty(self):
        self.assertEqual(self.report([], start="2026-09-02", end="2026-09-01"), [])

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        calendar = days("2026-08-20", "2026-09-10")
        for _ in range(60):
            creators = [(i, rng.choice(["US", "BR", None]), rng.choice([0, 0, None, 1])) for i in range(1, 5)]
            tips = [(i, rng.randint(1, 4), rng.randint(1, 4),
                     f"{rng.choice(calendar)} {rng.choice(['00:00:00', '12:30:00', '23:59:59'])}",
                     rng.randint(1, 500) + 500, rng.choice(["settled", "settled", "pending", "failed"]))
                    for i in range(1, rng.randint(2, 60))]
            refunds = []
            for t in tips:
                for _ in range(rng.choice([0, 0, 1, 2, 3])):
                    refunds.append((len(refunds) + 1, t[0], "2026-09-09 00:00:00", rng.randint(1, 160)))
            start, end = sorted(rng.sample(calendar[6:], 2))
            got = run_sql(fixed_daily_tip_sql(), calendar, creators, tips, refunds, start, end)
            self.assertEqual(got, brute_report(creators, tips, refunds, start, end))


class OverspendAlerts(unittest.TestCase):
    @staticmethod
    def tip(tip_id, sent_at, amount, sender=1, status="settled"):
        return Tip(tip_id, sender, 1, sent_at, amount, status)

    def test_question_example(self):
        tips = [Tip(*row) for row in TIPS]
        self.assertEqual(first_overspend_alerts(tips, 1200), [Alert(11, "2026-09-01 23:59:59", 1400)])
        self.assertEqual(first_overspend_alerts(tips, 1100), [
            Alert(11, "2026-09-01 23:59:59", 1400), Alert(12, "2026-09-02 08:00:00", 1150)])

    def test_empty(self):
        self.assertEqual(first_overspend_alerts([], 0), [])

    def test_equal_to_limit_is_not_over(self):
        tips = [self.tip(1, "2026-09-01 00:00:00", 100)]
        self.assertEqual(first_overspend_alerts(tips, 100), [])
        self.assertEqual(first_overspend_alerts(tips, 99), [Alert(1, "2026-09-01 00:00:00", 100)])

    def test_tip_exactly_one_window_old_is_out(self):
        first = self.tip(1, "2026-09-01 00:00:00", 60)
        self.assertEqual(first_overspend_alerts([first, self.tip(2, "2026-09-02 00:00:00", 60)], 100), [])
        self.assertEqual(first_overspend_alerts([first, self.tip(2, "2026-09-01 23:59:59", 60)], 100),
                         [Alert(1, "2026-09-01 23:59:59", 120)])

    def test_same_second_counts_together_in_any_order(self):
        tips = [self.tip(i, "2026-09-01 05:00:00", a) for i, a in enumerate((150, 20, 30))]
        for order in (tips, tips[::-1]):
            self.assertEqual(first_overspend_alerts(order, 100), [Alert(1, "2026-09-01 05:00:00", 200)])

    def test_only_first_alert_and_result_order(self):
        tips = [self.tip(1, "2026-09-03 00:00:00", 200, sender=9), self.tip(2, "2026-09-01 00:00:00", 200, sender=9),
                self.tip(3, "2026-09-01 00:00:00", 200, sender=4), self.tip(4, "2026-08-31 00:00:00", 200, sender=7)]
        self.assertEqual([(a.sender_id, a.alert_at) for a in first_overspend_alerts(tips, 100)],
                         [(7, "2026-08-31 00:00:00"), (4, "2026-09-01 00:00:00"), (9, "2026-09-01 00:00:00")])

    def test_unsettled_tips_do_not_count(self):
        tips = [self.tip(1, "2026-09-01 00:00:00", 900, status="failed"),
                self.tip(2, "2026-09-01 00:00:00", 900, status="pending")]
        self.assertEqual(first_overspend_alerts(tips, 0), [])

    def test_earliest_supported_date(self):
        self.assertEqual(first_overspend_alerts([self.tip(1, "0001-01-01 00:00:00", 5)], 1),
                         [Alert(1, "0001-01-01 00:00:00", 5)])

    def test_window_longer_than_the_calendar(self):
        tips = [self.tip(1, "0001-01-01 00:00:00", 5), self.tip(2, "9999-12-31 23:59:59", 5)]
        for hours in (10**8, 10**30):
            self.assertEqual(first_overspend_alerts(tips, 9, hours), [Alert(1, "9999-12-31 23:59:59", 10)])

    def test_flag_after_an_earlier_window_has_expired(self):
        tips = [self.tip(1, "2026-02-27 00:00:00", 90), self.tip(2, "2026-02-28 12:00:00", 60),
                self.tip(3, "2026-03-01 11:59:59", 50)]
        self.assertEqual(first_overspend_alerts(tips, 100), [Alert(1, "2026-03-01 11:59:59", 110)])

    def test_bad_input(self):
        good = self.tip(1, "2026-09-01 00:00:00", 5)
        bad_rows = [
            [good, good],
            [self.tip(1, "2026-09-01 00:00:00", 0)],
            [self.tip(1, "2026-09-01 00:00:00", -5, status="failed")],
            [self.tip(1, "2026-09-01 00:00:00", True)],
            [self.tip(1, "2026-09-01 00:00:00", 5, status="Settled")],
            [self.tip(1, "2026-9-1 00:00:00", 5)],
            [self.tip(1, "2026-02-30 00:00:00", 5)],
            [self.tip(1, "\u0662\u0660\u0662\u0666-09-01 00:00:00", 5)],
            [self.tip(1, "2026-09-01", 5)],
        ]
        for rows in bad_rows:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                first_overspend_alerts(rows, 100)
        for limit, hours in ((-1, 24), (1.5, 24), (True, 24), (100, 0), (100, -1), (100, True)):
            with self.subTest(limit=limit, hours=hours), self.assertRaises(ValueError):
                first_overspend_alerts([good], limit, hours)

    def test_random_against_brute_force(self):
        rng = random.Random(410)
        base = datetime(2026, 8, 30)
        for _ in range(300):
            tips = [self.tip(i, (base + timedelta(hours=rng.randint(0, 40))).isoformat(sep=" "), rng.randint(1, 50),
                             rng.randint(1, 4), rng.choice(["settled", "settled", "pending", "failed"]))
                    for i in range(rng.randint(0, 40))]
            limit, hours = rng.randint(0, 200), rng.randint(1, 30)
            self.assertEqual(first_overspend_alerts(tips, limit, hours), brute_alerts(tips, limit, hours))


class ValuesOnlyCurrentUserHas(unittest.TestCase):
    def test_question_example(self):
        self.assertEqual(values_only_current_user_has("ana", {"ana": [4, -1, 9, 4], "ben": [9, 2], "cy": []}), [-1, 4])

    def test_edges(self):
        self.assertEqual(values_only_current_user_has("ana", {"ana": [3, 3, 1]}), [1, 3])
        self.assertEqual(values_only_current_user_has("ana", {"ana": [], "ben": [1]}), [])
        self.assertEqual(values_only_current_user_has("ana", {"ben": [1, 2], "ana": [2, 1]}), [])
        with self.assertRaises(ValueError):
            values_only_current_user_has("zed", {"ana": [1]})

    def test_input_is_not_changed(self):
        data = {"ana": {1, 2}, "ben": {2}}
        values_only_current_user_has("ana", data)
        self.assertEqual(data, {"ana": {1, 2}, "ben": {2}})

    def test_random_against_brute_force(self):
        rng = random.Random(62)
        for _ in range(300):
            data = {u: [rng.randint(-6, 6) for _ in range(rng.randint(0, 6))] for u in "abcd"[:rng.randint(1, 4)]}
            want = [v for v in range(-6, 7) if v in data["a"] and all(v not in data[u] for u in data if u != "a")]
            self.assertEqual(values_only_current_user_has("a", data), want)


if __name__ == "__main__":
    unittest.main()
