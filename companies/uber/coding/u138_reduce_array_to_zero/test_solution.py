import itertools
import random
import time
import unittest

from solution import (
    can_reach_zero,
    fewest_leading_queries,
    fewest_leading_queries_second_method,
    most_removable_queries,
)

LEADING = (fewest_leading_queries, fewest_leading_queries_second_method)


def reachable_by_search(nums, queries):
    """Follow every choice of every index through all queries, with no formula."""
    for j, start in enumerate(nums):
        left_over = {start}
        for left, right, value in queries:
            if left <= j <= right:
                left_over = {
                    x - amount for x in left_over for amount in range(value + 1)
                }
        if 0 not in left_over:
            return False
    return True


def brute_leading(nums, queries):
    for k in range(len(queries) + 1):
        if reachable_by_search(nums, queries[:k]):
            return k
    return -1


def brute_removable(nums, ranges):
    """Try every subset of ranges to keep, smallest subsets first."""
    for size in range(len(ranges) + 1):
        for kept in itertools.combinations(ranges, size):
            if reachable_by_search(nums, [[*pair, 1] for pair in kept]):
                return len(ranges) - size
    return -1


def random_range(rng, n):
    left = rng.randrange(n)
    return [left, rng.randrange(left, n)]


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertIs(can_reach_zero([1, 0, 1], [[0, 2, 1]]), True)
        self.assertIs(can_reach_zero([4, 3, 2, 1], [[1, 3, 2], [0, 2, 1]]), False)
        self.assertIs(can_reach_zero([2, 2], [[0, 1, 1], [0, 1, 1]]), True)

    def test_own_examples(self):
        self.assertIs(can_reach_zero([0, 3, 0], [[1, 1, 5]]), True)
        self.assertIs(can_reach_zero([1, 1, 1], [[0, 1, 9]]), False)
        self.assertIs(can_reach_zero([0, 0], []), True)

    def test_no_queries(self):
        self.assertIs(can_reach_zero([0], []), True)
        self.assertIs(can_reach_zero([1], []), False)
        self.assertIs(can_reach_zero([0, 0, 1], []), False)

    def test_exact_capacity_and_one_below(self):
        self.assertIs(can_reach_zero([5], [[0, 0, 2], [0, 0, 3]]), True)
        self.assertIs(can_reach_zero([6], [[0, 0, 2], [0, 0, 3]]), False)

    def test_both_ends_of_a_range_are_covered_and_nothing_more(self):
        query = [[1, 3, 1]]
        for j in range(5):
            nums = [0] * 5
            nums[j] = 1
            with self.subTest(index=j):
                self.assertIs(can_reach_zero(nums, query), 1 <= j <= 3)

    def test_queries_with_value_zero(self):
        self.assertIs(can_reach_zero([0, 0], [[0, 1, 0]]), True)
        self.assertIs(can_reach_zero([0, 1], [[0, 1, 0]]), False)

    def test_neighboring_ranges_do_not_add_up(self):
        self.assertIs(can_reach_zero([1, 2, 1], [[0, 1, 1], [1, 2, 1]]), True)
        self.assertIs(can_reach_zero([1, 2, 1], [[0, 0, 1], [1, 2, 1]]), False)

    def test_ranges_that_start_right_after_another_one_ends(self):
        nums = [3, 3, 3, 3]
        exact = [[0, 0, 3], [1, 1, 3], [2, 3, 3]]
        self.assertIs(can_reach_zero(nums, exact), True)
        for i in range(3):
            weaker = [query[:] for query in exact]
            weaker[i][2] = 2
            with self.subTest(weaker=i):
                self.assertIs(can_reach_zero(nums, weaker), False)

    def test_empty_array(self):
        self.assertIs(can_reach_zero([], []), True)
        with self.assertRaises(ValueError):
            can_reach_zero([], [[0, 0, 1]])

    def test_largest_size(self):
        n = 100_000
        queries = [[0, n - 1, 10_000]] * n
        began = time.perf_counter()
        self.assertIs(can_reach_zero([10**9] * n, queries), True)
        self.assertIs(can_reach_zero([10**9] * (n - 1) + [10**9 + 1], queries), False)
        self.assertLess(time.perf_counter() - began, 3)

    def test_inputs_are_not_changed(self):
        nums, queries = [2, 1], [[0, 1, 1], [0, 0, 1]]
        can_reach_zero(nums, queries)
        for function in LEADING:
            function(nums, queries)
        self.assertEqual((nums, queries), ([2, 1], [[0, 1, 1], [0, 0, 1]]))


class LeadingTests(unittest.TestCase):
    def check(self, nums, queries, expected):
        for function in LEADING:
            with self.subTest(function=function.__name__, nums=nums[:8]):
                self.assertEqual(function(nums, queries), expected)

    def test_examples(self):
        self.check([2, 0, 1], [[0, 0, 1], [2, 2, 1], [0, 1, 1], [0, 2, 4]], 3)
        self.check([4, 3, 2, 1], [[1, 3, 2], [0, 2, 1]], -1)
        self.check([0, 0], [[0, 1, 5]], 0)

    def test_every_query_is_needed(self):
        self.check([3], [[0, 0, 1]] * 3, 3)
        self.check([4], [[0, 0, 1]] * 3, -1)

    def test_useless_queries_before_a_useful_one_still_count(self):
        self.check([0, 0, 1], [[0, 1, 9], [0, 0, 9], [1, 2, 1]], 3)

    def test_stored_range_covers_a_later_index(self):
        # The first query helps only index 2, and the third one starts before index 1.
        self.check([0, 2, 2], [[2, 2, 2], [0, 0, 7], [0, 2, 1], [1, 1, 1]], 4)
        self.check([1, 0, 0, 5], [[3, 3, 5], [1, 2, 9], [0, 0, 1], [0, 3, 9]], 3)

    def test_last_index_decides(self):
        self.check([1, 0, 0, 2], [[0, 3, 1], [0, 2, 5], [3, 3, 1]], 3)

    def test_largest_size(self):
        n = 100_000
        queries = [[0, n - 1, 10_000]] * n
        self.assertEqual(
            fewest_leading_queries_second_method([10**9 - 10_000] * n, queries), n - 1
        )


class RemovableTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            most_removable_queries([1, 2, 1], [[0, 1], [1, 2], [0, 2], [1, 1]]), 2
        )
        self.assertEqual(most_removable_queries([0, 2], [[0, 1], [0, 0]]), -1)
        self.assertEqual(most_removable_queries([0, 0], [[0, 1], [1, 1]]), 2)
        self.assertEqual(most_removable_queries([0], []), 0)
        self.assertEqual(most_removable_queries([1], []), -1)

    def test_range_that_ended_cannot_help_later(self):
        self.assertEqual(most_removable_queries([0, 0, 1], [[0, 1]]), -1)
        self.assertEqual(most_removable_queries([1, 0, 1], [[0, 0], [0, 1]]), -1)

    def test_long_ranges_are_kept_first(self):
        self.assertEqual(
            most_removable_queries([1, 1, 1], [[0, 0], [0, 1], [0, 2], [2, 2]]), 3
        )

    def test_ranges_may_come_in_any_order(self):
        ranges = [[2, 2], [0, 2], [0, 0], [1, 2]]
        for order in itertools.permutations(ranges):
            self.assertEqual(most_removable_queries([1, 1, 2], list(order)), 2)


class InvalidInputTests(unittest.TestCase):
    def test_bad_numbers(self):
        for nums in ([-1], [1, -2], [1.0], ["1"], [True], [None]):
            for function in (can_reach_zero, most_removable_queries) + LEADING:
                with self.subTest(nums=nums, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(nums, [])

    def test_bad_queries(self):
        bad = (
            [-1, 0, 1], [0, 2, 1], [1, 0, 1], [0, 0, -1], [0, 1], [0, 0, 1, 1],
            [0.0, 1, 1], [0, 1.0, 1], [0, 1, 1.5], [False, 1, 1], [0, True, 1],
            [0, 1, True],
        )
        for query in bad:
            for function in (can_reach_zero,) + LEADING:
                with self.subTest(query=query, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([0, 0], [[0, 1, 1], query])

    def test_bad_ranges(self):
        for pair in ([-1, 0], [0, 2], [1, 0], [0], [0, 1, 1], [0, 1.0], [False, 1]):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                most_removable_queries([0, 0], [[0, 1], pair])


class RandomTests(unittest.TestCase):
    def test_base_and_leading_against_all_choices(self):
        rng = random.Random(138)
        seen = {True: 0, False: 0}
        for _ in range(1500):
            n = rng.randint(1, 5)
            queries = [
                random_range(rng, n) + [rng.randint(0, 3)]
                for _ in range(rng.randint(0, 6))
            ]
            nums = [rng.choice([0, 0, 1, 2, 3, 4]) for _ in range(n)]
            with self.subTest(nums=nums, queries=queries):
                possible = reachable_by_search(nums, queries)
                seen[possible] += 1
                self.assertIs(can_reach_zero(nums, queries), possible)
                expected = brute_leading(nums, queries)
                for function in LEADING:
                    self.assertEqual(function(nums, queries), expected)
        self.assertGreater(min(seen.values()), 200)

    def test_removable_against_all_subsets(self):
        rng = random.Random(3362)
        for _ in range(700):
            n = rng.randint(1, 5)
            ranges = [random_range(rng, n) for _ in range(rng.randint(0, 6))]
            nums = [rng.choice([0, 0, 1, 1, 2]) for _ in range(n)]
            with self.subTest(nums=nums, ranges=ranges):
                self.assertEqual(
                    most_removable_queries(nums, ranges), brute_removable(nums, ranges)
                )


if __name__ == "__main__":
    unittest.main()
