import math
import random
import threading
import time
import unittest
from fractions import Fraction

from solution import (
    CalendarRateLimiter,
    EstimatingRateLimiter,
    LeakyBucketQueue,
    LeasedTokens,
    RateLimiter,
    Rule,
    RuleBasedLimiter,
    TokenBucket,
    UserTokenBuckets,
    run_commands,
)


def random_requests(rng, count, users="abc", max_step=4):
    t, out = 0, []
    for _ in range(count):
        t += rng.choice([0, 0, 1, rng.randint(0, max_step)])
        out.append((rng.choice(users), t))
    return out


def feed(limiter, requests):
    return [limiter.allow(user, t) for user, t in requests]


def brute_window(limit, window, requests):
    """Rescan every earlier accepted request for each decision."""
    accepted, out = [], []
    for user, t in requests:
        used = sum(1 for u, s in accepted if u == user and t - window < s <= t)
        out.append(used < limit)
        if used < limit:
            accepted.append((user, t))
    return out


def run_threads(count, work):
    """Start all threads at one moment. Return their results and errors."""
    barrier, results, errors = threading.Barrier(count), [], []

    def body(index):
        try:
            barrier.wait()
            results.append(work(index))
        except Exception as error:  # reported by the calling test
            errors.append(error)

    threads = [threading.Thread(target=body, args=(i,)) for i in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results, errors


class SlowInt(int):
    """An int whose comparisons pause, so a compare-then-subtract race shows up."""

    def __lt__(self, other):
        time.sleep(0.0002)
        return int(self) < other

    def __le__(self, other):
        time.sleep(0.0002)
        return int(self) <= other

    def __gt__(self, other):
        time.sleep(0.0002)
        return int(self) > other

    def __ge__(self, other):
        time.sleep(0.0002)
        return int(self) >= other


class SlowKey(str):
    """A string whose hash pauses, so a look-up-then-insert race shows up."""

    def __hash__(self):
        time.sleep(0.0002)
        return str.__hash__(self)

    def __eq__(self, other):
        return str.__eq__(self, other)


class TestSlidingWindow(unittest.TestCase):
    def test_example(self):
        requests = [("u", 0), ("u", 1), ("u", 9), ("u", 10)]
        self.assertEqual(feed(RateLimiter(2, 10), requests), [True, True, False, True])

    def test_separate_users(self):
        requests = [("a", 0), ("b", 0), ("a", 0), ("a", 10)]
        self.assertEqual(feed(RateLimiter(1, 10), requests), [True, True, False, True])

    def test_denied_request_uses_no_quota(self):
        self.assertEqual(feed(RateLimiter(1, 10), [("u", 0), ("u", 5), ("u", 10)]),
                         [True, False, True])

    def test_edge_at_exactly_one_window(self):
        self.assertEqual(feed(RateLimiter(1, 10), [("u", 5), ("u", 14)]), [True, False])
        self.assertEqual(feed(RateLimiter(1, 10), [("u", 5), ("u", 15)]), [True, True])

    def test_equal_timestamps(self):
        self.assertEqual(feed(RateLimiter(2, 1), [("u", 7)] * 3), [True, True, False])

    def test_zero_limit(self):
        self.assertFalse(RateLimiter(0, 10).allow("u", 0))

    def test_logger_warm_up(self):
        # One accepted request per key in ten seconds.
        requests = [("foo", 1), ("bar", 2), ("foo", 3), ("bar", 8), ("foo", 10), ("foo", 11)]
        self.assertEqual(feed(RateLimiter(1, 10), requests),
                         [True, True, False, False, False, True])

    def test_large_timestamps(self):
        big = 10 ** 18
        self.assertEqual(feed(RateLimiter(1, 10), [("u", big), ("u", big + 9), ("u", big + 10)]),
                         [True, False, True])

    def test_random_against_brute(self):
        rng = random.Random(10)
        for _ in range(400):
            limit, window = rng.randint(0, 5), rng.randint(1, 12)
            requests = random_requests(rng, rng.randint(0, 40))
            self.assertEqual(feed(RateLimiter(limit, window), requests),
                             brute_window(limit, window, requests))

    def test_large_input(self):
        limiter = RateLimiter(50000, 10 ** 9)
        started = time.perf_counter()
        accepted = sum(limiter.allow("u", i) for i in range(200000))
        self.assertLess(time.perf_counter() - started, 5)
        self.assertEqual(accepted, 50000)


class TestValidation(unittest.TestCase):
    def test_bad_window_settings(self):
        for cls in (RateLimiter, CalendarRateLimiter, EstimatingRateLimiter):
            for limit, window in [(-1, 1), (1, 0), (1, -1), (1.0, 1), (1, 1.5), (True, 1), ("1", 1)]:
                with self.subTest(cls=cls.__name__, limit=limit, window=window):
                    self.assertRaises(ValueError, cls, limit, window)
        self.assertRaises(ValueError, LeakyBucketQueue, 0, 1)
        self.assertRaises(ValueError, LeakyBucketQueue, 1, -1)

    def test_bad_calls_change_nothing(self):
        for make in (RateLimiter, CalendarRateLimiter, EstimatingRateLimiter):
            limiter = make(1, 10)
            for user, t in [("", 50), (None, 50), (7, 50), ("u", -1), ("u", 1.0), ("u", True)]:
                self.assertRaises(ValueError, limiter.allow, user, t)
            self.assertTrue(limiter.allow("u", 5))  # the clock did not move to 50
            self.assertRaises(ValueError, limiter.allow, "v", 4)
            self.assertFalse(limiter.allow("u", 5))

    def test_bad_bucket_settings(self):
        bad = [(0, 1), (0.5, 1), (-1, 1), (1, 0), (1, -2), (math.nan, 1), (1, math.inf),
               (True, 1), ("5", 1), (1, None)]
        for cls in (TokenBucket, UserTokenBuckets):
            for capacity, rate in bad:
                with self.subTest(cls=cls.__name__, capacity=capacity, rate=rate):
                    self.assertRaises(ValueError, cls, capacity, rate)

    def test_bad_bucket_calls_change_nothing(self):
        bucket = TokenBucket(2, 1)
        for now, cost in [(-1, 1), (math.nan, 1), (math.inf, 1), ("0", 1), (True, 1),
                          (0, 0), (0, -1), (0, 1.0), (0, True)]:
            with self.subTest(now=now, cost=cost):
                self.assertRaises(ValueError, bucket.allow, now, cost)
        self.assertTrue(bucket.allow(0, 2))
        self.assertFalse(bucket.allow(0))
        self.assertRaises(ValueError, UserTokenBuckets(1, 1).allow, "", 0)


class TestTokenBucket(unittest.TestCase):
    CALLS = [(0, 2), (0, 1), (0.5, 1), (1, 1), (10, 3), (10, 2)]
    EXPECTED = [True, False, False, True, False, True]

    def test_example(self):
        bucket = TokenBucket(2, 1)
        self.assertEqual([bucket.allow(now, cost) for now, cost in self.CALLS], self.EXPECTED)

    def test_example_as_text(self):
        text = "2 1\n6\n" + "\n".join(f"ALLOW {now} {cost}" for now, cost in self.CALLS)
        self.assertEqual(run_commands(text).split("\n"),
                         ["true", "false", "false", "true", "false", "true"])

    def test_starts_full_and_default_cost_is_one(self):
        bucket = TokenBucket(3, 1)
        self.assertEqual([bucket.allow(0) for _ in range(4)], [True, True, True, False])

    def test_refill_stops_at_capacity(self):
        bucket = TokenBucket(2, 5)
        self.assertEqual([bucket.allow(1000) for _ in range(3)], [True, True, False])

    def test_denied_call_takes_nothing(self):
        bucket = TokenBucket(5, 1)
        self.assertTrue(bucket.allow(0, 3))
        self.assertFalse(bucket.allow(0, 3))
        self.assertTrue(bucket.allow(0, 2))

    def test_older_time_adds_nothing_and_does_not_rewind(self):
        bucket = TokenBucket(2, 1)
        self.assertTrue(bucket.allow(10, 2))
        self.assertFalse(bucket.allow(5))
        self.assertFalse(bucket.allow(10))  # a rewind to 5 would have earned five tokens
        self.assertTrue(bucket.allow(11))

    def test_older_time_can_still_spend(self):
        bucket = TokenBucket(3, 1)
        self.assertTrue(bucket.allow(10))
        self.assertEqual([bucket.allow(4) for _ in range(3)], [True, True, False])

    def test_exact_decimals_in_text(self):
        # One tenth of a token per second, asked every second.
        text = "1 0.1\n11\n" + "\n".join(f"ALLOW {t} 1" for t in range(11))
        self.assertEqual(run_commands(text).split("\n"),
                         ["true"] + ["false"] * 9 + ["true"])

    def test_text_input_edges(self):
        self.assertEqual(run_commands(""), "")
        self.assertEqual(run_commands("1 1\n0\n"), "")
        self.assertEqual(run_commands("1e9 1000000000\n1\nALLOW 0.0 1000000000\n"), "true")
        for bad in ("1 1", "1\n1\nALLOW 0 1", "1 1\n2\nALLOW 0 1", "1 1\n1\nTAKE 0 1",
                    "1 1\n1\nALLOW 0", "1 1\n1\nALLOW -1 1", "1 1\n1\nALLOW nan 1",
                    "1 1\n1\nALLOW 0 1.5", "1 1\n1\nALLOW 0 \u0661", "0 1\n1\nALLOW 0 1",
                    "1 1\n1\nALLOW 0 0"):
            with self.subTest(text=bad):
                self.assertRaises(ValueError, run_commands, bad)

    def test_random_against_small_steps(self):
        # The brute force refills in steps of a quarter second.
        rng = random.Random(12)
        for _ in range(300):
            capacity, rate = rng.randint(1, 6), Fraction(rng.randint(1, 12), rng.randint(1, 5))
            bucket, tokens, tick = TokenBucket(capacity, rate), Fraction(capacity), 0
            for _ in range(40):
                for _ in range(rng.choice([0, 0, 1, rng.randint(0, 8)])):
                    tick += 1
                    tokens = min(Fraction(capacity), tokens + rate / 4)
                cost = rng.randint(1, 4)
                expected = tokens >= cost
                if expected:
                    tokens -= cost
                self.assertEqual(bucket.allow(Fraction(tick, 4), cost), expected)

    def test_large_text_input(self):
        text = "1000 3.5\n200000\n" + "\n".join(f"ALLOW {i / 10} 1" for i in range(200000))
        started = time.perf_counter()
        out = run_commands(text).split("\n")
        self.assertLess(time.perf_counter() - started, 6)
        # Every token that existed by the last call was spent.
        self.assertEqual(out.count("true"), math.floor(1000 + Fraction(7, 2) * Fraction(199999, 10)))


class TestThreads(unittest.TestCase):
    def test_shared_bucket_never_overspends(self):
        bucket = TokenBucket(20, 1)
        results, errors = run_threads(
            8, lambda _: sum(bucket.allow(0, SlowInt(1)) for _ in range(10)))
        self.assertEqual(errors, [])
        self.assertEqual(sum(results), 20)

    def test_one_refill_is_earned_once(self):
        bucket = TokenBucket(20, 1)
        self.assertTrue(bucket.allow(0, 20))
        results, errors = run_threads(
            8, lambda _: sum(bucket.allow(SlowInt(7), 1) for _ in range(5)))
        self.assertEqual(errors, [])
        self.assertEqual(sum(results), 7)

    def test_new_user_gets_one_bucket(self):
        buckets = UserTokenBuckets(3, 1)
        for name in range(20):
            results, errors = run_threads(8, lambda _: buckets.allow(SlowKey(f"user{name}"), 0))
            self.assertEqual(errors, [])
            self.assertEqual(sum(results), 3)

    def test_users_are_separate(self):
        buckets = UserTokenBuckets(2, 1)
        self.assertTrue(buckets.allow("a", 0, 2))
        self.assertFalse(buckets.allow("a", 0))
        self.assertTrue(buckets.allow("b", 0, 2))
        self.assertTrue(buckets.allow("a", 1))

    def test_leases_from_many_threads(self):
        shared = TokenBucket(103, 1)

        def work(_):
            lease = LeasedTokens(shared, 5)
            return sum(lease.allow(0) for _ in range(60))

        results, errors = run_threads(4, work)
        self.assertEqual(errors, [])
        # Each worker keeps asking until it is denied, so no token is left over.
        self.assertEqual(sum(results), 103)


class TestLeases(unittest.TestCase):
    def test_takes_a_batch_then_single_tokens(self):
        shared = TokenBucket(5, 1)
        lease = LeasedTokens(shared, 4)
        self.assertTrue(lease.allow(0))
        self.assertFalse(shared.allow(0, 2))  # four of the five are gone
        self.assertEqual([lease.allow(0) for _ in range(5)], [True] * 4 + [False])
        self.assertTrue(lease.allow(1))

    def test_total_stays_within_what_was_earned(self):
        rng = random.Random(13)
        for _ in range(200):
            capacity, rate = rng.randint(1, 8), rng.randint(1, 3)
            shared = TokenBucket(capacity, rate)
            leases = [LeasedTokens(shared, rng.randint(1, 4)) for _ in range(3)]
            now = spent = 0
            for _ in range(60):
                now += rng.choice([0, 0, 0, 1])
                spent += rng.choice(leases).allow(now)
                self.assertLessEqual(spent, capacity + rate * now)

    def test_bad_batch(self):
        for batch in (0, -1, 1.5, True):
            self.assertRaises(ValueError, LeasedTokens, TokenBucket(1, 1), batch)


class TestLeakyBucket(unittest.TestCase):
    def test_spacing_and_overflow(self):
        queue = LeakyBucketQueue(5, 10)
        self.assertEqual([queue.schedule("u", 0) for _ in range(4)], [0, 5, 10, None])
        self.assertEqual(queue.schedule("v", 0), 0)
        self.assertEqual(queue.schedule("u", 5), 15)  # a wait of exactly 10 is accepted
        self.assertEqual(queue.schedule("u", 100), 100)

    def test_invalid_calls(self):
        queue = LeakyBucketQueue(5, 0)
        self.assertEqual(queue.schedule("u", 3), 3)
        self.assertRaises(ValueError, queue.schedule, "u", 2)
        self.assertRaises(ValueError, queue.schedule, "", 4)
        self.assertIsNone(queue.schedule("u", 7))
        self.assertEqual(queue.schedule("u", 8), 8)

    def test_random_gaps(self):
        rng = random.Random(14)
        for _ in range(100):
            interval, max_wait = rng.randint(1, 5), rng.randint(0, 10)
            queue, starts = LeakyBucketQueue(interval, max_wait), []
            for user, t in random_requests(rng, 40, users="a"):
                earliest = max(t, starts[-1] + interval) if starts else t
                got = queue.schedule(user, t)
                self.assertEqual(got, earliest if earliest - t <= max_wait else None)
                if got is not None:
                    starts.append(got)


class TestCheaperWindows(unittest.TestCase):
    def test_double_burst_at_a_block_edge(self):
        requests = [("u", 9)] * 3 + [("u", 10)] * 3
        self.assertEqual(feed(CalendarRateLimiter(2, 10), requests),
                         [True, True, False, True, True, False])
        self.assertEqual(feed(RateLimiter(2, 10), requests), [True, True] + [False] * 4)

    def test_estimate_can_be_too_strict_and_too_loose(self):
        strict = [("u", 0)] * 10 + [("u", 10)]
        self.assertFalse(feed(EstimatingRateLimiter(10, 10), strict)[-1])
        self.assertTrue(feed(RateLimiter(10, 10), strict)[-1])
        loose = [("u", 9)] * 10 + [("u", 14)] * 5
        self.assertEqual(feed(EstimatingRateLimiter(10, 10), loose)[10:], [True] * 4 + [False])
        self.assertEqual(feed(RateLimiter(10, 10), loose)[10:], [False] * 5)

    def test_random_against_brute(self):
        rng = random.Random(15)
        for _ in range(200):
            limit, window = rng.randint(0, 4), rng.randint(1, 9)
            requests = random_requests(rng, 40, max_step=9)
            blocks, weighted, fixed, estimate = {}, {}, [], []
            for user, t in requests:
                block, elapsed = divmod(t, window)
                fixed.append(blocks.get((user, block), 0) < limit)
                blocks[user, block] = blocks.get((user, block), 0) + fixed[-1]
                guess = (Fraction(weighted.get((user, block - 1), 0) * (window - elapsed), window)
                         + weighted.get((user, block), 0))
                estimate.append(guess + 1 <= limit)
                weighted[user, block] = weighted.get((user, block), 0) + estimate[-1]
            self.assertEqual(feed(CalendarRateLimiter(limit, window), requests), fixed)
            self.assertEqual(feed(EstimatingRateLimiter(limit, window), requests), estimate)


class TestRules(unittest.TestCase):
    def test_most_specific_rule_wins(self):
        limiter = RuleBasedLimiter(Rule(1, 10))
        limiter.set_rule(Rule(2, 10), endpoint="/ride")
        self.assertEqual(limiter.rule_for("a", "/ride"), Rule(2, 10))
        limiter.set_rule(Rule(3, 10), user_id="a")
        self.assertEqual(limiter.rule_for("a", "/ride"), Rule(3, 10))
        self.assertEqual(limiter.rule_for("b", "/ride"), Rule(2, 10))
        limiter.set_rule(Rule(4, 10), user_id="a", endpoint="/ride")
        self.assertEqual(limiter.rule_for("a", "/ride"), Rule(4, 10))
        self.assertEqual(limiter.rule_for("a", "/eats"), Rule(3, 10))
        self.assertEqual(limiter.rule_for("b", "/eats"), Rule(1, 10))
        limiter.set_rule(Rule(9, 10))
        self.assertEqual(limiter.rule_for("b", "/eats"), Rule(9, 10))

    def test_quota_is_per_pair(self):
        limiter = RuleBasedLimiter(Rule(1, 10))
        self.assertTrue(limiter.allow("a", "/x", 0))
        self.assertTrue(limiter.allow("a", "/y", 0))
        self.assertTrue(limiter.allow("b", "/x", 0))
        self.assertFalse(limiter.allow("a", "/x", 9))
        self.assertTrue(limiter.allow("a", "/x", 10))

    def test_change_at_run_time(self):
        limiter = RuleBasedLimiter(Rule(1, 10))
        self.assertTrue(limiter.allow("a", "/x", 0))
        limiter.set_rule(Rule(2, 3), user_id="a")
        self.assertTrue(limiter.allow("a", "/x", 1))    # holds its slot until 4
        self.assertFalse(limiter.allow("a", "/x", 3))
        self.assertTrue(limiter.allow("a", "/x", 4))    # the slot from time 0 is still held
        self.assertFalse(limiter.allow("a", "/x", 5))
        limiter.set_rule(Rule(1, 3), user_id="a")
        self.assertFalse(limiter.allow("a", "/x", 7))   # held by the request at time 0
        self.assertTrue(limiter.allow("a", "/x", 10))

    def test_random_against_brute(self):
        rng = random.Random(16)
        for _ in range(200):
            limiter = RuleBasedLimiter(Rule(2, 5))
            rules, held, t = {(None, None): Rule(2, 5)}, [], 0
            for _ in range(60):
                t += rng.choice([0, 0, 1, 2])
                if rng.random() < 0.15:
                    rule = Rule(rng.randint(0, 4), rng.randint(1, 9))
                    key = (rng.choice(["a", "b", None]), rng.choice(["/x", "/y", None]))
                    rules[key] = rule
                    limiter.set_rule(rule, *key)
                user, endpoint = rng.choice("ab"), rng.choice(["/x", "/y"])
                rule = next(rules[k] for k in ((user, endpoint), (user, None),
                                               (None, endpoint), (None, None)) if k in rules)
                used = sum(1 for u, e, end in held if (u, e) == (user, endpoint) and t < end)
                expected = used < rule.limit
                if expected:
                    held.append((user, endpoint, t + rule.window))
                self.assertEqual(limiter.allow(user, endpoint, t), expected)

    def test_invalid(self):
        for bad in ((1, 10), Rule(-1, 10), Rule(1, 0), Rule(1.5, 10), None):
            self.assertRaises(ValueError, RuleBasedLimiter, bad)
            self.assertRaises(ValueError, RuleBasedLimiter(Rule(1, 1)).set_rule, bad, "a")
        limiter = RuleBasedLimiter(Rule(1, 10))
        self.assertRaises(ValueError, limiter.set_rule, Rule(1, 1), "")
        self.assertRaises(ValueError, limiter.allow, "a", "", 5)
        self.assertRaises(ValueError, limiter.allow, "", "/x", 5)
        self.assertTrue(limiter.allow("a", "/x", 5))
        self.assertRaises(ValueError, limiter.allow, "a", "/x", 4)


class TestAdversarial(unittest.TestCase):
    def test_mixed_expiry_in_one_step(self):
        # At time 12 the entries at 1 and 2 expire together, and the one at 3 stays.
        requests = [("u", 1), ("u", 2), ("u", 3), ("u", 11), ("u", 12), ("u", 12), ("u", 13)]
        self.assertEqual(feed(RateLimiter(3, 10), requests),
                         [True, True, True, True, True, False, True])

    def test_estimate_after_an_idle_block(self):
        limiter = EstimatingRateLimiter(2, 10)
        self.assertEqual(feed(limiter, [("u", 9), ("u", 9), ("u", 10), ("u", 20), ("u", 20)]),
                         [True, True, False, True, True])

    def test_short_decimal_forms(self):
        text = "1. .5\n4\nALLOW .0 1\nALLOW 1. 1\nALLOW 1.9 1\nALLOW 2. 1\n"
        self.assertEqual(run_commands(text).split("\n"), ["true", "false", "false", "true"])
        for bad in (".", "1..2", "+1", "1/2", "1_0", "inf"):
            with self.subTest(token=bad):
                self.assertRaises(ValueError, run_commands, f"1 1\n1\nALLOW {bad} 1")

    def test_cost_above_capacity_never_passes_and_takes_nothing(self):
        bucket = TokenBucket(3, 1)
        self.assertFalse(bucket.allow(0, 4))
        self.assertFalse(bucket.allow(10 ** 9, 4))
        self.assertTrue(bucket.allow(10 ** 9, 3))

    def test_user_ids_that_look_alike_are_different_users(self):
        limiter = RateLimiter(1, 10)
        self.assertEqual(feed(limiter, [("1", 0), ("\u0661", 0), (" 1", 0), ("1", 0)]),
                         [True, True, True, False])

    def test_zero_rule_and_back(self):
        limiter = RuleBasedLimiter(Rule(1, 10))
        limiter.set_rule(Rule(0, 1), user_id="a")
        self.assertFalse(limiter.allow("a", "/x", 0))
        limiter.set_rule(Rule(1, 10), user_id="a")
        self.assertTrue(limiter.allow("a", "/x", 0))


if __name__ == "__main__":
    unittest.main()
