"""Tests for g012. Run with: practicebank test g012 --target solution"""

import random
import unittest
from typing import List, Tuple

from solution import (
    BoundedRobotFilter,
    OutOfOrderLogger,
    RobotStatusFilter,
    filter_stream,
    process_logger_input,
)


def brute_robot(events: List[Tuple[int, str]], window: int, strict: bool) -> List[bool]:
    """Scan every earlier displayed event and take the latest display of the same message."""
    shown: List[Tuple[int, str]] = []
    out = []
    for t, m in events:
        prior = [s for s, mm in shown if mm == m]
        ok = True
        if prior:
            gap = t - max(prior)
            ok = gap > window if strict else gap >= window
        out.append(ok)
        if ok:
            shown.append((t, m))
    return out


def brute_logger(calls: List[Tuple[int, str]], window: int) -> List[bool]:
    """Scan every earlier allowed call for a record in [t - window, t]."""
    allowed: List[Tuple[int, str]] = []
    out = []
    for t, m in calls:
        ok = not any(mm == m and t - window <= s <= t for s, mm in allowed)
        out.append(ok)
        if ok:
            allowed.append((t, m))
    return out


class TestRobotExamples(unittest.TestCase):
    def test_solar_panel_example(self):
        msg = "solar panel activated"
        self.assertEqual(filter_stream([(10, msg), (13, msg), (21, msg)]), [True, False, True])

    def test_hidden_duplicate_does_not_reset(self):
        # Arrivals every 3 seconds. Updating on arrival would hide all after the first.
        events = [(t, "x") for t in range(0, 31, 3)]
        got = filter_stream(events)
        self.assertEqual([t for (t, _), ok in zip(events, got) if ok], [0, 12, 24])

    def test_interleaved_and_boundary(self):
        events = [(1, "a"), (2, "b"), (3, "a"), (11, "a")]
        self.assertEqual(filter_stream(events), [True, True, False, True])
        self.assertEqual(filter_stream(events, block_boundary=True), [True, True, False, False])

    def test_inside_on_outside_boundary(self):
        for strict, expect in ((False, [True, False, True]), (True, [True, False, False])):
            f = RobotStatusFilter(block_boundary=strict)
            self.assertEqual([f.should_show(0, "m"), f.should_show(9, "m"), f.should_show(10, "m")], expect)
        f = RobotStatusFilter(block_boundary=True)
        self.assertEqual([f.should_show(0, "m"), f.should_show(11, "m")], [True, True])

    def test_empty_and_single(self):
        self.assertEqual(filter_stream([]), [])
        self.assertEqual(filter_stream([(5, "only")]), [True])

    def test_same_time_duplicate(self):
        self.assertEqual(filter_stream([(4, "a"), (4, "a"), (4, "b")]), [True, False, True])

    def test_large_values(self):
        big = 10**9
        self.assertEqual(filter_stream([(big - 10, "a"), (big - 1, "a"), (big, "a")]), [True, False, True])

    def test_out_of_order_rejected(self):
        f = RobotStatusFilter()
        f.should_show(5, "a")
        with self.assertRaises(ValueError):
            f.should_show(4, "a")


class TestBoundedFilter(unittest.TestCase):
    def test_memory_shrinks(self):
        f = BoundedRobotFilter()
        for i in range(100):
            f.should_show(0, f"m{i}")
        self.assertEqual(f.tracked_messages(), 100)
        f.should_show(50, "new")
        self.assertEqual(f.tracked_messages(), 1)

    def test_eviction_keeps_latest_display(self):
        f = BoundedRobotFilter()
        self.assertTrue(f.should_show(0, "a"))
        self.assertTrue(f.should_show(10, "a"))
        # Popping (0, a) must not delete the newer display at 10.
        self.assertFalse(f.should_show(15, "a"))


class TestLogger(unittest.TestCase):
    def test_out_of_order_example(self):
        lg = OutOfOrderLogger()
        self.assertTrue(lg.shouldPrintMessage(12, "foo"))
        self.assertTrue(lg.shouldPrintMessage(10, "foo"))

    def test_past_window_blocks(self):
        lg = OutOfOrderLogger()
        self.assertTrue(lg.should_print_message(10, "foo"))
        self.assertFalse(lg.should_print_message(12, "foo"))
        self.assertFalse(lg.should_print_message(20, "foo"))  # 10 is in [10, 20)
        self.assertTrue(lg.should_print_message(21, "foo"))

    def test_equal_timestamp_first_wins(self):
        lg = OutOfOrderLogger()
        self.assertEqual([lg.should_print_message(7, "a") for _ in range(3)], [True, False, False])

    def test_blocked_calls_not_stored(self):
        lg = OutOfOrderLogger()
        self.assertTrue(lg.should_print_message(0, "a"))
        self.assertFalse(lg.should_print_message(9, "a"))
        # 9 was blocked, so it cannot block 15.
        self.assertTrue(lg.should_print_message(15, "a"))

    def test_messages_independent(self):
        lg = OutOfOrderLogger()
        self.assertTrue(lg.should_print_message(1, "a"))
        self.assertTrue(lg.should_print_message(1, "b"))

    def test_large_timestamps(self):
        lg = OutOfOrderLogger()
        self.assertTrue(lg.should_print_message(10**9, "z"))
        self.assertTrue(lg.should_print_message(0, "z"))
        self.assertTrue(lg.should_print_message(10**9 - 5, "z"))  # 10**9 is in its future
        self.assertFalse(lg.should_print_message(10**9 + 3, "z"))

    def test_io_format(self):
        text = "4\n12 foo\n10 foo\n15 foo\n23 foo\n"
        self.assertEqual(process_logger_input(text), "true\ntrue\nfalse\ntrue")
        self.assertEqual(process_logger_input(""), "")


class TestRandomized(unittest.TestCase):
    def test_robot_matches_brute(self):
        rng = random.Random(12)
        for _ in range(300):
            n = rng.randint(0, 40)
            times = sorted(rng.randint(0, 60) for _ in range(n))
            events = [(t, rng.choice("abc")) for t in times]
            for strict in (False, True):
                exp = brute_robot(events, 10, strict)
                self.assertEqual(filter_stream(events, 10, strict), exp)
                bf = BoundedRobotFilter(10, strict)
                self.assertEqual([bf.should_show(t, m) for t, m in events], exp)

    def test_logger_matches_brute(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(0, 40)
            calls = [(rng.randint(0, 60), rng.choice("abc")) for _ in range(n)]
            window = rng.choice([1, 3, 10])
            lg = OutOfOrderLogger(window)
            self.assertEqual([lg.should_print_message(t, m) for t, m in calls], brute_logger(calls, window))

    def test_logger_scale(self):
        rng = random.Random(3)
        lg = OutOfOrderLogger()
        for _ in range(200_000):
            lg.should_print_message(rng.randint(0, 10**9), "m" + str(rng.randint(0, 999)))



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_decreasing_stream_is_fast(self):
        import time
        lg = OutOfOrderLogger()
        t0 = time.perf_counter()
        out = [lg.should_print_message(10**9 - 11 * k, "m") for k in range(200_000)]
        self.assertLess(time.perf_counter() - t0, 3.0)
        self.assertTrue(all(out))

    def test_interleaved_ends_insert_in_middle(self):
        lg = OutOfOrderLogger()
        for k in range(50_000):
            self.assertTrue(lg.should_print_message(11 * k, "m"))
            self.assertTrue(lg.should_print_message(10**9 - 11 * k, "m"))
        stored = lg._allowed["m"].to_list()
        self.assertEqual(stored, sorted(stored))
        self.assertEqual(len(stored), 100_000)
        self.assertFalse(lg.should_print_message(11 * 25_000 + 10, "m"))
        self.assertFalse(lg.should_print_message(11 * 25_000 - 1, "m"))

    def test_logger_brute_one_message_many_records(self):
        # One message with enough records to force many bucket splits.
        rng = random.Random(1212)
        calls = [(rng.randint(0, 40_000), "x") for _ in range(3_000)]
        lg = OutOfOrderLogger()
        got = [lg.should_print_message(t, m) for t, m in calls]
        self.assertEqual(got, brute_logger(calls, 10))

    def test_logger_window_edges(self):
        lg = OutOfOrderLogger()
        self.assertTrue(lg.should_print_message(20, "a"))
        self.assertFalse(lg.should_print_message(30, "a"))  # 20 is in [20, 30]
        self.assertTrue(lg.should_print_message(31, "a"))   # 20 < 21
        self.assertTrue(lg.should_print_message(9, "a"))    # later records never block
        self.assertFalse(lg.should_print_message(19, "a"))  # 9 is in [9, 19]

if __name__ == "__main__":
    unittest.main()
