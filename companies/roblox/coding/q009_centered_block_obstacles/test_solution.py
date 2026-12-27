import copy
import random
import unittest

from solution import (
    largest_block_size,
    process_operations,
    process_operations_batch,
    process_operations_building,
    process_operations_joined,
    process_operations_with_removal,
)

BASE_FUNCTIONS = (process_operations, process_operations_batch, process_operations_with_removal)
ALL_FUNCTIONS = BASE_FUNCTIONS + (process_operations_building,)


def brute(operations, build=False):
    """Check every cell of every block, one at a time."""
    taken = set()
    results = []
    for operation in operations:
        if operation[0] == 1:
            taken.add(operation[1])
        elif operation[0] == 3:
            taken.remove(operation[1])
        else:
            _, x, size = operation
            cells = range(x - size + 1, x + size)
            fits = all(cell not in taken for cell in cells)
            results.append("1" if fits else "0")
            if fits and build:
                taken.update(cells)
    return results


def random_operations(rng, count, span, max_size, removal=False, build=False):
    """Make valid operations: placements go only on cells that are free."""
    taken, obstacles, operations = set(), set(), []
    for _ in range(count):
        roll = rng.random()
        if roll < 0.35:
            x = rng.randint(-span, span)
            if x in taken:
                continue
            taken.add(x)
            obstacles.add(x)
            operations.append([1, x])
        elif removal and roll < 0.55 and obstacles:
            x = rng.choice(sorted(obstacles))
            obstacles.remove(x)
            taken.remove(x)
            operations.append([3, x])
        else:
            x, size = rng.randint(-span, span), rng.randint(1, max_size)
            operations.append([2, x, size])
            cells = range(x - size + 1, x + size)
            if build and not taken.intersection(cells):
                taken.update(cells)
    return operations


class ExampleTests(unittest.TestCase):
    def test_example_1_source_range(self):
        # Size 3 at 0 must look at exactly the cells -2 to 2.
        for function in ALL_FUNCTIONS:
            for x in range(-5, 6):
                with self.subTest(function=function.__name__, x=x):
                    expected = "0" if -2 <= x <= 2 else "1"
                    self.assertEqual(function([[1, x], [2, 0, 3]]), [expected])

    def test_example_2(self):
        operations = [[2, 0, 3], [1, 3], [2, 0, 3], [1, -2], [2, 0, 3], [2, 0, 2]]
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(operations), ["1", "1", "0", "1"])
        self.assertEqual(process_operations_joined(operations), "1101")

    def test_example_3(self):
        operations = [[1, -5], [2, -5, 1], [2, -4, 1], [2, -7, 2], [2, -7, 3]]
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(operations), ["0", "1", "1", "0"])

    def test_example_4_question_builds_nothing(self):
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([[2, 0, 5], [2, 1, 5]]), ["1", "1"])


class EdgeTests(unittest.TestCase):
    def test_no_questions(self):
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([]), [])
                self.assertEqual(function([[1, 4], [1, -4]]), [])
        self.assertEqual(process_operations_joined([]), "")

    def test_custom_blocked_value(self):
        operations = [[1, 0], [2, 0, 1], [2, 1, 1]]
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(operations, blocked="no"), ["no", "1"])
        self.assertEqual(process_operations_joined(operations, blocked="X"), "X1")

    def test_later_obstacle_does_not_change_earlier_result(self):
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([[2, 0, 1], [1, 0], [2, 0, 1]]), ["1", "0"])

    def test_block_between_two_obstacles(self):
        operations = [[1, 3], [1, -3], [2, 0, 3], [2, 0, 4], [2, 1, 3], [2, -1, 3]]
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(operations), ["1", "0", "0", "0"])

    def test_huge_coordinates_and_sizes(self):
        big = 10**18
        operations = [[1, big], [1, -big], [2, 0, big], [2, 0, big + 1], [2, 5 * big, big]]
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                expected = ["1", "0", "1"]
                self.assertEqual(function(operations), expected)

    def test_operations_may_come_from_an_iterator(self):
        operations = [(1, 2), (2, 0, 3), (2, 0, 2)]
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(iter(operations)), ["0", "1"])

    def test_every_small_obstacle_pair_and_block(self):
        for a in range(-4, 5):
            for b in range(-4, 5):
                if a == b:
                    continue
                operations = [[1, a], [1, b]] + [
                    [2, x, size] for x in range(-5, 6) for size in range(1, 7)
                ]
                expected = brute(operations)
                for function in BASE_FUNCTIONS:
                    self.assertEqual(function(operations), expected, (a, b))

    def test_input_is_not_changed(self):
        operations = [[1, 5], [2, 0, 3], [1, -9], [2, 0, 9]]
        before = copy.deepcopy(operations)
        for function in ALL_FUNCTIONS:
            function(operations)
            self.assertEqual(operations, before)


class ValidationTests(unittest.TestCase):
    def test_bad_operations(self):
        cases = [
            [[2, 0, 0]],
            [[2, 0, -1]],
            [[1, 7], [1, 7]],
            [[0, 1]],
            [[4, 1]],
            [[-1, 1]],
            [[]],
            [[1]],
            [[1, 2, 3]],
            [[2, 0]],
            [[2, 0, 1, 1]],
            [[1, "3"]],
            [[1, 1.0]],
            [[2, 0, True]],
        ]
        for function in ALL_FUNCTIONS + (process_operations_joined,):
            for operations in cases:
                with self.subTest(function=function.__name__, operations=operations):
                    with self.assertRaises(ValueError):
                        function(operations)

    def test_operation_that_is_not_a_list_or_tuple(self):
        for function in ALL_FUNCTIONS:
            for operation in (5, None, "12", {1, 2}, {1: 1, 2: 2}):
                with self.subTest(function=function.__name__, operation=operation):
                    with self.assertRaises(ValueError):
                        function([operation])

    def test_only_the_removal_function_accepts_type_3(self):
        operations = [[1, 0], [3, 0]]
        for function in (process_operations, process_operations_batch, process_operations_building):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function(operations)
        self.assertEqual(process_operations_with_removal(operations), [])


class RemovalTests(unittest.TestCase):
    def test_remove_and_place_again(self):
        operations = [[1, 2], [2, 0, 3], [3, 2], [2, 0, 3], [1, 2], [2, 0, 3]]
        self.assertEqual(process_operations_with_removal(operations), ["0", "1", "0"])

    def test_remove_only_the_named_obstacle(self):
        operations = [[1, 1], [1, 2], [1, 3], [3, 2], [2, 2, 1], [2, 1, 1], [2, 3, 1]]
        self.assertEqual(process_operations_with_removal(operations), ["1", "0", "0"])

    def test_remove_from_a_free_cell(self):
        for operations in ([[3, 0]], [[1, 5], [3, 4]], [[1, 5], [3, 5], [3, 5]]):
            with self.subTest(operations=operations):
                with self.assertRaises(ValueError):
                    process_operations_with_removal(operations)


class BuildingTests(unittest.TestCase):
    def test_touching_blocks_fit_and_overlapping_blocks_do_not(self):
        # The first block covers -2 to 2. The next one would cover 2 to 6.
        operations = [[2, 0, 3], [2, 4, 3], [2, 5, 3], [2, -5, 3]]
        self.assertEqual(process_operations_building(operations), ["1", "0", "1", "1"])

    def test_question_inside_or_around_a_built_block(self):
        operations = [[2, 0, 10], [2, 0, 1], [2, 3, 2], [2, 0, 50]]
        self.assertEqual(process_operations_building(operations), ["1", "0", "0", "0"])

    def test_blocked_question_builds_nothing(self):
        operations = [[1, 2], [2, 0, 3], [2, 0, 2]]
        self.assertEqual(process_operations_building(operations), ["0", "1"])

    def test_obstacle_on_a_built_cell(self):
        for x in (-2, 0, 2):
            with self.subTest(x=x):
                with self.assertRaises(ValueError):
                    process_operations_building([[2, 0, 3], [1, x]])
        self.assertEqual(process_operations_building([[2, 0, 3], [1, 3], [1, -3]]), ["1"])


class LargestBlockTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertIsNone(largest_block_size([], 3))
        self.assertEqual(largest_block_size([3], 3), 0)
        self.assertEqual(largest_block_size([4], 3), 1)
        self.assertEqual(largest_block_size([10, -3, 10], 0), 3)
        self.assertEqual(largest_block_size([-10, 4], -4), 6)

    def test_non_integers(self):
        for obstacles, x in (([1.5], 0), (["1"], 0), ([1], 0.0), ([True], 0)):
            with self.subTest(obstacles=obstacles, x=x):
                with self.assertRaises(ValueError):
                    largest_block_size(obstacles, x)

    def test_agrees_with_the_questions(self):
        rng = random.Random(5)
        for _ in range(200):
            obstacles = rng.sample(range(-20, 21), rng.randint(1, 6))
            x = rng.randint(-25, 25)
            size = largest_block_size(obstacles, x)
            operations = [[1, cell] for cell in obstacles]
            operations.append([2, x, size + 1])
            self.assertEqual(brute(operations), ["0"])
            if size:
                self.assertEqual(brute(operations[:-1] + [[2, x, size]]), ["1"])


class RandomTests(unittest.TestCase):
    def test_base_functions_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(500):
            operations = random_operations(rng, 40, rng.choice([5, 20, 60]), 8)
            expected = brute(operations)
            for function in BASE_FUNCTIONS:
                self.assertEqual(function(operations), expected, (function.__name__, operations))
            self.assertEqual(process_operations_joined(operations), "".join(expected))

    def test_removal_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(500):
            operations = random_operations(rng, 50, 15, 6, removal=True)
            self.assertEqual(process_operations_with_removal(operations), brute(operations))

    def test_building_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(500):
            operations = random_operations(rng, 40, 40, 5, build=True)
            expected = brute(operations, build=True)
            self.assertEqual(process_operations_building(operations), expected)

    def test_long_input(self):
        # Descending placements, then questions that touch or just miss them.
        count = 20_000
        operations = [[1, 10 * k] for k in range(count, 0, -1)]
        for k in range(1, count):
            operations.append([2, 10 * k + 5, 5])
            operations.append([2, 10 * k + 5, 6])
        for function in BASE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(operations), ["1", "0"] * (count - 1))


if __name__ == "__main__":
    unittest.main()
