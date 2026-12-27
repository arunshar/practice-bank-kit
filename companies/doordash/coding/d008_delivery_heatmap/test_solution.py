import random
import unittest

from solution import (
    LiveHeatmap,
    busiest_cell,
    delivery_heatmap,
    delivery_heatmap_circle,
    delivery_heatmap_diamond,
)


def in_square(dx, dy, r):
    return max(abs(dx), abs(dy)) <= r


def in_diamond(dx, dy, r):
    return abs(dx) + abs(dy) <= r


def in_circle(dx, dy, r):
    return dx * dx + dy * dy <= r * r


RULES = (
    (delivery_heatmap, in_square),
    (delivery_heatmap_diamond, in_diamond),
    (delivery_heatmap_circle, in_circle),
)


def brute(n, restaurants, covers):
    return [[sum(d for i, j, r, d in restaurants if covers(x - i, y - j, r))
             for y in range(n)] for x in range(n)]


def random_restaurant(rng, n):
    return (rng.randrange(n), rng.randrange(n), rng.randint(0, 2 * n + 1), rng.randint(0, 9))


class TestExamples(unittest.TestCase):
    two = [(1, 1, 1, 5), (2, 3, 1, 2)]

    def test_source_example(self):
        self.assertEqual(delivery_heatmap(5, [(2, 3, 1, 2), (4, 4, 1, 4)]), [
            [0, 0, 0, 0, 0],
            [0, 0, 2, 2, 2],
            [0, 0, 2, 2, 2],
            [0, 0, 2, 6, 6],
            [0, 0, 0, 4, 4]])

    def test_source_example_input_as_diamond(self):
        self.assertEqual(delivery_heatmap_diamond(5, [(2, 3, 1, 2), (4, 4, 1, 4)]), [
            [0, 0, 0, 0, 0],
            [0, 0, 0, 2, 0],
            [0, 0, 2, 2, 2],
            [0, 0, 0, 2, 4],
            [0, 0, 0, 4, 4]])

    def test_example_1_square(self):
        self.assertEqual(delivery_heatmap(4, self.two),
                         [[5, 5, 5, 0], [5, 5, 7, 2], [5, 5, 7, 2], [0, 0, 2, 2]])

    def test_example_2_diamond(self):
        self.assertEqual(delivery_heatmap_diamond(4, self.two),
                         [[0, 5, 0, 0], [5, 5, 5, 2], [0, 5, 2, 2], [0, 0, 0, 2]])

    def test_example_3_three_shapes(self):
        one = [(3, 3, 3, 1)]
        self.assertEqual(delivery_heatmap(7, one), [[1] * 7 for _ in range(7)])
        self.assertEqual(delivery_heatmap_diamond(7, one), [
            [0, 0, 0, 1, 0, 0, 0],
            [0, 0, 1, 1, 1, 0, 0],
            [0, 1, 1, 1, 1, 1, 0],
            [1, 1, 1, 1, 1, 1, 1],
            [0, 1, 1, 1, 1, 1, 0],
            [0, 0, 1, 1, 1, 0, 0],
            [0, 0, 0, 1, 0, 0, 0]])
        self.assertEqual(delivery_heatmap_circle(7, one), [
            [0, 0, 0, 1, 0, 0, 0],
            [0, 1, 1, 1, 1, 1, 0],
            [0, 1, 1, 1, 1, 1, 0],
            [1, 1, 1, 1, 1, 1, 1],
            [0, 1, 1, 1, 1, 1, 0],
            [0, 1, 1, 1, 1, 1, 0],
            [0, 0, 0, 1, 0, 0, 0]])


class TestAllShapes(unittest.TestCase):
    def test_empty_grid(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                self.assertEqual(build(0, []), [])
                with self.assertRaises(ValueError):
                    build(0, [(0, 0, 0, 1)])

    def test_no_restaurants(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                self.assertEqual(build(2, []), [[0, 0], [0, 0]])

    def test_single_cell_grid(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                self.assertEqual(build(1, [(0, 0, 0, 3), (0, 0, 99, 4)]), [[7]])

    def test_zero_range_covers_only_its_own_cell(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                self.assertEqual(build(3, [(1, 2, 0, 4)]), [[0, 0, 0], [0, 0, 4], [0, 0, 0]])

    def test_cell_at_exactly_the_range_is_covered(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                grid = build(5, [(0, 0, 3, 1)])
                self.assertEqual(grid[0], [1, 1, 1, 1, 0])
                self.assertEqual([row[0] for row in grid], [1, 1, 1, 1, 0])

    def test_circle_edge_on_a_3_4_5_triangle(self):
        grid = delivery_heatmap_circle(7, [(0, 0, 5, 1)])
        self.assertEqual((grid[3][4], grid[4][3], grid[4][4]), (1, 1, 0))

    def test_huge_range_is_clipped(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                self.assertEqual(build(3, [(2, 0, 10**12, 6)]), [[6] * 3 for _ in range(3)])

    def test_same_location_adds_up(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                self.assertEqual(build(2, [(0, 0, 0, 2), (0, 0, 0, 2), (0, 0, 0, 0)]),
                                 [[4, 0], [0, 0]])

    def test_accepts_a_generator_and_returns_separate_rows(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                grid = build(2, (x for x in [(0, 0, 0, 1)]))
                grid[0][0] = 50
                self.assertEqual(grid, [[50, 0], [0, 0]])

    def test_input_is_not_changed(self):
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                data = [(0, 1, 1, 2), (1, 1, 0, 3)]
                build(2, data)
                self.assertEqual(data, [(0, 1, 1, 2), (1, 1, 0, 3)])

    def test_bad_input_raises(self):
        bad = [(-1, 0, 1, 1), (0, -1, 1, 1), (3, 0, 1, 1), (0, 3, 1, 1),
               (0, 0, -1, 1), (0, 0, 1, -1), (0, 0, 1.5, 1), (0, 0, 1, 1.5),
               (True, 0, 1, 1), (0, 0, 1), (0, 0, 1, 1, 1), None, 7]
        for build, _ in RULES:
            for restaurant in bad:
                with self.subTest(build=build.__name__, restaurant=restaurant):
                    with self.assertRaises(ValueError):
                        build(3, [restaurant])
            for n in (-1, 2.0):
                with self.subTest(build=build.__name__, n=n):
                    with self.assertRaises(ValueError):
                        build(n, [])

    def test_one_step_inside_and_outside_the_far_corner(self):
        # The far corner of a 4 by 4 grid is 3 steps away as a square and 6 as a diamond.
        # As a circle, its squared distance is 18, which lies between 4 * 4 and 5 * 5.
        for (build, _), reach in zip(RULES, (3, 6, 5)):
            with self.subTest(build=build.__name__):
                self.assertEqual(build(4, [(0, 0, reach, 1)])[3][3], 1)
                self.assertEqual(build(4, [(0, 0, reach - 1, 1)])[3][3], 0)

    def test_circle_accepts_a_range_too_large_for_a_float(self):
        r = 10 ** 200  # r * r does not fit in a float
        self.assertEqual(delivery_heatmap_circle(2, [(0, 0, r, 1)]), [[1, 1], [1, 1]])

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(250):
            n = rng.randint(1, 8)
            data = [random_restaurant(rng, n) for _ in range(rng.randint(0, 7))]
            for build, covers in RULES:
                self.assertEqual(build(n, data), brute(n, data, covers), (build.__name__, n, data))

    def test_many_wide_restaurants(self):
        # Filling every covered cell one by one would need 1.8 billion additions per shape.
        rng = random.Random(80)
        n = 300
        data = [(rng.randrange(n), rng.randrange(n), 2 * n, rng.randint(1, 9)) for _ in range(20_000)]
        total = sum(d for _, _, _, d in data)
        expected = [[total] * n for _ in range(n)]
        self.assertEqual(delivery_heatmap(n, data), expected)
        self.assertEqual(delivery_heatmap_diamond(n, data), expected)


class TestBusiestCell(unittest.TestCase):
    def test_example_4(self):
        self.assertEqual(busiest_cell([[5, 5, 5, 0], [5, 5, 7, 2], [5, 5, 7, 2], [0, 0, 2, 2]]), (1, 2))

    def test_tie_prefers_smaller_row_then_column(self):
        self.assertEqual(busiest_cell([[0, 3, 3], [3, 0, 0], [0, 0, 0]]), (0, 1))
        self.assertEqual(busiest_cell([[0, 0], [0, 0]]), (0, 0))

    def test_last_cell_can_win(self):
        self.assertEqual(busiest_cell([[1, 2], [3, 4]]), (1, 1))

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            busiest_cell([])


class TestLiveHeatmap(unittest.TestCase):
    def test_example_5(self):
        live = LiveHeatmap(4)
        live.add(1, 1, 1, 5)
        live.add(2, 3, 1, 2)
        self.assertEqual(live.value_at(1, 2), 7)
        live.remove(1, 1, 1, 5)
        self.assertEqual(live.value_at(1, 2), 2)
        self.assertEqual(live.value_at(0, 0), 0)

    def test_remove_needs_a_matching_open_restaurant(self):
        live = LiveHeatmap(3)
        live.add(0, 0, 1, 2)
        live.add(0, 0, 1, 2)
        with self.assertRaises(ValueError):
            live.remove(0, 0, 1, 3)
        live.remove(0, 0, 1, 2)
        self.assertEqual(live.value_at(1, 1), 2)
        live.remove(0, 0, 1, 2)
        with self.assertRaises(ValueError):
            live.remove(0, 0, 1, 2)
        self.assertEqual(live.value_at(1, 1), 0)

    def test_bad_input_raises(self):
        with self.assertRaises(ValueError):
            LiveHeatmap(-1)
        live = LiveHeatmap(3)
        for cell in ((-1, 0), (0, -1), (3, 0), (0, 3)):
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    live.value_at(*cell)
                with self.assertRaises(ValueError):
                    live.add(*cell, 1, 1)
        with self.assertRaises(ValueError):
            live.add(0, 0, -1, 1)
        with self.assertRaises(ValueError):
            live.add(0, 0, 1, -1)
        self.assertEqual(live.value_at(0, 0), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(88)
        for _ in range(60):
            n = rng.randint(1, 7)
            live, current = LiveHeatmap(n), []
            for _ in range(15):
                if current and rng.random() < 0.4:
                    live.remove(*current.pop(rng.randrange(len(current))))
                else:
                    current.append(random_restaurant(rng, n))
                    live.add(*current[-1])
                got = [[live.value_at(x, y) for y in range(n)] for x in range(n)]
                self.assertEqual(got, brute(n, current, in_square))


class TestAdversarial(unittest.TestCase):
    def test_digit_strings_are_not_numbers(self):
        for build, _ in RULES:
            for bad in ("\u0661", "1"):
                with self.subTest(build=build.__name__, bad=bad), self.assertRaises(ValueError):
                    build(3, [(0, 0, 1, bad)])

    def test_huge_demand_stays_exact_off_the_diagonal(self):
        big = 10 ** 30
        for build, _ in RULES:
            with self.subTest(build=build.__name__):
                grid = build(3, [(0, 2, 0, big), (0, 2, 0, 1)])
                self.assertEqual(grid, [[0, 0, big + 1], [0, 0, 0], [0, 0, 0]])


if __name__ == "__main__":
    unittest.main()
