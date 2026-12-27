"""Tests for s062. The brute force lives here, so a blank exercise still imports."""

import random
import unittest

from solution import (
    assign_rooms,
    busiest_room,
    can_attend_all,
    first_busiest_time,
    min_meeting_rooms,
    min_rooms_inclusive_ends,
    min_rooms_with_gap,
)

PUBLIC_EXAMPLE = [(0, 30), (5, 10), (15, 20)]
CHAIN = [(1, 3), (2, 5), (3, 6)]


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


def brute_rooms_with_gap(intervals, gap):
    """Try 0, 1, 2, ... rooms, and every way to place the meetings in them."""
    ordered = sorted(intervals)

    def fits(index, last_ends):
        if index == len(ordered):
            return True
        start, end = ordered[index]
        return any(
            (last is None or start - last >= gap)
            and fits(index + 1, last_ends[:room] + (end,) + last_ends[room + 1:])
            for room, last in enumerate(last_ends)
            if last not in last_ends[:room]  # rooms with equal ends are alike
        )

    rooms = 0
    while not fits(0, (None,) * rooms):
        rooms += 1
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
            ("public example", PUBLIC_EXAMPLE, 2),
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


class InclusiveEnds(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("chain", CHAIN, 3),
            ("touching", [(1, 5), (5, 9)], 2),
            ("one apart", [(1, 3), (4, 6)], 1),
            ("no meetings", [], 0),
            ("single moment", [(4, 4)], 1),
            ("single moment on a shared time", [(1, 4), (4, 4), (4, 6)], 3),
        ]
        for name, intervals, expected in cases:
            with self.subTest(name):
                self.assertEqual(min_rooms_inclusive_ends(intervals), expected)
        self.assertEqual(min_meeting_rooms(CHAIN), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(1500):
            intervals = random_intervals(rng, shortest=0)
            self.assertEqual(
                min_rooms_inclusive_ends(intervals),
                brute_peak(intervals, closed=True),
                intervals,
            )


class Gap(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("gap of zero is the base problem", [(1, 5), (5, 9)], 0, 1),
            ("touching meetings with a gap", [(1, 5), (5, 9)], 1, 2),
            ("gap fits exactly", PUBLIC_EXAMPLE, 5, 2),
            ("gap is one too long", PUBLIC_EXAMPLE, 6, 3),
            ("no meetings", [], 4, 0),
            ("one meeting", [(0, 1)], 10**9, 1),
        ]
        for name, intervals, gap, expected in cases:
            with self.subTest(name):
                self.assertEqual(min_rooms_with_gap(intervals, gap), expected)

    def test_bad_gap(self):
        for gap in (-1, True, 1.0, None):
            with self.subTest(gap), self.assertRaises(ValueError):
                min_rooms_with_gap([(1, 2)], gap)

    def test_random_against_brute_force(self):
        rng = random.Random(43)
        for _ in range(1500):
            intervals, gap = random_intervals(rng), rng.randint(0, 4)
            self.assertEqual(
                min_rooms_with_gap(intervals, gap),
                brute_rooms_with_gap(intervals, gap),
                (intervals, gap),
            )


class CanAttendAll(unittest.TestCase):
    def test_cases(self):
        self.assertFalse(can_attend_all(PUBLIC_EXAMPLE))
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
                busiest_room(rooms, PUBLIC_EXAMPLE)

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
        self.assertEqual(assign_rooms(PUBLIC_EXAMPLE), [0, 1, 1])
        self.assertEqual(assign_rooms([]), [])
        self.assertEqual(assign_rooms([(5, 9), (1, 5)]), [0, 0])
        self.assertEqual(assign_rooms([(2, 3), (2, 3)]), [0, 1])

    def test_time_cases(self):
        self.assertEqual(first_busiest_time(PUBLIC_EXAMPLE), 5)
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
            "inclusive": min_rooms_inclusive_ends,
            "gap": lambda x: min_rooms_with_gap(x, 1),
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
            if name != "inclusive":
                with self.subTest(name, intervals="zero length"):
                    with self.assertRaises(ValueError):
                        function([(4, 4)])


class Adversarial(unittest.TestCase):
    def test_negative_times(self):
        meetings = [(-9, -4), (-5, 0), (-4, 3), (0, 1)]
        self.assertEqual(min_meeting_rooms(meetings), 2)
        self.assertEqual(min_rooms_inclusive_ends(meetings), 3)
        self.assertEqual(first_busiest_time(meetings), -5)
        self.assertEqual(assign_rooms(meetings), [0, 1, 0, 1])
        self.assertEqual(busiest_room(2, [(-9, -5), (-8, -7), (-7, -6)]), 1)

    def test_many_ends_and_starts_at_one_time(self):
        meetings = [(i, 100) for i in range(50)] + [(100, 101 + i) for i in range(60)]
        random.Random(42).shuffle(meetings)
        self.assertEqual(min_meeting_rooms(meetings), 60)
        self.assertEqual(min_rooms_inclusive_ends(meetings), 110)
        self.assertEqual(first_busiest_time(meetings), 100)
        self.assertEqual(max(assign_rooms(meetings)), 59)

    def test_one_pass_iterators_are_accepted(self):
        self.assertEqual(min_meeting_rooms(iter(PUBLIC_EXAMPLE)), 2)
        self.assertEqual(assign_rooms(iter(PUBLIC_EXAMPLE)), [0, 1, 1])
        self.assertEqual(busiest_room(2, iter(PUBLIC_EXAMPLE)), 1)

    def test_running_time_backward_keeps_the_count(self):
        rng = random.Random(44)
        for _ in range(500):
            meetings = random_intervals(rng)
            mirrored = [(-end, -start) for start, end in meetings]
            gap = rng.randint(0, 4)
            self.assertEqual(min_meeting_rooms(meetings), min_meeting_rooms(mirrored))
            self.assertEqual(
                min_rooms_with_gap(meetings, gap), min_rooms_with_gap(mirrored, gap)
            )

    def test_long_waits_keep_each_length(self):
        day = 10**9
        # Room 0 runs to day, then to 2 * day. Room 1 runs to day + 1, then takes
        # the two short meetings that wait behind it.
        meetings = [(0, day), (1, day + 1), (2, day + 2), (3, 4), (4, 5)]
        self.assertEqual(busiest_room(2, meetings), 1)
        self.assertEqual(busiest_room(1, meetings), 0)


if __name__ == "__main__":
    unittest.main()
