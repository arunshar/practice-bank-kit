"""Tests for p139. Run with: practicebank test p139 --target solution"""

import copy
import random
import unittest
from collections import defaultdict

from solution import find_itinerary, find_itinerary_any_start


def all_trips(tickets, start):
    """Return every trip from start that uses each ticket once, by trying all orders."""
    trips = []

    def extend(route, remaining):
        if not remaining:
            trips.append(route)
            return
        for i, (origin, destination) in enumerate(remaining):
            if origin == route[-1]:
                extend(route + [destination], remaining[:i] + remaining[i + 1:])

    extend([start], [tuple(t) for t in tickets])
    return trips


def result_or_error(function, *args):
    try:
        return function(*args)
    except ValueError:
        return "ValueError"


class ExamplesTest(unittest.TestCase):
    def test_example_1_single_chain(self):
        tickets = [["MUC", "LHR"], ["JFK", "MUC"], ["SFO", "SJC"], ["LHR", "SFO"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "MUC", "LHR", "SFO", "SJC"])

    def test_example_2_several_trips(self):
        tickets = [["JFK", "SFO"], ["JFK", "ATL"], ["SFO", "ATL"],
                   ["ATL", "JFK"], ["ATL", "SFO"]]
        self.assertEqual(find_itinerary(tickets),
                         ["JFK", "ATL", "JFK", "SFO", "ATL", "SFO"])

    def test_example_3_city_visited_twice(self):
        tickets = [["JFK", "BOS"], ["BOS", "DEN"], ["DEN", "BOS"], ["BOS", "LAX"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "BOS", "DEN", "BOS", "LAX"])

    def test_example_4_smallest_city_is_a_dead_end(self):
        tickets = [["JFK", "KUL"], ["JFK", "NRT"], ["NRT", "JFK"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "NRT", "JFK", "KUL"])


class FixedStartTest(unittest.TestCase):
    def test_no_tickets(self):
        self.assertEqual(find_itinerary([]), ["JFK"])
        self.assertEqual(find_itinerary([], "SFO"), ["SFO"])

    def test_one_ticket_and_custom_start(self):
        self.assertEqual(find_itinerary([("SFO", "JFK")], "SFO"), ["SFO", "JFK"])

    def test_repeated_tickets_are_all_used(self):
        tickets = [["JFK", "A"], ["A", "JFK"], ["JFK", "A"], ["A", "JFK"], ["JFK", "A"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "A", "JFK", "A", "JFK", "A"])

    def test_same_city_ticket(self):
        self.assertEqual(find_itinerary([["JFK", "A"], ["JFK", "JFK"]]),
                         ["JFK", "JFK", "A"])

    def test_order_is_airport_by_airport_when_lengths_differ(self):
        # Joined strings would prefer JFK AB JFK A JFK ("JFKABJFK..." < "JFKAJFK...").
        tickets = [["JFK", "A"], ["A", "JFK"], ["JFK", "AB"], ["AB", "JFK"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "A", "JFK", "AB", "JFK"])

    def test_order_is_case_sensitive(self):
        tickets = [["JFK", "a"], ["a", "JFK"], ["JFK", "B"], ["B", "JFK"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "B", "JFK", "a", "JFK"])

    def test_input_is_not_changed(self):
        tickets = [["JFK", "NRT"], ["JFK", "KUL"], ["NRT", "JFK"]]
        before = copy.deepcopy(tickets)
        find_itinerary(tickets)
        find_itinerary_any_start(tickets)
        self.assertEqual(tickets, before)

    def test_long_route(self):
        size = 50_000
        names = ["JFK"] + [f"C{i:06d}" for i in range(size)]
        tickets = [[names[i], names[i + 1]] for i in range(size)]
        random.Random(1).shuffle(tickets)
        self.assertEqual(find_itinerary(tickets), names)
        self.assertEqual(find_itinerary_any_start(tickets), names)


class NoTripTest(unittest.TestCase):
    def test_impossible_piles(self):
        cases = {
            "start has no departure": [["A", "B"]],
            "start is the last city": [["A", "JFK"]],
            "two dead ends": [["JFK", "A"], ["JFK", "B"]],
            "two extra departures at start": [["JFK", "A"], ["JFK", "A"]],
            "separate loop": [["JFK", "A"], ["B", "C"], ["C", "B"]],
            "loop that never meets the start": [["A", "B"], ["B", "A"]],
            "start inside an open trip": [["A", "JFK"], ["JFK", "B"]],
        }
        for name, tickets in cases.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    find_itinerary(tickets)

    def test_malformed_input(self):
        bad = [["JFK"], ["JFK", "A", "B"], "AB", ["JFK", ""], ["", "JFK"],
               ["JFK", 7], [None, "JFK"], None]
        for ticket in bad:
            with self.subTest(ticket=ticket):
                with self.assertRaises(ValueError):
                    find_itinerary([ticket])
                with self.assertRaises(ValueError):
                    find_itinerary_any_start([ticket])
        for start in ("", None, 3):
            with self.subTest(start=start):
                with self.assertRaises(ValueError):
                    find_itinerary([], start)


class AnyStartTest(unittest.TestCase):
    def test_no_tickets(self):
        self.assertEqual(find_itinerary_any_start([]), [])

    def test_open_trip_has_one_origin(self):
        tickets = [["B", "A"], ["Z", "B"], ["A", "C"]]
        self.assertEqual(find_itinerary_any_start(tickets), ["Z", "B", "A", "C"])

    def test_origin_that_also_has_an_arrival(self):
        tickets = [["M", "A"], ["A", "M"], ["M", "B"]]
        self.assertEqual(find_itinerary_any_start(tickets), ["M", "A", "M", "B"])

    def test_closed_trip_takes_smallest_origin(self):
        tickets = [["JFK", "SFO"], ["SFO", "ATL"], ["ATL", "JFK"]]
        self.assertEqual(find_itinerary_any_start(tickets), ["ATL", "JFK", "SFO", "ATL"])

    def test_impossible_piles(self):
        for tickets in ([["A", "B"], ["C", "D"]],
                        [["A", "B"], ["A", "C"]],
                        [["A", "B"], ["B", "A"], ["C", "D"], ["D", "C"]]):
            with self.subTest(tickets=tickets):
                with self.assertRaises(ValueError):
                    find_itinerary_any_start(tickets)


class RandomizedTest(unittest.TestCase):
    def check(self, tickets, cities):
        trips = all_trips(tickets, "JFK")
        expected = min(trips) if trips else "ValueError"
        self.assertEqual(result_or_error(find_itinerary, tickets), expected, tickets)
        every = [trip for city in cities for trip in all_trips(tickets, city)]
        expected = min(every) if every else "ValueError"
        self.assertEqual(result_or_error(find_itinerary_any_start, tickets),
                         expected, tickets)

    def test_source_limits(self):
        # 300 tickets with three-letter codes. Check the trip without a reference answer.
        rng = random.Random(139)
        codes = ["JFK"] + ["".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
                           for _ in range(12)]
        for _ in range(20):
            walk = ["JFK"]
            while len(walk) < 301:
                walk.append(rng.choice([c for c in codes if c != walk[-1]]))
            tickets = [list(pair) for pair in zip(walk, walk[1:])]
            rng.shuffle(tickets)
            route = find_itinerary(tickets)
            self.assertEqual(route[0], "JFK")
            self.assertEqual(sorted(zip(route, route[1:])), sorted(map(tuple, tickets)))
            self.assertLessEqual(route, walk)

    def test_piles_from_a_real_walk(self):
        rng = random.Random(332)
        for _ in range(1500):
            cities = ["JFK", "A", "B", "Z", "K"][:rng.randint(2, 5)]
            walk = ["JFK"] + [rng.choice(cities) for _ in range(rng.randint(1, 7))]
            tickets = [list(pair) for pair in zip(walk, walk[1:])]
            rng.shuffle(tickets)
            self.check(tickets, cities)

    def test_arbitrary_piles(self):
        rng = random.Random(8)
        for _ in range(1500):
            cities = ["JFK", "A", "B", "Z"][:rng.randint(2, 4)]
            tickets = [[rng.choice(cities), rng.choice(cities)]
                       for _ in range(rng.randint(1, 5))]
            self.check(tickets, cities)


def recursive_form(tickets, start="JFK"):
    """The recursive form from solution.md, for piles that have a valid trip."""
    unused = defaultdict(list)
    for origin, destination in sorted(tickets, reverse=True):
        unused[origin].append(destination)
    route = []

    def visit(city):
        while unused[city]:
            visit(unused[city].pop())
        route.append(city)

    visit(start)
    return route[::-1]


class AdversarialTest(unittest.TestCase):
    def test_pile_that_defeats_backtracking(self):
        # Each stage has two round trips and one ticket onward. The onward city
        # sorts first, so trying the smallest ticket first leaves too early.
        names = ["JFK"] + [f"C{i:03d}" for i in range(1, 61)]
        tickets, expected = [], ["JFK"]
        for i, (here, onward) in enumerate(zip(names, names[1:])):
            x, y = f"X{i:03d}", f"Y{i:03d}"
            tickets += [[here, onward], [here, y], [y, here], [here, x], [x, here]]
            expected += [x, here, y, here, onward]
        self.assertEqual(find_itinerary(tickets), expected)

    def test_recursive_form_agrees(self):
        rng = random.Random(500)
        for _ in range(500):
            cities = ["JFK", "A", "B", "Z", "K"][:rng.randint(1, 5)]
            walk = ["JFK"] + [rng.choice(cities) for _ in range(rng.randint(0, 30))]
            tickets = [list(pair) for pair in zip(walk, walk[1:])]
            rng.shuffle(tickets)
            self.assertEqual(find_itinerary(tickets), recursive_form(tickets))

    def test_many_copies_of_one_round_trip(self):
        tickets = [["JFK", "A"], ["A", "JFK"]] * 20_000 + [["JFK", "JFK"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "A"] * 20_000 + ["JFK", "JFK"])

    def test_dead_end_and_non_ascii_names(self):
        tickets = [["JFK", "\u00c5"], ["JFK", "\u4eac"], ["\u4eac", "JFK"]]
        self.assertEqual(find_itinerary(tickets), ["JFK", "\u4eac", "JFK", "\u00c5"])
        self.assertEqual(find_itinerary_any_start(tickets),
                         ["JFK", "\u4eac", "JFK", "\u00c5"])

class ShapeTest(unittest.TestCase):
    def test_lists_and_tuples_in_one_pile(self):
        tickets = [["JFK", "SFO"], ("JFK", "ATL"), ("SFO", "ATL"), ["ATL", "JFK"], ("ATL", "SFO")]
        self.assertEqual(find_itinerary(tickets), ["JFK", "ATL", "JFK", "SFO", "ATL", "SFO"])
        self.assertEqual(find_itinerary_any_start(tickets),
                         ["JFK", "ATL", "JFK", "SFO", "ATL", "SFO"])

    def test_dead_end_deep_inside_nested_loops(self):
        # The smallest destination of each hub leads to the next hub, and no ticket leads back.
        # It must come after the loop, although it sorts first.
        hubs = ["JFK"] + [f"B{i:02d}" for i in range(40)]
        tickets, expected = [], ["JFK"]
        for here, onward in zip(hubs, hubs[1:]):
            loop = [here, f"Q{here}", f"P{here}", here]
            tickets += [list(pair) for pair in zip(loop, loop[1:])] + [[here, onward]]
            expected += loop[1:] + [onward]
        random.Random(1390).shuffle(tickets)
        self.assertEqual(find_itinerary(tickets), expected)


if __name__ == "__main__":
    unittest.main()
