"""Tests for l051. They import only from solution."""
import random
import unittest

from solution import (UNREACHABLE, critical_route_counts, landing_distance,
                      nearest_supply_distances, solve_text, supply_directions,
                      weighted_supply_distances)

INF = float("inf")

SOURCE_TEXT = "6 5 2\n1 5\n0 1\n1 2\n2 3\n3 4\n4 5\n"
SOURCE_ROUTES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)]
SPLIT_ROUTES = [(0, 1), (1, 2), (3, 4)]
RETREAT_ROUTES = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3), (5, 6)]


def all_pairs(n, weighted):
    """Brute force: Floyd-Warshall over (u, v, length)."""
    d = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for u, v, w in weighted:
        d[u][v] = min(d[u][v], w)
        d[v][u] = min(d[v][u], w)
    for mid in range(n):
        for i in range(n):
            for j in range(n):
                d[i][j] = min(d[i][j], d[i][mid] + d[mid][j])
    return d


def brute_distances(n, weighted, supplies):
    d = all_pairs(n, weighted)
    result = []
    for i in range(n):
        best = min((d[i][s] for s in supplies), default=INF)
        result.append(-1 if best == INF else best)
    return result


def connected(n, routes, a, b):
    seen, todo = {a}, [a]
    while todo:
        here = todo.pop()
        for u, v in routes:
            for x, y in ((u, v), (v, u)):
                if x == here and y not in seen:
                    seen.add(y)
                    todo.append(y)
    return b in seen


def brute_critical(n, routes, a, b):
    """Remove each route in turn and check whether the pair falls apart."""
    if not connected(n, routes, a, b):
        return -1
    return sum(not connected(n, routes[:i] + routes[i + 1:], a, b)
               for i in range(len(routes)))


def random_routes(rng, n, simple=True):
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    chosen = rng.sample(pairs, rng.randint(0, min(len(pairs), n + 2)))
    routes = [p if rng.random() < 0.5 else (p[1], p[0]) for p in chosen]
    if not simple:
        routes += [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 2))]
        rng.shuffle(routes)
    return routes


class ExampleTests(unittest.TestCase):
    def test_source_example_text(self):
        self.assertEqual(solve_text(SOURCE_TEXT), "1 0 1 2 1 0")

    def test_source_example_function(self):
        self.assertEqual(nearest_supply_distances(6, SOURCE_ROUTES, [1, 5]),
                         [1, 0, 1, 2, 1, 0])

    def test_example_2(self):
        self.assertEqual(solve_text("5 3 1\n0\n0 1\n1 2\n3 4\n"), "0 1 2 -1 -1")

    def test_example_3(self):
        self.assertEqual(landing_distance(6, SOURCE_ROUTES, [1, 5], 3), 2)
        self.assertEqual(landing_distance(5, SPLIT_ROUTES, [0], 4), -1)

    def test_critical_example(self):
        queries = [(0, 1), (0, 4), (1, 6), (6, 6), (0, 7)]
        self.assertEqual(critical_route_counts(8, RETREAT_ROUTES, queries),
                         [0, 1, 2, 0, -1])


class EdgeCaseTests(unittest.TestCase):
    def test_single_location(self):
        self.assertEqual(nearest_supply_distances(1, [], [0]), [0])
        self.assertEqual(landing_distance(1, [], [0], 0), 0)
        self.assertEqual(supply_directions(1, [], [0]), [(0, 0)])
        self.assertEqual(critical_route_counts(1, [], [(0, 0)]), [0])
        self.assertEqual(solve_text("1 0 1\n0\n"), "0")

    def test_no_supplies(self):
        self.assertEqual(nearest_supply_distances(3, [(0, 1)], []), [-1, -1, -1])
        self.assertEqual(landing_distance(3, [(0, 1)], [], 0), -1)
        self.assertEqual(supply_directions(3, [(0, 1)], []), [None] * 3)
        self.assertEqual(weighted_supply_distances(2, [(0, 1, 4)], []), [-1, -1])
        self.assertEqual(solve_text("2 1 0\n\n0 1\n"), "-1 -1")

    def test_all_supplies(self):
        self.assertEqual(nearest_supply_distances(3, [(0, 1), (1, 2)], [2, 0, 1]), [0, 0, 0])

    def test_unreachable_constant(self):
        self.assertEqual(UNREACHABLE, -1)

    def test_repeated_supplies_routes_and_loops(self):
        routes = [(0, 1), (1, 0), (1, 1), (1, 2), (0, 0)]
        self.assertEqual(nearest_supply_distances(3, routes, [0, 0]), [0, 1, 2])

    def test_landing_on_a_supply(self):
        self.assertEqual(landing_distance(6, SOURCE_ROUTES, [1, 5], 5), 0)

    def test_landing_prefers_the_closer_supply(self):
        # Supply 1 is listed first, but supply 4 is closer to location 3.
        self.assertEqual(landing_distance(5, SOURCE_ROUTES[:4], [1, 4], 3), 1)

    def test_routes_work_in_both_directions(self):
        self.assertEqual(nearest_supply_distances(3, [(1, 0), (2, 1)], [0]), [0, 1, 2])
        self.assertEqual(nearest_supply_distances(3, [(1, 0), (2, 1)], [2]), [2, 1, 0])

    def test_inputs_are_unchanged(self):
        routes, supplies = [(0, 1), (1, 2)], [2, 0]
        nearest_supply_distances(3, routes, supplies)
        supply_directions(3, routes, supplies)
        landing_distance(3, routes, supplies, 1)
        critical_route_counts(3, routes, [(0, 2)])
        self.assertEqual((routes, supplies), ([(0, 1), (1, 2)], [2, 0]))


class DirectionTests(unittest.TestCase):
    def test_tie_goes_to_smallest_supply(self):
        # Location 1 lies between supplies 0 and 2.
        self.assertEqual(supply_directions(3, [(2, 1), (1, 0)], [2, 0]),
                         [(0, 0), (0, 0), (2, 2)])

    def test_small_supply_wins_over_small_next_stop(self):
        # From 5, neighbour 1 leads to supply 4 and neighbour 3 to supply 0.
        routes = [(5, 1), (1, 4), (5, 3), (3, 0)]
        self.assertEqual(supply_directions(6, routes, [4, 0])[5], (0, 3))

    def test_tie_between_next_stops(self):
        routes = [(3, 2), (3, 1), (2, 0), (1, 0)]
        self.assertEqual(supply_directions(4, routes, [0])[3], (0, 1))

    def test_unreachable_is_none(self):
        self.assertEqual(supply_directions(5, SPLIT_ROUTES, [0]),
                         [(0, 0), (0, 0), (0, 1), None, None])


class WeightedTests(unittest.TestCase):
    def test_longer_chain_can_be_shorter(self):
        routes = [(0, 1, 10), (0, 2, 1), (2, 3, 1), (3, 1, 1)]
        self.assertEqual(weighted_supply_distances(4, routes, [0]), [0, 3, 1, 2])

    def test_zero_length(self):
        self.assertEqual(weighted_supply_distances(3, [(0, 1, 0), (1, 2, 5)], [0]), [0, 0, 5])

    def test_parallel_routes_use_the_shorter(self):
        self.assertEqual(weighted_supply_distances(2, [(0, 1, 7), (1, 0, 3)], [0]), [0, 3])

    def test_bad_length(self):
        for length in (-1, 1.5, True, "2"):
            with self.subTest(length=length), self.assertRaises(ValueError):
                weighted_supply_distances(2, [(0, 1, length)], [0])


class CriticalRouteTests(unittest.TestCase):
    def test_second_copy_is_a_backup(self):
        self.assertEqual(critical_route_counts(2, [(0, 1)], [(0, 1)]), [1])
        self.assertEqual(critical_route_counts(2, [(0, 1), (1, 0)], [(0, 1)]), [0])

    def test_self_loop_is_ignored(self):
        self.assertEqual(critical_route_counts(2, [(0, 0), (0, 1), (1, 1)], [(1, 0)]), [1])

    def test_star(self):
        self.assertEqual(critical_route_counts(4, [(0, 1), (0, 2), (0, 3)],
                                               [(1, 2), (0, 3), (3, 1)]), [2, 1, 2])

    def test_no_queries(self):
        self.assertEqual(critical_route_counts(3, [(0, 1)], []), [])


class BadInputTests(unittest.TestCase):
    def test_bad_size(self):
        for n in (0, -1, 2.0, True):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    nearest_supply_distances(n, [], [])
                with self.assertRaises(ValueError):
                    weighted_supply_distances(n, [], [])
                with self.assertRaises(ValueError):
                    critical_route_counts(n, [], [])

    def test_bad_labels(self):
        for bad in (-1, 3, 1.0, True, "1"):
            calls = [
                lambda: nearest_supply_distances(3, [(0, bad)], [0]),
                lambda: nearest_supply_distances(3, [(bad, 0)], [0]),
                lambda: nearest_supply_distances(3, [], [bad]),
                lambda: landing_distance(3, [], [0], bad),
                lambda: landing_distance(3, [], [0, bad], 0),
                lambda: landing_distance(3, [(0, bad)], [0], 0),
                lambda: supply_directions(3, [], [bad]),
                lambda: weighted_supply_distances(3, [(0, bad, 1)], [0]),
                lambda: weighted_supply_distances(3, [(bad, 0, 1)], [0]),
                lambda: weighted_supply_distances(3, [], [bad]),
                lambda: critical_route_counts(3, [(0, bad)], []),
                lambda: critical_route_counts(3, [], [(0, bad)]),
                lambda: critical_route_counts(3, [], [(bad, 0)]),
            ]
            for i, call in enumerate(calls):
                with self.subTest(bad=bad, call=i), self.assertRaises(ValueError):
                    call()

    def test_bad_text(self):
        texts = ["", "3 0", "2 1 1\n0\n0", "2 1 1\n0\n0 1 1", "2 1 1\n0\n0 2",
                 "2 1 1\n-1\n0 1", "2 1 1\n0\n0 x", "0 0 0", "2 0 1\n+1",
                 "2 0 1\n\u0661", "11 0 1\n1_0"]
        for text in texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)

    def test_text_layout_does_not_matter(self):
        self.assertEqual(solve_text("  2 1 1 0\n\n0   1  "), "0 1")


class RandomTests(unittest.TestCase):
    def test_distances_and_directions(self):
        rng = random.Random(51)
        for _ in range(400):
            n = rng.randint(1, 9)
            routes = random_routes(rng, n, simple=rng.random() < 0.7)
            supplies = rng.sample(range(n), rng.randint(0, min(n, 3)))
            unit = [(u, v, 1) for u, v in routes]
            want = brute_distances(n, unit, supplies)
            self.assertEqual(nearest_supply_distances(n, routes, supplies), want)
            self.assertEqual(weighted_supply_distances(n, unit, supplies), want)
            for i in range(n):
                self.assertEqual(landing_distance(n, routes, supplies, i), want[i])
            d = all_pairs(n, unit)
            plan = []
            for i in range(n):
                if want[i] == -1:
                    plan.append(None)
                elif want[i] == 0:
                    plan.append((i, i))
                else:
                    s = min(s for s in supplies if d[i][s] == want[i])
                    plan.append((s, min(j for j in range(n)
                                        if d[i][j] == 1 and d[j][s] == want[i] - 1)))
            self.assertEqual(supply_directions(n, routes, supplies), plan)
            text = "\n".join([f"{n} {len(routes)} {len(supplies)}",
                              " ".join(map(str, supplies))]
                             + [f"{u} {v}" for u, v in routes])
            self.assertEqual(solve_text(text), " ".join(map(str, want)))

    def test_weighted(self):
        rng = random.Random(52)
        for _ in range(400):
            n = rng.randint(1, 9)
            routes = [(u, v, rng.randint(0, 6))
                      for u, v in random_routes(rng, n, simple=False)]
            supplies = rng.sample(range(n), rng.randint(0, min(n, 3)))
            self.assertEqual(weighted_supply_distances(n, routes, supplies),
                             brute_distances(n, routes, supplies))

    def test_critical_routes(self):
        rng = random.Random(53)
        for _ in range(250):
            n = rng.randint(1, 9)
            routes = random_routes(rng, n, simple=rng.random() < 0.6)
            queries = [(a, b) for a in range(n) for b in range(n)]
            want = [brute_critical(n, routes, a, b) for a, b in queries]
            self.assertEqual(critical_route_counts(n, routes, queries), want)


class LargeTests(unittest.TestCase):
    def test_long_chain(self):
        n = 200_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(nearest_supply_distances(n, chain, [0]), list(range(n)))
        self.assertEqual(landing_distance(n, chain, [0], n - 1), n - 1)

    def test_deep_critical_chain(self):
        n = 50_000
        chain = [(i, i + 1) for i in range(n - 1)]
        rng = random.Random(54)
        queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(5_000)]
        self.assertEqual(critical_route_counts(n, chain, queries),
                         [abs(a - b) for a, b in queries])

    def test_many_supplies(self):
        # A search per supply would need billions of steps here.
        n = 100_000
        chain = [(i, i + 1) for i in range(n - 1)]
        supplies = list(range(0, n, 2))
        self.assertEqual(nearest_supply_distances(n, chain, supplies),
                         [i % 2 for i in range(n)])


class AdversarialTests(unittest.TestCase):
    def test_cycles_that_share_one_location_have_no_critical_route(self):
        # Removing location 2 splits the map, but removing any one route does not.
        routes = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 2)]
        queries = [(a, b) for a in range(5) for b in range(5)]
        self.assertEqual(critical_route_counts(5, routes, queries), [0] * 25)

    def test_critical_counts_at_every_depth_gap(self):
        # Two arms of length 33 from location 0 cross every power of two up to 32.
        arm = 33
        routes = [(0, 1), (0, arm + 1)]
        routes += [(i, i + 1) for i in range(1, arm)]
        routes += [(i, i + 1) for i in range(arm + 1, 2 * arm)]
        n = 2 * arm + 1
        place = [0] + list(range(1, arm + 1)) + [-i for i in range(1, arm + 1)]
        queries = [(a, b) for a in range(n) for b in range(n)]
        self.assertEqual(critical_route_counts(n, routes, queries),
                         [abs(place[a] - place[b]) for a, b in queries])

    def test_text_rejects_digits_outside_ascii(self):
        # Superscript one, full-width one and Devanagari one.
        for digit in ("\u00b9", "\uff11", "\u0967"):
            with self.subTest(digit=digit), self.assertRaises(ValueError):
                solve_text(f"2 1 1\n0\n0 {digit}")

    def test_supply_behind_another_supply(self):
        # A supply must not pass on the label of a smaller supply next to it.
        self.assertEqual(supply_directions(3, [(0, 1), (1, 2)], [0, 1]),
                         [(0, 0), (1, 1), (1, 1)])


if __name__ == "__main__":
    unittest.main()
