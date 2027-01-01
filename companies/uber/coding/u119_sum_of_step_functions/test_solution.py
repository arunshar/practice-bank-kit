"""Tests for u119. They import only public names from the module `solution`."""
import copy
import itertools
import random
import unittest
from itertools import islice

from solution import (
    add_functions_that_start_at_checkpoints,
    add_many_step_functions,
    add_step_functions,
    drop_repeated_values,
    iter_sum_of_step_functions,
    value_at,
)

A = [[1, 3], [3, 1], [5, 3], [6, 4], [10, 1]]
B = [[2, 3], [6, 3], [11, 2]]
SUM_AB = [[1, 6], [2, 4], [3, 4], [5, 6], [6, 7], [10, 3], [11, 2]]
BAD = [
    [[3, 1], [2, 1]], [[2, 1], [2, 1]], [[1]], [[1, 2, 3]], [[1.0, 2]], [[1, 2.0]],
    [[True, 2]], [[1, False]], [["1", 2]], [[1, None]], [5], ["12"], [[1, 1], None],
]


def brute_value(function, time):
    """Read the definition literally: the first checkpoint at or after `time` sets the value."""
    for t, v in function:
        if time <= t:
            return v
    return 0


def brute_value_from_start(function, time):
    value = 0
    for t, v in function:
        if t <= time:
            value = v
    return value


def brute_sum(functions, value=brute_value):
    times = sorted({t for function in functions for t, _ in function})
    return [[t, sum(value(function, t) for function in functions)] for t in times]


def random_function(rng, longest=6, latest=12):
    times = sorted(rng.sample(range(latest + 1), rng.randint(0, longest)))
    return [[t, rng.randint(-3, 3)] for t in times]


def add_lazily(functions):
    return list(iter_sum_of_step_functions(functions))


class TestTwoFunctions(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(add_step_functions(A, B), SUM_AB)
        self.assertEqual(add_step_functions([[5, 1]], [[5, 2]]), [[5, 3]])
        self.assertEqual(add_step_functions([], [[1, 7], [4, 2]]), [[1, 7], [4, 2]])

    def test_my_examples(self):
        self.assertEqual(add_step_functions([[4, 5]], [[9, -5]]), [[4, 0], [9, -5]])
        self.assertEqual(add_step_functions([[2, 1], [7, 1]], [[7, 4]]), [[2, 5], [7, 5]])

    def test_either_side_may_be_empty(self):
        self.assertEqual(add_step_functions([], []), [])
        self.assertEqual(add_step_functions(A, []), A)
        self.assertEqual(add_step_functions([], A), A)

    def test_order_of_the_inputs_does_not_matter(self):
        self.assertEqual(add_step_functions(B, A), SUM_AB)

    def test_result_shares_nothing_with_the_inputs(self):
        a, b = copy.deepcopy(A), []
        result = add_step_functions(a, b)
        result[0][1] = 99
        result.append([100, 1])
        self.assertEqual((a, b), (A, []))

    def test_inputs_are_unchanged(self):
        a, b = copy.deepcopy(A), copy.deepcopy(B)
        add_step_functions(a, b)
        self.assertEqual((a, b), (A, B))

    def test_source_limits(self):
        top = 10**9
        self.assertEqual(add_step_functions([[0, -10**4]], [[top, 10**4]]),
                         [[0, 0], [top, 10**4]])
        n = 10**5
        even = [[2 * i, 1] for i in range(n)]
        odd = [[2 * i + 1, 1] for i in range(n)]
        result = add_step_functions(even, odd)
        self.assertEqual(len(result), 2 * n)
        self.assertEqual(result[:-1], [[t, 2] for t in range(2 * n - 1)])
        self.assertEqual(result[-1], [2 * n - 1, 1])

    def test_generators_and_negative_timestamps(self):
        a = ([t, v] for t, v in [(-7, 2), (-1, 4), (3, 1)])
        b = ((t, v) for t, v in [(-1, 10), (0, 20)])
        self.assertEqual(add_step_functions(a, b), [[-7, 12], [-1, 14], [0, 21], [3, 1]])

    def test_bad_input(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    add_step_functions(bad, B)
                with self.assertRaises(ValueError):
                    add_step_functions([], bad)

    def test_random_against_the_definition(self):
        rng = random.Random(119)
        for _ in range(500):
            a, b = random_function(rng), random_function(rng)
            with self.subTest(a=a, b=b):
                result = add_step_functions(a, b)
                self.assertEqual(result, brute_sum([a, b]))
                # The sum must also be right between the checkpoints and after the end.
                for half in range(-1, 28):
                    time = half / 2
                    self.assertEqual(brute_value(result, time),
                                     brute_value(a, time) + brute_value(b, time))


class TestManyFunctions(unittest.TestCase):
    FORMS = (add_many_step_functions, add_lazily)

    def test_small_cases(self):
        for solve in self.FORMS:
            self.assertEqual(solve([]), [])
            self.assertEqual(solve([[]]), [])
            self.assertEqual(solve([[], A, []]), A)
            self.assertEqual(solve([A, B]), SUM_AB)

    def test_my_example(self):
        functions = [[[2, 1], [5, 4]], [[5, 10]], [[3, 7], [5, 0]]]
        for solve in self.FORMS:
            self.assertEqual(solve(functions), [[2, 18], [3, 21], [5, 14]])

    def test_mostly_empty_inputs_and_sums_of_zero(self):
        for solve in self.FORMS:
            self.assertEqual(solve([[]] * 700 + [A] + [[]] * 300), A)
            # A sum of 0 in the middle or at the end still has its checkpoint.
            self.assertEqual(solve([[[1, 5], [4, 2]], [[1, -5], [4, -2]]]), [[1, 0], [4, 0]])

    def test_same_timestamp_in_every_input(self):
        for count in range(1, 10):
            functions = [[[4, 1], [9, 2]] for _ in range(count)]
            for solve in self.FORMS:
                self.assertEqual(solve(functions), [[4, count], [9, 2 * count]])

    def test_inputs_are_unchanged(self):
        functions = [copy.deepcopy(A), copy.deepcopy(B), copy.deepcopy(A)]
        for solve in self.FORMS:
            solve(functions)
            self.assertEqual(functions, [A, B, A])
        add_many_step_functions(functions[:1])[0][1] = 99
        self.assertEqual(functions[0], A)

    def test_bad_input_anywhere(self):
        for solve in self.FORMS:
            for bad in BAD:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    solve([A, bad, B])

    def test_many_inputs(self):
        k, each = 500, 40
        functions = [[[k * i + j, 1] for i in range(each)] for j in range(k)]
        for solve in self.FORMS:
            result = solve(functions)
            self.assertEqual([t for t, _ in result], list(range(k * each)))
            self.assertEqual([v for _, v in result[-k:]], list(range(k, 0, -1)))
            self.assertEqual({v for _, v in result[:-k]}, {k})

    def test_random_against_the_definition(self):
        rng = random.Random(1190)
        for _ in range(300):
            functions = [random_function(rng) for _ in range(rng.randint(0, 7))]
            for solve in self.FORMS:
                with self.subTest(functions=functions):
                    self.assertEqual(solve(functions), brute_sum(functions))


class TestLazyReading(unittest.TestCase):
    def test_inputs_without_an_end(self):
        even = ([t, 1] for t in itertools.count(0, 2))
        third = ([t, t] for t in itertools.count(0, 3))
        merged = iter_sum_of_step_functions([even, third])
        self.assertEqual(list(islice(merged, 5)),
                         [[0, 1], [2, 4], [3, 4], [4, 7], [6, 7]])

    def test_reads_at_most_one_checkpoint_ahead(self):
        read = []

        def function():
            for t in range(1000):
                read.append(t)
                yield [t, 1]

        merged = iter_sum_of_step_functions([function()])
        for _ in range(10):
            next(merged)
        self.assertLessEqual(len(read), 11)


class TestValueAt(unittest.TestCase):
    def test_boundaries(self):
        for time, want in [(0, 3), (1, 3), (2, 1), (3, 1), (4, 3), (5, 3), (6, 4),
                           (7, 1), (10, 1), (11, 0), (10**9, 0)]:
            with self.subTest(time=time):
                self.assertEqual(value_at(A, time), want)
        self.assertEqual(value_at([], 5), 0)

    def test_random_against_the_definition(self):
        rng = random.Random(7)
        for _ in range(200):
            function = random_function(rng)
            for time in range(-1, 14):
                self.assertEqual(value_at(function, time), brute_value(function, time))


class TestDropRepeatedValues(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(drop_repeated_values(SUM_AB),
                         [[1, 6], [3, 4], [5, 6], [6, 7], [10, 3], [11, 2]])
        self.assertEqual(drop_repeated_values([[1, 2], [4, 2], [9, 2]]), [[9, 2]])
        self.assertEqual(drop_repeated_values([[1, 2], [4, 0]]), [[1, 2], [4, 0]])
        self.assertEqual(drop_repeated_values([]), [])

    def test_input_is_unchanged(self):
        function = [[1, 2], [4, 2]]
        drop_repeated_values(function)
        self.assertEqual(function, [[1, 2], [4, 2]])

    def test_bad_input(self):
        for bad in BAD:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                drop_repeated_values(bad)

    def test_random_same_values_and_no_repeats(self):
        rng = random.Random(8)
        for _ in range(300):
            function = random_function(rng)
            short = drop_repeated_values(function)
            for half in range(-1, 28):
                self.assertEqual(brute_value(short, half / 2), brute_value(function, half / 2))
            self.assertTrue(all(x[1] != y[1] for x, y in zip(short, short[1:])))
            self.assertEqual(short[-1:], function[-1:])


class TestValuesThatStartAtCheckpoints(unittest.TestCase):
    def test_example(self):
        self.assertEqual(add_functions_that_start_at_checkpoints(A, B),
                         [[1, 3], [2, 6], [3, 4], [5, 6], [6, 7], [10, 4], [11, 3]])

    def test_empty_inputs(self):
        self.assertEqual(add_functions_that_start_at_checkpoints([], []), [])
        self.assertEqual(add_functions_that_start_at_checkpoints(A, []), A)
        self.assertEqual(add_functions_that_start_at_checkpoints([], A), A)

    def test_bad_input(self):
        for bad in BAD:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                add_functions_that_start_at_checkpoints(A, bad)

    def test_random_against_the_definition(self):
        rng = random.Random(9)
        for _ in range(300):
            a, b = random_function(rng), random_function(rng)
            self.assertEqual(add_functions_that_start_at_checkpoints(a, b),
                             brute_sum([a, b], brute_value_from_start))


if __name__ == "__main__":
    unittest.main()
