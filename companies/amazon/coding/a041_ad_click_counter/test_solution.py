"""Tests for a041. The brute force filters the full click history."""

import random
import tracemalloc
import unittest

from solution import FlexibleClickCounter, LateClickCounter, RecentClickCounter


def brute_count(history, ad_id, now, k):
    """Count matching clicks by reading every click ever recorded."""
    return sum(1 for ad, t in history if ad == ad_id and now - k < t <= now)


def brute_kept(history, latest, lookback):
    return sum(1 for _, t in history if t > latest - lookback)


BAD_NUMBERS = (-1, True, 1.5, "3", None)
BAD_ADS = ("", None, 7)


class FixedWindowTest(unittest.TestCase):
    def test_question_example(self):
        c = RecentClickCounter(300)
        for ad, t in [("A", 0), ("A", 60), ("B", 60), ("A", 60)]:
            c.record(ad, t)
        self.assertEqual(c.count("A", 60), 3)
        self.assertEqual(c.count("A", 299), 3)
        self.assertEqual(c.count("A", 300), 2)
        self.assertEqual(c.count("C", 300), 0)
        self.assertEqual(c.count("B", 359), 1)
        self.assertEqual(c.count("A", 360), 0)
        self.assertEqual(c.stored_clicks(), 0)

    def test_long_idle_period(self):
        c = RecentClickCounter(10)
        c.record("A", 5)
        c.record("A", 5)
        self.assertEqual(c.count("A", 1000000), 0)
        self.assertEqual(c.stored_clicks(), 0)
        c.record("A", 1000000)
        self.assertEqual(c.count("A", 1000000), 1)

    def test_left_edge_is_out_and_right_edge_is_in(self):
        c = RecentClickCounter(10)
        c.record("A", 20)
        self.assertEqual(c.count("A", 20), 1)
        self.assertEqual(c.count("A", 29), 1)
        self.assertEqual(c.count("A", 30), 0)

    def test_click_after_query_at_same_time(self):
        c = RecentClickCounter(10)
        c.record("A", 3)
        self.assertEqual(c.count("A", 3), 1)
        c.record("A", 3)
        self.assertEqual(c.count("A", 3), 2)

    def test_empty_counter_and_repeated_query(self):
        c = RecentClickCounter(10)
        self.assertEqual(c.count("A", 0), 0)
        c.record("A", 0)
        self.assertEqual([c.count("A", 9) for _ in range(3)], [1, 1, 1])

    def test_zero_window(self):
        c = RecentClickCounter(0)
        c.record("A", 4)
        self.assertEqual(c.stored_clicks(), 0)
        self.assertEqual(c.count("A", 4), 0)
        self.assertEqual(c.count("A", 5), 0)

    def test_memory_is_bounded_without_queries(self):
        c = RecentClickCounter(10)
        for t in range(1000):
            c.record("ad%d" % t, t)
            self.assertEqual(c.stored_clicks(), min(t + 1, 10))

    def test_bad_input(self):
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                RecentClickCounter(bad)
        c = RecentClickCounter(10)
        c.record("A", 5)
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                c.record("A", bad)
            with self.assertRaises(ValueError):
                c.count("A", bad)
        for bad in BAD_ADS:
            with self.assertRaises(ValueError):
                c.record(bad, 100)
            with self.assertRaises(ValueError):
                c.count(bad, 100)
        # The rejected calls at time 100 must not have moved the clock.
        self.assertEqual(c.count("A", 5), 1)

    def test_time_going_back(self):
        c = RecentClickCounter(10)
        c.record("A", 5)
        c.count("A", 8)
        with self.assertRaises(ValueError):
            c.record("A", 7)
        with self.assertRaises(ValueError):
            c.count("A", 7)
        self.assertEqual(c.count("A", 8), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(300):
            window = rng.randint(0, 12)
            c, history, clock = RecentClickCounter(window), [], 0
            for _ in range(60):
                clock += rng.choice([0, 0, 1, 1, 2, 5, 20])
                ad = rng.choice("ABC")
                if rng.random() < 0.6:
                    c.record(ad, clock)
                    history.append((ad, clock))
                else:
                    self.assertEqual(
                        c.count(ad, clock), brute_count(history, ad, clock, window)
                    )
                self.assertEqual(
                    c.stored_clicks(), brute_kept(history, clock, window)
                )

    def test_large_stream(self):
        c = RecentClickCounter(5000)
        for t in range(60000):
            c.record("A" if t % 2 else "B", t)
            self.assertEqual(c.count("A", t), min((t + 1) // 2, 2500))


class FlexibleWindowTest(unittest.TestCase):
    def test_question_example(self):
        c = FlexibleClickCounter()
        for t in (0, 50, 90, 100):
            c.record("A", t)
        self.assertEqual(c.count("A", 100, 10), 1)
        self.assertEqual(c.count("A", 100, 60), 3)
        self.assertEqual(c.count("A", 100, 101), 4)
        self.assertEqual(c.count("A", 100, 100), 3)
        self.assertEqual(c.count("A", 100, 0), 0)
        self.assertEqual(c.count("B", 100, 50), 0)
        self.assertEqual(c.stored_clicks(), 4)

    def test_no_limit_keeps_everything(self):
        c = FlexibleClickCounter()
        c.record("A", 0)
        self.assertEqual(c.count("A", 10**9, 5), 0)
        self.assertEqual(c.count("A", 10**9, 10**9 + 1), 1)
        self.assertEqual(c.stored_clicks(), 1)

    def test_lookback_limit(self):
        c = FlexibleClickCounter(10)
        c.record("A", 0)
        c.record("B", 5)
        self.assertEqual(c.count("A", 9, 10), 1)
        self.assertEqual(c.count("A", 10, 10), 0)
        self.assertEqual(c.stored_clicks(), 1)
        with self.assertRaises(ValueError):
            c.count("B", 50, 11)
        # The rejected query at 50 must not have expired anything.
        self.assertEqual(c.count("B", 10, 10), 1)

    def test_zero_lookback(self):
        c = FlexibleClickCounter(0)
        c.record("A", 1)
        self.assertEqual(c.stored_clicks(), 0)
        self.assertEqual(c.count("A", 1, 0), 0)

    def test_bad_input(self):
        for bad in (-1, True, 1.5, "3"):
            with self.assertRaises(ValueError):
                FlexibleClickCounter(bad)
        c = FlexibleClickCounter()
        c.record("A", 5)
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                c.record("A", bad)
            with self.assertRaises(ValueError):
                c.count("A", bad, 1)
            with self.assertRaises(ValueError):
                c.count("A", 100, bad)
        for bad in BAD_ADS:
            with self.assertRaises(ValueError):
                c.record(bad, 100)
            with self.assertRaises(ValueError):
                c.count(bad, 100, 1)
        with self.assertRaises(ValueError):
            c.record("A", 4)
        with self.assertRaises(ValueError):
            c.count("A", 4, 1)
        self.assertEqual(c.count("A", 5, 1), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(300):
            limit = rng.choice([None, 0, 3, 10, 25])
            c, history, clock = FlexibleClickCounter(limit), [], 0
            for _ in range(60):
                clock += rng.choice([0, 0, 1, 1, 2, 5, 20])
                ad = rng.choice("ABC")
                if rng.random() < 0.6:
                    c.record(ad, clock)
                    history.append((ad, clock))
                else:
                    k = rng.randint(0, 40 if limit is None else limit)
                    self.assertEqual(
                        c.count(ad, clock, k), brute_count(history, ad, clock, k)
                    )
                kept = (
                    len(history)
                    if limit is None
                    else brute_kept(history, clock, limit)
                )
                self.assertEqual(c.stored_clicks(), kept)


class LateClickTest(unittest.TestCase):
    def test_question_example(self):
        c = LateClickCounter(60)
        self.assertIs(c.record("A", 100), True)
        self.assertEqual(c.count("A", 100, 60), 1)
        self.assertIs(c.record("A", 70), True)
        self.assertEqual(c.count("A", 100, 60), 2)
        self.assertEqual(c.count("A", 100, 30), 1)
        self.assertIs(c.record("A", 40), False)
        self.assertIs(c.record("A", 130), True)
        self.assertEqual(c.count("A", 100, 60), 2)
        self.assertEqual(c.count("A", 130, 60), 2)

    def test_oldest_kept_time(self):
        c = LateClickCounter(60)
        self.assertEqual(c.count("A", 100, 60), 0)
        self.assertIs(c.record("A", 40), False)
        self.assertIs(c.record("A", 41), True)
        self.assertEqual(c.stored_clicks(), 1)
        self.assertEqual(c.count("A", 100, 60), 1)
        self.assertEqual(c.count("A", 101, 60), 0)
        self.assertEqual(c.stored_clicks(), 0)

    def test_nothing_refused_before_first_query(self):
        c = LateClickCounter(5)
        self.assertIs(c.record("A", 1000), True)
        self.assertIs(c.record("A", 0), True)
        self.assertEqual(c.stored_clicks(), 2)
        self.assertEqual(c.count("A", 3, 5), 1)
        self.assertEqual(c.count("A", 1000, 5), 1)

    def test_zero_lookback(self):
        c = LateClickCounter(0)
        self.assertEqual(c.count("A", 5, 0), 0)
        self.assertIs(c.record("A", 5), False)
        self.assertIs(c.record("A", 6), True)
        self.assertEqual(c.count("A", 6, 0), 0)
        self.assertEqual(c.stored_clicks(), 0)

    def test_bad_input(self):
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                LateClickCounter(bad)
        c = LateClickCounter(10)
        c.record("A", 5)
        c.count("A", 5, 1)
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                c.record("A", bad)
            with self.assertRaises(ValueError):
                c.count("A", bad, 1)
            with self.assertRaises(ValueError):
                c.count("A", 100, bad)
        for bad in BAD_ADS:
            with self.assertRaises(ValueError):
                c.record(bad, 100)
            with self.assertRaises(ValueError):
                c.count(bad, 100, 1)
        with self.assertRaises(ValueError):
            c.count("A", 100, 11)
        with self.assertRaises(ValueError):
            c.count("A", 4, 1)
        self.assertEqual(c.count("A", 5, 1), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(43)
        for _ in range(400):
            limit = rng.choice([0, 3, 10, 25])
            c, history, now, asked = LateClickCounter(limit), [], 0, False
            for _ in range(60):
                ad = rng.choice("ABC")
                if rng.random() < 0.65:
                    t = max(0, now + rng.randint(-30, 10))
                    keep = not asked or t > now - limit
                    self.assertIs(c.record(ad, t), keep)
                    history.append((ad, t))
                else:
                    now += rng.choice([0, 0, 1, 2, 5, 20])
                    asked = True
                    k = rng.randint(0, limit)
                    self.assertEqual(
                        c.count(ad, now, k), brute_count(history, ad, now, k)
                    )
                kept = brute_kept(history, now, limit) if asked else len(history)
                self.assertEqual(c.stored_clicks(), kept)


class AdversarialTest(unittest.TestCase):
    def test_ad_ids_that_look_alike_stay_separate(self):
        # An ASCII digit, an Arabic digit, and names that differ in case or space.
        ads = ["1", "\u0661", "a", "A", "a "]
        for c in (RecentClickCounter(5), FlexibleClickCounter(5), LateClickCounter(5)):
            for repeats, ad in enumerate(ads, start=1):
                for _ in range(repeats):
                    c.record(ad, 3)
            extra = () if isinstance(c, RecentClickCounter) else (5,)
            for repeats, ad in enumerate(ads, start=1):
                self.assertEqual(c.count(ad, 3, *extra), repeats)
            for ad in ads:
                self.assertEqual(c.count(ad, 8, *extra), 0)
            self.assertEqual(c.stored_clicks(), 0)

    def test_text_digits_are_not_times(self):
        for c in (RecentClickCounter(5), FlexibleClickCounter(5), LateClickCounter(5)):
            with self.assertRaises(ValueError):
                c.record("A", "\u0663")
            self.assertEqual(c.stored_clicks(), 0)

    def test_late_click_between_expired_and_live_clicks(self):
        c = LateClickCounter(10)
        for t in (20, 1, 22, 21):
            c.record("A", t)
        self.assertEqual(c.count("A", 11, 10), 0)  # the click at 1 expires
        self.assertIs(c.record("A", 2), True)
        self.assertIs(c.record("A", 1), False)
        self.assertEqual(c.count("A", 11, 10), 1)
        self.assertEqual(c.count("A", 12, 10), 0)
        self.assertEqual(c.count("A", 22, 10), 3)
        self.assertEqual(c.count("A", 30, 9), 1)

    def test_one_busy_ad_does_not_keep_expired_times(self):
        for c in (FlexibleClickCounter(10), LateClickCounter(10)):
            tracemalloc.start()
            try:
                for t in range(30000):
                    c.record("A", t)
                    if t % 5 == 0:
                        self.assertEqual(c.count("A", t, 10), min(t + 1, 10))
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            # Keeping all 30,000 times would need far more than this.
            self.assertLess(peak, 100_000)


if __name__ == "__main__":
    unittest.main()
