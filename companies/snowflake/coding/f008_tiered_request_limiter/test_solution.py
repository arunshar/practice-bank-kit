"""Tests for f008. Time comes from FakeClock, so no test sleeps to earn a refill."""
import random
import sys
import threading
import time
import unittest
from fractions import Fraction

from solution import Fallback, Limits, SlidingWindowLimiter, TieredRateLimiter


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def tier(capacity, refill_rate):
    return {"capacity": capacity, "refill_rate": refill_rate}


def calls(limiter, client, count):
    return [limiter.allow(client) for _ in range(count)]


class Base(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.limiter = TieredRateLimiter(self.clock)

    def add(self, client, name, capacity, rate):
        self.assertIs(self.limiter.set_tier(name, tier(capacity, rate)), True)
        self.limiter.set_client(client, name)


class ExampleTests(Base):
    def test_free_tier_raised_from_5_to_10(self):
        self.add("ann", "free", 5, 1)
        self.assertEqual(calls(self.limiter, "ann", 6), [True] * 5 + [False])
        self.assertIs(self.limiter.set_tier("free", tier(10, 1)), True)
        self.assertIs(self.limiter.allow("ann"), False)
        self.clock.advance(2)
        self.assertEqual(calls(self.limiter, "ann", 3), [True, True, False])
        self.clock.now = 60
        self.assertEqual(calls(self.limiter, "ann", 11), [True] * 10 + [False])

    def test_default_deny_until_the_tier_is_usable(self):
        self.assertIs(self.limiter.allow("stranger"), False)
        self.limiter.set_client("bob", "gold")
        self.assertIs(self.limiter.allow("bob"), False)
        self.assertIs(self.limiter.set_tier("gold", {"capacity": "many"}), False)
        self.assertIs(self.limiter.allow("bob"), False)
        self.assertIs(self.limiter.set_tier("gold", tier(1, 0.5)), True)
        self.assertEqual(calls(self.limiter, "bob", 2), [True, False])
        self.clock.advance(1)
        self.assertIs(self.limiter.allow("bob"), False)
        self.clock.advance(1)
        self.assertIs(self.limiter.allow("bob"), True)

    def test_shared_fallback_allowance(self):
        limiter = TieredRateLimiter(self.clock, Limits(2, 0))
        self.assertEqual([limiter.allow(c) for c in "xyz"], [True, True, False])


class LimitTests(Base):
    def test_tiers_and_clients_are_separate(self):
        self.add("a", "free", 1, 0)
        self.add("p", "pro", 3, 0)
        self.limiter.set_client("b", "free")
        self.assertEqual(calls(self.limiter, "a", 2), [True, False])
        self.assertEqual(calls(self.limiter, "b", 2), [True, False])
        self.assertEqual(calls(self.limiter, "p", 4), [True] * 3 + [False])

    def test_refill_uses_the_rate_and_not_the_capacity(self):
        self.add("a", "free", 10, 1)
        calls(self.limiter, "a", 10)
        self.clock.advance(3)
        self.assertEqual(calls(self.limiter, "a", 4), [True] * 3 + [False])

    def test_refill_stops_at_capacity(self):
        self.add("a", "free", 3, 5)
        calls(self.limiter, "a", 3)
        self.clock.advance(1000)
        self.assertEqual(calls(self.limiter, "a", 4), [True] * 3 + [False])

    def test_exactly_one_permit_is_enough_and_polling_does_not_delay_it(self):
        self.add("a", "free", 1, 0.1)
        self.assertIs(self.limiter.allow("a"), True)
        for second in range(1, 10):
            self.clock.now = second
            self.assertIs(self.limiter.allow("a"), False, second)
        self.clock.now = 10
        self.assertIs(self.limiter.allow("a"), True)

    def test_zero_capacity_and_zero_rate(self):
        self.add("blocked", "off", 0, 5)
        self.add("once", "trial", 1, 0)
        self.clock.advance(100)
        self.assertIs(self.limiter.allow("blocked"), False)
        self.assertEqual(calls(self.limiter, "once", 2), [True, False])
        self.clock.advance(10**6)
        self.assertIs(self.limiter.allow("once"), False)

    def test_clock_that_goes_back(self):
        self.clock.now = 100
        self.add("a", "free", 2, 1)
        self.assertIs(self.limiter.allow("a"), True)
        self.clock.now = 50
        self.assertEqual(calls(self.limiter, "a", 2), [True, False])
        self.clock.now = 100
        self.assertIs(self.limiter.allow("a"), False)
        self.clock.now = 101
        self.assertEqual(calls(self.limiter, "a", 2), [True, False])

    def test_update_while_the_clock_is_back(self):
        self.clock.now = 100
        self.add("a", "free", 1, 1)
        self.assertIs(self.limiter.allow("a"), True)
        self.clock.now = 50
        self.limiter.set_tier("free", tier(5, 1))
        self.clock.now = 100
        self.assertIs(self.limiter.allow("a"), False)


class RuntimeUpdateTests(Base):
    def test_raise_gives_nothing_to_an_idle_full_client(self):
        self.add("a", "free", 5, 1)
        self.assertIs(self.limiter.allow("a"), True)
        self.clock.advance(100)  # back at 5 long ago
        self.limiter.set_tier("free", tier(10, 1))
        self.assertEqual(calls(self.limiter, "a", 6), [True] * 5 + [False])

    def test_cut_applies_at_once_and_a_raise_does_not_undo_it(self):
        self.add("a", "free", 10, 0)
        self.assertIs(self.limiter.allow("a"), True)
        self.limiter.set_tier("free", tier(3, 0))
        self.limiter.set_tier("free", tier(10, 0))
        self.assertEqual(calls(self.limiter, "a", 4), [True] * 3 + [False])

    def test_cut_mid_stream(self):
        self.add("a", "free", 10, 1)
        calls(self.limiter, "a", 2)
        self.limiter.set_tier("free", tier(4, 1))
        self.assertEqual(calls(self.limiter, "a", 5), [True] * 4 + [False])

    def test_rate_change_splits_the_elapsed_time(self):
        self.add("a", "free", 100, 1)
        calls(self.limiter, "a", 100)
        self.clock.advance(4)
        self.limiter.set_tier("free", tier(100, 3))
        self.clock.advance(2)
        self.assertEqual(calls(self.limiter, "a", 11), [True] * 10 + [False])

    def test_an_update_leaves_other_tiers_alone(self):
        self.add("a", "free", 2, 0)
        self.add("p", "pro", 4, 0)
        calls(self.limiter, "p", 1)
        self.limiter.set_tier("free", tier(1, 0))
        self.assertEqual(calls(self.limiter, "p", 4), [True] * 3 + [False])

    def test_moved_client_keeps_its_permits(self):
        self.add("a", "free", 2, 1)
        self.limiter.set_tier("pro", tier(10, 5))
        calls(self.limiter, "a", 2)
        self.clock.advance(1)
        self.limiter.set_client("a", "pro")
        self.assertEqual(calls(self.limiter, "a", 2), [True, False])
        self.clock.advance(1)
        self.assertEqual(calls(self.limiter, "a", 6), [True] * 5 + [False])

    def test_move_down_and_back_does_not_restore_permits(self):
        self.add("a", "pro", 10, 0)
        self.limiter.set_tier("free", tier(3, 0))
        self.assertIs(self.limiter.allow("a"), True)
        self.limiter.set_client("a", "free")
        self.limiter.set_client("a", "pro")
        self.assertEqual(calls(self.limiter, "a", 4), [True] * 3 + [False])

    def test_time_before_broken_settings_still_earns(self):
        self.add("a", "free", 5, 1)
        calls(self.limiter, "a", 5)
        self.clock.advance(3)
        self.limiter.set_tier("free", {"capacity": 5})
        self.clock.advance(100)
        self.limiter.set_tier("free", tier(5, 1))
        self.assertEqual(calls(self.limiter, "a", 4), [True] * 3 + [False])

    def test_caller_edits_do_not_reach_the_service(self):
        settings = tier(1, 0)
        self.limiter.set_tier("free", settings)
        self.limiter.set_client("a", "free")
        settings["capacity"] = 100
        self.assertEqual(calls(self.limiter, "a", 2), [True, False])


class FallbackTests(Base):
    def test_every_kind_of_broken_settings(self):
        nan, inf = float("nan"), float("inf")
        broken = [
            None, 5, "x", [], [("capacity", 1), ("refill_rate", 1)], {},
            {"capacity": 1}, {"refill_rate": 1},
            tier("5", 1), tier(5, "1"), tier(None, 1), tier(1, None),
            tier(True, 1), tier(1, True), tier(1.5, 1), tier(-1, 1), tier(1, -1),
            tier(-1, 0), tier(1, -0.5), tier(1, nan), tier(1, inf), tier(1, -inf),
            tier(nan, 1), tier(10**15 + 1, 1), tier(1, 10**400),
        ]
        self.limiter.set_client("a", "free")
        for settings in broken:
            with self.subTest(settings=settings):
                self.limiter.set_tier("free", tier(10**6, 0))
                self.assertIs(self.limiter.allow("a"), True)
                self.assertIs(self.limiter.set_tier("free", settings), False)
                self.assertIs(self.limiter.allow("a"), False)

    def test_largest_settings_and_extra_keys_are_fine(self):
        good = {"capacity": 10**15, "refill_rate": 10**15, "note": "big"}
        self.assertIs(self.limiter.set_tier("big", good), True)

    def test_default_allow(self):
        limiter = TieredRateLimiter(self.clock, Fallback.ALLOW)
        self.assertEqual(calls(limiter, "stranger", 50), [True] * 50)
        limiter.set_tier("free", tier(1, 0))
        limiter.set_client("stranger", "free")
        self.assertEqual(calls(limiter, "stranger", 2), [True, False])

    def test_permits_are_frozen_during_the_fallback(self):
        self.add("a", "free", 5, 1)
        calls(self.limiter, "a", 4)
        self.limiter.set_tier("free", None)
        self.assertIs(self.limiter.allow("a"), False)
        self.clock.advance(100)
        self.limiter.set_tier("free", tier(5, 1))
        self.assertEqual(calls(self.limiter, "a", 2), [True, False])

    def test_shared_fallback_refills_and_is_not_used_by_tiers(self):
        limiter = TieredRateLimiter(self.clock, Limits(2, 1))
        limiter.set_tier("free", tier(3, 0))
        limiter.set_client("a", "free")
        self.assertEqual(calls(limiter, "a", 4), [True] * 3 + [False])
        self.assertEqual([limiter.allow(c) for c in "xyz"], [True, True, False])
        self.clock.advance(1)
        self.assertEqual([limiter.allow(c) for c in "xy"], [True, False])


class InvalidInputTests(Base):
    def test_bad_names(self):
        for bad in ("", None, 7, b"a", ["a"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.limiter.allow(bad)
                with self.assertRaises(ValueError):
                    self.limiter.set_client(bad, "free")
                with self.assertRaises(ValueError):
                    self.limiter.set_client("a", bad)
                with self.assertRaises(ValueError):
                    self.limiter.set_tier(bad, tier(1, 1))

    def test_bad_fallback(self):
        for bad in (None, True, "deny", (1, 1), Limits(-1, 1), Limits(1, float("nan"))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TieredRateLimiter(self.clock, bad)


class BruteForce:
    """Moves every client forward one second at a time under the limits then in force."""

    def __init__(self):
        self.tiers, self.tier_of, self.permits = {}, {}, {}

    def limits(self, client):
        return self.tiers.get(self.tier_of.get(client))

    def clamp(self, earn):
        for client in self.permits:
            limits = self.limits(client)
            if limits:
                gained = Fraction(limits[1]) if earn else 0
                self.permits[client] = min(limits[0], self.permits[client] + gained)

    def advance(self, seconds):
        for _ in range(seconds):
            self.clamp(earn=True)

    def allow(self, client):
        limits = self.limits(client)
        if not limits:
            return False
        if self.permits.setdefault(client, Fraction(limits[0])) < 1:
            return False
        self.permits[client] -= 1
        return True


class RandomizedTests(unittest.TestCase):
    def test_against_one_second_steps(self):
        rng = random.Random(8)
        accepted = rejected = 0
        for _ in range(400):
            clock, brute = FakeClock(rng.randint(0, 50)), BruteForce()
            limiter = TieredRateLimiter(clock)
            for _ in range(80):
                roll = rng.random()
                if roll < 0.6:
                    client = rng.choice("abc")
                    want = brute.allow(client)
                    self.assertIs(limiter.allow(client), want)
                    accepted += want
                    rejected += not want
                elif roll < 0.8:
                    seconds = rng.randint(0, 4)
                    clock.advance(seconds)
                    brute.advance(seconds)
                elif roll < 0.92:
                    name = rng.choice(["free", "pro"])
                    if rng.random() < 0.15:
                        limiter.set_tier(name, {})
                        brute.tiers[name] = None
                    else:
                        pair = (rng.randint(0, 6), rng.choice([0, 0.25, 0.5, 1, 2]))
                        limiter.set_tier(name, tier(*pair))
                        brute.tiers[name] = pair
                    brute.clamp(earn=False)
                else:
                    client, name = rng.choice("abc"), rng.choice(["free", "pro", "none"])
                    limiter.set_client(client, name)
                    brute.tier_of[client] = name
                    brute.clamp(earn=False)
        self.assertGreater(accepted, 1000)
        self.assertGreater(rejected, 1000)


class ThreadAndRealClockTests(unittest.TestCase):
    def test_threads_never_overspend(self):
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            limiter = TieredRateLimiter(FakeClock())
            limiter.set_tier("free", tier(5000, 0))
            limiter.set_client("a", "free")
            totals = []

            def work():
                totals.append(sum(calls(limiter, "a", 2000)))

            threads = [threading.Thread(target=work) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        finally:
            sys.setswitchinterval(old)
        self.assertEqual(sum(totals), 5000)

    def test_default_clock_with_a_short_sleep(self):
        limiter = TieredRateLimiter()
        limiter.set_tier("free", tier(1, 20))
        limiter.set_client("a", "free")
        self.assertIs(limiter.allow("a"), True)
        time.sleep(0.1)  # a permit needs 0.05 seconds, and a longer sleep is harmless
        self.assertIs(limiter.allow("a"), True)


class SlidingWindowTests(unittest.TestCase):
    def test_window_edge_and_separate_keys(self):
        limiter = SlidingWindowLimiter(2, 10)
        got = [limiter.allow("u", t) for t in (0, 1, 9, 10, 10)]
        self.assertEqual(got, [True, True, False, True, False])
        self.assertIs(limiter.allow("v", 10), True)

    def test_zero_limit_and_bad_input(self):
        self.assertIs(SlidingWindowLimiter(0, 1).allow("u", 0), False)
        for args in ((-1, 5), (1, 0), (True, 5), (1, 2.5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                SlidingWindowLimiter(*args)
        limiter = SlidingWindowLimiter(1, 5)
        limiter.allow("u", 3)
        for key, stamp in (("", 4), (None, 4), ("u", 2), ("v", 2), ("u", -1), ("u", 4.0)):
            with self.subTest(key=key, stamp=stamp), self.assertRaises(ValueError):
                limiter.allow(key, stamp)

    def test_against_a_full_scan(self):
        rng = random.Random(80)
        for _ in range(200):
            limit, window = rng.randint(0, 4), rng.randint(1, 8)
            limiter, now, log = SlidingWindowLimiter(limit, window), 0, []
            for _ in range(60):
                now += rng.randint(0, 3)
                key = rng.choice("ab")
                used = sum(1 for k, t in log if k == key and now - window < t <= now)
                self.assertIs(limiter.allow(key, now), used < limit)
                if used < limit:
                    log.append((key, now))


if __name__ == "__main__":
    unittest.main()
