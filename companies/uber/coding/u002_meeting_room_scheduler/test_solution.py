"""Tests for u002. The brute force lives here, so a blank exercise still imports."""

import random
import threading
import unittest

from solution import (
    MAX_TIME,
    NO_ROOM,
    MeetingScheduler,
    StreamingRooms,
    assign_rooms,
    assignment_from_text,
    busy_profile,
    can_attend_all,
    merge_meetings,
    min_meeting_rooms,
    rooms_from_text,
)

SOURCE_MEETINGS = [(0, 30), (5, 10), (15, 20)]


def running_at(intervals, time):
    return sum(s <= time < e for s, e in intervals)


def brute_peak(intervals):
    """Check every whole time unit from the first start to the last end."""
    if not intervals:
        return 0
    times = range(min(s for s, _ in intervals), max(e for _, e in intervals))
    return max(running_at(intervals, t) for t in times)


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


def brute_profile(intervals, count=running_at):
    """Group whole time units that have the same count."""
    result = []
    for t in range(0, 30):
        now = count(intervals, t)
        if now and result and result[-1][1] == t and result[-1][2] == now:
            result[-1] = (result[-1][0], t + 1, now)
        elif now:
            result.append((t, t + 1, now))
    return result


def random_intervals(rng):
    result = []
    for _ in range(rng.randint(0, 8)):
        start = rng.randint(0, 12)
        result.append((start, start + rng.randint(1, 6)))
    return result


class PlainScheduler:
    """A slow model: one flat list of bookings, checked in full each time."""

    def __init__(self, rooms):
        self.rooms = rooms
        self.bookings = []

    def book(self, start, end):
        for room in self.rooms:
            if not any(r == room and overlap((start, end), (s, e))
                       for r, s, e in self.bookings):
                self.bookings.append((room, start, end))
                return room
        return "No available room"

    def cancel(self, room, start):
        kept = [b for b in self.bookings if (b[0], b[1]) != (room, start)]
        removed = len(kept) < len(self.bookings)
        self.bookings = kept
        return removed

    def last(self, n):
        return self.bookings[::-1][:n]


class Scheduler(unittest.TestCase):
    def test_example_from_the_question(self):
        scheduler = MeetingScheduler(["RoomOne", "RoomTwo"])
        self.assertEqual(scheduler.book_meeting(0, 8), "RoomOne")
        self.assertEqual(scheduler.book_meeting(8, 10), "RoomOne")
        self.assertEqual(scheduler.book_meeting(7, 9), "RoomTwo")
        self.assertEqual(scheduler.book_meeting(8, 9), "No available room")
        self.assertIs(scheduler.cancel_meeting("RoomOne", 8), True)
        self.assertEqual(scheduler.book_meeting(8, 9), "RoomOne")
        self.assertEqual(
            scheduler.last_n_scheduled(2), [("RoomOne", 8, 9), ("RoomTwo", 7, 9)]
        )

    def test_sentinel(self):
        self.assertEqual(NO_ROOM, "No available room")
        self.assertEqual(MeetingScheduler([]).book_meeting(1, 2), NO_ROOM)

    def test_every_kind_of_overlap(self):
        cases = [
            ("same", 10, 20, False),
            ("inside", 12, 15, False),
            ("around", 5, 25, False),
            ("over the start", 5, 11, False),
            ("over the end", 19, 25, False),
            ("same start, shorter", 10, 11, False),
            ("same start, longer", 10, 30, False),
            ("same end", 19, 20, False),
            ("touches the start", 5, 10, True),
            ("touches the end", 20, 25, True),
            ("far before", 1, 2, True),
            ("far after", 40, 41, True),
        ]
        for name, start, end, fits in cases:
            with self.subTest(name):
                scheduler = MeetingScheduler(["A"])
                scheduler.book_meeting(10, 20)
                expected = "A" if fits else NO_ROOM
                self.assertEqual(scheduler.book_meeting(start, end), expected)

    def test_exact_gap_between_two_bookings(self):
        scheduler = MeetingScheduler(["A"])
        scheduler.book_meeting(0, 5)
        scheduler.book_meeting(9, 12)
        self.assertEqual(scheduler.book_meeting(4, 9), NO_ROOM)
        self.assertEqual(scheduler.book_meeting(5, 10), NO_ROOM)
        self.assertEqual(scheduler.book_meeting(5, 9), "A")

    def test_declared_order_is_not_sorted_order(self):
        scheduler = MeetingScheduler(["Z", "A", "M"])
        self.assertEqual([scheduler.book_meeting(0, 1) for _ in range(4)],
                         ["Z", "A", "M", NO_ROOM])

    def test_failed_booking_leaves_no_trace(self):
        scheduler = MeetingScheduler(["A"])
        scheduler.book_meeting(0, 5)
        scheduler.book_meeting(4, 9)
        self.assertEqual(scheduler.last_n_scheduled(9), [("A", 0, 5)])
        self.assertEqual(scheduler.book_meeting(5, 9), "A")

    def test_cancel(self):
        scheduler = MeetingScheduler(["A", "B"])
        scheduler.book_meeting(3, 7)
        self.assertIs(scheduler.cancel_meeting("A", 4), False)
        self.assertIs(scheduler.cancel_meeting("A", 7), False)
        self.assertIs(scheduler.cancel_meeting("B", 3), False)
        self.assertIs(scheduler.cancel_meeting("A", 3), True)
        self.assertIs(scheduler.cancel_meeting("A", 3), False)
        self.assertEqual(scheduler.last_n_scheduled(5), [])

    def test_cancel_in_the_middle_opens_exactly_that_gap(self):
        scheduler = MeetingScheduler(["A"])
        for start in (0, 10, 20):
            scheduler.book_meeting(start, start + 10)
        self.assertIs(scheduler.cancel_meeting("A", 10), True)
        self.assertEqual(scheduler.book_meeting(9, 20), NO_ROOM)
        self.assertEqual(scheduler.book_meeting(10, 21), NO_ROOM)
        self.assertEqual(scheduler.book_meeting(10, 20), "A")

    def test_cancel_touches_only_the_named_room(self):
        scheduler = MeetingScheduler(["A", "B"])
        scheduler.book_meeting(-5, 0)
        scheduler.book_meeting(-5, 3)
        self.assertIs(scheduler.cancel_meeting("B", -5), True)
        self.assertEqual(scheduler.last_n_scheduled(5), [("A", -5, 0)])
        self.assertEqual(scheduler.book_meeting(-1, 0), "B")
        self.assertEqual(scheduler.book_meeting(0, 1), "A")

    def test_last_n(self):
        scheduler = MeetingScheduler(["A", "B"])
        for start in (6, 2, 4):
            scheduler.book_meeting(start, start + 2)
        self.assertEqual(scheduler.last_n_scheduled(0), [])
        self.assertEqual(scheduler.last_n_scheduled(2), [("A", 4, 6), ("A", 2, 4)])
        self.assertEqual(len(scheduler.last_n_scheduled(10**30)), 3)
        scheduler.cancel_meeting("A", 6)
        scheduler.book_meeting(6, 8)  # a new booking, so it is now the newest
        self.assertEqual(scheduler.last_n_scheduled(1), [("A", 6, 8)])

    def test_two_rooms_can_refuse_although_two_would_be_enough(self):
        requests = [(0, 2), (1, 3), (4, 6), (5, 7), (2, 5)]
        scheduler = MeetingScheduler(["A", "B"])
        answers = [scheduler.book_meeting(s, e) for s, e in requests]
        self.assertEqual(answers, ["A", "B", "A", "B", NO_ROOM])
        self.assertEqual(min_meeting_rooms(requests), 2)

    def test_bad_arguments(self):
        for rooms in (["A", "A"], [NO_ROOM], [1], [None], [["A"]]):
            with self.subTest(rooms=rooms), self.assertRaises(ValueError):
                MeetingScheduler(rooms)
        scheduler = MeetingScheduler(["A"])
        for start, end in ((5, 5), (6, 5), (1.0, 2), (True, 2), ("1", "2"), (None, 1)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                scheduler.book_meeting(start, end)
        for room, start in (("B", 1), (None, 1), (["A"], 1), ("A", "1"), ("A", True)):
            with self.subTest(room=room, start=start), self.assertRaises(ValueError):
                scheduler.cancel_meeting(room, start)
        for n in (-1, 1.0, True, None):
            with self.subTest(n=n), self.assertRaises(ValueError):
                scheduler.last_n_scheduled(n)
        self.assertEqual(scheduler.last_n_scheduled(5), [])

    def test_random_against_plain_model(self):
        rng = random.Random(2)
        for _ in range(300):
            rooms = ["C", "A", "B"][: rng.randint(0, 3)]
            fast, slow = MeetingScheduler(rooms), PlainScheduler(rooms)
            for _ in range(40):
                start = rng.randint(-3, 20)
                if rooms and rng.random() < 0.35:
                    room = rng.choice(rooms)
                    self.assertIs(fast.cancel_meeting(room, start),
                                  slow.cancel(room, start))
                else:
                    end = start + rng.randint(1, 6)
                    self.assertEqual(fast.book_meeting(start, end),
                                     slow.book(start, end))
                n = rng.randint(0, 6)
                self.assertEqual(fast.last_n_scheduled(n), slow.last(n))

    def test_many_threads_never_share_a_room(self):
        rooms = [str(i) for i in range(5)]
        scheduler = MeetingScheduler(rooms)
        answers = []
        gate = threading.Barrier(20)

        def client():
            gate.wait()
            for slot in range(50):
                answers.append((slot, scheduler.book_meeting(slot, slot + 1)))

        threads = [threading.Thread(target=client) for _ in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        won = sorted(answer for answer in answers if answer[1] != NO_ROOM)
        self.assertEqual(won, [(slot, room) for slot in range(50) for room in rooms])
        self.assertEqual(len(answers), 1000)


class CanAttendAll(unittest.TestCase):
    def test_cases(self):
        self.assertIs(can_attend_all(SOURCE_MEETINGS), False)  # source
        self.assertIs(can_attend_all([(5, 8), (9, 15)]), True)  # source
        self.assertIs(can_attend_all([(0, 8), (8, 10)]), True)  # source
        self.assertIs(can_attend_all([]), True)
        self.assertIs(can_attend_all([(5, 9), (1, 5)]), True)
        self.assertIs(can_attend_all([(5, 9), (1, 6)]), False)
        self.assertIs(can_attend_all([(2, 3), (2, 3)]), False)

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(1500):
            intervals = random_intervals(rng)[:4]
            self.assertIs(can_attend_all(intervals), brute_attend(intervals), intervals)


class MinMeetingRooms(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("source example", SOURCE_MEETINGS, 2),
            ("second source example", [(0, 40), (5, 10), (15, 20)], 2),
            ("source, one meeting", [(4, 9)], 1),
            ("source, touching", [(1, 5), (5, 8)], 1),
            ("no meetings", [], 0),
            ("one unit of overlap", [(1, 6), (5, 9)], 2),
            ("identical meetings", [(2, 4)] * 3, 3),
            ("nested meetings", [(0, 10), (1, 9), (2, 8)], 3),
            ("peak comes first, then falls", [(0, 3), (1, 3), (2, 3), (8, 9)], 3),
            ("chain of touching meetings", [(0, 2), (1, 3), (2, 4), (3, 5)], 2),
            ("negative times", [(-9, -4), (-5, 0), (-4, 3), (0, 1)], 2),
            ("largest times", [(0, 10**9), (10**9 - 1, 10**9)], 2),
        ]
        for name, intervals, expected in cases:
            with self.subTest(name):
                self.assertEqual(min_meeting_rooms(intervals), expected)

    def test_input_is_not_changed(self):
        meetings = [[15, 20], [5, 10], [0, 30]]
        for function in (min_meeting_rooms, assign_rooms, can_attend_all,
                         busy_profile, merge_meetings):
            function(meetings)
            self.assertEqual(meetings, [[15, 20], [5, 10], [0, 30]])

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(1500):
            intervals = random_intervals(rng)
            self.assertEqual(
                min_meeting_rooms(intervals), brute_peak(intervals), intervals
            )

    def test_largest_size(self):
        n = 200_000
        self.assertEqual(min_meeting_rooms([(i, i + 7) for i in range(n)]), 7)
        count, rooms = assign_rooms([(i, n) for i in range(n)])
        self.assertEqual((count, rooms), (n, list(range(n))))


class AssignRooms(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(assign_rooms(SOURCE_MEETINGS), (2, [0, 1, 1]))  # source
        self.assertEqual(assign_rooms([]), (0, []))
        self.assertEqual(assign_rooms([(5, 9), (1, 5)]), (1, [0, 0]))
        self.assertEqual(assign_rooms([(2, 3), (2, 3)]), (2, [0, 1]))
        # Rooms 0 and 1 are both free at 6, and the lower number wins.
        self.assertEqual(assign_rooms([(0, 5), (1, 4), (6, 7)]), (2, [0, 1, 0]))
        self.assertEqual(assign_rooms(iter(SOURCE_MEETINGS)), (2, [0, 1, 1]))

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(1500):
            intervals = random_intervals(rng)
            count, rooms = assign_rooms(intervals)
            self.assertEqual(rooms, brute_assign(intervals), intervals)
            self.assertEqual(count, brute_peak(intervals), intervals)
            self.assertEqual(sorted(set(rooms)), list(range(count)), intervals)


class TextFormats(unittest.TestCase):
    def test_valid_text(self):
        source = "3\n0 30\n5 10\n15 20\n"
        self.assertEqual(rooms_from_text(source), "2")
        self.assertEqual(assignment_from_text(source), "2\n0 1 1")
        self.assertEqual(rooms_from_text("0\n"), "0")
        self.assertEqual(assignment_from_text("0\n"), "0\n")
        self.assertEqual(rooms_from_text("2\n1 5\n5 8"), "1")

    def test_bad_text(self):
        bad = ["", "  \n", "2\n1 5", "1\n1 5\n6 7", "1\n1", "1\n5 5", "1\n7 5",
               "1\n-1 5", "-1", "1\n1 x", "1\n1 5.0", "1\n1 1_0", "1\n1 \u0665",
               "1\n1 \u00b2", "1\n1 \uff15"]
        for function in (rooms_from_text, assignment_from_text):
            for text in bad:
                with self.subTest(repr(text)), self.assertRaises(ValueError):
                    function(text)


class ProfileAndMerge(unittest.TestCase):
    def test_profile_cases(self):
        self.assertEqual(
            busy_profile(SOURCE_MEETINGS),
            [(0, 5, 1), (5, 10, 2), (10, 15, 1), (15, 20, 2), (20, 30, 1)],
        )
        self.assertEqual(busy_profile([]), [])
        self.assertEqual(busy_profile([(1, 5), (5, 8)]), [(1, 8, 1)])
        self.assertEqual(busy_profile([(1, 2), (4, 6)]), [(1, 2, 1), (4, 6, 1)])

    def test_merge_cases(self):
        self.assertEqual(merge_meetings([]), [])
        self.assertEqual(merge_meetings(SOURCE_MEETINGS), [(0, 30)])
        self.assertEqual(merge_meetings([(6, 9), (1, 4), (3, 5)]), [(1, 5), (6, 9)])
        self.assertEqual(merge_meetings([(5, 8), (1, 5)]), [(1, 8)])

    def test_random_against_brute_force(self):
        rng = random.Random(43)
        for _ in range(1500):
            intervals = random_intervals(rng)
            self.assertEqual(busy_profile(intervals), brute_profile(intervals), intervals)
            covered = brute_profile(
                intervals, lambda items, t: int(running_at(items, t) > 0)
            )
            self.assertEqual(
                merge_meetings(intervals), [(s, e) for s, e, _ in covered], intervals
            )


class Streaming(unittest.TestCase):
    def test_cases(self):
        stream = StreamingRooms()
        answers = [stream.add(s, e) for s, e in [(15, 20), (5, 10), (10, 15), (0, 30)]]
        self.assertEqual(answers, [1, 1, 1, 2])

    def test_the_same_meeting_many_times(self):
        stream = StreamingRooms()
        self.assertEqual([stream.add(3, 8) for _ in range(5)], [1, 2, 3, 4, 5])
        self.assertEqual(stream.add(8, 9), 5)
        self.assertEqual(stream.add(7, 9), 6)

    def test_limits(self):
        self.assertEqual(MAX_TIME, 10**9)
        stream = StreamingRooms()
        self.assertEqual(stream.add(0, MAX_TIME), 1)
        self.assertEqual(stream.add(MAX_TIME - 1, MAX_TIME), 2)
        self.assertEqual(stream.add(0, 1), 2)
        for start, end in ((-1, 3), (5, MAX_TIME + 1), (4, 4), (5, 4), (1.0, 2)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                stream.add(start, end)
        self.assertEqual(stream.add(1, 2), 2)  # the bad calls added nothing

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(500):
            stream, seen = StreamingRooms(), []
            for meeting in random_intervals(rng):
                seen.append(meeting)
                self.assertEqual(stream.add(*meeting), brute_peak(seen), seen)

    def test_wide_times_against_the_offline_count(self):
        rng = random.Random(45)
        stream, seen = StreamingRooms(), []
        for step in range(3000):
            start = rng.randrange(MAX_TIME)
            meeting = (start, rng.randint(start + 1, MAX_TIME))
            seen.append(meeting)
            answer = stream.add(*meeting)
            if step % 300 == 299:
                self.assertEqual(answer, min_meeting_rooms(seen))


class BadIntervals(unittest.TestCase):
    def test_every_list_function_rejects_them(self):
        bad = [[(5, 4)], [(4, 4)], [(1, 2, 3)], [(1,)], [7], [(1, 2.0)],
               [(False, 2)], [("1", "2")]]
        for function in (min_meeting_rooms, can_attend_all, assign_rooms,
                         busy_profile, merge_meetings):
            for intervals in bad:
                with self.subTest(function.__name__, intervals=intervals):
                    with self.assertRaises(ValueError):
                        function(intervals)


if __name__ == "__main__":
    unittest.main()
