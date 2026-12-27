import random
import threading
import tracemalloc
import unittest

from solution import (
    MAX_WINDOW_SECONDS,
    ConcurrentHitCounter,
    HitCounter,
    KeyValueStore,
    LatencyKeyValueStore,
    LatencyWindow,
    RecentHitCounter,
    RecentHitCounterAlternative,
    effective_window,
)

BAD_TIMES = (-1, 1.5, "3", "\u0663", None, True)


class FakeClock:
    """A clock that the test moves by hand. `step` is added after every reading."""

    def __init__(self, now=0, step=0):
        self.now = now
        self.step = step

    def __call__(self):
        value = self.now
        self.now += self.step
        return value


def counter_with(times, *args):
    counter = HitCounter(*args)
    for t in times:
        counter.hit(t)
    return counter


def brute_load(times, seconds, now):
    return sum(1 for t in times if now - seconds < t <= now)


class TestHitCounter(unittest.TestCase):
    SOURCE = (1, 2, 2, 3, 150, 301)

    def test_source_examples(self):
        counter = counter_with(self.SOURCE)
        self.assertEqual(counter.get_load(300), 5)
        self.assertEqual(counter.get_load(200), 2)
        self.assertAlmostEqual(counter.get_qps(300), 5 / 300)

    def test_window_edges(self):
        counter = counter_with(self.SOURCE)
        self.assertEqual(counter.get_load(301), 6)
        self.assertEqual(counter.get_load(151), 1)  # the hit at 150 is exactly 151 old
        self.assertEqual(counter.get_load(152), 2)
        self.assertEqual(counter.get_load(1), 1)
        self.assertEqual(counter.get_load(10**9), 6)

    def test_empty(self):
        counter = HitCounter()
        self.assertEqual(counter.get_load(300), 0)
        self.assertEqual(counter.get_qps(1), 0)
        self.assertEqual(counter.get_load(300, now=5000), 0)

    def test_time_zero(self):
        counter = counter_with([0, 0])
        self.assertEqual(counter.get_load(1), 2)
        self.assertEqual(counter.get_load(1, now=1), 0)
        self.assertEqual(counter.get_load(2), 2)

    def test_explicit_now_ages_hits_out(self):
        counter = counter_with([10])
        self.assertEqual(counter.get_load(300, now=309), 1)
        self.assertEqual(counter.get_load(300, now=310), 0)
        self.assertEqual(counter.get_load(300), 0)  # the default is now 310
        with self.assertRaises(ValueError):
            counter.hit(309)

    def test_bad_times_change_nothing(self):
        counter = counter_with([10])
        for bad in BAD_TIMES + (9,):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    counter.hit(bad)
                if bad is not None:
                    with self.assertRaises(ValueError):
                        counter.get_load(5, now=bad)
        self.assertEqual(counter.get_load(1), 1)

    def test_bad_windows(self):
        for bad in (0, -1, 2.5, "5", None, True, MAX_WINDOW_SECONDS + 1):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    HitCounter().get_load(bad)
                with self.assertRaises(ValueError):
                    HitCounter().get_qps(bad)
                with self.assertRaises(ValueError):
                    HitCounter(bad)
        with self.assertRaises(ValueError):
            HitCounter(300).get_load(301)

    def test_rejected_window_does_not_move_time(self):
        counter = counter_with([10])
        with self.assertRaises(ValueError):
            counter.get_load(0, now=5000)
        self.assertEqual(counter.get_load(1), 1)

    def test_rare_hits_and_widest_window(self):
        counter = counter_with([5, 10**9 + 4])
        self.assertEqual(counter.get_load(10**9), 2)
        counter.hit(10**9 + 5)  # the first hit is now exactly 10**9 old
        self.assertEqual(counter.get_load(10**9), 2)

    def test_many_hits_in_one_second(self):
        counter = counter_with([7] * 50000 + [8])
        self.assertEqual(counter.get_load(1), 1)
        self.assertEqual(counter.get_load(2), 50001)

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(300):
            largest = rng.choice([1, 2, 5, 30, 300])
            jumps = [0, 0, 1, 1, 2, largest - 1, largest, largest + 1, 3 * largest]
            counter, times, now = HitCounter(largest), [], 0
            for _ in range(rng.randint(1, 80)):
                step = rng.choice(jumps)
                if rng.random() < 0.6:
                    now += step
                    counter.hit(now)
                    times.append(now)
                    given = None
                else:
                    given = rng.choice([None, now + step])
                    now = now if given is None else given
                seconds = rng.randint(1, largest)
                expected = brute_load(times, seconds, now)
                self.assertEqual(counter.get_load(seconds, given), expected)
                self.assertEqual(counter.get_qps(seconds), expected / seconds)


class TestMemory(unittest.TestCase):
    """The constraints ask for reasonable memory, even when nobody ever reads the load."""

    def kept_bytes(self, make, times):
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            counter = make()
            for t in times:
                counter.hit(t)
            return tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()

    def test_old_seconds_are_released_without_reads(self):
        for make in (lambda: HitCounter(10), lambda: RecentHitCounter(10),
                     lambda: RecentHitCounterAlternative(10)):
            self.assertLess(self.kept_bytes(make, range(20_000)), 50_000)

    def test_a_busy_second_costs_no_more_than_a_quiet_one(self):
        for make in (HitCounter, RecentHitCounter, RecentHitCounterAlternative):
            self.assertLess(self.kept_bytes(make, [5] * 50_000), 50_000)


class TestAgreement(unittest.TestCase):
    def test_general_and_bare_counters_agree_at_every_second(self):
        rng = random.Random(362)
        general = HitCounter()
        bare = (RecentHitCounter(), RecentHitCounterAlternative())
        for now in range(1500):
            for _ in range(rng.choice([0, 0, 0, 1, 4])):
                for counter in (general, *bare):
                    counter.hit(now)
            loads = {general.get_load(300, now)} | {counter.getHits(now) for counter in bare}
            self.assertEqual(len(loads), 1, now)


class TestKeyValueStore(unittest.TestCase):
    def test_effective_window(self):
        got = [effective_window(now, 100, 300) for now in (100, 101, 102, 399, 400, 401, 700)]
        self.assertEqual(got, [1, 1, 2, 299, 300, 300, 300])

    def test_put_get_delete(self):
        store = KeyValueStore(FakeClock())
        self.assertIsNone(store.get("a"))
        store.put("a", 1)
        store.put("a", 2)
        self.assertEqual(store.get("a"), 2)
        self.assertTrue(store.delete("a"))
        self.assertFalse(store.delete("a"))
        self.assertIsNone(store.get("a"))

    def test_no_load_yet(self):
        clock = FakeClock()
        store = KeyValueStore(clock)
        for clock.now in (0, 1, 600):
            self.assertEqual((store.put_qps(), store.get_qps()), (0, 0))

    def test_startup_at_0_1_and_600(self):
        clock = FakeClock(0)
        store = KeyValueStore(clock)
        for _ in range(4):
            store.put("k", 1)
        self.assertEqual(store.put_qps(), 4.0)  # span 1 covers second 0
        clock.now = 1
        self.assertEqual(store.put_qps(), 0.0)  # span 1 covers second 1 only
        store.put("k", 2)
        self.assertEqual(store.put_qps(), 1.0)
        clock.now = 2
        self.assertEqual(store.put_qps(), 0.5)
        clock.now = 600
        self.assertEqual(store.put_qps(), 0.0)  # an idle store ages requests out
        for _ in range(3):
            store.put("k", 3)
        self.assertEqual(store.put_qps(), 3 / 300)

    def test_reads_and_writes_are_separate_but_share_the_start(self):
        clock = FakeClock(100)
        store = KeyValueStore(clock)
        store.put("k", 1)
        clock.now = 110
        store.get("k")
        store.get("missing")  # a miss is load too
        self.assertEqual(store.get_qps(), 2 / 10)
        self.assertEqual(store.put_qps(), 0.0)
        clock.now = 409
        self.assertEqual(store.get_qps(), 2 / 300)
        clock.now = 410
        self.assertEqual(store.get_qps(), 0.0)

    def test_get_can_be_the_first_operation(self):
        clock = FakeClock(50)
        store = KeyValueStore(clock)
        store.get("k")
        clock.now = 55
        store.put("k", 1)
        self.assertEqual(store.put_qps(), 1 / 5)

    def test_delete_and_reports_are_not_load(self):
        clock = FakeClock(0)
        store = KeyValueStore(clock)
        store.delete("k")
        store.put_qps()
        clock.now = 50
        store.put("k", 1)
        store.delete("k")
        self.assertEqual((store.put_qps(), store.get_qps()), (1.0, 0.0))

    def test_whole_seconds_and_clock_step_back(self):
        clock = FakeClock(10.9)
        store = KeyValueStore(clock)
        store.put("k", 1)
        clock.now = 12.0
        store.put("k", 1)
        self.assertEqual(store.put_qps(), 1 / 2)  # 12 - 10, not 12 - 10.9
        clock.now = 3.0
        store.put("k", 1)  # counted at second 12
        self.assertEqual(store.put_qps(), 2 / 2)

    def test_bad_window_and_default_clock(self):
        with self.assertRaises(ValueError):
            KeyValueStore(FakeClock(), 0)
        store = KeyValueStore()
        store.put("k", 1)
        self.assertEqual(store.get("k"), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(200):
            window = rng.choice([1, 2, 7, 300])
            clock = FakeClock(rng.randint(0, 5))
            store, puts, gets, data = KeyValueStore(clock, window), [], [], {}
            for value in range(60):
                clock.now += rng.choice([0, 0, 0, 1, 1, 2, window - 1, window])
                key, action = rng.choice("abc"), rng.random()
                if action < 0.45:
                    store.put(key, value)
                    data[key] = value
                    puts.append(clock.now)
                elif action < 0.9:
                    self.assertEqual(store.get(key), data.get(key))
                    gets.append(clock.now)
                else:
                    self.assertEqual(store.delete(key), key in data)
                    data.pop(key, None)
                want = [0, 0]
                if puts or gets:
                    span = min(max(1, clock.now - min(puts + gets)), window)
                    want = [brute_load(t, span, clock.now) / span for t in (puts, gets)]
                self.assertEqual([store.put_qps(), store.get_qps()], want)


class RecentContract:
    """Tests that both bare counters must pass."""

    make = None

    def check(self, ops, expected, *args):
        counter, out = self.make(*args), []
        for name, t in ops:
            if name == "hit":
                counter.hit(t)
            else:
                out.append(counter.getHits(t))
        self.assertEqual(out, expected)

    def test_window_edges(self):
        self.check([("hit", 1), ("hit", 2), ("hit", 3), ("get", 4), ("hit", 300),
                    ("get", 300), ("get", 301)], [3, 4, 3])

    def test_empty_and_long_gap(self):
        self.check([("get", 0), ("hit", 0), ("get", 0), ("get", 299), ("get", 300),
                    ("get", 2 * 10**9)], [0, 1, 1, 0, 0])

    def test_hits_one_window_apart(self):
        self.check([("hit", 5), ("hit", 5), ("hit", 305), ("get", 305), ("get", 604),
                    ("get", 605)], [1, 1, 0])

    def test_window_of_one_second(self):
        self.check([("hit", 3), ("hit", 3), ("get", 3), ("get", 4)], [2, 0], 1)

    def test_bad_input_changes_nothing(self):
        counter = self.make()
        counter.hit(10)
        for bad in BAD_TIMES + (9,):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    counter.hit(bad)
                with self.assertRaises(ValueError):
                    counter.getHits(bad)
        self.assertEqual(counter.getHits(309), 1)
        for bad in (0, -5, 2.5, True, None):
            with self.subTest(window=bad), self.assertRaises(ValueError):
                self.make(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(300):
            window = rng.choice([1, 2, 3, 10, 300])
            jumps = [0, 0, 1, 1, 2, window - 1, window, window + 1, 3 * window]
            t, ops, seen, want = 0, [], [], []
            for _ in range(rng.randint(1, 60)):
                t += rng.choice(jumps)
                ops.append((rng.choice(["hit", "hit", "get"]), t))
                if ops[-1][0] == "hit":
                    seen.append(t)
                else:
                    want.append(brute_load(seen, window, t))
            self.check(ops, want, window)


class TestRecentHitCounter(RecentContract, unittest.TestCase):
    make = staticmethod(lambda *args: RecentHitCounter(*args))


class TestRecentHitCounterAlternative(RecentContract, unittest.TestCase):
    make = staticmethod(lambda *args: RecentHitCounterAlternative(*args))


class TestLatency(unittest.TestCase):
    def test_window(self):
        window = LatencyWindow(10)
        self.assertIsNone(window.average(0))
        window.record(1, 4)
        window.record(1, 6)
        window.record(5, 20)
        self.assertEqual(window.average(10), 10)
        self.assertEqual(window.average(11), 20)
        self.assertIsNone(window.average(15))
        window.record(16, 0)
        self.assertEqual(window.average(16), 0)  # a zero duration is still a call

    def test_bad_input_changes_nothing(self):
        window = LatencyWindow(10)
        window.record(5, 8)
        for bad in (-1, 1.5, None, True, "2"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                window.record(400, bad)
        for bad in BAD_TIMES + (4,):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                window.record(bad, 1)
        self.assertEqual(window.average(5), 8)
        with self.assertRaises(ValueError):
            LatencyWindow(0)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(200):
            size = rng.choice([1, 3, 20])
            window, calls, now = LatencyWindow(size), [], 0
            for _ in range(50):
                now += rng.choice([0, 0, 1, 2, size])
                if rng.random() < 0.6:
                    calls.append((now, rng.randint(0, 99)))
                    window.record(*calls[-1])
                live = [d for t, d in calls if now - size < t <= now]
                self.assertEqual(window.average(now), sum(live) / len(live) if live else None)

    def test_store(self):
        clock = FakeClock(0, step=7)  # every reading of the clock takes 7 ns
        store = LatencyKeyValueStore(clock, 10)
        self.assertIsNone(store.average_put_ns())
        store.put("a", 1)
        self.assertEqual(store.average_put_ns(), 7)
        self.assertIsNone(store.average_get_ns())
        clock.step = 30
        self.assertEqual(store.get("a"), 1)
        self.assertIsNone(store.get("b"))
        self.assertEqual(store.average_get_ns(), 30)
        self.assertEqual(store.average_put_ns(), 7)
        clock.now = 10 * 10**9
        self.assertIsNone(store.average_put_ns())

    def test_store_clock_step_back(self):
        clock = FakeClock(500, step=-10)
        store = LatencyKeyValueStore(clock)
        store.put("a", 1)
        self.assertEqual(store.average_put_ns(), 0)


class TestConcurrentHitCounter(unittest.TestCase):
    def test_window_edges_and_step_back(self):
        clock = FakeClock(100.9)
        counter = ConcurrentHitCounter(clock)
        self.assertEqual(counter.get_load(), 0)
        counter.hit()
        clock.now = 95.0
        counter.hit()  # counted at second 100
        clock.now = 399.9
        self.assertEqual(counter.get_load(), 2)
        clock.now = 400.0
        self.assertEqual(counter.get_load(), 0)

    def test_no_hit_is_lost_across_threads(self):
        clock = FakeClock(50)
        counter = ConcurrentHitCounter(clock)
        threads = [threading.Thread(target=lambda: [counter.hit() for _ in range(2000)])
                   for _ in range(12)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(counter.get_load(), 24000)
        clock.now = 350
        self.assertEqual(counter.get_load(), 0)

    def test_bad_window_and_default_clock(self):
        with self.assertRaises(ValueError):
            ConcurrentHitCounter(FakeClock(), 0)
        counter = ConcurrentHitCounter()
        counter.hit()
        self.assertEqual(counter.get_load(), 1)


if __name__ == "__main__":
    unittest.main()
