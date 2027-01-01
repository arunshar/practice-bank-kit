import random
import unittest

from solution import (
    LEG_TIME,
    TripPlanner,
    finish_time,
    finish_time_with_legs,
)

A = [0, 99, 300, 500]
B = [101, 220, 440, 900]


def brute(a_times, b_times, missions, out_leg=100, back_leg=100, start=0):
    """Look through the whole timetable again for every single departure."""
    now = start
    for _ in range(missions):
        for times, leg in ((a_times, out_leg), (b_times, back_leg)):
            later = [t for t in times if t >= now]
            if not later:
                return None
            now = min(later) + leg
    return now


def best_choice(a_times, b_times, missions, now=0):
    """The earliest finish when the traveler may also skip departures."""
    if missions == 0:
        return now
    finishes = [
        best_choice(a_times, b_times, missions - 1, b + 100)
        for a in a_times if a >= now
        for b in b_times if b >= a + 100
    ]
    return min((f for f in finishes if f is not None), default=None)


class Examples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(finish_time(A, B, 2), 540)
        self.assertEqual(TripPlanner(A, B).finish(0, 2), 540)

    def test_own_examples(self):
        self.assertEqual(finish_time(A, B, 1), 201)
        self.assertIsNone(finish_time(A, B, 3))
        self.assertEqual(finish_time([0, 200], [100, 300], 2), 400)
        self.assertIsNone(finish_time([50], [149], 1))

    def test_follow_up_examples(self):
        self.assertEqual(finish_time_with_legs(A, B, 2, 50, 20), 460)
        self.assertEqual(finish_time_with_legs(A, B, 1, 100, 100, start=100), 540)
        planner = TripPlanner(A, B)
        self.assertEqual(planner.finish(100, 1), 540)
        self.assertIsNone(planner.finish(301, 2))


class Edges(unittest.TestCase):
    def test_leaving_at_the_moment_of_arrival(self):
        self.assertEqual(finish_time([0], [100], 1), 200)
        self.assertIsNone(finish_time([0], [99], 1))
        self.assertEqual(finish_time([0, 200], [100, 300], 2), 400)
        self.assertIsNone(finish_time([0, 199], [100, 300], 2))
        self.assertIsNone(TripPlanner([0, 199], [100, 300]).finish(0, 2))

    def test_empty_timetables(self):
        self.assertIsNone(finish_time([], [100], 1))
        self.assertIsNone(finish_time([0], [], 1))
        self.assertIsNone(TripPlanner([], []).finish(0, 1))
        self.assertIsNone(TripPlanner([0, 5], []).finish(0, 1))

    def test_many_departures_from_a_wait_for_the_same_bus_back(self):
        a, b = [0, 10, 20, 700], [500]
        planner = TripPlanner(a, b)
        for start in (0, 5, 20):
            self.assertEqual(planner.finish(start, 1), 600)
            self.assertIsNone(planner.finish(start, 2))
        self.assertEqual(finish_time(a, b, 1), 600)
        self.assertIsNone(finish_time(a, b, 2))
        # The departure at 700 reaches B after its last departure.
        self.assertIsNone(planner.finish(21, 1))

    def test_every_mission_count_on_a_long_irregular_timetable(self):
        rng = random.Random(1240)
        a = sorted(rng.randint(0, 20_000) for _ in range(150))
        b = sorted(rng.randint(0, 20_000) for _ in range(150))
        planner = TripPlanner(a, b)
        for missions in range(1, 152):
            want = brute(a, b, missions)
            self.assertEqual(finish_time(a, b, missions), want)
            self.assertEqual(planner.finish(0, missions), want)

    def test_equal_departure_times(self):
        self.assertEqual(finish_time([0, 0, 200], [100, 100, 300], 2), 400)
        self.assertIsNone(finish_time([0, 0], [100, 100], 2))

    def test_last_entries_are_used(self):
        a = [200 * k for k in range(1000)]
        b = [200 * k + 100 for k in range(1000)]
        self.assertEqual(finish_time(a, b, 1000), 200 * 1000)
        self.assertIsNone(finish_time(a, b, 1001))
        planner = TripPlanner(a, b)
        self.assertEqual(planner.finish(0, 1000), 200 * 1000)
        self.assertIsNone(planner.finish(1, 1000))
        self.assertEqual(planner.finish(1, 999), 200 * 1000)
        self.assertEqual(planner.finish(a[-1], 1), 200 * 1000)
        self.assertIsNone(planner.finish(a[-1] + 1, 1))

    def test_huge_mission_count_ends_early(self):
        self.assertIsNone(finish_time(A, B, 10**18))
        self.assertIsNone(TripPlanner(A, B).finish(0, 10**18))

    def test_planner_keeps_its_own_timetables(self):
        a, b = list(A), list(B)
        planner = TripPlanner(a, b)
        a.clear()
        b.clear()
        self.assertEqual(planner.finish(0, 2), 540)

    def test_default_leg_time(self):
        self.assertEqual(LEG_TIME, 100)
        self.assertEqual(finish_time_with_legs(A, B, 2, 100, 100), 540)

    def test_bad_input(self):
        bad = [
            ([5, 3], B, 1), (A, [5, 3], 1), ([-1, 3], B, 1), (A, [1.0], 1),
            ([True], B, 1), (A, ["1"], 1), (A, B, 0), (A, B, -1), (A, B, True),
            (A, B, 1.0),
        ]
        for a, b, missions in bad:
            with self.subTest(a=a, b=b, missions=missions):
                with self.assertRaises(ValueError):
                    finish_time(a, b, missions)
                with self.assertRaises(ValueError):
                    finish_time_with_legs(a, b, missions, 100, 100)
                with self.assertRaises(ValueError):
                    TripPlanner(a, b).finish(0, missions)
        for out_leg, back_leg, start in ((0, 1, 0), (1, 0, 0), (1, 1, -1)):
            with self.assertRaises(ValueError):
                finish_time_with_legs(A, B, 1, out_leg, back_leg, start)
        with self.assertRaises(ValueError):
            TripPlanner(A, B).finish(-1, 1)


class Randomized(unittest.TestCase):
    def test_against_a_full_search_of_the_timetables(self):
        rng = random.Random(124)
        stuck = 0
        for _ in range(1500):
            step = rng.choice([1, 20, 50])
            a = sorted(step * rng.randint(0, 40) for _ in range(rng.randint(0, 9)))
            b = sorted(step * rng.randint(0, 40) for _ in range(rng.randint(0, 9)))
            missions = rng.randint(1, 5)
            out_leg, back_leg = rng.choice([1, 20, 100]), rng.choice([1, 20, 100])
            start = step * rng.randint(0, 10)
            want = brute(a, b, missions)
            stuck += want is None
            with self.subTest(a=a, b=b, missions=missions, start=start):
                self.assertEqual(finish_time(a, b, missions), want)
                self.assertEqual(
                    finish_time_with_legs(a, b, missions, out_leg, back_leg, start),
                    brute(a, b, missions, out_leg, back_leg, start))
                self.assertEqual(
                    TripPlanner(a, b).finish(start, missions),
                    brute(a, b, missions, start=start))
        self.assertGreater(stuck, 200)
        self.assertLess(stuck, 1400)

    def test_skipping_a_departure_never_helps(self):
        rng = random.Random(125)
        for _ in range(300):
            a = sorted(50 * rng.randint(0, 14) for _ in range(rng.randint(1, 5)))
            b = sorted(50 * rng.randint(0, 18) for _ in range(rng.randint(1, 5)))
            missions = rng.randint(1, 3)
            self.assertEqual(
                finish_time(a, b, missions), best_choice(a, b, missions), (a, b))


if __name__ == "__main__":
    unittest.main()
