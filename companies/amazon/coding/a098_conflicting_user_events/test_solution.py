import random
import time
import unittest

from solution import (
    ConflictMonitor,
    count_conflicts,
    events_in_conflict,
    find_conflicts,
    has_conflict,
    users_with_conflicts,
)

EXAMPLE = [
    ("ana", "us", 100),
    ("ana", "eu", 105),
    ("ana", "eu", 110),
    ("bo", "us", 103),
    ("ana", "ap", 112),
    ("bo", "us", 104),
]


def brute_force(events, threshold):
    """Check the three rules on every pair."""
    return [
        (i, j)
        for i in range(len(events))
        for j in range(i + 1, len(events))
        if events[i][0] == events[j][0]
        and events[i][1] != events[j][1]
        and abs(events[i][2] - events[j][2]) < threshold
    ]


class CheckAll(unittest.TestCase):
    def check(self, events, threshold, expected):
        """Check all five batch functions against one expected list of pairs."""
        # Sorting a list (not a set) also catches repeated pairs.
        self.assertEqual(sorted(find_conflicts(events, threshold)), sorted(expected))
        self.assertEqual(count_conflicts(events, threshold), len(expected))
        self.assertIs(has_conflict(events, threshold), bool(expected))
        self.assertEqual(
            users_with_conflicts(events, threshold), {events[i][0] for i, _ in expected}
        )
        self.assertEqual(
            events_in_conflict(events, threshold), {i for pair in expected for i in pair}
        )


class TestExamples(CheckAll):
    def test_example_1(self):
        self.check(EXAMPLE, 10, [(0, 1), (1, 4), (2, 4)])

    def test_example_2_unsorted(self):
        events = [("ana", "eu", 20), ("ana", "us", 3), ("ana", "us", 17)]
        self.check(events, 5, [(0, 2)])

    def test_example_3_equal_timestamps(self):
        events = [("ana", "eu", 7), ("ana", "us", 7)]
        self.check(events, 1, [(0, 1)])
        self.check(events, 0, [])

    def test_example_4_region_rule_and_window(self):
        events = [("ana", "us", 0), ("ana", "us", 1), ("bo", "us", 50), ("bo", "eu", 55)]
        self.check(events, 10, [(2, 3)])
        self.check(events, 5, [])


class TestEdges(CheckAll):
    def test_empty_and_single(self):
        self.check([], 5, [])
        self.check([("ana", "eu", 1)], 5, [])

    def test_boundary_is_strict(self):
        events = [("ana", "eu", 0), ("ana", "us", 10)]
        self.check(events, 10, [])
        self.check(events, 11, [(0, 1)])

    def test_different_users_never_conflict(self):
        self.check([("ana", "eu", 1), ("bo", "us", 1)], 100, [])

    def test_names_are_case_sensitive(self):
        self.check([("ana", "eu", 1), ("Ana", "us", 1)], 5, [])
        self.check([("ana", "eu", 1), ("ana", "EU", 1)], 5, [(0, 1)])

    def test_pair_that_is_not_adjacent_in_time(self):
        events = [("ana", "eu", 1), ("ana", "eu", 2), ("ana", "us", 3)]
        self.check(events, 10, [(0, 2), (1, 2)])

    def test_same_region_event_between_a_pair(self):
        events = [("ana", "eu", 1), ("ana", "us", 2), ("ana", "eu", 3)]
        self.check(events, 10, [(0, 1), (1, 2)])

    def test_identical_events(self):
        events = [("ana", "eu", 1), ("ana", "eu", 1), ("ana", "us", 1)]
        self.check(events, 1, [(0, 2), (1, 2)])

    def test_negative_timestamps(self):
        self.check([("ana", "us", 2), ("ana", "eu", -2)], 5, [(0, 1)])
        self.check([("ana", "us", 2), ("ana", "eu", -2)], 4, [])

    def test_equal_times_mixed_with_an_expired_event(self):
        # Event 3 is exactly K before the two events at time 5.
        events = [("ana", "us", 5), ("ana", "eu", 5), ("ana", "eu", 1), ("ana", "ap", 0)]
        self.check(events, 5, [(0, 1), (0, 2), (2, 3)])

    def test_region_that_empties_and_returns(self):
        events = [("ana", "eu", 0), ("ana", "us", 10), ("ana", "eu", 11), ("ana", "us", 20)]
        self.check(events, 10, [(1, 2), (2, 3)])

    def test_huge_timestamps(self):
        base = 10**30
        events = [("ana", "eu", base), ("ana", "us", base + 7)]
        self.check(events, 7, [])
        self.check(events, 8, [(0, 1)])

    def test_input_is_not_changed(self):
        events = [("ana", "eu", 9), ("ana", "us", 1)]
        copy = list(events)
        find_conflicts(events, 100)
        self.assertEqual(events, copy)


class TestValidation(unittest.TestCase):
    def test_bad_input(self):
        functions = (
            find_conflicts, count_conflicts, users_with_conflicts, events_in_conflict,
            has_conflict,
        )
        good = ("ana", "eu", 1)
        bad_events = [
            ("", "eu", 1), ("ana", "", 1), (None, "eu", 1), ("ana", 3, 1),
            ("ana", "eu", 1.5), ("ana", "eu", "1"), ("ana", "eu", True),
            ("ana", "eu"), ("ana", "eu", 1, 2), "abc",
        ]
        for function in functions:
            for event in bad_events:
                with self.subTest(function=function.__name__, event=event):
                    with self.assertRaises(ValueError):
                        function([good, event], 5)
            for threshold in (-1, 2.5, True, None):
                with self.subTest(function=function.__name__, threshold=threshold):
                    with self.assertRaises(ValueError):
                        function([good], threshold)


class TestMonitor(unittest.TestCase):
    def test_example_1_in_time_order(self):
        monitor = ConflictMonitor(10)
        answers = [sorted(monitor.add(*e)) for e in sorted(EXAMPLE, key=lambda e: e[2])]
        # Arrival order: ana/us/100, bo/us/103, bo/us/104, ana/eu/105,
        # ana/eu/110, ana/ap/112.
        self.assertEqual(answers, [[], [], [], [0], [], [3, 4]])

    def test_boundary_and_zero_threshold(self):
        monitor = ConflictMonitor(10)
        self.assertEqual(monitor.add("ana", "eu", 0), [])
        self.assertEqual(monitor.add("ana", "us", 9), [0])
        self.assertEqual(monitor.add("ana", "ap", 10), [1])
        zero = ConflictMonitor(0)
        self.assertEqual(zero.add("ana", "eu", 5), [])
        self.assertEqual(zero.add("ana", "us", 5), [])

    def test_rejected_events_change_nothing(self):
        monitor = ConflictMonitor(10)
        monitor.add("ana", "eu", 5)
        for bad in (("bo", "us", 4), ("", "us", 99), ("ana", "", 99), ("ana", "us", 9.5)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                monitor.add(*bad)
        self.assertEqual(monitor.add("ana", "us", 6), [0])
        self.assertEqual(monitor.add("ana", "ap", 6), [0, 1])

    def test_bad_threshold(self):
        for threshold in (-1, 1.5, True, None):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                ConflictMonitor(threshold)


class TestRandom(CheckAll):
    def test_against_brute_force(self):
        rng = random.Random(98)
        for _ in range(2500):
            span = rng.choice((3, 10, 40))
            events = [
                (rng.choice("ab"), rng.choice("xyz"), rng.randint(-span, span))
                for _ in range(rng.randint(0, 14))
            ]
            threshold = rng.randint(0, 12)
            self.check(events, threshold, brute_force(events, threshold))

            events.sort(key=lambda event: event[2])
            monitor = ConflictMonitor(threshold)
            streamed = [
                (i, j) for j, event in enumerate(events) for i in monitor.add(*event)
            ]
            self.assertEqual(sorted(streamed), brute_force(events, threshold))


class TestScale(CheckAll):
    """The limits are loose. They fail only code that does far too much work."""

    def timed_check(self, events, threshold, expected):
        start = time.perf_counter()
        self.check(events, threshold, expected)
        monitor = ConflictMonitor(threshold)
        streamed = [(i, j) for j, e in enumerate(events) for i in monitor.add(*e)]
        self.assertEqual(sorted(streamed), sorted(expected))
        self.assertLess(time.perf_counter() - start, 4)

    def test_many_close_events_in_one_region(self):
        n = 30_000
        events = [("ana", "eu", t) for t in range(n)] + [("ana", "us", n)]
        self.timed_check(events, 2 * n, [(i, n) for i in range(n)])

    def test_many_regions_far_apart_in_time(self):
        events = [("ana", f"r{t}", 10 * t) for t in range(30_000)]
        self.timed_check(events, 10, [])

    def test_count_too_large_to_list(self):
        half = 50_000
        events = [("ana", region, 0) for region in ("eu", "us") for _ in range(half)]
        self.assertEqual(count_conflicts(events, 1), half * half)
        self.assertEqual(len(events_in_conflict(events, 1)), 2 * half)


class ReviewTests(CheckAll):
    def test_look_alike_names_stay_apart(self):
        # A composed and a decomposed accent are different strings.
        events = [("jos\u00e9", "eu", 1), ("jose\u0301", "us", 1)]
        self.check(events, 5, [])

    def test_exact_gap_chain_with_list_events(self):
        events = [["ana", "eu", -10], ["ana", "us", -5], ["ana", "eu", 0], ["ana", "us", 5]]
        self.check(events, 5, [])
        self.check(events, 6, [(0, 1), (1, 2), (2, 3)])


if __name__ == "__main__":
    unittest.main()
