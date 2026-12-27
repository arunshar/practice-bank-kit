import random
import time
import unittest

from solution import (
    best_jump_path,
    can_reach_end_by_primes,
    max_jump_score,
)


def is_prime(x):
    return x >= 2 and all(x % d for d in range(2, int(x ** 0.5) + 1))


def legal(step):
    return step == 1 or (step % 10 == 3 and is_prime(step))


def brute_scores(arr):
    """Best score per end index, from the definition, without a sieve."""
    steps = [s for s in range(1, len(arr)) if legal(s)]
    best = [arr[0]]
    for i in range(1, len(arr)):
        best.append(arr[i] + max(best[i - s] for s in steps if s <= i))
    return best


def enumerate_best(arr):
    """Try every walk one by one."""
    top = None
    stack = [(0, arr[0])]
    while stack:
        i, score = stack.pop()
        if i == len(arr) - 1:
            top = score if top is None else max(top, score)
        for j in range(i + 1, len(arr)):
            if legal(j - i):
                stack.append((j, score + arr[j]))
    return top


def brute_reach(nums):
    seen, stack = {0}, [0]
    while stack:
        i = stack.pop()
        for j in range(i + 1, min(len(nums), i + nums[i] + 1)):
            if j not in seen and is_prime(j - i):
                seen.add(j)
                stack.append(j)
    return len(nums) - 1 in seen


class StepTests(unittest.TestCase):
    """The two ends score 0 and every index between them costs 1, so the best
    score is 0 exactly when one legal move covers the whole array."""

    def score_of_gap(self, gap):
        return max_jump_score([0] + [-1] * (gap - 1) + [0])

    def test_every_short_length(self):
        for gap in range(1, 401):
            with self.subTest(gap=gap):
                self.assertEqual(self.score_of_gap(gap) == 0, legal(gap))

    def test_long_lengths(self):
        lengths = range(99_903, 100_000, 10)
        prime = max(s for s in lengths if legal(s))
        composite = max(s for s in lengths if not legal(s))
        self.assertEqual(self.score_of_gap(prime), 0)
        self.assertLess(self.score_of_gap(composite), 0)


class ScoreTests(unittest.TestCase):
    def check(self, arr, expected):
        self.assertEqual(max_jump_score(arr), expected)

    def test_source_examples(self):
        self.check([5, -100, 4, 10], 15)
        self.check([4] + [-1] * 12 + [20], 24)
        self.check([7], 7)

    def test_small_edges(self):
        self.check([-7], -7)
        self.check([2, -9], -7)
        self.check([1, -5, 2], -2)  # a step of 2 is not legal
        self.check([0] * 50, 0)

    def test_composites_ending_in_three_are_illegal(self):
        for gap in (33, 63, 93):
            arr = [0] + [-1] * (gap - 1) + [0]
            self.assertLess(max_jump_score(arr), 0)
            self.assertEqual(max_jump_score(arr), brute_scores(arr)[-1])

    def test_all_positive_visits_everything(self):
        self.check(list(range(1, 101)), 5050)

    def test_empty(self):
        for function in (max_jump_score, best_jump_path):
            with self.assertRaises(ValueError):
                function([])

    def test_input_is_not_changed(self):
        arr = [3, -2, 5, -9, 4]
        max_jump_score(arr)
        self.assertEqual(arr, [3, -2, 5, -9, 4])

    def test_random_against_full_enumeration(self):
        rng = random.Random(17)
        for _ in range(150):
            arr = [rng.randint(-9, 9) for _ in range(rng.randint(1, 17))]
            self.check(arr, enumerate_best(arr))

    def test_random_against_recurrence(self):
        rng = random.Random(1717)
        for _ in range(120):
            low, high = rng.choice([(-9, 9), (-9, 0), (-1, 0), (-10_000, 10_000)])
            arr = [rng.randint(low, high) for _ in range(rng.randint(1, 300))]
            self.check(arr, brute_scores(arr)[-1])

    def test_good_values_sit_at_illegal_distances(self):
        # Every index at a legal prime distance from the end is poor, and every
        # other index with the same last digit is rich.
        n = 2001
        end = n - 1
        arr = [0] * n
        for step in range(3, end + 1, 10):
            if is_prime(step):
                arr[end - step] = -5_000 - step % 7
        arr[end - 1] = -10_000
        expected = brute_scores(arr)[-1]
        self.assertEqual(expected, -5_001)
        self.check(arr, expected)


    def test_only_good_legal_source_is_index_zero(self):
        # 2003 is prime, so one jump covers the whole array. Every other legal
        # source is poor, and many richer sources sit at illegal distances.
        end = 2003
        arr = [0] * (end + 1)
        for step in range(3, end, 10):
            arr[end - step] = -5_000 if is_prime(step) else 1
        arr[end - 1] = -10_000
        self.assertEqual(brute_scores(arr)[-1], 0)
        self.check(arr, 0)
        self.assertEqual(best_jump_path(arr), (0, [0, end]))

    def test_good_values_only_on_multiples_of_three(self):
        for n in (2_998, 3_000, 3_001):
            arr = [-1 if i % 3 == 0 else -10_000 for i in range(n)]
            self.check(arr, brute_scores(arr)[-1])


class PathTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(best_jump_path([5, -100, 4, 10]), (15, [0, 3]))
        self.assertEqual(best_jump_path([7]), (7, [0]))

    def test_paths_are_legal_and_best(self):
        rng = random.Random(99)
        for _ in range(100):
            arr = [rng.randint(-20, 8) for _ in range(rng.randint(1, 200))]
            score, path = best_jump_path(arr)
            self.assertEqual(path[0], 0)
            self.assertEqual(path[-1], len(arr) - 1)
            self.assertTrue(all(legal(b - a) for a, b in zip(path, path[1:])))
            self.assertEqual(sum(arr[i] for i in path), score)
            self.assertEqual(score, brute_scores(arr)[-1])


class ReachTests(unittest.TestCase):
    def test_edges(self):
        self.assertTrue(can_reach_end_by_primes([0]))
        self.assertFalse(can_reach_end_by_primes([9, 9]))  # 1 is not prime
        self.assertTrue(can_reach_end_by_primes([2, 0, 0]))
        self.assertFalse(can_reach_end_by_primes([1, 5, 0]))  # the cap is 1
        self.assertFalse(can_reach_end_by_primes([4, 0, 0, 0, 0]))  # 4 not prime
        self.assertTrue(can_reach_end_by_primes([4, 0, 2, 0, 0]))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            can_reach_end_by_primes([])
        with self.assertRaises(ValueError):
            can_reach_end_by_primes([3, -1, 0, 0])

    def test_random(self):
        rng = random.Random(5)
        answers = set()
        for _ in range(500):
            cap = rng.choice([2, 3, 5, 12])
            nums = [rng.randint(0, cap) for _ in range(rng.randint(1, 60))]
            expected = brute_reach(nums)
            answers.add(expected)
            self.assertEqual(can_reach_end_by_primes(nums), expected)
        self.assertEqual(answers, {True, False})


class LargeInputTests(unittest.TestCase):
    def test_full_size_scores(self):
        n = 100_000
        rng = random.Random(3)
        start = time.perf_counter()
        self.assertEqual(max_jump_score([1] * n), n)
        # 99,999 is odd and is not a legal step, so three odd steps are the minimum.
        self.assertEqual(max_jump_score([-1] * n), -4)
        noisy = [rng.randint(-10_000, 10_000) for _ in range(n)]
        score, path = best_jump_path(noisy)
        self.assertEqual(sum(noisy[i] for i in path), score)
        self.assertLess(time.perf_counter() - start, 8)

    def test_medium_size_against_recurrence(self):
        rng = random.Random(4)
        arr = [rng.randint(-10_000, 2_000) for _ in range(6_000)]
        self.assertEqual(max_jump_score(arr), brute_scores(arr)[-1])


if __name__ == "__main__":
    unittest.main()
