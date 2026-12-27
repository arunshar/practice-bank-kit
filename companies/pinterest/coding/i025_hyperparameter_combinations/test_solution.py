import random
import tracemalloc
import unittest
from itertools import islice

from solution import (
    MAX_APPEND_NAMES,
    append_combinations,
    combination_at,
    count_combinations,
    generate_combinations,
    iter_combinations,
)


def source_grid():
    return {
        "learning_rate": [0.1, 0.2, 0.3],
        "feature": ["A", "B", "C"],
        "batch": [10, 20, 30],
        "depth": [100, 200, 300],
    }


def brute_force(parameters):
    """Grow the full list one name at a time."""
    rows = [{}]
    for name, values in parameters.items():
        rows = [{**row, name: value} for row in rows for value in values]
    return rows


def as_pairs(rows):
    """Keep the key order visible, because dict equality ignores it."""
    return [list(row.items()) for row in rows]


def random_grid(rng):
    names = rng.sample(["a", "b", "c", "d", "e", "f"], rng.randint(0, 5))
    return {
        name: [rng.randint(0, 3) for _ in range(rng.choice([0, 1, 1, 2, 2, 3, 3, 4]))]
        for name in names
    }


BAD_GRIDS = [
    None,
    [("a", [1])],
    {"a": "adam"},
    {"a": b"xy"},
    {"a": 3},
    {"a": None},
    {"a": {1, 2}},
    {"a": {1: 2}},
    {"a": [1], 5: [2]},
]


class GenerateTests(unittest.TestCase):
    def test_source_example(self):
        rows = generate_combinations(source_grid())
        self.assertEqual(len(rows), 81)
        self.assertEqual(rows[0], {"learning_rate": 0.1, "feature": "A", "batch": 10, "depth": 100})
        self.assertEqual(rows[1], {"learning_rate": 0.1, "feature": "A", "batch": 10, "depth": 200})
        self.assertEqual(rows[-1], {"learning_rate": 0.3, "feature": "C", "batch": 30, "depth": 300})
        self.assertEqual(len({tuple(row.items()) for row in rows}), 81)

    def test_full_small_output(self):
        rows = generate_combinations({"optimizer": ["sgd", "adam"], "layers": [2, 4, 8]})
        self.assertIsInstance(rows, list)
        self.assertEqual(as_pairs(rows), [
            [("optimizer", "sgd"), ("layers", 2)],
            [("optimizer", "sgd"), ("layers", 4)],
            [("optimizer", "sgd"), ("layers", 8)],
            [("optimizer", "adam"), ("layers", 2)],
            [("optimizer", "adam"), ("layers", 4)],
            [("optimizer", "adam"), ("layers", 8)],
        ])

    def test_empty_dictionary_gives_one_empty_configuration(self):
        self.assertEqual(generate_combinations({}), [{}])

    def test_empty_list_anywhere_gives_nothing(self):
        self.assertEqual(generate_combinations({"a": []}), [])
        self.assertEqual(generate_combinations({"a": [], "b": [1, 2]}), [])
        self.assertEqual(generate_combinations({"a": [1, 2], "b": []}), [])
        self.assertEqual(generate_combinations({"a": [1], "b": [], "c": [2]}), [])

    def test_single_name(self):
        self.assertEqual(generate_combinations({"a": [7]}), [{"a": 7}])
        self.assertEqual(generate_combinations({"a": [3, 1, 2]}), [{"a": 3}, {"a": 1}, {"a": 2}])

    def test_repeated_values_are_kept(self):
        self.assertEqual(generate_combinations({"a": [1, 1]}), [{"a": 1}, {"a": 1}])

    def test_falsy_values_and_tuples(self):
        self.assertEqual(
            generate_combinations({"a": (None, 0), "b": [False, ""]}),
            [{"a": None, "b": False}, {"a": None, "b": ""}, {"a": 0, "b": False}, {"a": 0, "b": ""}],
        )

    def test_configurations_are_independent_and_values_are_shared(self):
        layers = [64, 32]
        rows = generate_combinations({"layers": [layers], "b": [1, 2]})
        rows[0]["b"] = 99
        self.assertEqual(rows[1]["b"], 2)
        self.assertIs(rows[0]["layers"], layers)

    def test_input_is_not_changed(self):
        grid = source_grid()
        generate_combinations(grid)
        self.assertEqual(as_pairs([grid]), as_pairs([source_grid()]))

    def test_many_names(self):
        grid = {f"p{i}": [i] for i in range(3000)}
        grid["p2999"] = [0, 1]
        rows = generate_combinations(grid)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["p2999"], rows[1]["p2999"]), (0, 1))
        self.assertEqual(rows[1]["p2998"], 2998)

    def test_bad_input(self):
        for bad in BAD_GRIDS:
            for function in (generate_combinations, count_combinations):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad)


class CountTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(count_combinations(source_grid()), 81)
        self.assertEqual(count_combinations({f"p{i}": [0, 1, 2, 3, 4] for i in range(6)}), 15625)
        self.assertEqual(count_combinations({}), 1)
        self.assertEqual(count_combinations({"a": [1, 2], "b": []}), 0)

    def test_huge_count_is_exact(self):
        self.assertEqual(count_combinations({f"p{i}": list(range(10)) for i in range(40)}), 10 ** 40)


class IterTests(unittest.TestCase):
    def test_is_an_iterator_that_ends(self):
        stream = iter_combinations({"a": [1, 2]})
        self.assertIs(iter(stream), stream)
        self.assertEqual(next(stream), {"a": 1})
        self.assertEqual(next(stream), {"a": 2})
        self.assertRaises(StopIteration, next, stream)

    def test_edge_cases(self):
        self.assertEqual(list(iter_combinations({})), [{}])
        self.assertEqual(list(iter_combinations({"a": [1], "b": []})), [])

    def test_bad_input_raises_at_the_call(self):
        for bad in BAD_GRIDS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    iter_combinations(bad)

    def test_later_edits_have_no_effect(self):
        grid = {"a": [1, 2], "b": [3]}
        stream = iter_combinations(grid)
        grid["a"].append(9)
        grid["c"] = [4]
        first = next(stream)
        grid["b"].clear()
        first["b"] = -1  # Editing an item that was already read is safe as well.
        self.assertEqual(list(stream), [{"a": 2, "b": 3}])

    def test_memory_stays_flat_on_a_huge_grid(self):
        grid = {f"p{i}": list(range(100)) for i in range(10)}
        tracemalloc.start()
        try:
            seen = sum(1 for _ in islice(iter_combinations(grid), 20000))
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(seen, 20000)
        self.assertLess(peak, 200_000)  # 20,000 stored dictionaries need several megabytes.

    def test_late_empty_list_ends_at_once(self):
        grid = {f"p{i}": [0, 1, 2, 3, 4] for i in range(40)}
        grid["last"] = []
        self.assertEqual(list(iter_combinations(grid)), [])


class AppendTests(unittest.TestCase):
    def test_keeps_old_items_and_uses_the_given_order(self):
        results = [{"old": 1}]
        returned = append_combinations({"a": [1, 2], "b": [3, 4]}, ["b", "a"], results)
        self.assertIsNone(returned)
        self.assertEqual(as_pairs(results), [
            [("old", 1)],
            [("b", 3), ("a", 1)],
            [("b", 3), ("a", 2)],
            [("b", 4), ("a", 1)],
            [("b", 4), ("a", 2)],
        ])

    def test_edge_cases(self):
        results = []
        append_combinations({}, [], results)
        self.assertEqual(results, [{}])
        grid = {f"p{i}": [0, 1, 2, 3, 4] for i in range(40)}
        grid["last"] = []
        append_combinations(grid, list(grid), results)
        self.assertEqual(results, [{}])

    def test_bad_order_leaves_results_unchanged(self):
        grid = {"a": [1], "b": [2]}
        for order in (["a"], ["a", "a"], ["a", "c"], ["a", "b", "b"], ["a", "b", "c"], [], ["a", ["b"]],
                      None, 5, "ab", {"a", "b"}, {"a": 0, "b": 1}):
            results = [{"old": 1}]
            with self.subTest(order=order):
                with self.assertRaises(ValueError):
                    append_combinations(grid, order, results)
                self.assertEqual(results, [{"old": 1}])

    def test_results_may_also_be_a_value_list(self):
        shared = [1, 2]
        append_combinations({"a": shared}, ("a",), shared)
        self.assertEqual(shared, [1, 2, {"a": 1}, {"a": 2}])

    def test_bad_grid(self):
        for bad in BAD_GRIDS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    append_combinations(bad, ["a"], [])

    def test_name_limit(self):
        self.assertEqual(MAX_APPEND_NAMES, 500)
        grid = {f"p{i}": [i] for i in range(500)}
        results = []
        append_combinations(grid, list(grid), results)
        self.assertEqual(results, [{f"p{i}": i for i in range(500)}])
        grid["extra"] = [1]
        with self.assertRaises(ValueError):
            append_combinations(grid, list(grid), results)
        self.assertEqual(len(results), 1)


class PositionTests(unittest.TestCase):
    def test_source_positions(self):
        rows = generate_combinations(source_grid())
        self.assertEqual(as_pairs([combination_at(source_grid(), i) for i in range(81)]), as_pairs(rows))

    def test_out_of_range_and_bad_types(self):
        for index in (-1, -81, 81, 82, 1.0, "0", None, True, False):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    combination_at(source_grid(), index)

    def test_empty_cases(self):
        self.assertEqual(combination_at({}, 0), {})
        self.assertRaises(ValueError, combination_at, {}, 1)
        self.assertRaises(ValueError, combination_at, {"a": [1], "b": []}, 0)

    def test_bad_grid(self):
        for bad in BAD_GRIDS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    combination_at(bad, 0)

    def test_lists_of_different_lengths(self):
        # Mixing up the bases of two names would only show on uneven lists.
        grid = {"a": [0, 1, 2, 3, 4], "b": [7], "c": [0, 1], "d": [0, 1, 2]}
        rows = brute_force(grid)
        self.assertEqual([combination_at(grid, i) for i in range(30)], rows)
        self.assertEqual(combination_at(grid, 29), {"a": 4, "b": 7, "c": 1, "d": 2})
        self.assertRaises(ValueError, combination_at, grid, 30)

    def test_huge_grid(self):
        grid = {f"p{i}": list(range(10)) for i in range(40)}
        self.assertEqual(combination_at(grid, 10 ** 40 - 1), {f"p{i}": 9 for i in range(40)})
        self.assertEqual(list(combination_at(grid, 1234).values())[-5:], [0, 1, 2, 3, 4])

    def test_workers_cover_the_grid_once(self):
        grid = source_grid()
        rows = generate_combinations(grid)
        merged = [None] * 81
        for worker in range(4):
            for index in range(worker, 81, 4):
                self.assertIsNone(merged[index])
                merged[index] = combination_at(grid, index)
        self.assertEqual(merged, rows)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(500):
            grid = random_grid(rng)
            want = as_pairs(brute_force(grid))
            self.assertEqual(as_pairs(generate_combinations(grid)), want)
            self.assertEqual(as_pairs(iter_combinations(grid)), want)
            self.assertEqual(count_combinations(grid), len(want))
            for index in rng.sample(range(len(want)), min(3, len(want))):
                self.assertEqual(as_pairs([combination_at(grid, index)]), [want[index]])
            order = list(grid)
            rng.shuffle(order)
            results = []
            append_combinations(grid, order, results)
            self.assertEqual(as_pairs(results), as_pairs(brute_force({n: grid[n] for n in order})))


if __name__ == "__main__":
    unittest.main()
