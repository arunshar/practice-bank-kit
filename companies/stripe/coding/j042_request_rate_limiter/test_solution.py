import copy
import random
import sys
import threading
import time
import unittest

from solution import (
    ArrivalOrderRateLimiter,
    BurstRateLimiter,
    CalendarRateLimiter,
    LateRateLimiter,
    MultiRuleRateLimiter,
    OneCallRateLimiter,
    RateLimiter,
    RateLimitResult,
    RequestGate,
    SelfCleaningRateLimiter,
    ThreadSafeRateLimiter,
    decide_requests,
)


def brute_decisions(window, limit, requests):
    """Rescan every earlier accepted request for each decision."""
    accepted, out = [], []
    for t, key in requests:
        used = sum(1 for s, k in accepted if k == key and t - window < s <= t)
        out.append(used < limit)
        if used < limit:
            accepted.append((t, key))
    return out


def brute_late(window, limit, max_delay, requests):
    """Try every window position around each request, over the full accepted history."""
    accepted, out, latest = {}, [], 0
    for t, key in requests:
        latest = max(latest, t)
        trial = accepted.get(key, []) + [t]
        ok = t >= latest - max_delay and all(
            sum(start < s <= start + window for s in trial) <= limit
            for start in range(t - window, t))
        out.append(ok)
        if ok:
            accepted[key] = trial
    return out


def random_requests(rng, count, keys="abc", max_step=4):
    t, out = 0, []
    for _ in range(count):
        t += rng.choice([0, 0, 1, rng.randint(0, max_step)])
        out.append([t, rng.choice(keys)])
    return out


def shuffled_requests(rng, count, keys="ab", max_back=12):
    """Requests whose timestamps are sometimes late, sometimes after a long gap."""
    out = []
    for t, key in random_requests(rng, count, keys):
        out.append([max(0, t - rng.choice([0, 0, rng.randint(0, max_back)])), key])
    if rng.random() < 0.3:
        half = count // 2
        out[half:] = [[t + 100, key] for t, key in out[half:]]
    return out


def feed(limiter, requests):
    return [limiter.allow(key, t) for t, key in requests]


def probe_wait(limiter, key, t, horizon):
    """Smallest wait that gets a request accepted, found by trying each one on a copy."""
    for wait in range(1, horizon + 1):
        if copy.deepcopy(limiter).allow(key, t + wait):
            return wait
    return None


def probe_remaining(limiter, key, t):
    trial, count = copy.deepcopy(limiter), 0
    while trial.allow(key, t):
        count += 1
    return count


def brute_answers(max_requests, window, calls):
    """Keep every hit in a plain list. A call drops the old hits of its key for good."""
    hits, out = [], []
    for name, key, t in calls:
        if name == "remove_idle":
            idle = {k for k, _ in hits if max(s for j, s in hits if j == k) <= t - window}
            hits = [(k, s) for k, s in hits if k not in idle]
            out.append(len(idle) if max_requests else 0)
            continue
        hits = [(k, s) for k, s in hits if k != key or s > t - window]
        under = sum(k == key for k, _ in hits) < max_requests
        if name == "hit" or (name == "check_and_hit" and under):
            hits.append((key, t))
        out.append(None if name == "hit" else under)
    return out


def play(limiter, calls):
    return [limiter.remove_idle(t) if name == "remove_idle" else getattr(limiter, name)(key, t)
            for name, key, t in calls]


def random_calls(rng, count, late):
    t, calls = 0, []
    for _ in range(count):
        t += rng.choice([0, 0, 1, rng.randint(0, 4)])
        if rng.random() < 0.02:
            t += 50
        name = rng.choice(["hit", "hit", "allowed", "allowed", "check_and_hit", "remove_idle"])
        back = rng.randint(0, late) if rng.random() < 0.4 else 0
        calls.append((name, rng.choice("ab"), max(0, t - back)))
    return calls


REPORTED = (RateLimiter, ThreadSafeRateLimiter)


class TestReportedParts(unittest.TestCase):
    def test_source_usage_example(self):
        for make in REPORTED:
            limiter = make(max_requests=3, window_seconds=10)
            self.assertIsNone(limiter.hit("user_1", 1))
            limiter.hit("user_1", 2)
            self.assertIs(limiter.allowed("user_1", 3), True)
            limiter.hit("user_1", 3)
            self.assertIs(limiter.allowed("user_1", 4), False)
            self.assertIs(limiter.allowed("user_1", 12), True)
            self.assertIs(limiter.allowed("user_2", 5), True)

    def test_source_tricky_cases(self):
        for make in REPORTED:
            limiter = make(3, 10)
            limiter.hit("user_1", 5)
            limiter.hit("user_1", 5)
            self.assertTrue(limiter.allowed("user_1", 5))
            limiter.hit("user_1", 5)
            self.assertFalse(limiter.allowed("user_1", 5))
            limiter.hit("user_2", 10)
            limiter.hit("user_2", 8)
            self.assertTrue(limiter.allowed("user_2", 10))
            limiter.hit("user_3", 1)
            limiter.hit("user_3", 2)
            self.assertTrue(limiter.allowed("user_3", 1000))

    def test_late_hit_counts_and_then_expires_first(self):
        limiter = RateLimiter(2, 10)
        limiter.hit("k", 10)
        limiter.hit("k", 8)
        self.assertFalse(limiter.allowed("k", 10))  # both hits count
        self.assertFalse(limiter.allowed("k", 17))
        self.assertTrue(limiter.allowed("k", 18))   # the late hit at 8 is gone first
        limiter.hit("k", 18)
        self.assertFalse(limiter.allowed("k", 19))
        self.assertTrue(limiter.allowed("k", 20))   # the hit at 10 is gone

    def test_a_late_question_counts_newer_hits(self):
        limiter = RateLimiter(2, 10)
        limiter.hit("k", 10)
        self.assertTrue(limiter.allowed("k", 8))
        limiter.hit("k", 11)
        self.assertFalse(limiter.allowed("k", 8))

    def test_allowed_records_nothing_and_hit_never_blocks(self):
        limiter = RateLimiter(2, 10)
        for _ in range(5):
            self.assertTrue(limiter.allowed("k", 0))
        for t in (0, 1, 2, 3):
            limiter.hit("k", t)  # two hits above the limit are still recorded
        self.assertFalse(limiter.allowed("k", 11))  # 2 and 3 still count
        self.assertTrue(limiter.allowed("k", 12))

    def test_late_hit_on_a_full_key_keeps_the_newest_hits(self):
        for make in REPORTED:
            limiter = make(2, 10)
            for time in (10, 11, 5, 9):  # 5 and 9 are older than both hits that fill the key
                limiter.hit("k", time)
            self.assertFalse(limiter.allowed("k", 19))  # 10 and 11 still count
            self.assertTrue(limiter.allowed("k", 20))   # only 11 is left
            limiter.hit("k", 12)
            self.assertFalse(limiter.allowed("k", 20))

    def test_removed_hits_never_return(self):
        for make in REPORTED:
            limiter = make(1, 10)
            limiter.hit("k", 2)
            self.assertTrue(limiter.allowed("k", 12))         # the hit at 2 is removed here
            self.assertTrue(limiter.check_and_hit("k", 5))    # an older question does not see it
            self.assertFalse(limiter.check_and_hit("k", 14))  # the late request at 5 counts
            self.assertTrue(limiter.check_and_hit("k", 15))

    def test_window_edge(self):
        limiter = RateLimiter(1, 10)
        limiter.hit("k", 5)
        self.assertFalse(limiter.allowed("k", 14))
        self.assertTrue(limiter.allowed("k", 15))   # exactly window_seconds old

    def test_first_hit_of_a_new_or_returning_key_is_stored(self):
        for make in REPORTED:
            limiter = make(1, 10)
            limiter.hit("k", 0)
            self.assertFalse(limiter.allowed("k", 1))
            limiter.hit("k", 500)  # the cleanup empties the key just before this hit
            self.assertEqual(limiter.tracked_keys(), 1)
            self.assertFalse(limiter.allowed("k", 501))

    def test_memory(self):
        for make in REPORTED:
            limiter = make(3, 10)
            for i in range(100):
                limiter.hit(f"key{i}", i)
            self.assertEqual(limiter.tracked_keys(), 100)
            self.assertTrue(limiter.allowed("key0", 10))  # the empty key is deleted
            self.assertEqual(limiter.tracked_keys(), 99)
            self.assertTrue(limiter.allowed("never seen", 10))
            self.assertEqual(limiter.tracked_keys(), 99)
            self.assertEqual(limiter.remove_idle(60), 50)  # key1 to key50
            self.assertEqual(limiter.tracked_keys(), 49)
            self.assertEqual(limiter.remove_idle(108), 48)
            self.assertEqual(limiter.remove_idle(109), 1)
            self.assertEqual(limiter.tracked_keys(), 0)

    def test_zero_limit(self):
        for make in REPORTED:
            limiter = make(0, 10)
            limiter.hit("k", 1)
            self.assertFalse(limiter.allowed("k", 1))
            self.assertFalse(limiter.check_and_hit("k", 1000))
            self.assertEqual(limiter.tracked_keys(), 0)

    def test_two_separate_calls_can_pass_the_limit(self):
        # This is the reported race, played step by step in one thread.
        limiter = RateLimiter(3, 10)
        limiter.hit("k", 1)
        limiter.hit("k", 2)
        first, second = limiter.allowed("k", 3), limiter.allowed("k", 3)
        limiter.hit("k", 3)
        limiter.hit("k", 3)
        self.assertEqual((first, second), (True, True))
        self.assertFalse(limiter.allowed("k", 11))  # 2, 3 and 3 still count
        self.assertTrue(limiter.allowed("k", 12))
        safe = RateLimiter(3, 10)
        self.assertEqual([safe.check_and_hit("k", t) for t in (1, 2, 3, 3)],
                         [True, True, True, False])

    def test_refused_request_uses_no_quota(self):
        limiter = RateLimiter(1, 10)
        self.assertEqual([limiter.check_and_hit("k", t) for t in (0, 5, 9, 10, 19, 20)],
                         [True, False, False, True, False, True])

    def test_random_against_brute(self):
        rng = random.Random(4)
        for round_number in range(400):
            limit, window = rng.randint(0, 5), rng.randint(1, 12)
            calls = random_calls(rng, rng.randint(0, 50), late=rng.choice([0, 3, 30]))
            expected = brute_answers(limit, window, calls)
            self.assertEqual(play(RateLimiter(limit, window), calls), expected)
            if round_number % 4 == 0:
                self.assertEqual(play(ThreadSafeRateLimiter(limit, window), calls), expected)

    def test_agrees_with_the_one_call_version(self):
        rng = random.Random(11)
        for _ in range(200):
            limit, window = rng.randint(0, 4), rng.randint(1, 9)
            requests = random_requests(rng, 40)
            limiter = RateLimiter(limit, window)
            self.assertEqual([limiter.check_and_hit(key, t) for t, key in requests],
                             decide_requests(limit, window, requests))

    def test_bad_calls(self):
        for make in REPORTED:
            limiter = make(1, 10)
            for name in ("hit", "allowed", "check_and_hit"):
                for key, t in [("", 5), (None, 5), (7, 5), ("k", -1), ("k", 1.0), ("k", True)]:
                    with self.subTest(name=name, key=key, t=t):
                        self.assertRaises(ValueError, getattr(limiter, name), key, t)
            self.assertRaises(ValueError, limiter.remove_idle, -1)
            self.assertEqual(limiter.tracked_keys(), 0)

    def test_speed(self):
        started = time.perf_counter()
        limiter = RateLimiter(1000, 10 ** 9)
        for i in range(100000):  # far more hits than the limit, all inside one window
            limiter.hit("k", i)
            limiter.allowed("k", i)
        self.assertLess(time.perf_counter() - started, 3)


class SlowKey(str):
    """A key whose dictionary lookup pauses, so another thread can run in the middle of a call."""

    def __hash__(self):
        time.sleep(0.00002)
        return str.__hash__(self)


class TestReportedThreads(unittest.TestCase):
    def run_threads(self, work, count=8):
        errors = []

        def guarded(number):
            try:
                work(number)
            except Exception as error:  # reported by the main thread below
                errors.append(error)

        threads = [threading.Thread(target=guarded, args=(i,)) for i in range(count)]
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-5)
        try:
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        finally:
            sys.setswitchinterval(old)
        self.assertEqual(errors, [])

    def test_check_and_hit_never_passes_the_limit(self):
        limiter, accepted = ThreadSafeRateLimiter(50, 10), []

        def work(_):
            accepted.extend(sum(limiter.check_and_hit(SlowKey(k), 5) for _ in range(20))
                            for k in ("a", "b"))

        self.run_threads(work)
        self.assertEqual(sum(accepted), 100)  # 50 for each key

    def test_no_hit_is_lost(self):
        exact, above = ThreadSafeRateLimiter(160, 10), ThreadSafeRateLimiter(161, 10)

        def work(_):
            for _ in range(20):
                exact.hit(SlowKey("k"), 5)
                above.hit(SlowKey("k"), 5)

        self.run_threads(work)
        self.assertFalse(exact.allowed("k", 5))
        self.assertTrue(above.allowed("k", 5))

    def test_cleanup_and_calls_together(self):
        limiter = ThreadSafeRateLimiter(3, 2)

        def work(number):
            for t in range(60):
                key = SlowKey(f"key{t % 3}")
                limiter.hit(key, t)
                limiter.allowed(key, t + 2)
                if number == 0:
                    limiter.remove_idle(t)

        self.run_threads(work)
        limiter.remove_idle(1000)
        self.assertEqual(limiter.tracked_keys(), 0)


class TestOneCallRule(unittest.TestCase):
    def test_example_basic(self):
        requests = [[0, "k"], [3, "k"], [9, "k"], [10, "k"], [12, "k"], [13, "k"]]
        self.assertEqual(decide_requests(2, 10, requests),
                         [True, True, False, True, False, True])

    def test_example_separate_keys(self):
        requests = [[0, "a"], [0, "b"], [5, "a"], [10, "a"]]
        self.assertEqual(decide_requests(1, 10, requests), [True, True, False, True])

    def test_example_burst(self):
        self.assertEqual(decide_requests(3, 10, [[7, "k"]] * 5 + [[16, "k"]] + [[17, "k"]] * 4),
                         [True] * 3 + [False] * 3 + [True] * 3 + [False])

    def test_example_long_gap(self):
        requests = [[0, "k"], [0, "k"]] + [[1000000, "k"]] * 3
        self.assertEqual(decide_requests(2, 10, requests), [True, True, True, True, False])

    def test_zero_limit(self):
        self.assertEqual(decide_requests(0, 10, [[0, "k"]]), [False])
        self.assertEqual(OneCallRateLimiter(0, 10).check("k", 3), RateLimitResult(False, 0, None))

    def test_no_requests(self):
        self.assertEqual(decide_requests(1, 1, []), [])

    def test_boundary_is_half_open(self):
        self.assertEqual(decide_requests(1, 10, [[5, "k"], [14, "k"]]), [True, False])
        self.assertEqual(decide_requests(1, 10, [[5, "k"], [15, "k"]]), [True, True])

    def test_window_of_one(self):
        self.assertEqual(decide_requests(1, 1, [[0, "k"], [1, "k"], [1, "k"]]),
                         [True, True, False])

    def test_large_timestamps_stay_exact(self):
        big = 10 ** 18
        self.assertEqual(
            decide_requests(1, 10 ** 9, [[big - 10 ** 9, "k"], [big - 1, "k"], [big, "k"]]),
            [True, False, True])

    def test_random_against_brute(self):
        rng = random.Random(42)
        for _ in range(400):
            window, limit = rng.randint(1, 12), rng.randint(0, 5)
            requests = random_requests(rng, rng.randint(0, 40))
            expected = brute_decisions(window, limit, requests)
            self.assertEqual(decide_requests(limit, window, requests), expected)
            self.assertEqual(feed(SelfCleaningRateLimiter(limit, window), requests), expected)
            # With no late request, the two late-request classes agree with the base rule.
            self.assertEqual(feed(ArrivalOrderRateLimiter(limit, window), requests), expected)
            delay = rng.randint(0, 5)
            self.assertEqual(feed(LateRateLimiter(limit, window, delay), requests), expected)

    def test_keys_are_compared_exactly(self):
        # A composed and a decomposed letter look the same, but the strings differ.
        keys = ["\u00e9", "e\u0301", "E", "e", " ", "0", "\u0660"]
        requests = [[0, key] for key in keys + keys]
        self.assertEqual(decide_requests(1, 5, requests), [True] * 7 + [False] * 7)

    def test_large_input(self):
        requests = [[i // 4, "k"] for i in range(200000)]
        started = time.perf_counter()
        out = decide_requests(100000, 10 ** 9, requests)
        self.assertLess(time.perf_counter() - started, 5)
        self.assertEqual(out, [True] * 100000 + [False] * 100000)


class TestValidation(unittest.TestCase):
    def test_bad_settings(self):
        makers = [OneCallRateLimiter, SelfCleaningRateLimiter, CalendarRateLimiter,
                  ArrivalOrderRateLimiter, lambda n, w: LateRateLimiter(n, w, 0),
                  lambda n, w: MultiRuleRateLimiter([(5, 5), (n, w)]), RateLimiter,
                  ThreadSafeRateLimiter]
        for make in makers:
            for limit, window in [(1, 0), (1, -1), (-1, 1), (1, 1.5), (2.0, 1), (1, True), (1, "1")]:
                with self.subTest(limit=limit, window=window):
                    self.assertRaises(ValueError, make, limit, window)
        for delay in (-1, 1.0, True, None):
            self.assertRaises(ValueError, LateRateLimiter, 1, 1, delay)
        for rules in ([], None, "ab", [(1,)], [(1, 2, 3)], [5]):
            self.assertRaises(ValueError, MultiRuleRateLimiter, rules)
        self.assertRaises(ValueError, BurstRateLimiter, 0, 1)
        self.assertRaises(ValueError, BurstRateLimiter, 1, 0)

    def test_bad_calls_change_nothing(self):
        ordered = [OneCallRateLimiter(1, 10), SelfCleaningRateLimiter(1, 10),
                   CalendarRateLimiter(1, 10), BurstRateLimiter(1, 10), MultiRuleRateLimiter([(1, 10)])]
        for limiter in ordered + [ArrivalOrderRateLimiter(1, 10), LateRateLimiter(1, 10, 0)]:
            with self.subTest(cls=type(limiter).__name__):
                for key, t in [("", 50), (None, 50), (7, 50), ("k", -1), ("k", 1.0), ("k", True)]:
                    self.assertRaises(ValueError, limiter.allow, key, t)
                self.assertTrue(limiter.allow("k", 5))
                self.assertFalse(limiter.allow("k", 9))  # the clock did not move to 50
                self.assertFalse(limiter.allow("k", 9))
        for limiter in ordered:  # time may not go back, even for another key
            self.assertRaises(ValueError, limiter.allow, "other", 8)

    def test_bad_request_pairs(self):
        for bad in ([1], [1, "k", 2], "1k", 5):
            with self.assertRaises(ValueError):
                decide_requests(1, 10, [bad])


class TestPracticeMemory(unittest.TestCase):
    def test_example_forget_idle(self):
        limiter = OneCallRateLimiter(2, 10)
        for key, t in [("a", 0), ("b", 0), ("b", 1), ("c", 5)]:
            limiter.allow(key, t)
        self.assertEqual(limiter.tracked_keys(), 3)
        self.assertEqual(limiter.forget_idle(9), 0)
        self.assertEqual(limiter.forget_idle(10), 1)  # only a, because b still counts from 1
        self.assertEqual(limiter.tracked_keys(), 2)
        self.assertRaises(ValueError, limiter.allow, "a", 9)
        self.assertRaises(ValueError, limiter.forget_idle, 9)
        self.assertEqual(limiter.forget_idle(15), 2)
        self.assertEqual(limiter.tracked_keys(), 0)

    def test_cleanup_never_changes_a_decision(self):
        rng = random.Random(5)
        for _ in range(150):
            window, limit = rng.randint(1, 8), rng.randint(0, 3)
            requests = random_requests(rng, 40)
            limiter, out = OneCallRateLimiter(limit, window), []
            for t, key in requests:
                if rng.random() < 0.4:
                    limiter.forget_idle(t)
                out.append(limiter.allow(key, t))
            self.assertEqual(out, brute_decisions(window, limit, requests))

    def test_self_cleaning(self):
        limiter = SelfCleaningRateLimiter(1, 10)
        for i in range(10):
            limiter.allow(f"key{i}", 0)
        limiter.allow("late", 9)
        self.assertEqual(limiter.tracked_keys(), 11)
        limiter.allow("late", 10)
        self.assertEqual(limiter.tracked_keys(), 1)

    def test_self_cleaning_count_is_exact(self):
        rng = random.Random(6)
        for _ in range(100):
            window, limit = rng.randint(1, 8), rng.randint(0, 3)
            requests = random_requests(rng, 40)
            decisions = brute_decisions(window, limit, requests)
            limiter = SelfCleaningRateLimiter(limit, window)
            for i, (t, key) in enumerate(requests):
                limiter.allow(key, t)
                alive = {k for (s, k), ok in zip(requests[:i + 1], decisions)
                         if ok and s > t - window}
                self.assertEqual(limiter.tracked_keys(), len(alive))

    def test_zero_limit_stores_nothing(self):
        for limiter in (OneCallRateLimiter(0, 10), SelfCleaningRateLimiter(0, 10),
                        LateRateLimiter(0, 10, 5)):
            self.assertFalse(limiter.allow("k", 0))
            self.assertEqual(limiter.tracked_keys(), 0)


class TestLateRequests(unittest.TestCase):
    def test_example(self):
        limiter = LateRateLimiter(2, 10, 20)
        requests = [[20, "k"], [29, "k"], [19, "k"], [25, "k"], [9, "k"], [8, "k"]]
        self.assertEqual(feed(limiter, requests), [True, True, True, False, True, False])

    def test_later_acceptances_count_too(self):
        # The window that ends at 5 is empty, but 5 and 12 share the window (4, 14].
        self.assertEqual(feed(LateRateLimiter(1, 10, 20), [[12, "k"], [5, "k"], [2, "k"]]),
                         [True, False, True])

    def test_delay_limit(self):
        limiter = LateRateLimiter(5, 1, 3)
        self.assertEqual(feed(limiter, [[10, "a"], [7, "b"], [6, "b"]]), [True, True, False])
        self.assertEqual(feed(LateRateLimiter(5, 1, 0), [[10, "a"], [9, "b"], [10, "b"]]),
                         [True, False, True])

    def test_denied_request_still_moves_the_clock(self):
        limiter = LateRateLimiter(1, 10, 3)
        self.assertEqual(feed(limiter, [[10, "k"], [15, "k"], [11, "b"], [12, "b"]]),
                         [True, False, False, True])

    def test_random_against_brute(self):
        rng = random.Random(7)
        late_accepts = 0
        for _ in range(500):
            window, limit, delay = rng.randint(1, 9), rng.randint(0, 4), rng.randint(0, 14)
            requests = shuffled_requests(rng, rng.randint(0, 40))
            expected = brute_late(window, limit, delay, requests)
            self.assertEqual(feed(LateRateLimiter(limit, window, delay), requests), expected)
            # Cleanup at any moment changes no decision.
            limiter, out, latest = LateRateLimiter(limit, window, delay), [], 0
            for t, key in requests:
                late_accepts += t < latest
                out.append(limiter.allow(key, t))
                latest = max(latest, t)
                if rng.random() < 0.4:
                    limiter.forget_idle(latest)
            self.assertEqual(out, expected)
        self.assertGreater(late_accepts, 500)

    def test_forget_idle_waits_for_late_requests(self):
        limiter = LateRateLimiter(1, 10, 5)
        self.assertTrue(limiter.allow("k", 0))
        self.assertEqual(limiter.forget_idle(14), 0)  # a request at 9 may still arrive
        self.assertEqual(limiter.tracked_keys(), 1)
        self.assertEqual(limiter.forget_idle(3), 0)   # an older time is harmless
        self.assertEqual(limiter.forget_idle(15), 1)  # the earliest useful time is now 10
        self.assertEqual(limiter.tracked_keys(), 0)
        self.assertRaises(ValueError, limiter.forget_idle, -1)

    def test_example_arrival_order(self):
        requests = [[0, "a"], [30, "b"], [5, "a"], [39, "a"], [40, "a"]]
        self.assertEqual(feed(ArrivalOrderRateLimiter(1, 10), requests),
                         [True, True, True, False, True])
        self.assertEqual(feed(LateRateLimiter(1, 10, 30), requests),
                         [True, True, False, True, False])

    def test_arrival_order_against_brute(self):
        rng = random.Random(8)
        for _ in range(200):
            window, limit = rng.randint(1, 9), rng.randint(0, 4)
            requests, moved, latest = shuffled_requests(rng, 40), [], 0
            for t, key in requests:
                latest = max(latest, t)
                moved.append([latest, key])
            self.assertEqual(feed(ArrivalOrderRateLimiter(limit, window), requests),
                             brute_decisions(window, limit, moved))

    def test_many_late_requests(self):
        rng = random.Random(9)
        requests = [[i + rng.randint(0, 50), "k"] for i in range(50000)]
        started = time.perf_counter()
        feed(LateRateLimiter(50, 100, 60), requests)
        self.assertLess(time.perf_counter() - started, 5)


class TestResultFields(unittest.TestCase):
    """remaining and retry_after must match what copies of the limiter really do."""

    def test_example(self):
        limiter = OneCallRateLimiter(2, 10)
        self.assertEqual(limiter.check("k", 0), RateLimitResult(True, 1, 0))
        self.assertEqual(limiter.check("k", 3), RateLimitResult(True, 0, 0))
        self.assertEqual(limiter.check("k", 9), RateLimitResult(False, 0, 1))

    def test_random(self):
        def two_rules(r):
            return MultiRuleRateLimiter([(r.randint(1, 3), r.randint(1, 4)),
                                         (r.randint(1, 5), r.randint(4, 12))])

        makers = [lambda r: OneCallRateLimiter(r.randint(0, 4), r.randint(1, 9)),
                  lambda r: SelfCleaningRateLimiter(r.randint(0, 4), r.randint(1, 9)),
                  lambda r: CalendarRateLimiter(r.randint(0, 4), r.randint(1, 9)),
                  lambda r: BurstRateLimiter(r.randint(1, 4), r.randint(1, 6)), two_rules]
        for seed, make in enumerate(makers):
            rng, denied = random.Random(seed), 0
            with self.subTest(rule=seed):
                for _ in range(100):
                    limiter = make(rng)
                    for t, key in random_requests(rng, 25, keys="ab"):
                        result = limiter.check(key, t)
                        self.assertEqual(result.remaining, probe_remaining(limiter, key, t))
                        if result.allowed:
                            self.assertEqual(result.retry_after, 0)
                        else:
                            denied += 1
                            self.assertEqual(result.retry_after, probe_wait(limiter, key, t, 15))
                self.assertGreater(denied, 50)


class TestBurst(unittest.TestCase):
    def test_example(self):
        limiter = BurstRateLimiter(2, 5)
        self.assertEqual([limiter.check("k", t) for t in (0, 0, 4, 5)],
                         [RateLimitResult(True, 1, 0), RateLimitResult(True, 0, 0),
                          RateLimitResult(False, 0, 1), RateLimitResult(True, 0, 0)])

    def test_credit_never_exceeds_capacity(self):
        limiter = BurstRateLimiter(2, 5)
        limiter.allow("k", 0)
        self.assertEqual([limiter.allow("k", 1000) for _ in range(3)], [True, True, False])

    def test_differs_from_the_exact_rule(self):
        # The average rate is 2 per 10 units, yet three requests fit inside 10 units.
        requests = [[0, "k"], [0, "k"], [5, "k"]]
        self.assertEqual(feed(BurstRateLimiter(2, 5), requests), [True, True, True])
        self.assertEqual(decide_requests(2, 10, requests), [True, True, False])

    def test_random_against_step_by_step_refill(self):
        rng = random.Random(23)
        for _ in range(200):
            capacity, interval = rng.randint(1, 4), rng.randint(1, 6)
            requests, expected = random_requests(rng, 40), []
            credit, now = {k: capacity * interval for k in "abc"}, 0
            for t, key in requests:
                while now < t:  # one time unit at a time
                    now += 1
                    for k in credit:
                        credit[k] = min(capacity * interval, credit[k] + 1)
                expected.append(credit[key] >= interval)
                credit[key] -= interval * expected[-1]
            self.assertEqual(feed(BurstRateLimiter(capacity, interval), requests), expected)


class TestCalendar(unittest.TestCase):
    def test_example_double_burst(self):
        requests = [[9, "k"]] * 3 + [[10, "k"]] * 3
        self.assertEqual(feed(CalendarRateLimiter(2, 10), requests),
                         [True, True, False, True, True, False])
        self.assertEqual(decide_requests(2, 10, requests), [True, True] + [False] * 4)

    def test_random_against_brute(self):
        rng = random.Random(21)
        for _ in range(200):
            window, limit = rng.randint(1, 9), rng.randint(0, 4)
            requests, counts, expected = random_requests(rng, 40), {}, []
            for t, key in requests:
                block = (key, t // window)
                expected.append(counts.get(block, 0) < limit)
                counts[block] = counts.get(block, 0) + expected[-1]
            self.assertEqual(feed(CalendarRateLimiter(limit, window), requests), expected)


class TestMultiRule(unittest.TestCase):
    def test_example(self):
        limiter = MultiRuleRateLimiter([(2, 1), (3, 10)])
        self.assertEqual([limiter.check("k", t) for t in (0, 0, 0, 1, 2, 10)],
                         [RateLimitResult(True, 1, 0), RateLimitResult(True, 0, 0),
                          RateLimitResult(False, 0, 1), RateLimitResult(True, 0, 0),
                          RateLimitResult(False, 0, 8), RateLimitResult(True, 1, 0)])

    def test_zero_limit_blocks(self):
        self.assertEqual(MultiRuleRateLimiter([(5, 5), (0, 1)]).check("k", 0),
                         RateLimitResult(False, 0, None))

    def test_random_against_brute(self):
        rng = random.Random(24)
        for _ in range(200):
            rules = [(rng.randint(0 if rng.random() < 0.1 else 1, 5), rng.randint(1, 10))
                     for _ in range(rng.randint(1, 3))]
            requests, accepted, expected = random_requests(rng, 40), [], []
            for t, key in requests:
                ok = all(sum(k == key and s > t - w for s, k in accepted) < n for n, w in rules)
                expected.append(ok)
                if ok:
                    accepted.append((t, key))
            self.assertEqual(feed(MultiRuleRateLimiter(rules), requests), expected)


class TestGate(unittest.TestCase):
    def test_any_rule_fits(self):
        now = [0]
        makers = [lambda: OneCallRateLimiter(2, 10), lambda: SelfCleaningRateLimiter(2, 10),
                  lambda: CalendarRateLimiter(2, 10), lambda: BurstRateLimiter(2, 10),
                  lambda: MultiRuleRateLimiter([(2, 10)])]
        for make in makers:
            now[0] = 0
            gate = RequestGate(make, lambda: now[0])
            self.assertEqual([gate.allow("k") for _ in range(3)], [True, True, False])
            self.assertTrue(gate.check("v").allowed)
            now[0] = 20
            self.assertTrue(gate.allow("k"))
            self.assertRaises(ValueError, gate.allow, "")

    def test_many_threads_never_pass_the_limit(self):
        ticks, tick_lock = [0], threading.Lock()

        def clock():  # a new, larger value on each read
            with tick_lock:
                ticks[0] += 1
                value = ticks[0]
            time.sleep(0.00001)  # invites a thread switch between the read and the use
            return value

        gate = RequestGate(lambda: OneCallRateLimiter(50, 10 ** 9), clock)
        totals, errors = [], []

        def worker():
            try:
                totals.append([sum(gate.allow(k) for _ in range(40)) for k in ("a", "b", "c")])
            except Exception as error:  # reported by the main thread below
                errors.append(error)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual([sum(column) for column in zip(*totals)], [50, 50, 50])



class TestAdversarial(unittest.TestCase):
    def test_late_request_checks_every_group_it_joins(self):
        # With limit 2, a request at 10 would sit between 5 and 14. The group 5, 10, 14 spans 9.
        requests = [[5, "k"], [14, "k"], [10, "k"], [4, "k"], [15, "k"]]
        self.assertEqual(feed(LateRateLimiter(2, 10, 20), requests), [True, True, False, True, True])
        # One unit more room on the right makes the same late request fit.
        self.assertEqual(feed(LateRateLimiter(2, 10, 20), [[5, "k"], [15, "k"], [10, "k"]]),
                         [True, True, True])

    def test_late_burst_with_equal_timestamps(self):
        limiter = LateRateLimiter(3, 10, 50)
        requests = [[40, "k"]] + [[31, "k"]] * 3 + [[30, "k"]] * 3
        self.assertEqual(feed(limiter, requests),
                         [True, True, True, False, True, False, False])

    def test_two_rules_with_the_same_window(self):
        limiter = MultiRuleRateLimiter([(3, 10), (1, 10), (2, 10)])
        self.assertEqual(limiter.check("k", 0), RateLimitResult(True, 0, 0))
        self.assertEqual(limiter.check("k", 9), RateLimitResult(False, 0, 1))
        self.assertEqual(limiter.check("k", 10), RateLimitResult(True, 0, 0))

    def test_denied_requests_do_not_slow_the_refill(self):
        limiter = BurstRateLimiter(1, 5)
        self.assertEqual([limiter.allow("k", t) for t in range(6)], [True] + [False] * 4 + [True])

    def test_self_cleaning_after_a_long_gap(self):
        limiter = SelfCleaningRateLimiter(2, 10)
        for i in range(1000):
            limiter.allow(f"key{i}", 0)
            limiter.allow(f"key{i}", 0)
        self.assertTrue(limiter.allow("key7", 10 ** 18))
        self.assertEqual(limiter.tracked_keys(), 1)


if __name__ == "__main__":
    unittest.main()
