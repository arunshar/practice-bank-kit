"""Tests for i017. Run: practicebank test i017 --target solution"""

import random
import unittest

from solution import (
    FIVE_DAYS,
    FIVE_HOURS,
    FIVE_MINUTES,
    ONE_WEEK,
    CompactTopPinTracker,
    FlexibleWindowTracker,
    TopPinTracker,
    ViewedPinService,
    top_of_recent,
)

SOURCE_PINS = [
    {"981292206280418755": 50}, {"981292206280418756": 35},
    {"981292206280418757": 91}, {"981292206280418758": 92},
    {"981292206280418759": 3}, {"981292206280418760": 88},
    {"981292206280418761": 34}, {"981292206280418762": 9},
    {"981292206280418763": 77}, {"981292206280418764": 55},
]


def fill(tracker, views):
    for pin_id, score, viewed_at in views:
        tracker.add_new_pin(pin_id, score, viewed_at)
    return tracker


class BruteForce:
    """Keeps the newest view of every Pin forever and scans all of them."""

    def __init__(self, window):
        self.window = window
        self.pins = {}

    def add(self, pin_id, score, viewed_at):
        if pin_id not in self.pins or viewed_at >= self.pins[pin_id][1]:
            self.pins[pin_id] = (score, viewed_at)

    def live(self, now, window=None):
        window = window or self.window
        return [p for p, (_, t) in self.pins.items() if now - t < window]

    def top(self, now, window=None):
        best = None
        for pin_id in self.live(now, window):
            score, viewed_at = self.pins[pin_id]
            if best is None:
                best = pin_id
                continue
            best_score, best_time = self.pins[best]
            if (score > best_score
                    or (score == best_score and viewed_at > best_time)
                    or (score == best_score and viewed_at == best_time
                        and pin_id < best)):
                best = pin_id
        return best


class TopOfRecentTest(unittest.TestCase):
    def test_example_1_source(self):
        self.assertEqual(top_of_recent(SOURCE_PINS), "981292206280418758")

    def test_only_last_ten_pins_count(self):
        more = SOURCE_PINS + [{"a": 1}, {"b": 2}, {"c": 3}]
        self.assertEqual(top_of_recent(more), "981292206280418758")
        more.append({"d": 4})  # now the Pin with score 92 is the eleventh
        self.assertEqual(top_of_recent(more), "981292206280418760")

    def test_limit_counts_different_pins(self):
        pins = [{"a": 9}, {"b": 1}, {"b": 2}, {"b": 3}]
        self.assertEqual(top_of_recent(pins, limit=2), "a")
        self.assertEqual(top_of_recent(pins, limit=1), "b")

    def test_last_entry_sets_score_and_ties_go_to_later(self):
        self.assertEqual(top_of_recent([{"a": 9}, {"b": 5}, {"a": 1}]), "b")
        self.assertEqual(top_of_recent([{"a": 5}, {"b": 5}]), "b")

    def test_empty_and_negative_scores(self):
        self.assertIsNone(top_of_recent([]))
        self.assertEqual(top_of_recent([{"a": -5}, {"b": -9}]), "a")

    def test_invalid(self):
        for pins in ([{}], [{"a": 1, "b": 2}], [{"": 1}], [{7: 1}],
                     [{"a": "1"}], [{"a": float("nan")}], [{"a": True}],
                     ["a"], [5], [None], [("a",)]):
            with self.subTest(pins=pins), self.assertRaises(ValueError):
                top_of_recent(pins)
        for limit in (0, -1, True, 2.0):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                top_of_recent([{"a": 1}], limit)


class TopPinTrackerTest(unittest.TestCase):
    make = TopPinTracker

    def test_examples_2_to_4(self):
        views = [("1", 90, 0), ("2", 50, 4), ("3", 70, 6)]
        for now, expected in ((9, "1"), (10, "3"), (16, None)):
            with self.subTest(now=now):
                tracker = fill(self.make(10), views)
                self.assertEqual(tracker.get_top_scoring_pin(now), expected)

    def test_example_5_tie_goes_to_later_view(self):
        tracker = fill(self.make(10), [("1", 80, 1), ("2", 80, 3)])
        self.assertEqual(tracker.get_top_scoring_pin(5), "2")
        tracker = fill(self.make(10), [("2", 80, 3), ("1", 80, 1)])
        self.assertEqual(tracker.get_top_scoring_pin(5), "2")

    def test_example_6_second_view_replaces_the_first(self):
        tracker = fill(self.make(10), [("1", 90, 0), ("2", 50, 1), ("1", 40, 5)])
        self.assertEqual(tracker.get_top_scoring_pin(6), "2")
        self.assertEqual(tracker.get_top_scoring_pin(11), "1")
        self.assertIsNone(tracker.get_top_scoring_pin(15))

    def test_source_data_with_timestamps(self):
        tracker = self.make()
        for second, entry in enumerate(SOURCE_PINS):
            for pin_id, score in entry.items():
                tracker.add_new_pin(pin_id, score, second)
        self.assertEqual(tracker.get_top_scoring_pin(9), "981292206280418758")

    def test_empty(self):
        tracker = self.make()
        self.assertIsNone(tracker.remove_expired_pin(0))
        self.assertIsNone(tracker.get_top_scoring_pin(0))

    def test_same_score_and_time_uses_smaller_id(self):
        for order in (("10", "9"), ("9", "10")):
            tracker = fill(self.make(10), [(p, 5, 1) for p in order])
            self.assertEqual(tracker.get_top_scoring_pin(1), "10")

    def test_window_lengths_and_edges(self):
        self.assertEqual(
            (FIVE_MINUTES, FIVE_HOURS, FIVE_DAYS, ONE_WEEK),
            (300, 18000, 432000, 604800))
        for window in (1, FIVE_MINUTES, FIVE_HOURS, FIVE_DAYS, ONE_WEEK):
            with self.subTest(window=window):
                tracker = fill(self.make(window), [("1", 7, 100)])
                self.assertEqual(tracker.get_top_scoring_pin(99 + window), "1")
                self.assertIsNone(tracker.get_top_scoring_pin(100 + window))
        tracker = fill(self.make(), [("1", 7, 0)])
        self.assertEqual(tracker.get_top_scoring_pin(ONE_WEEK - 1), "1")
        self.assertIsNone(tracker.get_top_scoring_pin(ONE_WEEK))

    def test_remove_then_get_and_several_expired_at_once(self):
        tracker = fill(self.make(10), [
            ("1", 99, 0), ("2", 98, 1), ("3", 97, 2), ("4", 1, 8)])
        self.assertIsNone(tracker.remove_expired_pin(12))
        self.assertEqual(tracker.get_top_scoring_pin(12), "4")

    def test_get_does_not_consume_the_answer(self):
        tracker = fill(self.make(10), [("1", 5, 0)])
        self.assertEqual([tracker.get_top_scoring_pin(3) for _ in range(3)],
                         ["1"] * 3)

    def test_second_view_with_same_score_extends_life(self):
        tracker = fill(self.make(10), [("1", 9, 0), ("2", 3, 1), ("1", 9, 6)])
        self.assertEqual(tracker.get_top_scoring_pin(15), "1")
        self.assertIsNone(tracker.get_top_scoring_pin(16))

    def test_view_again_after_expiry(self):
        tracker = fill(self.make(10), [("1", 9, 0)])
        self.assertIsNone(tracker.get_top_scoring_pin(50))
        tracker.add_new_pin("1", 2, 50)
        self.assertEqual(tracker.get_top_scoring_pin(50), "1")

    def test_late_views(self):
        tracker = fill(self.make(10), [("1", 5, 20), ("2", 9, 12)])
        self.assertEqual(tracker.get_top_scoring_pin(21), "2")
        self.assertEqual(tracker.get_top_scoring_pin(22), "1")
        tracker.add_new_pin("3", 99, 12)  # exactly one window old
        self.assertEqual(tracker.get_top_scoring_pin(22), "1")
        tracker.add_new_pin("1", 1, 15)  # older than the known view
        tracker.add_new_pin("4", 3, 20)
        self.assertEqual(tracker.get_top_scoring_pin(22), "1")

    def test_same_pin_same_time_later_call_wins(self):
        tracker = fill(self.make(10), [("1", 9, 4), ("2", 5, 4), ("1", 2, 4)])
        self.assertEqual(tracker.get_top_scoring_pin(4), "2")

    def test_clock_must_not_go_back(self):
        tracker = fill(self.make(10), [("1", 5, 20)])
        for call in (tracker.get_top_scoring_pin, tracker.remove_expired_pin,
                     lambda now: tracker.update_score("1", 6, now)):
            with self.assertRaises(ValueError):
                call(19)
        self.assertEqual(tracker.get_top_scoring_pin(25), "1")
        with self.assertRaises(ValueError):
            tracker.get_top_scoring_pin(24)

    def test_update_score(self):
        tracker = fill(self.make(10), [("1", 90, 0), ("2", 50, 4)])
        self.assertIs(tracker.update_score("1", 10, 5), True)
        self.assertEqual(tracker.get_top_scoring_pin(5), "2")
        self.assertIs(tracker.update_score("1", 90, 5), True)
        self.assertEqual(tracker.get_top_scoring_pin(9), "1")
        self.assertIs(tracker.update_score("9", 99, 9), False)
        # The update did not refresh the view, so Pin 1 expires at 10.
        self.assertIs(tracker.update_score("1", 99, 10), False)
        self.assertEqual(tracker.get_top_scoring_pin(10), "2")

    def test_scores_can_be_negative_float_or_huge(self):
        tracker = fill(self.make(10), [("1", -3, 0), ("2", -2.5, 0)])
        self.assertEqual(tracker.get_top_scoring_pin(0), "2")
        tracker.add_new_pin("3", 10 ** 400, 0)
        self.assertEqual(tracker.get_top_scoring_pin(0), "3")

    def test_long_ids_stay_strings(self):
        tracker = fill(self.make(10), [("007", 5, 0), ("7", 4, 0)])
        self.assertEqual(tracker.get_top_scoring_pin(0), "007")

    def test_invalid_input_changes_nothing(self):
        tracker = fill(self.make(10), [("1", 5, 3)])
        bad = [("", 9, 4), (981, 9, 4), (None, 9, 4), ("2", "9", 4),
               ("2", True, 4), ("2", float("inf"), 4), ("2", float("nan"), 4),
               ("2", None, 4), ("2", 9, -1), ("2", 9, 4.0), ("2", 9, True)]
        for view in bad:
            with self.subTest(view=view), self.assertRaises(ValueError):
                tracker.add_new_pin(*view)
        for args in (("", 1, 4), ("1", "x", 4), ("1", 1, -1), ("1", 1, 4.5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                tracker.update_score(*args)
        for now in (-1, 3.0, None, True):
            with self.subTest(now=now), self.assertRaises(ValueError):
                tracker.get_top_scoring_pin(now)
        self.assertEqual(tracker.get_top_scoring_pin(3), "1")
        for window in (0, -5, 1.5, True, None):
            with self.subTest(window=window), self.assertRaises(ValueError):
                self.make(window)

    def test_score_that_returns_to_an_old_value(self):
        # The first heap entry of Pin 1 matches again after the third call.
        tracker = fill(self.make(10), [("1", 9, 0), ("2", 5, 3)])
        tracker.update_score("1", 1, 4)
        self.assertEqual(tracker.get_top_scoring_pin(4), "2")
        tracker.update_score("1", 9, 5)
        tracker.update_score("1", 9, 5)
        self.assertEqual(tracker.get_top_scoring_pin(9), "1")
        self.assertEqual(tracker.get_top_scoring_pin(10), "2")
        self.assertIsNone(tracker.get_top_scoring_pin(13))

    def test_view_from_the_future_expires_the_others(self):
        tracker = fill(self.make(10), [("1", 9, 0), ("2", 1, 10)])
        self.assertIs(tracker.update_score("1", 50, 10), False)
        self.assertEqual(tracker.get_top_scoring_pin(10), "2")

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(400):
            window = rng.randint(1, 12)
            tracker, brute, clock = self.make(window), BruteForce(window), 0
            for _ in range(60):
                action = rng.random()
                pin_id, score = str(rng.randint(1, 12)), rng.randint(-3, 6)
                if action < 0.5:
                    viewed_at = max(0, clock + rng.randint(-6, 3))
                    clock = max(clock, viewed_at)
                    tracker.add_new_pin(pin_id, score, viewed_at)
                    brute.add(pin_id, score, viewed_at)
                    continue
                clock += rng.choice((0, 0, 1, 2, 5))
                if action < 0.65:
                    is_live = pin_id in brute.live(clock)
                    self.assertIs(
                        tracker.update_score(pin_id, score, clock), is_live)
                    if is_live:
                        brute.pins[pin_id] = (score, brute.pins[pin_id][1])
                elif action < 0.75:
                    tracker.remove_expired_pin(clock)
                else:
                    self.assertEqual(
                        tracker.get_top_scoring_pin(clock), brute.top(clock))

    def test_many_calls(self):
        tracker = self.make(1000)
        for second in range(60000):
            tracker.add_new_pin(str(second), -second, second)
            self.assertEqual(tracker.get_top_scoring_pin(second),
                             str(max(0, second - 999)))


class CompactTopPinTrackerTest(TopPinTrackerTest):
    """Runs every test above again, and adds the size promise."""

    make = CompactTopPinTracker

    def test_expired_low_scores_do_not_pile_up(self):
        tracker = self.make(10)
        for second in range(5000):
            tracker.add_new_pin("top", 100, second)
            tracker.add_new_pin(str(second), 1, second)
            # At most 11 Pins are live, so the limit is 64.
            self.assertLessEqual(tracker.stored_entries, 64)
            self.assertEqual(tracker.get_top_scoring_pin(second), "top")

    def test_size_follows_the_peak_number_of_live_pins(self):
        rng = random.Random(5)
        tracker, brute, peak = self.make(150), BruteForce(150), 0
        for second in range(3000):
            pin_id, score = str(rng.randint(1, 400)), rng.randint(1, 50)
            tracker.add_new_pin(pin_id, score, second)
            brute.add(pin_id, score, second)
            peak = max(peak, len(brute.live(second)))
            self.assertLessEqual(tracker.stored_entries, max(64, 2 * peak))
            if second % 7 == 0:
                self.assertEqual(
                    tracker.get_top_scoring_pin(second), brute.top(second))

    def test_live_pins_are_all_kept(self):
        tracker = self.make(ONE_WEEK)
        for second in range(500):
            tracker.add_new_pin(str(second), second, second)
        self.assertGreaterEqual(tracker.stored_entries, 500)

    def test_repeated_updates_do_not_pile_up(self):
        tracker = fill(self.make(10), [("1", 0, 0)])
        for score in range(1, 2000):
            tracker.update_score("1", -score, 5)
            self.assertLessEqual(tracker.stored_entries, 64)
        self.assertEqual(tracker.get_top_scoring_pin(9), "1")


class FlexibleWindowTrackerTest(unittest.TestCase):
    def test_one_data_set_many_windows(self):
        tracker = fill(FlexibleWindowTracker(FIVE_DAYS), [
            ("1", 90, 0), ("2", 70, FIVE_DAYS - FIVE_HOURS),
            ("3", 50, FIVE_DAYS - 10)])
        now = FIVE_DAYS - 1
        self.assertEqual(tracker.get_top_scoring_pin(now), "1")
        self.assertEqual(tracker.get_top_scoring_pin(now, FIVE_DAYS), "1")
        self.assertEqual(tracker.get_top_scoring_pin(now, FIVE_HOURS), "2")
        self.assertEqual(tracker.get_top_scoring_pin(now, FIVE_MINUTES), "3")
        self.assertIsNone(tracker.get_top_scoring_pin(now, 9))
        self.assertEqual(tracker.get_top_scoring_pin(now, 10), "3")

    def test_ties_and_empty(self):
        self.assertIsNone(FlexibleWindowTracker(5).get_top_scoring_pin(0))
        tracker = fill(FlexibleWindowTracker(10), [("1", 8, 1), ("2", 8, 3)])
        self.assertEqual(tracker.get_top_scoring_pin(3), "2")
        for order in (("a", "b"), ("b", "a")):
            tracker = fill(FlexibleWindowTracker(10), [(p, 8, 1) for p in order])
            self.assertEqual(tracker.get_top_scoring_pin(1), "a")

    def test_order_window_and_score_rules(self):
        tracker = fill(FlexibleWindowTracker(10), [("1", 9, 5), ("2", 4, 6)])
        with self.assertRaises(ValueError):
            tracker.add_new_pin("3", 1, 5)
        for pin_id, score in (("1", 8), ("2", 3)):  # both can be an answer
            with self.assertRaises(ValueError):
                tracker.add_new_pin(pin_id, score, 7)
        for window in (11, 0, -1, True, 2.0):
            with self.subTest(window=window), self.assertRaises(ValueError):
                tracker.get_top_scoring_pin(7, window)
        self.assertEqual(tracker.get_top_scoring_pin(7), "1")
        with self.assertRaises(ValueError):
            tracker.get_top_scoring_pin(6)
        # Pin 1 expires at 15, so a lower score is a fresh start.
        tracker.add_new_pin("1", 1, 15)
        self.assertEqual(tracker.get_top_scoring_pin(15), "2")
        self.assertEqual(tracker.get_top_scoring_pin(16), "1")
        for view in (("", 1, 20), ("1", None, 20), ("1", 1, -1)):
            with self.subTest(view=view), self.assertRaises(ValueError):
                tracker.add_new_pin(*view)
        with self.assertRaises(ValueError):
            FlexibleWindowTracker(0)

    def test_score_may_fall_when_the_pin_is_not_an_answer(self):
        tracker = fill(FlexibleWindowTracker(10), [
            ("1", 9, 5), ("2", 4, 5), ("2", 3, 6)])  # same second as Pin 1
        self.assertEqual(tracker.get_top_scoring_pin(6, 1), "2")
        self.assertEqual(tracker.get_top_scoring_pin(6, 2), "1")

    def test_pin_viewed_again_exactly_at_expiry(self):
        tracker = fill(FlexibleWindowTracker(10), [("1", 9, 0), ("1", 3, 10)])
        self.assertEqual(tracker.get_top_scoring_pin(11), "1")
        with self.assertRaises(ValueError):
            tracker.add_new_pin("1", 2, 12)

    def test_failed_add_leaves_clock_alone(self):
        tracker = fill(FlexibleWindowTracker(10), [("1", 9, 5)])
        with self.assertRaises(ValueError):
            tracker.add_new_pin("1", 8, 7)
        self.assertEqual(tracker.get_top_scoring_pin(5), "1")

    def test_random_against_brute_force(self):
        rng = random.Random(71)
        for _ in range(400):
            limit = rng.randint(1, 15)
            tracker, brute, clock = FlexibleWindowTracker(limit), BruteForce(limit), 0
            scores = {}
            for _ in range(60):
                clock += rng.choice((0, 0, 1, 1, 2, 6))
                if rng.random() < 0.6:
                    pin_id = str(rng.randint(1, 12))
                    # A score may rise between views and never falls.
                    scores[pin_id] = scores.get(pin_id, rng.randint(0, 6)) + (
                        rng.random() < 0.2)
                    tracker.add_new_pin(pin_id, scores[pin_id], clock)
                    brute.add(pin_id, scores[pin_id], clock)
                else:
                    window = rng.choice((None, rng.randint(1, limit)))
                    self.assertEqual(
                        tracker.get_top_scoring_pin(clock, window),
                        brute.top(clock, window))


class ViewedPinServiceTest(unittest.TestCase):
    def test_users_are_separate(self):
        service = ViewedPinService(10)
        service.add_new_pin("user123", "1", 5, 100)
        service.add_new_pin("user456", "2", 9, 3)  # its own clock
        self.assertEqual(service.get_top_scoring_pin("user123", 100), "1")
        self.assertEqual(service.get_top_scoring_pin("user456", 4), "2")
        self.assertIsNone(service.get_top_scoring_pin("user456", 13))
        self.assertIsNone(service.get_top_scoring_pin("nobody", 0))

    def test_default_window_is_one_week(self):
        service = ViewedPinService()
        service.add_new_pin("user123", "1", 5, 0)
        self.assertEqual(service.get_top_scoring_pin("user123", ONE_WEEK - 1), "1")
        self.assertIsNone(service.get_top_scoring_pin("user123", ONE_WEEK))

    def test_invalid(self):
        service = ViewedPinService(10)
        for args in (("", "1", 5, 0), (7, "1", 5, 0), ("u", "", 5, 0),
                     ("u", "1", "5", 0), ("u", "1", 5, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                service.add_new_pin(*args)
        for args in (("", 0), ("nobody", -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                service.get_top_scoring_pin(*args)
        with self.assertRaises(ValueError):
            ViewedPinService(0)


if __name__ == "__main__":
    unittest.main()
