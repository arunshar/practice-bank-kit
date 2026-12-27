"""Tests for m055. The reference model below scans everything and counts time unit by unit."""
import random
import unittest

from solution import DAY_SECONDS, HotelSystem


class SlowHotel:
    """Reference model: one flat list of bookings and one loop step per time unit."""

    def __init__(self, day, weekend):
        self.day, self.weekend = day, weekend
        self.rates = (0, 0)
        self.items = []

    def _clash(self, room, start, end, skip=None):
        taken = {t for b in self.items if b["live"] and b["room"] == room and b is not skip
                 for t in range(b["start"], b["end"])}
        return any(t in taken for t in range(start, end))

    def _unit_price(self, item, t):
        night_start = t - (t - item["start"]) % self.day
        return item["rates"][(night_start // self.day) % 7 in self.weekend]

    def _find(self, booking_id):
        for item in self.items:
            if item["id"] == booking_id and item["live"]:
                return item
        return None

    def book_room(self, t, room, guest, nights):
        end = t + nights * self.day
        if self._clash(room, t, end):
            return None
        item = {"id": f"booking{len(self.items) + 1}", "room": room, "guest": guest,
                "start": t, "end": end, "nights": nights, "rates": self.rates, "live": True}
        self.items.append(item)
        price = sum(self._unit_price(item, u) for u in range(t, end))
        return item["id"], price // self.day

    def cancel_booking(self, booking_id):
        item = self._find(booking_id)
        if item is None:
            return False
        item["live"] = False
        return True

    def get_room_status(self, t, room):
        for b in self.items:
            if b["live"] and b["room"] == room and t in range(b["start"], b["end"]):
                return b["guest"]
        return None

    def top_guests(self, n):
        totals = {}
        for b in self.items:
            totals[b["guest"]] = totals.get(b["guest"], 0) + b["nights"]
        ranked = sorted(totals, key=lambda g: (-totals[g], g))
        return [f"{g}({totals[g]})" for g in ranked[:n]]

    def set_rate(self, weekday, weekend):
        self.rates = (weekday, weekend)

    def get_revenue(self, start, end):
        return sum(self._unit_price(b, t) for b in self.items if b["live"]
                   for t in range(start, end) if b["start"] <= t < b["end"]) // self.day

    def move_booking(self, booking_id, room):
        item = self._find(booking_id)
        if item is None or self._clash(room, item["start"], item["end"], skip=item):
            return False
        item["room"] = room
        return True

    def merge_room_history(self, room1, room2):
        if room1 == room2:
            return False
        moved = [b for b in self.items if b["live"] and b["room"] == room2]
        if any(self._clash(room1, b["start"], b["end"]) for b in moved):
            return False
        for b in moved:
            b["room"] = room1
        return True


class HotelTestCase(unittest.TestCase):
    def run_calls(self, hotel, calls):
        for step, (method, args, expected) in enumerate(calls, 1):
            with self.subTest(step=step, call=method, args=args):
                self.assertEqual(getattr(hotel, method)(*args), expected)


class TestExamples(HotelTestCase):
    def test_example_1_booking_and_ranking(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "101", "ana", 3), ("booking1", 0)),
            ("book_room", (29, "101", "bo", 1), None),
            ("book_room", (30, "101", "bo", 2), ("booking2", 0)),
            ("get_room_status", (29, "101"), "ana"),
            ("get_room_status", (30, "101"), "bo"),
            ("get_room_status", (50, "101"), None),
            ("cancel_booking", ("booking1",), True),
            ("cancel_booking", ("booking1",), False),
            ("get_room_status", (0, "101"), None),
            ("book_room", (5, "101", "bo", 1), ("booking3", 0)),
            ("top_guests", (5,), ["ana(3)", "bo(3)"]),
            ("top_guests", (1,), ["ana(3)"]),
        ])

    def test_example_2_revenue(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("set_rate", (100, 150), None),
            ("book_room", (40, "101", "ana", 3), ("booking1", 400)),
            ("book_room", (45, "102", "bo", 2), ("booking2", 250)),
            ("get_revenue", (40, 70), 650),
            ("get_revenue", (45, 55), 225),
            ("set_rate", (200, 300), None),
            ("get_revenue", (40, 70), 650),
            ("get_revenue", (60, 63), 90),
            ("cancel_booking", ("booking2",), True),
            ("get_revenue", (40, 70), 400),
        ])

    def test_example_3_move_and_merge(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "101", "ana", 2), ("booking1", 0)),
            ("book_room", (20, "102", "bo", 2), ("booking2", 0)),
            ("book_room", (10, "103", "cy", 2), ("booking3", 0)),
            ("move_booking", ("booking2", "101"), True),
            ("get_room_status", (20, "101"), "bo"),
            ("get_room_status", (20, "102"), None),
            ("move_booking", ("booking3", "101"), False),
            ("move_booking", ("booking1", "104"), True),
            ("merge_room_history", ("101", "103"), False),
            ("cancel_booking", ("booking2",), True),
            ("merge_room_history", ("101", "103"), True),
            ("get_room_status", (15, "101"), "cy"),
            ("book_room", (15, "103", "di", 1), ("booking4", 0)),
        ])


class TestEdges(HotelTestCase):
    def test_new_system_is_empty(self):
        self.run_calls(HotelSystem(), [
            ("get_room_status", (0, "101"), None),
            ("top_guests", (3,), []),
            ("get_revenue", (0, 10**9), 0),
            ("cancel_booking", ("booking1",), False),
            ("move_booking", ("booking1", "101"), False),
            ("merge_room_history", ("101", "102"), True),
        ])

    def test_default_day_is_in_seconds(self):
        self.assertEqual(DAY_SECONDS, 86_400)
        self.run_calls(HotelSystem(), [
            ("set_rate", (100, 200), None),
            ("book_room", (4 * 86_400, "1", "ana", 4), ("booking1", 600)),
            ("get_room_status", (8 * 86_400 - 1, "1"), "ana"),
            ("get_room_status", (8 * 86_400, "1"), None),
            ("get_revenue", (4 * 86_400, 4 * 86_400 + 43_200), 50),
        ])

    def test_overlap_shapes(self):
        hotel = HotelSystem(day_length=10)
        hotel.book_room(100, "1", "ana", 3)  # covers 100 to 129
        for start, nights, free in [
            (90, 1, True), (91, 1, False), (90, 2, False), (80, 9, False), (100, 3, False),
            (100, 1, False), (110, 1, False), (120, 1, False), (129, 1, False), (130, 1, True),
        ]:
            with self.subTest(start=start, nights=nights):
                result = hotel.book_room(start, "1", "bo", nights)
                self.assertEqual(result is not None, free)
                if result is not None:
                    self.assertTrue(hotel.cancel_booking(result[0]))

    def test_refused_booking_uses_no_number_and_no_nights(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "1", "ana", 1), ("booking1", 0)),
            ("book_room", (0, "1", "bo", 9), None),
            ("top_guests", (5,), ["ana(1)"]),
            ("book_room", (0, "2", "cy", 1), ("booking2", 0)),
        ])

    def test_ranking_order(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "1", "g2", 2), ("booking1", 0)),
            ("book_room", (0, "2", "g10", 2), ("booking2", 0)),
            ("book_room", (0, "3", "a", 1), ("booking3", 0)),
            ("book_room", (0, "4", "z", 10), ("booking4", 0)),
            ("cancel_booking", ("booking4",), True),
            ("top_guests", (0,), []),
            ("top_guests", (3,), ["z(10)", "g10(2)", "g2(2)"]),
            ("top_guests", (99,), ["z(10)", "g10(2)", "g2(2)", "a(1)"]),
        ])

    def test_night_uses_the_day_in_which_it_starts(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("set_rate", (10, 100), None),
            ("book_room", (49, "1", "ana", 1), ("booking1", 10)),
            ("book_room", (69, "2", "bo", 1), ("booking2", 100)),
            ("get_revenue", (70, 79), 90),
            ("get_revenue", (50, 59), 9),
        ])

    def test_other_weekend_days(self):
        self.run_calls(HotelSystem(day_length=10, weekend_days=(0, 2, 2)), [
            ("set_rate", (1, 100), None),
            ("book_room", (0, "1", "ana", 7), ("booking1", 205)),
            ("book_room", (70, "1", "ana", 14), ("booking2", 410)),
        ])

    def test_revenue_rounds_down_only_once(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("set_rate", (5, 5), None),
            ("book_room", (0, "1", "ana", 1), ("booking1", 5)),
            ("book_room", (0, "2", "bo", 1), ("booking2", 5)),
            ("get_revenue", (0, 1), 1),
            ("get_revenue", (0, 3), 3),
            ("cancel_booking", ("booking2",), True),
            ("get_revenue", (0, 1), 0),
            ("get_revenue", (0, 3), 1),
        ])

    def test_revenue_window_edges(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("set_rate", (10, 10), None),
            ("book_room", (20, "1", "ana", 2), ("booking1", 20)),
            ("get_revenue", (25, 25), 0),
            ("get_revenue", (0, 20), 0),
            ("get_revenue", (0, 21), 1),
            ("get_revenue", (39, 100), 1),
            ("get_revenue", (40, 100), 0),
        ])

    def test_move_keeps_price_nights_and_other_state(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("set_rate", (10, 10), None),
            ("book_room", (0, "1", "ana", 2), ("booking1", 20)),
            ("set_rate", (99, 99), None),
            ("move_booking", ("booking1", "1"), True),
            ("move_booking", ("booking1", "2"), True),
            ("get_revenue", (0, 20), 20),
            ("top_guests", (1,), ["ana(2)"]),
            ("cancel_booking", ("booking1",), True),
            ("get_room_status", (0, "2"), None),
            ("move_booking", ("booking1", "3"), False),
            ("get_room_status", (0, "3"), None),
        ])

    def test_merge_details(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "1", "ana", 1), ("booking1", 0)),
            ("book_room", (20, "1", "ana", 1), ("booking2", 0)),
            ("book_room", (10, "2", "bo", 1), ("booking3", 0)),
            ("book_room", (30, "2", "bo", 1), ("booking4", 0)),
            ("merge_room_history", ("1", "1"), False),
            ("get_room_status", (0, "1"), "ana"),
            ("merge_room_history", ("1", "2"), True),
            ("get_room_status", (10, "1"), "bo"),
            ("get_room_status", (10, "2"), None),
            ("cancel_booking", ("booking3",), True),  # must be removed from its new room
            ("get_room_status", (10, "1"), None),
            ("get_room_status", (30, "1"), "bo"),
            ("merge_room_history", ("9", "1"), True),
            ("get_room_status", (20, "9"), "ana"),
        ])

    def test_failed_merge_changes_nothing(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "1", "ana", 1), ("booking1", 0)),
            ("book_room", (40, "1", "ana", 1), ("booking2", 0)),
            ("book_room", (10, "2", "bo", 1), ("booking3", 0)),
            ("book_room", (49, "2", "bo", 1), ("booking4", 0)),
            ("merge_room_history", ("1", "2"), False),
            ("get_room_status", (10, "1"), None),
            ("get_room_status", (10, "2"), "bo"),
            ("get_room_status", (49, "2"), "bo"),
        ])

    def test_very_long_stay(self):
        hotel = HotelSystem()
        hotel.set_rate(1, 3)
        nights = 7 * 10**9
        self.assertEqual(hotel.book_room(0, "1", "ana", nights), ("booking1", 11 * 10**9))
        self.assertEqual(hotel.get_revenue(7 * DAY_SECONDS, 14 * DAY_SECONDS), 11)

    def test_long_stays_that_are_not_whole_weeks(self):
        for first_day in range(7):
            for nights in (6, 7, 8, 13, 15, 20, 27, 100):
                with self.subTest(first_day=first_day, nights=nights):
                    hotel = HotelSystem(day_length=10)
                    hotel.set_rate(3, 11)
                    start = first_day * 10 + 4  # check-in is in the middle of a day
                    prices = [11 if (first_day + i) % 7 in (5, 6) else 3 for i in range(nights)]
                    self.assertEqual(hotel.book_room(start, "1", "ana", nights),
                                     ("booking1", sum(prices)))
                    middle = start + 10 * (nights // 2)
                    self.assertEqual(hotel.get_revenue(0, middle), sum(prices[:nights // 2]))
                    self.assertEqual(hotel.get_revenue(middle, 10**6), sum(prices[nights // 2:]))

    def test_merge_into_a_gap_that_fits_exactly(self):
        for start, fits in ((10, True), (9, False), (11, False)):
            with self.subTest(start=start):
                hotel = HotelSystem(day_length=10)
                hotel.book_room(0, "1", "ana", 1)
                hotel.book_room(30, "1", "ana", 1)
                hotel.book_room(start, "2", "bo", 2)
                self.assertIs(hotel.merge_room_history("1", "2"), fits)
                self.assertEqual(hotel.get_room_status(15, "1"), "bo" if fits else None)

    def test_emptied_rooms_can_be_used_again(self):
        self.run_calls(HotelSystem(day_length=10), [
            ("book_room", (0, "1", "ana", 1), ("booking1", 0)),
            ("move_booking", ("booking1", "2"), True),
            ("merge_room_history", ("3", "1"), True),  # both rooms are empty
            ("merge_room_history", ("2", "1"), True),
            ("get_room_status", (5, "2"), "ana"),
            ("cancel_booking", ("booking1",), True),
            ("merge_room_history", ("1", "2"), True),
            ("cancel_booking", ("booking1",), False),
            ("get_revenue", (0, 100), 0),
            ("book_room", (0, "2", "bo", 1), ("booking2", 0)),
        ])

    def test_many_stays_in_one_room(self):
        hotel = HotelSystem(day_length=10)
        hotel.set_rate(1, 1)
        order = list(range(5000))
        random.Random(5).shuffle(order)
        for k in order:
            self.assertIsNotNone(hotel.book_room(20 * k, "1", "ana", 1))
        self.assertIsNone(hotel.book_room(50_001, "1", "bo", 1))
        self.assertIsNotNone(hotel.book_room(50_010, "1", "bo", 1))
        self.assertEqual(hotel.get_revenue(0, 100_000), 5001)


class TestValidation(HotelTestCase):
    def test_bad_arguments_raise_and_change_nothing(self):
        hotel = HotelSystem(day_length=10)
        hotel.set_rate(10, 20)
        hotel.book_room(0, "1", "ana", 1)
        bad = [
            ("book_room", (-1, "2", "bo", 1)), ("book_room", (1.0, "2", "bo", 1)),
            ("book_room", (0, "", "bo", 1)), ("book_room", (0, 2, "bo", 1)),
            ("book_room", (0, "2", "", 1)), ("book_room", (0, "2", None, 1)),
            ("book_room", (0, "2", "bo", 0)), ("book_room", (0, "2", "bo", -1)),
            ("book_room", (0, "2", "bo", True)),
            ("cancel_booking", ("",)), ("cancel_booking", (1,)),
            ("get_room_status", (-1, "1")), ("get_room_status", (0, "")),
            ("top_guests", (-1,)), ("top_guests", ("1",)),
            ("set_rate", (-1, 5)), ("set_rate", (5, -1)), ("set_rate", (5, 1.5)),
            ("get_revenue", (-1, 5)), ("get_revenue", (6, 5)), ("get_revenue", (0, 5.0)),
            ("move_booking", ("booking1", "")), ("move_booking", ("", "2")),
            ("merge_room_history", ("", "1")), ("merge_room_history", ("1", "")),
        ]
        for method, args in bad:
            with self.subTest(method=method, args=args):
                with self.assertRaises(ValueError):
                    getattr(hotel, method)(*args)
        self.run_calls(hotel, [
            ("top_guests", (9,), ["ana(1)"]),
            ("get_room_status", (0, "1"), "ana"),
            ("book_room", (0, "2", "bo", 1), ("booking2", 10)),
            ("book_room", (50, "2", "bo", 1), ("booking3", 20)),
        ])

    def test_bad_constructor_arguments(self):
        for kwargs in ({"day_length": 0}, {"day_length": -5}, {"day_length": 1.5},
                       {"weekend_days": (-1,)}, {"weekend_days": (7,)}, {"weekend_days": ("5",)}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    HotelSystem(**kwargs)


class TestRandomized(unittest.TestCase):
    def test_matches_the_slow_model(self):
        rng = random.Random(55)
        rooms, guests = ["1", "2", "3", "4"], ["ana", "bo", "cy", "g10", "g2"]
        for game in range(150):
            day = rng.choice([1, 3, 4])
            weekend = tuple(rng.sample(range(7), rng.randint(0, 3)))
            fast, slow = HotelSystem(day, weekend), SlowHotel(day, weekend)
            horizon = 20 * day
            for step in range(60):
                method = rng.choice(["book_room"] * 4 + [
                    "cancel_booking", "get_room_status", "top_guests", "set_rate",
                    "get_revenue", "move_booking", "move_booking", "merge_room_history"])
                some_id = f"booking{rng.randint(1, len(slow.items) + 1)}"
                window = sorted(rng.randint(0, horizon + 5 * day) for _ in range(2))
                args = {
                    "book_room": (rng.randint(0, horizon), rng.choice(rooms),
                                  rng.choice(guests), rng.randint(1, 4)),
                    "cancel_booking": (some_id,),
                    "get_room_status": (rng.randint(0, horizon), rng.choice(rooms)),
                    "top_guests": (rng.randint(0, 6),),
                    "set_rate": (rng.randint(0, 9), rng.randint(0, 9)),
                    "get_revenue": tuple(window),
                    "move_booking": (some_id, rng.choice(rooms)),
                    "merge_room_history": (rng.choice(rooms), rng.choice(rooms)),
                }[method]
                self.assertEqual(getattr(fast, method)(*args), getattr(slow, method)(*args),
                                 (game, step, method, args))


if __name__ == "__main__":
    unittest.main()
