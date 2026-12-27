"""Tests for a119."""

import random
import threading
import unittest
from fractions import Fraction

from solution import (
    AbuseMonitor,
    abusive_books,
    abusive_books_by_coverage,
    abusive_books_by_users,
    abusive_books_in_order,
    EventMonitor,
)


def make(positions_by_user, book="B1", duration=1000):
    """Turn {user: [positions]} into a list of events."""
    return [
        (user, book, position, duration)
        for user, positions in positions_by_user.items()
        for position in positions
    ]


def monitored(events, min_readers=1):
    monitor = AbuseMonitor(min_readers)
    for event in events:
        monitor.add(*event)
    return monitor.abusive_books()


def brute(events, rule, min_readers=1):
    """Rescan all events for each (book, user) pair, with exact fractions."""
    answer = []
    for book in sorted({event[1] for event in events}):
        users = {event[0] for event in events if event[1] == book}
        skippers = 0
        for user in users:
            mine = [e for e in events if e[0] == user and e[1] == book]
            skippers += rule([e[2] for e in mine], mine[0][3])
        share = Fraction(skippers, len(users))
        if len(users) >= min_readers and share > Fraction(1, 5):
            answer.append(book)
    return answer


def base_rule(positions, duration):
    shares = [Fraction(p, duration) for p in positions]
    end = any(s >= Fraction(19, 20) for s in shares)
    middle = any(Fraction(1, 10) < s < Fraction(19, 20) for s in shares)
    return end and not middle


def order_rule(positions, duration):
    shares = [Fraction(p, duration) for p in positions]
    for index, share in enumerate(shares):
        if share >= Fraction(19, 20):
            return all(s <= Fraction(1, 10) for s in shares[:index])
    return False


def coverage_rule(sample_sec):
    def rule(positions, duration):
        heard = {
            second
            for p in positions
            for second in range(p, min(p + sample_sec, duration))
        }
        end = any(Fraction(p, duration) >= Fraction(19, 20) for p in positions)
        return end and Fraction(len(heard), duration) <= Fraction(1, 10)

    return rule


ONE_FIFTH = {"ann": [960], "bob": [10], "cal": [10], "dee": [10], "eve": [10]}


class BaseTest(unittest.TestCase):
    def check(self, events, expected):
        self.assertEqual(abusive_books_by_users(events), expected)
        self.assertEqual(monitored(events), expected)

    def test_example_one_of_three(self):
        self.check(
            make({"ann": [50, 960], "bob": [100, 500, 990], "cal": [20]}), ["B1"]
        )

    def test_example_exactly_twenty_percent(self):
        self.check(make(ONE_FIFTH), [])

    def test_just_above_twenty_percent(self):
        users = {f"u{i}": [10] for i in range(7)}
        users["ann"] = [960]
        users["bob"] = [960]  # 2 of 9
        self.check(make(users), ["B1"])
        users["cal"] = [0]  # 2 of 10
        self.check(make(users), [])

    def test_example_exact_limits(self):
        self.check(make({"ann": [100, 950]}), ["B1"])
        self.check(make({"ann": [101, 950]}), [])

    def test_just_outside_the_end(self):
        self.check(make({"ann": [949]}), [])
        self.check(make({"ann": [949, 950]}), [])

    def test_example_middle_after_end(self):
        self.check(make({"ann": [960, 500]}), [])

    def test_limits_between_whole_seconds(self):
        # 95% of 30 is 28.5, and 10% of 25 is 2.5.
        self.check(make({"ann": [29]}, duration=30), ["B1"])
        self.check(make({"ann": [28]}, duration=30), [])
        self.check(make({"ann": [2, 25]}, duration=25), ["B1"])
        self.check(make({"ann": [3, 25]}, duration=25), [])

    def test_huge_numbers_stay_exact(self):
        big = 10**20
        self.check(make({"ann": [big // 10, big]}, duration=big), ["B1"])
        self.check(make({"ann": [big // 10 + 1, big]}, duration=big), [])
        self.check(make({"ann": [big // 20 * 19]}, duration=big), ["B1"])
        self.check(make({"ann": [big // 20 * 19 - 1]}, duration=big), [])

    def test_start_and_final_second(self):
        self.check(make({"ann": [0]}), [])
        self.check(make({"ann": [1000]}), ["B1"])
        self.check(make({"ann": [0]}, duration=1), [])
        self.check(make({"ann": [1]}, duration=1), ["B1"])

    def test_empty(self):
        self.check([], [])

    def test_books_are_separate_and_sorted(self):
        events = (
            make({"ann": [990]}, "zoo", 1000)
            + make({"ann": [50, 100]}, "mid", 100)
            + make({"ann": [100]}, "abc", 100)
        )
        self.check(events, ["abc", "zoo"])

    def test_repeats_change_nothing(self):
        self.check(make(ONE_FIFTH) + make({"ann": [960] * 5}), [])
        self.check(make({"ann": [960, 960]}) + make({"bob": [5] * 20}), ["B1"])

    def test_reads_input_once(self):
        self.assertEqual(abusive_books_by_users(iter(make({"ann": [960]}))), ["B1"])
        self.assertEqual(
            abusive_books_in_order(iter(make({"ann": [960]}))), ["B1"]
        )
        self.assertEqual(
            abusive_books_by_coverage(iter(make({"ann": [960]})), 10), ["B1"]
        )

    def test_min_readers(self):
        events = make({"ann": [960], "bob": [960]})
        for smallest, expected in ((1, ["B1"]), (2, ["B1"]), (3, [])):
            self.assertEqual(abusive_books_by_users(events, smallest), expected)
            self.assertEqual(monitored(events, smallest), expected)

    def test_same_user_in_two_books_is_judged_separately(self):
        events = make({"ann": [960]}, "one") + make({"ann": [500]}, "two")
        self.check(events, ["one"])
        self.check(events + make({"ann": [960]}, "two"), ["one"])

    def test_every_book_length_has_exact_limits(self):
        for duration in range(1, 130):
            for position in range(duration + 1):
                share = Fraction(position, duration)
                events = make({"ann": [position]}, duration=duration)
                want = ["B1"] if share >= Fraction(19, 20) else []
                self.check(events, want)
                want = ["B1"] if not Fraction(1, 10) < share < Fraction(19, 20) else []
                self.check(events + make({"ann": [duration]}, duration=duration), want)


class InOrderTest(unittest.TestCase):
    def test_example_middle_after_end(self):
        self.assertEqual(abusive_books_in_order(make({"ann": [960, 500]})), ["B1"])

    def test_middle_before_end(self):
        self.assertEqual(
            abusive_books_in_order(make({"ann": [500, 960, 50, 970]})), []
        )

    def test_limits(self):
        self.assertEqual(abusive_books_in_order(make({"ann": [100, 950]})), ["B1"])
        self.assertEqual(abusive_books_in_order(make({"ann": [101, 950]})), [])
        self.assertEqual(abusive_books_in_order(make({"ann": [949, 950]})), [])
        self.assertEqual(abusive_books_in_order(make(ONE_FIFTH)), [])
        self.assertEqual(abusive_books_in_order([]), [])


class CoverageTest(unittest.TestCase):
    def test_examples(self):
        short_middle = make({"ann": [300, 330, 970]})
        self.assertEqual(abusive_books_by_users(short_middle), [])
        self.assertEqual(abusive_books_by_coverage(short_middle, 30), ["B1"])
        ends_only = make({"ann": [0, 30, 60, 950, 980]})
        self.assertEqual(abusive_books_by_users(ends_only), ["B1"])
        self.assertEqual(abusive_books_by_coverage(ends_only, 30), [])

    def test_exactly_ten_percent(self):
        self.assertEqual(
            abusive_books_by_coverage(make({"ann": [200, 950]}), 50), ["B1"]
        )
        self.assertEqual(
            abusive_books_by_coverage(make({"ann": [200, 250, 999]}), 50), []
        )

    def test_overlap_counts_once(self):
        # 200 to 260 and 950 to 990 make exactly 100 seconds.
        events = make({"ann": [220, 200, 210, 200, 950]})
        self.assertEqual(abusive_books_by_coverage(events, 40), ["B1"])
        self.assertEqual(
            abusive_books_by_coverage(events + make({"ann": [221]}), 40), []
        )

    def test_cut_at_the_end(self):
        self.assertEqual(
            abusive_books_by_coverage(make({"ann": [950]}), 5000), ["B1"]
        )

    def test_needs_the_end(self):
        self.assertEqual(abusive_books_by_coverage(make({"ann": [949]}), 1), [])
        self.assertEqual(abusive_books_by_coverage(make(ONE_FIFTH), 1), [])
        self.assertEqual(abusive_books_by_coverage([], 1), [])


class MonitorTest(unittest.TestCase):
    def test_answer_changes_over_time(self):
        monitor = AbuseMonitor()
        self.assertFalse(monitor.is_abusive("B1"))
        self.assertEqual(monitor.abusive_books(), [])
        monitor.add("ann", "B1", 960, 1000)
        self.assertTrue(monitor.is_abusive("B1"))
        for user in ("bob", "cal", "dee"):
            monitor.add(user, "B1", 5, 1000)
        self.assertTrue(monitor.is_abusive("B1"))  # 1 of 4
        monitor.add("eve", "B1", 5, 1000)
        self.assertFalse(monitor.is_abusive("B1"))  # 1 of 5
        monitor.add("eve", "B1", 950, 1000)
        self.assertEqual(monitor.abusive_books(), ["B1"])  # 2 of 5
        monitor.add("ann", "B1", 500, 1000)
        monitor.add("ann", "B1", 500, 1000)
        self.assertEqual(monitor.abusive_books(), [])  # 1 of 5
        monitor.add("ann", "B1", 990, 1000)
        self.assertFalse(monitor.is_abusive("B1"))

    def test_bad_event_changes_nothing(self):
        monitor = AbuseMonitor()
        for user in ("ann", "bob", "cal", "dee"):
            monitor.add(user, "B1", 960 if user == "ann" else 5, 1000)
        for bad in (("eve", "B1", 5, 999), ("eve", "B1", 1001, 1000)):
            with self.assertRaises(ValueError):
                monitor.add(*bad)
        self.assertTrue(monitor.is_abusive("B1"))  # still 1 of 4
        with self.assertRaises(ValueError):
            monitor.add("ann", "B2", 11, 10)
        monitor.add("ann", "B2", 20, 20)  # B2 has no stored duration yet
        self.assertEqual(monitor.abusive_books(), ["B1", "B2"])


class InvalidInputTest(unittest.TestCase):
    def test_bad_events(self):
        bad_lists = [
            [("", "B1", 1, 10)],
            [(7, "B1", 1, 10)],
            [("ann", "", 1, 10)],
            [("ann", 7, 1, 10)],
            [("ann", ["B1"], 1, 10)],
            [(["ann"], "B1", 1, 10)],
            [(None, None, 1, 10)],
            [("ann", "B1", -1, 10)],
            [("ann", "B1", 11, 10)],
            [("ann", "B1", 0, 0)],
            [("ann", "B1", 0, -5)],
            [("ann", "B1", 1.0, 10)],
            [("ann", "B1", 1, 10.0)],
            [("ann", "B1", True, 10)],
            [("ann", "B1", 1, True)],
            [("ann", "B1", 1, 10), ("bob", "B1", 1, 11)],
        ]
        functions = [
            abusive_books,
            abusive_books_in_order,
            lambda events: abusive_books_by_coverage(events, 5),
            monitored,
        ]
        for events in bad_lists:
            for number, function in enumerate(functions):
                with self.subTest(events=events, function=number):
                    with self.assertRaises(ValueError):
                        function(events)

    def test_bad_settings(self):
        for bad in (0, -1, 1.5, True, "2"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    abusive_books_by_users([], bad)
                with self.assertRaises(ValueError):
                    AbuseMonitor(bad)
                with self.assertRaises(ValueError):
                    abusive_books_by_coverage([], bad)


def brute_events(events, start=10, last=5, limit=20, dedupe=False):
    """For every event, rescan all earlier events. Return (flagged, counts)."""
    kept = []
    for event in events:
        if not dedupe or event not in kept:
            kept.append(event)
    counts = {}
    for index, (user, book, position, duration) in enumerate(kept):
        abusive = Fraction(position, duration) >= Fraction(100 - last, 100)
        for other_user, other_book, earlier, _ in kept[:index]:
            if (other_user, other_book) == (user, book):
                if Fraction(earlier, duration) >= Fraction(start, 100):
                    abusive = False
        bad, total = counts.get(book, (0, 0))
        counts[book] = (bad + abusive, total + 1)
    flagged = sorted(
        book
        for book, (bad, total) in counts.items()
        if Fraction(bad, total) > Fraction(limit, 100)
    )
    return flagged, counts


class EventRuleTest(unittest.TestCase):
    def test_source_example_steady_listener(self):
        events = [("u1", "b1", 0, 120), ("u1", "b1", 60, 120)]
        self.assertEqual(abusive_books(events), [])

    def test_source_example_jump(self):
        monitor = EventMonitor()
        monitor.add("u2", "b1", 115, 120)
        self.assertEqual(monitor.counts("b1"), (1, 1))

    def test_source_example_two_of_five(self):
        events = [
            ("u1", "b1", 0, 120),
            ("u1", "b1", 60, 120),
            ("u2", "b1", 115, 120),
            ("u1", "b1", 61, 120),
            ("u3", "b1", 115, 120),
        ]
        monitor = EventMonitor()
        for event in events:
            monitor.add(*event)
        self.assertEqual(monitor.counts("b1"), (2, 5))
        self.assertEqual(monitor.abusive_books(), ["b1"])
        self.assertEqual(abusive_books(iter(events)), ["b1"])

    def test_exactly_twenty_percent(self):
        events = make({"ann": [960], "bob": [10, 11, 12, 13]})
        self.assertEqual(abusive_books(events), [])
        self.assertEqual(abusive_books(events[:-1]), ["B1"])  # 1 of 4

    def test_events_and_users_disagree(self):
        events = make({"ann": [960], "bob": list(range(10))})
        self.assertEqual(abusive_books(events), [])  # 1 of 11 events
        self.assertEqual(abusive_books_by_users(events), ["B1"])  # 1 of 2 users

    def test_exactly_ten_percent_counts_as_reached(self):
        self.assertEqual(abusive_books(make({"ann": [100, 950]})), [])
        self.assertEqual(abusive_books(make({"ann": [99, 950]})), ["B1"])

    def test_exact_end_limit(self):
        self.assertEqual(abusive_books(make({"ann": [950]})), ["B1"])
        self.assertEqual(abusive_books(make({"ann": [949]})), [])
        self.assertEqual(abusive_books(make({"ann": [29]}, duration=30)), ["B1"])
        self.assertEqual(abusive_books(make({"ann": [28]}, duration=30)), [])

    def test_order_matters(self):
        self.assertEqual(abusive_books(make({"ann": [960, 500]})), ["B1"])
        self.assertEqual(abusive_books(make({"ann": [500, 960]})), [])

    def test_a_second_jump_is_not_abusive(self):
        monitor = EventMonitor()
        for _ in range(3):
            monitor.add("ann", "B1", 960, 1000)
        self.assertEqual(monitor.counts("B1"), (1, 3))

    def test_history_is_per_user_and_book(self):
        events = make({"ann": [500]}, "one") + make({"ann": [960]}, "two")
        self.assertEqual(abusive_books(events), ["two"])
        events = make({"bob": [500], "ann": [960]}, "one")
        self.assertEqual(abusive_books(events), ["one"])

    def test_changed_thresholds(self):
        events = make({"ann": [900]})
        self.assertEqual(abusive_books(events), [])
        self.assertEqual(abusive_books(events, last_percent=10), ["B1"])
        self.assertEqual(
            abusive_books(make({"ann": [899]}), last_percent=10), []
        )
        quarter = make({"ann": [960], "bob": [1, 2, 3]})  # 1 of 4
        self.assertEqual(abusive_books(quarter), ["B1"])
        self.assertEqual(abusive_books(quarter, limit_percent=25), [])
        self.assertEqual(abusive_books(quarter, limit_percent=24), ["B1"])
        jump = make({"ann": [200, 950]})
        self.assertEqual(abusive_books(jump), [])
        self.assertEqual(abusive_books(jump, start_percent=30), ["B1"])

    def test_zero_and_full_thresholds(self):
        events = make({"ann": [960, 960]})
        monitor = EventMonitor(start_percent=0)
        for event in events:
            monitor.add(*event)
        self.assertEqual(monitor.counts("B1"), (1, 2))
        self.assertEqual(abusive_books(events, limit_percent=100), [])
        self.assertEqual(
            abusive_books(make({"ann": [1000]}), last_percent=0), ["B1"]
        )
        self.assertEqual(
            abusive_books(make({"ann": [999]}), last_percent=0), []
        )

    def test_dedupe(self):
        events = make({"ann": [960], "bob": [5] * 20})
        self.assertEqual(abusive_books(events), [])  # 1 of 21
        self.assertEqual(abusive_books(events, dedupe=True), ["B1"])  # 1 of 2
        monitor = EventMonitor(dedupe=True)
        for event in make({"ann": [960, 960], "bob": [960]}):
            monitor.add(*event)
        self.assertEqual(monitor.counts("B1"), (2, 2))

    def test_unknown_and_empty(self):
        monitor = EventMonitor()
        self.assertEqual(monitor.counts("nope"), (0, 0))
        self.assertFalse(monitor.is_abusive("nope"))
        self.assertEqual(monitor.abusive_books(), [])
        self.assertEqual(abusive_books([]), [])

    def test_bad_event_changes_nothing(self):
        monitor = EventMonitor()
        monitor.add("ann", "B1", 960, 1000)
        for bad in (
            ("bob", "B1", 5, 999),
            ("bob", "B1", 1001, 1000),
            ("", "B1", 5, 1000),
            ("bob", "B1", True, 1000),
        ):
            with self.assertRaises(ValueError):
                monitor.add(*bad)
        self.assertEqual(monitor.counts("B1"), (1, 1))

    def test_bad_thresholds(self):
        for name in ("start_percent", "last_percent", "limit_percent"):
            for bad in (-1, 101, 5.0, True, "5"):
                with self.subTest(name=name, bad=bad):
                    with self.assertRaises(ValueError):
                        abusive_books([], **{name: bad})
                    with self.assertRaises(ValueError):
                        EventMonitor(**{name: bad})

    def test_many_threads_give_the_same_counts(self):
        books = [f"b{i}" for i in range(5)]

        def stream(worker):
            events = []
            for i in range(400):
                user = f"w{worker}u{i}"
                book = books[i % 5]
                events.append((user, book, 990 if i % 3 == 0 else 20, 1000))
                events.append((user, book, 991, 1000))
            return events

        monitor = EventMonitor()

        def run(worker):
            for event in stream(worker):
                monitor.add(*event)

        threads = [threading.Thread(target=run, args=(w,)) for w in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        everything = [event for w in range(6) for event in stream(w)]
        serial = EventMonitor()
        for event in everything:
            serial.add(*event)
        for book in books:
            self.assertEqual(monitor.counts(book), serial.counts(book))
        self.assertEqual(monitor.abusive_books(), serial.abusive_books())

    def test_against_brute_force(self):
        rng = random.Random(1190)
        found = 0
        for _ in range(600):
            durations = {b: rng.choice([1, 7, 20, 30, 40, 100]) for b in "xyz"}
            events = []
            for _ in range(rng.randint(0, 30)):
                book = rng.choice("xyz")
                d = durations[book]
                low, high = rng.choice([(0, d), (0, d // 10), (d * 9 // 10, d)])
                user = "u" + str(rng.randint(1, 5))
                events.append((user, book, rng.randint(low, high), d))
            start, last, limit = 10, 5, 20
            if rng.random() < 0.5:
                start = rng.choice([0, 10, 30, 100])
                last = rng.choice([0, 5, 10, 95, 100])
                limit = rng.choice([0, 20, 25, 50, 100])
            dedupe = rng.random() < 0.5
            flagged, counts = brute_events(events, start, last, limit, dedupe)
            found += bool(flagged)
            monitor = EventMonitor(
                start_percent=start,
                last_percent=last,
                limit_percent=limit,
                dedupe=dedupe,
            )
            for event in events:
                monitor.add(*event)
            self.assertEqual(monitor.abusive_books(), flagged)
            for book in "xyz":
                self.assertEqual(monitor.counts(book), counts.get(book, (0, 0)))
                self.assertEqual(monitor.is_abusive(book), book in flagged)
        self.assertGreater(found, 100)


class AdversarialTest(unittest.TestCase):
    def test_dedupe_is_per_book_and_per_user(self):
        events = [
            ("ann", "B1", 960, 1000),
            ("ann", "B2", 960, 1000),
            ("bob", "B1", 960, 1000),
        ]
        monitor = EventMonitor(dedupe=True)
        for event in events + events:
            monitor.add(*event)
        self.assertEqual(monitor.counts("B1"), (2, 2))
        self.assertEqual(monitor.counts("B2"), (1, 1))

    def test_non_ascii_names_stay_separate(self):
        # Three different user names, and book names in Python string order.
        events = [
            ("1", "\u0662", 500, 1000),
            ("\u0661", "\u0662", 960, 1000),
            ("\uff11", "\u0662", 960, 1000),
            ("1", "a", 960, 1000),
        ]
        self.assertEqual(abusive_books(events), ["a", "\u0662"])
        self.assertEqual(abusive_books_by_users(events), ["a", "\u0662"])


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(119)
        found = 0
        for _ in range(1500):
            durations = {b: rng.choice([1, 7, 20, 30, 40, 100]) for b in "xyz"}
            events = []
            for _ in range(rng.randint(0, 30)):
                book = rng.choice("xyz")
                d = durations[book]
                low, high = rng.choice(
                    [(0, d), (0, d // 10 + 1), (0, d // 10), (d * 9 // 10, d)]
                )
                user = "u" + str(rng.randint(1, 7))
                events.append((user, book, rng.randint(low, high), d))
            smallest = rng.randint(1, 4)
            sample = rng.randint(1, 6)
            expected = brute(events, base_rule, smallest)
            found += bool(expected)
            self.assertEqual(abusive_books_by_users(events, smallest), expected)
            self.assertEqual(
                abusive_books_in_order(events), brute(events, order_rule)
            )
            self.assertEqual(
                abusive_books_by_coverage(events, sample),
                brute(events, coverage_rule(sample)),
            )
            monitor = AbuseMonitor(smallest)
            for event in events:
                monitor.add(*event)
            self.assertEqual(monitor.abusive_books(), expected)
        self.assertGreater(found, 100)

    def test_monitor_after_every_event(self):
        rng = random.Random(911)
        for _ in range(60):
            monitor = AbuseMonitor()
            events = []
            for _ in range(25):
                events.append(
                    (rng.choice("abcdef"), rng.choice("xy"),
                     rng.choice([0, 2, 3, 18, 19, 20]), 20)
                )
                monitor.add(*events[-1])
                expected = brute(events, base_rule)
                self.assertEqual(monitor.abusive_books(), expected)
                for book in "xy":
                    self.assertEqual(monitor.is_abusive(book), book in expected)


if __name__ == "__main__":
    unittest.main()
