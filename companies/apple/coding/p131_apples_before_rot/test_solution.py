"""Tests for p131. Run with: practicebank test p131 --target solution"""
import itertools
import random
import unittest
from functools import lru_cache

from solution import eating_plan, max_apples, max_apples_sparse, max_apples_with_limit


def brute(apples, days):
    """Try every choice on every day, including the choice to eat nothing."""
    n = len(apples)
    end = max([n] + [i + d for i, d in enumerate(days)])

    @lru_cache(maxsize=None)
    def best(day, left):
        if day == end:
            return 0
        answer = best(day + 1, left)
        for i in range(min(day + 1, n)):
            if left[i] and day < i + days[i]:
                fewer = left[:i] + (left[i] - 1,) + left[i + 1:]
                answer = max(answer, 1 + best(day + 1, fewer))
        return answer

    return best(0, tuple(apples))


def matched(batches, limit=1):
    """Give apples to meal places one by one, and move earlier apples when that makes room."""
    good_days = [range(g, g + life) for g, count, life in batches for _ in range(count)]
    owner = {}

    def place(apple, tried):
        for day in good_days[apple]:
            for seat in range(limit):
                spot = (day, seat)
                if spot not in tried:
                    tried.add(spot)
                    if spot not in owner or place(owner[spot], tried):
                        owner[spot] = apple
                        return True
        return False

    return sum(place(apple, set()) for apple in range(len(good_days)))


def triples(apples, days):
    return [(i, count, life) for i, (count, life) in enumerate(zip(apples, days))]


SOURCE_EXAMPLES = [
    ([1, 2, 3, 5, 2], [3, 2, 1, 4, 2], 7),
    ([3, 0, 0, 0, 0, 2], [3, 0, 0, 0, 0, 2], 5),
]
OWN_CASES = [
    ([2, 1], [3, 1], 3),              # the newer batch rots first
    ([5], [2], 2),
    ([0, 0, 2], [0, 0, 2], 2),
    ([0], [0], 0),
    ([], [], 0),
    ([1], [1], 1),                    # good only on the day it grows
    ([1, 1], [1, 1], 2),
    ([2, 0], [1, 0], 1),              # the second apple is rotten on day 1
    ([1, 1], [2, 1], 2),
    ([3, 1], [4, 1], 4),              # the larger batch can wait
    ([1, 1, 5], [5, 5, 1], 3),        # only one of the last five can be eaten
    ([2, 2], [4, 3], 4),              # both batches rot on day 4
    ([2, 3], [4, 3], 4),              # one apple more than there are days
    ([3, 0], [0, 4], 0),              # breaks the zero rule of the source
]
CASES = SOURCE_EXAMPLES + OWN_CASES


def random_case(rng, max_n, max_count, max_life):
    n = rng.randint(0, max_n)
    apples, days = [], []
    for _ in range(n):
        empty = rng.random() < 0.3
        apples.append(0 if empty else rng.randint(1, max_count))
        days.append(0 if empty else rng.randint(1, max_life))
    return apples, days


class BaseTests(unittest.TestCase):
    def test_cases(self):
        for apples, days, expected in CASES:
            with self.subTest(apples=apples, days=days):
                self.assertEqual(max_apples(apples, days), expected)

    def test_brute_forces_agree_with_the_source(self):
        for apples, days, expected in SOURCE_EXAMPLES:
            self.assertEqual(brute(apples, days), expected)
            self.assertEqual(matched(triples(apples, days)), expected)

    def test_bad_input(self):
        for function in (max_apples, eating_plan, lambda a, d: max_apples_with_limit(a, d, 2)):
            for apples, days in [([1], []), ([1, 2], [1]), ([-1], [1]), ([1], [-1])]:
                with self.subTest(apples=apples, days=days):
                    with self.assertRaises(ValueError):
                        function(apples, days)

    def test_input_unchanged(self):
        apples, days = [1, 2, 3, 5, 2], [3, 2, 1, 4, 2]
        max_apples(apples, days)
        eating_plan(apples, days)
        max_apples_with_limit(apples, days, 2)
        self.assertEqual((apples, days), ([1, 2, 3, 5, 2], [3, 2, 1, 4, 2]))

    def test_largest_stated_size(self):
        n = 2 * 10**4
        self.assertEqual(max_apples([n] * n, [n] * n), 2 * n - 1)
        self.assertEqual(max_apples([1] * n, [1] * n), n)
        self.assertEqual(max_apples([n] * n, [1] * n), n)
        # Each new batch rots one day before the previous one.
        self.assertEqual(max_apples([1] * (n // 2), list(range(n, 0, -2))), n // 2)

    def test_short_batches_interrupt_a_long_one(self):
        # A new apple that lasts one day grows on each of the days 1 to 499.
        apples, days = [1000] + [1] * 499, [1500] + [1] * 499
        batches = triples(apples, days)
        self.assertEqual(max_apples(apples, days), 1499)
        self.assertEqual(max_apples_with_limit(apples, days, 1), 1499)
        self.assertEqual(max_apples_sparse(batches), 1499)
        days[0] = 1400  # Now 99 of the old apples rot.
        self.assertEqual(max_apples(apples, days), 1400)
        self.assertEqual(max_apples_sparse(triples(apples, days)), 1400)

    def test_every_small_orchard(self):
        for apples in itertools.product(range(3), repeat=3):
            for days in itertools.product(range(4), repeat=3):
                expected = matched(triples(apples, days))
                self.assertEqual(max_apples(apples, days), expected, (apples, days))
                self.assertEqual(max_apples_sparse(triples(apples, days)), expected, (apples, days))
                self.assertEqual(max_apples_with_limit(apples, days, 2),
                                 matched(triples(apples, days), 2), (apples, days))

    def test_random_against_every_choice(self):
        rng = random.Random(131)
        for _ in range(500):
            apples, days = random_case(rng, 5, 3, 5)
            self.assertEqual(max_apples(apples, days), brute(apples, days), (apples, days))

    def test_random_against_matching(self):
        rng = random.Random(132)
        for _ in range(600):
            apples, days = random_case(rng, 9, 4, 8)
            self.assertEqual(max_apples(apples, days), matched(triples(apples, days)), (apples, days))


class PlanTests(unittest.TestCase):
    def check(self, apples, days):
        """Accept every legal plan of the largest length."""
        plan = eating_plan(apples, days)
        self.assertEqual(len(plan), matched(triples(apples, days)), (apples, days))
        eating_days = [day for day, _ in plan]
        self.assertEqual(eating_days, sorted(set(eating_days)))
        for day, grown_on in plan:
            self.assertTrue(grown_on <= day < grown_on + days[grown_on], (day, grown_on))
        for i, count in enumerate(apples):
            self.assertLessEqual(sum(grown_on == i for _, grown_on in plan), count)

    def test_source_examples(self):
        self.check([1, 2, 3, 5, 2], [3, 2, 1, 4, 2])
        # Only one plan reaches the largest length here.
        self.assertEqual(eating_plan([3, 0, 0, 0, 0, 2], [3, 0, 0, 0, 0, 2]),
                         [(0, 0), (1, 0), (2, 0), (5, 5), (6, 5)])

    def test_small_cases(self):
        self.assertEqual(eating_plan([2, 1], [3, 1]), [(0, 0), (1, 1), (2, 0)])
        self.assertEqual(eating_plan([], []), [])
        for apples, days, _ in CASES:
            self.check(apples, days)

    def test_random_plans_are_legal(self):
        rng = random.Random(133)
        for _ in range(500):
            self.check(*random_case(rng, 9, 4, 8))


class LimitTests(unittest.TestCase):
    def test_limit_one_is_the_base_problem(self):
        for apples, days, expected in CASES:
            self.assertEqual(max_apples_with_limit(apples, days, 1), expected)

    def test_small_cases(self):
        for apples, days, limit, expected in [
            ([5], [2], 2, 4),
            ([5], [2], 3, 5),
            ([5], [2], 0, 0),
            ([1, 1, 4], [3, 2, 1], 2, 4),
            ([3, 3, 3], [1, 1, 1], 2, 6),
            ([3, 2], [2, 2], 2, 5),       # the two batches share day 1
            ([0, 3, 3], [0, 3, 2], 2, 6),
            ([], [], 4, 0),
        ]:
            with self.subTest(apples=apples, days=days, limit=limit):
                self.assertEqual(max_apples_with_limit(apples, days, limit), expected)

    def test_negative_limit(self):
        with self.assertRaises(ValueError):
            max_apples_with_limit([1], [1], -1)

    def test_random(self):
        rng = random.Random(134)
        for _ in range(500):
            apples, days = random_case(rng, 6, 5, 5)
            limit = rng.randint(1, 3)
            self.assertEqual(max_apples_with_limit(apples, days, limit),
                             matched(triples(apples, days), limit), (apples, days, limit))


class SparseTests(unittest.TestCase):
    def test_cases(self):
        for apples, days, expected in CASES:
            self.assertEqual(max_apples_sparse(triples(apples, days)), expected)
        self.assertEqual(max_apples_sparse([]), 0)

    def test_huge_numbers(self):
        big = 10**9
        self.assertEqual(max_apples_sparse([(big, big, big)]), big)
        self.assertEqual(max_apples_sparse([(big, 2, 5), (0, big, 3)]), 5)
        # The short batch interrupts the long one and costs it nothing.
        self.assertEqual(max_apples_sparse([(0, big, big), (500, 7, 7)]), big)
        self.assertEqual(max_apples_sparse([(0, big - 7, big), (500, 7, 7)]), big)

    def test_same_day_and_any_order(self):
        self.assertEqual(max_apples_sparse([(4, 1, 2), (4, 1, 1), (0, 1, 1)]), 3)
        self.assertEqual(max_apples_sparse([(4, 2, 1), (4, 2, 2)]), 2)

    def test_negative_numbers(self):
        for bad in [(-1, 1, 1), (1, -1, 1), (1, 1, -1)]:
            with self.assertRaises(ValueError):
                max_apples_sparse([(0, 1, 1), bad])

    def test_random(self):
        rng = random.Random(135)
        for _ in range(600):
            batches = [(rng.randint(0, 12), rng.randint(0, 4), rng.randint(0, 6))
                       for _ in range(rng.randint(0, 6))]
            self.assertEqual(max_apples_sparse(iter(batches)), matched(batches), batches)


if __name__ == "__main__":
    unittest.main()
