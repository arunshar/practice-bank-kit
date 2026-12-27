"""Tests for c014. Run with: practicebank test c014 --target solution"""

import copy
import random
import unittest
from collections import defaultdict
from itertools import permutations
from types import MappingProxyType

from solution import (
    UnfinishableTasksError,
    can_complete_all,
    find_blocking_loop,
    solution,
    solution_second_method,
)

SOURCE_EXAMPLE = {
    "Task1": ["Task0"],
    "Task3": ["Task0", "Task1", "Task2"],
    "Task2": ["Task0"],
}
ORDER_FUNCTIONS = (solution, solution_second_method)


def all_names(tasks):
    names = set(tasks)
    for prerequisites in tasks.values():
        names.update(prerequisites)
    return names


def is_valid_order(tasks, order):
    """Check that the order has every name once and respects every entry."""
    if len(order) != len(set(order)) or set(order) != all_names(tasks):
        return False
    index = {name: i for i, name in enumerate(order)}
    return all(
        index[prerequisite] < index[task]
        for task, prerequisites in tasks.items()
        for prerequisite in prerequisites
    )


def brute_force_feasible(tasks):
    """Try every permutation of the names."""
    return any(
        is_valid_order(tasks, order)
        for order in permutations(sorted(all_names(tasks)))
    )


class TaskOrderTest(unittest.TestCase):
    def assert_feasible(self, tasks):
        for order_tasks in ORDER_FUNCTIONS:
            with self.subTest(function=order_tasks.__name__):
                order = order_tasks(tasks)
                self.assertIsInstance(order, list)
                # assertTrue keeps the failure message short on large inputs.
                self.assertTrue(is_valid_order(tasks, order))
        self.assertIs(can_complete_all(tasks), True)
        self.assertIsNone(find_blocking_loop(tasks))

    def assert_infeasible(self, tasks):
        for order_tasks in ORDER_FUNCTIONS:
            with self.subTest(function=order_tasks.__name__):
                with self.assertRaises(UnfinishableTasksError):
                    order_tasks(tasks)
        self.assertIs(can_complete_all(tasks), False)
        loop = find_blocking_loop(tasks)
        self.assertTrue(loop)
        self.assertEqual(len(loop), len(set(loop)))
        for i, task in enumerate(loop):
            self.assertIn(loop[(i + 1) % len(loop)], tasks[task])

    def test_checker_agrees_with_source_outputs(self):
        self.assertTrue(
            is_valid_order(SOURCE_EXAMPLE, ["Task0", "Task2", "Task1", "Task3"])
        )
        self.assertFalse(
            is_valid_order(SOURCE_EXAMPLE, ["Task0", "Task1", "Task3", "Task2"])
        )

    def test_source_example(self):
        self.assert_feasible(SOURCE_EXAMPLE)

    def test_empty_map(self):
        self.assert_feasible({})

    def test_single_task(self):
        self.assert_feasible({"a": []})

    def test_independent_tasks(self):
        self.assert_feasible({"a": [], "b": [], "c": []})

    def test_name_only_in_a_list_is_included(self):
        for order_tasks in ORDER_FUNCTIONS:
            self.assertEqual(order_tasks({"b": ["a"]}), ["a", "b"])

    def test_chain_has_one_order(self):
        tasks = {"d": ["c"], "b": ["a"], "c": ["b"]}
        for order_tasks in ORDER_FUNCTIONS:
            self.assertEqual(order_tasks(tasks), ["a", "b", "c", "d"])

    def test_disconnected_parts(self):
        self.assert_feasible({"b": ["a"], "y": ["x"], "z": ["y"], "solo": []})

    def test_repeated_prerequisite(self):
        self.assert_feasible({"b": ["a", "a"], "c": ["b", "a", "b"]})
        # The repeated "a" must not make up for the unmet "b".
        self.assert_feasible({"c": ["a", "a", "b"], "b": ["x"]})

    def test_names_are_compared_exactly(self):
        self.assert_feasible({"A": ["a"], "a": ["a "], "a ": [""]})

    def test_tuple_values(self):
        self.assert_feasible({"b": ("a",), "a": ()})

    def test_self_dependency(self):
        self.assert_infeasible({"a": ["a"]})
        self.assertEqual(find_blocking_loop({"a": ["a"]}), ["a"])

    def test_two_task_loop(self):
        self.assert_infeasible({"a": ["b"], "b": ["a"]})

    def test_loop_with_tasks_before_and_after_it(self):
        tasks = {
            "after": ["x"],
            "x": ["start", "y"],
            "y": ["z"],
            "z": ["x"],
            "free": [],
        }
        self.assert_infeasible(tasks)
        self.assertEqual(set(find_blocking_loop(tasks)), {"x", "y", "z"})

    def test_loop_in_one_part_only(self):
        self.assert_infeasible({"b": ["a"], "p": ["q"], "q": ["p"]})

    def test_loop_walk_skips_finished_prerequisites(self):
        tasks = {"a": ["done", "b", "b"], "b": ["done", "a"], "late": ["done", "a"], "done": []}
        self.assert_infeasible(tasks)
        self.assertEqual(set(find_blocking_loop(tasks)), {"a", "b"})

    def test_read_only_mapping_and_non_ascii_names(self):
        self.assert_feasible(MappingProxyType(
            {"\u00e9": ["e\u0301", "\u0663"], "e\u0301": ["3"], "\u0663": ["3", "3"]}
        ))

    def test_dense_graph(self):
        names = [f"t{i}" for i in range(400)]
        self.assert_feasible({name: names[:i] for i, name in enumerate(names)})

    def test_input_is_not_modified(self):
        for original in (SOURCE_EXAMPLE, {"a": ["b"], "b": ["a", "c"]}):
            tasks = copy.deepcopy(original)
            for function in (*ORDER_FUNCTIONS, can_complete_all, find_blocking_loop):
                try:
                    function(tasks)
                except UnfinishableTasksError:
                    pass
                self.assertEqual(tasks, original)
                self.assertEqual(list(tasks), list(original))

    def test_defaultdict_gains_no_keys(self):
        for function in (*ORDER_FUNCTIONS, can_complete_all, find_blocking_loop):
            tasks = defaultdict(list, {"b": ["a"]})
            function(tasks)
            self.assertEqual(dict(tasks), {"b": ["a"]})

    def test_invalid_input(self):
        bad_inputs = (
            None,
            [("a", [])],
            {"a": None},
            {"ab": "cd"},
            {"a": {"b"}},
            {1: []},
            {"a": [0]},
            {"a": [None]},
            {"a": [["b"]]},
        )
        for bad in bad_inputs:
            for function in (*ORDER_FUNCTIONS, can_complete_all, find_blocking_loop):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError) as caught:
                        function(bad)
                    self.assertNotIsInstance(
                        caught.exception, UnfinishableTasksError
                    )

    def test_long_chain_and_long_loop(self):
        n = 50_000
        # The key order makes the first task the one with the deepest chain.
        chain = {f"t{i}": [f"t{i - 1}"] for i in range(n, 0, -1)}
        self.assert_feasible(chain)
        loop = {**chain, "t0": [f"t{n}"]}
        for order_tasks in ORDER_FUNCTIONS:
            with self.assertRaises(UnfinishableTasksError):
                order_tasks(loop)
        self.assertFalse(can_complete_all(loop))
        self.assertEqual(len(find_blocking_loop(loop)), n + 1)

    def test_many_dependents_and_many_prerequisites(self):
        middle = [f"m{i}" for i in range(30_000)]
        tasks = {name: ["root"] for name in middle}
        tasks["last"] = middle
        self.assert_feasible(tasks)

    def test_random_against_brute_force(self):
        rng = random.Random(14)
        seen = {True: 0, False: 0}
        for _ in range(1500):
            names = list("abcde")[: rng.randint(1, 5)]
            tasks = {}
            for name in rng.sample(names, rng.randint(0, len(names))):
                tasks[name] = [
                    rng.choice(names) for _ in range(rng.choice([0, 0, 1, 1, 2]))
                ]
            feasible = brute_force_feasible(tasks)
            seen[feasible] += 1
            if feasible:
                self.assert_feasible(tasks)
            else:
                self.assert_infeasible(tasks)
        self.assertGreater(min(seen.values()), 200)


if __name__ == "__main__":
    unittest.main()
