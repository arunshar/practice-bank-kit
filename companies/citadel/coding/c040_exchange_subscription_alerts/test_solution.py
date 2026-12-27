"""Tests for c040. They import only public names from the solution module."""

import random
import unittest

from solution import Alert, BurstDetector, ExchangeRouter


class BruteRouter:
    """Keep the full history and rescan it on every call."""

    def __init__(self, limit, window, live_only, cooldown):
        self.limit, self.window = limit, window
        self.live_only, self.cooldown = live_only, cooldown
        self.log = []  # [app, exchange, start, still_subscribed]
        self.alerts = []

    def recent_count(self, exchange, time):
        return sum(
            1
            for _, ex, start, live in self.log
            if ex == exchange
            and time - self.window < start <= time
            and (live or not self.live_only)
        )

    def subscribe(self, app, exchange, time):
        if exchange in self.exchanges_of(app):
            return None
        before = self.recent_count(exchange, time)
        self.log.append([app, exchange, time, True])
        after = self.recent_count(exchange, time)
        if self.cooldown is None:
            fire = before <= self.limit < after
        else:
            fire = after > self.limit and not any(
                a.exchange == exchange and time - a.time < self.cooldown
                for a in self.alerts
            )
        if not fire:
            return None
        self.alerts.append(Alert(exchange, time, after))
        return self.alerts[-1]

    def unsubscribe(self, app, exchange, time):
        for row in self.log:
            if row[0] == app and row[1] == exchange and row[3]:
                row[3] = False
                return True
        return False

    def apps_of(self, exchange):
        return sorted(r[0] for r in self.log if r[1] == exchange and r[3])

    def exchanges_of(self, app):
        return sorted(r[1] for r in self.log if r[0] == app and r[3])


class TestExamples(unittest.TestCase):
    def test_example_1_window_and_crossing(self):
        router = ExchangeRouter(limit=2, window=10)
        steps = [
            ("A", "NYSE", 1, None),
            ("B", "NYSE", 3, None),
            ("C", "NYSE", 5, Alert("NYSE", 5, 3)),
            ("D", "NYSE", 6, None),
            ("A", "NASDAQ", 6, None),
            ("E", "NYSE", 15, None),
            ("F", "NYSE", 16, None),
            ("G", "NYSE", 17, Alert("NYSE", 17, 3)),
        ]
        for app, exchange, time, expected in steps:
            with self.subTest(app=app, time=time):
                self.assertEqual(router.subscribe(app, exchange, time), expected)
        self.assertEqual(router.apps_of("NYSE"), list("ABCDEFG"))
        self.assertEqual(router.exchanges_of("A"), ["NASDAQ", "NYSE"])

    def test_example_2_duplicate_and_resubscribe(self):
        for live_only, last, count in (
            (False, Alert("X", 4, 2), 2),
            (True, None, 1),
        ):
            with self.subTest(live_only=live_only):
                router = ExchangeRouter(1, 10, live_only=live_only)
                self.assertIsNone(router.subscribe("A", "X", 1))
                self.assertIsNone(router.subscribe("A", "X", 2))
                self.assertEqual(router.recent_count("X", 2), 1)
                self.assertIs(router.unsubscribe("A", "X", 3), True)
                self.assertEqual(router.subscribe("A", "X", 4), last)
                self.assertEqual(router.recent_count("X", 4), count)

    def test_example_3_cooldown(self):
        router = ExchangeRouter(1, 100, cooldown=10)
        got = [router.subscribe(a, "X", t) for a, t in zip("ABCDE", (0, 1, 5, 10, 11))]
        self.assertEqual(
            got, [None, Alert("X", 1, 2), None, None, Alert("X", 11, 5)]
        )

    def test_example_4_burst_detector(self):
        detector = BurstDetector(2, 10)
        got = [detector.record(t) for t in (1, 3, 5, 6, 15, 16, 17)]
        self.assertEqual(got, [False, False, True, False, False, False, True])


class TestRules(unittest.TestCase):
    def test_window_edge(self):
        router = ExchangeRouter(1, 10)
        router.subscribe("A", "X", 5)
        self.assertEqual(router.recent_count("X", 14), 1)
        self.assertEqual(router.recent_count("X", 15), 0)
        self.assertIsNone(router.subscribe("B", "X", 15))
        self.assertEqual(router.subscribe("C", "X", 24), Alert("X", 24, 2))

    def test_equal_times_all_count(self):
        router = ExchangeRouter(2, 1)
        got = [router.subscribe(a, "X", 0) for a in "ABCD"]
        self.assertEqual(got, [None, None, Alert("X", 0, 3), None])

    def test_expiry_at_same_time_as_arrival_alerts_again(self):
        router = ExchangeRouter(2, 3)
        got = [router.subscribe(a, "X", t) for a, t in zip("ABCD", (1, 2, 3, 4))]
        self.assertEqual(got[2:], [Alert("X", 3, 3), Alert("X", 4, 3)])
        detector = BurstDetector(2, 3)
        self.assertEqual(
            [detector.record(t) for t in (1, 2, 3, 4)], [False, False, True, True]
        )

    def test_exchanges_are_independent(self):
        router = ExchangeRouter(1, 10, cooldown=5)
        router.subscribe("A", "X", 1)
        router.subscribe("A", "Y", 1)
        self.assertEqual(router.subscribe("B", "X", 1), Alert("X", 1, 2))
        self.assertEqual(router.subscribe("B", "Y", 1), Alert("Y", 1, 2))

    def test_subscription_outlives_window(self):
        for live_only in (False, True):
            router = ExchangeRouter(1, 5, live_only=live_only)
            router.subscribe("A", "X", 0)
            self.assertEqual(router.recent_count("X", 50), 0)
            self.assertEqual(router.apps_of("X"), ["A"])
            self.assertIsNone(router.subscribe("A", "X", 50))
            self.assertEqual(router.recent_count("X", 50), 0)
            self.assertIs(router.unsubscribe("A", "X", 51), True)
            self.assertEqual(router.apps_of("X"), [])
            self.assertEqual(router.exchanges_of("A"), [])

    def test_live_only_can_cross_again(self):
        router = ExchangeRouter(1, 100, live_only=True)
        router.subscribe("A", "X", 1)
        self.assertEqual(router.subscribe("B", "X", 2), Alert("X", 2, 2))
        router.unsubscribe("B", "X", 3)
        self.assertEqual(router.subscribe("C", "X", 4), Alert("X", 4, 2))

    def test_cooldown_zero_alerts_every_time(self):
        router = ExchangeRouter(1, 100, cooldown=0)
        got = [router.subscribe(a, "X", 0) for a in "ABC"]
        self.assertEqual(got, [None, Alert("X", 0, 2), Alert("X", 0, 3)])

    def test_unknown_names(self):
        router = ExchangeRouter(1, 1)
        self.assertEqual(router.apps_of("X"), [])
        self.assertEqual(router.exchanges_of("A"), [])
        self.assertEqual(router.recent_count("X", 0), 0)
        self.assertIs(router.unsubscribe("A", "X", 0), False)

    def test_returned_list_is_a_copy(self):
        router = ExchangeRouter(1, 1)
        router.subscribe("A", "X", 0)
        router.apps_of("X").clear()
        router.exchanges_of("A").clear()
        self.assertEqual(router.apps_of("X"), ["A"])
        self.assertEqual(router.exchanges_of("A"), ["X"])


class TestBadInput(unittest.TestCase):
    def test_constructor(self):
        for limit, window in ((0, 1), (-1, 1), (1, 0), (1, -5), (True, 1), (1, 1.5)):
            with self.subTest(limit=limit, window=window):
                with self.assertRaises(ValueError):
                    ExchangeRouter(limit, window)
                with self.assertRaises(ValueError):
                    BurstDetector(limit, window)
        for cooldown in (-1, True, 0.5):
            with self.assertRaises(ValueError):
                ExchangeRouter(1, 1, cooldown=cooldown)

    def test_bad_calls_change_nothing(self):
        router = ExchangeRouter(1, 10)
        router.subscribe("A", "X", 5)
        for app, exchange, time in (
            ("B", "X", 4), ("B", "X", -1), ("B", "X", True), ("B", "X", 6.0),
            ("", "X", 90), ("B", "", 90), (None, "X", 90), ("B", 7, 90),
        ):
            with self.subTest(app=app, exchange=exchange, time=time):
                with self.assertRaises(ValueError):
                    router.subscribe(app, exchange, time)
                with self.assertRaises(ValueError):
                    router.unsubscribe(app, exchange, time)
        with self.assertRaises(ValueError):
            router.recent_count("X", 4)
        with self.assertRaises(ValueError):
            router.recent_count("", 5)
        with self.assertRaises(ValueError):
            router.apps_of("")
        with self.assertRaises(ValueError):
            router.exchanges_of("")
        self.assertEqual(router.apps_of("X"), ["A"])
        self.assertEqual(router.recent_count("X", 5), 1)

    def test_time_is_shared_by_all_exchanges_and_calls(self):
        router = ExchangeRouter(1, 10)
        router.recent_count("X", 9)
        with self.assertRaises(ValueError):
            router.subscribe("A", "Y", 8)
        router.unsubscribe("A", "Y", 12)
        with self.assertRaises(ValueError):
            router.recent_count("X", 11)

    def test_rejected_query_does_not_move_the_clock(self):
        router = ExchangeRouter(1, 10)
        router.subscribe("A", "X", 5)
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                router.recent_count(bad, 500)
        self.assertEqual(router.recent_count("X", 6), 1)

    def test_duplicate_subscribe_moves_the_clock(self):
        router = ExchangeRouter(1, 10)
        router.subscribe("A", "X", 1)
        self.assertIsNone(router.subscribe("A", "X", 8))
        with self.assertRaises(ValueError):
            router.subscribe("B", "X", 7)
        self.assertEqual(router.apps_of("X"), ["A"])

    def test_live_only_unsubscribe_after_expiry(self):
        router = ExchangeRouter(1, 5, live_only=True)
        router.subscribe("A", "X", 0)
        router.subscribe("B", "X", 5)
        self.assertIs(router.unsubscribe("A", "X", 6), True)
        self.assertEqual(router.recent_count("X", 6), 1)
        self.assertEqual(router.subscribe("A", "X", 7), Alert("X", 7, 2))

    def test_detector_time(self):
        detector = BurstDetector(1, 10)
        detector.record(5)
        for time in (4, -1, True, 5.5):
            with self.assertRaises(ValueError):
                detector.record(time)
        self.assertIs(detector.record(5), True)


class TestRandom(unittest.TestCase):
    def test_router_matches_brute_force(self):
        rng = random.Random(40)
        fired = 0
        for _ in range(400):
            args = (
                rng.randint(1, 4), rng.randint(1, 12),
                rng.random() < 0.5, rng.choice([None, None, 0, 1, 3, 8]),
            )
            router = ExchangeRouter(args[0], args[1], live_only=args[2], cooldown=args[3])
            brute = BruteRouter(*args)
            time = 0
            for _ in range(60):
                time += rng.choice([0, 0, 1, 1, 2, 5])
                app, exchange = rng.choice("ABCDEFG"), rng.choice("XY")
                roll = rng.random()
                name = "subscribe" if roll < 0.65 else "unsubscribe"
                got = getattr(router, name)(app, exchange, time)
                self.assertEqual(got, getattr(brute, name)(app, exchange, time), args)
                fired += isinstance(got, Alert)
                self.assertEqual(router.apps_of(exchange), brute.apps_of(exchange))
                self.assertEqual(router.exchanges_of(app), brute.exchanges_of(app))
                if roll < 0.3:
                    self.assertEqual(
                        router.recent_count(exchange, time),
                        brute.recent_count(exchange, time),
                    )
        self.assertGreater(fired, 200)

    def test_detector_matches_brute_force(self):
        rng = random.Random(41)
        for _ in range(500):
            limit, window = rng.randint(1, 5), rng.randint(1, 12)
            detector, times, time = BurstDetector(limit, window), [], 0
            for _ in range(50):
                time += rng.choice([0, 0, 1, 2, 3, 9])
                before = sum(1 for s in times if time - window < s)
                times.append(time)
                self.assertIs(detector.record(time), before == limit)

    def test_large_input(self):
        router = ExchangeRouter(1000, 50_000)
        detector = BurstDetector(1000, 50_000)
        alerts = 0
        for i in range(100_000):
            alert = router.subscribe(f"app{i}", "X", i)
            alerts += alert is not None
            self.assertIs(detector.record(i), alert is not None)
        self.assertEqual(alerts, 1)
        self.assertEqual(router.recent_count("X", 99_999), 50_000)


if __name__ == "__main__":
    unittest.main()
