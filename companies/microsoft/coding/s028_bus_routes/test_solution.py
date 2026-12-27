import random
import time
import unittest
from itertools import permutations

from solution import (
    Leg,
    buses_to_all_stops,
    find_itinerary,
    format_itinerary,
    min_buses,
    min_buses_one_way,
)

CITY = [[10, 20, 30], [25, 30, 40, 50], [50, 60, 70], [20, 80]]

# (source, destination, routes, answer), in the order of question.md.
EXAMPLES = [
    (10, 70, CITY, 3),
    (10, 10, CITY, 0),
    (10, 30, [[10, 20, 30]], 1),
    (10, 70, [[10, 20, 30], [40, 50], [60, 70]], -1),
    (10, 70, [[20, 30], [40, 50, 70]], -1),
    (30, 10, [[10, 20, 30]], 1),
    (1, 9, [[1, 2], [2, 3], [3, 9], [1, 5, 6, 7, 8, 9]], 1),
    (4, 4, [], 0),
]


def brute_two_way(source, destination, routes):
    """Try every ordered choice of distinct routes, shortest choice first."""
    if source == destination:
        return 0
    sets = [set(r) for r in routes]
    for size in range(1, len(routes) + 1):
        for order in permutations(range(len(routes)), size):
            if (
                source in sets[order[0]]
                and destination in sets[order[-1]]
                and all(sets[a] & sets[b] for a, b in zip(order, order[1:]))
            ):
                return size
    return -1


def brute_one_way(source, destination, routes):
    """Grow the set of stops reachable with k rides until it stops growing."""
    reached, rides = {source}, 0
    while destination not in reached:
        grown = set(reached)
        for r in routes:
            for i in range(len(r)):
                if r[i] in reached:
                    grown.update(r[i + 1:])
        if grown == reached:
            return -1
        reached, rides = grown, rides + 1
    return rides


def random_routes(rng, max_routes=5, labels=9):
    return [
        [rng.randint(-2, labels - 3) for _ in range(rng.randint(0, 4))]
        for _ in range(rng.randint(0, max_routes))
    ]


class BusRoutesTest(unittest.TestCase):
    def assert_valid(self, legs, source, destination, routes, count):
        """Check that legs is a legal trip with exactly count buses."""
        self.assertEqual(len(legs), count)
        here = source
        for leg in legs:
            self.assertGreaterEqual(leg.route, 0)
            self.assertEqual(leg.board, here)
            self.assertNotEqual(leg.board, leg.alight)
            self.assertIn(leg.board, routes[leg.route])
            self.assertIn(leg.alight, routes[leg.route])
            here = leg.alight
        self.assertEqual(here, destination)

    def test_examples_count(self):
        for source, destination, routes, answer in EXAMPLES:
            with self.subTest(source=source, destination=destination):
                self.assertEqual(min_buses(source, destination, routes), answer)

    def test_examples_itinerary(self):
        for source, destination, routes, answer in EXAMPLES:
            with self.subTest(source=source, destination=destination):
                legs = find_itinerary(source, destination, routes)
                if answer == -1:
                    self.assertIsNone(legs)
                else:
                    self.assert_valid(legs, source, destination, routes, answer)

    def test_source_itinerary_exact(self):
        legs = find_itinerary(10, 70, CITY)
        self.assertEqual(legs, [Leg(0, 10, 30), Leg(1, 30, 50), Leg(2, 50, 70)])
        self.assertEqual(
            format_itinerary(legs),
            "take route 0, 10 -> 30, transfer to route 1, 30 -> 50, "
            "transfer to route 2, 50 -> 70",
        )

    def test_format_special_cases(self):
        self.assertEqual(format_itinerary([]), "already at the destination")
        self.assertEqual(format_itinerary(None), "the destination cannot be reached")
        self.assertEqual(format_itinerary([Leg(0, -1, 0)]), "take route 0, -1 -> 0")

    def test_format_rejects_bad_rides(self):
        for legs in (
            [Leg(-1, 1, 2)],
            [Leg(0, 1, 1)],
            [Leg(0, 1, 2), Leg(1, 3, 4)],
        ):
            with self.subTest(legs=legs), self.assertRaises(ValueError):
                format_itinerary(legs)

    def test_destination_on_no_route(self):
        self.assertEqual(min_buses(10, 99, CITY), -1)
        self.assertIsNone(find_itinerary(10, 99, CITY))
        self.assertEqual(min_buses_one_way(10, 99, CITY), -1)

    def test_no_routes_and_empty_routes(self):
        for routes in ([], [[]], [[], [3]]):
            self.assertEqual(min_buses(1, 2, routes), -1)
            self.assertIsNone(find_itinerary(1, 2, routes))
            self.assertEqual(min_buses_one_way(1, 2, routes), -1)
            self.assertEqual(buses_to_all_stops(1, routes), {1: 0})

    def test_repeats_and_zero_or_negative_labels(self):
        routes = [[0, -1, 0], [0, -1, 0], [-1, -5, -5]]
        self.assertEqual(min_buses(0, -5, routes), 2)
        self.assert_valid(find_itinerary(0, -5, routes), 0, -5, routes, 2)
        self.assertEqual(buses_to_all_stops(0, routes), {0: 0, -1: 1, -5: 2})

    def test_bad_labels(self):
        for bad in ("1", 1.0, None, True):
            with self.subTest(bad=bad):
                for call in (min_buses, find_itinerary, min_buses_one_way):
                    with self.assertRaises(ValueError):
                        call(bad, 2, [[1, 2]])
                    with self.assertRaises(ValueError):
                        call(1, bad, [[1, 2]])
                    with self.assertRaises(ValueError):
                        call(1, 2, [[1, 2], [bad]])
                with self.assertRaises(ValueError):
                    buses_to_all_stops(bad, [[1, 2]])
                with self.assertRaises(ValueError):
                    buses_to_all_stops(1, [[bad]])

    def test_input_is_not_changed(self):
        routes = [list(r) for r in CITY]
        min_buses(10, 70, routes)
        find_itinerary(10, 70, routes)
        buses_to_all_stops(10, routes)
        min_buses_one_way(10, 70, routes)
        self.assertEqual(routes, CITY)

    def test_all_stops_on_source_example(self):
        self.assertEqual(
            buses_to_all_stops(10, CITY),
            {10: 0, 20: 1, 30: 1, 25: 2, 40: 2, 50: 2, 80: 2, 60: 3, 70: 3},
        )

    def test_one_way(self):
        self.assertEqual(min_buses_one_way(10, 70, CITY), 3)
        self.assertEqual(min_buses_one_way(30, 10, [[10, 20, 30]]), -1)
        self.assertEqual(min_buses_one_way(7, 7, []), 0)
        # Boarding route 0 at 5 comes first. A second boarding of the same
        # line at 1, nearer the front, is needed to reach 2.
        self.assertEqual(min_buses_one_way(5, 2, [[1, 2, 5, 6], [6, 1]]), 3)
        # A line that visits a stop twice can carry the rider in between.
        self.assertEqual(min_buses_one_way(3, 1, [[3, 1, 3]]), 1)

    def test_first_link_found_is_not_the_best_line(self):
        # Routes 1 to 4 form longer chains that the search meets first.
        routes = [[1, 2, 3], [2, 4], [4, 5], [3, 5], [5, 9], [3, 9]]
        self.assertEqual(min_buses(1, 9, routes), 2)
        legs = find_itinerary(1, 9, routes)
        self.assertEqual(legs, [Leg(0, 1, 3), Leg(5, 3, 9)])

    def test_loops_and_repeated_stops(self):
        self.assertEqual(min_buses_one_way(5, 2, [[5, 1, 5, 2]]), 1)
        self.assertEqual(min_buses_one_way(2, 1, [[1, 2, 1, 2]]), 1)
        self.assertEqual(min_buses_one_way(2, 1, [[1, 2, 2]]), -1)
        routes = [[7, 7, 7], [7, 7], [7, 8, 7, 8]]
        self.assert_valid(find_itinerary(7, 8, routes), 7, 8, routes, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(2500):
            routes = random_routes(rng)
            source, destination = rng.randint(-2, 6), rng.randint(-2, 6)
            expected = brute_two_way(source, destination, routes)
            with self.subTest(s=source, d=destination, routes=routes):
                self.assertEqual(min_buses(source, destination, routes), expected)
                legs = find_itinerary(source, destination, routes)
                table = buses_to_all_stops(source, routes)
                self.assertEqual(table.get(destination, -1), expected)
                if expected == -1:
                    self.assertIsNone(legs)
                else:
                    self.assert_valid(legs, source, destination, routes, expected)
                self.assertEqual(
                    min_buses_one_way(source, destination, routes),
                    brute_one_way(source, destination, routes),
                )

    def test_long_chain(self):
        count = 20000
        routes = [[i, i + 1] for i in range(count)]
        self.assertEqual(min_buses(0, count, routes), count)
        self.assertEqual(min_buses_one_way(0, count, routes), count)
        self.assertEqual(buses_to_all_stops(0, routes)[count], count)
        self.assert_valid(find_itinerary(0, count, routes), 0, count, routes, count)

    def test_busy_hub_and_long_line_are_fast(self):
        # Every line passes stop 0. Rereading the hub for each line would take
        # about 900 million steps.
        count = 30000
        hub = [[i, 0] for i in range(1, count + 1)]
        line = [list(range(count))]
        start = time.perf_counter()
        self.assertEqual(min_buses(1, -7, hub), -1)
        self.assertIsNone(find_itinerary(1, -7, hub))
        self.assertEqual(len(buses_to_all_stops(1, hub)), count + 1)
        self.assertEqual(min_buses_one_way(0, -7, line), -1)
        self.assertEqual(len(buses_to_all_stops(0, line)), count)
        # The first line reaches the second one at far and near places in turn.
        size = 2 * count
        mixed = [-1]
        for low in range(count):
            mixed += [size - 1 - low, low]
        self.assertEqual(min_buses_one_way(-1, -7, [mixed, list(range(size))]), -1)
        self.assertLess(time.perf_counter() - start, 5.0)


if __name__ == "__main__":
    unittest.main()
