"""Tests for u106. Run: practicebank test u106 --target solution"""

import itertools
import random
import unittest

from solution import (
    CheapestFareTracker,
    cheapest_prices_by_stop_limit,
    find_cheapest_price,
    find_cheapest_price_exact_stops,
    find_cheapest_price_repaired,
    find_cheapest_route,
)

SOURCE_NETWORK = [[0, 1, 100], [1, 2, 100], [2, 0, 100], [1, 3, 600], [2, 3, 200]]
NETWORK = [(0, 1, 50), (1, 2, 60), (2, 4, 70), (0, 2, 150), (1, 4, 300), (3, 4, 10)]


def all_trips(flights, src, dst, max_flights):
    """List (price, flight count, cities) for every trip, by full enumeration."""
    found = []
    layer = [(0, [src])]
    for used in range(max_flights + 1):
        found += [(cost, used, path) for cost, path in layer if path[-1] == dst]
        layer = [
            (cost + price, path + [b])
            for cost, path in layer
            for a, b, price in flights
            if a == path[-1]
        ]
    return found


def random_case(rng):
    n = rng.randint(1, 5)
    flights = [
        (rng.randrange(n), rng.randrange(n), rng.randint(0, 6))
        for _ in range(rng.randint(0, 8))
    ]
    return n, flights, rng.randrange(n), rng.randrange(n), rng.randint(0, 4)


BOTH_WAYS = (find_cheapest_price, find_cheapest_price_repaired)


class BasePriceTests(unittest.TestCase):
    def test_source_examples(self):
        for function in BOTH_WAYS:
            for k, expected in ((1, 700), (2, 400), (0, -1), (3, 400)):
                with self.subTest(function=function.__name__, k=k):
                    self.assertEqual(function(4, SOURCE_NETWORK, 0, 3, k), expected)
        self.assertEqual(find_cheapest_route(4, SOURCE_NETWORK, 0, 3, 1), (700, [0, 1, 3]))
        self.assertEqual(find_cheapest_route(4, SOURCE_NETWORK, 0, 3, 2), (400, [0, 1, 2, 3]))

    def test_own_examples(self):
        cases = [(0, 4, 0, -1), (0, 4, 1, 220), (0, 4, 2, 180), (0, 3, 4, -1), (2, 2, 0, 0)]
        for function in BOTH_WAYS:
            for src, dst, k, expected in cases:
                with self.subTest(function=function.__name__, src=src, dst=dst, k=k):
                    self.assertEqual(function(5, NETWORK, src, dst, k), expected)

    def test_two_flights_in_line_do_not_fit_a_limit_of_zero(self):
        for function in BOTH_WAYS:
            for flights in ([(0, 1, 1), (1, 2, 1)], [(1, 2, 1), (0, 1, 1)]):
                self.assertEqual(function(3, flights, 0, 2, 0), -1)
                self.assertEqual(function(3, flights, 0, 2, 1), 2)

    def test_flight_order_does_not_matter(self):
        self.assertEqual(find_cheapest_price(5, NETWORK[::-1], 0, 4, 1), 220)
        self.assertEqual(find_cheapest_price(5, NETWORK[::-1], 0, 4, 2), 180)

    def test_no_flights_and_one_city(self):
        for function in BOTH_WAYS:
            self.assertEqual(function(2, [], 0, 1, 5), -1)
            self.assertEqual(function(1, [], 0, 0, 0), 0)
            self.assertEqual(function(1, [(0, 0, 9)], 0, 0, 3), 0)

    def test_flights_are_one_way(self):
        self.assertEqual(find_cheapest_price(2, [(1, 0, 5)], 0, 1, 1), -1)

    def test_parallel_flights_and_zero_price(self):
        self.assertEqual(find_cheapest_price(2, [(0, 1, 9), (0, 1, 4), (0, 1, 7)], 0, 1, 0), 4)
        self.assertEqual(find_cheapest_price(3, [(0, 1, 0), (1, 2, 0)], 0, 2, 1), 0)

    def test_stop_limit_boundary_on_a_line(self):
        line = [(i, i + 1, 1) for i in range(9)]
        for function in BOTH_WAYS:
            self.assertEqual(function(10, line, 0, 9, 7), -1)
            self.assertEqual(function(10, line, 0, 9, 8), 9)

    def test_huge_stop_limit(self):
        for function in BOTH_WAYS:
            self.assertEqual(function(5, NETWORK, 0, 4, 10**12), 180)
        self.assertEqual(find_cheapest_route(5, NETWORK, 0, 4, 10**12), (180, [0, 1, 2, 4]))
        self.assertEqual(CheapestFareTracker(3, 0, 2, 10**12).current_price(), -1)

    def test_prices_beyond_the_float_range(self):
        # float("inf") + 10**400 raises OverflowError, and floats lose the last digits.
        big = 10**400
        flights = [(1, 2, big), (0, 1, big + 1), (0, 2, 3 * big), (2, 1, big)]
        total = 2 * big + 1
        for function in BOTH_WAYS:
            self.assertEqual(function(3, flights, 0, 2, 1), total)
        self.assertEqual(find_cheapest_route(3, flights, 0, 2, 1), (total, [0, 1, 2]))
        self.assertEqual(cheapest_prices_by_stop_limit(3, flights, 0, 2, 1), [3 * big, total])
        self.assertEqual(find_cheapest_price_exact_stops(3, flights, 0, 2, 1), total)
        tracker = CheapestFareTracker(3, 0, 2, 1)
        self.assertEqual([tracker.add_flight(*f) for f in flights], [-1, total, total, total])

    def test_cheap_late_arrival_does_not_hide_an_early_one(self):
        # City 3 costs 3 with three flights, but only the arrival for 50 leaves room.
        flights = [(0, 1, 1), (1, 2, 1), (2, 3, 1), (0, 3, 50), (3, 4, 1)]
        self.assertEqual(cheapest_prices_by_stop_limit(5, flights, 0, 4, 4), [-1, 51, 51, 4, 4])
        self.assertEqual(find_cheapest_route(5, flights, 0, 4, 2), (51, [0, 3, 4]))
        answers = [find_cheapest_price_repaired(5, flights, 0, 4, k) for k in range(5)]
        self.assertEqual(answers, [-1, 51, 51, 4, 4])

    def test_an_arrival_that_saves_one_flight_still_counts(self):
        # City 2 costs 2 with two flights and 50 with one. Two more flights follow.
        flights = [(0, 1, 1), (1, 2, 1), (0, 2, 50), (2, 3, 1), (3, 4, 1)]
        for function in BOTH_WAYS:
            self.assertEqual([function(5, flights, 0, 4, k) for k in range(5)],
                             [-1, -1, 52, 4, 4])

    def test_input_is_unchanged(self):
        flights = list(NETWORK)
        for function in ValidationTests.FUNCTIONS:
            function(5, flights, 0, 4, 2)
        self.assertEqual(flights, NETWORK)

    def test_full_size_input(self):
        rng = random.Random(7)
        flights = [(a, b, rng.randint(1, 10**4)) for a in range(100) for b in range(100) if a != b]
        price = find_cheapest_price(100, flights, 0, 99, 99)
        self.assertEqual(find_cheapest_price_repaired(100, flights, 0, 99, 99), price)
        route = find_cheapest_route(100, flights, 0, 99, 99)
        fares = {(a, b): p for a, b, p in flights}
        self.assertEqual(route[0], price)
        self.assertEqual(sum(fares[leg] for leg in zip(route[1], route[1][1:])), price)


class RouteTests(unittest.TestCase):
    def test_routes(self):
        self.assertIsNone(find_cheapest_route(5, NETWORK, 0, 4, 0))
        self.assertEqual(find_cheapest_route(5, NETWORK, 0, 4, 1), (220, [0, 2, 4]))
        self.assertEqual(find_cheapest_route(5, NETWORK, 0, 4, 2), (180, [0, 1, 2, 4]))
        self.assertEqual(find_cheapest_route(5, NETWORK, 2, 2, 3), (0, [2]))

    def test_tie_prefers_fewer_flights(self):
        flights = [(0, 1, 1), (1, 2, 1), (2, 3, 1), (0, 2, 2)]
        self.assertEqual(find_cheapest_route(4, flights, 0, 3, 3), (3, [0, 2, 3]))

    def test_tie_then_prefers_smaller_cities(self):
        flights = [(0, 2, 1), (2, 3, 4), (0, 1, 4), (1, 3, 1)]
        self.assertEqual(find_cheapest_route(4, flights, 0, 3, 1), (5, [0, 1, 3]))

    def test_zero_price_loop_is_not_taken(self):
        flights = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 2, 3)]
        self.assertEqual(find_cheapest_route(3, flights, 0, 2, 6), (3, [0, 1, 2]))


class OtherVariantTests(unittest.TestCase):
    def test_every_stop_limit(self):
        self.assertEqual(
            cheapest_prices_by_stop_limit(5, NETWORK, 0, 4, 5), [-1, 220, 180, 180, 180, 180]
        )
        self.assertEqual(cheapest_prices_by_stop_limit(5, NETWORK, 0, 4, 0), [-1])
        self.assertEqual(cheapest_prices_by_stop_limit(1, [], 0, 0, 2), [0, 0, 0])

    def test_exact_stops(self):
        flights = [(0, 1, 5), (1, 0, 5), (1, 2, 20)]
        answers = [find_cheapest_price_exact_stops(3, flights, 0, 2, k) for k in range(6)]
        self.assertEqual(answers, [-1, 25, -1, 35, -1, 45])

    def test_exact_stops_round_trip(self):
        flights = [(0, 1, 5), (1, 0, 5)]
        self.assertEqual(find_cheapest_price_exact_stops(2, flights, 0, 0, 0), -1)
        self.assertEqual(find_cheapest_price_exact_stops(2, flights, 0, 0, 1), 10)
        self.assertEqual(find_cheapest_price_exact_stops(1, [(0, 0, 3)], 0, 0, 1), 6)

    def test_tracker(self):
        tracker = CheapestFareTracker(5, 0, 4, 1)
        self.assertEqual(tracker.current_price(), -1)
        answers = [tracker.add_flight(*flight) for flight in NETWORK]
        self.assertEqual(answers, [-1, -1, -1, 220, 220, 220])
        self.assertEqual(tracker.add_flight(0, 4, 15), 15)
        self.assertEqual(tracker.current_price(), 15)

    def test_tracker_when_the_first_leg_arrives_last(self):
        tracker = CheapestFareTracker(4, 0, 3, 2)
        self.assertEqual(tracker.add_flight(2, 3, 1), -1)
        self.assertEqual(tracker.add_flight(1, 2, 1), -1)
        self.assertEqual(tracker.add_flight(0, 1, 1), 3)

    def test_tracker_same_city(self):
        self.assertEqual(CheapestFareTracker(1, 0, 0, 0).current_price(), 0)
        self.assertEqual(CheapestFareTracker(1, 0, 0, 0).add_flight(0, 0, 4), 0)


class ValidationTests(unittest.TestCase):
    FUNCTIONS = (
        find_cheapest_price,
        find_cheapest_price_repaired,
        find_cheapest_route,
        cheapest_prices_by_stop_limit,
        find_cheapest_price_exact_stops,
    )

    def test_bad_trip(self):
        bad = [
            (0, 0, 0, 0), (-1, 0, 0, 0), (True, 0, 0, 0), (2.0, 0, 1, 0),
            (3, -1, 1, 0), (3, 3, 1, 0), (3, 0, -1, 0), (3, 0, 3, 0),
            (3, 0, 1, -1), (3, 0, 1, 1.0), (3, 0, 1, True), (3, "0", 1, 0), (3, 0, None, 0),
        ]
        for n, src, dst, k in bad:
            for function in self.FUNCTIONS:
                with self.subTest(function=function.__name__, trip=(n, src, dst, k)):
                    with self.assertRaises(ValueError):
                        function(n, [], src, dst, k)
            with self.assertRaises(ValueError):
                CheapestFareTracker(n, src, dst, k)

    def test_bad_flight(self):
        bad = [
            (-1, 1, 5), (0, -1, 5), (3, 1, 5), (0, 3, 5), (0, 1, -1),
            (0, 1, 1.5), (0, 1, True), (0, 1), (0, 1, 2, 3), None,
        ]
        for flight in bad:
            for function in self.FUNCTIONS:
                # src equals dst here, so a shortcut must not skip the check.
                for dst in (0, 1):
                    with self.subTest(function=function.__name__, flight=flight, dst=dst):
                        with self.assertRaises(ValueError):
                            function(3, [flight], 0, dst, 1)

    def test_rejected_flight_changes_nothing(self):
        tracker = CheapestFareTracker(3, 0, 2, 1)
        tracker.add_flight(0, 1, 5)
        for flight in [(-2, 2, 1), (1, -1, 1), (1, 3, 1), (1, 2, -4)]:
            with self.assertRaises(ValueError):
                tracker.add_flight(*flight)
        self.assertEqual(tracker.current_price(), -1)
        self.assertEqual(tracker.add_flight(1, 2, 5), 10)


class RandomizedTests(unittest.TestCase):
    def test_against_full_enumeration(self):
        rng = random.Random(42)
        for _ in range(600):
            n, flights, src, dst, k = random_case(rng)
            trips = all_trips(flights, src, dst, k + 1)
            best = min(trips, default=None)
            with self.subTest(n=n, flights=flights, src=src, dst=dst, k=k):
                price = best[0] if best else -1
                for function in BOTH_WAYS:
                    self.assertEqual(function(n, flights, src, dst, k), price)
                self.assertEqual(
                    find_cheapest_route(n, flights, src, dst, k),
                    (best[0], best[2]) if best else None,
                )
                self.assertEqual(
                    cheapest_prices_by_stop_limit(n, flights, src, dst, k),
                    [
                        min((c for c, used, _ in trips if used <= limit + 1), default=-1)
                        for limit in range(k + 1)
                    ],
                )
                self.assertEqual(
                    find_cheapest_price_exact_stops(n, flights, src, dst, k),
                    min((c for c, used, _ in trips if used == k + 1), default=-1),
                )

    def test_tracker_against_full_enumeration(self):
        rng = random.Random(43)
        for _ in range(200):
            n, flights, src, dst, k = random_case(rng)
            tracker = CheapestFareTracker(n, src, dst, k)
            for count, flight in enumerate(flights, 1):
                trips = all_trips(flights[:count], src, dst, k + 1)
                expected = min((c for c, _, _ in trips), default=-1)
                with self.subTest(n=n, flights=flights[:count], src=src, dst=dst, k=k):
                    self.assertEqual(tracker.add_flight(*flight), expected)


class AdversarialTests(unittest.TestCase):
    def test_every_flight_order_gives_the_source_answers(self):
        for flights in itertools.permutations(SOURCE_NETWORK):
            for function in BOTH_WAYS:
                self.assertEqual(function(4, flights, 0, 3, 1), 700)
                self.assertEqual(function(4, flights, 0, 3, 2), 400)
            tracker = CheapestFareTracker(4, 0, 3, 1)
            self.assertEqual([tracker.add_flight(*f) for f in flights][-1], 700)

    def test_free_loop_next_to_a_paid_direct_flight(self):
        flights = [(0, 1, 0), (1, 0, 0), (1, 2, 0), (2, 3, 0), (0, 3, 5)]
        for function in BOTH_WAYS:
            self.assertEqual([function(4, flights, 0, 3, k) for k in range(4)], [5, 5, 0, 0])
        self.assertEqual(
            [find_cheapest_price_exact_stops(4, flights, 0, 3, k) for k in range(5)],
            [5, -1, 0, -1, 0])
        self.assertEqual(find_cheapest_route(4, flights, 0, 3, 1), (5, [0, 3]))


if __name__ == "__main__":
    unittest.main()
