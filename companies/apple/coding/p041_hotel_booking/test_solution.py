"""Tests for p041. They import only from the module `solution`."""
import os
import random
import sys
import tempfile
import threading
import time
import unittest
from datetime import date, datetime, timedelta

from solution import (
    NO_ROOM_FREE,
    ROOM_TAKEN,
    DateRange,
    HotelBookingSystem,
    NoWaitHotelBookingSystem,
    SimpleHotelBookingSystem,
    SqliteHotelBookingSystem,
    overlaps,
)


def july(first, last):
    return DateRange(date(2026, 7, first), date(2026, 7, last))


def day(n):
    return date(2026, 1, 1) + timedelta(days=n)


def nights(stay):
    """Every night of a stay, listed one by one as a day number."""
    return set(range(stay.check_in.toordinal(), stay.check_out.toordinal()))


class SlowDate(date):
    """A date that pauses in every comparison, so other threads get to run."""

    def _pause(self):
        time.sleep(0.0005)

    def __lt__(self, other):
        self._pause()
        return date.__lt__(self, other)

    def __le__(self, other):
        self._pause()
        return date.__le__(self, other)

    def __gt__(self, other):
        self._pause()
        return date.__gt__(self, other)

    def __ge__(self, other):
        self._pause()
        return date.__ge__(self, other)


class GatedDate(SlowDate):
    """A date that, once armed, stops in a comparison until the gate opens."""

    armed = False

    def _pause(self):
        if self.armed:
            self.entered.set()
            self.gate.wait(8)


def gated_stay(first, last):
    ends = [GatedDate(2026, 7, first), GatedDate(2026, 7, last)]
    stay = DateRange(*ends)
    entered, gate = threading.Event(), threading.Event()
    for d in ends:
        d.entered, d.gate, d.armed = entered, gate, True
    return stay, entered, gate


def run_together(jobs):
    """Start all jobs at the same moment and return their results in order."""
    results = [None] * len(jobs)
    errors = []
    barrier = threading.Barrier(len(jobs))

    def work(i):
        try:
            barrier.wait(5)
            results[i] = jobs[i]()
        except Exception as error:  # reported by the main thread below
            errors.append(error)

    threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(len(jobs))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(8)
    if errors:
        raise errors[0]
    if any(t.is_alive() for t in threads):
        raise AssertionError("a thread did not finish")
    return results


class OverlapTests(unittest.TestCase):
    def test_boundaries(self):
        base = july(10, 13)
        cases = [
            (july(10, 13), True), (july(11, 12), True), (july(9, 14), True),
            (july(9, 11), True), (july(12, 14), True),
            (july(13, 15), False), (july(8, 10), False),
            (july(1, 3), False), (july(20, 22), False),
        ]
        for other, expected in cases:
            with self.subTest(other=other):
                self.assertIs(overlaps(base, other), expected)
                self.assertIs(overlaps(other, base), expected)

    def test_bad_ranges(self):
        d = date(2026, 7, 10)
        bad = [
            (d, d), (d, date(2026, 7, 9)), (d, None), ("2026-07-10", "2026-07-12"),
            (datetime(2026, 7, 10), datetime(2026, 7, 12)), (d, datetime(2026, 7, 12)),
        ]
        for a, b in bad:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                DateRange(a, b)


class Contract:
    """The base problem. Each build runs the same tests."""

    random_steps = 2000
    race_rounds = 40
    race_nights = 25

    def make(self, rooms):
        raise NotImplementedError

    def test_example(self):
        hotel = self.make(["101", "102"])
        self.assertEqual(hotel.check_availability(july(10, 13)), ["101", "102"])
        first = hotel.book_room("Ada", "101", july(10, 13))
        self.assertTrue(first.ok)
        self.assertEqual(first.reason, "")
        self.assertEqual(first.booking.customer_name, "Ada")
        self.assertEqual(first.booking.room_id, "101")
        self.assertEqual(first.booking.stay, july(10, 13))
        clash = hotel.book_room("Ben", "101", july(12, 14))
        self.assertFalse(clash.ok)
        self.assertIsNone(clash.booking)
        self.assertEqual(clash.reason, ROOM_TAKEN)
        self.assertTrue(hotel.book_room("Ben", "101", july(13, 15)).ok)
        self.assertTrue(hotel.book_room("Cy", "101", july(8, 10)).ok)
        self.assertFalse(hotel.book_room("Dee", "101", july(1, 31)).ok)
        self.assertEqual(hotel.check_availability(july(12, 14)), ["102"])
        self.assertEqual(hotel.check_availability(july(15, 16)), ["101", "102"])
        listed = hotel.bookings_for_room("101")
        self.assertEqual([b.customer_name for b in listed], ["Cy", "Ada", "Ben"])
        self.assertEqual(listed[1], first.booking)
        self.assertEqual(hotel.bookings_for_room("102"), [])

    def test_long_earlier_stay_blocks_a_later_one(self):
        hotel = self.make(["a"])
        self.assertTrue(hotel.book_room("Ada", "a", july(1, 30)).ok)
        for stay in (july(1, 2), july(15, 16), july(29, 30), july(29, 31)):
            self.assertFalse(hotel.is_available("a", stay))
            self.assertFalse(hotel.book_room("Ben", "a", stay).ok)
        self.assertTrue(hotel.is_available("a", july(30, 31)))

    def test_gap_of_one_night_and_calendar_ends(self):
        hotel = self.make(["a"])
        for stay in (july(1, 3), july(4, 6)):
            self.assertTrue(hotel.book_room("Ada", "a", stay).ok)
        for stay in (july(2, 4), july(3, 5), july(2, 5)):
            self.assertFalse(hotel.book_room("Ben", "a", stay).ok)
        self.assertTrue(hotel.book_room("Ben", "a", july(3, 4)).ok)
        first = DateRange(date.min, date.min + timedelta(days=1))
        last = DateRange(date.max - timedelta(days=1), date.max)
        for stay in (last, first):
            self.assertTrue(hotel.book_room("Cy", "a", stay).ok)
            self.assertFalse(hotel.is_available("a", stay))
        listed = [b.stay for b in hotel.bookings_for_room("a")]
        self.assertEqual(listed, [first, july(1, 3), july(3, 4), july(4, 6), last])

    def test_look_alike_room_ids_and_unicode_blank_names(self):
        # Arabic-Indic and full-width digits look like 101, but they are other rooms.
        rooms = ["101", "\u0661\u0660\u0661", "\uff11\uff10\uff11"]
        hotel = self.make(room for room in rooms)
        self.assertEqual(hotel.check_availability(july(1, 3)), rooms)
        self.assertTrue(hotel.book_room("Ada", rooms[1], july(1, 3)).ok)
        self.assertEqual(hotel.check_availability(july(1, 3)), [rooms[0], rooms[2]])
        for name in ("\u3000", "\u00a0\t", "\n"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                hotel.book_room(name, "101", july(1, 3))
        self.assertEqual(hotel.bookings_for_room("101"), [])

    def test_same_arrival_day_and_a_stay_of_many_years(self):
        hotel = self.make(["a"])
        long_stay = DateRange(date(2030, 1, 1), date(2040, 1, 1))
        self.assertTrue(hotel.book_room("Ada", "a", long_stay).ok)
        for check_out in (date(2030, 1, 2), date(2040, 1, 1), date(2041, 1, 1)):
            self.assertFalse(hotel.book_room("Ben", "a", DateRange(date(2030, 1, 1), check_out)).ok)
        last_night = DateRange(date(2039, 12, 31), date(2040, 1, 1))
        self.assertFalse(hotel.is_available("a", last_night))
        self.assertTrue(hotel.book_room("Ben", "a", DateRange(date(2040, 1, 1), date(2040, 1, 2))).ok)
        self.assertTrue(hotel.book_room("Ben", "a", DateRange(date(2029, 12, 31), date(2030, 1, 1))).ok)

    def test_rooms_are_separate_and_order_is_kept(self):
        hotel = self.make(["z", "a", "m"])
        for room in ("z", "a", "m"):
            self.assertTrue(hotel.book_room("Ada", room, july(1, 3)).ok)
        self.assertEqual(hotel.check_availability(july(1, 2)), [])
        self.assertEqual(hotel.check_availability(july(3, 4)), ["z", "a", "m"])
        ids = {hotel.bookings_for_room(r)[0].booking_id for r in ("z", "a", "m")}
        self.assertEqual(len(ids), 3)
        self.assertTrue(all(type(i) is int and i > 0 for i in ids))

    def test_returned_list_is_a_copy(self):
        hotel = self.make(["a"])
        hotel.book_room("Ada", "a", july(1, 3))
        hotel.bookings_for_room("a").clear()
        self.assertEqual(len(hotel.bookings_for_room("a")), 1)
        self.assertFalse(hotel.is_available("a", july(1, 3)))

    def test_bad_input(self):
        for rooms in (["a", "a"], [""], [101], "101", [None]):
            with self.subTest(rooms=rooms), self.assertRaises(ValueError):
                self.make(rooms)
        self.assertEqual(self.make([]).check_availability(july(1, 2)), [])
        hotel = self.make(["a"])
        for name in ("", "   ", None, 7):
            with self.subTest(name=name), self.assertRaises(ValueError):
                hotel.book_room(name, "a", july(1, 2))
        for room in ("b", "", -1, 0, None):
            with self.subTest(room=room):
                with self.assertRaises(ValueError):
                    hotel.book_room("Ada", room, july(1, 2))
                with self.assertRaises(ValueError):
                    hotel.is_available(room, july(1, 2))
                with self.assertRaises(ValueError):
                    hotel.bookings_for_room(room)
        for stay in (None, (day(1), day(2))):
            with self.subTest(stay=stay):
                with self.assertRaises(ValueError):
                    hotel.book_room("Ada", "a", stay)
                with self.assertRaises(ValueError):
                    hotel.is_available("a", stay)
                with self.assertRaises(ValueError):
                    hotel.check_availability(stay)
        self.assertEqual(hotel.bookings_for_room("a"), [])

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        rooms = ["a", "b", "c"]
        hotel = self.make(rooms)
        taken = {r: set() for r in rooms}
        for step in range(self.random_steps):
            start = rng.randrange(300)
            stay = DateRange(day(start), day(start + rng.choice([1, 1, 2, 3, 9])))
            room = rng.choice(rooms)
            wanted = nights(stay)
            if step % 3 == 0:
                expected = [r for r in rooms if not taken[r] & wanted]
                self.assertEqual(hotel.check_availability(stay), expected)
            free = not taken[room] & wanted
            self.assertEqual(hotel.is_available(room, stay), free)
            self.assertEqual(hotel.book_room("Ada", room, stay).ok, free)
            if free:
                taken[room] |= wanted
        for r in rooms:
            listed = [b.stay for b in hotel.bookings_for_room(r)]
            self.assertEqual(listed, sorted(listed, key=lambda s: s.check_in))
            self.assertEqual(sum(len(nights(s)) for s in listed), len(taken[r]))
            self.assertEqual(set().union(*map(nights, listed)), taken[r])

    def test_race_for_one_stay_has_one_winner(self):
        hotel = self.make(["a"])
        hotel.book_room("Early", "a", july(1, 2))
        stay = DateRange(SlowDate(2026, 7, 10), SlowDate(2026, 7, 13))
        jobs = [lambda i=i: hotel.book_room(f"c{i}", "a", stay) for i in range(8)]
        results = run_together(jobs)
        self.assertEqual(sum(r.ok for r in results), 1)
        self.assertTrue(all(r.ok or r.reason == ROOM_TAKEN for r in results))
        self.assertEqual(len(hotel.bookings_for_room("a")), 2)

    def test_many_short_races(self):
        # Very frequent thread switches make a gap of a few steps visible.
        old = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, old)
        sys.setswitchinterval(1e-6)
        for _ in range(self.race_rounds):
            hotel = self.make(["a"])
            stays = [DateRange(day(n), day(n + 1)) for n in range(self.race_nights)]
            job = lambda: sum(hotel.book_room("x", "a", s).ok for s in stays)
            self.assertEqual(sum(run_together([job] * 4)), len(stays))
            self.assertEqual([b.stay for b in hotel.bookings_for_room("a")], stays)

    def test_threads_with_mixed_stays(self):
        hotel = self.make(["a", "b"])
        rng = random.Random(7)
        plans = []
        for _ in range(6):
            plan = []
            for _ in range(12):
                n = rng.randrange(40)
                stay = DateRange(
                    SlowDate.fromordinal(day(n).toordinal()),
                    SlowDate.fromordinal(day(n + rng.randint(1, 4)).toordinal()),
                )
                plan.append((rng.choice("ab"), stay))
            plans.append(plan)
        jobs = [lambda p=p: [hotel.book_room("x", r, s) for r, s in p] for p in plans]
        outcomes = run_together(jobs)
        kept = {r: hotel.bookings_for_room(r) for r in "ab"}
        all_ids = [b.booking_id for r in "ab" for b in kept[r]]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        wins = sorted(x.booking.booking_id for o in outcomes for x in o if x.ok)
        self.assertEqual(wins, sorted(all_ids))
        for r in "ab":
            total = sum(len(nights(b.stay)) for b in kept[r])
            self.assertEqual(total, len(set().union(*(nights(b.stay) for b in kept[r]))))
        # A refusal is honest only if a confirmed booking really is in the way.
        for plan, outcome in zip(plans, outcomes):
            for (room, stay), result in zip(plan, outcome):
                if not result.ok:
                    self.assertTrue(any(nights(b.stay) & nights(stay) for b in kept[room]))


class HotelTests(Contract, unittest.TestCase):
    def make(self, rooms):
        return HotelBookingSystem(rooms)

    def test_many_bookings_stay_fast(self):
        hotel = self.make(["a"])
        order = list(range(20000))
        random.Random(3).shuffle(order)
        began = time.perf_counter()
        for n in order:
            self.assertTrue(hotel.book_room("Ada", "a", DateRange(day(2 * n), day(2 * n + 1))).ok)
        for n in order:
            self.assertFalse(hotel.is_available("a", DateRange(day(2 * n), day(2 * n + 2))))
        self.assertLess(time.perf_counter() - began, 4)

    def test_slow_call_does_not_block_other_rooms(self):
        hotel = self.make(["a", "b"])
        hotel.book_room("Early", "a", july(1, 2))
        stay, entered, gate = gated_stay(10, 13)
        slow = threading.Thread(target=hotel.book_room, args=("Slow", "a", stay), daemon=True)
        slow.start()
        self.assertTrue(entered.wait(5))
        try:
            fast = run_in_time(lambda: hotel.book_room("Fast", "b", july(10, 13)))
            self.assertTrue(fast.ok)
        finally:
            gate.set()
        slow.join(5)
        self.assertEqual(len(hotel.bookings_for_room("a")), 2)

    def test_cancel_first_middle_and_last_among_touching_stays(self):
        for gone in range(3):
            hotel = self.make(["a"])
            stays = [july(1, 4), july(4, 5), july(5, 9)]
            ids = [hotel.book_room("x", "a", s).booking.booking_id for s in stays]
            self.assertTrue(hotel.cancel_booking(ids[gone]))
            self.assertEqual([hotel.is_available("a", s) for s in stays],
                             [i == gone for i in range(3)])
            wider = DateRange(stays[gone].check_in, stays[gone].check_out + timedelta(days=1))
            self.assertIs(hotel.book_room("y", "a", wider).ok, gone == 2)

    def test_book_any_room(self):
        hotel = self.make(["1", "2", "3"])
        got = [hotel.book_any_room("Ada", ["3", "1"], july(1, 4)) for _ in range(3)]
        self.assertEqual([r.booking.room_id if r.ok else r.reason for r in got],
                         ["3", "1", NO_ROOM_FREE])
        self.assertEqual(hotel.check_availability(july(1, 4)), ["2"])
        for rooms in ([], ["2", "9"], "2", ["2", "2"]):
            with self.subTest(rooms=rooms), self.assertRaises(ValueError):
                hotel.book_any_room("Ada", rooms, july(1, 4))
        self.assertEqual(hotel.bookings_for_room("2"), [])

    def test_book_any_room_race_fills_every_room_once(self):
        rooms = ["1", "2", "3", "4"]
        hotel = self.make(rooms)
        for r in rooms:
            hotel.book_room("Early", r, july(1, 2))
        stay = DateRange(SlowDate(2026, 7, 10), SlowDate(2026, 7, 13))
        results = run_together([lambda: hotel.book_any_room("x", rooms, stay)] * 7)
        self.assertEqual(sorted(r.booking.room_id for r in results if r.ok), rooms)
        self.assertEqual(sum(r.reason == NO_ROOM_FREE for r in results), 3)

    def test_cancel(self):
        hotel = self.make(["a", "b"])
        kept = hotel.book_room("Ada", "a", july(1, 4)).booking
        gone = hotel.book_room("Ben", "a", july(4, 8)).booking
        last = hotel.book_room("Cy", "a", july(8, 9)).booking
        self.assertTrue(hotel.cancel_booking(gone.booking_id))
        self.assertFalse(hotel.cancel_booking(gone.booking_id))
        # True and 1.0 equal the id 1 as dict keys, but they are not ids.
        for unknown in (0, -1, 999, True, 1.0, None, [1]):
            self.assertFalse(hotel.cancel_booking(unknown))
        self.assertEqual(hotel.bookings_for_room("a"), [kept, last])
        self.assertFalse(hotel.is_available("a", july(3, 5)))
        again = hotel.book_room("Dee", "a", july(4, 8))
        self.assertTrue(again.ok)
        self.assertNotEqual(again.booking.booking_id, gone.booking_id)

    def test_random_with_cancellation(self):
        rng = random.Random(9)
        hotel, active = self.make(["a"]), {}
        for _ in range(3000):
            if active and rng.random() < 0.4:
                key = rng.choice(sorted(active))
                self.assertTrue(hotel.cancel_booking(key))
                del active[key]
                continue
            n = rng.randrange(60)
            stay = DateRange(day(n), day(n + rng.randint(1, 6)))
            free = not any(nights(s) & nights(stay) for s in active.values())
            result = hotel.book_room("Ada", "a", stay)
            self.assertEqual(result.ok, free)
            if free:
                active[result.booking.booking_id] = stay
        self.assertEqual({b.booking_id: b.stay for b in hotel.bookings_for_room("a")}, active)

    def test_two_cancels_that_wait_for_the_same_room(self):
        # A slow booking keeps the room busy while both cancels arrive.
        for _ in range(5):
            hotel = self.make(["a"])
            keep = hotel.book_room("Keep", "a", july(1, 2)).booking
            gone = hotel.book_room("Gone", "a", july(3, 5)).booking
            stay, entered, gate = gated_stay(10, 13)
            slow = threading.Thread(
                target=hotel.book_room, args=("Slow", "a", stay), daemon=True
            )
            slow.start()
            self.assertTrue(entered.wait(5))
            opener = threading.Timer(0.05, gate.set)
            opener.start()
            wins = run_together([lambda: hotel.cancel_booking(gone.booking_id)] * 2)
            slow.join(5)
            self.assertEqual(sorted(wins), [False, True])
            names = [b.customer_name for b in hotel.bookings_for_room("a")]
            self.assertEqual(names, [keep.customer_name, "Slow"])

    def test_cancel_race_has_one_winner(self):
        hotel = self.make(["a"])
        for n in range(30):
            ref = hotel.book_room("Ada", "a", DateRange(day(n), day(n + 1))).booking.booking_id
            self.assertEqual(sum(run_together([lambda: hotel.cancel_booking(ref)] * 4)), 1)
        self.assertEqual(hotel.bookings_for_room("a"), [])


def run_in_time(job, seconds=3):
    """Run one job in a thread and fail if it does not finish in time."""
    box = []
    t = threading.Thread(target=lambda: box.append(job()), daemon=True)
    t.start()
    t.join(seconds)
    if not box:
        raise AssertionError("the call was held up by a slow caller")
    return box[0]


class SimpleTests(Contract, unittest.TestCase):
    def make(self, rooms):
        return SimpleHotelBookingSystem(rooms)


class NoWaitTests(Contract, unittest.TestCase):
    def make(self, rooms):
        return NoWaitHotelBookingSystem(rooms)

    def overtake(self, fast_stay):
        """A slow caller stops midway, and a fast caller books the same room."""
        hotel = self.make(["a"])
        hotel.book_room("Early", "a", july(1, 2))
        stay, entered, gate = gated_stay(10, 13)
        slow = []
        t = threading.Thread(
            target=lambda: slow.append(hotel.book_room("Slow", "a", stay)), daemon=True
        )
        t.start()
        self.assertTrue(entered.wait(5))
        try:
            fast = run_in_time(lambda: hotel.book_room("Fast", "a", fast_stay))
        finally:
            gate.set()
        t.join(5)
        self.assertTrue(fast.ok)
        return hotel, slow[0]

    def test_slow_caller_loses_to_an_overlapping_booking(self):
        hotel, slow = self.overtake(july(12, 14))
        self.assertEqual(slow.reason, ROOM_TAKEN)
        self.assertEqual(len(hotel.bookings_for_room("a")), 2)

    def test_slow_caller_still_wins_free_nights(self):
        hotel, slow = self.overtake(july(13, 15))
        self.assertTrue(slow.ok)
        names = [b.customer_name for b in hotel.bookings_for_room("a")]
        self.assertEqual(names, ["Early", "Slow", "Fast"])


class SqliteTests(Contract, unittest.TestCase):
    random_steps = 250
    race_rounds = 2

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.count = 0

    def make(self, rooms):
        self.count += 1
        return SqliteHotelBookingSystem(self.path(self.count), rooms)

    def path(self, n):
        return os.path.join(self.folder.name, f"hotel{n}.db")

    def test_path_must_name_a_file(self):
        for path in ("", ":memory:"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                SqliteHotelBookingSystem(path, ["a"])

    def test_two_objects_share_one_file(self):
        first = self.make(["a", "b"])
        second = SqliteHotelBookingSystem(self.path(self.count), ["a", "b"])
        self.assertTrue(first.book_room("Ada", "a", july(1, 4)).ok)
        self.assertEqual(second.check_availability(july(3, 5)), ["b"])
        self.assertEqual(second.book_room("Ben", "a", july(3, 5)).reason, ROOM_TAKEN)
        # The refused stay left nothing behind, so its free night is still free.
        self.assertTrue(second.book_room("Ben", "a", july(4, 5)).ok)
        jobs = [lambda h=h: h.book_room("x", "b", july(10, 20)) for h in [first, second] * 4]
        self.assertEqual(sum(r.ok for r in run_together(jobs)), 1)


if __name__ == "__main__":
    unittest.main()
