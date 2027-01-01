import random
import unittest
from itertools import combinations

from solution import (
    MAX_V1_STRINGS,
    MAX_V2_STRINGS,
    largest_count_with_reuse,
    largest_subset,
    largest_subset_size,
    largest_subset_size_v1,
    largest_subset_size_v2,
)

# (strs, m, n, expected). The first six rows are the examples in question.md.
CASES = [
    (["0", "1", "01", "0011", "110"], 3, 3, 3),
    (["01", "000", "111"], 3, 3, 2),
    (["10", "10", "10"], 2, 2, 2),
    (["0"], 2, 0, 1),
    (["111"], 5, 2, 0),
    ([], 4, 4, 0),
    ([], 0, 0, 0),
    (["1"], 0, 2, 1),
    (["0", "1"], 0, 0, 0),
    (["", "0", ""], 0, 0, 2),
    (["", "0"], 1, 0, 2),
    (["0011"], 2, 2, 1),
    (["0011"], 1, 2, 0),
    (["0011"], 2, 1, 0),
    (["0", "00", "000"], 3, 0, 2),
    (["1", "11", "111"], 0, 5, 2),
    (["0", "1", "01"], 100, 100, 3),
]
SIZE_FUNCTIONS = (
    largest_subset_size,
    largest_subset_size_v1,
    largest_subset_size_v2,
)
ALL_FUNCTIONS = SIZE_FUNCTIONS + (largest_subset, largest_count_with_reuse)


def oracle_size(strs, m, n):
    """Try every subset, from the largest size down."""
    for size in range(len(strs), 0, -1):
        for group in combinations(strs, size):
            joined = "".join(group)
            if joined.count("0") <= m and joined.count("1") <= n:
                return size
    return 0


def oracle_reuse(strs, m, n):
    """Try every next pick from every budget, without saving any result."""
    best = 0
    for text in strs:
        zeros, ones = text.count("0"), text.count("1")
        if zeros <= m and ones <= n:
            best = max(best, 1 + oracle_reuse(strs, m - zeros, n - ones))
    return best


def random_strings(rng, count, min_length, max_length):
    return [
        "".join(rng.choice("01") for _ in range(rng.randint(min_length, max_length)))
        for _ in range(count)
    ]


class SizeTests(unittest.TestCase):
    def test_examples_and_edges(self):
        for function in SIZE_FUNCTIONS:
            for strs, m, n, expected in CASES:
                with self.subTest(function=function.__name__, strs=strs, m=m, n=n):
                    self.assertEqual(function(strs, m, n), expected)

    def test_random_against_every_subset(self):
        rng = random.Random(60)
        for _ in range(400):
            strs = random_strings(rng, rng.randint(0, 8), 0, 5)
            m, n = rng.randint(0, 9), rng.randint(0, 9)
            expected = oracle_size(strs, m, n)
            for function in SIZE_FUNCTIONS:
                with self.subTest(function=function.__name__, strs=strs, m=m, n=n):
                    self.assertEqual(function(strs, m, n), expected)

    def test_input_order_does_not_matter(self):
        rng = random.Random(61)
        strs = random_strings(rng, 40, 1, 8)
        expected = largest_subset_size(strs, 20, 25)
        for _ in range(5):
            rng.shuffle(strs)
            self.assertEqual(largest_subset_size(strs, 20, 25), expected)

    def test_shortest_first_and_single_budget_traps(self):
        cases = [
            # Taking all four copies of "01" first leaves room for only two more picks.
            (["01"] * 4 + ["000"] * 3 + ["111"] * 3, 9, 9, 7),
            # One character is free, and the other one decides everything.
            (["0" * 50 + "1", "11", "1", "0" * 50], 100, 2, 3),
            (["0" * 50 + "1", "11", "1", "0" * 50], 99, 2, 2),
        ]
        for function in SIZE_FUNCTIONS:
            for strs, m, n, expected in cases:
                with self.subTest(function=function.__name__, m=m, n=n):
                    self.assertEqual(oracle_size(strs, m, n), expected)
                    self.assertEqual(function(strs, m, n), expected)

    def test_all_equal_strings_at_the_exact_budget(self):
        strs = ["001"] * 12
        for function in SIZE_FUNCTIONS:
            self.assertEqual(function(strs, 10, 5), 5)
            self.assertEqual(function(strs, 9, 5), 4)
            self.assertEqual(function(strs, 10, 4), 4)

    def test_assumed_maximum_size(self):
        # Each pair of picks costs one zero and one one, so 200 picks fit.
        strs = ["0"] * 300 + ["1"] * 300
        self.assertEqual(largest_subset_size(strs, 100, 100), 200)

    def test_huge_budgets(self):
        strs = ["0", "1", "0011"]
        self.assertEqual(largest_subset_size(strs, 10**12, 10**12), 3)
        self.assertEqual(largest_subset_size(strs, 10**12, 2), 2)
        self.assertEqual(largest_subset_size_v2(strs, 10**12, 10**12), 3)
        self.assertEqual(largest_subset(strs, 10**12, 10**12), [0, 1, 2])


class StagedLimitTests(unittest.TestCase):
    def test_v1_limit(self):
        strs = ["000"] * MAX_V1_STRINGS
        self.assertEqual(largest_subset_size_v1(strs, 6, 0), 2)
        with self.assertRaises(ValueError):
            largest_subset_size_v1(strs + ["0"], 6, 0)

    def test_v2_limit(self):
        strs = ["01"] * MAX_V2_STRINGS
        self.assertEqual(largest_subset_size_v2(strs, 10, 12), 10)
        with self.assertRaises(ValueError):
            largest_subset_size_v2(strs + ["0"], 10, 12)

    def test_v2_limit_from_a_deep_caller(self):
        # The longest allowed list must fit when the caller is 100 calls deep.
        strs = ["01"] * MAX_V2_STRINGS

        def call_from_depth(depth):
            if depth == 0:
                return largest_subset_size_v2(strs, 100, 100)
            return call_from_depth(depth - 1)

        self.assertEqual(call_from_depth(100), 100)


class SelectionTests(unittest.TestCase):
    def check_selection(self, strs, m, n, expected_size):
        chosen = largest_subset(strs, m, n)
        self.assertEqual(len(chosen), expected_size)
        self.assertEqual(chosen, sorted(set(chosen)))
        self.assertTrue(all(0 <= index < len(strs) for index in chosen))
        joined = "".join(strs[index] for index in chosen)
        self.assertLessEqual(joined.count("0"), m)
        self.assertLessEqual(joined.count("1"), n)

    def test_examples_and_edges(self):
        for strs, m, n, expected in CASES:
            with self.subTest(strs=strs, m=m, n=n):
                self.check_selection(strs, m, n, expected)

    def test_only_one_answer(self):
        self.assertEqual(largest_subset(["01", "000", "111"], 3, 3), [1, 2])

    def test_random(self):
        rng = random.Random(62)
        for _ in range(400):
            strs = random_strings(rng, rng.randint(0, 8), 0, 5)
            m, n = rng.randint(0, 9), rng.randint(0, 9)
            with self.subTest(strs=strs, m=m, n=n):
                self.check_selection(strs, m, n, oracle_size(strs, m, n))


class ReuseTests(unittest.TestCase):
    def test_fixed_cases(self):
        for strs, m, n, expected in [
            (["0"], 2, 0, 2),
            (["01", "0"], 3, 1, 3),
            (["01", "000", "111"], 3, 3, 3),
            (["0011"], 1, 9, 0),
            (["1", "1"], 0, 5, 5),
            ([], 5, 5, 0),
        ]:
            with self.subTest(strs=strs, m=m, n=n):
                self.assertEqual(largest_count_with_reuse(strs, m, n), expected)

    def test_random(self):
        rng = random.Random(63)
        for _ in range(200):
            strs = random_strings(rng, rng.randint(0, 3), 1, 4)
            m, n = rng.randint(0, 4), rng.randint(0, 4)
            with self.subTest(strs=strs, m=m, n=n):
                self.assertEqual(
                    largest_count_with_reuse(strs, m, n), oracle_reuse(strs, m, n)
                )

    def test_empty_string_is_rejected(self):
        with self.assertRaises(ValueError):
            largest_count_with_reuse(["0", ""], 3, 3)


class ValidationTests(unittest.TestCase):
    def test_bad_budgets(self):
        for function in ALL_FUNCTIONS:
            for m, n in [(-1, 0), (0, -1), (1.5, 1), (1, "1"), (True, 1), (1, None)]:
                with self.subTest(function=function.__name__, m=m, n=n):
                    with self.assertRaises(ValueError):
                        function(["0"], m, n)

    def test_bad_strings(self):
        # "\u0661" is the Arabic-Indic digit one, which str.isdigit accepts.
        for function in ALL_FUNCTIONS:
            for strs in ["01", ["2"], ["0 1"], ["0", "a"], ["\u0661"], [0], [None]]:
                with self.subTest(function=function.__name__, strs=strs):
                    with self.assertRaises(ValueError):
                        function(strs, 3, 3)

    def test_input_is_not_changed(self):
        for function in ALL_FUNCTIONS:
            strs = ["01", "0", "111"]
            function(strs, 2, 2)
            self.assertEqual(strs, ["01", "0", "111"])


if __name__ == "__main__":
    unittest.main()
