"""Tests for p021. They import only from the module `solution`."""
import random
import time
import tracemalloc
import unittest

from solution import (
    AuthenticationManager,
    AuthenticationManagerSimple,
    FlexibleAuthenticationManager,
)

FIXED_BUILDS = (AuthenticationManager, AuthenticationManagerSimple)


class BruteForce:
    """Keeps the end time of every token it has seen and scans them all."""

    def __init__(self):
        self.end = {}

    def generate(self, token, now, ttl):
        self.end[token] = now + ttl

    def valid(self, token, now):
        return token in self.end and now < self.end[token]

    def renew(self, token, now, ttl):
        if self.valid(token, now):
            self.end[token] = max(self.end[token], now + ttl)

    def count(self, now):
        return len([t for t in self.end if self.valid(t, now)])


class FixedLifetimeTests(unittest.TestCase):
    def each_build(self, ttl):
        return [build(ttl) for build in FIXED_BUILDS]

    def test_example_1(self):
        for m in self.each_build(5):
            self.assertIsNone(m.renew("aaa", 1))
            self.assertIsNone(m.generate("aaa", 2))
            self.assertEqual(m.countUnexpiredTokens(6), 1)
            m.generate("bbb", 7)
            m.renew("aaa", 8)
            m.renew("bbb", 10)
            self.assertEqual(m.countUnexpiredTokens(15), 0)

    def test_example_1_with_a_count_just_before_the_end(self):
        for m in self.each_build(5):
            m.generate("bbb", 7)
            m.renew("bbb", 10)
            self.assertEqual(m.countUnexpiredTokens(14), 1)
            self.assertEqual(m.countUnexpiredTokens(15), 0)

    def test_example_2_renew_in_the_last_valid_second(self):
        for m in self.each_build(5):
            m.generate("a", 1)
            m.renew("a", 5)
            self.assertEqual(m.countUnexpiredTokens(9), 1)
            self.assertEqual(m.countUnexpiredTokens(10), 0)

    def test_example_3_renew_at_the_expiry_second(self):
        for m in self.each_build(5):
            m.generate("a", 1)
            m.renew("a", 6)
            self.assertEqual(m.countUnexpiredTokens(7), 0)

    def test_example_4_renewal_changes_which_token_expires_first(self):
        for m in self.each_build(10):
            m.generate("a", 1)
            m.generate("b", 2)
            m.renew("a", 3)
            self.assertEqual(m.countUnexpiredTokens(11), 2)
            self.assertEqual(m.countUnexpiredTokens(12), 1)
            self.assertEqual(m.countUnexpiredTokens(13), 0)

    def test_empty_manager_counts_zero(self):
        for m in self.each_build(3):
            self.assertEqual(m.countUnexpiredTokens(1), 0)

    def test_lifetime_of_one_second(self):
        for m in self.each_build(1):
            m.generate("a", 1)
            self.assertEqual(m.countUnexpiredTokens(2), 0)

    def test_expired_id_can_be_generated_again(self):
        for m in self.each_build(5):
            m.generate("a", 1)
            m.generate("a", 6)  # the old token expires exactly at 6
            self.assertEqual(m.countUnexpiredTokens(10), 1)
            self.assertEqual(m.countUnexpiredTokens(11), 0)

    def test_valid_id_cannot_be_generated_again(self):
        for m in self.each_build(5):
            m.generate("a", 1)
            with self.assertRaises(ValueError):
                m.generate("a", 5)
            # The rejected call moved neither the clock nor the expiry.
            self.assertEqual(m.countUnexpiredTokens(5), 1)
            self.assertEqual(m.countUnexpiredTokens(6), 0)

    def test_time_must_strictly_increase_across_methods(self):
        for m in self.each_build(100):
            m.generate("a", 5)
            for bad_time in (5, 4):
                with self.assertRaises(ValueError):
                    m.generate("b", bad_time)
                with self.assertRaises(ValueError):
                    m.renew("a", bad_time)
                with self.assertRaises(ValueError):
                    m.countUnexpiredTokens(bad_time)
            m.renew("missing", 6)  # it does nothing, but it uses second 6
            with self.assertRaises(ValueError):
                m.countUnexpiredTokens(6)
            self.assertEqual(m.countUnexpiredTokens(7), 1)
            with self.assertRaises(ValueError):
                m.renew("a", 7)

    def test_bad_times_and_ids(self):
        for m in self.each_build(5):
            for bad_time in (0, -1, 1.5, "3", None, True):
                with self.assertRaises(ValueError):
                    m.generate("a", bad_time)
                with self.assertRaises(ValueError):
                    m.renew("a", bad_time)
                with self.assertRaises(ValueError):
                    m.countUnexpiredTokens(bad_time)
            for bad_id in ("", None, 7):
                with self.assertRaises(ValueError):
                    m.generate(bad_id, 9)
                with self.assertRaises(ValueError):
                    m.renew(bad_id, 9)
            self.assertEqual(m.countUnexpiredTokens(1), 0)

    def test_bad_lifetimes(self):
        for build in FIXED_BUILDS:
            for bad in (0, -5, 2.0, "5", None, True):
                with self.subTest(build=build.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        build(bad)

    def test_ids_may_use_any_characters(self):
        for m in self.each_build(9):
            for now, token in enumerate(("A", "a", "\u00e9", " ", "x-1"), start=1):
                m.generate(token, now)
            self.assertEqual(m.countUnexpiredTokens(6), 5)

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(400):
            ttl = rng.randint(1, 12)
            brute = BruteForce()
            managers = [build(ttl) for build in FIXED_BUILDS]
            now = 0
            for _ in range(60):
                now += rng.randint(1, 4)
                token = rng.choice("abcdef")
                action = rng.choice(("generate", "renew", "count"))
                if action == "count":
                    want = brute.count(now)
                    for m in managers:
                        self.assertEqual(m.countUnexpiredTokens(now), want)
                elif action == "renew":
                    brute.renew(token, now, ttl)
                    for m in managers:
                        m.renew(token, now)
                elif brute.valid(token, now):
                    for m in managers:
                        with self.assertRaises(ValueError):
                            m.generate(token, now)
                else:
                    brute.generate(token, now, ttl)
                    for m in managers:
                        m.generate(token, now)

    def test_many_calls_are_fast(self):
        m = AuthenticationManager(20_000)
        start = time.perf_counter()
        now = 0
        for i in range(40_000):
            now += 1
            m.generate(f"t{i}", now)
            now += 1
            self.assertEqual(m.countUnexpiredTokens(now), min(i + 1, 10_000))
        self.assertLess(time.perf_counter() - start, 5)


class FlexibleLifetimeTests(unittest.TestCase):
    def test_question_example(self):
        m = FlexibleAuthenticationManager()
        m.generate("a", 1, 100)
        m.generate("b", 2, 3)
        self.assertEqual(m.countUnexpiredTokens(4), 2)
        self.assertEqual(m.countUnexpiredTokens(5), 1)
        self.assertEqual(m.countUnexpiredTokens(100), 1)
        self.assertEqual(m.countUnexpiredTokens(101), 0)

    def test_renewal_never_shortens(self):
        m = FlexibleAuthenticationManager()
        m.generate("a", 1, 10)
        m.renew("a", 2, 3)
        self.assertEqual(m.countUnexpiredTokens(10), 1)
        self.assertEqual(m.countUnexpiredTokens(11), 0)

    def test_renewal_extends_and_expiry_edge_is_too_late(self):
        m = FlexibleAuthenticationManager()
        m.generate("a", 1, 3)
        m.generate("b", 2, 2)
        m.renew("a", 3, 7)
        m.renew("b", 4, 50)  # b expires exactly at 4
        self.assertEqual(m.countUnexpiredTokens(9), 1)
        self.assertEqual(m.countUnexpiredTokens(10), 0)

    def test_id_can_return_after_expiry(self):
        m = FlexibleAuthenticationManager()
        m.generate("a", 1, 2)
        m.generate("a", 3, 4)
        with self.assertRaises(ValueError):
            m.generate("a", 6, 1)
        self.assertEqual(m.countUnexpiredTokens(6), 1)
        self.assertEqual(m.countUnexpiredTokens(7), 0)

    def test_bad_input(self):
        m = FlexibleAuthenticationManager()
        for bad in (0, -1, 1.5, None, True):
            with self.assertRaises(ValueError):
                m.generate("a", 1, bad)
            with self.assertRaises(ValueError):
                m.renew("a", 1, bad)
            with self.assertRaises(ValueError):
                m.generate("a", bad, 1)
            with self.assertRaises(ValueError):
                m.renew("a", bad, 1)
            with self.assertRaises(ValueError):
                m.countUnexpiredTokens(bad)
        with self.assertRaises(ValueError):
            m.generate("", 1, 1)
        with self.assertRaises(ValueError):
            m.renew("", 1, 1)
        self.assertEqual(m.countUnexpiredTokens(1), 0)
        with self.assertRaises(ValueError):
            m.generate("a", 1, 1)
        with self.assertRaises(ValueError):
            m.renew("a", 1, 1)
        with self.assertRaises(ValueError):
            m.countUnexpiredTokens(1)

    def test_random_against_brute_force(self):
        rng = random.Random(1797)
        for _ in range(400):
            brute = BruteForce()
            m = FlexibleAuthenticationManager()
            now = 0
            for _ in range(80):
                now += rng.randint(1, 3)
                token = rng.choice("abcdef")
                ttl = rng.randint(1, 25)
                action = rng.choice(("generate", "renew", "renew", "count"))
                if action == "count":
                    self.assertEqual(m.countUnexpiredTokens(now), brute.count(now))
                elif action == "renew":
                    brute.renew(token, now, ttl)
                    m.renew(token, now, ttl)
                elif brute.valid(token, now):
                    with self.assertRaises(ValueError):
                        m.generate(token, now, ttl)
                else:
                    brute.generate(token, now, ttl)
                    m.generate(token, now, ttl)


class MemoryTests(unittest.TestCase):
    """Memory must not grow with old tokens when nobody asks for a count."""

    def growth(self, calls):
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            manager = calls()
            after = tracemalloc.get_traced_memory()[0]
        finally:
            tracemalloc.stop()
        return manager, after - before

    def test_fixed_lifetime(self):
        def calls():
            m = AuthenticationManager(5)
            for now in range(1, 20_001):
                m.generate(f"token-{now}", now)
            return m

        m, grown = self.growth(calls)
        self.assertEqual(m.countUnexpiredTokens(20_001), 4)
        self.assertLess(grown, 200_000)

    def test_flexible_lifetime_expired_tokens(self):
        def calls():
            m = FlexibleAuthenticationManager()
            for now in range(1, 20_001):
                m.generate(f"token-{now}", now, 5)
            return m

        m, grown = self.growth(calls)
        self.assertEqual(m.countUnexpiredTokens(20_001), 4)
        self.assertLess(grown, 200_000)

    def test_flexible_lifetime_many_renewals_of_one_token(self):
        def calls():
            m = FlexibleAuthenticationManager()
            m.generate("a", 1, 10**6)
            for now in range(2, 20_001):
                m.renew("a", now, 10**6)
            return m

        m, grown = self.growth(calls)
        self.assertEqual(m.countUnexpiredTokens(20_001), 1)
        self.assertLess(grown, 200_000)

    def test_flexible_lifetime_mass_expiry_drops_old_entries(self):
        # Many short tokens hide the old renewals of one long token until they expire.
        m = FlexibleAuthenticationManager()
        tokens = 3_000
        for now in range(1, tokens + 1):
            m.generate(f"t{now}", now, 20_000 - now)
        m.generate("long", tokens + 1, 10**6)
        for now in range(tokens + 2, 2 * tokens):
            m.renew("long", now, 10**6)
        self.assertEqual(m.countUnexpiredTokens(19_999), tokens + 1)
        self.assertEqual(m.countUnexpiredTokens(20_000), 1)
        entries = sum(
            len(part) for part in vars(m).values() if hasattr(part, "__len__")
        )
        self.assertLess(entries, 50)


class AdversarialTests(unittest.TestCase):
    def test_reused_id_does_not_inherit_the_old_expiry(self):
        for build in FIXED_BUILDS:
            m = build(4)
            m.generate("a", 1)
            m.renew("a", 3)  # expires at 7
            m.generate("b", 4)  # expires at 8
            m.generate("a", 7)  # the old "a" ended in this very second
            self.assertEqual(m.countUnexpiredTokens(8), 1)
            self.assertEqual(m.countUnexpiredTokens(10), 1)
            self.assertEqual(m.countUnexpiredTokens(11), 0)

    def test_equal_expiry_and_a_renewal_to_the_same_second(self):
        m = FlexibleAuthenticationManager()
        m.generate("a", 1, 9)
        m.generate("b", 2, 8)
        m.renew("a", 3, 7)  # all three calls give second 10
        self.assertEqual(m.countUnexpiredTokens(9), 2)
        self.assertEqual(m.countUnexpiredTokens(10), 0)

    def test_a_long_jump_in_time_empties_everything(self):
        managers = [(build(5), ()) for build in FIXED_BUILDS]
        managers.append((FlexibleAuthenticationManager(), (5,)))
        for m, extra in managers:
            for now in range(1, 6):
                m.generate(str(now), now, *extra)
            self.assertEqual(m.countUnexpiredTokens(10**8), 0)
            m.generate("1", 10**8 + 1, *extra)
            self.assertEqual(m.countUnexpiredTokens(10**8 + 2), 1)


if __name__ == "__main__":
    unittest.main()
