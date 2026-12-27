"""Tests for f020. The brute force lives here, so a blank exercise still imports."""

import random
import unittest

from solution import (
    assign_rooms,
    min_buses,
    min_buses_with_empty_moves,
    min_buses_with_stations,
    min_meeting_rooms,
)

SOURCE_MEETINGS = [(0, 40), (5, 10), (15, 20)]
TWO_STATIONS = [(0, 10, "A", "B"), (20, 30, "A", "B")]


def running_at(intervals, time):
    return sum(start <= time < end for start, end in intervals)


def brute_rooms(intervals):
    """Check every whole time unit from the first start to the last end."""
    if not intervals:
        return 0
    times = range(min(s for s, _ in intervals), max(e for _, e in intervals))
    return max(running_at(intervals, time) for time in times)


def brute_fleet(trips, can_follow):
    """Try every way to share the trips among buses."""
    ordered = sorted(trips)
    best = len(ordered)

    def place(index, last_trips):
        nonlocal best
        if len(last_trips) >= best:
            return
        if index == len(ordered):
            best = len(last_trips)
            return
        trip = ordered[index]
        for bus, last in enumerate(last_trips):
            if can_follow(last, trip):
                place(index + 1, last_trips[:bus] + [trip] + last_trips[bus + 1:])
        place(index + 1, last_trips + [trip])

    place(0, [])
    return best


def fleet_by_links(trips, can_follow):
    """A second check for more trips: link trips in pairs by plain recursion."""
    follows = {}  # trip index -> index of the trip that the same bus ran before

    def link(i, seen):
        for j, trip in enumerate(trips):
            if j not in seen and can_follow(trips[i], trip):
                seen.add(j)
                if j not in follows or link(follows[j], seen):
                    follows[j] = i
                    return True
        return False

    return len(trips) - sum(link(i, set()) for i in range(len(trips)))


def brute_assign(intervals):
    rooms = [None] * len(intervals)
    for i in sorted(range(len(intervals)), key=lambda k: (intervals[k][0], k)):
        taken = {
            rooms[j]
            for j in range(len(intervals))
            if intervals[i][0] < intervals[j][1] and intervals[j][0] < intervals[i][1]
        }
        rooms[i] = next(room for room in range(len(intervals)) if room not in taken)
    return rooms


def random_intervals(rng, most=8):
    result = []
    for _ in range(rng.randint(0, most)):
        start = rng.randint(0, 12)
        result.append((start, start + rng.randint(1, 6)))
    return result


def random_station_trips(rng, names="ABC", most=7):
    return [
        (start, end, rng.choice(names), rng.choice(names))
        for start, end in random_intervals(rng, most)
    ]


class MinMeetingRooms(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("source example 1", SOURCE_MEETINGS, 2),
            ("source example 2", [(4, 9)], 1),
            ("no meetings", [], 0),
            ("touching meetings share a room", [(3, 8), (8, 12)], 1),
            ("one unit of overlap", [(3, 9), (8, 12)], 2),
            ("identical meetings", [(2, 4)] * 3, 3),
            ("nested meetings", [(0, 10), (1, 9), (2, 8)], 3),
            ("disjoint meetings", [(0, 1), (2, 3), (4, 5)], 1),
            ("peak comes first, then falls", [(0, 3), (1, 3), (2, 3), (8, 9)], 3),
            ("unsorted input", [(15, 20), (5, 10), (0, 40)], 2),
            ("chain of overlaps", [(0, 2), (1, 3), (2, 4), (3, 5)], 2),
            ("largest time", [(0, 1_000_000), (999_999, 1_000_000)], 2),
            ("negative times", [(-9, -4), (-5, 0), (-4, 3)], 2),
        ]
        for name, intervals, expected in cases:
            with self.subTest(name):
                self.assertEqual(min_meeting_rooms(intervals), expected)

    def test_input_is_not_changed(self):
        meetings = [[15, 20], [5, 10], [0, 40]]
        min_meeting_rooms(meetings)
        self.assertEqual(meetings, [[15, 20], [5, 10], [0, 40]])

    def test_one_pass_iterator(self):
        self.assertEqual(min_meeting_rooms(iter(SOURCE_MEETINGS)), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(1500):
            intervals = random_intervals(rng)
            self.assertEqual(
                min_meeting_rooms(intervals), brute_rooms(intervals), intervals
            )

    def test_far_above_the_source_size(self):
        n = 50_000
        self.assertEqual(min_meeting_rooms([(i, i + 7) for i in range(n)]), 7)
        self.assertEqual(min_meeting_rooms([(i, n) for i in range(n)]), n)


class MinBuses(unittest.TestCase):
    def test_equal_times_under_both_rules(self):
        trips = [(0, 10), (10, 20)]
        self.assertEqual(min_buses(trips, turnaround=0), 1)
        self.assertEqual(min_buses(trips, turnaround=1), 2)

    def test_cases(self):
        cases = [
            ("no trips", [], 5, 0),
            ("one trip", [(3, 4)], 0, 1),
            ("wait fits exactly", [(0, 10), (15, 20)], 5, 1),
            ("wait is one too long", [(0, 10), (15, 20)], 6, 2),
            ("nested", [(0, 10), (1, 9), (2, 8)], 0, 3),
            ("disjoint", [(4, 5), (0, 1), (2, 3)], 0, 1),
            ("peak comes first", [(0, 3), (1, 3), (2, 3), (8, 9), (10, 11)], 0, 3),
            ("many arrivals before one departure", [(0, 2), (0, 3), (5, 6), (5, 6)], 1, 2),
        ]
        for name, trips, turnaround, expected in cases:
            with self.subTest(name):
                self.assertEqual(min_buses(trips, turnaround=turnaround), expected)

    def test_random_against_every_split(self):
        rng = random.Random(21)
        for _ in range(500):
            trips = random_intervals(rng, 7)
            wait = rng.randint(0, 3)
            expected = brute_fleet(trips, lambda a, b: a[1] + wait <= b[0])
            self.assertEqual(min_buses(trips, turnaround=wait), expected, (trips, wait))

    def test_long_wait_blocks_every_reuse(self):
        trips = [(i, i + 1) for i in range(200)]
        self.assertEqual(min_buses(trips, turnaround=10**9), 200)
        self.assertEqual(min_buses(trips, turnaround=3), 4)

    def test_zero_wait_matches_the_room_count(self):
        rng = random.Random(22)
        for _ in range(300):
            trips = [(s, s + rng.randint(1, 90)) for s in rng.sample(range(500), 60)]
            self.assertEqual(min_buses(trips, turnaround=0), min_meeting_rooms(trips))


class MinBusesWithStations(unittest.TestCase):
    def test_free_bus_at_the_wrong_station(self):
        self.assertEqual(min_buses([t[:2] for t in TWO_STATIONS], turnaround=0), 1)
        self.assertEqual(min_buses_with_stations(TWO_STATIONS, turnaround=0), 2)

    def test_cases(self):
        there_and_back = [(0, 10, "A", "B"), (10, 20, "B", "A"), (20, 30, "A", "B")]
        cases = [
            ("no trips", [], 0, 0),
            ("one trip", [(0, 1, "A", "B")], 0, 1),
            ("there and back", there_and_back, 0, 1),
            ("there and back with a wait", there_and_back, 1, 3),
            ("same station both ends", [(0, 5, "A", "A"), (5, 9, "A", "A")], 0, 1),
            ("names are case sensitive", [(0, 5, "A", "b"), (5, 9, "B", "A")], 0, 2),
            ("arrival after the departure is no help",
             [(0, 6, "A", "B"), (5, 9, "B", "A")], 0, 2),
            ("two buses gather at one station",
             [(0, 3, "A", "C"), (0, 4, "B", "C"), (4, 6, "C", "A"), (4, 7, "C", "B")], 0, 2),
            ("unsorted input", there_and_back[::-1], 0, 1),
        ]
        for name, trips, turnaround, expected in cases:
            with self.subTest(name):
                self.assertEqual(
                    min_buses_with_stations(trips, turnaround=turnaround), expected
                )

    def test_random_against_every_split(self):
        rng = random.Random(23)
        for _ in range(500):
            trips = random_station_trips(rng)
            wait = rng.randint(0, 2)
            expected = brute_fleet(
                trips, lambda a, b: a[3] == b[2] and a[1] + wait <= b[0]
            )
            self.assertEqual(
                min_buses_with_stations(trips, turnaround=wait), expected, (trips, wait)
            )

    def test_large_shuttle(self):
        trips = [(i, i + 1, "AB"[i % 2], "BA"[i % 2]) for i in range(20_000)]
        self.assertEqual(min_buses_with_stations(trips, turnaround=0), 1)


class MinBusesWithEmptyMoves(unittest.TestCase):
    def test_move_fits_or_not(self):
        cases = [
            ({("B", "A"): 10}, 0, 1),
            ({("B", "A"): 11}, 0, 2),
            ({("B", "A"): 9}, 1, 1),
            ({("B", "A"): 10}, 1, 2),
            ({("A", "B"): 1}, 0, 2),  # only the other direction is allowed
            ({}, 0, 2),
        ]
        for travel, wait, expected in cases:
            with self.subTest(travel=travel, wait=wait):
                self.assertEqual(
                    min_buses_with_empty_moves(TWO_STATIONS, travel, turnaround=wait),
                    expected,
                )

    def test_no_trips(self):
        self.assertEqual(min_buses_with_empty_moves([], {}, turnaround=0), 0)

    def test_first_free_bus_is_the_wrong_choice(self):
        trips = [
            (0, 9, "P", "A"), (0, 10, "Q", "B"), (20, 30, "C", "P"), (21, 30, "D", "Q"),
        ]
        travel = {("A", "C"): 5, ("B", "C"): 5, ("A", "D"): 5}
        self.assertEqual(min_buses_with_empty_moves(trips, travel, turnaround=0), 2)

    def test_only_one_empty_move_between_trips(self):
        trips = [(0, 1, "X", "A"), (50, 51, "C", "X")]
        travel = {("A", "B"): 1, ("B", "C"): 1}
        self.assertEqual(min_buses_with_empty_moves(trips, travel, turnaround=0), 2)

    def test_random_against_every_split(self):
        rng = random.Random(24)
        for _ in range(700):
            trips = random_station_trips(rng, "ABCD")
            wait = rng.randint(0, 2)
            travel = {
                (a, b): rng.randint(0, 6)
                for a in "ABCD" for b in "ABCD" if a != b and rng.random() < 0.6
            }

            def can_follow(first, second):
                if first[3] == second[2]:
                    move = 0
                elif (first[3], second[2]) in travel:
                    move = travel[first[3], second[2]]
                else:
                    return False
                return first[1] + wait + move <= second[0]

            answer = min_buses_with_empty_moves(trips, travel, turnaround=wait)
            self.assertEqual(answer, brute_fleet(trips, can_follow), (trips, travel, wait))
            self.assertLessEqual(answer, min_buses_with_stations(trips, turnaround=wait))
            self.assertGreaterEqual(
                answer, min_buses([t[:2] for t in trips], turnaround=wait)
            )

    def test_random_with_more_trips(self):
        rng = random.Random(27)
        names = "ABCDEF"
        for _ in range(300):
            trips = [
                (start, start + rng.randint(1, 5), rng.choice(names), rng.choice(names))
                for start in (rng.randint(0, 25) for _ in range(20))
            ]
            travel = {
                (a, b): rng.randint(0, 9)
                for a in names for b in names if a != b and rng.random() < 0.4
            }

            def can_follow(first, second):
                here, there = first[3], second[2]
                move = 0 if here == there else travel.get((here, there), 10**6)
                return first[1] + move <= second[0]

            self.assertEqual(
                min_buses_with_empty_moves(trips, travel, turnaround=0),
                fleet_by_links(trips, can_follow),
                (trips, travel),
            )

    def test_agrees_with_the_simpler_versions(self):
        rng = random.Random(25)
        free = {(a, b): 0 for a in "ABC" for b in "ABC"}
        for _ in range(60):
            trips = random_station_trips(rng, most=30)
            self.assertEqual(
                min_buses_with_empty_moves(trips, {}, turnaround=1),
                min_buses_with_stations(trips, turnaround=1),
            )
            self.assertEqual(
                min_buses_with_empty_moves(trips, free, turnaround=1),
                min_buses([t[:2] for t in trips], turnaround=1),
            )

    def test_long_chain(self):
        trips = [(i, i + 1, "A", "A") for i in range(600)]
        self.assertEqual(min_buses_with_empty_moves(trips, {}, turnaround=0), 1)

    def test_one_late_trip_moves_every_earlier_choice(self):
        # Early trip i can be followed only by Ri and R(i+1), and it takes Ri first.
        # The last early trip can use only R0, so all n choices must shift by one.
        n = 1100
        early = [(i, n + 1, "X", f"L{i}") for i in range(n + 1)]
        late = [(2 * n + j, 9 * n, f"R{j}", "X") for j in range(n + 1)]
        travel = {(f"L{i}", f"R{j}"): 0 for i in range(n) for j in (i, i + 1)}
        travel[f"L{n}", "R0"] = 0
        self.assertEqual(
            min_buses_with_empty_moves(early + late, travel, turnaround=0), n + 1
        )

    def test_bad_travel_times(self):
        bad = [
            {("A", "B"): -1}, {("A", "B"): 1.0}, {("A", "B"): True}, {("A", "B"): None},
            {("A", "A"): 1}, {("A",): 1}, {"AB": 1}, {("", "B"): 1}, {("A", 2): 1},
        ]
        for travel in bad:
            with self.subTest(travel=travel), self.assertRaises(ValueError):
                min_buses_with_empty_moves(TWO_STATIONS, travel, turnaround=0)


class AssignRooms(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(assign_rooms(SOURCE_MEETINGS), [0, 1, 1])
        self.assertEqual(assign_rooms([]), [])
        self.assertEqual(assign_rooms([(8, 12), (3, 8)]), [0, 0])
        self.assertEqual(assign_rooms([(2, 3), (2, 3)]), [0, 1])
        self.assertEqual(assign_rooms([(0, 4), (1, 3), (4, 5)]), [0, 1, 0])

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(1000):
            intervals = random_intervals(rng)
            rooms = assign_rooms(intervals)
            self.assertEqual(rooms, brute_assign(intervals), intervals)
            self.assertEqual(len(set(rooms)), brute_rooms(intervals), intervals)


class BadInput(unittest.TestCase):
    def test_bad_pairs(self):
        functions = {
            "rooms": min_meeting_rooms,
            "assign": assign_rooms,
            "buses": lambda x: min_buses(x, turnaround=0),
        }
        bad = [(5, 4), (4, 4), (1, 2, 3), (1,), 7, (1, 2.0), (False, 2), ("1", "2")]
        for name, function in functions.items():
            for entry in bad:
                with self.subTest(name, entry=entry), self.assertRaises(ValueError):
                    function([(0, 1), entry])

    def test_bad_station_trips(self):
        functions = {
            "stations": lambda x: min_buses_with_stations(x, turnaround=0),
            "empty moves": lambda x: min_buses_with_empty_moves(x, {}, turnaround=0),
        }
        bad = [
            (5, 4, "A", "B"), (4, 4, "A", "B"), (1, 2), (1, 2, "A"), 7,
            (1, 2.0, "A", "B"), (True, 2, "A", "B"), (1, 2, "", "B"),
            (1, 2, "A", ""), (1, 2, 3, "B"), (1, 2, "A", None),
        ]
        for name, function in functions.items():
            for entry in bad:
                with self.subTest(name, entry=entry), self.assertRaises(ValueError):
                    function([entry])

    def test_bad_turnaround(self):
        for wait in (-1, 0.0, True, None, "1"):
            with self.subTest(wait=wait):
                with self.assertRaises(ValueError):
                    min_buses([(0, 1)], turnaround=wait)
                with self.assertRaises(ValueError):
                    min_buses_with_stations(TWO_STATIONS, turnaround=wait)
                with self.assertRaises(ValueError):
                    min_buses_with_empty_moves(TWO_STATIONS, {}, turnaround=wait)


if __name__ == "__main__":
    unittest.main()
