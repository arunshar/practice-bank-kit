import random
import unittest

from solution import (
    average_watch_time,
    average_watch_time_all_users,
    averages,
    combine_tallies,
    report_from_text,
    sql_average_watch_time,
    tally_watch_time,
)

EXAMPLE_1 = """6
u1 1 c1 1000
u1 2 c2 3000
u2 3 c1 2000
u2 4 c2 5000
u3 5 c2 4000
u3 6 c1 1000
2
c1 true
c2 false
"""

EXAMPLE_2 = """6
u1 1 c1 0
u2 2 c1 200000
u3 3 c1 200001
u4 4 c1 -1
u5 5 c1 NA
u1 6 c2 NA
1
c1 true
"""

FLAGS = {"a": True, "h": False}
ZERO = {"ai_content": 0.0, "non_ai_content": 0.0}


def ev(user, content, duration):
    return (user, 0, content, duration)


def brute(events, flags, all_users=False):
    """Rescan the whole event list for every user and category."""
    def ok(raw):
        if raw is None or str(raw).strip() in ("", "NA"):
            return False
        return 0 <= int(raw) <= 200000

    good = [e for e in events if ok(e[3]) and e[2] in flags]
    everyone = {e[0] for e in good}
    out = {}
    for key, wanted in (("ai_content", True), ("non_ai_content", False)):
        totals = []
        for user in everyone:
            mine = [int(e[3]) for e in good if e[0] == user and flags[e[2]] == wanted]
            if mine or all_users:
                totals.append(sum(mine))
        out[key] = sum(totals) / len(totals) if totals else 0.0
    return out


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            report_from_text(EXAMPLE_1),
            "ai_content: 1333.33\nnon_ai_content: 4000.00",
        )

    def test_cleaning_example(self):
        self.assertEqual(
            report_from_text(EXAMPLE_2),
            "ai_content: 100000.00\nnon_ai_content: 0.00",
        )


class RuleTests(unittest.TestCase):
    def test_bounds(self):
        for good in (0, 200000, "0", "200000", "000200000", "-0"):
            got = average_watch_time([ev("u", "a", good), ev("v", "a", 10)], FLAGS)
            self.assertEqual(got["ai_content"], (int(good) + 10) / 2, good)
        for bad in (-1, 200001, "-1", "200001", None, "", "  ", "NA",
                    10**30, -(10**30), "9" * 5000, "-" + "9" * 5000):
            events = [ev("u", "a", bad), ev("v", "a", 10)]
            for fn in (average_watch_time, sql_average_watch_time):
                self.assertEqual(fn(events, FLAGS)["ai_content"], 10.0)

    def test_malformed_duration(self):
        for bad in ("abc", "1.5", "+5", "na", "-", "1_000", "\u0661", "\u00b2",
                    1.0, True):
            with self.assertRaises(ValueError, msg=repr(bad)):
                average_watch_time([ev("u", "a", bad)], FLAGS)

    def test_empty(self):
        self.assertEqual(average_watch_time([], {}), ZERO)
        self.assertEqual(sql_average_watch_time([], {}), ZERO)
        self.assertEqual(average_watch_time_all_users([], {}), ZERO)

    def test_sum_per_user_before_mean(self):
        events = [ev("u", "a", 10), ev("u", "a", 10), ev("v", "a", 40)]
        self.assertEqual(average_watch_time(events, FLAGS)["ai_content"], 30.0)

    def test_total_may_exceed_single_event_limit(self):
        events = [ev("u", "a", 200000)] * 3
        self.assertEqual(average_watch_time(events, FLAGS)["ai_content"], 600000.0)

    def test_unflagged_content_is_skipped(self):
        events = [ev("u", "a", 10), ev("v", "zzz", 500)]
        expected = {"ai_content": 10.0, "non_ai_content": 0.0}
        self.assertEqual(average_watch_time(events, FLAGS), expected)
        self.assertEqual(average_watch_time_all_users(events, FLAGS), expected)
        self.assertEqual(sql_average_watch_time(events, FLAGS), expected)

    def test_non_boolean_flag(self):
        for fn in (average_watch_time, sql_average_watch_time):
            with self.assertRaises(ValueError):
                fn([], {"a": "false"})

    def test_all_users_denominator(self):
        events = [ev("u", "a", 100), ev("v", "h", 300), ev("w", "a", -5)]
        self.assertEqual(
            average_watch_time_all_users(events, FLAGS),
            {"ai_content": 50.0, "non_ai_content": 150.0},
        )


class TextTests(unittest.TestCase):
    def test_half_rounds_up(self):
        for users, shown in ((8, "0.13"), (200, "0.01"), (3, "0.33")):
            rows = "".join(f"u{i} 0 a {int(i == 0)}\n" for i in range(users))
            text = f"{users}\n{rows}1\na true\n"
            self.assertEqual(
                report_from_text(text).splitlines()[0], f"ai_content: {shown}"
            )

    def test_leading_zero_in_hundredths(self):
        text = "1\nu 0 h 7\n1\nh false\n"
        self.assertEqual(
            report_from_text(text), "ai_content: 0.00\nnon_ai_content: 7.00"
        )
        rows = "".join(f"u{i} 0 a {int(i == 0)}\n" for i in range(20))
        self.assertIn("ai_content: 0.05\n", report_from_text(f"20\n{rows}1\na true"))

    def test_blank_duration_and_zero_counts(self):
        zeros = "ai_content: 0.00\nnon_ai_content: 0.00"
        self.assertEqual(report_from_text("1\nu 0 a\n1\na true\n"), zeros)
        self.assertEqual(report_from_text("0\n0\n"), zeros)

    def test_bad_input(self):
        for text in (
            "", "x\n0", "-1\n0", "2\nu 0 a 1\n0", "1\nu 0\n0",
            "1\nu 0 a 1 9\n0", "0\n2\na true", "0\n0\na true",
            "0\n1\na True", "0\n1\na", "0\n2\na true\na false",
        ):
            with self.assertRaises(ValueError, msg=repr(text)):
                report_from_text(text)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(129)
        durations = [0, 1, 7, 199999, 200000, 200001, -1, None, "NA", "", "50"]
        flags = {"a": True, "b": True, "h": False, "i": False}
        for _ in range(600):
            events = [
                ev(rng.choice("uvwxy"), rng.choice(["a", "b", "h", "i", "?"]),
                   rng.choice(durations))
                for _ in range(rng.randrange(0, 14))
            ]
            expected = brute(events, flags)
            self.assertEqual(average_watch_time(events, flags), expected)
            self.assertEqual(
                average_watch_time_all_users(events, flags),
                brute(events, flags, all_users=True),
            )
            for key, value in sql_average_watch_time(events, flags).items():
                self.assertAlmostEqual(value, expected[key], places=6)
            cut = sorted(rng.randrange(len(events) + 1) for _ in range(2))
            parts = [events[: cut[0]], events[cut[0] : cut[1]], events[cut[1] :]]
            tallies = [tally_watch_time(part, flags) for part in parts]
            self.assertEqual(averages(combine_tallies(tallies)), expected)


class AdversarialTests(unittest.TestCase):
    def test_windows_line_ends_tabs_and_duplicates(self):
        text = "2\r\nu\t1 a 5\r\nu\t1 a 5\r\n1\r\na true\r\n"
        self.assertEqual(
            report_from_text(text), "ai_content: 10.00\nnon_ai_content: 0.00"
        )

    def test_non_ascii_ids_and_count(self):
        events = [ev("\u00fc", "a", 4), ev("u", "a", 2)]
        self.assertEqual(average_watch_time(events, FLAGS)["ai_content"], 3.0)
        with self.assertRaises(ValueError):
            report_from_text("\u0660\n0")

if __name__ == "__main__":
    unittest.main()
