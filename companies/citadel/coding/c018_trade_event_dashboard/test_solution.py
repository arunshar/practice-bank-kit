"""Tests for the dashboard logic. Run: practicebank test c018 --target solution"""

import random
import tracemalloc
import unittest

from solution import Dashboard, RollingHighLow


def trade(event_id, timestamp, side, price, size):
    return {"id": event_id, "timestamp": timestamp, "tradeType": "trade",
            "side": side, "price": price, "size": size}


def quote(event_id, timestamp, bid, ask, bid_size=1, ask_size=1):
    return {"id": event_id, "timestamp": timestamp, "tradeType": "quote",
            "bid": bid, "bidSize": bid_size, "ask": ask, "askSize": ask_size}


A = trade("A", 1000, "buy", 10000, 10)
B = trade("B", 2000, "sell", 10010, 30)
Q = quote("Q", 3000, 9990, 10010, 5, 7)
C = trade("C", 4000, "sell", 10020, 20)


def ids(board, name):
    return [event["id"] for event in board.section(name)]


def feed_all(board, *events):
    for event in events:
        board.receive(event, event["timestamp"])


class Examples(unittest.TestCase):
    def test_example_1_feeds_and_summary(self):
        board = Dashboard()
        feed_all(board, A, B, Q, C)
        self.assertEqual(board.section("sell"), [C, B])
        self.assertEqual(board.section("buy"), [A])
        self.assertEqual(board.section("quote"), [Q])
        s = board.summary()
        self.assertEqual((s.trade_count, s.buy_volume, s.sell_volume), (3, 10, 50))
        self.assertAlmostEqual(s.vwap, 600700 / 60)
        self.assertEqual((s.quote_count, s.average_spread), (1, 20.0))

    def test_example_2_quiet_stream(self):
        board = Dashboard()
        feed_all(board, A, B, Q, C)
        board.tick(31000)
        self.assertEqual(board.summary().trade_count, 3)
        board.tick(31001)
        s = board.summary()
        self.assertEqual((s.trade_count, s.buy_volume, s.vwap), (2, 0, 10014.0))
        self.assertEqual(ids(board, "buy"), ["A"])

    def test_example_3_catch_up(self):
        board = Dashboard(resume_mode="catch_up")
        feed_all(board, A)
        board.pause()
        feed_all(board, B)
        self.assertEqual(ids(board, "sell"), [])
        self.assertEqual(board.summary().trade_count, 1)
        board.resume(2500)
        self.assertEqual(ids(board, "sell"), ["B"])
        self.assertEqual(board.summary().trade_count, 2)
        self.assertEqual(board.missed_count, 0)

    def test_example_4_skip(self):
        board = Dashboard(resume_mode="skip")
        feed_all(board, A)
        board.pause()
        feed_all(board, B)
        self.assertEqual(ids(board, "sell"), [])
        board.resume(2500)
        self.assertEqual(ids(board, "sell"), [])
        self.assertEqual(board.summary().trade_count, 1)
        self.assertEqual(board.missed_count, 1)
        feed_all(board, C)
        self.assertEqual(ids(board, "sell"), ["C"])


class FeedRules(unittest.TestCase):
    def test_empty_page(self):
        board = Dashboard()
        for name in ("quote", "buy", "sell"):
            self.assertEqual(board.section(name), [])
        self.assertEqual(tuple(board.summary()), (0, 0, 0, None, 0, None))
        self.assertFalse(board.paused)

    def test_late_event_is_sorted_by_timestamp(self):
        board = Dashboard()
        board.receive(C, 4000)
        board.receive(B, 4100)
        self.assertEqual(ids(board, "sell"), ["C", "B"])

    def test_tie_shows_later_arrival_first(self):
        board = Dashboard()
        board.receive(trade("x", 5, "buy", 1, 1), 5)
        board.receive(trade("y", 5, "buy", 1, 1), 5)
        self.assertEqual(ids(board, "buy"), ["y", "x"])

    def test_tie_in_a_full_feed_drops_the_earlier_arrival(self):
        board = Dashboard(feed_limit=1)
        board.receive(trade("x", 5, "buy", 1, 1), 5)
        board.receive(trade("y", 5, "buy", 1, 1), 5)
        self.assertEqual(ids(board, "buy"), ["y"])
        self.assertEqual(board.summary().trade_count, 2)

    def test_limit_is_per_section_and_does_not_touch_summary(self):
        board = Dashboard(feed_limit=2)
        for i in range(4):
            board.receive(trade(f"t{i}", i, "buy", 100, 1), i)
        board.receive(quote("q", 4, 9, 10), 4)
        self.assertEqual(ids(board, "buy"), ["t3", "t2"])
        self.assertEqual(ids(board, "quote"), ["q"])
        self.assertEqual(board.summary().trade_count, 4)

    def test_event_too_old_for_a_full_feed_still_counts(self):
        board = Dashboard(feed_limit=1)
        board.receive(C, 4000)
        board.receive(B, 4000)
        self.assertEqual(ids(board, "sell"), ["C"])
        self.assertEqual(board.summary().trade_count, 2)

    def test_repeated_id_is_ignored(self):
        board = Dashboard(feed_limit=1)
        board.receive(B, 2000)
        board.receive(C, 4000)  # B leaves the feed but still counts.
        board.receive(B, 4500)
        self.assertEqual(board.summary().trade_count, 2)
        board.tick(100000)  # C leaves the summary but stays in the feed.
        board.receive(C, 100000)
        self.assertEqual(ids(board, "sell"), ["C"])

    def test_forgotten_id_can_be_used_again(self):
        board = Dashboard(window_ms=10, feed_limit=1)
        board.receive(trade("x", 0, "buy", 5, 1), 0)
        board.receive(trade("y", 100, "buy", 5, 1), 100)
        board.receive(trade("x", 105, "buy", 7, 2), 105)
        self.assertEqual(ids(board, "buy"), ["x"])
        self.assertEqual(board.summary().buy_volume, 3)

    def test_caller_cannot_change_the_page(self):
        board = Dashboard()
        event = dict(A)
        board.receive(event, 1000)
        event["size"] = 999
        board.section("buy")[0]["size"] = 999
        self.assertEqual(board.section("buy"), [A])
        board.pause()
        board.section("buy")[0]["size"] = 999
        self.assertEqual(board.section("buy"), [A])
        board.resume(90000)
        self.assertEqual(board.summary().buy_volume, 0)


class WindowRules(unittest.TestCase):
    def test_edge_on_arrival(self):
        board = Dashboard(window_ms=10)
        board.receive(trade("in", 90, "buy", 5, 1), 100)
        board.receive(trade("out", 89, "buy", 5, 1), 100)
        self.assertEqual(board.summary().trade_count, 1)
        self.assertEqual(ids(board, "buy"), ["in", "out"])

    def test_arrival_also_expires_old_events(self):
        board = Dashboard(window_ms=10)
        board.receive(trade("a", 0, "buy", 5, 1), 0)
        board.receive(trade("b", 11, "sell", 6, 2), 11)
        self.assertEqual(board.summary()[:4], (1, 0, 2, 6.0))

    def test_late_event_expires_before_newer_one(self):
        board = Dashboard(window_ms=10)
        board.receive(trade("new", 20, "buy", 5, 1), 20)
        board.receive(trade("late", 12, "sell", 5, 4), 20)
        board.tick(23)
        self.assertEqual(board.summary()[:3], (1, 1, 0))

    def test_future_event_counts_at_once(self):
        board = Dashboard(window_ms=10)
        board.receive(trade("f", 50, "buy", 5, 1), 0)
        self.assertEqual(board.summary().trade_count, 1)
        board.tick(60)
        self.assertEqual(board.summary().trade_count, 1)
        board.tick(61)
        self.assertEqual(board.summary().trade_count, 0)

    def test_clock_does_not_go_back(self):
        board = Dashboard(window_ms=10)
        board.tick(100)
        board.receive(trade("old", 80, "buy", 5, 1), 85)
        self.assertEqual(board.summary().trade_count, 0)

    def test_crossed_quote(self):
        board = Dashboard()
        board.receive(quote("q1", 0, 12, 10), 0)
        board.receive(quote("q2", 0, 10, 15), 0)
        self.assertEqual(board.summary().average_spread, 1.5)


class PauseRules(unittest.TestCase):
    def test_time_does_not_change_a_paused_page(self):
        board = Dashboard()
        feed_all(board, A)
        board.pause()
        self.assertTrue(board.paused)
        board.tick(99999)
        self.assertEqual(board.summary().trade_count, 1)
        board.resume(99999)
        self.assertFalse(board.paused)
        self.assertEqual(board.summary().trade_count, 0)

    def test_old_event_from_pause_is_shown_but_not_counted(self):
        board = Dashboard()
        board.pause()
        feed_all(board, A, C)
        board.resume(32000)
        self.assertEqual(ids(board, "buy"), ["A"])
        self.assertEqual(board.summary().trade_count, 1)

    def test_second_pause_keeps_the_first_view(self):
        board = Dashboard()
        board.pause()
        feed_all(board, A)
        board.pause()
        self.assertEqual(ids(board, "buy"), [])

    def test_resume_while_running_moves_time(self):
        board = Dashboard()
        feed_all(board, A)
        board.resume(31001)
        self.assertEqual(board.summary().trade_count, 0)

    def test_skip_keeps_earlier_events_that_still_count(self):
        board = Dashboard(resume_mode="skip")
        feed_all(board, A, B)
        board.pause()
        feed_all(board, Q, C)
        board.resume(31500)
        self.assertEqual(board.summary()[:3], (1, 0, 30))
        self.assertEqual(board.missed_count, 2)


    def test_skipped_event_can_be_received_after_the_pause(self):
        board = Dashboard(resume_mode="skip")
        board.pause()
        feed_all(board, A, A)
        board.resume(1500)
        self.assertEqual(board.missed_count, 2)
        board.receive(A, 1600)
        self.assertEqual(ids(board, "buy"), ["A"])
        self.assertEqual(board.summary().buy_volume, 10)

    def test_long_pause_does_not_store_every_event(self):
        for mode in ("catch_up", "skip"):
            board = Dashboard(window_ms=10, feed_limit=5, resume_mode=mode)
            board.pause()
            tracemalloc.start()
            try:
                for i in range(20_000):
                    board.receive(trade(f"t{i}", i, "sell", 100, 1), i)
                current, _ = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            with self.subTest(mode=mode):
                self.assertLess(current, 200_000)  # 20,000 events need megabytes.
                board.resume(19_999)
                kept = 11 if mode == "catch_up" else 0
                self.assertEqual(board.summary().trade_count, kept)


class BadInput(unittest.TestCase):
    def test_settings(self):
        for bad in ({"window_ms": 0}, {"window_ms": -1}, {"window_ms": 1.5},
                    {"window_ms": True}, {"feed_limit": 0},
                    {"feed_limit": "3"}, {"resume_mode": "later"}):
            with self.subTest(bad), self.assertRaises(ValueError):
                Dashboard(**bad)

    def test_bad_events_change_nothing(self):
        good_trade, good_quote = dict(A, id="Z"), dict(Q, id="Z")
        bad_events = [
            None, {},
            dict(good_trade, id=""), dict(good_trade, id=7),
            dict(good_trade, timestamp=-1), dict(good_trade, timestamp=1.0),
            dict(good_trade, tradeType="sell"), dict(good_trade, side="SELL"),
            dict(good_trade, side=None), dict(good_trade, side="quote"),
            dict(good_trade, price=0), dict(good_trade, size=0),
            dict(good_trade, size=True), dict(good_quote, bid=0),
            dict(good_quote, ask=None), dict(good_quote, bidSize=-1),
            dict(good_quote, askSize=-1),
        ]
        for mode in ("catch_up", "skip"):
            board = Dashboard(resume_mode=mode)
            feed_all(board, A)
            board.pause()
            for bad in bad_events:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    board.receive(bad, 99999)
            for now in (-1, 1.5, None, True):
                with self.subTest(now=now):
                    self.assertRaises(ValueError, board.receive, B, now)
                    self.assertRaises(ValueError, board.tick, now)
                    self.assertRaises(ValueError, board.resume, now)
            self.assertTrue(board.paused)
            board.resume(1000)
            self.assertEqual(board.missed_count, 0)
            self.assertEqual(board.summary()[:3], (1, 10, 0))
            self.assertEqual(ids(board, "sell"), [])

    def test_section_name(self):
        for bad in ("trade", "", None, 0):
            with self.subTest(bad), self.assertRaises(ValueError):
                Dashboard().section(bad)

    def test_zero_quote_size_is_valid(self):
        board = Dashboard()
        board.receive(quote("q", 0, 1, 2, 0, 0), 0)
        self.assertEqual(board.summary().quote_count, 1)


class SlowDashboard:
    """Keeps every accepted event and recomputes everything on each read."""

    def __init__(self, window_ms, limit, mode):
        self.window_ms, self.limit, self.mode = window_ms, limit, mode
        self.events, self.clock, self.missed = [], 0, 0
        self.frozen = None

    def live(self):
        feeds = {}
        for name in ("quote", "buy", "sell"):
            rows = [(e["timestamp"], n, e) for n, e in enumerate(self.events)
                    if (e["tradeType"] if e["tradeType"] == "quote"
                        else e["side"]) == name]
            rows.sort(key=lambda row: row[:2], reverse=True)
            feeds[name] = [row[2] for row in rows[:self.limit]]
        active = [e for e in self.events
                  if self.clock - e["timestamp"] <= self.window_ms]
        trades = [e for e in active if e["tradeType"] == "trade"]
        quotes = [e for e in active if e["tradeType"] == "quote"]
        buys = sum(e["size"] for e in trades if e["side"] == "buy")
        sells = sum(e["size"] for e in trades if e["side"] == "sell")
        value = sum(e["size"] * e["price"] for e in trades)
        spread = sum(e["ask"] - e["bid"] for e in quotes)
        stats = (len(trades), buys, sells,
                 value / (buys + sells) if trades else None,
                 len(quotes), spread / len(quotes) if quotes else None)
        return feeds, stats, active

    def tick(self, now):
        self.clock = max(self.clock, now)

    def receive(self, event, now):
        self.tick(now)
        if self.frozen and self.mode == "skip":
            self.missed += 1
            return
        feeds, _, active = self.live()
        known = {e["id"] for rows in feeds.values() for e in rows}
        known |= {e["id"] for e in active}
        if event["id"] not in known:
            self.events.append(event)

    def view(self):
        return self.frozen or self.live()[:2]


class Randomized(unittest.TestCase):
    def test_against_full_recomputation(self):
        rng = random.Random(18)
        for round_number in range(120):
            window, limit = rng.randint(1, 25), rng.randint(1, 5)
            mode = rng.choice(["catch_up", "skip"])
            fast = Dashboard(window, limit, mode)
            slow = SlowDashboard(window, limit, mode)
            now = 0
            for step in range(70):
                now = max(0, now + rng.choice([0, 0, 1, 2, 3, 9, -2]))
                action = rng.random()
                if action < 0.7:
                    stamp = max(0, now - rng.choice([0, 0, 1, 4, 12, 30, -3]))
                    name = f"e{rng.randint(0, 60)}"
                    if rng.random() < 0.4:
                        event = quote(name, stamp, rng.randint(1, 9), rng.randint(1, 9))
                    else:
                        event = trade(name, stamp, rng.choice(["buy", "sell"]),
                                      rng.randint(1, 50), rng.randint(1, 9))
                    fast.receive(event, now)
                    slow.receive(event, now)
                elif action < 0.85:
                    fast.tick(now)
                    slow.tick(now)
                elif action < 0.92:
                    fast.pause()
                    slow.frozen = slow.view()
                else:
                    fast.resume(now)
                    slow.tick(now)
                    slow.frozen = None
                feeds, stats = slow.view()
                with self.subTest(round=round_number, step=step):
                    self.assertEqual(tuple(fast.summary()), stats)
                    for section in ("quote", "buy", "sell"):
                        self.assertEqual(fast.section(section), feeds[section])
                    self.assertEqual(fast.missed_count, slow.missed)


class HighLow(unittest.TestCase):
    def test_small_case(self):
        window = RollingHighLow(10)
        self.assertEqual(window.high_low(0), (None, None))
        window.add(0, 50)
        window.add(5, 20)
        window.add(5, 30)
        self.assertEqual(window.high_low(10), (50, 20))
        self.assertEqual(window.high_low(11), (30, 20))
        self.assertEqual(window.high_low(15), (30, 20))
        self.assertEqual(window.high_low(16), (None, None))

    def test_equal_prices_last_as_long_as_the_newest(self):
        window = RollingHighLow(10)
        window.add(0, 50)
        window.add(8, 50)
        self.assertEqual(window.high_low(18), (50, 50))

    def test_clock_does_not_go_back(self):
        window = RollingHighLow(10)
        window.high_low(100)
        window.add(80, 5)
        self.assertEqual(window.high_low(85), (None, None))

    def test_bad_input(self):
        for bad in (0, -5, 2.5, True):
            self.assertRaises(ValueError, RollingHighLow, bad)
        window = RollingHighLow(10)
        window.add(5, 1)
        for args in ((4, 1), (-1, 1), (6, 0), (6, 1.5), (True, 1)):
            with self.subTest(args), self.assertRaises(ValueError):
                window.add(*args)
        self.assertRaises(ValueError, window.high_low, -1)
        self.assertEqual(window.high_low(15), (1, 1))

    def test_random_against_scan(self):
        rng = random.Random(81)
        for _ in range(100):
            length = rng.randint(1, 20)
            window, seen, now = RollingHighLow(length), [], 0
            for _ in range(80):
                now += rng.choice([0, 0, 1, 2, 7])
                if rng.random() < 0.7:
                    price = rng.randint(1, 12)
                    window.add(now, price)
                    seen.append((now, price))
                live = [p for t, p in seen if now - t <= length]
                expected = (max(live), min(live)) if live else (None, None)
                self.assertEqual(window.high_low(now), expected)


if __name__ == "__main__":
    unittest.main()
