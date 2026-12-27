import random
import unittest
from itertools import combinations

from solution import (
    JobStream,
    chosen_jobs,
    max_profit,
    max_profit_with_limit,
    max_profit_with_rest,
)

FIRST = ([1, 2, 4, 6], [4, 5, 6, 8], [30, 60, 40, 20])


def is_valid(starts, ends, chosen, rest=0):
    """Check every pair directly from the definition of overlap."""
    return all(
        ends[a] + rest <= starts[b] or ends[b] + rest <= starts[a]
        for a, b in combinations(chosen, 2)
    )


def brute_force(starts, ends, pay, rest=0, limit=None):
    """Try every subset of the jobs."""
    n = len(starts)
    top = n if limit is None else min(limit, n)
    return max(
        sum(pay[i] for i in subset)
        for size in range(top + 1)
        for subset in combinations(range(n), size)
        if is_valid(starts, ends, subset, rest)
    )


def random_jobs(rng, max_jobs=8, max_time=12):
    n = rng.randint(0, max_jobs)
    starts = [rng.randint(0, max_time) for _ in range(n)]
    ends = [s + rng.randint(1, 5) for s in starts]
    return starts, ends, [rng.randint(0, 9) for _ in range(n)]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit(*FIRST), 90)
        self.assertEqual(
            max_profit([1, 1, 4, 7], [10, 4, 7, 10], [100, 40, 40, 40]), 120
        )
        self.assertEqual(max_profit([1, 1, 1], [2, 3, 4], [5, 6, 4]), 6)
        self.assertEqual(max_profit([5], [9], [7]), 7)
        self.assertEqual(max_profit([], [], []), 0)

    def test_touching_is_allowed_but_one_unit_of_overlap_is_not(self):
        self.assertEqual(max_profit([1, 3], [3, 5], [4, 5]), 9)
        self.assertEqual(max_profit([1, 2], [3, 5], [4, 5]), 5)

    def test_input_order_does_not_matter(self):
        self.assertEqual(max_profit([6, 1, 4, 2], [8, 4, 6, 5], [20, 30, 40, 60]), 90)

    def test_pay_per_time_unit_is_a_trap(self):
        self.assertEqual(max_profit([1, 1], [2, 10], [3, 18]), 18)

    def test_identical_and_nested_jobs(self):
        self.assertEqual(max_profit([2, 2, 2], [4, 4, 4], [5, 5, 5]), 5)
        self.assertEqual(max_profit([1, 3], [9, 4], [5, 8]), 8)

    def test_input_is_not_changed(self):
        starts, ends, pay = [6, 1], [8, 4], [20, 30]
        max_profit(starts, ends, pay)
        self.assertEqual((starts, ends, pay), ([6, 1], [8, 4], [20, 30]))

    def test_invalid_input(self):
        for bad in (
            ([1], [2, 3], [4]),
            ([1], [2], []),
            ([], [2], [4]),
            ([3], [3], [1]),
            ([4], [3], [1]),
            ([1], [2], [-1]),
        ):
            for function in (max_profit, chosen_jobs):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(*bad)

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(1500):
            jobs = random_jobs(rng)
            self.assertEqual(max_profit(*jobs), brute_force(*jobs), jobs)

    def test_large_chain(self):
        n = 50_000
        starts = list(range(1, n + 1))
        random.Random(5).shuffle(starts)
        ends = [s + 1 for s in starts]
        self.assertEqual(max_profit(starts, ends, [2] * n), 2 * n)
        self.assertEqual(len(chosen_jobs(starts, ends, [2] * n)), n)


class ChosenJobsTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(chosen_jobs(*FIRST), [0, 2, 3])
        self.assertEqual(chosen_jobs([], [], []), [])
        self.assertEqual(chosen_jobs([6, 1, 4, 2], [8, 4, 6, 5], [20, 30, 40, 60]), [1, 2, 0])

    def test_random_sets_are_valid_and_best(self):
        rng = random.Random(22)
        for _ in range(1000):
            starts, ends, pay = random_jobs(rng)
            chosen = chosen_jobs(starts, ends, pay)
            self.assertEqual(len(set(chosen)), len(chosen))
            self.assertTrue(all(0 <= i < len(starts) for i in chosen))
            self.assertTrue(is_valid(starts, ends, chosen))
            self.assertEqual(chosen, sorted(chosen, key=lambda i: starts[i]))
            self.assertEqual(
                sum(pay[i] for i in chosen), brute_force(starts, ends, pay)
            )


class RestTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_with_rest(*FIRST, 0), 90)
        self.assertEqual(max_profit_with_rest(*FIRST, 1), 80)

    def test_exact_rest_is_enough(self):
        self.assertEqual(max_profit_with_rest([1, 5], [3, 6], [4, 5], 2), 9)
        self.assertEqual(max_profit_with_rest([1, 5], [3, 6], [4, 5], 3), 5)

    def test_negative_rest(self):
        with self.assertRaises(ValueError):
            max_profit_with_rest(*FIRST, -1)

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(1000):
            jobs, rest = random_jobs(rng), rng.randint(0, 4)
            self.assertEqual(
                max_profit_with_rest(*jobs, rest), brute_force(*jobs, rest=rest)
            )


class LimitTests(unittest.TestCase):
    def test_examples(self):
        results = [max_profit_with_limit(*FIRST, k) for k in (0, 1, 2, 3, 99)]
        self.assertEqual(results, [0, 60, 80, 90, 90])

    def test_no_jobs_and_negative_limit(self):
        self.assertEqual(max_profit_with_limit([], [], [], 3), 0)
        with self.assertRaises(ValueError):
            max_profit_with_limit(*FIRST, -1)

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(1000):
            jobs, limit = random_jobs(rng), rng.randint(0, 5)
            self.assertEqual(
                max_profit_with_limit(*jobs, limit), brute_force(*jobs, limit=limit)
            )


class StreamTests(unittest.TestCase):
    def test_example(self):
        stream = JobStream()
        self.assertEqual([stream.add(*job) for job in zip(*FIRST)], [30, 60, 70, 90])

    def test_rejected_jobs_change_nothing(self):
        stream = JobStream()
        self.assertEqual(stream.add(1, 5, 10), 10)
        for bad in ((1, 4, 3), (6, 6, 3), (7, 6, 3), (6, 8, -1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stream.add(*bad)
        self.assertEqual(stream.add(2, 5, 12), 12)  # An equal end is allowed.
        self.assertEqual(stream.add(5, 6, 1), 13)

    def test_random_prefixes_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(300):
            jobs = sorted(zip(*random_jobs(rng)), key=lambda job: job[1])
            stream = JobStream()
            for count, job in enumerate(jobs, 1):
                starts, ends, pay = zip(*jobs[:count])
                self.assertEqual(stream.add(*job), brute_force(starts, ends, pay))


class AdversarialTests(unittest.TestCase):
    def test_zero_and_negative_times(self):
        jobs = ([-5, 0, -2], [0, 3, 1], [4, 5, 8])
        self.assertEqual(max_profit(*jobs), 9)
        self.assertEqual(chosen_jobs(*jobs), [0, 1])
        self.assertEqual(max_profit_with_rest(*jobs, 1), 8)

    def test_every_job_is_needed_at_the_exact_limit(self):
        jobs = ([1, 2, 3, 4], [2, 3, 4, 5], [1, 1, 1, 1])
        results = [max_profit_with_limit(*jobs, k) for k in (3, 4, 5)]
        self.assertEqual(results, [3, 4, 4])

    def test_equal_ends_with_different_starts(self):
        # Jobs 1 and 2 end together, and only the later start fits after job 0.
        jobs = ([1, 2, 4], [4, 9, 9], [5, 7, 3])
        self.assertEqual(max_profit(*jobs), 8)
        self.assertEqual(chosen_jobs(*jobs), [0, 2])

    def test_jobs_that_pay_nothing(self):
        jobs = ([1, 2, 3], [2, 3, 4], [0, 0, 0])
        self.assertEqual(max_profit(*jobs), 0)
        self.assertEqual(max_profit_with_limit(*jobs, 2), 0)


if __name__ == "__main__":
    unittest.main()
