import random
import unittest
from itertools import combinations_with_replacement, product

from solution import (
    best_repair,
    longest_run_after_flips,
    longest_run_after_repair,
    longest_run_after_repairs,
    longest_run_from_stream,
)

EXAMPLES = [
    ("1101011", 2, 4),
    ("1101011", 3, 7),
    ("0001000", 2, 3),
    ("10011100", 2, 6),
    ("111", 2, 3),
    ("1011", 5, 2),
]

EDGES = [
    ("", 0, 0),
    ("", 3, 0),
    ("0", 0, 0),
    ("0", 1, 1),
    ("1", 1, 1),
    ("0", 2, 0),        # the block does not fit
    ("0000", 4, 4),     # the block is the whole log
    ("0000", 5, 0),
    ("1101", 0, 2),     # a zero-length repair does nothing
    ("0111", 1, 4),     # block at the first slot
    ("1110", 1, 4),     # block at the last slot
    ("1110", 3, 4),     # the block must overlap ones to fit
    ("0011", 3, 4),
    ("11011", 1, 5),    # joins both sides
    ("0000000", 3, 3),
    ("1111100", 1, 6),
]


def run_length(cells):
    best = current = 0
    for cell in cells:
        current = current + 1 if cell == "1" else 0
        best = max(best, current)
    return best


def repaired(log, k, starts):
    cells = list(log)
    for start in starts:
        for i in range(start, start + k):
            cells[i] = "1"
    return cells


def brute_repairs(log, k, repairs):
    best = run_length(log)
    if k > len(log):
        return best
    for starts in combinations_with_replacement(range(len(log) - k + 1), repairs):
        best = max(best, run_length(repaired(log, k, starts)))
    return best


def brute_best(log, k):
    best, where = run_length(log), None
    for start in range(len(log) - k + 1):
        length = run_length(repaired(log, k, [start]))
        if length > best:
            best, where = length, start
    return best, where


def brute_flips(log, k):
    best = 0
    for i in range(len(log)):
        for j in range(i + 1, len(log) + 1):
            if log[i:j].count("0") <= k:
                best = max(best, j - i)
    return best


def random_cases(seed, count, max_n):
    rng = random.Random(seed)
    for _ in range(count):
        n = rng.randint(0, max_n)
        up = rng.choice([0.2, 0.5, 0.8])
        log = "".join("1" if rng.random() < up else "0" for _ in range(n))
        yield log, rng.randint(0, n + 2)


class TestBase(unittest.TestCase):
    def test_examples(self):
        for log, k, want in EXAMPLES:
            with self.subTest(log=log, k=k):
                self.assertEqual(longest_run_after_repair(log, k), want)

    def test_edges(self):
        for log, k, want in EDGES:
            with self.subTest(log=log, k=k):
                self.assertEqual(longest_run_after_repair(log, k), want)

    def test_random_against_brute_force(self):
        for log, k in random_cases(35, 2500, 14):
            with self.subTest(log=log, k=k):
                self.assertEqual(
                    longest_run_after_repair(log, k), brute_repairs(log, k, 1))

    def test_large_input(self):
        n = 200_000
        self.assertEqual(longest_run_after_repair("1" * n, n // 2), n)
        self.assertEqual(longest_run_after_repair("0" * n, n // 2), n // 2)
        log = "1" * 70_000 + "0" * 60_000 + "1" * 70_000
        self.assertEqual(longest_run_after_repair(log, 60_000), n)
        self.assertEqual(longest_run_after_repair(log, 59_999), 129_999)


class TestAdversarial(unittest.TestCase):
    def test_every_short_log(self):
        for n in range(9):
            for cells in product("01", repeat=n):
                log = "".join(cells)
                for k in range(n + 2):
                    want = brute_best(log, k)
                    self.assertEqual(longest_run_after_repair(log, k), want[0], (log, k))
                    self.assertEqual(longest_run_from_stream(log, k), want[0], (log, k))
                    self.assertEqual(best_repair(log, k), want, (log, k))

    def test_two_equal_gains_use_the_smallest_start(self):
        self.assertEqual(best_repair("101000101", 1), (3, 1))

    def test_older_repair_beats_a_newer_one(self):
        # The best run holds its repair far behind the end of the log.
        log = "11101111101"
        for call in (longest_run_after_repair, longest_run_from_stream):
            self.assertEqual(call(log, 1), 9)

    def test_huge_block_length_does_not_fit(self):
        self.assertEqual(longest_run_from_stream("1101", 10 ** 30), 2)
        self.assertEqual(longest_run_after_repair("1101", 10 ** 30), 2)


class TestFlips(unittest.TestCase):
    def test_known(self):
        for log, k, want in [("1101011", 2, 7), ("1101011", 1, 4), ("", 2, 0),
                             ("000", 0, 0), ("000", 9, 3), ("0101", 1, 3)]:
            with self.subTest(log=log, k=k):
                self.assertEqual(longest_run_after_flips(log, k), want)

    def test_random_against_brute_force(self):
        for log, k in random_cases(36, 1000, 14):
            with self.subTest(log=log, k=k):
                self.assertEqual(longest_run_after_flips(log, k), brute_flips(log, k))


class TestBestRepair(unittest.TestCase):
    def test_known(self):
        for log, k, want in [
            ("1101011", 2, (4, 1)),
            ("0001000", 2, (3, 1)),
            ("0000", 2, (2, 0)),     # every start ties, so the smallest wins
            ("111", 2, (3, None)),   # nothing to improve
            ("1011", 5, (2, None)),  # does not fit
            ("1011", 0, (2, None)),
            ("", 1, (0, None)),
        ]:
            with self.subTest(log=log, k=k):
                self.assertEqual(best_repair(log, k), want)

    def test_random_against_brute_force(self):
        for log, k in random_cases(37, 1500, 14):
            with self.subTest(log=log, k=k):
                self.assertEqual(best_repair(log, k), brute_best(log, k))


class TestSeveralRepairs(unittest.TestCase):
    def test_known(self):
        for log, k, repairs, want in [
            ("0100100", 2, 0, 1),
            ("0100100", 2, 1, 4),
            ("0100100", 2, 2, 6),
            ("0100100", 2, 3, 7),
            ("000", 2, 2, 3),          # two blocks must overlap
            ("000", 4, 9, 0),          # no block fits
            ("000", 0, 9, 0),
            ("", 1, 1, 0),
            ("0" * 50, 1, 10 ** 18, 50),
        ]:
            with self.subTest(log=log, k=k, repairs=repairs):
                self.assertEqual(longest_run_after_repairs(log, k, repairs), want)

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        for log, k in random_cases(39, 900, 9):
            repairs = rng.randint(0, 4)
            with self.subTest(log=log, k=k, repairs=repairs):
                self.assertEqual(
                    longest_run_after_repairs(log, k, repairs),
                    brute_repairs(log, k, repairs))


class TestStream(unittest.TestCase):
    def test_examples_and_edges(self):
        for log, k, want in EXAMPLES + EDGES:
            with self.subTest(log=log, k=k):
                self.assertEqual(longest_run_from_stream(iter(log), k), want)

    def test_random_against_brute_force(self):
        for log, k in random_cases(40, 2500, 14):
            with self.subTest(log=log, k=k):
                self.assertEqual(
                    longest_run_from_stream((c for c in log), k),
                    brute_repairs(log, k, 1))


class TestValidation(unittest.TestCase):
    def test_bad_log(self):
        # The last two are an Arabic-Indic one and a fullwidth one.
        for log in ["012", "1 0", "up", "1\n", "\u0661", "1\uff11"]:
            for call in (
                lambda: longest_run_after_repair(log, 1),
                lambda: longest_run_after_flips(log, 1),
                lambda: best_repair(log, 1),
                lambda: longest_run_after_repairs(log, 1, 1),
                lambda: longest_run_from_stream(log, 1),
            ):
                with self.subTest(log=log), self.assertRaises(ValueError):
                    call()

    def test_bad_counts(self):
        for bad in [-1, 1.5, "1", None, True]:
            for call in (
                lambda: longest_run_after_repair("101", bad),
                lambda: longest_run_after_flips("101", bad),
                lambda: best_repair("101", bad),
                lambda: longest_run_after_repairs("101", bad, 1),
                lambda: longest_run_after_repairs("101", 1, bad),
                lambda: longest_run_from_stream("101", bad),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call()


if __name__ == "__main__":
    unittest.main()
