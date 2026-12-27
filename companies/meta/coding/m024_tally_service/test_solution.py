"""Tests for m024: tally service."""
import random
import sys
import threading
import unittest

from solution import (
    BoundedTallyService,
    ConcurrentTallyService,
    CounterService,
    TallyService,
)


def at(hour, minute, second=0):
    """Return a clock time as seconds."""
    return hour * 3600 + minute * 60 + second


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


def counter_bump(service, clock, now):
    clock.now = now
    service.bump()


def counter_query(service, clock, now):
    clock.now = now
    return service.query()


class BruteBounded:
    """Keep every accepted event and scan all of them."""

    def __init__(self, width, count):
        self.width, self.count, self.events, self.newest = width, count, [], None

    def bump(self, t):
        b = t // self.width
        if self.newest is None or b > self.newest:
            self.newest = b
        self.events.append(b)

    def query(self, start, end):
        if self.newest is None:
            return 0
        return sum(
            1 for b in self.events
            if b > self.newest - self.count and start // self.width <= b <= end // self.width
        )


def run_threads(work, number):
    errors = []

    def guarded(index):
        try:
            work(index)
        except Exception as error:  # reported in the main thread
            errors.append(error)

    threads = [threading.Thread(target=guarded, args=(i,)) for i in range(number)]
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        sys.setswitchinterval(old)
    if errors:
        raise errors[0]


BAD_TIMES = (-1, 1.5, "3", None, True)


class RangeRules:
    """Rules that all three range services share. Subclasses supply make()."""

    def test_empty(self):
        self.assertEqual(self.make().query(0, 100), 0)

    def test_question_example(self):
        s = self.make()
        for t in (10, 20, 20, 30):
            s.bump(t)
        self.assertEqual(s.query(10, 30), 4)
        self.assertEqual(s.query(20, 20), 2)
        self.assertEqual(s.query(11, 29), 2)
        self.assertEqual(s.query(21, 29), 0)
        self.assertEqual(s.query(31, 90), 0)
        s.bump(15)
        self.assertEqual(s.query(10, 19), 2)

    def test_both_ends_included(self):
        s = self.make()
        for t in (9, 10, 11):
            s.bump(t)
        self.assertEqual(s.query(10, 11), 2)
        self.assertEqual(s.query(9, 10), 2)
        self.assertEqual(s.query(10, 10), 1)

    def test_time_zero(self):
        s = self.make()
        s.bump(0)
        self.assertEqual(s.query(0, 0), 1)
        self.assertEqual(s.query(1, 5), 0)

    def test_bad_input(self):
        s = self.make()
        s.bump(5)
        for bad in BAD_TIMES:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    s.bump(bad)
                with self.assertRaises(ValueError):
                    s.query(bad, 9)
                with self.assertRaises(ValueError):
                    s.query(0, bad)
        with self.assertRaises(ValueError):
            s.query(6, 5)
        self.assertEqual(s.query(0, 9), 1)

    def test_threads_lose_nothing(self):
        s = self.make()

        def work(index):
            for i in range(1500):
                s.bump((i * 7 + index) % 50)
                if i % 100 == 0:
                    s.query(0, 49)

        run_threads(work, 6)
        self.assertEqual(s.query(0, 49), 9000)
        expected = sum(1 for k in range(6) for i in range(1500) if (i * 7 + k) % 50 == 13)
        self.assertEqual(s.query(13, 13), expected)


class TestTally(RangeRules, unittest.TestCase):
    def make(self):
        return TallyService()

    def test_history_is_kept(self):
        s = TallyService()
        s.bump(1)
        s.bump(10**12)
        self.assertEqual(s.query(0, 1), 1)
        self.assertEqual(s.query(0, 10**12), 2)

    def test_random(self):
        rng = random.Random(24)
        for _ in range(150):
            s, events = TallyService(), []
            for _ in range(60):
                t = rng.randrange(40)
                s.bump(t)
                events.append(t)
                a, b = sorted((rng.randrange(45), rng.randrange(45)))
                self.assertEqual(s.query(a, b), sum(a <= e <= b for e in events))


class RetentionRules(RangeRules):
    """Rules for the two services with a memory limit. Subclasses supply build()."""

    def make(self):
        return self.build(1, 100)

    def test_retention_example(self):
        s = self.build(10, 3)
        for t in (5, 12, 19, 25):
            s.bump(t)
        self.assertEqual(s.query(0, 29), 4)
        self.assertEqual(s.query(15, 15), 2)  # whole bucket 10..19
        s.bump(30)  # buckets 10..39 stay, 0..9 is forgotten
        self.assertEqual(s.query(0, 39), 4)
        self.assertEqual(s.query(0, 9), 0)
        s.bump(9)  # too late
        s.bump(10)  # late, but still retained
        self.assertEqual(s.query(0, 39), 5)
        self.assertEqual(s.query(10, 19), 3)

    def test_adjacent_buckets(self):
        s = self.build(10, 5)
        s.bump(19)
        s.bump(20)
        self.assertEqual(s.query(10, 19), 1)
        self.assertEqual(s.query(20, 29), 1)
        self.assertEqual(s.query(19, 20), 2)

    def test_jump_sizes(self):
        for jump in range(1, 12):
            with self.subTest(jump=jump):
                s = self.build(1, 4)
                s.bump(20)
                s.bump(20 + jump)
                self.assertEqual(s.query(0, 100), 2 if jump < 4 else 1)
                self.assertEqual(s.query(20, 20), 1 if jump < 4 else 0)

    def test_oldest_bucket_after_a_huge_jump(self):
        s = self.build(1, 4)
        for t in (0, 1, 2, 3, 3):
            s.bump(t)
        far = 10**15
        s.bump(far)
        s.bump(far - 3)  # the oldest retained bucket
        s.bump(far - 4)  # one bucket too old
        self.assertEqual(s.query(0, far), 2)
        self.assertEqual(s.query(far - 3, far - 3), 1)
        self.assertEqual(s.query(far - 2, far - 1), 0)

    def test_one_bucket(self):
        s = self.build(1, 1)
        s.bump(3)
        s.bump(3)
        self.assertEqual(s.query(3, 3), 2)
        s.bump(4)
        s.bump(3)
        self.assertEqual(s.query(0, 9), 1)

    def test_threads_that_move_time_forward(self):
        # Time jumps ahead often here, so an unprotected update would drop events.
        s = self.build(1, 6000)
        run_threads(lambda _index: [s.bump(i * 20) for i in range(300)], 8)
        self.assertEqual(s.query(0, 6000), 2400)
        self.assertEqual(s.query(2000, 2000), 8)

    def test_bad_configuration(self):
        for bad in (0, -1, 1.5, True, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.build(bad, 5)
                with self.assertRaises(ValueError):
                    self.build(5, bad)

    def test_random(self):
        rng = random.Random(2024)
        for _ in range(250):
            width, count = rng.randint(1, 4), rng.randint(1, 7)
            s, brute = self.build(width, count), BruteBounded(width, count)
            now = rng.randrange(30)
            for _ in range(50):
                now += rng.choice((0, 0, 0, 1, 2, 5, 40))
                t = max(0, now - rng.choice((0, 0, 1, 3, 9, 25)))
                s.bump(t)
                brute.bump(t)
                a, b = sorted((rng.randint(max(0, now - 40), now + 5) for _ in range(2)))
                self.assertEqual(s.query(a, b), brute.query(a, b))
                self.assertEqual(s.query(0, now + 50), brute.query(0, now + 50))


class TestBounded(RetentionRules, unittest.TestCase):
    def build(self, width, count):
        return BoundedTallyService(width, count)

    def test_oldest_retained_time(self):
        s = BoundedTallyService(10, 3)
        self.assertIsNone(s.oldest_retained_time())
        s.bump(5)
        self.assertEqual(s.oldest_retained_time(), 0)
        s.bump(29)
        self.assertEqual(s.oldest_retained_time(), 0)
        s.bump(30)
        self.assertEqual(s.oldest_retained_time(), 10)
        s.bump(11)
        self.assertEqual(s.oldest_retained_time(), 10)


class TestConcurrent(RetentionRules, unittest.TestCase):
    def build(self, width, count):
        return ConcurrentTallyService(width, count, parallelism=4)

    def test_bad_parallelism(self):
        for bad in (0, -1, 1.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ConcurrentTallyService(1, 5, parallelism=bad)

    def test_events_of_other_threads_expire(self):
        s = ConcurrentTallyService(1, 5, parallelism=3)
        # The threads run one after another, so the order of the events is fixed.
        for t in (10, 14, 15):
            run_threads(lambda _index, t=t: s.bump(t), 1)
        self.assertEqual(s.query(0, 100), 2)
        self.assertEqual(s.query(10, 10), 0)

    def test_random_with_one_thread_per_event(self):
        rng = random.Random(7)
        for _ in range(15):
            s, brute, now = ConcurrentTallyService(2, 4, parallelism=3), BruteBounded(2, 4), 10
            for _ in range(15):
                now += rng.choice((0, 1, 2, 6))
                t = max(0, now - rng.choice((0, 0, 3, 8)))
                run_threads(lambda _index, t=t: s.bump(t), 1)
                brute.bump(t)
                a, b = sorted((rng.randint(0, now + 3), rng.randint(0, now + 3)))
                self.assertEqual(s.query(a, b), brute.query(a, b))

    def test_count_never_goes_down_without_expiry(self):
        s = ConcurrentTallyService(1, 10, parallelism=4)

        def work(index):
            last = 0
            for i in range(400):
                if index:
                    s.bump(i % 10)
                else:
                    seen = s.query(0, 9)
                    if seen < last:
                        raise AssertionError("a finished event disappeared")
                    last = seen

        run_threads(work, 5)
        self.assertEqual(s.query(0, 9), 1600)


class TestCounter(unittest.TestCase):
    def test_source_example_as_listed(self):
        clock = FakeClock()
        s = CounterService(clock)
        for m in (1, 2, 15):
            counter_bump(s, clock, at(1, m))
        self.assertEqual(counter_query(s, clock, at(1, 10)), 2)
        self.assertEqual(counter_query(s, clock, at(2, 5)), 1)

    def test_source_example_in_time_order(self):
        clock = FakeClock()
        s = CounterService(clock, max_skew_minutes=0)
        counter_bump(s, clock, at(1, 1))
        counter_bump(s, clock, at(1, 2))
        self.assertEqual(counter_query(s, clock, at(1, 10)), 2)
        counter_bump(s, clock, at(1, 15))
        self.assertEqual(counter_query(s, clock, at(2, 5)), 1)

    def test_empty(self):
        for now in (0, 59, at(1, 0), at(30, 0)):
            self.assertEqual(CounterService(FakeClock(now)).query(), 0)

    def test_window_edges(self):
        for skew in (0, 60):
            clock = FakeClock()
            s = CounterService(clock, max_skew_minutes=skew)
            counter_bump(s, clock, at(1, 5, 59))
            self.assertEqual(counter_query(s, clock, at(1, 5, 59)), 1)
            self.assertEqual(counter_query(s, clock, at(2, 4, 59)), 1)
            self.assertEqual(counter_query(s, clock, at(2, 5, 0)), 0)

    def test_minute_is_the_unit(self):
        clock = FakeClock()
        s = CounterService(clock)
        counter_bump(s, clock, at(1, 5, 40))
        self.assertEqual(counter_query(s, clock, at(1, 5, 0)), 1)
        self.assertEqual(counter_query(s, clock, at(1, 4, 59)), 0)

    def test_slot_reuse(self):
        clock = FakeClock()
        for skew in (0, 5):
            s = CounterService(clock, max_skew_minutes=skew)
            for _ in range(3):
                counter_bump(s, clock, at(1, 0))
            counter_bump(s, clock, at(1, 0) + (60 + skew) * 60)
            self.assertEqual(s.query(), 1)
            counter_bump(s, clock, at(1, 0))  # too old for any allowed query
            clock.now = at(1, 0) + (60 + skew) * 60
            self.assertEqual(s.query(), 1)

    def test_late_event_at_the_oldest_useful_minute(self):
        for skew in (0, 5):
            clock = FakeClock()
            s = CounterService(clock, max_skew_minutes=skew)
            newest = at(3, 0)
            counter_bump(s, clock, newest)
            counter_bump(s, clock, newest - (59 + skew) * 60)
            counter_bump(s, clock, newest - (60 + skew) * 60)
            expected = 2 if skew == 0 else 1  # with skew 5 the newest event is ahead
            self.assertEqual(counter_query(s, clock, newest - skew * 60), expected)

    def test_skew_limit(self):
        clock = FakeClock()
        s = CounterService(clock, max_skew_minutes=5)
        counter_bump(s, clock, at(0, 6))
        counter_bump(s, clock, at(1, 10))
        self.assertEqual(counter_query(s, clock, at(1, 5)), 1)
        with self.assertRaises(ValueError):
            counter_query(s, clock, at(1, 4, 59))

    def test_bad_values(self):
        for bad in (-1, 1.5, True, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    CounterService(FakeClock(), max_skew_minutes=bad)
                with self.assertRaises(ValueError):
                    CounterService(FakeClock(bad)).bump()
                with self.assertRaises(ValueError):
                    CounterService(FakeClock(bad)).query()

    def test_default_clock(self):
        s = CounterService()
        s.bump()
        self.assertEqual(s.query(), 1)

    def test_random(self):
        rng = random.Random(60)
        for _ in range(120):
            skew = rng.choice((0, 1, 7, 60))
            clock = FakeClock()
            s = CounterService(clock, max_skew_minutes=skew)
            minutes, now = [], rng.randrange(0, 9000)
            for _ in range(80):
                now += rng.choice((0, 10, 60, 300, 3000, 3600))
                t = max(0, now - rng.choice((0, 0, 60, 600, 4000, 8000)))
                counter_bump(s, clock, t)
                minutes.append(t // 60)
                q = max(0, now // 60 - rng.randint(0, skew), max(minutes) - skew)
                expected = sum(q - 59 <= m <= q for m in minutes)
                self.assertEqual(counter_query(s, clock, q * 60 + rng.randrange(60)), expected)

    def test_query_and_bump_at_a_minute_change(self):
        # The clock never moves back. While the query reads 0:59:59, another thread
        # tries to record an event at 1:00:00. The query must not raise an error.
        started = []

        def clock():
            if started:
                return at(1, 0)
            writer = threading.Thread(target=lambda: s.bump())
            started.append(writer)
            writer.start()
            writer.join(timeout=0.3)
            return at(0, 59, 59)

        s = CounterService(clock, max_skew_minutes=0)
        self.assertEqual(s.query(), 0)
        started[0].join()
        self.assertEqual(s.query(), 1)

    def test_service_still_works_after_a_bad_clock_value(self):
        clock = FakeClock(-1)
        s = CounterService(clock)
        for call in (s.bump, s.query):
            with self.assertRaises(ValueError):
                call()
        counter_bump(s, clock, 0)
        self.assertEqual(s.query(), 1)

    def test_threads_lose_nothing(self):
        s = CounterService(FakeClock(at(5, 0)))
        run_threads(lambda _index: [s.bump() for _ in range(2000)], 6)
        self.assertEqual(s.query(), 12000)


if __name__ == "__main__":
    unittest.main()
