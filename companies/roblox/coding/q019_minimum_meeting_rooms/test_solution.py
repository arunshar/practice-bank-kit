"""Tests for q019. The brute force lives here, so a blank exercise still imports."""

import random
import unittest

from solution import (
    assign_rooms,
    busiest_room,
    can_attend_all,
    first_busiest_time,
    max_concurrent_processes,
    min_meeting_rooms,
)

MAIN_MEETINGS = [(0, 30), (5, 10), (15, 20)]
MAIN_PROCESSES = [(1, 3), (2, 5), (3, 6)]


def running_at(intervals, time, closed=False):
    return sum(s <= time < e or (closed and time == e) for s, e in intervals)


def brute_peak(intervals, closed=False):
    """Check every whole time unit from the first start to the last end."""
    if not intervals:
        return 0
    times = range(min(s for s, _ in intervals), max(e for _, e in intervals) + 1)
    return max(running_at(intervals, t, closed) for t in times)


def brute_first_time(intervals):
    if not intervals:
        return None
    peak = brute_peak(intervals)
    time = min(s for s, _ in intervals)
    while running_at(intervals, time) != peak:
        time += 1
    return time


def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


def brute_attend(intervals):
    return not any(
        overlap(a, b) for i, a in enumerate(intervals) for b in intervals[:i]
    )


def brute_assign(intervals):
    rooms = [None] * len(intervals)
    for i in sorted(range(len(intervals)), key=lambda k: (intervals[k][0], k)):
        room = 0
        while any(
            rooms[j] == room and overlap(intervals[i], intervals[j])
            for j in range(len(intervals))
        ):
            room += 1
        rooms[i] = room
    return rooms


def brute_busiest(num_rooms, meetings):
    """Move a clock forward one unit at a time."""
    waiting = sorted(range(len(meetings)), key=lambda k: (meetings[k][0], k))
    free_from = [0] * num_rooms
    held = [0] * num_rooms
    clock = 0
    while waiting:
        for room in range(num_rooms):
            if waiting and meetings[waiting[0]][0] <= clock and free_from[room] <= clock:
                start, end = meetings[waiting.pop(0)]
                free_from[room] = clock + end - start
                held[room] += 1
        clock += 1
    return held.index(max(held))


def random_intervals(rng, shortest=1):
    result = []
    for _ in range(rng.randint(0, 8)):
        start = rng.randint(0, 12)
        result.append((start, start + rng.randint(shortest, 6)))
    return result


class MinMeetingRooms(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("main example", MAIN_MEETINGS, 2),
            ("no meetings", [], 0),
            ("one meeting", [(4, 9)], 1),
            ("touching meetings share a room", [(1, 5), (5, 9)], 1),
            ("one unit of overlap", [(1, 6), (5, 9)], 2),
            ("identical meetings", [(2, 4)] * 3, 3),
            ("nested meetings", [(0, 10), (1, 9), (2, 8)], 3),
            ("peak comes first, then falls", [(0, 3), (1, 3), (2, 3), (8, 9)], 3),
            ("unsorted input", [(15, 20), (5, 10), (0, 30)], 2),
            ("chain of touching meetings", [(0, 2), (1, 3), (2, 4), (3, 5)], 2),
            ("largest times", [(0, 10**9), (10**9 - 1, 10**9)], 2),
        ]
        for name, intervals, expected in cases:
            with self.subTest(name):
                self.assertEqual(min_meeting_rooms(intervals), expected)

    def test_input_is_not_changed(self):
        meetings = [[15, 20], [5, 10], [0, 30]]
        min_meeting_rooms(meetings)
        self.assertEqual(meetings, [[15, 20], [5, 10], [0, 30]])

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(1500):
            intervals = random_intervals(rng)
            self.assertEqual(
                min_meeting_rooms(intervals), brute_peak(intervals), intervals
            )

    def test_largest_size(self):
        n = 100_000
        self.assertEqual(min_meeting_rooms([(i, i + 7) for i in range(n)]), 7)
        self.assertEqual(min_meeting_rooms([(i, n) for i in range(n)]), n)


class Processes(unittest.TestCase):
    def test_main_intervals_under_both_rules(self):
        self.assertEqual(max_concurrent_processes(MAIN_PROCESSES, closed=True), 3)
        self.assertEqual(max_concurrent_processes(MAIN_PROCESSES, closed=False), 2)

    def test_edges(self):
        self.assertEqual(max_concurrent_processes([], closed=True), 0)
        self.assertEqual(max_concurrent_processes([], closed=False), 0)
        self.assertEqual(max_concurrent_processes([(4, 4)], closed=True), 1)
        self.assertEqual(max_concurrent_processes([(1, 4), (4, 4), (4, 6)], closed=True), 3)
        self.assertEqual(max_concurrent_processes([(1, 3), (4, 6)], closed=True), 1)
        with self.assertRaises(ValueError):
            max_concurrent_processes([(4, 4)], closed=False)

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(1500):
            intervals = random_intervals(rng, shortest=0)
            self.assertEqual(
                max_concurrent_processes(intervals, closed=True),
                brute_peak(intervals, closed=True),
                intervals,
            )


class CanAttendAll(unittest.TestCase):
    def test_cases(self):
        self.assertFalse(can_attend_all(MAIN_MEETINGS))
        self.assertTrue(can_attend_all([]))
        self.assertTrue(can_attend_all([(3, 4)]))
        self.assertTrue(can_attend_all([(5, 9), (1, 5)]))
        self.assertFalse(can_attend_all([(5, 9), (1, 6)]))
        self.assertFalse(can_attend_all([(2, 3), (2, 3)]))

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(1500):
            intervals = random_intervals(rng)[:4]
            self.assertIs(can_attend_all(intervals), brute_attend(intervals), intervals)


class BusiestRoom(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("waiting meetings", 2, [(0, 10), (1, 5), (2, 7), (3, 4)], 0),
            ("second room wins", 2, [(0, 10), (1, 2), (3, 4)], 1),
            ("room freed at the start is free", 2, [(0, 5), (1, 9), (5, 6)], 0),
            ("both free at once, lowest room first", 2, [(0, 4), (1, 4), (6, 7)], 0),
            ("one room", 1, [(0, 5), (1, 2), (1, 3)], 0),
            ("no meetings", 3, [], 0),
            ("far more rooms than meetings", 10**12, [(0, 5), (1, 2), (3, 4)], 1),
        ]
        for name, rooms, meetings, expected in cases:
            with self.subTest(name):
                self.assertEqual(busiest_room(rooms, meetings), expected)

    def test_equal_starts_use_input_order(self):
        self.assertEqual(busiest_room(2, [(0, 9), (0, 1), (2, 3)]), 1)
        self.assertEqual(busiest_room(2, [(0, 1), (0, 9), (2, 3)]), 0)

    def test_bad_room_counts(self):
        for rooms in (0, -1, True, 2.0, None):
            with self.subTest(rooms), self.assertRaises(ValueError):
                busiest_room(rooms, MAIN_MEETINGS)

    def test_random_against_clock(self):
        rng = random.Random(40)
        for _ in range(1500):
            meetings = random_intervals(rng)
            rooms = rng.randint(1, 4)
            self.assertEqual(
                busiest_room(rooms, meetings),
                brute_busiest(rooms, meetings),
                (rooms, meetings),
            )


class AssignRoomsAndBusiestTime(unittest.TestCase):
    def test_assign_cases(self):
        self.assertEqual(assign_rooms(MAIN_MEETINGS), [0, 1, 1])
        self.assertEqual(assign_rooms([]), [])
        self.assertEqual(assign_rooms([(5, 9), (1, 5)]), [0, 0])
        self.assertEqual(assign_rooms([(2, 3), (2, 3)]), [0, 1])

    def test_time_cases(self):
        self.assertEqual(first_busiest_time(MAIN_MEETINGS), 5)
        self.assertIsNone(first_busiest_time([]))
        self.assertEqual(first_busiest_time([(5, 9), (1, 5)]), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(1500):
            intervals = random_intervals(rng)
            rooms = assign_rooms(intervals)
            self.assertEqual(rooms, brute_assign(intervals), intervals)
            self.assertEqual(len(set(rooms)), brute_peak(intervals), intervals)
            self.assertEqual(
                first_busiest_time(intervals), brute_first_time(intervals), intervals
            )


class BadIntervals(unittest.TestCase):
    def test_every_function_rejects_them(self):
        functions = {
            "rooms": min_meeting_rooms,
            "closed": lambda x: max_concurrent_processes(x, closed=True),
            "half-open": lambda x: max_concurrent_processes(x, closed=False),
            "attend": can_attend_all,
            "busiest": lambda x: busiest_room(2, x),
            "assign": assign_rooms,
            "time": first_busiest_time,
        }
        bad = [[(5, 4)], [(1, 2, 3)], [(1,)], [7], [(1, 2.0)], [(False, 2)], [("1", "2")]]
        for name, function in functions.items():
            for intervals in bad:
                with self.subTest(name, intervals=intervals):
                    with self.assertRaises(ValueError):
                        function(intervals)
            if name != "closed":
                with self.subTest(name, intervals="zero length"):
                    with self.assertRaises(ValueError):
                        function([(4, 4)])


class Adversarial(unittest.TestCase):
    def test_negative_times(self):
        meetings = [(-9, -4), (-5, 0), (-4, 3), (0, 1)]
        self.assertEqual(min_meeting_rooms(meetings), 2)
        self.assertEqual(max_concurrent_processes(meetings, closed=True), 3)
        self.assertEqual(first_busiest_time(meetings), -5)
        self.assertEqual(assign_rooms(meetings), [0, 1, 0, 1])
        self.assertEqual(busiest_room(2, [(-9, -5), (-8, -7), (-7, -6)]), 1)

    def test_many_ends_and_starts_at_one_time(self):
        meetings = [(i, 100) for i in range(50)] + [(100, 101 + i) for i in range(60)]
        random.Random(42).shuffle(meetings)
        self.assertEqual(min_meeting_rooms(meetings), 60)
        self.assertEqual(max_concurrent_processes(meetings, closed=True), 110)
        self.assertEqual(first_busiest_time(meetings), 100)
        self.assertEqual(max(assign_rooms(meetings)), 59)

    def test_one_pass_iterators_are_accepted(self):
        self.assertEqual(min_meeting_rooms(iter(MAIN_MEETINGS)), 2)
        self.assertEqual(assign_rooms(iter(MAIN_MEETINGS)), [0, 1, 1])
        self.assertEqual(busiest_room(2, iter(MAIN_MEETINGS)), 1)

    def test_unordered_and_text_pairs_are_rejected(self):
        # Each of these unpacks into two values, but none is a pair of times.
        for entry in ({1, 5}, {1: 0, 5: 0}, b"ab", "12", "\u0661\u0662", None):
            with self.subTest(entry=entry):
                for function in (min_meeting_rooms, can_attend_all, assign_rooms):
                    with self.assertRaises(ValueError):
                        function([entry])

    def test_delays_pile_up_across_meetings(self):
        # (2, 5) waits and runs 9-12 in room 1. (3, 4) waits and runs 10-11 in room 0.
        meetings = [(0, 10), (1, 9), (2, 5), (3, 4), (11, 12)]
        self.assertEqual(busiest_room(2, meetings), 0)
        self.assertEqual(busiest_room(1, meetings), 0)
        self.assertEqual(busiest_room(3, [(0, 9), (0, 9), (0, 1), (1, 2), (2, 3)]), 2)

    def test_equal_peaks_report_the_first_one(self):
        meetings = [(8, 9), (8, 9), (0, 2), (1, 2), (4, 6), (5, 7)]
        self.assertEqual(min_meeting_rooms(meetings), 2)
        self.assertEqual(first_busiest_time(meetings), 1)


if __name__ == "__main__":
    unittest.main()
