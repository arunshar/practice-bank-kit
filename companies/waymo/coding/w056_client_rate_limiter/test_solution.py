"""Tests for w056. They import only public names from solution."""
import math
import random
import threading
import time
import unittest
from fractions import Fraction

from solution import AlignedWindowLimiter, AnyWindowLimiter, RateLimiter, RedisRateLimiter


class Clock:
    """A clock that the test sets by hand."""

    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


def decide(limiter, clock, requests):
    out = []
    for when, client in requests:
        clock.now = when
        out.append(limiter.allow(client))
    return out


# Slow arithmetic widens the gap between reading the state and writing it back,
# so a limiter without a lock lets several threads through.
class SlowTime(float):
    def __sub__(self, other):
        time.sleep(0.002)
        return float(self) - other

    def __floordiv__(self, other):
        time.sleep(0.002)
        return float(self) // other


class SlowLimit(int):
    def __le__(self, other):  # used for `count >= limit`
        time.sleep(0.002)
        return int(self) <= other

    def __gt__(self, other):  # used for `count < limit`
        time.sleep(0.002)
        return int(self) > other


class SlowId(str):
    """A client id that is slow to look up, so that first requests overlap."""

    def __hash__(self):
        time.sleep(0.002)
        return str.__hash__(self)


def hammer(call, threads=20):
    start = threading.Barrier(threads)
    results = []

    def work():
        start.wait()
        results.append(call())

    workers = [threading.Thread(target=work) for _ in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    return results


class RateLimiterTests(unittest.TestCase):
    def test_example_burst_and_refill(self):
        clock = Clock()
        limiter = RateLimiter(2, 1, clock)
        requests = [(0, "a"), (0, "a"), (0, "a"), (0, "b"), (1, "a"), (1, "a")]
        self.assertEqual(decide(limiter, clock, requests),
                         [True, True, False, True, True, False])

    def test_credit_is_capped_at_capacity(self):
        clock = Clock()
        limiter = RateLimiter(3, 1, clock)
        requests = [(0, "a")] * 3 + [(1000, "a")] * 4
        self.assertEqual(decide(limiter, clock, requests), [True] * 6 + [False])

    def test_partial_credit_adds_up_and_denials_cost_nothing(self):
        clock = Clock()
        limiter = RateLimiter(1, 0.5, clock)  # one credit every 2 time units
        times = [0, 0.5, 1, 1.5, 2, 3, 4]
        self.assertEqual(decide(limiter, clock, [(t, "a") for t in times]),
                         [True, False, False, False, True, False, True])

    def test_expected_drip_rate(self):
        clock = Clock()
        limiter = RateLimiter(5, 2, clock)
        accepted = 0
        for step in range(401):  # 100 time units, four requests per unit
            clock.now = step * 0.25
            accepted += limiter.allow("a")
        self.assertEqual(accepted, 5 + 2 * 100)

    def test_fractional_capacity(self):
        clock = Clock()
        limiter = RateLimiter(1.5, 1, clock)
        self.assertEqual(decide(limiter, clock, [(0, "a"), (0, "a"), (0.5, "a"), (0.5, "a")]),
                         [True, False, True, False])

    def test_clock_that_goes_back_earns_nothing_twice(self):
        clock = Clock()
        limiter = RateLimiter(1, 1, clock)
        requests = [(10, "a"), (5, "a"), (10, "a"), (10.5, "a"), (11, "a")]
        self.assertEqual(decide(limiter, clock, requests), [True, False, False, False, True])

    def test_default_clock(self):
        limiter = RateLimiter(2, 0.001)
        self.assertEqual([limiter.allow("a") for _ in range(3)], [True, True, False])

    def test_bad_settings(self):
        for capacity, rate in [(0, 1), (0.5, 1), (-1, 1), (1, 0), (1, -2), (True, 1),
                               (1, math.inf), (math.nan, 1), ("2", 1)]:
            with self.subTest(capacity=capacity, rate=rate), self.assertRaises(ValueError):
                RateLimiter(capacity, rate)

    def test_bad_client_and_bad_clock(self):
        clock = Clock()
        limiter = RateLimiter(1, 1, clock)
        for bad in ["", None, 7]:
            with self.subTest(client=bad), self.assertRaises(ValueError):
                limiter.allow(bad)
        for bad in [math.nan, math.inf, "1", None]:
            clock.now = bad
            with self.subTest(now=bad), self.assertRaises(ValueError):
                limiter.allow("a")
        clock.now = 0
        self.assertTrue(limiter.allow("a"))  # the failed calls used no credit

    def test_threads_cannot_spend_one_credit_twice(self):
        limiter = RateLimiter(3, 1, lambda: SlowTime(0.0))
        limiter.allow("a")  # later calls then run the refill arithmetic
        self.assertEqual(sum(hammer(lambda: limiter.allow("a"))), 2)

    def test_threads_create_one_record_per_client(self):
        limiter = RateLimiter(1, 1, lambda: 0)
        client = SlowId("new")
        self.assertEqual(sum(hammer(lambda: limiter.allow(client), threads=8)), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        for _ in range(400):
            capacity = rng.randint(1, 5)
            rate = Fraction(rng.randint(1, 6), rng.randint(1, 6))
            clock = Clock()
            limiter = RateLimiter(capacity, rate, clock)
            accepted = {"a": [], "b": []}
            now = Fraction(0)
            for _ in range(40):
                now += Fraction(rng.choice([0, 0, 1, 2, 3, 9]), rng.randint(1, 4))
                client = rng.choice("ab")
                past = accepted[client]
                # Every span that starts at an accepted request must hold at most
                # capacity + rate * length requests, counting the new one.
                expected = all(len(past) - i + 1 <= capacity + rate * (now - s)
                               for i, s in enumerate(past))
                clock.now = now
                self.assertEqual(limiter.allow(client), expected)
                if expected:
                    past.append(now)


class WindowTests(unittest.TestCase):
    def test_aligned_example_allows_a_double_burst_at_the_edge(self):
        clock = Clock()
        limiter = AlignedWindowLimiter(2, 10, clock)
        times = [9, 9, 9, 10, 10, 10]
        self.assertEqual(decide(limiter, clock, [(t, "a") for t in times]),
                         [True, True, False, True, True, False])

    def test_any_window_example(self):
        clock = Clock()
        limiter = AnyWindowLimiter(2, 10, clock)
        times = [9, 9, 10, 18, 19, 19, 19]
        self.assertEqual(decide(limiter, clock, [(t, "a") for t in times]),
                         [True, True, False, False, True, True, False])

    def test_zero_limit_and_separate_clients(self):
        for cls in (AlignedWindowLimiter, AnyWindowLimiter):
            self.assertFalse(cls(0, 10, Clock()).allow("a"))
            limiter = cls(1, 10, Clock())
            self.assertEqual([limiter.allow(c) for c in "abab"], [True, True, False, False])

    def test_clock_that_goes_back(self):
        for cls in (AlignedWindowLimiter, AnyWindowLimiter):
            clock = Clock()
            limiter = cls(1, 10, clock)
            self.assertEqual(decide(limiter, clock, [(20, "a"), (5, "a"), (20, "a")]),
                             [True, False, False])

    def test_bad_input(self):
        for cls in (AlignedWindowLimiter, AnyWindowLimiter):
            for limit, window in [(-1, 1), (1.5, 1), (True, 1), (1, 0), (1, -1), (1, math.inf)]:
                with self.subTest(cls=cls, limit=limit, window=window):
                    with self.assertRaises(ValueError):
                        cls(limit, window)
            with self.assertRaises(ValueError):
                cls(1, 1, Clock()).allow("")

    def test_threads(self):
        for cls in (AlignedWindowLimiter, AnyWindowLimiter):
            with self.subTest(cls=cls):
                limiter = cls(SlowLimit(3), 10, lambda: SlowTime(0.0))
                self.assertEqual(sum(hammer(lambda: limiter.allow("a"))), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(561)
        for _ in range(300):
            limit, window = rng.randint(0, 4), rng.randint(1, 8)
            clock = Clock()
            aligned = AlignedWindowLimiter(limit, window, clock)
            sliding = AnyWindowLimiter(limit, window, clock)
            in_blocks, in_spans = [], []
            now = rng.randint(-20, 0)
            for _ in range(40):
                now += rng.choice([0, 0, 1, 2, window, window + 1])
                clock.now = now
                block_ok = sum(s // window == now // window for s in in_blocks) < limit
                span_ok = sum(now - window < s <= now for s in in_spans) < limit
                self.assertEqual(aligned.allow("a"), block_ok)
                self.assertEqual(sliding.allow("a"), span_ok)
                if block_ok:
                    in_blocks.append(now)
                if span_ok:
                    in_spans.append(now)


class AdversarialTests(unittest.TestCase):
    def test_non_ascii_ids_are_distinct_clients(self):
        limiter = RateLimiter(1, 1, lambda: 0)
        for client in ("1", "\u00b9", "\u0661", "\u00e9", "e\u0301", " ", "a", "A"):
            self.assertTrue(limiter.allow(client), repr(client))
            self.assertFalse(limiter.allow(client), repr(client))

    def test_negative_times(self):
        for cls, args in ((RateLimiter, (1, 1)), (AlignedWindowLimiter, (1, 1)),
                          (AnyWindowLimiter, (1, 1))):
            clock = Clock()
            limiter = cls(*args, clock)
            with self.subTest(cls=cls):
                self.assertEqual(
                    decide(limiter, clock, [(-3, "a"), (-3, "a"), (-2, "a"), (0, "a")]),
                    [True, False, True, True])

    def test_bad_prefix(self):
        with self.assertRaises(ValueError):
            RedisRateLimiter(1, 1, None, prefix=5)


class FakeStore:
    """Stands in for a Redis client. It applies the documented contract in Python."""

    def __init__(self):
        self.now = 0.0
        self.data = {}
        self.calls = []
        self.error = None
        self.lock = threading.Lock()

    def eval(self, script, numkeys, key, capacity, refill_rate):
        self.calls.append((script, numkeys, key, capacity, refill_rate))
        if self.error is not None:
            raise self.error
        with self.lock:
            tokens, updated = self.data.get(key, (capacity, self.now))
            tokens = min(capacity, tokens + (self.now - updated) * refill_rate)
            allowed = tokens >= 1
            self.data[key] = (tokens - allowed, self.now)
            return int(allowed)


class StoreDown(Exception):
    pass


class RedisTests(unittest.TestCase):
    def test_two_servers_share_one_quota(self):
        store = FakeStore()
        first, second = RedisRateLimiter(2, 1, store), RedisRateLimiter(2, 1, store)
        self.assertEqual([first.allow("a"), second.allow("a"), first.allow("a")],
                         [True, True, False])
        self.assertTrue(second.allow("b"))
        store.now = 1.0
        self.assertEqual([second.allow("a"), first.allow("a")], [True, False])

    def test_one_call_per_request_with_the_documented_arguments(self):
        store = FakeStore()
        RedisRateLimiter(3, 0.5, store, prefix="p:").allow("a")
        self.assertEqual(len(store.calls), 1)
        script, *rest = store.calls[0]
        self.assertEqual(rest, [1, "p:a", 3, 0.5])
        self.assertIn("redis.call", script)

    def test_default_prefix(self):
        store = FakeStore()
        RedisRateLimiter(1, 1, store).allow("a")
        self.assertEqual(store.calls[0][2], "rate:a")

    def test_unreachable_store_closed_by_default_and_open_on_request(self):
        for error in (ConnectionError(), TimeoutError()):
            store = FakeStore()
            store.error = error
            self.assertIs(RedisRateLimiter(1, 1, store).allow("a"), False)
            self.assertIs(RedisRateLimiter(1, 1, store, fail_open=True).allow("a"), True)

    def test_custom_unreachable_error(self):
        store = FakeStore()
        store.error = StoreDown()
        limiter = RedisRateLimiter(1, 1, store, fail_open=True, unreachable_errors=(StoreDown,))
        self.assertTrue(limiter.allow("a"))

    def test_other_errors_reach_the_caller(self):
        store = FakeStore()
        store.error = RuntimeError("bad script")
        with self.assertRaises(RuntimeError):
            RedisRateLimiter(1, 1, store, fail_open=True).allow("a")

    def test_bad_input_never_reaches_the_store(self):
        store = FakeStore()
        for capacity, rate in [(0, 1), (1, 0), (Fraction(3, 2), 1), (1, Fraction(1, 3))]:
            with self.assertRaises(ValueError):
                RedisRateLimiter(capacity, rate, store)
        with self.assertRaises(ValueError):
            RedisRateLimiter(1, 1, store).allow("")
        self.assertEqual(store.calls, [])


if __name__ == "__main__":
    unittest.main()
