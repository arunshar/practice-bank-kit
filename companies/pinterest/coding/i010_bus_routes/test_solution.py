"""Tests for i010: Fewest buses between two stops."""

import random
import time
import unittest

from solution import (
    bus_itinerary,
    buses_to_all_stops,
    cheapest_fare,
    num_one_way_buses,
    numBusesToDestination,
)


def brute_all(routes, source):
    """Grow the reachable set one bus at a time until nothing changes."""
    level = {source: 0}
    count = 0
    while True:
        count += 1
        reached = set(level)
        new = set()
        for route in routes:
            if reached & set(route):
                new |= set(route) - reached
        if not new:
            return level
        for stop in new:
            level[stop] = count


def brute_route_graph(routes, source, target):
    """Compare every pair of routes, then relax bus counts over the pairs."""
    if source == target:
        return 0
    sets = [set(route) for route in routes]
    count = [1 if source in stops else None for stops in sets]
    for _ in routes:  # a shortest trip has at most len(routes) buses
        for i, first in enumerate(sets):
            for j, second in enumerate(sets):
                if count[i] is not None and first & second:
                    if count[j] is None or count[i] + 1 < count[j]:
                        count[j] = count[i] + 1
    ends = [c for c, stops in zip(count, sets)
            if c is not None and target in stops]
    return min(ends, default=-1)


def brute_one_way(routes, source, target):
    reached = {source}
    count = 0
    while target not in reached:
        new = set()
        for route in routes:
            for i, stop in enumerate(route):
                if stop in reached:
                    new |= set(route[i + 1:]) - reached
        if not new:
            return -1
        reached |= new
        count += 1
    return count


def brute_fare(routes, fares, source, target):
    """Relax every bus until no cost improves."""
    inf = float("inf")
    cost = {source: 0}
    changed = True
    while changed:
        changed = False
        for route, fare in zip(routes, fares):
            board = min((cost.get(s, inf) for s in route), default=inf)
            for stop in route:
                if board + fare < cost.get(stop, inf):
                    cost[stop] = board + fare
                    changed = True
    return cost.get(target, -1)


def random_case(rng):
    stops = rng.randint(2, 12)
    routes = [
        [rng.randrange(stops) for _ in range(rng.randint(0, 4))]
        for _ in range(rng.randint(0, 7))
    ]
    return routes, rng.randrange(stops), rng.randrange(stops)


SOURCE_EXAMPLES = [
    ([[1, 2, 7], [3, 6, 7]], 1, 6, 2),
]

INVALID_STOPS = (-1, 1.0, "1", True, None)


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        for routes, source, target, expected in SOURCE_EXAMPLES:
            with self.subTest(source=source, target=target):
                self.assertEqual(
                    numBusesToDestination(routes, source, target), expected)

    def test_own_examples(self):
        self.assertEqual(numBusesToDestination([[1, 5, 7]], 7, 1), 1)
        self.assertEqual(numBusesToDestination([[1, 2], [3, 4]], 1, 4), -1)
        self.assertEqual(numBusesToDestination([[1, 2]], 9, 2), -1)
        self.assertEqual(numBusesToDestination([[1, 2]], 1, 9), -1)

    def test_equal_stops_need_no_bus_even_when_unserved(self):
        self.assertEqual(numBusesToDestination([[1, 2]], 9, 9), 0)
        self.assertEqual(numBusesToDestination([], 0, 0), 0)

    def test_equal_stops_skip_the_routes(self):
        self.assertEqual(numBusesToDestination([[-5]], 3, 3), 0)

    def test_empty_routes(self):
        self.assertEqual(numBusesToDestination([], 1, 2), -1)
        self.assertEqual(numBusesToDestination([[], [1, 2], []], 1, 2), 1)

    def test_repeated_stops(self):
        self.assertEqual(
            numBusesToDestination([[1, 1, 2, 1], [2, 2, 3]], 1, 3), 2)

    def test_short_trip_beats_long_chain(self):
        routes = [[1, 2], [2, 3], [3, 9], [1, 5], [5, 9]]
        self.assertEqual(numBusesToDestination(routes, 1, 9), 2)

    def test_stop_ids(self):
        self.assertEqual(numBusesToDestination([[0, 10**12]], 0, 10**12), 1)
        for bad in INVALID_STOPS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    numBusesToDestination([[1, 2]], bad, 2)
                with self.assertRaises(ValueError):
                    numBusesToDestination([[1, 2]], 1, bad)
                with self.assertRaises(ValueError):
                    numBusesToDestination([[1, 2], [bad]], 1, 2)

    def test_input_is_not_changed(self):
        routes = [[1, 2, 7], [3, 6, 7]]
        numBusesToDestination(routes, 1, 6)
        self.assertEqual(routes, [[1, 2, 7], [3, 6, 7]])

    def test_random_against_brute_force(self):
        rng = random.Random(43)
        for _ in range(3000):
            routes, source, target = random_case(rng)
            self.assertEqual(
                numBusesToDestination(routes, source, target),
                brute_all(routes, source).get(target, -1),
                (routes, source, target))

    def test_random_against_route_graph(self):
        rng = random.Random(49)
        for _ in range(1500):
            routes, source, target = random_case(rng)
            self.assertEqual(
                numBusesToDestination(routes, source, target),
                brute_route_graph(routes, source, target),
                (routes, source, target))

    def test_long_chain(self):
        routes = [[i, i + 1] for i in range(50000)]
        self.assertEqual(numBusesToDestination(routes, 0, 50000), 50000)

    def test_shared_hub_is_fast(self):
        routes = [[0, i] for i in range(1, 50001)] + [[60000, 60001]]
        start = time.perf_counter()
        self.assertEqual(numBusesToDestination(routes, 1, 50000), 2)
        self.assertEqual(numBusesToDestination(routes, 1, 60000), -1)
        self.assertLess(time.perf_counter() - start, 5)


class ItineraryTests(unittest.TestCase):
    def check(self, routes, source, target, expected):
        rides = bus_itinerary(routes, source, target)
        if expected == -1:
            self.assertIsNone(rides)
            return
        self.assertIsNotNone(rides)
        self.assertEqual(len(rides), expected)
        here = source
        for bus, board, leave in rides:
            self.assertEqual(board, here)
            self.assertIn(board, routes[bus])
            self.assertIn(leave, routes[bus])
            here = leave
        self.assertEqual(here, target)

    def test_unique_trip(self):
        self.assertEqual(
            bus_itinerary([[1, 2, 7], [3, 6, 7]], 1, 6),
            [(0, 1, 7), (1, 7, 6)])

    def test_equal_and_unreachable(self):
        self.assertEqual(bus_itinerary([[1, 2]], 9, 9), [])
        self.assertIsNone(bus_itinerary([[1, 2]], 1, 9))
        self.assertIsNone(bus_itinerary([[1, 2]], 9, 1))

    def test_invalid(self):
        for bad in INVALID_STOPS:
            with self.assertRaises(ValueError):
                bus_itinerary([[1, 2]], bad, 2)
            with self.assertRaises(ValueError):
                bus_itinerary([[1, 2]], 1, bad)

    def test_random(self):
        rng = random.Random(44)
        for _ in range(2000):
            routes, source, target = random_case(rng)
            self.check(routes, source, target,
                       brute_all(routes, source).get(target, -1))


class AllStopsTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            buses_to_all_stops([[1, 2, 7], [3, 6, 7], [8, 9]], 1),
            {1: 0, 2: 1, 7: 1, 3: 2, 6: 2})

    def test_unserved_source(self):
        self.assertEqual(buses_to_all_stops([[1, 2]], 5), {5: 0})

    def test_invalid(self):
        for bad in INVALID_STOPS:
            with self.assertRaises(ValueError):
                buses_to_all_stops([[1, 2]], bad)

    def test_random(self):
        rng = random.Random(45)
        for _ in range(2000):
            routes, source, _ = random_case(rng)
            self.assertEqual(buses_to_all_stops(routes, source),
                             brute_all(routes, source))


class OneWayTests(unittest.TestCase):
    def test_forward_only(self):
        self.assertEqual(num_one_way_buses([[1, 5, 7]], 1, 7), 1)
        self.assertEqual(num_one_way_buses([[1, 5, 7]], 7, 1), -1)
        self.assertEqual(num_one_way_buses([[1, 5, 7]], 5, 5), 0)

    def test_same_bus_boarded_again_at_an_earlier_position(self):
        # Bus 0 is boarded at stop 5 first. Stop 4 is only reached by going
        # back to stop 3 with bus 1 and boarding bus 0 again.
        routes = [[3, 4, 5, 6], [5, 3]]
        self.assertEqual(num_one_way_buses(routes, 5, 4), 2)

    def test_repeated_stop_uses_first_visit(self):
        self.assertEqual(num_one_way_buses([[1, 2, 1, 3]], 1, 2), 1)
        self.assertEqual(num_one_way_buses([[2, 1, 2]], 1, 2), 1)

    def test_invalid(self):
        for bad in INVALID_STOPS:
            with self.assertRaises(ValueError):
                num_one_way_buses([[1, bad]], 1, 2)
            with self.assertRaises(ValueError):
                num_one_way_buses([[1, 2]], bad, 2)
            with self.assertRaises(ValueError):
                num_one_way_buses([[1, 2]], 1, bad)

    def test_random(self):
        rng = random.Random(46)
        for _ in range(3000):
            routes, source, target = random_case(rng)
            self.assertEqual(num_one_way_buses(routes, source, target),
                             brute_one_way(routes, source, target),
                             (routes, source, target))


class FareTests(unittest.TestCase):
    def test_more_buses_can_be_cheaper(self):
        routes = [[1, 9], [1, 2], [2, 9]]
        self.assertEqual(cheapest_fare(routes, [10, 3, 4], 1, 9), 7)
        self.assertEqual(cheapest_fare(routes, [7, 3, 5], 1, 9), 7)

    def test_zero_fare_equal_and_unreachable(self):
        self.assertEqual(cheapest_fare([[1, 2]], [0], 1, 2), 0)
        self.assertEqual(cheapest_fare([[1, 2]], [5], 1, 1), 0)
        self.assertEqual(cheapest_fare([[1, 2]], [5], 1, 3), -1)

    def test_invalid(self):
        for fares in ([], [1, 2], [-1], [1.5], [True]):
            with self.subTest(fares=fares):
                with self.assertRaises(ValueError):
                    cheapest_fare([[1, 2]], fares, 1, 2)
        for bad in INVALID_STOPS:
            with self.assertRaises(ValueError):
                cheapest_fare([[1, 2]], [1], bad, 2)
            with self.assertRaises(ValueError):
                cheapest_fare([[1, 2]], [1], 1, bad)

    def test_unit_fares_match_the_base_problem(self):
        rng = random.Random(47)
        for _ in range(500):
            routes, source, target = random_case(rng)
            self.assertEqual(
                cheapest_fare(routes, [1] * len(routes), source, target),
                numBusesToDestination(routes, source, target))

    def test_random(self):
        rng = random.Random(48)
        for _ in range(3000):
            routes, source, target = random_case(rng)
            fares = [rng.randint(0, 6) for _ in routes]
            self.assertEqual(cheapest_fare(routes, fares, source, target),
                             brute_fare(routes, fares, source, target),
                             (routes, fares, source, target))


class AdversarialTests(unittest.TestCase):
    def test_stop_and_bus_zero_are_ordinary(self):
        routes = [[0, 5], [5, 8], [8, 0]]
        self.assertEqual(numBusesToDestination(routes, 5, 0), 1)
        self.assertEqual(numBusesToDestination([[4, 0], [0, 6]], 4, 6), 2)
        self.assertEqual(bus_itinerary([[4, 0], [0, 6]], 4, 6),
                         [(0, 4, 0), (1, 0, 6)])
        self.assertEqual(num_one_way_buses([[4, 0], [0, 6]], 4, 6), 2)
        self.assertEqual(cheapest_fare([[4, 0], [0, 6]], [0, 0], 4, 6), 0)

    def test_same_bus_shares_several_stops(self):
        routes = [[1, 2, 3], [1, 2, 3], [3, 2, 1, 4]]
        self.assertEqual(numBusesToDestination(routes, 1, 4), 1)
        self.assertEqual(numBusesToDestination(routes + [[4, 9]], 1, 9), 2)

    def test_one_way_boarding_next_to_the_scanned_part(self):
        # Each boarding is one position earlier than the one before.
        routes = [[4, 3, 2, 1, 0], [0, 1], [1, 2], [2, 3], [3, 4]]
        self.assertEqual(num_one_way_buses(routes, 0, 4), 4)
        self.assertEqual(num_one_way_buses([[7, 8, 9, 7], [9, 8]], 9, 8), 1)
        self.assertEqual(num_one_way_buses([[5, 8, 6], [6, 5]], 6, 8), 2)

    def test_one_way_with_a_repeated_stop_is_fast(self):
        routes = [[1] * 50000 + [2] * 50000]
        start = time.perf_counter()
        self.assertEqual(num_one_way_buses(routes, 1, 3), -1)
        self.assertLess(time.perf_counter() - start, 5)

    def test_long_itinerary(self):
        routes = [[i, i + 1] for i in range(20000)]
        rides = bus_itinerary(routes, 0, 20000)
        self.assertEqual(rides, [(i, i, i + 1) for i in range(20000)])

    def test_target_only_on_the_last_layer_of_a_ring(self):
        # Twelve buses form a ring, so both directions compete.
        size = 12
        routes = [[i, (i + 1) % size] for i in range(size)]
        for target in range(1, size):
            expected = min(target, size - target)
            self.assertEqual(numBusesToDestination(routes, 0, target), expected)
            self.assertEqual(len(bus_itinerary(routes, 0, target)), expected)
            self.assertEqual(buses_to_all_stops(routes, 0)[target], expected)
            self.assertEqual(num_one_way_buses(routes, 0, target), target)

    def test_huge_separate_networks(self):
        # The search must stop, and no answer may leak between the networks.
        left = [[0, i] for i in range(1, 20001)]
        right = [[30000, 30000 + i] for i in range(1, 20001)]
        self.assertEqual(numBusesToDestination(left + right, 5, 30005), -1)
        self.assertIsNone(bus_itinerary(left + right, 5, 30005))
        self.assertEqual(
            cheapest_fare(left + right, [1] * 40000, 5, 30005), -1)
        self.assertEqual(len(buses_to_all_stops(left + right, 5)), 20001)

    def test_cheap_detour_replaces_an_earlier_price(self):
        # Stop 9 is priced at 10 first, then at 6, then at 5.
        routes = [[1, 9], [1, 2], [2, 9], [2, 3], [3, 9]]
        self.assertEqual(cheapest_fare(routes, [10, 1, 5, 1, 3], 1, 9), 5)


if __name__ == "__main__":
    unittest.main()
