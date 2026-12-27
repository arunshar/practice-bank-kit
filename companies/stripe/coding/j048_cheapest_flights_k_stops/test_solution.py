import random
import unittest

from solution import (
    cheapest_price_by_code,
    cheapest_route,
    find_cheapest_price,
    price_with_exact_stops,
    prices_by_stop_limit,
)

EXAMPLE_1 = [(0, 1, 100), (1, 2, 100), (2, 3, 100), (0, 3, 500), (1, 3, 300)]
EXAMPLE_2 = [(0, 1, 5), (0, 2, 1), (2, 1, 1), (1, 3, 1)]
EXAMPLE_3 = [(0, 1, 10), (2, 1, 10)]


def all_routes(flights, src, dst, max_flights):
    """List (price, flights used, airports) for every route, repeats allowed."""
    found = []
    level = [(0, [src])]
    for used in range(max_flights + 1):
        found += [(p, used, r) for p, r in level if r[-1] == dst]
        level = [
            (p + price, r + [b])
            for p, r in level
            for a, b, price in flights
            if a == r[-1]
        ]
    return found


def coded(flights):
    return [("A%d" % a, "A%d" % b, p) for a, b, p in flights]


class ExampleTests(unittest.TestCase):
    def check(self, n, flights, src, dst, expected):
        for k, price in expected.items():
            with self.subTest(k=k):
                self.assertEqual(find_cheapest_price(n, flights, src, dst, k), price)
                self.assertEqual(
                    cheapest_price_by_code(coded(flights), "A%d" % src, "A%d" % dst, k),
                    price,
                )

    def test_example_1(self):
        self.check(4, EXAMPLE_1, 0, 3, {0: 500, 1: 400, 2: 300})

    def test_example_2(self):
        self.check(4, EXAMPLE_2, 0, 3, {0: -1, 1: 6, 2: 3})

    def test_example_3(self):
        self.check(3, EXAMPLE_3, 0, 2, {5: -1})

    def test_variant_examples(self):
        self.assertEqual(cheapest_route(4, EXAMPLE_1, 0, 3, 1), (400, [0, 1, 3]))
        self.assertEqual(cheapest_route(4, EXAMPLE_2, 0, 3, 1), (6, [0, 1, 3]))
        self.assertEqual(cheapest_route(4, EXAMPLE_2, 0, 3, 2), (3, [0, 2, 1, 3]))
        self.assertEqual(cheapest_route(3, EXAMPLE_3, 0, 2, 5), (-1, []))
        self.assertEqual(prices_by_stop_limit(4, EXAMPLE_1, 0, 3, 3), [500, 400, 300, 300])
        self.assertEqual(price_with_exact_stops(4, EXAMPLE_1, 0, 3, 3), -1)


class EdgeTests(unittest.TestCase):
    def test_flight_order_does_not_matter(self):
        for flights in (EXAMPLE_1, EXAMPLE_1[::-1]):
            self.assertEqual(find_cheapest_price(4, flights, 0, 3, 0), 500)
            self.assertEqual(find_cheapest_price(4, flights, 0, 3, 1), 400)

    def test_same_start_and_goal(self):
        self.assertEqual(find_cheapest_price(1, [], 0, 0, 0), 0)
        self.assertEqual(find_cheapest_price(2, [(0, 1, 4), (1, 0, 4)], 0, 0, 3), 0)
        self.assertEqual(cheapest_route(2, [(0, 1, 4), (1, 0, 4)], 1, 1, 3), (0, [1]))
        self.assertEqual(prices_by_stop_limit(1, [], 0, 0, 2), [0, 0, 0])
        self.assertEqual(cheapest_price_by_code([], "SFO", "SFO", 0), 0)

    def test_no_flights(self):
        self.assertEqual(find_cheapest_price(2, [], 0, 1, 3), -1)
        self.assertEqual(prices_by_stop_limit(2, [], 0, 1, 2), [-1, -1, -1])
        self.assertEqual(cheapest_price_by_code([], "SFO", "JFK", 3), -1)

    def test_repeated_flights_use_the_cheapest(self):
        flights = [(0, 1, 9), (0, 1, 4), (0, 1, 7)]
        self.assertEqual(find_cheapest_price(2, flights, 0, 1, 0), 4)
        self.assertEqual(cheapest_route(2, flights, 0, 1, 0), (4, [0, 1]))

    def test_zero_price_and_self_flight(self):
        flights = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 2, 0)]
        self.assertEqual(find_cheapest_price(3, flights, 0, 2, 0), -1)
        self.assertEqual(find_cheapest_price(3, flights, 0, 2, 1), 0)
        self.assertEqual(cheapest_route(3, flights, 0, 2, 9), (0, [0, 1, 2]))
        self.assertEqual(price_with_exact_stops(3, flights, 0, 2, 2), 0)

    def test_route_ties(self):
        # The direct flight and the two-flight routes all cost 4.
        flights = [(0, 2, 2), (2, 3, 2), (0, 1, 2), (1, 3, 2), (0, 3, 4)]
        self.assertEqual(cheapest_route(4, flights, 0, 3, 2), (4, [0, 3]))
        # Without the direct flight, the smaller airport list wins.
        self.assertEqual(cheapest_route(4, flights[:4], 0, 3, 2), (4, [0, 1, 3]))

    def test_exact_stops(self):
        loop = [(0, 1, 3), (1, 0, 2)]
        self.assertEqual(price_with_exact_stops(2, loop, 0, 0, 0), -1)
        self.assertEqual(price_with_exact_stops(2, loop, 0, 0, 1), 5)
        self.assertEqual(price_with_exact_stops(2, loop, 0, 1, 0), 3)
        self.assertEqual(price_with_exact_stops(2, loop, 0, 1, 1), -1)
        self.assertEqual(price_with_exact_stops(2, loop, 0, 1, 2), 8)

    def test_codes_are_exact_text(self):
        flights = [("SFO", "ORD", 90), ("ord", "JFK", 80), ("ORD", "JFK", 120)]
        self.assertEqual(cheapest_price_by_code(flights, "SFO", "JFK", 1), 210)
        self.assertEqual(cheapest_price_by_code(flights, "sfo", "JFK", 1), -1)

    def test_huge_limit(self):
        self.assertEqual(find_cheapest_price(4, EXAMPLE_1, 0, 3, 10**9), 300)
        self.assertEqual(cheapest_route(4, EXAMPLE_1, 0, 3, 10**9), (300, [0, 1, 2, 3]))
        self.assertEqual(cheapest_price_by_code(coded(EXAMPLE_1), "A0", "A3", 10**9), 300)

    def test_long_chain_and_exact_limit(self):
        n = 1200
        chain = [(i, i + 1, 1) for i in range(n - 1)]
        self.assertEqual(find_cheapest_price(n, chain, 0, n - 1, n - 2), n - 1)
        self.assertEqual(find_cheapest_price(n, chain, 0, n - 1, n - 3), -1)
        self.assertEqual(cheapest_route(n, chain, 0, n - 1, n), (n - 1, list(range(n))))
        self.assertEqual(
            cheapest_price_by_code(coded(chain), "A0", "A%d" % (n - 1), n - 2), n - 1
        )

    def test_prices_too_large_for_a_float(self):
        big = 10**400
        flights = [(2, 1, big), (0, 1, big), (1, 3, big + 1), (0, 3, 2 * big + 2), (2, 3, 1)]
        self.assertEqual(find_cheapest_price(4, flights, 0, 3, 0), 2 * big + 2)
        self.assertEqual(find_cheapest_price(4, flights, 0, 3, 1), 2 * big + 1)
        self.assertEqual(cheapest_route(4, flights, 0, 3, 1), (2 * big + 1, [0, 1, 3]))
        self.assertEqual(price_with_exact_stops(4, flights, 0, 3, 1), 2 * big + 1)
        self.assertEqual(cheapest_price_by_code(coded(flights), "A0", "A3", 1), 2 * big + 1)

    def test_cheap_arrival_with_too_many_flights_repeats(self):
        # Airport 3 is reached at prices 9, 5 and 3 with 1, 2 and 3 flights.
        flights = [(0, 3, 9), (0, 1, 1), (1, 3, 4), (1, 2, 1), (2, 3, 1), (3, 4, 1)]
        want = [-1, 10, 6, 4, 4]
        self.assertEqual(prices_by_stop_limit(5, flights, 0, 4, 4), want)
        for k, price in enumerate(want):
            self.assertEqual(find_cheapest_price(5, flights, 0, 4, k), price)
            self.assertEqual(cheapest_price_by_code(coded(flights), "A0", "A4", k), price)

    def test_input_is_not_changed(self):
        flights = list(EXAMPLE_1)
        cheapest_route(4, flights, 0, 3, 2)
        self.assertEqual(flights, EXAMPLE_1)


class BadInputTests(unittest.TestCase):
    NUMBERED = (
        find_cheapest_price,
        cheapest_route,
        prices_by_stop_limit,
        price_with_exact_stops,
    )

    def test_numbered_functions(self):
        bad_calls = [
            (0, [], 0, 0, 0),
            (2, [], -1, 1, 0),
            (2, [], 0, -1, 0),
            (2, [], 0, 2, 0),
            (2, [], 2, 0, 0),
            (2, [], 0, 1, -1),
            (2, [], 0, 1, 1.0),
            (2, [], False, 1, 1),
            (2, [(0, -1, 5)], 0, 1, 1),
            (2, [(-1, 1, 5)], 0, 1, 1),
            (2, [(0, 2, 5)], 0, 1, 1),
            (2, [(0, 1, -5)], 0, 1, 1),
            (2, [(0, 1, 2.5)], 0, 1, 1),
            (2, [(0, 1, True)], 0, 1, 1),
            (2, [(0, 1)], 0, 1, 1),
            (2, [5], 0, 1, 1),
        ]
        for function in self.NUMBERED:
            for args in bad_calls:
                with self.subTest(function=function.__name__, args=args):
                    with self.assertRaises(ValueError):
                        function(*args)

    def test_codes(self):
        for args in [
            ([], "", "JFK", 0),
            ([], "SFO", 7, 0),
            ([], "SFO", "JFK", -1),
            ([("SFO", "", 5)], "SFO", "JFK", 0),
            ([("SFO", "JFK", -5)], "SFO", "JFK", 0),
            ([("SFO", "JFK")], "SFO", "JFK", 0),
        ]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    cheapest_price_by_code(*args)


class RandomTests(unittest.TestCase):
    def test_against_every_route(self):
        rng = random.Random(48)
        for _ in range(1500):
            n = rng.randint(1, 5)
            top = rng.choice([2, 20])  # small prices create many ties
            flights = [
                (rng.randrange(n), rng.randrange(n), rng.randint(0, top))
                for _ in range(rng.randint(0, 9))
            ]
            src, dst, k = rng.randrange(n), rng.randrange(n), rng.randint(0, 4)
            routes = all_routes(flights, src, dst, k + 1)
            price, _, route = min(routes, default=(-1, 0, []))
            args = (n, flights, src, dst, k)
            with self.subTest(args=args):
                self.assertEqual(find_cheapest_price(*args), price)
                self.assertEqual(cheapest_route(*args), (price, route))
                self.assertEqual(
                    cheapest_price_by_code(coded(flights), "A%d" % src, "A%d" % dst, k),
                    price,
                )
                self.assertEqual(
                    prices_by_stop_limit(*args),
                    [
                        min((p for p, used, _ in routes if used <= limit + 1), default=-1)
                        for limit in range(k + 1)
                    ],
                )
                self.assertEqual(
                    price_with_exact_stops(*args),
                    min((p for p, used, _ in routes if used == k + 1), default=-1),
                )


if __name__ == "__main__":
    unittest.main()
