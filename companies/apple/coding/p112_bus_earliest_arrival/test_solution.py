import random
import unittest

from solution import (
    BusRoute,
    TripPlanner,
    earliest_arrival,
    earliest_arrival_by_legs,
    earliest_arrival_daily,
    earliest_arrival_limited,
)

TOWN = [
    BusRoute(["A", "B", "C", "D"], [10, 15, 10], [0, 30, 60], [2, 3]),
    BusRoute(["B", "E", "D"], [5, 8], [11, 20, 45]),
    BusRoute(["A", "E"], [25], [5]),
]
QUERIES = [
    ("A", "D", 0, 24),
    ("A", "D", 1, 58),
    ("A", "D", 46, 100),
    ("A", "D", 61, None),
    ("B", "D", 11, 24),
    ("B", "D", 12, 33),
    ("D", "A", 0, None),
    ("C", "C", 5, 5),
]


def all_legs(routes, shifts=(0,)):
    """Write every bus as legs: (bus id, position, from, to, departs, arrives)."""
    legs = []
    for r, route in enumerate(routes):
        waits = list(route.waits) or [0] * (len(route.stops) - 2)
        for n, first in enumerate(route.departures):
            for shift in shifts:
                clock = first + shift
                for i, travel in enumerate(route.travel):
                    if i:
                        clock += waits[i - 1]
                    legs.append(((r, n, shift), i, route.stops[i], route.stops[i + 1],
                                 clock, clock + travel))
                    clock += travel
    return legs


def brute(legs, start, end, time):
    """Apply every leg again and again until no stop improves."""
    best = {start: time}
    changed = True
    while changed:
        changed = False
        for _, _, a, b, departs, arrives in legs:
            if a in best and best[a] <= departs and arrives < best.get(b, float("inf")):
                best[b] = arrives
                changed = True
    return best.get(end)


def brute_limited(legs, start, end, time, max_changes):
    """Follow every state (stop, time, bus and position, buses used)."""
    if start == end:
        return time
    found = []
    seen = set()
    todo = [(start, time, None, 0)]
    while todo:
        state = todo.pop()
        if state in seen:
            continue
        seen.add(state)
        stop, now, seat, used = state
        if stop == end:
            found.append(now)
        for bus, i, a, b, departs, arrives in legs:
            if a != stop or departs < now:
                continue
            total = used if seat == (bus, i - 1) else used + 1
            if total <= max_changes + 1:
                todo.append((b, arrives, (bus, i), total))
    return min(found, default=None)


def random_routes(rng, late=12):
    routes = []
    for _ in range(rng.randint(0, 4)):
        count = rng.randint(2, 5)
        routes.append(BusRoute(
            [rng.choice("ABCDE") for _ in range(count)],
            [rng.randint(0, 4) for _ in range(count - 1)],
            [rng.randrange(late) for _ in range(rng.randint(0, 3))],
            [rng.randint(0, 5) for _ in range(count - 2)] if rng.random() < 0.6 else (),
        ))
    return routes


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for start, end, time, expected in QUERIES:
            with self.subTest(start=start, end=end, time=time):
                self.assertEqual(earliest_arrival(TOWN, start, end, time), expected)

    def test_no_routes_and_unknown_stops(self):
        self.assertIsNone(earliest_arrival([], "A", "B", 0))
        self.assertEqual(earliest_arrival([], "A", "A", 7), 7)
        self.assertIsNone(earliest_arrival(TOWN, "A", "Z", 0))
        self.assertIsNone(earliest_arrival(TOWN, "Z", "A", 0))

    def test_boarding_at_the_exact_minute(self):
        route = [BusRoute(["A", "B", "C"], [4, 4], [10], [3])]
        self.assertEqual(earliest_arrival(route, "A", "C", 10), 21)
        self.assertIsNone(earliest_arrival(route, "A", "C", 11))
        # The bus stands at B from 14 to 17.
        self.assertEqual(earliest_arrival(route, "B", "C", 17), 21)
        self.assertIsNone(earliest_arrival(route, "B", "C", 18))

    def test_change_at_the_exact_minute(self):
        first = BusRoute(["A", "B"], [5], [0])
        self.assertEqual(earliest_arrival([first, BusRoute(["B", "C"], [1], [5])], "A", "C", 0), 6)
        self.assertIsNone(earliest_arrival([first, BusRoute(["B", "C"], [1], [4])], "A", "C", 0))

    def test_a_route_runs_one_way_only(self):
        self.assertIsNone(earliest_arrival([BusRoute(["A", "B"], [5], [0])], "B", "A", 0))

    def test_waiting_for_the_fast_bus_wins(self):
        slow = BusRoute(["A", "B"], [50], [0])
        fast = BusRoute(["A", "B"], [10], [20])
        self.assertEqual(earliest_arrival([slow, fast], "A", "B", 0), 30)

    def test_circular_route(self):
        loop = [BusRoute(["A", "B", "C", "A", "D"], [1, 1, 1, 1], [0, 10])]
        self.assertEqual(earliest_arrival(loop, "C", "D", 0), 4)
        self.assertEqual(earliest_arrival(loop, "A", "D", 2), 4)
        self.assertEqual(earliest_arrival(loop, "C", "B", 2), 11)

    def test_zero_travel_times(self):
        routes = [BusRoute(["B", "C"], [0], [5]), BusRoute(["A", "B"], [0], [5])]
        self.assertEqual(earliest_arrival(routes, "A", "C", 5), 5)

    def test_departures_in_any_order_and_repeated(self):
        route = [BusRoute(["A", "B"], [1], [30, 10, 20, 10])]
        self.assertEqual(earliest_arrival(route, "A", "B", 9), 11)
        self.assertEqual(earliest_arrival(route, "A", "B", 11), 21)
        self.assertEqual(route[0].departures, [30, 10, 20, 10])

    def test_route_without_buses(self):
        self.assertIsNone(earliest_arrival([BusRoute(["A", "B"], [1], [])], "A", "B", 0))

    def test_random_against_brute_force(self):
        rng = random.Random(112)
        for _ in range(1500):
            routes = random_routes(rng)
            start, end, time = rng.choice("ABCDE"), rng.choice("ABCDE"), rng.randrange(14)
            with self.subTest(routes=routes, start=start, end=end, time=time):
                self.assertEqual(earliest_arrival(routes, start, end, time),
                                 brute(all_legs(routes), start, end, time))

    def test_large_timetable(self):
        # 60 routes of 101 stops form one line of 6001 stops, each with 200 buses.
        routes = [
            BusRoute([f"S{100 * r + i}" for i in range(101)], [1] * 100,
                     range(199_900, -1, -1000) if r % 2 else range(0, 200_000, 1000))
            for r in range(60)
        ]
        # Even routes leave at multiples of 1000, odd ones 900 later.
        planner = TripPlanner(routes)
        # Each route takes 100 minutes, and the change then waits 800 or 0.
        self.assertEqual(planner.earliest_arrival("S0", "S6000", 0), 30 * 1000)
        self.assertEqual(planner.earliest_arrival("S0", "S6000", 1), 31 * 1000)


class BadInputTests(unittest.TestCase):
    def test_bad_routes(self):
        bad = [
            BusRoute(["A"], [], [0]), BusRoute([], [], [0]),
            BusRoute(["A", "B"], [], [0]), BusRoute(["A", "B"], [1, 2], [0]),
            BusRoute(["A", "B", "C"], [1, 1], [0], [1, 1]),
            BusRoute(["A", "B"], [1], [0], [1]),
            BusRoute(["A", "B"], [-1], [0]), BusRoute(["A", "B"], [1], [-1]),
            BusRoute(["A", "B", "C"], [1, 1], [0], [-1]),
            BusRoute(["A", "B"], [1.5], [0]), BusRoute(["A", "B"], [1], [True]),
        ]
        for route in bad:
            for call in (
                lambda: TripPlanner([route]),
                lambda: earliest_arrival([route], "A", "A", 0),
                lambda: earliest_arrival_daily([route], "A", "A", 0),
                lambda: earliest_arrival_limited([route], "A", "A", 0, 1),
            ):
                with self.subTest(route=route):
                    with self.assertRaises(ValueError):
                        call()

    def test_bad_numbers(self):
        for bad in (-1, 1.0, True, None):
            for call in (
                lambda: earliest_arrival(TOWN, "A", "A", bad),
                lambda: TripPlanner(TOWN).earliest_trip("A", "D", bad),
                lambda: earliest_arrival_daily(TOWN, "A", "D", bad),
                lambda: earliest_arrival_daily(TOWN, "A", "D", 0, bad),
                lambda: earliest_arrival_limited(TOWN, "A", "D", bad, 1),
                lambda: earliest_arrival_limited(TOWN, "A", "D", 0, bad),
                lambda: earliest_arrival_by_legs([], "A", "D", bad),
            ):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        call()

    def test_bad_legs(self):
        for leg in (("A", "B", 5, 4), ("A", "B", -1, 4), ("A", "B", 1), None,
                    ("A", "B", 1, 2.0)):
            with self.subTest(leg=leg):
                with self.assertRaises(ValueError):
                    earliest_arrival_by_legs([leg], "A", "B", 0)


class PlannerTests(unittest.TestCase):
    def check_trip(self, routes, trip, start, end, time, arrival):
        legs = all_legs(routes)
        place, now = start, time
        for route, board, board_time, leave, leave_time in trip:
            self.assertEqual(board, place)
            self.assertGreaterEqual(board_time, now)
            # Some bus of that route must really make this ride.
            buses = {}
            for bus, i, a, b, departs, arrives in legs:
                if bus[0] == route:
                    buses.setdefault(bus, []).append((a, b, departs, arrives))
            self.assertTrue(any(
                bus[i][0] == board and bus[i][2] == board_time
                and bus[j][1] == leave and bus[j][3] == leave_time
                for bus in buses.values()
                for i in range(len(bus)) for j in range(i, len(bus))
            ), trip)
            place, now = leave, leave_time
        self.assertEqual((place, now), (end, arrival if trip else time))

    def test_examples(self):
        planner = TripPlanner(TOWN)
        for start, end, time, expected in QUERIES:
            self.assertEqual(planner.earliest_arrival(start, end, time), expected)
        self.assertEqual(planner.earliest_trip("A", "D", 0),
                         [(0, "A", 0, "B", 10), (1, "B", 11, "D", 24)])
        self.assertEqual(planner.earliest_trip("A", "D", 46), [(0, "A", 60, "D", 100)])
        self.assertEqual(planner.earliest_trip("C", "C", 5), [])
        self.assertIsNone(planner.earliest_trip("D", "A", 0))

    def test_random_trips(self):
        rng = random.Random(7)
        for _ in range(300):
            routes = random_routes(rng)
            planner = TripPlanner(routes)
            legs = all_legs(routes)
            for _ in range(4):
                start, end = rng.choice("ABCDE"), rng.choice("ABCDE")
                time = rng.randrange(14)
                expected = brute(legs, start, end, time)
                trip = planner.earliest_trip(start, end, time)
                with self.subTest(routes=routes, start=start, end=end, time=time):
                    self.assertEqual(planner.earliest_arrival(start, end, time), expected)
                    if expected is None:
                        self.assertIsNone(trip)
                    else:
                        self.check_trip(routes, trip, start, end, time, expected)


class DailyTests(unittest.TestCase):
    NIGHT = [BusRoute(["X", "Y", "Z"], [20, 20], [1430, 300])]

    def test_bus_from_the_day_before(self):
        self.assertEqual(earliest_arrival_daily(self.NIGHT, "Y", "Z", 5), 30)
        self.assertEqual(earliest_arrival(self.NIGHT, "Y", "Z", 5), 340)

    def test_next_day(self):
        self.assertEqual(earliest_arrival_daily(self.NIGHT, "X", "Z", 1431), 1440 + 340)
        self.assertEqual(earliest_arrival_daily(self.NIGHT, "X", "Z", 1430), 1470)
        self.assertEqual(earliest_arrival_daily(self.NIGHT, "X", "Z", 5 * 1440), 5 * 1440 + 340)

    def test_departure_must_fit_in_a_day(self):
        route = [BusRoute(["A", "B"], [1], [9])]
        self.assertEqual(earliest_arrival_daily(route, "A", "B", 0, 10), 10)
        with self.assertRaises(ValueError):
            earliest_arrival_daily(route, "A", "B", 0, 9)

    def test_unreachable_and_empty(self):
        self.assertIsNone(earliest_arrival_daily(self.NIGHT, "Z", "X", 0))
        self.assertIsNone(earliest_arrival_daily([BusRoute(["A", "B"], [1], [])], "A", "B", 0))

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(500):
            day = rng.randint(3, 9)
            routes = random_routes(rng, late=day)
            start, end, time = rng.choice("ABCDE"), rng.choice("ABCDE"), rng.randrange(12)
            # One bus lasts at most 31 minutes, and a trip makes at most 4 changes.
            legs = all_legs(routes, [day * k for k in range(-12, 60)])
            with self.subTest(routes=routes, start=start, end=end, time=time, day=day):
                self.assertEqual(earliest_arrival_daily(routes, start, end, time, day),
                                 brute(legs, start, end, time))


class LimitedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(earliest_arrival_limited(TOWN, "A", "D", 0, 0), 40)
        self.assertEqual(earliest_arrival_limited(TOWN, "A", "D", 0, 1), 24)
        self.assertEqual(earliest_arrival_limited(TOWN, "A", "D", 0, 10**9), 24)
        self.assertIsNone(earliest_arrival_limited(TOWN, "A", "D", 61, 3))
        self.assertEqual(earliest_arrival_limited(TOWN, "C", "C", 5, 0), 5)
        self.assertIsNone(earliest_arrival_limited(TOWN, "A", "Z", 0, 2))

    def test_limit_on_a_chain(self):
        chain = [BusRoute([f"S{i}", f"S{i + 1}"], [1], range(20)) for i in range(6)]
        for order in (chain, chain[::-1]):
            self.assertIsNone(earliest_arrival_limited(order, "S0", "S6", 0, 4))
            self.assertEqual(earliest_arrival_limited(order, "S0", "S6", 0, 5), 6)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(700):
            routes = random_routes(rng)
            start, end, time = rng.choice("ABCDE"), rng.choice("ABCDE"), rng.randrange(12)
            limit = rng.randint(0, 3)
            with self.subTest(routes=routes, start=start, end=end, time=time, limit=limit):
                self.assertEqual(
                    earliest_arrival_limited(routes, start, end, time, limit),
                    brute_limited(all_legs(routes), start, end, time, limit))


class LegTests(unittest.TestCase):
    def test_later_leg_overtakes(self):
        legs = [("A", "B", 0, 10), ("B", "D", 9, 15), ("B", "D", 12, 40), ("B", "D", 20, 30)]
        self.assertEqual(earliest_arrival_by_legs(legs, "A", "D", 0), 30)
        self.assertEqual(earliest_arrival_by_legs(legs, "B", "D", 9), 15)
        self.assertIsNone(earliest_arrival_by_legs(legs, "B", "D", 21))

    def test_ends(self):
        self.assertEqual(earliest_arrival_by_legs([], "A", "A", 3), 3)
        self.assertIsNone(earliest_arrival_by_legs([], "A", "B", 3))

    def test_instant_legs_in_scrambled_order(self):
        legs = [("C", "D", 5, 5), ("B", "C", 5, 5), ("A", "B", 5, 5)]
        self.assertEqual(earliest_arrival_by_legs(legs, "A", "D", 5), 5)

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(1000):
            legs = []
            for _ in range(rng.randint(0, 9)):
                departs = rng.randrange(10)
                legs.append((rng.choice("ABCD"), rng.choice("ABCD"), departs,
                             departs + rng.randint(0, 6)))
            start, end, time = rng.choice("ABCD"), rng.choice("ABCD"), rng.randrange(6)
            with self.subTest(legs=legs, start=start, end=end, time=time):
                self.assertEqual(
                    earliest_arrival_by_legs(legs, start, end, time),
                    brute([(None, None, *leg) for leg in legs], start, end, time))

    def test_same_answer_as_the_routes(self):
        rng = random.Random(11)
        for _ in range(300):
            routes = random_routes(rng)
            legs = [leg[2:] for leg in all_legs(routes)]
            start, end, time = rng.choice("ABCDE"), rng.choice("ABCDE"), rng.randrange(14)
            self.assertEqual(earliest_arrival_by_legs(legs, start, end, time),
                             earliest_arrival(routes, start, end, time))


class AdversarialTests(unittest.TestCase):
    def test_day_length_zero_is_rejected_without_departures(self):
        route = [BusRoute(["A", "B"], [1], [])]
        for end in ("A", "B"):
            with self.assertRaises(ValueError):
                earliest_arrival_daily(route, "A", end, 0, 0)

    def test_bus_that_is_on_the_road_for_several_days(self):
        # With 10 minutes per day, the bus passes B 35 minutes after it starts.
        route = [BusRoute(["A", "B", "C"], [35, 1], [2])]
        self.assertEqual(earliest_arrival_daily(route, "B", "C", 0, 10), 8)
        self.assertEqual(earliest_arrival_daily(route, "B", "C", 7, 10), 8)
        self.assertEqual(earliest_arrival_daily(route, "B", "C", 8, 10), 18)
        self.assertEqual(earliest_arrival_daily(route, "A", "C", 3, 10), 48)

    def test_staying_seated_is_not_a_change(self):
        loop = [BusRoute(["A", "B", "A", "C"], [1, 1, 1], [0], [4, 4])]
        self.assertEqual(earliest_arrival_limited(loop, "A", "C", 0, 0), 11)
        self.assertEqual(TripPlanner(loop).earliest_trip("B", "C", 5), [(0, "B", 5, "C", 11)])

    def test_last_change_may_go_back_to_an_earlier_bus(self):
        # Route 1 overtakes the first bus of route 0, so the rider can board it at B.
        routes = [BusRoute(["A", "B", "C"], [50, 50], [0, 30]), BusRoute(["A", "B"], [5], [10])]
        self.assertEqual(earliest_arrival_limited(routes, "A", "C", 1, 0), 130)
        self.assertEqual(earliest_arrival_limited(routes, "A", "C", 1, 1), 100)
        self.assertEqual(earliest_arrival(routes, "A", "C", 1), 100)


if __name__ == "__main__":
    unittest.main()
