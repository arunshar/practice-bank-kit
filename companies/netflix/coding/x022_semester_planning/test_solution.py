import random
import unittest
from functools import lru_cache
from itertools import combinations

from solution import (
    MAX_CAPPED_COURSES,
    minimum_semesters,
    minimum_semesters_with_limit,
    plan_with_limit,
)

DIAMOND = (4, [[1, 2], [1, 3], [2, 4], [3, 4]])
CHOICE = (4, [[3, 4]])
TIED = (6, [[1, 2], [1, 3], [1, 6], [4, 6], [5, 6]])


def brute(n, relations, k):
    """Try every non-empty set of at most k open courses in every semester."""
    before = {v: {a for a, b in relations if b == v} for v in range(1, n + 1)}

    @lru_cache(maxsize=None)
    def best(done):
        if len(done) == n:
            return 0
        open_now = [v for v in before if v not in done and before[v] <= done]
        answers = [
            1 + best(done | frozenset(group))
            for size in range(1, min(k, len(open_now)) + 1)
            for group in combinations(open_now, size)
        ]
        return min(answers, default=float("inf"))

    answer = best(frozenset())
    return -1 if answer == float("inf") else answer


def random_case(rng, largest_n=6):
    n = rng.randint(1, largest_n)
    names = list(range(1, n + 1))
    rng.shuffle(names)  # Pairs must not always go from a small label to a large one.
    density = rng.random()
    relations = [
        [names[i], names[j]]
        for i in range(n) for j in range(i + 1, n) if rng.random() < density
    ]
    if rng.random() < 0.2:  # This pair often closes a cycle.
        relations.append([rng.randint(1, n), rng.randint(1, n)])
    if relations and rng.random() < 0.2:
        relations.append(list(rng.choice(relations)))
    rng.shuffle(relations)
    return n, relations


class PlanChecks(unittest.TestCase):
    def assert_good_plan(self, n, relations, k):
        plan = plan_with_limit(n, relations, k)
        self.assertEqual(sorted(c for sem in plan for c in sem), list(range(1, n + 1)))
        done = set()
        for semester in plan:
            open_now = {
                v for v in range(1, n + 1)
                if v not in done and all(a in done for a, b in relations if b == v)
            }
            self.assertLessEqual(set(semester), open_now)
            self.assertEqual(len(semester), min(k, len(open_now)))
            done |= set(semester)
        return plan


class MinimumSemestersTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_semesters(3, [[1, 3], [2, 3]]), 2)
        self.assertEqual(minimum_semesters(*DIAMOND), 3)
        self.assertEqual(minimum_semesters(3, [[1, 2], [2, 3], [3, 1]]), -1)
        self.assertEqual(minimum_semesters(5, []), 1)
        self.assertEqual(minimum_semesters(4, [[4, 3], [3, 2], [4, 2]]), 3)

    def test_single_course(self):
        self.assertEqual(minimum_semesters(1, []), 1)

    def test_course_waits_for_its_latest_prerequisite(self):
        self.assertEqual(minimum_semesters(5, [[1, 5], [2, 3], [3, 4], [4, 5]]), 4)

    def test_partial_cycles(self):
        # Some courses can be finished, but not all of them.
        self.assertEqual(minimum_semesters(4, [[1, 2], [2, 3], [3, 2], [3, 4]]), -1)
        self.assertEqual(minimum_semesters(3, [[1, 2], [3, 3]]), -1)
        self.assertEqual(minimum_semesters(1, [[1, 1]]), -1)

    def test_repeated_pair_changes_nothing(self):
        self.assertEqual(minimum_semesters(3, [[1, 3], [1, 3], [2, 3]]), 2)

    def test_input_is_not_changed(self):
        relations = [[1, 3], [2, 3]]
        minimum_semesters(3, relations)
        plan_with_limit(3, relations, 1)
        minimum_semesters_with_limit(3, relations, 1)
        self.assertEqual(relations, [[1, 3], [2, 3]])

    def test_long_chain_and_wide_star(self):
        n = 100_000
        self.assertEqual(minimum_semesters(n, [[i, i + 1] for i in range(1, n)]), n)
        self.assertEqual(minimum_semesters(n, [[i, n] for i in range(1, n)]), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(800):
            n, relations = random_case(rng)
            with self.subTest(n=n, relations=relations):
                self.assertEqual(minimum_semesters(n, relations), brute(n, relations, n))


class PlanWithLimitTests(PlanChecks):
    def test_examples(self):
        self.assertEqual(len(self.assert_good_plan(5, [], 2)), 3)
        self.assertEqual(len(self.assert_good_plan(*DIAMOND, 1)), 4)
        self.assertIn(len(self.assert_good_plan(*CHOICE, 2)), (2, 3))

    def test_cycles(self):
        self.assertEqual(plan_with_limit(2, [[1, 2], [2, 1]], 1), [])
        self.assertEqual(plan_with_limit(3, [[1, 2], [3, 3]], 2), [])

    def test_unlocked_course_waits_even_with_a_free_place(self):
        self.assertEqual(plan_with_limit(2, [[1, 2]], 2), [[1], [2]])

    def test_large_inputs(self):
        n = 100_000
        chain = [[i, i + 1] for i in range(1, n)]
        self.assertEqual(plan_with_limit(n, chain, 3), [[i] for i in range(1, n + 1)])
        self.assertEqual(len(plan_with_limit(n, [], 7)), 14_286)

    def test_random_plans(self):
        rng = random.Random(23)
        for _ in range(800):
            n, relations = random_case(rng)
            k = rng.randint(1, n + 1)
            with self.subTest(n=n, relations=relations, k=k):
                best = brute(n, relations, k)
                if best == -1:
                    self.assertEqual(plan_with_limit(n, relations, k), [])
                    continue
                used = len(self.assert_good_plan(n, relations, k))
                self.assertGreaterEqual(used, best)
                # The bound from solution.md is used <= (2 - 1/k) * best.
                self.assertLessEqual(used * k, (2 * k - 1) * best)
                if k >= n:
                    self.assertEqual(used, minimum_semesters(n, relations))


class MinimumWithLimitTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_semesters_with_limit(*CHOICE, 2), 2)
        self.assertEqual(minimum_semesters_with_limit(*TIED, 2), 3)
        self.assertEqual(minimum_semesters_with_limit(5, [], 2), 3)
        self.assertEqual(minimum_semesters_with_limit(*DIAMOND, 1), 4)
        self.assertEqual(minimum_semesters_with_limit(2, [[1, 2], [2, 1]], 2), -1)

    def test_both_simple_bounds_can_be_too_low(self):
        # The longest chain has 2 courses and 4 courses fill 2 semesters.
        self.assertEqual(minimum_semesters_with_limit(4, [[1, 4], [2, 4], [3, 4]], 2), 3)

    def test_limit_at_or_above_n(self):
        for k in (4, 5, 1000):
            self.assertEqual(minimum_semesters_with_limit(*DIAMOND, k), 3)

    def test_partial_cycle(self):
        self.assertEqual(minimum_semesters_with_limit(3, [[1, 2], [3, 3]], 1), -1)

    def test_repeated_pair_changes_nothing(self):
        self.assertEqual(minimum_semesters_with_limit(3, [[1, 3], [1, 3]], 2), 2)

    def test_largest_n(self):
        n = MAX_CAPPED_COURSES
        self.assertEqual(n, 15)
        self.assertEqual(minimum_semesters_with_limit(n, [], 4), 4)
        self.assertEqual(minimum_semesters_with_limit(n, [], n), 1)
        chain = [[i, i + 1] for i in range(1, n)]
        self.assertEqual(minimum_semesters_with_limit(n, chain, 4), n)
        with self.assertRaises(ValueError):
            minimum_semesters_with_limit(n + 1, [], 4)

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(800):
            n, relations = random_case(rng)
            k = rng.randint(1, n + 1)
            with self.subTest(n=n, relations=relations, k=k):
                self.assertEqual(
                    minimum_semesters_with_limit(n, relations, k), brute(n, relations, k)
                )


class AdversarialTests(PlanChecks):
    def test_huge_n_is_rejected_before_any_work(self):
        # Building a list of this size first would end in MemoryError.
        with self.assertRaises(ValueError):
            minimum_semesters_with_limit(10**15, [], 1)

    def test_batch_size_uses_the_queue_before_unlocking(self):
        # Course 2 opens during semester 1, and it must not join courses 1 and 3.
        self.assertEqual(plan_with_limit(3, [[1, 2]], 3), [[1, 3], [2]])
        self.assertEqual(minimum_semesters_with_limit(3, [[1, 2]], 3), 2)

    def test_best_plan_may_not_follow_the_longest_chain_ties(self):
        # Counterexample in solution.md. After courses 4 and 5, the courses 1, 2, 3 and 6
        # remain, and they are relabeled 1 to 4 here.
        n, relations = TIED
        rest = minimum_semesters_with_limit(4, [[1, 2], [1, 3], [1, 4]], 2)
        self.assertEqual(1 + rest, 4)
        self.assertEqual(minimum_semesters_with_limit(n, relations, 2), 3)

    def test_long_chain_behind_a_cycle(self):
        n = 50_000
        chain = [[i, i + 1] for i in range(1, n)] + [[2, 1]]
        self.assertEqual(minimum_semesters(n, chain), -1)
        self.assertEqual(plan_with_limit(n, chain, 2), [])


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, n, relations, k=1):
        calls = [
            lambda: plan_with_limit(n, relations, k),
            lambda: minimum_semesters_with_limit(n, relations, k),
        ]
        if k == 1:
            calls.append(lambda: minimum_semesters(n, relations))
        for position, call in enumerate(calls):
            with self.subTest(call=position, n=n, relations=relations, k=k):
                with self.assertRaises(ValueError):
                    call()

    def test_bad_labels(self):
        for label in (0, -1, 3, True, 1.0, "1", None):
            self.assert_rejected(2, [[label, 2]])
            self.assert_rejected(2, [[1, label]])

    def test_bad_pair_shape(self):
        for entry in ([1], [1, 2, 2], [], 5):
            self.assert_rejected(2, [entry])

    def test_bad_n(self):
        for n in (0, -1, True, 1.0, "1", None):
            self.assert_rejected(n, [])

    def test_bad_k(self):
        for k in (0, -1, True, 1.5, "2", None):
            if k is not True:
                self.assert_rejected(2, [[1, 2]], k)
        for function in (plan_with_limit, minimum_semesters_with_limit):
            with self.assertRaises(ValueError):
                function(2, [[1, 2]], True)


if __name__ == "__main__":
    unittest.main()
