import itertools
import json
import random
import unittest

from solution import lowest_cost, lowest_cost_colors, lowest_total, run_json

SOURCE_EXAMPLES = [
    (([1, 1, 1], [3, 5, 7], [4, 6, 4]), ["b", "g", "b"], 7),
    (([18, 12, 1, 9], [13, 15, 7, 9], [12, 16, 4, 8]), ["r", "g", "b", "r"], 36),
    (([100, 1, 76, 14], [22, 20, 1, 2], [99, 99, 5, 12]), ["g", "b", "r", "g"], 30),
]


def valid_paths(n, k):
    for path in itertools.product(range(k), repeat=n):
        if all(a != b for a, b in zip(path, path[1:])):
            yield list(path)


def cost(prices, path):
    return sum(row[c] for row, c in zip(prices, path))


def brute(prices):
    """Return (total, path) of the best sequence, ties by dictionary order."""
    return min((cost(prices, p), p) for p in valid_paths(len(prices), len(prices[0])))


class SourceExamples(unittest.TestCase):
    def test_sequences_and_totals(self):
        for arrays, path, total in SOURCE_EXAMPLES:
            with self.subTest(arrays=arrays):
                self.assertEqual(lowest_cost(*arrays), path)
                self.assertEqual(lowest_total(*arrays), total)

    def test_examples_have_one_best_sequence(self):
        for arrays, _, total in SOURCE_EXAMPLES:
            prices = list(zip(*arrays))
            best = [p for p in valid_paths(len(prices), 3) if cost(prices, p) == total]
            self.assertEqual(len(best), 1)
            self.assertEqual(brute(prices)[0], total)

    def test_color_indices(self):
        for arrays, path, _ in SOURCE_EXAMPLES:
            table = [list(row) for row in zip(*arrays)]
            self.assertEqual(lowest_cost_colors(table), ["bgr".index(c) for c in path])

    def test_json_form(self):
        text = '{"blue_costs":[1,1,1],"green_costs":[3,5,7],"red_costs":[4,6,4]}'
        self.assertEqual(json.loads(run_json(text)), ["b", "g", "b"])


class EdgeCases(unittest.TestCase):
    def test_single_day_each_color(self):
        self.assertEqual(lowest_cost([1], [2], [3]), ["b"])
        self.assertEqual(lowest_cost([2], [1], [3]), ["g"])
        self.assertEqual(lowest_cost([3], [2], [1]), ["r"])
        self.assertEqual(lowest_total([3], [2], [1]), 1)

    def test_taking_the_cheapest_each_day_fails(self):
        arrays = ([1, 1], [2, 100], [3, 100])
        self.assertEqual(lowest_cost(*arrays), ["g", "b"])
        self.assertEqual(lowest_total(*arrays), 3)

    def test_ties_use_dictionary_order(self):
        self.assertEqual(lowest_cost([5] * 4, [5] * 4, [5] * 4), list("bgbg"))
        self.assertEqual(lowest_cost_colors([[5, 5, 5]] * 4), [0, 1, 0, 1])

    def test_large_prices_stay_exact(self):
        big = 10**30
        self.assertEqual(
            lowest_total([big, big], [big + 1, big + 1], [big + 2, big + 2]),
            2 * big + 1,
        )

    def test_long_input(self):
        n = 100_000
        arrays = ([1] * n, [2] * n, [9] * n)
        self.assertEqual(lowest_cost(*arrays), ["b", "g"] * (n // 2))
        self.assertEqual(lowest_total(*arrays), 3 * n // 2)
        self.assertEqual(lowest_cost_colors([[1, 2, 9]] * n), [0, 1] * (n // 2))

    def test_one_color(self):
        self.assertEqual(lowest_cost_colors([[4]]), [0])
        with self.assertRaises(ValueError):
            lowest_cost_colors([[4], [4]])

    def test_two_colors(self):
        self.assertEqual(lowest_cost_colors([[1, 9], [1, 9], [1, 9]]), [0, 1, 0])

    def test_bad_arrays(self):
        bad = [
            ([], [], []),
            ([1], [1, 2], [1]),
            ([1, 2], [1, 2], [1]),
            ([1, 2], [1], [1, 2]),
            ([0], [1], [1]),
            ([1], [-1], [1]),
            ([1], [1], [1.5]),
            ([True], [1], [1]),
            ([1], ["2"], [1]),
        ]
        for arrays in bad:
            for function in (lowest_cost, lowest_total):
                with self.subTest(arrays=arrays, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(*arrays)

    def test_bad_tables(self):
        for table in ([], [[]], [[1, 2], [1]], [[1], [1, 2]], [[0, 1]], [[1, True]]):
            with self.subTest(table=table):
                with self.assertRaises(ValueError):
                    lowest_cost_colors(table)


class AdversarialCases(unittest.TestCase):
    def test_json_bad_shapes(self):
        ok = '"green_costs":[1],"red_costs":[1]'
        for text in ("", "[]", "null", "{}", "{" + ok + "}",
                     '{"blue_costs":1,' + ok + "}",
                     '{"blue_costs":"1",' + ok + "}",
                     '{"blue_costs":["\u0661"],' + ok + "}",
                     '{"blue_costs":[1.0],' + ok + "}",
                     '{"blue_costs":[NaN],' + ok + "}"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_json(text)

    def test_bad_price_on_the_last_day(self):
        for arrays in (([1, 1, 0], [1] * 3, [1] * 3), ([1] * 3, [1] * 3, [1, 1, -5])):
            with self.assertRaises(ValueError):
                lowest_cost(*arrays)

    def test_last_day_forces_an_expensive_first_day(self):
        arrays = ([1, 1, 100], [2, 100, 1], [100, 100, 100])
        self.assertEqual(lowest_cost(*arrays), ["g", "b", "g"])

    def test_tie_broken_at_the_first_differing_day(self):
        # b,g and g,b both cost 3, and the one that starts with b wins.
        self.assertEqual(lowest_cost([1, 1], [2, 2], [9, 9]), ["b", "g"])

    def test_tuples_are_accepted_and_not_changed(self):
        blue, green, red = [3, 1], [2, 2], [1, 3]
        self.assertEqual(lowest_cost(blue, green, red), ["r", "b"])
        self.assertEqual((blue, green, red), ([3, 1], [2, 2], [1, 3]))
        self.assertEqual(lowest_cost((3, 1), (2, 2), (1, 3)), ["r", "b"])


class Randomized(unittest.TestCase):
    def test_three_colors_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(1500):
            n = rng.randint(1, 7)
            top = rng.choice([2, 4, 100])
            arrays = [[rng.randint(1, top) for _ in range(n)] for _ in range(3)]
            total, path = brute(list(zip(*arrays)))
            self.assertEqual(lowest_cost(*arrays), ["bgr"[c] for c in path], arrays)
            self.assertEqual(lowest_total(*arrays), total, arrays)

    def test_many_colors_against_brute_force(self):
        rng = random.Random(780)
        for _ in range(800):
            n, k = rng.randint(1, 6), rng.randint(2, 5)
            top = rng.choice([2, 4, 100])
            table = [[rng.randint(1, top) for _ in range(k)] for _ in range(n)]
            self.assertEqual(lowest_cost_colors(table), brute(table)[1], table)


if __name__ == "__main__":
    unittest.main()
