"""Tests for c001. Everything under test comes from the module `solution`."""
import itertools
import random
import time
import unittest

from solution import (
    best_schedule,
    earnings_for_every_k,
    max_earnings,
    max_earnings_varied_wages,
    solve,
)


def pay_of(schedule, wages, bonus):
    """Pay of a fixed schedule, straight from the rules."""
    total = 0
    for day, mark in enumerate(schedule):
        if mark == "1":
            total += wages[day]
            if day > 0 and schedule[day - 1] == "1":
                total += bonus
    return total


def brute_force(schedule, k, wages, bonus):
    """Try every set of at most k days off."""
    days_off = [day for day, mark in enumerate(schedule) if mark == "0"]
    best = 0
    for size in range(min(k, len(days_off)) + 1):
        for chosen in itertools.combinations(days_off, size):
            days = list(schedule)
            for day in chosen:
                days[day] = "1"
            best = max(best, pay_of(days, wages, bonus))
    return best


class TestMaxEarnings(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(max_earnings("10101", 1, 10, 5), 50)
        self.assertEqual(max_earnings("10001", 1, 10, 5), 35)

    def test_added_examples(self):
        self.assertEqual(max_earnings("000", 2, 10, 5), 25)
        self.assertEqual(max_earnings("1101", 0, 10, 5), 35)
        self.assertEqual(max_earnings("11110011110101", 2, 10, 5), 170)

    def test_single_day(self):
        self.assertEqual(max_earnings("0", 0, 10, 5), 0)
        self.assertEqual(max_earnings("0", 1, 10, 5), 10)
        self.assertEqual(max_earnings("1", 0, 10, 5), 10)
        self.assertEqual(max_earnings("1", 1, 10, 5), 10)

    def test_all_days_off(self):
        self.assertEqual(max_earnings("0000", 0, 10, 5), 0)
        self.assertEqual(max_earnings("0000", 1, 10, 5), 10)
        self.assertEqual(max_earnings("0000", 4, 10, 5), 55)

    def test_k_above_number_of_days_off(self):
        self.assertEqual(max_earnings("1101", 4, 10, 5), 55)
        self.assertEqual(max_earnings("1111", 4, 10, 5), 55)

    def test_gap_exactly_equal_to_budget(self):
        self.assertEqual(max_earnings("1001", 2, 10, 5), 55)
        self.assertEqual(max_earnings("1001", 1, 10, 5), 35)

    def test_days_off_at_the_edges_join_nothing(self):
        self.assertEqual(max_earnings("01001", 1, 10, 5), 35)
        self.assertEqual(max_earnings("10010", 1, 10, 5), 35)
        self.assertEqual(max_earnings("0100", 3, 10, 5), 55)

    def test_zero_wage_or_bonus(self):
        self.assertEqual(max_earnings("10101", 1, 0, 5), 10)
        self.assertEqual(max_earnings("10101", 1, 10, 0), 40)
        self.assertEqual(max_earnings("10101", 2, 0, 0), 0)

    def test_invalid_input(self):
        bad = [
            ("", 0, 1, 1),
            ("10a", 1, 1, 1),
            ("1 1", 1, 1, 1),
            ("1\u0661", 1, 1, 1),  # an Arabic-Indic digit one
            ("101", -1, 1, 1),
            ("101", 4, 1, 1),
            ("101", 1, -1, 1),
            ("101", 1, 1, -1),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                max_earnings(*args)

    def test_every_short_schedule(self):
        for n in range(1, 9):
            for marks in itertools.product("01", repeat=n):
                schedule = "".join(marks)
                for k in range(n + 1):
                    self.assertEqual(max_earnings(schedule, k, 3, 2),
                                     brute_force(schedule, k, [3] * n, 2), (schedule, k))

    def test_random_against_brute_force(self):
        rng = random.Random(1001)
        for _ in range(400):
            n = rng.randint(1, 12)
            schedule = "".join(rng.choices("01", weights=(rng.randint(1, 4), 1), k=n))
            k, wage, bonus = rng.randint(0, n), rng.randint(0, 9), rng.randint(0, 9)
            self.assertEqual(max_earnings(schedule, k, wage, bonus),
                             brute_force(schedule, k, [wage] * n, bonus),
                             (schedule, k, wage, bonus))

    def test_large_inputs(self):
        n, top = 200_000, 10**9
        start = time.perf_counter()
        self.assertEqual(max_earnings("0" * n, n, top, top), (2 * n - 1) * top)
        # 100,000 workdays. Each of the 50,000 changes joins two of them.
        self.assertEqual(max_earnings("10" * (n // 2), n // 4, top, top),
                         150_000 * top + 100_000 * top)
        self.assertLess(time.perf_counter() - start, 5)


class TestSolve(unittest.TestCase):
    def test_both_layouts(self):
        self.assertEqual(solve("5 1\n10 5\n10101\n"), 50)
        self.assertEqual(solve("5 1 10 5\n10001\n"), 35)

    def test_field_order(self):
        self.assertEqual(solve("4 2 7 3\n0000"), 17)

    def test_bad_text(self):
        for text in ("", "5 1 10 5", "5 1 10 5 10001 9", "4 1 10 5\n10001",
                     "6 1 10 5\n10001", "5 -1 10 5\n10001", "5 1 10 x\n10001",
                     "5 \u0661 10 5\n10001", "5 1 1_0 5\n10001", "5 6 10 5\n10001",
                     "5 1 10 5\n10002"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class TestAdversarial(unittest.TestCase):
    def test_carriage_returns_and_lookalike_digits(self):
        self.assertEqual(solve("5 1\r\n10 5\r\n10101\r\n"), 50)
        for text in ("5 1 10 5\n1010\u0661", "5 1 10 5\n1010\u00b9", "5 1 1\u00b2 5\n10101",
                     "5 +1 10 5\n10101"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_short_gap_after_long_gaps(self):
        # The gaps are 3, 2 and 1, so filling from the left joins nothing with k = 2.
        self.assertEqual(max_earnings("1000100101", 2, 10, 5), 75)
        self.assertEqual(max_earnings("1000100101", 3, 10, 5), 95)

    def test_all_functions_at_the_largest_size(self):
        n = 200_000
        schedule = "0" + "10" * (n // 2 - 1) + "0"
        ones, gaps = n // 2 - 1, n // 2 - 2
        start = time.perf_counter()
        answers = earnings_for_every_k(schedule, 1, 1)
        self.assertEqual(len(answers), n + 1)
        self.assertEqual(answers[0], ones)
        self.assertEqual(answers[gaps], ones + 3 * gaps)
        self.assertEqual(answers[n], 2 * n - 1)
        result = best_schedule(schedule, gaps)
        self.assertEqual(result, "0" + "1" * (n - 3) + "00")
        self.assertLess(time.perf_counter() - start, 5)


class TestBestSchedule(unittest.TestCase):
    def check(self, schedule, k):
        result = best_schedule(schedule, k)
        self.assertEqual(len(result), len(schedule))
        self.assertLessEqual(set(result), {"0", "1"})
        changed = 0
        for before, after in zip(schedule, result):
            if before == "1":
                self.assertEqual(after, "1")
            elif after == "1":
                changed += 1
        self.assertLessEqual(changed, k)
        n = len(schedule)
        for wage, bonus in ((1, 0), (0, 1), (10, 5)):
            self.assertEqual(pay_of(result, [wage] * n, bonus),
                             brute_force(schedule, k, [wage] * n, bonus), (schedule, k, result))

    def test_forced_results(self):
        self.assertEqual(best_schedule("1001", 2), "1111")
        self.assertEqual(best_schedule("1010001", 1), "1110001")
        self.assertEqual(best_schedule("101", 0), "101")
        self.assertEqual(best_schedule("000", 0), "000")

    def test_every_short_schedule(self):
        for n in range(1, 8):
            for marks in itertools.product("01", repeat=n):
                for k in range(n + 1):
                    self.check("".join(marks), k)

    def test_invalid_input(self):
        for args in (("", 0), ("12", 1), ("10", -1), ("10", 3)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                best_schedule(*args)


class TestEveryK(unittest.TestCase):
    def test_small(self):
        self.assertEqual(earnings_for_every_k("10101", 10, 5), [30, 50, 70, 70, 70, 70])
        self.assertEqual(earnings_for_every_k("00", 10, 5), [0, 10, 25])
        self.assertEqual(earnings_for_every_k("1", 10, 5), [10, 10])

    def test_random_against_brute_force(self):
        rng = random.Random(1002)
        for _ in range(150):
            n = rng.randint(1, 10)
            schedule = "".join(rng.choices("01", k=n))
            wage, bonus = rng.randint(0, 9), rng.randint(0, 9)
            expected = [brute_force(schedule, k, [wage] * n, bonus) for k in range(n + 1)]
            self.assertEqual(earnings_for_every_k(schedule, wage, bonus), expected, schedule)

    def test_invalid_input(self):
        for args in (("", 1, 1), ("2", 1, 1), ("1", -1, 1), ("1", 1, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                earnings_for_every_k(*args)


class TestVariedWages(unittest.TestCase):
    def test_small(self):
        self.assertEqual(max_earnings_varied_wages("0100", 1, [1, 1, 1, 20], 5), 21)
        self.assertEqual(max_earnings_varied_wages("0100", 1, [1, 1, 1, 6], 5), 7)
        self.assertEqual(max_earnings_varied_wages("0", 0, [9], 5), 0)

    def test_matches_fixed_wage(self):
        self.assertEqual(max_earnings_varied_wages("10101", 1, [10] * 5, 5), 50)
        self.assertEqual(max_earnings_varied_wages("10001", 1, [10] * 5, 5), 35)

    def test_random_against_brute_force(self):
        rng = random.Random(1003)
        for _ in range(400):
            n = rng.randint(1, 10)
            schedule = "".join(rng.choices("01", weights=(2, 1), k=n))
            k, bonus = rng.randint(0, n), rng.randint(0, 9)
            wages = [rng.randint(0, 12) for _ in range(n)]
            self.assertEqual(max_earnings_varied_wages(schedule, k, wages, bonus),
                             brute_force(schedule, k, wages, bonus),
                             (schedule, k, wages, bonus))

    def test_invalid_input(self):
        for args in (("", 0, [], 1), ("10", 1, [1], 1), ("10", 1, [1, -1], 1),
                     ("10", 1, [1, 1], -1), ("10", 3, [1, 1], 1), ("1x", 1, [1, 1], 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                max_earnings_varied_wages(*args)


if __name__ == "__main__":
    unittest.main()
