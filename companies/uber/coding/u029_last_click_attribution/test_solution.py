import random
import unittest

from solution import (
    DEFAULT_WINDOW_SECONDS,
    AttributionTracker,
    CorrectingAttributionTracker,
    OutOfOrderAttributionTracker,
)

ALL_TRACKERS = (AttributionTracker, OutOfOrderAttributionTracker,
                CorrectingAttributionTracker)
ANY_ORDER_TRACKERS = (OutOfOrderAttributionTracker, CorrectingAttributionTracker)
USERS = ("u1", "u2", "u3")
CAMPAIGNS = ("A", "B", "C")


class BruteForce:
    """Rescan every click for every conversion, straight from the rules."""

    def __init__(self, window, corrects):
        self.window = window
        self.corrects = corrects
        self.events = []  # ("click", user, campaign, time) or ("conv", user, None, time)

    def add(self, event):
        self.events.append(event)

    def decide(self, position):
        _, user, _, time = self.events[position]
        visible = self.events if self.corrects else self.events[:position]
        best = None
        for order, (kind, other, campaign, click_time) in enumerate(visible):
            if kind != "click" or other != user:
                continue
            if time - self.window <= click_time <= time:
                if best is None or (click_time, order) > best[:2]:
                    best = (click_time, order, campaign)
        return None if best is None else best[2]

    def rows(self):
        found = [(event[3], position, event[1], self.decide(position))
                 for position, event in enumerate(self.events) if event[0] == "conv"]
        return sorted(found, key=lambda row: row[:2])

    def campaign(self, wanted):
        return [(user, time) for time, _, user, won in self.rows() if won == wanted]

    def user(self, wanted):
        return [(time, won) for time, _, user, won in self.rows() if user == wanted]


def send(tracker, event):
    kind, user, campaign, time = event
    if kind == "click":
        return tracker.recordClick(user, campaign, time)
    return tracker.recordConversion(user, time)


def random_events(rng, count, max_time):
    events = []
    for _ in range(count):
        time = rng.randint(0, max_time)
        if rng.random() < 0.5:
            events.append(("click", rng.choice(USERS), rng.choice(CAMPAIGNS), time))
        else:
            events.append(("conv", rng.choice(USERS), None, time))
    return events


class SharedRules(unittest.TestCase):
    """Rules that all three trackers share on ordered input."""

    def each(self, *args):
        for tracker_class in ALL_TRACKERS:
            with self.subTest(tracker=tracker_class.__name__):
                yield tracker_class(*args)

    def test_example_1_boundaries(self):
        self.assertEqual(DEFAULT_WINDOW_SECONDS, 300)
        for click_time, expected in ((700, "A"), (1000, "A"), (699, None), (None, None)):
            for tracker in self.each():
                if click_time is not None:
                    self.assertIsNone(tracker.recordClick("u1", "A", click_time))
                self.assertEqual(tracker.recordConversion("u1", 1000), expected)
                self.assertEqual(tracker.getUserAttribution("u1"), [(1000, expected)])
                self.assertEqual(tracker.getCampaignConversions("A"),
                                 [("u1", 1000)] if expected else [])

    def test_example_2_full_run(self):
        for tracker in self.each():
            tracker.recordClick("u1", "A", 100)
            tracker.recordClick("u1", "B", 200)
            tracker.recordClick("u2", "A", 250)
            self.assertEqual(tracker.recordConversion("u1", 300), "B")
            self.assertEqual(tracker.recordConversion("u2", 300), "A")
            self.assertEqual(tracker.recordConversion("u1", 500), "B")
            self.assertIsNone(tracker.recordConversion("u1", 501))
            self.assertEqual(tracker.getCampaignConversions("A"), [("u2", 300)])
            self.assertEqual(tracker.getCampaignConversions("B"),
                             [("u1", 300), ("u1", 500)])
            self.assertEqual(tracker.getUserAttribution("u1"),
                             [(300, "B"), (500, "B"), (501, None)])
            self.assertEqual(tracker.getUserAttribution("nobody"), [])

    def test_example_3_tied_clicks(self):
        for tracker in self.each():
            tracker.recordClick("u1", "A", 50)
            tracker.recordClick("u1", "B", 50)
            self.assertEqual(tracker.recordConversion("u1", 60), "B")
            self.assertEqual(tracker.getCampaignConversions("A"), [])

    def test_other_users_click_never_counts(self):
        for tracker in self.each():
            tracker.recordClick("u2", "A", 10)
            self.assertIsNone(tracker.recordConversion("u1", 10))

    def test_repeated_conversions_are_separate(self):
        for tracker in self.each():
            tracker.recordClick("u1", "A", 0)
            tracker.recordConversion("u1", 5)
            tracker.recordConversion("u1", 5)
            self.assertEqual(tracker.getCampaignConversions("A"), [("u1", 5), ("u1", 5)])
            self.assertEqual(tracker.getUserAttribution("u1"), [(5, "A"), (5, "A")])

    def test_tied_conversions_keep_recording_order(self):
        for tracker in self.each():
            tracker.recordClick("u2", "A", 0)
            tracker.recordClick("u1", "A", 0)
            tracker.recordConversion("u2", 5)
            tracker.recordConversion("u1", 5)
            self.assertEqual(tracker.getCampaignConversions("A"), [("u2", 5), ("u1", 5)])

    def test_custom_and_zero_window(self):
        for tracker in self.each(0):
            tracker.recordClick("u1", "A", 7)
            self.assertEqual(tracker.recordConversion("u1", 7), "A")
            self.assertIsNone(tracker.recordConversion("u1", 8))
        for tracker in self.each(10):
            tracker.recordClick("u1", "A", 0)
            self.assertEqual(tracker.recordConversion("u1", 10), "A")
            self.assertIsNone(tracker.recordConversion("u1", 11))

    def test_conversion_time_smaller_than_the_window(self):
        # t - 300 is negative here, and a click at time 0 must still count.
        for tracker in self.each():
            tracker.recordClick("u1", "A", 0)
            self.assertEqual(tracker.recordConversion("u1", 0), "A")
            self.assertEqual(tracker.recordConversion("u1", 299), "A")
            self.assertEqual(tracker.recordConversion("u1", 300), "A")
            self.assertIsNone(tracker.recordConversion("u1", 301))

    def test_newest_click_wins_over_an_earlier_return_to_a_campaign(self):
        # A, then B, then A again. The conversion belongs to A once.
        for tracker in self.each():
            for campaign, time in (("A", 1), ("B", 2), ("A", 3)):
                tracker.recordClick("u1", campaign, time)
            tracker.recordConversion("u1", 3)
            self.assertEqual(tracker.getCampaignConversions("A"), [("u1", 3)])
            self.assertEqual(tracker.getCampaignConversions("B"), [])

    def test_unknown_ids_and_returned_copies(self):
        for tracker in self.each():
            self.assertEqual(tracker.getCampaignConversions("A"), [])
            self.assertEqual(tracker.getUserAttribution("u1"), [])
            tracker.recordClick("u1", "A", 0)
            tracker.recordConversion("u1", 1)
            tracker.getCampaignConversions("A").clear()
            tracker.getUserAttribution("u1").clear()
            self.assertEqual(tracker.getCampaignConversions("A"), [("u1", 1)])
            self.assertEqual(tracker.getUserAttribution("u1"), [(1, "A")])

    def test_bad_input_is_rejected_without_a_trace(self):
        for tracker_class in ALL_TRACKERS:
            for window in (-1, 1.5, "300", None, True):
                with self.subTest(tracker=tracker_class.__name__, window=window):
                    with self.assertRaises(ValueError):
                        tracker_class(window)
        for tracker in self.each():
            for time in (-1, 2.0, "3", None, True):
                with self.assertRaises(ValueError):
                    tracker.recordClick("u1", "A", time)
                with self.assertRaises(ValueError):
                    tracker.recordConversion("u1", time)
            for bad_id in ("", None, 5):
                with self.assertRaises(ValueError):
                    tracker.recordClick(bad_id, "A", 9)
                with self.assertRaises(ValueError):
                    tracker.recordClick("u1", bad_id, 9)
                with self.assertRaises(ValueError):
                    tracker.recordConversion(bad_id, 9)
            for bad_id in ("", None, 5, ["A"]):
                with self.assertRaises(ValueError):
                    tracker.getCampaignConversions(bad_id)
                with self.assertRaises(ValueError):
                    tracker.getUserAttribution(bad_id)
            # Time 0 still works, so no rejected call moved the clock or left data.
            self.assertIsNone(tracker.recordConversion("u1", 0))
            self.assertEqual(tracker.getUserAttribution("u1"), [(0, None)])


class OrderedTracker(unittest.TestCase):
    def test_earlier_timestamp_is_rejected(self):
        tracker = AttributionTracker()
        tracker.recordClick("u1", "A", 100)
        with self.assertRaises(ValueError):
            tracker.recordClick("u1", "B", 99)
        with self.assertRaises(ValueError):
            tracker.recordConversion("u2", 99)  # the order covers all users
        self.assertEqual(tracker.recordConversion("u1", 100), "A")
        with self.assertRaises(ValueError):
            tracker.recordClick("u1", "B", 99)
        self.assertEqual(tracker.getUserAttribution("u2"), [])

    def test_conversion_time_also_moves_the_clock(self):
        tracker = AttributionTracker()
        tracker.recordConversion("u1", 50)
        with self.assertRaises(ValueError):
            tracker.recordClick("u2", "A", 49)

    def test_click_after_conversion_in_the_same_second(self):
        tracker = AttributionTracker()
        self.assertIsNone(tracker.recordConversion("u1", 10))
        tracker.recordClick("u1", "A", 10)
        self.assertEqual(tracker.getUserAttribution("u1"), [(10, None)])


class AnyOrderTrackers(unittest.TestCase):
    def test_late_click_example(self):
        for tracker_class, expected in ((OutOfOrderAttributionTracker, "A"),
                                        (CorrectingAttributionTracker, "B")):
            with self.subTest(tracker=tracker_class.__name__):
                tracker = tracker_class()
                tracker.recordClick("u1", "A", 100)
                self.assertEqual(tracker.recordConversion("u1", 200), "A")
                tracker.recordClick("u1", "B", 150)
                self.assertEqual(tracker.getUserAttribution("u1"), [(200, expected)])
                self.assertEqual(tracker.getCampaignConversions(expected), [("u1", 200)])
                other = "B" if expected == "A" else "A"
                self.assertEqual(tracker.getCampaignConversions(other), [])

    def test_future_click_is_ignored(self):
        for tracker_class in ANY_ORDER_TRACKERS:
            with self.subTest(tracker=tracker_class.__name__):
                tracker = tracker_class()
                tracker.recordClick("u1", "A", 500)
                self.assertIsNone(tracker.recordConversion("u1", 499))
                tracker.recordClick("u1", "B", 450)
                self.assertEqual(tracker.recordConversion("u1", 499), "B")

    def test_results_are_sorted_by_time(self):
        for tracker_class in ANY_ORDER_TRACKERS:
            with self.subTest(tracker=tracker_class.__name__):
                tracker = tracker_class()
                tracker.recordClick("u1", "A", 0)
                for time in (30, 10, 20):
                    tracker.recordConversion("u1", time)
                self.assertEqual(tracker.getCampaignConversions("A"),
                                 [("u1", 10), ("u1", 20), ("u1", 30)])
                self.assertEqual(tracker.getUserAttribution("u1"),
                                 [(10, "A"), (20, "A"), (30, "A")])

    def test_correction_range_edges(self):
        tracker = CorrectingAttributionTracker(10)
        tracker.recordClick("u1", "N", 108)
        for time in (99, 100, 107, 108, 110, 111):
            tracker.recordConversion("u1", time)
        tracker.recordClick("u1", "L", 100)
        self.assertEqual(tracker.getUserAttribution("u1"),
                         [(99, None), (100, "L"), (107, "L"),
                          (108, "N"), (110, "N"), (111, "N")])
        other = CorrectingAttributionTracker(10)
        for time in (110, 111):
            other.recordConversion("u1", time)
        other.recordClick("u1", "L", 100)
        self.assertEqual(other.getUserAttribution("u1"), [(110, "L"), (111, None)])

    def test_correction_does_not_touch_other_users(self):
        tracker = CorrectingAttributionTracker()
        tracker.recordConversion("u2", 10)
        tracker.recordClick("u1", "A", 5)
        self.assertEqual(tracker.getUserAttribution("u2"), [(10, None)])

    def test_corrected_result_ignores_arrival_order(self):
        rng = random.Random(29)
        for _ in range(60):
            # Distinct click times, so no tie depends on the recording order.
            events = [("click", "u1", rng.choice(CAMPAIGNS), time)
                      for time in rng.sample(range(60), 10)]
            events += [("conv", "u1", None, time) for time in rng.sample(range(60), 10)]
            results = set()
            for _ in range(4):
                rng.shuffle(events)
                tracker = CorrectingAttributionTracker(8)
                for event in events:
                    send(tracker, event)
                results.add(tuple(tracker.getUserAttribution("u1")))
            self.assertEqual(len(results), 1)


class AgainstBruteForce(unittest.TestCase):
    def compare(self, tracker_class, corrects, ordered, seed):
        rng = random.Random(seed)
        for _ in range(250):
            window = rng.choice((0, 1, 3, 8))
            events = random_events(rng, rng.randint(0, 25), rng.choice((5, 20)))
            if ordered:
                events.sort(key=lambda event: event[3])
            tracker = tracker_class(window)
            brute = BruteForce(window, corrects)
            for event in events:
                brute.add(event)
                returned = send(tracker, event)
                if event[0] == "conv":
                    self.assertEqual(returned, brute.decide(len(brute.events) - 1))
            for campaign in CAMPAIGNS:
                self.assertEqual(tracker.getCampaignConversions(campaign),
                                 brute.campaign(campaign), (window, events))
            for user in USERS:
                self.assertEqual(tracker.getUserAttribution(user),
                                 brute.user(user), (window, events))

    def test_ordered(self):
        self.compare(AttributionTracker, corrects=False, ordered=True, seed=1)

    def test_out_of_order_fixed(self):
        self.compare(OutOfOrderAttributionTracker, corrects=False, ordered=False, seed=2)

    def test_out_of_order_corrected(self):
        self.compare(CorrectingAttributionTracker, corrects=True, ordered=False, seed=3)


class Scale(unittest.TestCase):
    def test_many_clicks_by_one_user(self):
        # A scan over all earlier clicks would need about 10**9 steps here.
        count = 40_000
        for tracker_class in ALL_TRACKERS:
            with self.subTest(tracker=tracker_class.__name__):
                tracker = tracker_class()
                for time in range(count):
                    tracker.recordClick("u1", CAMPAIGNS[time % 3], time)
                    tracker.recordConversion("u1", time)
                self.assertEqual(len(tracker.getUserAttribution("u1")), count)
                self.assertEqual(tracker.getCampaignConversions("B")[:2],
                                 [("u1", 1), ("u1", 4)])


if __name__ == "__main__":
    unittest.main()
