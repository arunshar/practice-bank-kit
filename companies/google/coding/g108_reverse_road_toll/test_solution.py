import random
import unittest

from solution import min_toll_route, min_total_toll, min_wrong_way_moves, solve_text

SOURCE_TEXT = """5 4
0 1 5
2 1 3
2 3 4
4 3 7
0 4
"""
SOURCE_ROADS = [(0, 1, 5), (2, 1, 3), (2, 3, 4), (4, 3, 7)]


def relax_all(n, roads, s, t):
    """Brute force: relax every move n times."""
    inf = float("inf")
    moves = []
    for u, v, c in roads:
        moves += [(u, v, 0), (v, u, c)]
    best = [inf] * n
    best[s] = 0
    for _ in range(n):
        for a, b, price in moves:
            best[b] = min(best[b], best[a] + price)
    return -1 if best[t] == inf else best[t]


def trip_cost(roads, trip):
    """Cheapest price of driving exactly this list of junctions."""
    total = 0
    for a, b in zip(trip, trip[1:]):
        prices = [0 for u, v, _ in roads if (u, v) == (a, b)]
        prices += [c for u, v, c in roads if (v, u) == (a, b)]
        if not prices:
            raise AssertionError(f"no road joins {a} and {b}")
        total += min(prices)
    return total


class TollTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text(SOURCE_TEXT), 10)
        self.assertEqual(min_total_toll(5, SOURCE_ROADS, 0, 4), 10)
        self.assertEqual(min_toll_route(5, SOURCE_ROADS, 0, 4), (10, [0, 1, 2, 3, 4]))

    def test_unreachable(self):
        self.assertEqual(solve_text("3 1\n0 1 4\n0 2"), -1)
        self.assertIsNone(min_toll_route(3, [(0, 1, 4)], 0, 2))

    def test_free_detour_beats_direct_road(self):
        self.assertEqual(solve_text("3 3\n1 0 9\n1 2 0\n2 0 0\n0 1"), 0)

    def test_paid_detour_beats_direct_road(self):
        roads = [(1, 0, 10), (2, 0, 3), (1, 2, 3)]
        self.assertEqual(min_total_toll(3, roads, 0, 1), 6)

    def test_same_start_and_target(self):
        self.assertEqual(min_total_toll(1, [], 0, 0), 0)
        self.assertEqual(min_toll_route(3, [(0, 1, 4)], 2, 2), (0, [2]))
        self.assertEqual(min_wrong_way_moves(1, [], 0, 0), 0)

    def test_direction_matters(self):
        self.assertEqual(min_total_toll(2, [(0, 1, 7)], 0, 1), 0)
        self.assertEqual(min_total_toll(2, [(0, 1, 7)], 1, 0), 7)

    def test_parallel_opposite_and_self_roads(self):
        self.assertEqual(min_total_toll(2, [(1, 0, 8), (1, 0, 2), (1, 0, 5)], 0, 1), 2)
        self.assertEqual(min_total_toll(2, [(1, 0, 8), (0, 1, 2)], 0, 1), 0)
        self.assertEqual(min_total_toll(2, [(0, 0, 1), (1, 0, 3)], 0, 1), 3)

    def test_long_chain_and_large_total(self):
        n = 100_000
        roads = [(i + 1, i, 10**9) for i in range(n - 1)]
        expected = (n - 1) * 10**9
        self.assertEqual(min_total_toll(n, roads, 0, n - 1), expected)
        self.assertEqual(len(min_toll_route(n, roads, 0, n - 1)[1]), n)

    def test_bad_values(self):
        bad_calls = [
            (0, [], 0, 0),
            (2, [], -1, 0),
            (2, [], 0, -1),
            (2, [], 2, 0),
            (2, [], 0, 2),
            (2, [(-1, 0, 1)], 0, 1),
            (2, [(0, -1, 1)], 0, 1),
            (2, [(2, 0, 1)], 0, 1),
            (2, [(0, 2, 1)], 0, 1),
            (2, [(0, 1, -1)], 0, 1),
            (2, [(0, 1, 1.5)], 0, 1),
            (2, [(0, True, 1)], 0, 1),
        ]
        for call in bad_calls:
            with self.subTest(call=call), self.assertRaises(ValueError):
                min_total_toll(*call)
        with self.assertRaises(ValueError):
            min_wrong_way_moves(2, [(0, -1)], 0, 1)

    def test_bad_text(self):
        for text in [
            "",
            "2",
            "2 0\n0",
            "2 0\n0 1 1",
            "2 1\n0 1\n0 1",
            "2 1\n0 1 -3\n0 1",
            "2 1\n0 1 x\n0 1",
            "2 1\n0 1 \u0663\n0 1",
            "2 1\n0 1 +3\n0 1",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)

    def test_text_without_roads(self):
        self.assertEqual(solve_text("2 0\n0 1"), -1)

    def test_wrong_way_moves(self):
        self.assertEqual(min_wrong_way_moves(5, [(u, v) for u, v, _ in SOURCE_ROADS], 0, 4), 2)
        self.assertEqual(min_wrong_way_moves(3, [(0, 1)], 0, 2), -1)
        # The one-road trip goes the wrong way, and the longer trip is free.
        self.assertEqual(min_wrong_way_moves(4, [(3, 0), (0, 1), (1, 2), (2, 3)], 0, 3), 0)
        # The largest possible count is n - 1.
        self.assertEqual(min_wrong_way_moves(4, [(1, 0), (2, 1), (3, 2)], 0, 3), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(108)
        for _ in range(3000):
            n = rng.randint(1, 7)
            top = rng.choice([1, 5, 10**9])
            roads = [
                (rng.randrange(n), rng.randrange(n), rng.randint(0, top))
                for _ in range(rng.randint(0, 12))
            ]
            s, t = rng.randrange(n), rng.randrange(n)
            expected = relax_all(n, roads, s, t)
            self.assertEqual(min_total_toll(n, roads, s, t), expected, (n, roads, s, t))

            found = min_toll_route(n, roads, s, t)
            if expected == -1:
                self.assertIsNone(found)
            else:
                cost, trip = found
                self.assertEqual((cost, trip[0], trip[-1]), (expected, s, t))
                self.assertEqual(trip_cost(roads, trip), expected)

            pairs = [(u, v) for u, v, _ in roads]
            unit = [(u, v, 1) for u, v in pairs]
            self.assertEqual(min_wrong_way_moves(n, pairs, s, t), relax_all(n, unit, s, t))

    def test_target_first_seen_at_a_high_price(self):
        # Junction 1 is queued at 100 before the cheaper price of 2 is found.
        roads = [(1, 0, 100), (2, 0, 1), (1, 2, 1)]
        self.assertEqual(min_toll_route(3, roads, 0, 1), (2, [0, 2, 1]))

    def test_free_loop_and_many_out_of_date_entries(self):
        self.assertEqual(
            min_toll_route(3, [(1, 0, 0), (0, 1, 0), (2, 1, 0)], 0, 2), (0, [0, 1, 2])
        )
        # Every spoke offers a slightly cheaper price for the last junction.
        k = 500
        last = k + 1
        roads = []
        for i in range(1, k + 1):
            roads += [(i, 0, i), (last, i, 2 * (k - i))]
        self.assertEqual(min_total_toll(k + 2, roads, 0, last), k)


if __name__ == "__main__":
    unittest.main()
