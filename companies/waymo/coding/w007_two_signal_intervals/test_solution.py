"""Tests for w007. They use only the public names of the module `solution`."""

import random
import unittest

from solution import (
    SignalConditionQuery,
    SignalHistory,
    both_on,
    either_on,
    intervals_for_signals,
    keep_long_intervals,
    solve_text,
)

A = [(1, 1), (5, 0), (10, 1)]
B = [(2, 1), (6, 0), (8, 1)]
EXAMPLE_TEXT = "3 3\n1 1\n5 0\n10 1\n2 1\n6 0\n8 1\n0 12\n"


def run(events_a, events_b, start, end, condition=None):
    a, b = SignalHistory(events_a), SignalHistory(events_b)
    if condition is None:
        return SignalConditionQuery(a, b).intervals(start, end)
    return SignalConditionQuery(a, b, condition).intervals(start, end)


def brute_value(events, t):
    value = 0
    for timestamp, new_value in events:
        if timestamp <= t:
            value = new_value
    return value


def brute_intervals(all_events, condition, start, end):
    """Check every unit of time, which is exact because all times are integers."""
    result = []
    for t in range(start, end):
        if condition(tuple(brute_value(events, t) for events in all_events)):
            if result and result[-1][1] == t:
                result[-1] = (result[-1][0], t + 1)
            else:
                result.append((t, t + 1))
    return result


def random_events(rng, horizon):
    times = sorted(rng.sample(range(horizon), rng.randint(0, min(8, horizon))))
    return [(t, rng.randint(0, 1)) for t in times]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(run(A, B, 0, 12), [(2, 5), (10, 12)])

    def test_source_example_as_text(self):
        self.assertEqual(solve_text(EXAMPLE_TEXT).split("\n"), ["2", "2 5", "10 12"])

    def test_repeated_value_does_not_split(self):
        self.assertEqual(run([(0, 1), (4, 1)], [(0, 1)], 2, 9), [(2, 9)])

    def test_handover_at_one_moment(self):
        self.assertEqual(run([(0, 1), (5, 0)], [(5, 1)], 0, 10), [])

    def test_either_variant(self):
        self.assertEqual(run(A, B, 0, 12, either_on), [(1, 6), (8, 12)])


class EdgeTests(unittest.TestCase):
    def test_conditions(self):
        pairs = [(0, 0), (0, 1), (1, 0), (1, 1)]
        self.assertEqual([both_on(*p) for p in pairs], [False, False, False, True])
        self.assertEqual([either_on(*p) for p in pairs], [False, True, True, True])

    def test_no_events(self):
        self.assertEqual(run([], [], 0, 10), [])
        self.assertEqual(run([(0, 1)], [], 0, 10), [])
        self.assertEqual(run([], [(0, 1)], 0, 10), [])

    def test_empty_range(self):
        self.assertEqual(run([(0, 1)], [(0, 1)], 5, 5), [])
        self.assertEqual(run([(5, 1)], [(5, 1)], 5, 5), [])

    def test_already_true_at_start_and_still_true_at_end(self):
        self.assertEqual(run([(0, 1)], [(1, 1)], 3, 8), [(3, 8)])

    def test_event_exactly_at_start_counts(self):
        self.assertEqual(run([(3, 1)], [(0, 1)], 3, 8), [(3, 8)])
        self.assertEqual(run([(0, 1), (3, 0)], [(0, 1)], 3, 8), [])

    def test_event_exactly_at_end_is_ignored(self):
        self.assertEqual(run([(8, 1)], [(0, 1)], 3, 8), [])
        self.assertEqual(run([(0, 1), (8, 0)], [(0, 1)], 3, 8), [(3, 8)])

    def test_all_events_after_the_range(self):
        self.assertEqual(run([(20, 1)], [(30, 1)], 0, 10), [])

    def test_both_change_together(self):
        self.assertEqual(run([(2, 1), (6, 0)], [(2, 1), (6, 0)], 0, 9), [(2, 6)])

    def test_either_handover_is_one_interval(self):
        self.assertEqual(run([(0, 1), (5, 0)], [(5, 1)], 0, 10, either_on), [(0, 10)])

    def test_one_unit_gap_stays_a_gap(self):
        self.assertEqual(
            run([(0, 1), (4, 0), (5, 1)], [(0, 1)], 0, 9), [(0, 4), (5, 9)]
        )

    def test_condition_true_when_both_are_off(self):
        got = run([(3, 1), (5, 0)], [], 0, 9, lambda a, b: a == 0 and b == 0)
        self.assertEqual(got, [(0, 3), (5, 9)])

    def test_condition_arguments_keep_their_order(self):
        got = run([(1, 1)], [(4, 1)], 0, 9, lambda a, b: a == 1 and b == 0)
        self.assertEqual(got, [(1, 4)])

    def test_query_can_repeat_and_see_new_events(self):
        a, b = SignalHistory([(0, 1)]), SignalHistory([(0, 1)])
        query = SignalConditionQuery(a, b)
        self.assertEqual(query.intervals(0, 10), [(0, 10)])
        self.assertEqual(query.intervals(0, 10), [(0, 10)])
        b.add_event(6, 0)
        self.assertEqual(query.intervals(0, 10), [(0, 6)])

    def test_repeated_zeros_and_events_on_both_edges(self):
        # Repeated 0 events must not open or close anything.
        self.assertEqual(run([(0, 0), (2, 0), (4, 1), (6, 1), (8, 0), (9, 0)], [(0, 1)], 0, 12), [(4, 8)])
        # Both signals change exactly at start and exactly at end.
        both = [(0, 0), (3, 1), (7, 0)]
        self.assertEqual(run(both, both, 3, 7), [(3, 7)])
        self.assertEqual(run(both, both, 7, 9), [])

    def test_one_history_used_for_both_signals(self):
        history = SignalHistory([(1, 1), (4, 0), (6, 1)])
        self.assertEqual(SignalConditionQuery(history, history).intervals(0, 9), [(1, 4), (6, 9)])

    def test_adjacent_queries_join_to_the_full_answer(self):
        # Splitting the range may cut an interval, but it must not lose or add time.
        for cut in range(13):
            pieces = run(A, B, 0, cut) + run(A, B, cut, 12)
            covered = [t for left, right in pieces for t in range(left, right)]
            self.assertEqual(covered, [2, 3, 4, 10, 11])

    def test_large_times(self):
        self.assertEqual(run([(0, 1)], [(999_999_999, 1)], 0, 10**9), [(999_999_999, 10**9)])


class HistoryTests(unittest.TestCase):
    def test_value_at(self):
        history = SignalHistory([(3, 1), (7, 0)])
        self.assertEqual([history.value_at(t) for t in (0, 2, 3, 6, 7, 99)], [0, 0, 1, 1, 0, 0])

    def test_value_before_first_event_is_zero(self):
        # The last value is 1, so a stray index of -1 would show up here.
        self.assertEqual(SignalHistory([(3, 1)]).value_at(2), 0)
        self.assertEqual(SignalHistory().value_at(0), 0)

    def test_events_after_is_strict(self):
        history = SignalHistory([(3, 1), (7, 0), (9, 1)])
        self.assertEqual(list(history.events_after(3)), [(7, 0), (9, 1)])
        self.assertEqual(list(history.events_after(2)), [(3, 1), (7, 0), (9, 1)])
        self.assertEqual(list(history.events_after(9)), [])


class ValidationTests(unittest.TestCase):
    def test_bad_events(self):
        bad_lists = (
            [(1, 2)],
            [(1, -1)],
            [(1, True)],
            [(-1, 1)],
            [(1.5, 1)],
            [(True, 1)],
            [(4, 1), (4, 0)],
            [(4, 1), (3, 0)],
        )
        for events in bad_lists:
            with self.subTest(events=events), self.assertRaises(ValueError):
                SignalHistory(events)

    def test_rejected_event_leaves_history_unchanged(self):
        history = SignalHistory([(4, 1)])
        with self.assertRaises(ValueError):
            history.add_event(4, 0)
        with self.assertRaises(ValueError):
            history.add_event(6, 2)
        history.add_event(5, 0)
        self.assertEqual(list(history.events_after(0)), [(4, 1), (5, 0)])

    def test_bad_times(self):
        query = SignalConditionQuery(SignalHistory(), SignalHistory())
        for start, end in ((5, 4), (-1, 4), (0, 2.5)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                query.intervals(start, end)
        with self.assertRaises(ValueError):
            SignalHistory([(3, 1)]).value_at(-1)
        with self.assertRaises(ValueError):
            SignalHistory([(3, 1)]).events_after(-1)

    def test_text_without_result_or_events(self):
        self.assertEqual(solve_text("0 0\n0 5"), "0")
        self.assertEqual(solve_text("1 0\n0 1\n0 5\n"), "0")

    def test_text_assigns_events_to_the_right_signal(self):
        # Reading the B line as an A event would raise or change the answer.
        self.assertEqual(solve_text("2 1\n0 1\n6 0\n4 1\n0 9"), "1\n4 6")

    def test_bad_text(self):
        bad_texts = (
            "",
            "0",
            "0 0",
            "0 0\n0",
            "1 0\n0 5",
            "0 0\n0 5 6 7",
            "0 0\n5 4",
            "0 0\n-1 4",
            "0 0\n0 1_0",
            "0 0\n0 \u0665",
            "1 0\n3 2\n0 5",
        )
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)


class FollowUpTests(unittest.TestCase):
    def test_three_signals(self):
        signals = [SignalHistory(e) for e in ([(0, 1), (6, 0)], [(2, 1)], [(4, 1), (9, 0)])]
        self.assertEqual(intervals_for_signals(signals, all, 0, 10), [(4, 6)])
        self.assertEqual(
            intervals_for_signals(signals, lambda v: sum(v) >= 2, 0, 10), [(2, 9)]
        )

    def test_signals_edges(self):
        one = SignalHistory([(3, 1)])
        self.assertEqual(intervals_for_signals([one], all, 3, 8), [(3, 8)])
        self.assertEqual(intervals_for_signals([one], all, 5, 5), [])
        with self.assertRaises(ValueError):
            intervals_for_signals([], all, 0, 5)
        with self.assertRaises(ValueError):
            intervals_for_signals([one], all, 5, 4)

    def test_keep_long(self):
        self.assertEqual(keep_long_intervals([(0, 2), (4, 7), (9, 13)], 3), [(4, 7), (9, 13)])
        self.assertEqual(keep_long_intervals([(0, 2)], 0), [(0, 2)])
        self.assertEqual(keep_long_intervals([], 3), [])
        with self.assertRaises(ValueError):
            keep_long_intervals([(0, 2)], -1)


class RandomTests(unittest.TestCase):
    def test_two_signals_against_brute_force(self):
        rng = random.Random(7)
        conditions = [
            both_on,
            either_on,
            lambda a, b: a != b,
            lambda a, b: a == 0 and b == 0,
            lambda a, b: a == 1 and b == 0,
        ]
        for _ in range(3000):
            horizon = rng.randint(1, 16)
            ea, eb = random_events(rng, horizon), random_events(rng, horizon)
            start = rng.randint(0, horizon)
            end = rng.randint(start, horizon + 3)
            condition = rng.choice(conditions)
            expected = brute_intervals([ea, eb], lambda v: condition(*v), start, end)
            self.assertEqual(run(ea, eb, start, end, condition), expected, (ea, eb, start, end))

    def test_many_signals_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(1000):
            horizon = rng.randint(1, 14)
            lists = [random_events(rng, horizon) for _ in range(rng.randint(1, 5))]
            need = rng.randint(0, len(lists))
            start = rng.randint(0, horizon)
            end = rng.randint(start, horizon + 3)

            def condition(values):
                return sum(values) >= need

            got = intervals_for_signals([SignalHistory(e) for e in lists], condition, start, end)
            self.assertEqual(got, brute_intervals(lists, condition, start, end), (lists, need))

    def test_full_size_input(self):
        n = 200_000
        ea = [(4 * i, 1 - i % 2) for i in range(n)]  # on during [8k, 8k + 4)
        eb = [(4 * i + 2, 1 - i % 2) for i in range(n)]  # on during [8k + 2, 8k + 6)
        got = run(ea, eb, 0, 10**9)
        self.assertEqual(got, [(8 * k + 2, 8 * k + 4) for k in range(n // 2)])


if __name__ == "__main__":
    unittest.main()
