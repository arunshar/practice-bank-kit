import copy
import random
import threading
import time
import unittest

from solution import (
    BurstRateLimiter,
    CalendarRateLimiter,
    CompactBurstRateLimiter,
    EstimatingRateLimiter,
    CustomLimitRateLimiter,
    RateLimiter,
    RateLimitResult,
    ReplacementRateLimiter,
    RequestGate,
    SelfCleaningRateLimiter,
    decide_requests,
    solve_text,
)


def brute_decisions(limit, window, requests):
    """Rescan every earlier accepted request for each decision."""
    accepted, out = [], []
    for t, user in requests:
        used = sum(1 for s, u in accepted if u == user and t - window < s <= t)
        out.append(used < limit)
        if used < limit:
            accepted.append((t, user))
    return out


def random_requests(rng, count, users="abc", max_step=4):
    t, out = 0, []
    for _ in range(count):
        t += rng.choice([0, 0, 1, rng.randint(0, max_step)])
        out.append([t, rng.choice(users)])
    return out


def feed(limiter, requests):
    return [limiter.allow(user, t) for t, user in requests]


def probe_wait(limiter, user, t, horizon):
    """Smallest wait that gets a request accepted, found by trying each one on a copy."""
    for wait in range(1, horizon + 1):
        if copy.deepcopy(limiter).allow(user, t + wait):
            return wait
    return None


def probe_remaining(limiter, user, t):
    trial, count = copy.deepcopy(limiter), 0
    while trial.allow(user, t):
        count += 1
    return count


class TestExact(unittest.TestCase):
    def test_source_example(self):
        requests = [[1, "u1"], [2, "u1"], [3, "u1"], [11, "u1"], [12, "u1"]]
        self.assertEqual(decide_requests(2, 10, requests), [True, True, False, True, True])

    def test_expiry_example(self):
        requests = [[0, "u"], [1, "u"], [9, "u"], [10, "u"]]
        self.assertEqual(decide_requests(2, 10, requests), [True, True, False, True])

    def test_separate_users(self):
        requests = [[0, "a"], [0, "b"], [0, "a"], [10, "a"]]
        self.assertEqual(decide_requests(1, 10, requests), [True, True, False, True])

    def test_denied_request_uses_no_quota(self):
        self.assertEqual(
            decide_requests(1, 10, [[0, "u"], [5, "u"], [10, "u"]]), [True, False, True])

    def test_zero_limit(self):
        self.assertEqual(decide_requests(0, 10, [[0, "u"]]), [False])
        self.assertEqual(RateLimiter(0, 10).check("u", 3), RateLimitResult(False, 0, None))

    def test_no_requests(self):
        self.assertEqual(decide_requests(1, 1, []), [])

    def test_check_fields(self):
        limiter = RateLimiter(2, 10)
        self.assertEqual(limiter.check("u", 0), RateLimitResult(True, 1, 0))
        self.assertEqual(limiter.check("u", 1), RateLimitResult(True, 0, 0))
        self.assertEqual(limiter.check("u", 9), RateLimitResult(False, 0, 1))

    def test_boundary_is_half_open(self):
        self.assertEqual(decide_requests(1, 10, [[5, "u"], [14, "u"]]), [True, False])
        self.assertEqual(decide_requests(1, 10, [[5, "u"], [15, "u"]]), [True, True])

    def test_equal_timestamps(self):
        self.assertEqual(decide_requests(2, 1, [[7, "u"]] * 3), [True, True, False])

    def test_window_of_one(self):
        self.assertEqual(decide_requests(1, 1, [[0, "u"], [1, "u"], [1, "u"]]),
                         [True, True, False])

    def test_large_timestamps_stay_exact(self):
        big = 10 ** 18
        self.assertEqual(
            decide_requests(1, 10 ** 9, [[big - 10 ** 9, "u"], [big - 1, "u"], [big, "u"]]),
            [True, False, True])

    def test_random_against_brute(self):
        rng = random.Random(11)
        for _ in range(400):
            window, limit = rng.randint(1, 12), rng.randint(0, 5)
            requests = random_requests(rng, rng.randint(0, 40))
            expected = brute_decisions(limit, window, requests)
            self.assertEqual(decide_requests(limit, window, requests), expected)
            self.assertEqual(feed(ReplacementRateLimiter(limit, window), requests), expected)
            self.assertEqual(feed(SelfCleaningRateLimiter(limit, window), requests), expected)

    def test_no_window_position_ever_exceeds_the_limit(self):
        # The rule covers every window (s, s + window], not only those that end at a request.
        rng = random.Random(17)
        for _ in range(100):
            window, limit = rng.randint(1, 8), rng.randint(1, 4)
            requests = random_requests(rng, 40, users="a")
            kept = [t for (t, _), ok in zip(requests, decide_requests(limit, window, requests)) if ok]
            for start in range(-window, requests[-1][0] + 1):
                self.assertLessEqual(sum(start < t <= start + window for t in kept), limit)

    def test_user_ids_are_compared_exactly(self):
        # A composed and a decomposed letter look the same, but the strings differ.
        ids = ["\u00e9", "e\u0301", "E", "e", " ", "0", "\u0660"]
        requests = [[0, user] for user in ids + ids]
        self.assertEqual(decide_requests(1, 5, requests), [True] * 7 + [False] * 7)

    def test_large_input(self):
        requests = [[i // 4, "u"] for i in range(200000)]
        started = time.perf_counter()
        out = decide_requests(100000, 10 ** 9, requests)
        self.assertLess(time.perf_counter() - started, 5)
        self.assertEqual(sum(out), 100000)
        self.assertFalse(any(out[100000:]))


class TestText(unittest.TestCase):
    def test_source_example(self):
        text = "2 10 5\n1 u1\n2 u1\n3 u1\n11 u1\n12 u1\n"
        self.assertEqual(solve_text(text).split(), ["true", "true", "false", "true", "true"])

    def test_output_is_one_line_per_request(self):
        self.assertEqual(solve_text("1 10 3\n0 a\n0 b\n0 a"), "true\ntrue\nfalse")

    def test_line_endings_and_user_ids(self):
        self.assertEqual(solve_text("1 10 2\r\n0 a\r\n0 a\r\n\r\n"), "true\nfalse")
        self.assertEqual(solve_text("1 10 3\n0 a b\n0 a c\n0 a b\n"), "true\ntrue\nfalse")
        # U+2028 is a line break for str.splitlines, but here it is part of the id.
        self.assertEqual(solve_text("1 10 2\n0 a\u2028b\n0 a\u2028b"), "true\nfalse")
        self.assertEqual(solve_text("1 10 2\n0 7\n0 07"), "true\ntrue")

    def test_no_requests(self):
        self.assertEqual(solve_text("1 10 0\n"), "")

    def test_malformed_text(self):
        for text in ("", "2 10", "2 10 1 1\n1 u", "2 10 2\n1 u", "2 10 1\n1 u\n2 u",
                     "2 10 1\n1", "2 10 2\n\n1 u", "2 10 1\n-1 u", "2 10 1\n+1 u",
                     "2 10 1\n1.0 u", "2 10 1\n1_0 u", "2 10 1\n\u0661 u", "2 10 1\n\u00b2 u",
                     "x 10 1\n1 u", "2 0 1\n1 u", "2 10 2\n5 u\n4 u"):
            with self.subTest(text=text):
                self.assertRaises(ValueError, solve_text, text)

    def test_random_against_brute(self):
        rng = random.Random(31)
        for _ in range(150):
            limit, window = rng.randint(1, 4), rng.randint(1, 9)
            requests = random_requests(rng, rng.randint(1, 30))
            text = "\n".join([f"{limit} {window} {len(requests)}"]
                             + [f"{t} {user}" for t, user in requests])
            expected = ["true" if ok else "false" for ok in brute_decisions(limit, window, requests)]
            self.assertEqual(solve_text(text).split("\n"), expected)

    def test_largest_stated_size(self):
        count = 200000
        lines = [f"{10 ** 18 - count + i} user{i % 1000}" for i in range(count)]
        started = time.perf_counter()
        out = solve_text("\n".join([f"3 {10 ** 9} {count}"] + lines)).split("\n")
        self.assertLess(time.perf_counter() - started, 5)
        self.assertEqual((len(out), out.count("true")), (count, 3000))


class TestCustomLimits(unittest.TestCase):
    def test_example(self):
        limiter = CustomLimitRateLimiter(1, 10, {"vip": 3, "blocked": 0})
        self.assertEqual([limiter.allow("vip", 0) for _ in range(4)], [True, True, True, False])
        self.assertEqual([limiter.allow("other", 0) for _ in range(2)], [True, False])
        self.assertEqual(limiter.check("blocked", 0), RateLimitResult(False, 0, None))
        self.assertEqual(limiter.check("vip", 4), RateLimitResult(False, 0, 6))
        self.assertEqual(limiter.check("vip", 10), RateLimitResult(True, 2, 0))

    def test_settings_are_checked_and_copied(self):
        for limits in ({"": 1}, {"u": -1}, {"u": True}, {"u": 1.5}, {3: 1}):
            self.assertRaises(ValueError, CustomLimitRateLimiter, 1, 10, limits)
        self.assertRaises(ValueError, CustomLimitRateLimiter, -1, 10, {})
        self.assertRaises(ValueError, CustomLimitRateLimiter, 1, 0, {})
        limits = {"u": 2}
        limiter = CustomLimitRateLimiter(1, 10, limits)
        limits["u"] = 0
        self.assertEqual([limiter.allow("u", 0) for _ in range(3)], [True, True, False])

    def test_random_against_brute_per_user(self):
        rng = random.Random(32)
        for _ in range(200):
            window = rng.randint(1, 9)
            limits = {"a": rng.randint(0, 4), "b": rng.randint(0, 4)}
            requests = random_requests(rng, 40)
            got = feed(CustomLimitRateLimiter(2, window, limits), requests)
            for user, limit in {**limits, "c": 2}.items():
                own = [r for r in requests if r[1] == user]
                self.assertEqual([ok for ok, r in zip(got, requests) if r[1] == user],
                                 brute_decisions(limit, window, own))


class TestValidation(unittest.TestCase):
    def test_bad_settings(self):
        for cls in (RateLimiter, ReplacementRateLimiter, SelfCleaningRateLimiter,
                    CalendarRateLimiter, EstimatingRateLimiter):
            for window, limit in [(0, 1), (-1, 1), (1, -1), (1.5, 1), (1, 2.0), (True, 1), ("1", 1)]:
                with self.subTest(cls=cls.__name__, window=window, limit=limit):
                    self.assertRaises(ValueError, cls, limit, window)
        for cls in (BurstRateLimiter, CompactBurstRateLimiter):
            self.assertRaises(ValueError, cls, 0, 1)
            self.assertRaises(ValueError, cls, 1, 0)

    def test_bad_calls_change_nothing(self):
        calls = [RateLimiter(1, 10).allow, ReplacementRateLimiter(1, 10).allow,
                 SelfCleaningRateLimiter(1, 10).allow, CalendarRateLimiter(1, 10).allow,
                 EstimatingRateLimiter(1, 10).allow, BurstRateLimiter(1, 10).allow,
                 CompactBurstRateLimiter(1, 10).allow]
        for call in calls:
            for user, t in [("", 50), (None, 50), (7, 50), ("u", -1), ("u", 1.0), ("u", True)]:
                with self.assertRaises(ValueError):
                    call(user, t)
            self.assertTrue(call("u", 5))  # the clock did not move to 50
            with self.assertRaises(ValueError):
                call("v", 4)  # time may not go back, even for another user
            self.assertFalse(call("u", 5))

    def test_bad_request_pairs(self):
        for bad in ([1], [1, "u", 2], "1u", 5):
            with self.assertRaises(ValueError):
                decide_requests(1, 10, [bad])


class TestResultFields(unittest.TestCase):
    """remaining and retry_after must match what copies of the limiter really do."""

    def check_fields(self, make, horizon, seed):
        rng = random.Random(seed)
        denied = 0
        for _ in range(120):
            limiter = make(rng)
            for t, user in random_requests(rng, 25, users="ab"):
                result = limiter.check(user, t)
                self.assertEqual(result.remaining, probe_remaining(limiter, user, t))
                if result.allowed:
                    self.assertEqual(result.retry_after, 0)
                else:
                    denied += 1
                    self.assertEqual(result.retry_after, probe_wait(limiter, user, t, horizon))
        self.assertGreater(denied, 50)

    def test_window_rules(self):
        for seed, cls in enumerate((RateLimiter, SelfCleaningRateLimiter,
                                    CalendarRateLimiter, EstimatingRateLimiter)):
            with self.subTest(cls=cls.__name__):
                self.check_fields(lambda r: cls(r.randint(0, 4), r.randint(1, 9)), 30, seed)

    def test_burst_rules(self):
        for seed, cls in enumerate((BurstRateLimiter, CompactBurstRateLimiter)):
            with self.subTest(cls=cls.__name__):
                self.check_fields(lambda r: cls(r.randint(1, 4), r.randint(1, 6)), 30, seed)


class TestAdversarial(unittest.TestCase):
    RULES = (RateLimiter, SelfCleaningRateLimiter, CalendarRateLimiter,
             EstimatingRateLimiter, BurstRateLimiter, CompactBurstRateLimiter)

    def test_moving_the_clock_far_ahead_changes_nothing(self):
        # A float anywhere in the time arithmetic would break this near 10 ** 18.
        rng = random.Random(41)
        for cls in self.RULES:
            for _ in range(60):
                first, second = rng.randint(1, 4), rng.randint(1, 9)
                offset = second * (10 ** 18 // second)
                near, far = cls(first, second), cls(first, second)
                for t, user in random_requests(rng, 30, users="ab"):
                    self.assertEqual(far.check(user, t + offset), near.check(user, t))

    def test_a_storm_of_rejections_never_delays_the_retry_time(self):
        for cls in self.RULES:
            limiter = cls(1, 10)
            self.assertTrue(limiter.allow("u", 0))
            ready = limiter.check("u", 1).retry_after + 1
            for t in range(2, ready):
                self.assertEqual(limiter.check("u", t), RateLimitResult(False, 0, ready - t))
            self.assertTrue(limiter.allow("u", ready), cls.__name__)

    def test_custom_limits_with_cleanup(self):
        limiter = CustomLimitRateLimiter(1, 5, {"blocked": 0, "vip": 2})
        for user, t in [("blocked", 0), ("vip", 0), ("other", 0), ("vip", 1)]:
            limiter.allow(user, t)
        self.assertEqual(limiter.tracked_users(), 2)  # nothing is stored for "blocked"
        self.assertEqual(limiter.forget_idle(5), 1)
        self.assertEqual(limiter.check("vip", 5), RateLimitResult(True, 0, 0))


class TestStaleState(unittest.TestCase):
    def test_forget_idle(self):
        limiter = RateLimiter(2, 10)
        for user, t in [("a", 0), ("b", 0), ("b", 1), ("c", 5)]:
            limiter.allow(user, t)
        self.assertEqual(limiter.tracked_users(), 3)
        self.assertEqual(limiter.forget_idle(9), 0)
        self.assertEqual(limiter.forget_idle(10), 1)  # only a: b still counts from time 1
        self.assertEqual(limiter.tracked_users(), 2)
        self.assertRaises(ValueError, limiter.allow, "a", 9)
        self.assertEqual(limiter.forget_idle(15), 2)
        self.assertEqual(limiter.tracked_users(), 0)

    def test_cleanup_never_changes_a_decision(self):
        rng = random.Random(5)
        for _ in range(150):
            window, limit = rng.randint(1, 8), rng.randint(0, 3)
            requests = random_requests(rng, 40)
            limiter, out = RateLimiter(limit, window), []
            for t, user in requests:
                if rng.random() < 0.4:
                    limiter.forget_idle(t)
                out.append(limiter.allow(user, t))
            self.assertEqual(out, brute_decisions(limit, window, requests))

    def test_self_cleaning(self):
        limiter = SelfCleaningRateLimiter(1, 10)
        for i in range(10):
            limiter.allow(f"user{i}", 0)
        limiter.allow("late", 9)
        self.assertEqual(limiter.tracked_users(), 11)
        limiter.allow("late", 10)
        self.assertEqual(limiter.tracked_users(), 1)

    def test_zero_limit_stores_nothing(self):
        for limiter in (RateLimiter(0, 10), SelfCleaningRateLimiter(0, 10)):
            self.assertFalse(limiter.allow("u", 0))
            self.assertEqual(limiter.tracked_users(), 0)


class TestCalendar(unittest.TestCase):
    def test_double_burst_at_a_boundary(self):
        requests = [[9, "u"], [9, "u"], [9, "u"], [10, "u"], [10, "u"], [10, "u"]]
        self.assertEqual(feed(CalendarRateLimiter(2, 10), requests),
                         [True, True, False, True, True, False])
        self.assertEqual(decide_requests(2, 10, requests),
                         [True, True, False, False, False, False])

    def test_random_against_brute(self):
        rng = random.Random(21)
        for _ in range(200):
            window, limit = rng.randint(1, 9), rng.randint(0, 4)
            requests, counts, expected = random_requests(rng, 40), {}, []
            for t, user in requests:
                key = (user, t // window)
                expected.append(counts.get(key, 0) < limit)
                counts[key] = counts.get(key, 0) + expected[-1]
            self.assertEqual(feed(CalendarRateLimiter(limit, window), requests), expected)


class TestEstimate(unittest.TestCase):
    def test_too_strict_and_too_loose(self):
        # Ten at time 0 have expired at 10, but the estimate still counts them.
        strict = [[0, "u"]] * 10 + [[10, "u"]]
        self.assertFalse(feed(EstimatingRateLimiter(10, 10), strict)[-1])
        self.assertTrue(decide_requests(10, 10, strict)[-1])
        # Ten at time 9 all count at 14, but the estimate weighs them as six.
        loose = [[9, "u"]] * 10 + [[14, "u"]] * 5
        self.assertEqual(feed(EstimatingRateLimiter(10, 10), loose)[10:], [True] * 4 + [False])
        self.assertEqual(decide_requests(10, 10, loose)[10:], [False] * 5)

    def test_random_against_brute(self):
        rng = random.Random(22)
        for _ in range(200):
            window, limit = rng.randint(1, 9), rng.randint(0, 4)
            requests, counts, expected = random_requests(rng, 40, max_step=9), {}, []
            for t, user in requests:
                block, elapsed = divmod(t, window)
                used = (counts.get((user, block - 1), 0) * (window - elapsed)
                        + counts.get((user, block), 0) * window)
                expected.append(used + window <= limit * window)
                counts[user, block] = counts.get((user, block), 0) + expected[-1]
            self.assertEqual(feed(EstimatingRateLimiter(limit, window), requests), expected)


class TestBurst(unittest.TestCase):
    RULES = (BurstRateLimiter, CompactBurstRateLimiter)

    def test_burst_then_refill(self):
        for cls in self.RULES:
            limiter = cls(2, 5)
            self.assertEqual(limiter.check("u", 0), RateLimitResult(True, 1, 0))
            self.assertEqual(limiter.check("u", 0), RateLimitResult(True, 0, 0))
            self.assertEqual(limiter.check("u", 4), RateLimitResult(False, 0, 1))
            self.assertEqual(limiter.check("u", 5), RateLimitResult(True, 0, 0))

    def test_credit_never_exceeds_capacity(self):
        for cls in self.RULES:
            limiter = cls(2, 5)
            limiter.allow("u", 0)
            self.assertEqual([limiter.allow("u", 1000) for _ in range(3)], [True, True, False])

    def test_differs_from_the_exact_rule(self):
        # The average rate is 2 per 10 units, yet three requests fit inside 10 units.
        requests = [[0, "u"], [0, "u"], [5, "u"]]
        for cls in self.RULES:
            self.assertEqual(feed(cls(2, 5), requests), [True, True, True])
        self.assertEqual(decide_requests(2, 10, requests), [True, True, False])

    def test_random_against_step_by_step_refill(self):
        rng = random.Random(23)
        for _ in range(200):
            capacity, interval = rng.randint(1, 4), rng.randint(1, 6)
            requests, expected = random_requests(rng, 40), []
            credit, now = {u: capacity * interval for u in "abc"}, 0
            for t, user in requests:
                while now < t:  # one time unit at a time
                    now += 1
                    for u in credit:
                        credit[u] = min(capacity * interval, credit[u] + 1)
                expected.append(credit[user] >= interval)
                credit[user] -= interval * expected[-1]
            for cls in self.RULES:
                self.assertEqual(feed(cls(capacity, interval), requests), expected)


class TestGate(unittest.TestCase):
    def test_any_rule_fits(self):
        now = [0]
        makers = [lambda: RateLimiter(2, 10), lambda: SelfCleaningRateLimiter(2, 10),
                  lambda: CalendarRateLimiter(2, 10), lambda: EstimatingRateLimiter(2, 10),
                  lambda: BurstRateLimiter(2, 10), lambda: CompactBurstRateLimiter(2, 10)]
        for make in makers:
            now[0] = 0
            gate = RequestGate(make, lambda: now[0])
            self.assertEqual([gate.allow("u") for _ in range(3)], [True, True, False])
            self.assertTrue(gate.check("v").allowed)
            now[0] = 20
            self.assertTrue(gate.allow("u"))
            self.assertRaises(ValueError, gate.allow, "")

    def test_many_threads_never_pass_the_limit(self):
        ticks, tick_lock = [0], threading.Lock()

        def clock():  # a new, larger value on each read
            with tick_lock:
                ticks[0] += 1
                value = ticks[0]
            time.sleep(0.00001)  # invites a thread switch between the read and the use
            return value

        gate = RequestGate(lambda: RateLimiter(50, 10 ** 9), clock)
        totals, errors = [], []

        def worker():
            try:
                totals.append([sum(gate.allow(u) for _ in range(40)) for u in ("a", "b", "c")])
            except Exception as error:  # reported by the main thread below
                errors.append(error)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual([sum(column) for column in zip(*totals)], [50, 50, 50])


if __name__ == "__main__":
    unittest.main()
