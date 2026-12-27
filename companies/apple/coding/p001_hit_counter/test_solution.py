import random
import threading
import unittest

from solution import (
    EventWindow,
    HighRateCounter,
    HitCounter,
    HitCounterAlternative,
    WallClockCounter,
    run_commands,
)


class FakeClock:
    """A clock that the test moves by hand."""

    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


def replay(counter, ops):
    """Apply ("hit", t) and ("get", t) pairs and return the results of the gets."""
    out = []
    for name, t in ops:
        if name == "hit":
            counter.hit(t)
        else:
            out.append(counter.getHits(t))
    return out


def brute_force(ops, window):
    """Keep every timestamp and count the ones inside the inclusive window."""
    seen, out = [], []
    for name, t in ops:
        if name == "hit":
            seen.append(t)
        else:
            out.append(sum(1 for s in seen if t - window + 1 <= s <= t))
    return out


def run_threads(count, work):
    errors = []

    def guarded():
        try:
            work()
        except Exception as exc:  # reported in the main thread below
            errors.append(exc)

    threads = [threading.Thread(target=guarded) for _ in range(count)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    if errors:
        raise errors[0]


class CounterContract:
    """Tests that both timestamped counters must pass."""

    make = None

    def check(self, ops, expected):
        self.assertEqual(replay(self.make(), ops), expected)

    def test_source_example_1(self):
        self.check([("hit", 1), ("hit", 2), ("hit", 3), ("get", 4),
                    ("hit", 300), ("get", 300), ("get", 301)], [3, 4, 3])

    def test_source_example_2(self):
        self.check([("hit", 1)] * 3 + [("get", 1), ("get", 300)], [3, 3])

    def test_source_example_3(self):
        self.check([("hit", 1), ("hit", 2), ("hit", 300), ("get", 300), ("get", 301)], [3, 2])

    def test_source_example_4(self):
        self.check([("hit", 1), ("hit", 1), ("hit", 2),
                    ("get", 2), ("get", 300), ("get", 301)], [3, 3, 1])

    def test_no_hits(self):
        self.check([("get", 1), ("get", 1), ("get", 2 * 10**9)], [0, 0, 0])

    def test_window_edges(self):
        # Age 299 counts, age 300 does not.
        self.check([("hit", 1000), ("get", 1299), ("get", 1300)], [1, 0])

    def test_hits_exactly_one_window_apart(self):
        self.check([("hit", 5), ("hit", 5), ("hit", 305), ("get", 305), ("get", 604), ("get", 605)],
                   [1, 1, 0])

    def test_hit_after_query_in_same_second(self):
        self.check([("hit", 7), ("get", 7), ("hit", 7), ("get", 7)], [1, 2])

    def test_long_gap_and_largest_timestamp(self):
        big = 2 * 10**9
        self.check([("hit", 1), ("hit", big - 300), ("hit", big - 299), ("hit", big), ("get", big)], [2])

    def test_many_hits_in_one_second(self):
        self.check([("hit", 9)] * 50000 + [("get", 308), ("get", 309)], [50000, 0])

    def test_many_shared_remainders(self):
        # 40, 340, 640 and 940 are exactly one window apart, and only the newest may count.
        self.check([("hit", 40), ("hit", 340), ("hit", 340), ("hit", 640), ("get", 640),
                    ("get", 939), ("get", 940), ("hit", 940), ("get", 940)], [1, 1, 0, 1])

    def test_edge_of_first_second(self):
        # The window at second 299 starts before time 1, and no phantom hit may appear.
        self.check([("get", 299), ("get", 300), ("hit", 300), ("get", 599), ("get", 600)],
                   [0, 0, 1, 0])

    def test_rejected_query_does_not_expire_hits(self):
        counter = self.make()
        counter.hit(10)
        for bad in (9, 0, -10**9, 10**9 + 0.5, "\u0663"):
            with self.assertRaises(ValueError):
                counter.getHits(bad)
        self.assertEqual(counter.getHits(309), 1)

    def test_window_of_one_second(self):
        counter = self.make(1)
        self.assertEqual(replay(counter, [("hit", 3), ("hit", 3), ("get", 3), ("get", 4)]), [2, 0])

    def test_bad_timestamps(self):
        for bad in (0, -1, 1.5, "3", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.make().hit(bad)
                with self.assertRaises(ValueError):
                    self.make().getHits(bad)

    def test_time_may_not_go_back(self):
        counter = self.make()
        counter.hit(10)
        with self.assertRaises(ValueError):
            counter.hit(9)
        with self.assertRaises(ValueError):
            counter.getHits(9)
        counter.getHits(20)
        with self.assertRaises(ValueError):
            counter.hit(19)  # a query also moves time forward
        counter.hit(20)
        self.assertEqual(counter.getHits(20), 2)  # the rejected calls changed nothing

    def test_bad_window(self):
        for bad in (0, -5, 2.5, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.make(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(400):
            window = rng.choice([1, 2, 3, 5, 10, 300])
            jumps = [0, 0, 1, 1, 2, window - 1, window, window + 1, 3 * window]
            t, ops = 1, []
            for _ in range(rng.randint(1, 60)):
                t += rng.choice(jumps)
                ops.append((rng.choice(["hit", "hit", "get"]), t))
            with self.subTest(window=window, ops=ops):
                self.assertEqual(replay(self.make(window), ops), brute_force(ops, window))


class TestHitCounter(CounterContract, unittest.TestCase):
    make = staticmethod(lambda *args: HitCounter(*args))


class TestHitCounterAlternative(CounterContract, unittest.TestCase):
    make = staticmethod(lambda *args: HitCounterAlternative(*args))


class TestRunCommands(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(run_commands("5\nhit 1\nhit 2\nhit 300\nget 300\nget 301\n"), [3, 2])

    def test_no_operations_and_blank_lines(self):
        self.assertEqual(run_commands("0"), [])
        self.assertEqual(run_commands("2\n\nhit 4\n  get   4 \n\n"), [1])

    def test_malformed_input(self):
        for bad in ("", "x", "1 2\nhit 1", "2\nhit 1", "1\nhit 1\nget 1", "1\nhit", "1\nhit 1 2",
                    "1\npop 1", "1\nhit -1", "1\nhit +1", "1\nhit 0", "1\nhit 1_0",
                    "1\nhit \u0663", "\u0661\nhit 1", "2\nhit 5\nget 4"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run_commands(bad)


class ClockCounterContract:
    """Tests that both counters without a timestamp argument must pass."""

    make = None

    def test_window_edges(self):
        clock = FakeClock(100.0)
        counter = self.make(clock)
        counter.increment()
        counter.increment()
        self.assertEqual(counter.getValue(), 2)
        clock.now = 399.0
        self.assertEqual(counter.getValue(), 2)
        clock.now = 400.0
        self.assertEqual(counter.getValue(), 0)

    def test_whole_second_rule(self):
        # The hit at 100.9 belongs to second 100, so it leaves at 400.0 with age 299.1.
        clock = FakeClock(100.9)
        counter = self.make(clock)
        counter.increment()
        clock.now = 399.99
        self.assertEqual(counter.getValue(), 1)
        clock.now = 400.0
        self.assertEqual(counter.getValue(), 0)

    def test_clock_starts_at_zero(self):
        counter = self.make(FakeClock(0.0))
        self.assertEqual(counter.getValue(), 0)
        counter.increment()
        self.assertEqual(counter.getValue(), 1)

    def test_clock_step_back_keeps_latest_second(self):
        clock = FakeClock(500.0)
        counter = self.make(clock, 10)
        counter.increment()
        clock.now = 495.0
        counter.increment()  # counted at second 500
        self.assertEqual(counter.getValue(), 2)
        clock.now = 509.0
        self.assertEqual(counter.getValue(), 2)
        clock.now = 510.0
        self.assertEqual(counter.getValue(), 0)

    def test_bad_window(self):
        with self.assertRaises(ValueError):
            self.make(FakeClock(), 0)

    def test_default_clock(self):
        counter = self.make()
        counter.increment()
        self.assertEqual(counter.getValue(), 1)

    def test_no_hit_is_lost_across_threads(self):
        clock = FakeClock(50.0)
        counter = self.make(clock)
        run_threads(12, lambda: [counter.increment() for _ in range(2000)])
        self.assertEqual(counter.getValue(), 24000)
        clock.now = 350.0
        self.assertEqual(counter.getValue(), 0)


class TestWallClockCounter(ClockCounterContract, unittest.TestCase):
    make = staticmethod(lambda *args: WallClockCounter(*args))


class TestHighRateCounter(ClockCounterContract, unittest.TestCase):
    make = staticmethod(lambda *args: HighRateCounter(*args))


class StallingClock:
    """The first reader gets 0.0 but is held up. Every later reader gets 10.0 at once."""

    def __init__(self):
        self.guard = threading.Lock()
        self.calls = 0
        self.first_read = threading.Event()
        self.later_done = threading.Event()

    def __call__(self):
        with self.guard:
            self.calls += 1
            first = self.calls == 1
        if first:
            self.first_read.set()
            self.later_done.wait(0.3)
            return 0.0
        return 10.0


class TestEventWindow(unittest.TestCase):
    def test_order_and_expiry(self):
        clock = FakeClock(0.0)
        log = EventWindow(10, clock)
        self.assertEqual((log.count(), log.events()), (0, []))
        log.record("a")
        clock.now = 4.5
        log.record("b")
        log.record("b")
        self.assertEqual(log.events(), ["a", "b", "b"])
        clock.now = 9.99
        self.assertEqual(log.count(), 3)
        clock.now = 10.0  # an event whose age equals the window is gone
        self.assertEqual(log.count(), 2)
        self.assertEqual(log.events(), ["b", "b"])
        clock.now = 14.5
        self.assertEqual(log.events(), [])

    def test_returned_list_is_a_copy(self):
        log = EventWindow(5, FakeClock())
        log.record(1)
        log.events().clear()
        self.assertEqual(log.count(), 1)

    def test_clock_step_back(self):
        clock = FakeClock(20.0)
        log = EventWindow(5, clock)
        log.record("x")
        clock.now = 12.0
        log.record("y")  # stored with time 20.0
        clock.now = 24.0
        self.assertEqual(log.events(), ["x", "y"])
        clock.now = 25.0
        self.assertEqual(log.count(), 0)
        clock.now = 12.0
        log.record("z")  # stored with time 25.0
        clock.now = 18.0
        self.assertEqual(log.events(), ["z"])

    def test_bad_window(self):
        for bad in (0, -1, float("nan"), float("inf")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                EventWindow(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            window = rng.randint(1, 8)
            clock = FakeClock(0)
            log, seen = EventWindow(window, clock), []
            for i in range(40):
                clock.now += rng.choice([0, 0, 0.5, 1, window])
                if rng.random() < 0.6:
                    log.record(i)
                    seen.append((clock.now, i))
                expected = [e for t, e in seen if clock.now - t < window]
                self.assertEqual(log.events(), expected)
                self.assertEqual(log.count(), len(expected))

    def test_no_event_is_lost_across_threads(self):
        log = EventWindow(100, FakeClock(1.0))
        run_threads(8, lambda: [log.record(i) for i in range(1000)])
        self.assertEqual(log.count(), 8000)

    def test_reading_the_clock_and_storing_is_one_step(self):
        clock = StallingClock()
        log = EventWindow(5, clock)

        def late():
            clock.first_read.wait(5)
            log.record("new")
            clock.later_done.set()

        first = threading.Thread(target=lambda: log.record("old"))
        second = threading.Thread(target=late)
        first.start()
        second.start()
        first.join()
        second.join()
        self.assertEqual(log.events(), ["new"])


if __name__ == "__main__":
    unittest.main()
