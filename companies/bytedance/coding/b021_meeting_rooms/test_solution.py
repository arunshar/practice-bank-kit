"""Tests for b021. Every expected value is a literal or comes from a brute force here."""

import copy
import random
import unittest
from itertools import combinations, product

from solution import (
    assign_rooms,
    busiest_room,
    can_attend_all,
    max_meetings_for_one_person,
    min_meeting_rooms,
    min_meeting_rooms_small_times,
    min_meeting_rooms_two_lists,
)

ROOM_COUNTERS = (
    min_meeting_rooms,
    min_meeting_rooms_two_lists,
    min_meeting_rooms_small_times,
)
LIST_FUNCTIONS = ROOM_COUNTERS + (
    can_attend_all,
    assign_rooms,
    max_meetings_for_one_person,
)

# (meetings, part one, part two)
EXAMPLES = [
    ([[0, 30], [5, 10], [15, 20]], False, 2),  # from the source
    ([[7, 10], [2, 4]], True, 1),  # from the source
    ([], True, 0),
    ([[4, 6], [1, 4]], True, 1),
    ([[2, 5], [2, 5]], False, 2),
    ([[0, 4], [1, 3], [3, 5], [4, 6]], False, 2),
]


def overlap(first, second):
    return max(first[0], second[0]) < min(first[1], second[1])


def brute_attend(meetings):
    return not any(overlap(a, b) for a, b in combinations(meetings, 2))


def brute_rooms(meetings):
    """Try every assignment to k rooms, for k = 0, 1, 2 and so on."""
    pairs = [
        (i, j)
        for i, j in combinations(range(len(meetings)), 2)
        if overlap(meetings[i], meetings[j])
    ]
    for rooms in range(len(meetings) + 1):
        for plan in product(range(rooms), repeat=len(meetings)):
            if all(plan[i] != plan[j] for i, j in pairs):
                return rooms
    raise AssertionError("one room per meeting is enough")


def brute_most_attended(meetings):
    for size in range(len(meetings), 0, -1):
        if any(brute_attend(group) for group in combinations(meetings, size)):
            return size
    return 0


def brute_busiest(room_count, meetings):
    """Move a clock one unit at a time and keep an explicit waiting line."""
    arrivals = sorted(meetings, key=lambda meeting: meeting[0])
    busy_until = [0] * room_count
    held = [0] * room_count
    waiting = []
    clock = 0
    while arrivals or waiting:
        while arrivals and arrivals[0][0] == clock:
            start, end = arrivals.pop(0)
            waiting.append(end - start)
        for room in range(room_count):
            if waiting and busy_until[room] <= clock:
                busy_until[room] = clock + waiting.pop(0)
                held[room] += 1
        clock += 1
    return min(range(room_count), key=lambda room: (-held[room], room))


def random_meetings(rng, count, latest):
    meetings = []
    for _ in range(count):
        start = rng.randrange(latest)
        meetings.append([start, rng.randint(start + 1, latest)])
    return meetings


class PartOneAndTwoTests(unittest.TestCase):
    def test_examples_attend_all(self):
        for meetings, attend, _ in EXAMPLES:
            with self.subTest(meetings=meetings):
                self.assertIs(can_attend_all(meetings), attend)

    def test_examples_fewest_rooms(self):
        for count_rooms in ROOM_COUNTERS:
            for meetings, _, rooms in EXAMPLES:
                with self.subTest(function=count_rooms.__name__, meetings=meetings):
                    self.assertEqual(count_rooms(meetings), rooms)

    def test_single_meeting(self):
        self.assertIs(can_attend_all([[0, 1]]), True)
        for count_rooms in ROOM_COUNTERS:
            self.assertEqual(count_rooms([[0, 1]]), 1)

    def test_one_unit_of_overlap(self):
        self.assertIs(can_attend_all([[1, 5], [4, 6]]), False)
        for count_rooms in ROOM_COUNTERS:
            self.assertEqual(count_rooms([[1, 5], [4, 6]]), 2)

    def test_long_chain_of_touching_meetings(self):
        chain = [[i, i + 1] for i in range(10_000)]
        random.Random(1).shuffle(chain)
        self.assertIs(can_attend_all(chain), True)
        for count_rooms in ROOM_COUNTERS:
            self.assertEqual(count_rooms(chain), 1)

    def test_all_meetings_share_one_moment(self):
        nested = [[i, 20_000 - i] for i in range(10_000)]
        self.assertIs(can_attend_all(nested), False)
        for count_rooms in ROOM_COUNTERS:
            self.assertEqual(count_rooms(nested), 10_000)

    def test_largest_practice_time(self):
        meetings = [[0, 1_000_000], [999_999, 1_000_000]]
        for count_rooms in ROOM_COUNTERS:
            self.assertEqual(count_rooms(meetings), 2)

    def test_huge_times_need_no_table(self):
        base = 10**15
        touching = [[base, base + 5], [0, base]]
        crossing = [[base - 1, base + 5], [0, base]]
        self.assertIs(can_attend_all(touching), True)
        self.assertIs(can_attend_all(crossing), False)
        for count_rooms in (min_meeting_rooms, min_meeting_rooms_two_lists):
            self.assertEqual(count_rooms(touching), 1)
            self.assertEqual(count_rooms(crossing), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(1500):
            meetings = random_meetings(rng, rng.randint(0, 5), rng.randint(1, 12))
            self.assertIs(can_attend_all(meetings), brute_attend(meetings), meetings)
            expected = brute_rooms(meetings)
            for count_rooms in ROOM_COUNTERS:
                self.assertEqual(
                    count_rooms(meetings), expected, (count_rooms.__name__, meetings)
                )


class BusiestRoomTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            (2, [[0, 6], [1, 3], [2, 5], [4, 7]], 0),
            (3, [[0, 9], [1, 2], [2, 4], [3, 5], [5, 6]], 1),
            (2, [[0, 10], [1, 4], [2, 9], [5, 6], [12, 13]], 0),
        ]
        for room_count, meetings, expected in cases:
            with self.subTest(room_count=room_count, meetings=meetings):
                self.assertEqual(busiest_room(room_count, meetings), expected)

    def test_no_meetings(self):
        self.assertEqual(busiest_room(4, []), 0)

    def test_one_room_takes_everything(self):
        self.assertEqual(busiest_room(1, [[0, 5], [1, 5], [2, 5]]), 0)

    def test_room_is_free_at_the_exact_end(self):
        # Room 0 frees at 2 and takes the second meeting at once.
        self.assertEqual(busiest_room(2, [[0, 2], [2, 4], [3, 5], [6, 7]]), 0)
        # Room 1 frees at 3, takes [3, 4], and then takes [4, 5].
        self.assertEqual(busiest_room(2, [[0, 9], [1, 3], [3, 4], [4, 5]]), 1)

    def test_equal_starts_use_input_order(self):
        # The long meeting comes first, so room 0 is busy and room 1 is reused.
        self.assertEqual(busiest_room(2, [[0, 9], [0, 1], [1, 2]]), 1)
        # The short meeting comes first, so room 0 is reused.
        self.assertEqual(busiest_room(2, [[0, 1], [0, 9], [1, 2]]), 0)

    def test_very_large_room_count(self):
        self.assertEqual(busiest_room(10**12, [[0, 9], [1, 2], [2, 3]]), 1)

    def test_last_usable_room_can_win(self):
        # Room 2 holds [2, 3], [3, 4] and [4, 5] while rooms 0 and 1 stay busy.
        meetings = [[0, 9], [1, 9], [2, 3], [3, 4], [4, 5]]
        self.assertEqual(busiest_room(3, meetings), 2)

    def test_delays_pile_up_in_one_room(self):
        # Room 0 stays busy, so room 1 takes 9,999 meetings that wait longer and longer.
        meetings = [[0, 1_000_000]] + [[i, i + 3] for i in range(1, 10_000)]
        random.Random(3).shuffle(meetings)
        self.assertEqual(busiest_room(2, meetings), 1)

    def test_delayed_meeting_blocks_a_later_one(self):
        # [1, 6] waits and runs in room 0 from 5 to 10, so room 1 takes the last two.
        # Code that keeps the original end of 6 would give both of them to room 0.
        meetings = [[8, 9], [6, 8], [1, 6], [0, 5], [0, 6]]
        self.assertEqual(busiest_room(2, meetings), 1)

    def test_bad_room_count(self):
        for room_count in (0, -1):
            for meetings in ([], [[0, 1]]):
                with self.subTest(room_count=room_count, meetings=meetings):
                    with self.assertRaises(ValueError):
                        busiest_room(room_count, meetings)

    def test_random_against_clock_simulation(self):
        rng = random.Random(22)
        for _ in range(3000):
            latest = rng.randint(1, 15)
            meetings = random_meetings(rng, rng.randint(0, 9), latest)
            room_count = rng.randint(1, 5)
            self.assertEqual(
                busiest_room(room_count, meetings),
                brute_busiest(room_count, meetings),
                (room_count, meetings),
            )


class ExtensionTests(unittest.TestCase):
    def test_assign_rooms_literals(self):
        self.assertEqual(assign_rooms([]), [])
        self.assertEqual(assign_rooms([[0, 30], [5, 10], [15, 20]]), [0, 1, 1])
        self.assertEqual(assign_rooms([[4, 6], [1, 4]]), [0, 0])
        # Both rooms are free at 5, so the lowest number wins.
        self.assertEqual(assign_rooms([[0, 4], [1, 3], [5, 6]]), [0, 1, 0])
        # Equal starts use input order.
        self.assertEqual(assign_rooms([[2, 5], [2, 3], [3, 4]]), [0, 1, 1])

    def test_assign_rooms_random(self):
        rng = random.Random(23)
        for _ in range(1000):
            meetings = random_meetings(rng, rng.randint(0, 5), rng.randint(1, 12))
            plan = assign_rooms(meetings)
            self.assertEqual(len(plan), len(meetings))
            for i, j in combinations(range(len(meetings)), 2):
                if overlap(meetings[i], meetings[j]):
                    self.assertNotEqual(plan[i], plan[j], meetings)
            self.assertEqual(sorted(set(plan)), list(range(brute_rooms(meetings))))

    def test_most_meetings_literals(self):
        self.assertEqual(max_meetings_for_one_person([]), 0)
        self.assertEqual(
            max_meetings_for_one_person([[0, 30], [5, 10], [15, 20]]), 2
        )
        self.assertEqual(max_meetings_for_one_person([[1, 4], [4, 6]]), 2)
        self.assertEqual(max_meetings_for_one_person([[2, 5], [2, 5]]), 1)

    def test_most_meetings_random(self):
        rng = random.Random(24)
        for _ in range(1000):
            meetings = random_meetings(rng, rng.randint(0, 7), rng.randint(1, 14))
            self.assertEqual(
                max_meetings_for_one_person(meetings),
                brute_most_attended(meetings),
                meetings,
            )


class InputRuleTests(unittest.TestCase):
    def test_bad_meetings_raise(self):
        bad_meetings = [[3, 3], [0, 0], [5, 2], [-1, 2], [-3, -1], [1], [1, 2, 3], []]
        functions = LIST_FUNCTIONS + (lambda meetings: busiest_room(2, meetings),)
        for function in functions:
            for bad in bad_meetings:
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        function([[0, 1], bad])

    def test_input_is_not_changed(self):
        meetings = [[7, 10], [2, 4], [3, 9], [0, 1]]
        before = copy.deepcopy(meetings)
        for function in LIST_FUNCTIONS:
            function(meetings)
            self.assertEqual(meetings, before)
        busiest_room(2, meetings)
        self.assertEqual(meetings, before)

    def test_tuples_are_accepted(self):
        meetings = ((0, 30), (5, 10), (15, 20))
        self.assertIs(can_attend_all(meetings), False)
        self.assertEqual(min_meeting_rooms(meetings), 2)
        self.assertEqual(busiest_room(2, meetings), 1)


if __name__ == "__main__":
    unittest.main()
