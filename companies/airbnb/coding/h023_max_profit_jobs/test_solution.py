"""Tests for h023. The oracles are written here and share no code with the solution."""

import random
import time
import unittest
from itertools import combinations

from solution import (
    ProfitTracker,
    best_schedule,
    max_profit,
    max_profit_at_most_k,
    max_profit_in_horizon,
    max_profit_with_gap,
    max_profit_with_workers,
)

SEED = 23023

EXAMPLES = [
    ([(1, 3, 50), (2, 5, 20), (3, 10, 100), (6, 19, 200)], 250),  # the reported input
    ([(1, 4, 30), (3, 6, 45), (4, 7, 25), (6, 9, 20)], 65),
    ([(0, 10, 90), (0, 4, 30), (4, 8, 40), (8, 10, 15)], 90),
    ([(5, 6, 3), (2, 5, 8)], 11),
    ([(1, 5, 10), (1, 5, 12)], 12),
    ([(2, 4, 7), (2, 4, 7), (2, 4, 7)], 7),
    ([], 0),
]

BAD_JOBS = [(3, 3, 5), (4, 3, 5), (1, 2), (1, 2, 3, 4), (1.0, 2, 3), (1, 2, "3"), (False, 2, 3), 7]


def fits_together(jobs, gap=0):
    return all(a[1] + gap <= b[0] or b[1] + gap <= a[0] for a, b in combinations(jobs, 2))


def brute(jobs, gap=0, limit=None):
    """Try every subset."""
    limit = len(jobs) if limit is None else min(limit, len(jobs))
    return max(
        sum(job[2] for job in subset)
        for size in range(limit + 1)
        for subset in combinations(jobs, size)
        if fits_together(subset, gap)
    )


def brute_workers(jobs, workers):
    """Give each job to nobody or to one worker, and try every assignment."""

    def search(i, hands):
        if i == len(jobs):
            return 0
        best = search(i + 1, hands)
        for w, held in enumerate(hands):
            if fits_together(held + (jobs[i],)):
                new_hands = hands[:w] + (held + (jobs[i],),) + hands[w + 1:]
                best = max(best, jobs[i][2] + search(i + 1, new_hands))
        return best

    return search(0, ((),) * workers)


def random_jobs(rng, most, horizon=10, low=-3):
    jobs = []
    for _ in range(rng.randint(0, most)):
        start = rng.randint(0, horizon - 1)
        jobs.append((start, rng.randint(start + 1, horizon), rng.randint(low, 12)))
    return jobs


class TestBase(unittest.TestCase):
    def test_examples(self):
        for jobs, expected in EXAMPLES:
            with self.subTest(jobs=jobs):
                self.assertEqual(max_profit(jobs), expected)

    def test_single_job(self):
        self.assertEqual(max_profit([(3, 8, 7)]), 7)

    def test_overlap_by_one_unit(self):
        self.assertEqual(max_profit([(0, 5, 4), (4, 9, 6)]), 6)

    def test_unhelpful_profits(self):
        self.assertEqual(max_profit([(0, 1, -5), (1, 2, 0)]), 0)
        self.assertEqual(max_profit([(0, 1, 5), (1, 2, -4), (2, 3, 6)]), 11)

    def test_negative_and_large_times(self):
        self.assertEqual(max_profit([(-10**9, 0, 2), (0, 10**9, 3), (-1, 1, 4)]), 5)

    def test_input_is_not_changed(self):
        jobs = [(5, 6, 3), (2, 5, 8)]
        max_profit(jobs)
        self.assertEqual(jobs, [(5, 6, 3), (2, 5, 8)])

    def test_bad_jobs(self):
        for job in BAD_JOBS:
            for call in (
                max_profit,
                best_schedule,
                lambda jobs: max_profit_with_gap(jobs, 1),
                lambda jobs: max_profit_at_most_k(jobs, 1),
                lambda jobs: max_profit_with_workers(jobs, 1),
                lambda jobs: max_profit_in_horizon(jobs, 10),
            ):
                # No subTest here: the first failure stops the test, so a missing
                # check cannot send a later call into an endless loop.
                with self.assertRaises(ValueError, msg=job):
                    call([(0, 1, 1), job])

    def test_random_against_brute_force(self):
        rng = random.Random(SEED)
        for _ in range(600):
            jobs = random_jobs(rng, 8)
            self.assertEqual(max_profit(jobs), brute(jobs), jobs)

    def test_large_input(self):
        rng = random.Random(SEED)
        jobs = [(3 * i, 3 * i + 3, 2) for i in range(100_000)]
        rng.shuffle(jobs)
        began = time.perf_counter()
        self.assertEqual(max_profit(jobs), 200_000)
        self.assertLess(time.perf_counter() - began, 5)


class TestAdversarial(unittest.TestCase):
    def test_profits_beyond_float_precision(self):
        big = 2**60
        jobs = [(0, 2, big + 1), (1, 3, big), (2, 4, big + 3), (0, 4, 2 * big + 3)]
        self.assertEqual(max_profit(jobs), 2 * big + 4)
        self.assertEqual(max_profit_with_workers(jobs, 1), 2 * big + 4)
        self.assertEqual(max_profit_with_workers(jobs, 2), 4 * big + 7)
        self.assertEqual(max_profit_with_workers([(0, 1, big), (0, 1, 1)], 2), big + 1)

    def test_identical_jobs_are_separate_jobs(self):
        jobs = [(0, 2, 5)] * 4
        self.assertEqual(max_profit(jobs), 5)
        self.assertEqual(max_profit_at_most_k(jobs, 4), 5)
        self.assertEqual([max_profit_with_workers(jobs, w) for w in (1, 3, 9)], [5, 15, 20])
        self.assertEqual(len(best_schedule(jobs)[1]), 1)

    def test_nested_jobs_with_equal_ends(self):
        # The short job ends together with the long one and starts at a touch point.
        jobs = [(0, 9, 10), (7, 9, 4), (0, 7, 7), (8, 9, 1)]
        self.assertEqual(max_profit(jobs), 11)
        self.assertEqual(best_schedule(jobs), (11, [2, 1]))

    def test_gap_with_negative_times(self):
        jobs = [(-9, -5, 3), (-3, 0, 4)]
        self.assertEqual(max_profit_with_gap(jobs, 2), 7)
        self.assertEqual(max_profit_with_gap(jobs, 3), 4)
        self.assertEqual(max_profit_with_gap(jobs, 10**12), 4)


    def test_a_chain_beats_the_best_single_job_only_by_touching(self):
        # Every start equals an earlier end, so one strict comparison loses the chain.
        chain = [(i, i + 1, 1) for i in range(9)]
        jobs = [(0, 9, 8)] + chain[::-1]
        self.assertEqual(max_profit(jobs), 9)
        self.assertEqual(max_profit_with_gap(jobs, 1), 8)
        self.assertEqual(max_profit_at_most_k(jobs, 8), 8)
        self.assertEqual(max_profit_at_most_k(jobs, 9), 9)
        self.assertEqual(max_profit_in_horizon(jobs, 9), 9)
        self.assertEqual(max_profit_with_workers(jobs, 2), 17)

    def test_an_early_start_with_a_late_end_hides_nothing(self):
        # Sorting by start time and searching the ends fails on this input.
        jobs = [(0, 100, 1), (1, 2, 5), (2, 3, 5), (3, 4, 5), (99, 101, 5)]
        self.assertEqual(max_profit(jobs), 20)
        self.assertEqual(best_schedule(jobs), (20, [1, 2, 3, 4]))
        self.assertEqual(max_profit_with_workers(jobs, 2), 21)


class TestSchedule(unittest.TestCase):
    def check(self, jobs, expected):
        profit, positions = best_schedule(jobs)
        chosen = [jobs[i] for i in positions]
        self.assertEqual(profit, expected, jobs)
        self.assertEqual(sum(job[2] for job in chosen), expected, jobs)
        self.assertEqual(len(set(positions)), len(positions))
        self.assertTrue(all(0 <= i < len(jobs) for i in positions))
        self.assertTrue(fits_together(chosen), jobs)
        self.assertEqual(chosen, sorted(chosen))
        self.assertTrue(all(job[2] > 0 for job in chosen), jobs)

    def test_examples(self):
        for jobs, expected in EXAMPLES:
            self.check(jobs, expected)
        self.assertEqual(best_schedule(EXAMPLES[0][0]), (250, [0, 3]))
        self.assertEqual(best_schedule(EXAMPLES[1][0]), (65, [1, 3]))
        self.assertEqual(best_schedule(EXAMPLES[3][0]), (11, [1, 0]))

    def test_random(self):
        rng = random.Random(SEED + 1)
        for _ in range(400):
            jobs = random_jobs(rng, 8)
            self.check(jobs, brute(jobs))


class TestGap(unittest.TestCase):
    def test_exact_gap_is_enough(self):
        jobs = [(0, 3, 5), (5, 7, 6)]
        self.assertEqual(max_profit_with_gap(jobs, 2), 11)
        self.assertEqual(max_profit_with_gap(jobs, 3), 6)

    def test_bad_gap(self):
        for gap in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                max_profit_with_gap([], gap)

    def test_random(self):
        rng = random.Random(SEED + 2)
        for _ in range(400):
            jobs, gap = random_jobs(rng, 7), rng.randint(0, 4)
            self.assertEqual(max_profit_with_gap(jobs, gap), brute(jobs, gap), (jobs, gap))


class TestAtMostK(unittest.TestCase):
    def test_small_limits(self):
        jobs = EXAMPLES[2][0]
        self.assertEqual(max_profit_at_most_k(jobs, 0), 0)
        self.assertEqual(max_profit_at_most_k(jobs, 1), 90)
        chain = [(0, 1, 4), (1, 2, 9), (2, 3, 5)]
        self.assertEqual([max_profit_at_most_k(chain, k) for k in range(5)], [0, 9, 14, 18, 18])

    def test_bad_k(self):
        for k in (-1, 1.0, True):
            with self.assertRaises(ValueError):
                max_profit_at_most_k([], k)

    def test_random(self):
        rng = random.Random(SEED + 3)
        for _ in range(400):
            jobs, k = random_jobs(rng, 7), rng.randint(0, 4)
            self.assertEqual(max_profit_at_most_k(jobs, k), brute(jobs, limit=k), (jobs, k))


class TestWorkers(unittest.TestCase):
    def test_repeating_one_worker_is_not_enough(self):
        # The best single line is A, C (12). It leaves B and D, which overlap.
        jobs = [(0, 2, 6), (1, 4, 5), (4, 6, 6), (3, 5, 5)]
        self.assertEqual(max_profit(jobs), 12)
        self.assertEqual(max_profit([jobs[1], jobs[3]]), 5)
        self.assertEqual(max_profit_with_workers(jobs, 2), 22)

    def test_limits(self):
        jobs = [(0, 5, 3), (0, 5, 4), (0, 5, 5)]
        self.assertEqual([max_profit_with_workers(jobs, w) for w in range(5)], [0, 5, 9, 12, 12])
        self.assertEqual(max_profit_with_workers([], 3), 0)
        self.assertEqual(max_profit_with_workers([(0, 1, -2), (0, 1, 0)], 3), 0)

    def test_bad_workers(self):
        for workers in (-1, 2.0, True):
            with self.assertRaises(ValueError):
                max_profit_with_workers([], workers)

    def test_random(self):
        rng = random.Random(SEED + 4)
        for _ in range(500):
            jobs, workers = random_jobs(rng, 6), rng.randint(1, 3)
            self.assertEqual(
                max_profit_with_workers(jobs, workers), brute_workers(jobs, workers), (jobs, workers)
            )

    def test_one_worker_matches_the_base_problem(self):
        rng = random.Random(SEED + 5)
        for _ in range(50):
            jobs = random_jobs(rng, 60, horizon=80)
            self.assertEqual(max_profit_with_workers(jobs, 1), max_profit(jobs))


class TestHorizon(unittest.TestCase):
    def test_examples(self):
        for jobs, expected in EXAMPLES:
            self.assertEqual(max_profit_in_horizon(jobs, 19), expected, jobs)

    def test_edges_of_the_range(self):
        self.assertEqual(max_profit_in_horizon([(0, 4, 2), (4, 6, 3)], 6), 5)
        self.assertEqual(max_profit_in_horizon([], 0), 0)
        for jobs, horizon in (([(0, 7, 1)], 6), ([(-1, 3, 1)], 6), ([], -1), ([], True)):
            with self.assertRaises(ValueError):
                max_profit_in_horizon(jobs, horizon)

    def test_random(self):
        rng = random.Random(SEED + 6)
        for _ in range(400):
            jobs = random_jobs(rng, 7)
            self.assertEqual(max_profit_in_horizon(jobs, 10), brute(jobs), jobs)


class TestTracker(unittest.TestCase):
    def test_running_answers(self):
        tracker = ProfitTracker()
        arrivals = [(1, 4, 30), (3, 6, 45), (4, 7, 25), (6, 9, 20)]
        self.assertEqual([tracker.add(*job) for job in arrivals], [30, 45, 55, 65])

    def test_reported_running_answers(self):
        tracker = ProfitTracker()
        arrivals = EXAMPLES[0][0]
        self.assertEqual([tracker.add(*job) for job in arrivals], [50, 50, 150, 250])

    def test_refused_job_changes_nothing(self):
        tracker = ProfitTracker()
        self.assertEqual(tracker.add(0, 5, 10), 10)
        for job in ((1, 4, 100), (6, 6, 100), (5, 7, "x")):
            with self.assertRaises(ValueError):
                tracker.add(*job)
        self.assertEqual(tracker.add(3, 5, 1), 10)  # an equal end is allowed
        self.assertEqual(tracker.add(5, 6, 1), 11)

    def test_random(self):
        rng = random.Random(SEED + 7)
        for _ in range(150):
            jobs = sorted(random_jobs(rng, 7), key=lambda job: job[1])
            tracker = ProfitTracker()
            for i, job in enumerate(jobs, start=1):
                self.assertEqual(tracker.add(*job), brute(jobs[:i]), jobs[:i])


if __name__ == "__main__":
    unittest.main()
