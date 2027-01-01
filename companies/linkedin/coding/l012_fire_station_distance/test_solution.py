"""Tests for l012. Run with: practicebank test l012 --target solution"""
import copy
import random
import time
import unittest
from fractions import Fraction

from solution import (PriceTable, city_total, cost_grid, full_coverage_time,
                      nearest_station_distances, open_station, response_times, service_cost)

EXAMPLE_1 = [[0, -1, -1, -1], [-1, -2, -2, -1], [-1, -1, -1, 0]]
RESULT_1 = [[0, 1, 2, 2], [1, -2, -2, 1], [2, 2, 1, 0]]
EXAMPLE_2 = [[0, -2, -1], [-1, -2, -1], [-1, -1, -1]]
RESULT_2 = [[0, -2, 6], [1, -2, 5], [2, 3, 4]]
EXAMPLE_3 = [[0, -1, -2, -1]]
RESULT_3 = [[0, 1, -2, -1]]


def brute_force(city):
    """Relax every cell from its neighbours until nothing changes."""
    rows, cols = len(city), len(city[0]) if city else 0
    far = float("inf")
    best = {(r, c): 0 if city[r][c] == 0 else far
            for r in range(rows) for c in range(cols) if city[r][c] != -2}
    changed = True
    while changed:
        changed = False
        for (r, c), value in list(best.items()):
            for step in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if best.get(step, far) + 1 < value:
                    value = best[step] + 1
                    best[(r, c)] = value
                    changed = True
    return [[-2 if city[r][c] == -2 else -1 if best[(r, c)] == far else best[(r, c)]
             for c in range(cols)] for r in range(rows)]


def random_city(rng):
    rows, cols = rng.randint(1, 6), rng.randint(1, 6)
    weights = rng.choice([(1, 6, 3), (1, 12, 1), (3, 5, 2), (1, 5, 6)])
    return [rng.choices([0, -1, -2], weights, k=cols) for _ in range(rows)]


class DistanceTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(nearest_station_distances(EXAMPLE_1), RESULT_1)
        self.assertEqual(nearest_station_distances(EXAMPLE_2), RESULT_2)
        self.assertEqual(nearest_station_distances(EXAMPLE_3), RESULT_3)

    def test_empty_grids(self):
        self.assertEqual(nearest_station_distances([]), [])
        self.assertEqual(nearest_station_distances([[], []]), [[], []])

    def test_single_cells(self):
        for code in (0, -1, -2):
            self.assertEqual(nearest_station_distances([[code]]), [[code]])

    def test_no_station_leaves_homes_unreachable(self):
        self.assertEqual(nearest_station_distances([[-1, -2], [-1, -1]]), [[-1, -2], [-1, -1]])

    def test_all_stations(self):
        self.assertEqual(nearest_station_distances([[0, 0], [0, 0]]), [[0, 0], [0, 0]])

    def test_corner_contact_does_not_count(self):
        self.assertEqual(nearest_station_distances([[0, -2], [-2, -1]]), [[0, -2], [-2, -1]])
        self.assertEqual(nearest_station_distances([[0, -1], [-1, -1]]), [[0, 1], [1, 2]])

    def test_no_wrap_around_the_edges(self):
        self.assertEqual(nearest_station_distances([[0, -1, -1, -1]]), [[0, 1, 2, 3]])
        self.assertEqual(nearest_station_distances([[0], [-1], [-1], [-1]]), [[0], [1], [2], [3]])

    def test_equal_distance_from_two_stations(self):
        self.assertEqual(nearest_station_distances([[0, -1, -1, -1, 0]]), [[0, 1, 2, 1, 0]])

    def test_input_is_unchanged_and_rows_are_new(self):
        for city in (copy.deepcopy(EXAMPLE_1), [[-2, -2]]):
            before = copy.deepcopy(city)
            result = nearest_station_distances(city)
            result[0][0] = 99
            self.assertEqual(city, before)

    def test_bad_input(self):
        for city in ([[0, -1], [-1]], [[-1], [-1, 0]], [[1]], [[-3]], [[0, None]],
                     [["0"]], [[False]], [[-1.0]]):
            with self.subTest(city=city), self.assertRaises(ValueError):
                nearest_station_distances(city)

    def test_route_that_turns_up_and_down_again(self):
        city = [[0, -2, -1, -1, -1], [-1, -2, -1, -2, -1], [-1, -1, -1, -2, -1]]
        self.assertEqual(nearest_station_distances(city),
                         [[0, -2, 6, 7, 8], [1, -2, 5, -2, 9], [2, 3, 4, -2, 10]])

    def test_station_that_is_near_on_the_map_can_be_far_by_road(self):
        # The left station is two columns from the third cell, but a lake stands between them.
        self.assertEqual(nearest_station_distances([[0, -2, -1, -1, -1, 0]]), [[0, -2, 3, 2, 1, 0]])

    def test_rows_that_are_the_same_object(self):
        row = [0, -1, -1]
        result = nearest_station_distances([row] * 3)
        self.assertEqual(result, [[0, 1, 2]] * 3)
        result[0][1] = 9
        self.assertEqual((result[1], row), ([0, 1, 2], [0, -1, -1]))

    def test_long_winding_route(self):
        # Lakes on every second row leave one gap, at alternating ends.
        size = 101
        city = []
        for r in range(size):
            if r % 2 == 0:
                city.append([-1] * size)
            else:
                gap = size - 1 if r % 4 == 1 else 0
                city.append([-1 if c == gap else -2 for c in range(size)])
        city[0][0] = 0
        # 51 open rows of 100 steps each, plus 100 steps down.
        self.assertEqual(nearest_station_distances(city)[size - 1][size - 1], 51 * 100 + 100)

    def test_single_station_in_an_open_square(self):
        # Without lakes the distance is the sum of the row and column gaps.
        size = 60
        city = [[-1] * size for _ in range(size)]
        city[7][50] = 0
        self.assertEqual(nearest_station_distances(city),
                         [[abs(r - 7) + abs(c - 50) for c in range(size)] for r in range(size)])

    def test_lake_ring_seals_both_sides(self):
        ring = [[-1, -1, -1, -1, -1],
                [-1, -2, -2, -2, -1],
                [-1, -2, 0, -2, -1],
                [-1, -2, -2, -2, -1],
                [-1, -1, -1, -1, -1]]
        self.assertEqual(nearest_station_distances(ring), ring)
        self.assertEqual(full_coverage_time(ring), -1)
        self.assertEqual(open_station(nearest_station_distances(ring), 0, 0), 16)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(1500):
            city = random_city(rng)
            self.assertEqual(nearest_station_distances(city), brute_force(city), city)


class CoverageTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(full_coverage_time(EXAMPLE_1), 2)
        self.assertEqual(full_coverage_time(EXAMPLE_2), 6)
        self.assertEqual(full_coverage_time(EXAMPLE_3), -1)

    def test_no_homes(self):
        for city in ([], [[]], [[0]], [[-2]], [[-2, 0]]):
            with self.subTest(city=city):
                self.assertEqual(full_coverage_time(city), 0)

    def test_no_station(self):
        self.assertEqual(full_coverage_time([[-1]]), -1)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            full_coverage_time([[0, 5]])

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(500):
            city = random_city(rng)
            cells = [v for row in brute_force(city) for v in row]
            expected = -1 if -1 in cells else max(0, max(cells))
            self.assertEqual(full_coverage_time(city), expected, city)


class ResponseTimeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(response_times(EXAMPLE_1, 3), [[0, 3, 6, 6], [3, -2, -2, 3], [6, 6, 3, 0]])
        self.assertEqual(response_times(EXAMPLE_3, 5), [[0, 5, -2, -1]])

    def test_one_minute_per_step_gives_the_distances(self):
        self.assertEqual(response_times(EXAMPLE_2, 1), RESULT_2)

    def test_empty(self):
        self.assertEqual(response_times([], 2), [])

    def test_bad_input(self):
        for minutes in (0, -1, 1.5, True, None):
            with self.subTest(minutes=minutes), self.assertRaises(ValueError):
                response_times(EXAMPLE_1, minutes)
        with self.assertRaises(ValueError):
            response_times([[7]], 1)


class CostTests(unittest.TestCase):
    def setUp(self):
        self.table = PriceTable(200, 50, 20, 10, 270)

    def test_each_tier_boundary_and_the_cap(self):
        expected = {0: 100, 1: 160, 2: 200, 3: 220, 4: 240, 5: 260, 6: 270, 7: 270, 1000: 270}
        for distance, price in expected.items():
            with self.subTest(distance=distance):
                self.assertEqual(service_cost(distance, self.table), price)

    def test_rates_are_percentages_of_the_base(self):
        # A base of 100 would hide a fixed amount, so both bases are checked.
        for base in (100, 300, 1000):
            table = PriceTable(base, 50, 20, 10, 10 * base)
            self.assertEqual([service_cost(d, table) for d in range(5)],
                             [base * p // 100 for p in (50, 80, 100, 110, 120)])

    def test_price_equal_to_the_cap(self):
        table = PriceTable(200, 50, 20, 10, 260)
        self.assertEqual([service_cost(d, table) for d in (4, 5, 6)], [240, 260, 260])

    def test_half_units_round_up(self):
        table = PriceTable(125, 50, 20, 10, 160)
        # The exact values are 62.5, 100, 125, 137.5, 150 and 162.5.
        self.assertEqual([service_cost(d, table) for d in range(6)], [63, 100, 125, 138, 150, 160])

    def test_cap_equal_to_base_removes_the_surcharge(self):
        table = PriceTable(100, 0, 100, 10, 100)
        self.assertEqual([service_cost(d, table) for d in range(4)], [100, 0, 100, 100])

    def test_random_tables_against_exact_fractions(self):
        rng = random.Random(15)
        for _ in range(2000):
            base = rng.randint(0, 999)
            at_0, at_1, step = rng.randint(0, 100), rng.randint(0, 100), rng.randint(0, 40)
            table = PriceTable(base, at_0, at_1, step, base + rng.randint(0, 600))
            distance = rng.randint(0, 12)
            rate = {0: -at_0, 1: -at_1}.get(distance, step * (distance - 2))
            exact = Fraction(base) * (100 + rate) / 100
            whole = exact.numerator // exact.denominator
            rounded = whole + (exact - whole >= Fraction(1, 2))
            self.assertEqual(service_cost(distance, table), min(rounded, table.cap))

    def test_bad_distance(self):
        for distance in (-1, -2, 1.5, True, None):
            with self.subTest(distance=distance), self.assertRaises(ValueError):
                service_cost(distance, self.table)

    def test_bad_table(self):
        for args in ((100, 101, 0, 1, 200), (100, 0, 101, 1, 200), (100, 0, 0, 1, 99),
                     (-1, 0, 0, 0, 0), (100, 0, 0, -1, 200), (100, -1, 0, 1, 200),
                     (100, 0, 0, 1.5, 200), (100, 0, True, 1, 200)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                PriceTable(*args)

    def test_cost_grid(self):
        self.assertEqual(cost_grid(EXAMPLE_3, self.table), [[100, 160, None, None]])
        self.assertEqual(cost_grid(EXAMPLE_2, self.table),
                         [[100, None, 270], [160, None, 260], [200, 220, 240]])
        self.assertEqual(cost_grid([], self.table), [])

    def test_city_total(self):
        self.assertEqual(city_total(EXAMPLE_3, self.table), 260)
        self.assertEqual(city_total(EXAMPLE_2, self.table), 1450)
        self.assertEqual(city_total([], self.table), 0)
        self.assertEqual(city_total([[-1, -2]], self.table), 0)

    def test_city_cap(self):
        for cap, expected in ((0, 0), (259, 259), (260, 260), (261, 260)):
            with self.subTest(cap=cap):
                self.assertEqual(city_total(EXAMPLE_3, self.table, cap), expected)
        with self.assertRaises(ValueError):
            city_total(EXAMPLE_3, self.table, -1)

    def test_city_total_scales_with_the_number_of_rows(self):
        def best_time(rows):
            city = [[0] for _ in range(rows)]
            times = []
            for _ in range(3):
                start = time.perf_counter()
                self.assertEqual(city_total(city, self.table), 100 * rows)
                times.append(time.perf_counter() - start)
            return min(times)

        # Eight times as many rows should take about eight times as long.
        self.assertLess(best_time(40_000), 20 * best_time(5_000))


class OpenStationTests(unittest.TestCase):
    def test_reaches_a_cut_off_home(self):
        grid = copy.deepcopy(RESULT_3)
        self.assertEqual(open_station(grid, 0, 3), 1)
        self.assertEqual(grid, [[0, 1, -2, 0]])

    def test_equal_distance_is_not_a_change(self):
        grid = [[0, 1, 2, 3, 4]]
        self.assertEqual(open_station(grid, 0, 4), 2)
        self.assertEqual(grid, [[0, 1, 2, 1, 0]])

    def test_existing_station(self):
        grid = [[0, 1]]
        self.assertEqual(open_station(grid, 0, 0), 0)
        self.assertEqual(grid, [[0, 1]])

    def test_bad_position(self):
        for row, col in ((0, 2), (-1, 0), (0, -1), (3, 0), (0, 4)):
            grid = copy.deepcopy(RESULT_3)
            with self.subTest(row=row, col=col), self.assertRaises(ValueError):
                open_station(grid, row, col)
            self.assertEqual(grid, RESULT_3)
        with self.assertRaises(ValueError):
            open_station([], 0, 0)

    def test_random_openings_match_a_fresh_answer(self):
        rng = random.Random(14)
        for _ in range(500):
            city = random_city(rng)
            grid = brute_force(city)
            homes = [(r, c) for r, row in enumerate(city) for c, v in enumerate(row) if v == -1]
            rng.shuffle(homes)
            for r, c in homes[:3]:
                before = copy.deepcopy(grid)
                city[r][c] = 0
                changed = open_station(grid, r, c)
                self.assertEqual(grid, brute_force(city))
                self.assertEqual(changed, sum(x != y for a, b in zip(before, grid)
                                              for x, y in zip(a, b)))


if __name__ == "__main__":
    unittest.main()
