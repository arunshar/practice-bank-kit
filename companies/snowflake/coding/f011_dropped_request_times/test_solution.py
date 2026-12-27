import random
import sys
import threading
import unittest
from fractions import Fraction

from solution import (DEFAULT_RULES, OnlineLimiter, Rule, RuleLimiter,
                      dropped_by_token_bucket, dropped_counting_all, dropped_requests,
                      dropped_with_reordering)


def brute_accepted_only(times, rules):
    """Recount the whole history for every request."""
    accepted, dropped = [], []
    for t in times:
        if all(sum(1 for a in accepted if t - w < a <= t) + 1 <= k for k, w in rules):
            accepted.append(t)
        else:
            dropped.append(t)
    return dropped


def brute_all_arrivals(times, rules):
    dropped = []
    for i, t in enumerate(times):
        if any(sum(1 for a in times[:i + 1] if t - w < a) > k for k, w in rules):
            dropped.append(t)
    return dropped


def random_rules(rng):
    return [(rng.randint(0, 5), rng.randint(1, 8)) for _ in range(rng.randint(1, 3))]


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(dropped_requests([0.1, 0.2, 0.3, 0.4, 5.0]), [0.4])

    def test_default_rules(self):
        self.assertEqual([tuple(r) for r in DEFAULT_RULES], [(3, 1), (20, 10)])

    def test_empty(self):
        self.assertEqual(dropped_requests([]), [])

    def test_one_instant(self):
        self.assertEqual(dropped_requests([7] * 5), [7, 7])

    def test_exactly_one_second_apart(self):
        self.assertEqual(dropped_requests([0, 0, 0, 1, 1, 1, 1]), [1])
        self.assertEqual(dropped_requests([0, 0, 0, 0.999, 1]), [0.999])

    def test_only_ten_second_rule_blocks(self):
        times = [s for s in range(7) for _ in range(3)]
        self.assertEqual(dropped_requests(times), [6])
        self.assertEqual(dropped_requests(times, [Rule(3, 1)]), [])

    def test_ten_second_edge(self):
        times = [0] * 3 + [s for s in range(1, 6) for _ in range(3)] + [6, 6]
        self.assertEqual(dropped_requests(times + [9.999, 10, 10, 10, 10]), [9.999, 10])

    def test_dropped_requests_use_no_quota(self):
        self.assertEqual(dropped_requests([0, 0.5, 0.6, 0.9, 1.0, 1.1]), [0.9, 1.1])

    def test_a_drop_by_one_rule_does_not_charge_the_other(self):
        # The request at 1 fails only the long rule and must not enter the short one.
        rules = [Rule(1, 2), Rule(1, 1)]
        self.assertEqual(dropped_requests([0, 1, 2], rules), [1])
        self.assertEqual(dropped_requests([0, 1, 2], rules[::-1]), [1])

    def test_decimal_edges_are_exact(self):
        # 4.1 - 1 < 3.1 in floats.
        self.assertEqual(dropped_requests([3.1, 3.1, 3.1, 4.1]), [])
        for tenth in range(0, 400):
            a, b = float(f"{tenth // 10}.{tenth % 10}"), float(f"{tenth // 10 + 1}.{tenth % 10}")
            self.assertEqual(dropped_requests([a, b], [Rule(1, 1)]), [], (a, b))

    def test_original_values_come_back(self):
        out = dropped_requests([0.5] * 4)
        self.assertIsInstance(out[0], float)

    def test_zero_limit_no_rules_fraction_and_negative_time(self):
        self.assertEqual(dropped_requests([1, 2], [Rule(0, 1)]), [1, 2])
        self.assertEqual(dropped_requests([1] * 9, []), [])
        third = Fraction(1, 3)
        self.assertEqual(dropped_requests([third, third + 1], [Rule(1, 1)]), [])
        self.assertEqual(dropped_requests([-1, -0.5, 0], [Rule(1, 1)]), [-0.5])

    def test_invalid(self):
        for bad in ([2, 1], [float("nan")], [float("inf")], ["1"], [None], [True]):
            for f in (dropped_requests, dropped_counting_all,
                      lambda x: dropped_by_token_bucket(x, 1, 1)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    f(bad)
        for rule in ((-1, 1), (1, 0), (1, -1), (1.5, 1), (True, 1), (1, "1")):
            for f in (dropped_requests, dropped_counting_all):
                with self.subTest(rule=rule), self.assertRaises(ValueError):
                    f([1], [rule])

    def test_streaming_and_rejected_input_keeps_state(self):
        limiter = RuleLimiter([Rule(1, 10)])
        self.assertTrue(limiter.allow(5))
        with self.assertRaises(ValueError):
            limiter.allow(4)
        self.assertFalse(limiter.allow(14))
        self.assertTrue(limiter.allow(15))

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(600):
            rules = random_rules(rng)
            ticks = sorted(rng.randint(0, 30) for _ in range(rng.randint(0, 40)))
            self.assertEqual(dropped_requests(ticks, rules), brute_accepted_only(ticks, rules))
            # Tenths of a second as floats must behave like the same integer ticks.
            wide = [(k, w * 10) for k, w in rules]
            fine = sorted(rng.randint(0, 200) for _ in range(rng.randint(0, 40)))
            want = [t / 10 for t in brute_accepted_only(fine, wide)]
            self.assertEqual(dropped_requests([t / 10 for t in fine], rules), want)

    def test_no_window_ever_exceeds_a_rule(self):
        rng = random.Random(3)
        times = sorted(rng.randint(0, 600) for _ in range(900))
        limiter = RuleLimiter([Rule(3, 10), Rule(20, 100)])
        kept = [t for t in times if limiter.allow(t)]
        for limit, window in ((3, 10), (20, 100)):
            for start in range(-100, 601):
                self.assertLessEqual(sum(start < t <= start + window for t in kept), limit)

    def test_large_input(self):
        times = [i // 5 for i in range(100000)]
        # Ten-second blocks repeat: 3 a second for 6 seconds, then 2, then none.
        self.assertEqual(100000 - len(dropped_requests(times)), 2000 * 20)


class CountAllTests(unittest.TestCase):
    TIMES = [1] * 4 + [2] * 3 + [3] * 3 + [4] * 3 + [5] * 3 + [6] * 3 + [7] * 2

    def test_the_two_readings_differ(self):
        self.assertEqual(dropped_counting_all(self.TIMES), [1, 7])
        self.assertEqual(dropped_requests(self.TIMES), [1])

    def test_both_rules_list_a_request_once(self):
        self.assertEqual(dropped_counting_all([5] * 22), [5] * 19)

    def test_edges(self):
        self.assertEqual(dropped_counting_all([]), [])
        self.assertEqual(dropped_counting_all([0, 0, 0, 1]), [])
        self.assertEqual(dropped_counting_all([3.1, 4.1], [Rule(1, 1)]), [])
        self.assertEqual(dropped_counting_all([0], [Rule(0, 1)]), [0])
        # Steady overload: every request after the first is dropped.
        self.assertEqual(dropped_counting_all([0, 1, 2, 3], [Rule(1, 2)]), [1, 2, 3])
        self.assertEqual(dropped_requests([0, 1, 2, 3], [Rule(1, 2)]), [1, 3])

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(600):
            rules = random_rules(rng)
            times = sorted(rng.randint(0, 30) for _ in range(rng.randint(0, 40)))
            self.assertEqual(dropped_counting_all(times, rules), brute_all_arrivals(times, rules))


class OnlineTests(unittest.TestCase):
    def test_runs_now_or_waits(self):
        clock = FakeClock()
        limiter = OnlineLimiter([Rule(2, 10)], clock)
        futures = [limiter.submit(lambda i=i: i) for i in range(3)]
        self.assertEqual([f.done() for f in futures], [True, True, False])
        self.assertEqual(limiter.next_wakeup(), 10)
        clock.now = 9
        self.assertEqual(limiter.run_ready(), 0)
        clock.now = 10
        self.assertEqual(limiter.next_wakeup(), 10)
        self.assertEqual(limiter.run_ready(), 1)
        self.assertEqual([f.result(0) for f in futures], [0, 1, 2])
        self.assertIsNone(limiter.next_wakeup())

    def test_every_rule_is_checked(self):
        clock = FakeClock()
        limiter = OnlineLimiter([Rule(1, 1), Rule(2, 10)], clock)
        limiter.submit(int)
        clock.now = 1
        limiter.submit(int)
        third = limiter.submit(int)
        self.assertEqual(limiter.next_wakeup(), 10)  # the short rule alone would say 2
        clock.now = 2
        self.assertEqual(limiter.run_ready(), 0)
        clock.now = 10
        limiter.run_ready()
        self.assertTrue(third.done())

    def test_failure_uses_no_quota(self):
        limiter = OnlineLimiter([Rule(1, 10), Rule(1, 5)], FakeClock())
        bad = limiter.submit(lambda: 1 // 0)
        self.assertIsInstance(bad.exception(0), ZeroDivisionError)
        self.assertEqual(limiter.submit(lambda: "ok").result(0), "ok")
        self.assertFalse(limiter.submit(int).done())

    def test_waiting_work_is_rechecked_after_a_refund(self):
        limiter = OnlineLimiter([Rule(1, 10)], FakeClock())
        inner = []

        def fail_later():
            inner.append(limiter.submit(lambda: "ran"))
            self.assertFalse(inner[0].done())  # the reservation still counts
            raise RuntimeError("boom")

        outer = limiter.submit(fail_later)
        self.assertIsInstance(outer.exception(0), RuntimeError)
        self.assertEqual(inner[0].result(0), "ran")

    def test_refund_removes_the_right_reservation(self):
        clock = FakeClock()
        limiter = OnlineLimiter([Rule(2, 10)], clock)

        def slow_failure():
            clock.now = 5
            limiter.submit(int)
            raise RuntimeError

        limiter.submit(slow_failure)
        clock.now = 6
        self.assertTrue(limiter.submit(int).done())
        self.assertFalse(limiter.submit(int).done())
        self.assertEqual(limiter.next_wakeup(), 15)  # 5 + 10, because 0 was refunded

    def test_refund_after_expiry(self):
        clock = FakeClock()
        limiter = OnlineLimiter([Rule(1, 10)], clock)

        def very_slow_failure():
            clock.now = 20
            limiter.submit(int)
            raise RuntimeError

        limiter.submit(very_slow_failure)
        self.assertFalse(limiter.submit(int).done())
        self.assertEqual(limiter.next_wakeup(), 30)

    def test_order_cancel_and_drain(self):
        clock, starts = FakeClock(), []
        limiter = OnlineLimiter([Rule(2, 1), Rule(3, 10)], clock)
        futures = [limiter.submit(lambda i=i: starts.append((i, clock.now))) for i in range(7)]
        self.assertTrue(futures[4].cancel())
        limiter.run_until_idle(clock.sleep)
        self.assertEqual(starts, [(0, 0), (1, 0), (2, 1), (3, 10), (5, 10), (6, 11)])

    def test_clock_that_goes_back(self):
        clock = FakeClock(100)
        limiter = OnlineLimiter([Rule(1, 10)], clock)
        limiter.submit(int)
        clock.now = 50
        self.assertFalse(limiter.submit(int).done())
        self.assertEqual(limiter.next_wakeup(), 110)

    def test_slow_handler_does_not_block_others(self):
        limiter = OnlineLimiter([Rule(5, 10)], FakeClock())
        started, finish = threading.Event(), threading.Event()

        def slow():
            started.set()
            finish.wait(5)

        first = threading.Thread(target=limiter.submit, args=(slow,), daemon=True)
        first.start()
        self.assertTrue(started.wait(5))
        result = []
        second = threading.Thread(target=lambda: result.append(limiter.submit(int)), daemon=True)
        second.start()
        second.join(2)
        finished_early = bool(result) and result[0].done()
        finish.set()
        first.join(5)
        self.assertTrue(finished_early)

    def test_many_threads_never_exceed_the_limit(self):
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for _ in range(40):
                limiter = OnlineLimiter([Rule(7, 10), Rule(9, 20)], FakeClock())
                ran, gate = [], threading.Barrier(8)

                def work():
                    gate.wait()
                    for _ in range(10):
                        limiter.submit(lambda: ran.append(1))

                threads = [threading.Thread(target=work) for _ in range(8)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()
                self.assertEqual(len(ran), 7)
        finally:
            sys.setswitchinterval(old)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            OnlineLimiter([Rule(0, 1)])  # work would wait forever
        with self.assertRaises(ValueError):
            OnlineLimiter([Rule(1, 0)])
        with self.assertRaises(ValueError):
            OnlineLimiter().submit(None)


class ReorderingTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(dropped_with_reordering([0, 2, 1, 5, 2, 3], 2, [Rule(1, 2)]),
                         ([1, 3], [2]))

    def test_delay_edge(self):
        self.assertEqual(dropped_with_reordering([10, 8, 7.9], 2), ([], [7.9]))
        self.assertEqual(dropped_with_reordering([1, 0], 0), ([], [0]))
        self.assertEqual(dropped_with_reordering([], 1), ([], []))
        for bad in (-1, float("nan"), "1"):
            with self.assertRaises(ValueError):
                dropped_with_reordering([1], bad)

    def test_random_against_sorting(self):
        rng = random.Random(13)
        for _ in range(500):
            rules, delay = random_rules(rng), rng.randint(0, 6)
            arrivals = [i // 2 + rng.randint(0, 9) for i in range(rng.randint(0, 40))]
            on_time, late = [], []
            for i, t in enumerate(arrivals):
                (late if t < max(arrivals[:i + 1]) - delay else on_time).append(t)
            self.assertEqual(dropped_with_reordering(arrivals, delay, rules),
                             (brute_accepted_only(sorted(on_time), rules), late))


class TokenBucketTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(dropped_by_token_bucket([0, 0, 0, 0.25, 0.5, 1], 2, 2), [0, 0.25])
        self.assertEqual(dropped_by_token_bucket([], 2, 2), [])
        self.assertEqual(dropped_by_token_bucket([0.0] + [i / 10 for i in range(1, 9)], 1, 10), [])

    def test_a_bucket_does_not_enforce_the_window_rule(self):
        times = [0, 0, 0, 0.5, 0.9]
        self.assertEqual(dropped_by_token_bucket(times, 3, 3), [])
        self.assertEqual(dropped_requests(times), [0.5, 0.9])

    def test_invalid(self):
        for capacity, rate in ((0, 1), (1.5, 1), (True, 1), (1, 0), (1, -1), (1, "1")):
            with self.assertRaises(ValueError):
                dropped_by_token_bucket([0], capacity, rate)

    def test_random_against_burst_bound(self):
        # A request fits when, from each accepted request j onward, the number of
        # accepted requests stays at or below capacity + rate * elapsed.
        rng = random.Random(14)
        for _ in range(400):
            capacity, rate = rng.randint(1, 4), Fraction(rng.randint(1, 6), rng.randint(1, 6))
            times = sorted(rng.randint(0, 20) for _ in range(rng.randint(0, 30)))
            kept, want = [], []
            for t in times:
                if all(len(kept) - j + 1 <= capacity + rate * (t - kept[j])
                       for j in range(len(kept))):
                    kept.append(t)
                else:
                    want.append(t)
            self.assertEqual(dropped_by_token_bucket(times, capacity, rate), want)


class AdversarialTests(unittest.TestCase):
    def test_each_rule_causes_its_own_drop(self):
        # The extra request at 1 breaks only the short rule. The third request at 7
        # breaks only the long rule.
        times = [1] * 4 + [s for s in range(2, 7) for _ in range(3)] + [7] * 3
        self.assertEqual(dropped_requests(times), [1, 7])
        self.assertEqual(dropped_requests(times, [Rule(3, 1)]), [1])
        self.assertEqual(dropped_requests(times, [Rule(20, 10)]), [7, 7])

    def test_negative_and_tiny_decimal_edges(self):
        rule = [Rule(1, 0.1)]
        self.assertEqual(dropped_requests([-0.3, -0.2, -0.1, 0.0, 0.1], rule), [])
        self.assertEqual(dropped_requests([0.2, 0.3, 0.39999999, 0.4], rule), [0.39999999])
        self.assertEqual(dropped_requests([1e-7, 1.0000001], [Rule(1, 1)]), [])

    def test_online_edge_and_refund_for_a_base_exception(self):
        clock = FakeClock()
        limiter = OnlineLimiter([Rule(1, 1), Rule(2, 10)], clock)

        def stop():
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            limiter.submit(stop)
        self.assertTrue(limiter.submit(int).done())  # the quota came back in both rules
        waiting = limiter.submit(int)
        clock.now = 0.999
        self.assertEqual(limiter.run_ready(), 0)
        clock.now = 1
        self.assertEqual(limiter.run_ready(), 1)
        self.assertTrue(waiting.done())


if __name__ == "__main__":
    unittest.main()
