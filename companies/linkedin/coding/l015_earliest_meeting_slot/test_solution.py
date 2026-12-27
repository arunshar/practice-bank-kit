import random
import sys
import threading
import unittest

from solution import (
    LargeScheduler,
    MeetingCalendar,
    Scheduler,
    SlotFinder,
    ThreadSafeCalendar,
    ThreadSafeScheduler,
    earliest_start,
    earliest_start_by,
)

EXAMPLES = [
    ([(60, 120), (150, 180)], 0, 30, 0),
    ([(60, 120), (150, 180)], 70, 30, 120),
    ([(60, 120), (150, 180)], 70, 31, 180),
    ([(150, 180), (0, 100), (10, 20)], 15, 40, 100),
    ([(60, 120)], 40, 30, 120),
    ([], 25, 10, 25),
]

EDGES = [
    ([(60, 120)], 30, 30, 30),  # ends exactly when a meeting starts
    ([(60, 120)], 31, 30, 120),  # one minute too late for that gap
    ([(60, 120)], 120, 5, 120),  # starts exactly when a meeting ends
    ([(60, 120)], 119, 1, 120),  # the last busy minute
    ([(60, 120)], 60, 1, 120),  # the first busy minute
    ([(60, 120)], 500, 5, 500),  # all meetings are in the past
    ([(0, 10), (10, 20), (20, 30)], 0, 1, 30),  # touching meetings
    ([(0, 100), (10, 20), (30, 40)], 0, 10, 100),  # nested meetings
    ([(50, 50)], 45, 10, 45),  # a zero-length meeting blocks nothing
    ([(0, 50), (50, 50), (60, 70)], 0, 10, 50),
    ([(-20, -10), (-5, 5)], -15, 5, -10),  # negative times
    ([(0, 5), (0, 5), (0, 9)], 0, 3, 9),  # duplicates and equal starts
    ([(10**15, 10**15 + 1)], 0, 10**15, 0),
    ([(10**15, 10**15 + 1)], 0, 10**15 + 1, 10**15 + 1),
    ([(0, 1), (2, 3), (5, 6), (9, 10), (14, 15)], 0, 4, 10),
    ([(0, 1), (2, 3), (5, 6), (9, 10), (14, 15)], 0, 5, 15),
]


def brute(meetings, not_before, duration):
    """Mark every busy minute, then try every start in turn."""
    busy = set()
    for start, end in meetings:
        busy.update(range(start, end))
    t = not_before
    while any(minute in busy for minute in range(t, t + duration)):
        t += 1
    return t


def blocks(busy):
    """Turn a set of busy minutes into sorted joined blocks."""
    out = []
    for minute in sorted(busy):
        if out and out[-1][1] == minute:
            out[-1] = (out[-1][0], minute + 1)
        else:
            out.append((minute, minute + 1))
    return out


def random_meetings(rng, most=9):
    meetings = []
    for _ in range(rng.randint(0, most)):
        start = rng.randint(-10, 40)
        meetings.append((start, start + rng.randint(0, 8)))
    return meetings


def by_function(meetings, not_before, duration):
    return earliest_start(meetings, not_before, duration)


def by_finder(meetings, not_before, duration):
    return SlotFinder(meetings).earliest_start(not_before, duration)


def by_calendar(meetings, not_before, duration):
    return MeetingCalendar(meetings).earliest_start(not_before, duration)


def by_safe_calendar(meetings, not_before, duration):
    return ThreadSafeCalendar(meetings).earliest_start(not_before, duration)


WAYS = [by_function, by_finder, by_calendar, by_safe_calendar]


class TestEarliestStart(unittest.TestCase):
    def check_cases(self, cases):
        for way in WAYS:
            for meetings, not_before, duration, expected in cases:
                with self.subTest(way=way.__name__, m=meetings, nb=not_before, d=duration):
                    self.assertEqual(way(meetings, not_before, duration), expected)

    def test_examples(self):
        self.check_cases(EXAMPLES)

    def test_edges(self):
        self.check_cases(EDGES)

    def test_random_against_brute(self):
        rng = random.Random(15)
        for _ in range(3000):
            meetings = random_meetings(rng)
            not_before, duration = rng.randint(-15, 50), rng.randint(1, 9)
            expected = brute(meetings, not_before, duration)
            for way in WAYS:
                self.assertEqual(
                    way(meetings, not_before, duration),
                    expected,
                    (way.__name__, meetings, not_before, duration),
                )

    def test_input_is_not_changed(self):
        for way in WAYS:
            meetings = [(9, 12), (0, 5), (3, 3)]
            way(meetings, 0, 2)
            self.assertEqual(meetings, [(9, 12), (0, 5), (3, 3)])

    def test_bad_values(self):
        for way in WAYS:
            with self.subTest(way=way.__name__):
                for duration in (0, -1):
                    with self.assertRaises(ValueError):
                        way([], 0, duration)
                # The bad meeting comes late, after a slot that fits.
                with self.assertRaises(ValueError):
                    way([(50, 60), (90, 80)], 0, 10)

    def test_bad_types(self):
        for way in WAYS:
            with self.subTest(way=way.__name__):
                for args in (
                    ([], 0.5, 1),
                    ([], True, 1),
                    ([], 0, 1.0),
                    ([], 0, True),
                    ([], "0", 1),
                    ([(0, 1.5)], 0, 1),
                    ([(False, 3)], 0, 1),
                ):
                    with self.assertRaises(TypeError):
                        way(*args)

    def test_large_input(self):
        # Every gap is 1 wide, so only the end of the calendar has room.
        meetings = [(3 * i, 3 * i + 2) for i in range(100_000)]
        random.Random(1).shuffle(meetings)
        self.assertEqual(earliest_start(meetings, 0, 2), 299_999)
        self.assertEqual(earliest_start(meetings, 0, 1), 2)


class TestLatestEnd(unittest.TestCase):
    def test_boundary(self):
        meetings = [(60, 120), (150, 180)]
        self.assertEqual(earliest_start_by(meetings, 70, 30, 150), 120)
        self.assertIsNone(earliest_start_by(meetings, 70, 30, 149))
        self.assertIsNone(earliest_start_by(meetings, 70, 31, 210))
        self.assertEqual(earliest_start_by(meetings, 70, 31, 211), 180)

    def test_limit_before_not_before(self):
        self.assertIsNone(earliest_start_by([], 10, 1, 5))
        self.assertIsNone(earliest_start_by([], 10, 1, 10))

    def test_zero_is_a_real_answer(self):
        self.assertEqual(earliest_start_by([], 0, 5, 5), 0)

    def test_bad_input(self):
        with self.assertRaises(TypeError):
            earliest_start_by([], 0, 1, 9.0)
        with self.assertRaises(ValueError):
            earliest_start_by([], 0, 0, 9)

    def test_random_against_brute(self):
        rng = random.Random(16)
        for _ in range(1000):
            meetings = random_meetings(rng)
            not_before, duration = rng.randint(-15, 50), rng.randint(1, 9)
            latest_end = rng.randint(-15, 70)
            expected = None
            for t in range(not_before, latest_end - duration + 1):
                if all(e <= t or t + duration <= s or s == e for s, e in meetings):
                    expected = t
                    break
            self.assertEqual(
                earliest_start_by(meetings, not_before, duration, latest_end), expected
            )


class TestSlotFinder(unittest.TestCase):
    def test_many_questions_on_every_size(self):
        rng = random.Random(17)
        for count in range(0, 18):
            meetings, t = [], 0
            for _ in range(count):
                t += rng.randint(1, 7)
                end = t + rng.randint(1, 3)
                meetings.append((t, end))
                t = end
            finder = SlotFinder(meetings)
            for not_before in range(-2, t + 3):
                for duration in range(1, 9):
                    self.assertEqual(
                        finder.earliest_start(not_before, duration),
                        brute(meetings, not_before, duration),
                    )

    def test_many_hard_questions_are_fast(self):
        meetings = [(3 * i, 3 * i + 2) for i in range(50_000)]
        finder = SlotFinder(meetings)
        for i in range(20_000):
            self.assertEqual(finder.earliest_start(i, 2), 149_999)


class TestMeetingCalendar(unittest.TestCase):
    calendar_types = (MeetingCalendar, ThreadSafeCalendar)

    def test_book_in_turn(self):
        for kind in self.calendar_types:
            calendar = kind([(60, 120), (150, 180)])
            self.assertEqual(calendar.book(50, 30), 120)
            self.assertEqual(calendar.busy_blocks(), [(60, 180)])
            self.assertEqual(calendar.book(50, 10), 50)
            self.assertEqual(calendar.book(50, 10), 180)
            self.assertEqual(calendar.busy_blocks(), [(50, 190)])

    def test_reserve(self):
        for kind in self.calendar_types:
            calendar = kind([(10, 20)])
            self.assertIs(calendar.reserve(5, 6), False)
            self.assertIs(calendar.reserve(19, 1), False)
            self.assertEqual(calendar.busy_blocks(), [(10, 20)])
            self.assertIs(calendar.reserve(5, 5), True)
            self.assertIs(calendar.reserve(20, 1), True)
            self.assertIs(calendar.reserve(20, 1), False)
            self.assertEqual(calendar.busy_blocks(), [(5, 21)])

    def test_refusals_are_fast_on_a_crowded_calendar(self):
        # A refusal that walked to the next free slot would pass 50,000 blocks each time.
        calendar = MeetingCalendar([(3 * i, 3 * i + 2) for i in range(50_000)])
        for start in range(20_000):
            self.assertIs(calendar.reserve(start, 2), False)

    def test_add_inside_or_equal_to_a_block(self):
        for kind in self.calendar_types:
            calendar = kind([(0, 10), (20, 30)])
            for start, end in ((0, 10), (3, 4), (0, 1), (9, 10), (15, 15)):
                calendar.add(start, end)
            self.assertEqual(calendar.busy_blocks(), [(0, 10), (20, 30)])
            calendar.add(-5, 50)
            self.assertEqual(calendar.busy_blocks(), [(-5, 50)])

    def test_add_joins_blocks(self):
        for kind in self.calendar_types:
            calendar = kind()
            for start, end in ((0, 2), (4, 6), (8, 10), (20, 22), (30, 30)):
                calendar.add(start, end)
            self.assertEqual(calendar.busy_blocks(), [(0, 2), (4, 6), (8, 10), (20, 22)])
            calendar.add(2, 9)
            self.assertEqual(calendar.busy_blocks(), [(0, 10), (20, 22)])

    def test_bad_calls_change_nothing(self):
        for kind in self.calendar_types:
            calendar = kind([(0, 5)])
            with self.assertRaises(ValueError):
                calendar.add(9, 8)
            with self.assertRaises(ValueError):
                calendar.book(9, 0)
            with self.assertRaises(ValueError):
                calendar.reserve(9, -1)
            with self.assertRaises(TypeError):
                calendar.add(9, 9.5)
            self.assertEqual(calendar.busy_blocks(), [(0, 5)])

    def test_returned_blocks_are_a_copy(self):
        for kind in self.calendar_types:
            calendar = kind([(0, 5)])
            calendar.busy_blocks().clear()
            self.assertEqual(calendar.busy_blocks(), [(0, 5)])

    def test_random_calls_against_brute(self):
        rng = random.Random(18)
        for round_number in range(300):
            kind = self.calendar_types[round_number % 2]
            meetings = random_meetings(rng, most=4)
            calendar = kind(meetings)
            busy = {m for s, e in meetings for m in range(s, e)}
            for _ in range(15):
                t, duration = rng.randint(-15, 60), rng.randint(1, 6)
                minutes = [(m, m + 1) for m in busy]
                action = rng.choice(("ask", "add", "book", "reserve"))
                if action == "ask":
                    self.assertEqual(
                        calendar.earliest_start(t, duration), brute(minutes, t, duration)
                    )
                elif action == "add":
                    end = t + duration - 1  # sometimes zero length
                    calendar.add(t, end)
                    busy.update(range(t, end))
                elif action == "book":
                    expected = brute(minutes, t, duration)
                    self.assertEqual(calendar.book(t, duration), expected)
                    busy.update(range(expected, expected + duration))
                else:
                    free = busy.isdisjoint(range(t, t + duration))
                    self.assertIs(calendar.reserve(t, duration), free)
                    if free:
                        busy.update(range(t, t + duration))
                self.assertEqual(calendar.busy_blocks(), blocks(busy))


class TestSchedulers(unittest.TestCase):
    kinds = (Scheduler, ThreadSafeScheduler, LargeScheduler)

    def build(self, kind, bookings):
        scheduler = kind()
        for start, end in bookings:
            scheduler.add_booking(start, end)
        return scheduler

    def test_source_examples(self):
        # The third one has a booking that is still running at `after`.
        for kind in self.kinds:
            scheduler = self.build(kind, [(10, 20), (30, 40)])
            self.assertEqual(scheduler.find_earliest_slot(5, 5), 5)
            self.assertEqual(scheduler.find_earliest_slot(5, 15), 40)
            self.assertEqual(scheduler.find_earliest_slot(after=15, duration=5), 20)

    def test_edges(self):
        for kind in self.kinds:
            for meetings, not_before, duration, expected in EXAMPLES + EDGES:
                scheduler = self.build(kind, meetings)
                self.assertEqual(
                    scheduler.find_earliest_slot(not_before, duration),
                    expected,
                    (kind.__name__, meetings, not_before, duration),
                )

    def test_touching_overlapping_and_zero_length(self):
        for kind in self.kinds:
            scheduler = self.build(kind, [(0, 5), (10, 15), (5, 7), (3, 6), (8, 8)])
            self.assertEqual(scheduler.find_earliest_slot(0, 3), 7)
            self.assertEqual(scheduler.find_earliest_slot(0, 4), 15)
            scheduler.add_booking(7, 10)
            self.assertEqual(scheduler.find_earliest_slot(0, 1), 15)
            scheduler.add_booking(-4, 30)
            self.assertEqual(scheduler.find_earliest_slot(-5, 1), -5)
            self.assertEqual(scheduler.find_earliest_slot(-5, 2), 30)

    def test_random_calls_against_brute(self):
        rng = random.Random(19)
        for round_number in range(600):
            scheduler = self.kinds[round_number % 3]()
            busy = set()
            # A wide range keeps many separate blocks on the calendar.
            span = 40 if round_number % 2 else 600
            for _ in range(60):
                t = rng.randint(-10, span)
                if rng.random() < 0.5:
                    longest = 40 if rng.random() < 0.05 else 5
                    end = t + rng.randint(0, longest)
                    scheduler.add_booking(t, end)
                    busy.update(range(t, end))
                else:
                    duration = rng.randint(1, 12)
                    expected = t
                    while any(m in busy for m in range(expected, expected + duration)):
                        expected += 1
                    self.assertEqual(
                        scheduler.find_earliest_slot(t, duration),
                        expected,
                        (round_number, t, duration, sorted(busy)),
                    )

    def test_bad_input_changes_nothing(self):
        for kind in self.kinds:
            scheduler = self.build(kind, [(0, 5)])
            with self.assertRaises(ValueError):
                scheduler.add_booking(9, 8)
            with self.assertRaises(TypeError):
                scheduler.add_booking(9, 9.5)
            with self.assertRaises(ValueError):
                scheduler.find_earliest_slot(0, 0)
            with self.assertRaises(TypeError):
                scheduler.find_earliest_slot(0.5, 1)
            self.assertEqual(scheduler.find_earliest_slot(0, 100), 5)

    def test_large_calendar(self):
        # Every gap is 1 wide, so only the end has room for 2.
        scheduler = LargeScheduler()
        for i in range(30_000):
            scheduler.add_booking(3 * i, 3 * i + 2)
        for i in range(5_000):
            self.assertEqual(scheduler.find_earliest_slot(i, 2), 89_999)
        scheduler.add_booking(1, 89_990)
        self.assertEqual(scheduler.find_earliest_slot(0, 2), 89_999)
        self.assertEqual(scheduler.find_earliest_slot(0, 1), 89_990)


class TestThreads(unittest.TestCase):
    def setUp(self):
        # Frequent thread switches make a missing lock show up.
        self.addCleanup(sys.setswitchinterval, sys.getswitchinterval())
        sys.setswitchinterval(1e-6)

    def run_threads(self, count, work):
        results = [[] for _ in range(count)]
        barrier = threading.Barrier(count)

        def run(i):
            barrier.wait()
            work(results[i])

        threads = [threading.Thread(target=run, args=(i,)) for i in range(count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return [value for result in results for value in result]

    def test_no_double_booking(self):
        calendar = ThreadSafeCalendar([(4 * i, 4 * i + 1) for i in range(400)])

        def work(out):
            for _ in range(200):
                out.append(calendar.book(0, 3))

        starts = self.run_threads(8, work)
        # 399 inner gaps of width 3 fill first, and then the open end fills.
        expected = [4 * i + 1 for i in range(399)]
        expected += [1597 + 3 * i for i in range(1600 - 399)]
        self.assertEqual(sorted(starts), expected)

    def test_scheduler_books_each_slot_once(self):
        scheduler = ThreadSafeScheduler()

        def work(out):
            for _ in range(200):
                out.append(scheduler.book_earliest_slot(0, 2))

        starts = self.run_threads(8, work)
        self.assertEqual(sorted(starts), list(range(0, 3200, 2)))

    def test_each_slot_is_reserved_once(self):
        calendar = ThreadSafeCalendar()

        def work(out):
            for t in range(0, 1000, 2):
                if calendar.reserve(t, 1):
                    out.append(t)

        won = self.run_threads(8, work)
        self.assertEqual(sorted(won), list(range(0, 1000, 2)))


class TestBoundaryAdversarial(unittest.TestCase):
    def test_touching_chain_booked_backward(self):
        for kind in TestSchedulers.kinds:
            scheduler = kind()
            for start in range(1999, -1, -1):
                scheduler.add_booking(start, start + 1)
            self.assertEqual(scheduler.find_earliest_slot(0, 1), 2000)
            self.assertEqual(scheduler.find_earliest_slot(1999, 1), 2000)
            self.assertEqual(scheduler.find_earliest_slot(-1, 1), -1)
            self.assertEqual(scheduler.find_earliest_slot(-1, 2), 2000)

    def test_one_shot_iterables_far_from_zero(self):
        far = 10**18
        meetings = [(far, far + 5), (-far, -far + 5)]
        for way in WAYS:
            self.assertEqual(way(iter(meetings), -far, 2 * far - 5), -far + 5)
            self.assertEqual(way(iter(meetings), -far, 2 * far - 4), far + 5)


if __name__ == "__main__":
    unittest.main()
