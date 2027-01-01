import math
import random
import threading
import time
import unittest

from solution import (
    first_bad_version,
    first_bad_version_all_buckets,
    first_bad_version_buckets,
    first_bad_version_rounds,
)

PARALLEL = (first_bad_version_buckets, first_bad_version_all_buckets, first_bad_version_rounds)


class Checker:
    """Monotone isBadVersion that records its calls and rejects versions outside 1..n."""

    def __init__(self, n, first_bad, together=0):
        self.n, self.first_bad = n, first_bad  # first_bad = None means that all are good.
        self.calls = []
        self.lock = threading.Lock()
        # With a barrier, calls return only when this many of them are running at once.
        self.barrier = threading.Barrier(together) if together else None
        self.free_calls = None  # How many calls use the barrier. None means all of them.

    def __call__(self, version):
        if not 1 <= version <= self.n:
            raise AssertionError(f"version {version} does not exist")
        with self.lock:
            self.calls.append(version)
            number = len(self.calls)
        if self.barrier and (self.free_calls is None or number <= self.free_calls):
            self.barrier.wait(timeout=5)
        return self.first_bad is not None and version >= self.first_bad


def brute(n, is_bad_version):
    return next((v for v in range(1, n + 1) if is_bad_version(v)), None)


def rounds_needed(n, workers):
    """Smallest r with (workers + 1) ** r >= n + 1, in exact integers."""
    r = 0
    while (workers + 1) ** r < n + 1:
        r += 1
    return r


class BaseTests(unittest.TestCase):
    def test_my_examples(self):
        for n, first_bad in ((5, 4), (1, 1), (1, None), (10, 1), (10, 10), (10, None)):
            self.assertEqual(first_bad_version(n, Checker(n, first_bad)), first_bad)

    def test_every_small_case_and_the_call_limit(self):
        for n in range(1, 70):
            for first_bad in [*range(1, n + 1), None]:
                check = Checker(n, first_bad)
                self.assertEqual(first_bad_version(n, check), brute(n, Checker(n, first_bad)))
                self.assertLessEqual(len(check.calls), math.ceil(math.log2(n + 1)))

    def test_large_numbers(self):
        n = 2**31 - 1
        for first_bad in (1, 2, n - 1, n, None, 1_702_766_719):
            check = Checker(n, first_bad)
            self.assertEqual(first_bad_version(n, check), first_bad)
            self.assertEqual(len(check.calls), 31)


class ParallelTests(unittest.TestCase):
    def test_every_small_case(self):
        for n in range(1, 11):
            for first_bad in [*range(1, n + 1), None]:
                for workers in (1, 2, 3, 5, n, n + 4):
                    for solve in PARALLEL:
                        with self.subTest(solve=solve.__name__, n=n, bad=first_bad, k=workers):
                            check = Checker(n, first_bad)
                            self.assertEqual(solve(n, check, workers), first_bad)

    def test_random_cases(self):
        rng = random.Random(143)
        for _ in range(80):
            n, workers = rng.randint(1, 5000), rng.randint(1, 12)
            first_bad = rng.choice([None, 1, n, rng.randint(1, n), rng.randint(1, n)])
            for solve in PARALLEL:
                self.assertEqual(solve(n, Checker(n, first_bad), workers), first_bad)

    def test_changes_at_every_bucket_edge(self):
        n, workers = 1000, 7
        for i in range(1, workers + 1):
            for first_bad in (i * n // workers - 1, i * n // workers, i * n // workers + 1):
                if first_bad <= n:
                    for solve in PARALLEL:
                        self.assertEqual(solve(n, Checker(n, first_bad), workers), first_bad)

    def test_call_limits(self):
        for n in (1, 2, 9, 100, 1000):
            for workers in (1, 2, 4, 9):
                k, size = min(workers, n), math.ceil(n / min(workers, n))
                limits = (
                    k + math.ceil(math.log2(size)),
                    k * math.ceil(math.log2(size + 1)),
                    workers * rounds_needed(n, workers),
                )
                for first_bad in {1, n // 2 + 1, n, None}:
                    for solve, limit in zip(PARALLEL, limits):
                        check = Checker(n, first_bad)
                        self.assertEqual(solve(n, check, workers), first_bad)
                        self.assertLessEqual(len(check.calls), limit)
                        self.assertEqual(len(set(check.calls)), len(check.calls))

    def test_numbers_in_solution_md(self):
        n, workers = 1_000_000, 8
        self.assertEqual(math.ceil(math.log2(n + 1)), 20)
        self.assertEqual(rounds_needed(n, workers), 7)
        rng = random.Random(7)
        most = dict.fromkeys(PARALLEL, 0)
        for first_bad in [1, n, None, *(rng.randint(1, n) for _ in range(25))]:
            for solve in PARALLEL:
                check = Checker(n, first_bad)
                self.assertEqual(solve(n, check, workers), first_bad)
                most[solve] = max(most[solve], len(check.calls))
        self.assertEqual(most[first_bad_version_buckets], 25)
        self.assertLessEqual(most[first_bad_version_all_buckets], 136)
        self.assertLessEqual(most[first_bad_version_rounds], 56)


class RealConcurrencyTests(unittest.TestCase):
    """A barrier releases the checks only when enough of them run at the same time."""

    def test_bucket_ends_are_checked_together(self):
        check = Checker(800, 333, together=8)
        check.free_calls = 8
        self.assertEqual(first_bad_version_buckets(800, check, 8), 333)
        self.assertEqual(sorted(check.calls[:8]), list(range(100, 801, 100)))

    def test_every_round_is_checked_together(self):
        # 4 ** 5 = 1024 possible answers, so each of the 5 rounds makes exactly 3 checks.
        for first_bad in (1, 500, 1023, None):
            check = Checker(1023, first_bad, together=3)
            self.assertEqual(first_bad_version_rounds(1023, check, 3), first_bad)
            self.assertEqual(len(check.calls), 15)

    def test_every_bucket_is_searched_together(self):
        check = Checker(40, 23, together=4)
        check.free_calls = 4
        self.assertEqual(first_bad_version_all_buckets(40, check, 4), 23)


class AdversarialTests(unittest.TestCase):
    def test_early_versions_finish_last(self):
        # The results come back in the opposite order of the versions.
        for first_bad in (1, 9, 20, 21, 40, None):
            for solve in PARALLEL:
                check = Checker(40, first_bad)

                def slow(version, check=check):
                    time.sleep((40 - version) * 0.0005)
                    return check(version)

                self.assertEqual(solve(40, slow, 4), first_bad)

    def test_never_more_checks_at_once_than_workers(self):
        for solve in PARALLEL:
            lock, running, most = threading.Lock(), 0, 0

            def check(version):
                nonlocal running, most
                with lock:
                    running += 1
                    most = max(most, running)
                time.sleep(0.002)
                with lock:
                    running -= 1
                return version >= 61

            self.assertEqual(solve(100, check, 3), 61)
            self.assertTrue(2 <= most <= 3, (solve.__name__, most))


class ErrorTests(unittest.TestCase):
    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            first_bad_version(0, Checker(1, 1))
        for solve in PARALLEL:
            with self.assertRaises(ValueError):
                solve(0, Checker(1, 1), 2)
            with self.assertRaises(ValueError):
                solve(5, Checker(5, 1), 0)

    def test_a_failed_check_reaches_the_caller(self):
        def broken(version):
            raise ConnectionError(version)

        with self.assertRaises(ConnectionError):
            first_bad_version(9, broken)
        for solve in PARALLEL:
            with self.assertRaises(ConnectionError):
                solve(9, broken, 3)


if __name__ == "__main__":
    unittest.main()
