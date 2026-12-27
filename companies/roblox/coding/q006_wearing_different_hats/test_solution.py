import math
import random
import time
import unittest
from itertools import product

from solution import (
    MODULUS,
    assignments_and_best,
    best_total,
    count_assignments,
    one_best_assignment,
    solve_count_text,
    solve_score_text,
)


def all_assignments(preferences):
    """Every valid assignment, found by trying every combination."""
    lists = [sorted(set(hats)) for hats in preferences]
    return [pick for pick in product(*lists) if len(set(pick)) == len(pick)]


def brute(preferences, points):
    totals = [(sum(points[h - 1] for h in pick), pick) for pick in all_assignments(preferences)]
    if not totals:
        return 0, None, None
    top = max(total for total, _ in totals)
    first = min(pick for total, pick in totals if total == top)
    return len(totals), top, list(first)


class ScoreForm(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_score_text("2 3\n2 1 2\n2 2 3\n5 7 4\n"), "3 12")
        self.assertEqual(assignments_and_best([[1, 2], [2, 3]], [5, 7, 4]), (3, 12))

    def test_own_examples(self):
        self.assertEqual(solve_score_text("2 2\n2 1 2\n1 1\n9 1"), "1 10")
        self.assertEqual(solve_score_text("2 2\n1 1\n1 1\n8 3"), "0 0")
        self.assertEqual(solve_score_text("1 1\n1 1\n0"), "1 0")
        self.assertEqual(solve_score_text("3 3\n2 1 2\n2 2 3\n2 1 3\n5 7 4"), "2 16")

    def test_more_people_than_hats(self):
        self.assertEqual(assignments_and_best([[1, 2]] * 3, [4, 4]), (0, 0))

    def test_enough_hats_but_two_people_share_one(self):
        self.assertEqual(assignments_and_best([[1], [1], [2, 3]], [9, 9, 9]), (0, 0))

    def test_one_person(self):
        self.assertEqual(assignments_and_best([[1, 3]], [2, 100, 6]), (2, 6))

    def test_last_and_first_hat_use_their_own_value(self):
        self.assertEqual(assignments_and_best([[1]], [3, 5, 8]), (1, 3))
        self.assertEqual(assignments_and_best([[3]], [3, 5, 8]), (1, 8))

    def test_largest_source_limits(self):
        everyone = [list(range(1, 11))] * 10
        self.assertEqual(
            assignments_and_best(everyone, [10**9] * 10), (math.factorial(10), 10**10)
        )

    def test_count_is_exact_beyond_the_modulus(self):
        everyone = [list(range(1, 15))] * 10
        exact = math.perm(14, 10)
        self.assertGreater(exact, MODULUS)
        self.assertEqual(assignments_and_best(everyone, list(range(14))), (exact, sum(range(4, 14))))

    def test_repeated_hat_in_a_list_counts_once(self):
        self.assertEqual(assignments_and_best([[1, 1, 2]], [5, 6]), (2, 6))
        self.assertEqual(count_assignments([[2, 2]]), 1)

    def test_empty_list_and_no_people(self):
        self.assertEqual(assignments_and_best([[], [1, 2]], [5, 6]), (0, 0))
        self.assertEqual(assignments_and_best([], [5, 6]), (1, 0))
        self.assertEqual(count_assignments([]), 1)
        self.assertEqual(count_assignments([[], [1], [2]]), 0)

    def test_inputs_are_not_changed(self):
        preferences, points = [[2, 1], [3, 2]], [5, 7, 4]
        assignments_and_best(preferences, points)
        one_best_assignment(preferences, points)
        self.assertEqual((preferences, points), ([[2, 1], [3, 2]], [5, 7, 4]))


class CountForm(unittest.TestCase):
    def test_own_examples(self):
        self.assertEqual(solve_count_text("2\n2 6 9\n1 9"), "1")
        self.assertEqual(solve_count_text("3\n2 1 2\n2 1 2\n2 1 2"), "0")
        self.assertEqual(solve_count_text("3\n3 1 2 40\n3 1 2 40\n3 1 2 40"), "6")

    def test_modulus_at_the_standard_limits(self):
        full = [list(range(1, 41))] * 10
        self.assertEqual(count_assignments(full), math.perm(40, 10) % MODULUS)

    def test_hat_numbers_may_be_large_and_sparse(self):
        self.assertEqual(count_assignments([[10**12, 7], [7, 10**15]]), 3)


class BadInput(unittest.TestCase):
    def test_bad_hat_numbers(self):
        for hat in (0, -1, 3, True, 1.0, "1"):
            for function in (assignments_and_best, best_total, one_best_assignment):
                with self.subTest(hat=hat, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([[hat]], [5, 6])
        for hat in (0, -1, True, 1.0):
            with self.assertRaises(ValueError):
                count_assignments([[hat]])

    def test_bad_values(self):
        for value in (-1, 1.5, True):
            for function in (assignments_and_best, best_total, one_best_assignment):
                with self.assertRaises(ValueError):
                    function([[1]], [5, value])

    def test_bad_text(self):
        for text in ("", "1", "1 1\n1 1", "1 1\n2 1", "1 1\n1 1\n5 6", "1 1\n1 2\n5",
                     "1 1\n1 -1\n5", "1 1\n1 1\nx", "1 1\n1 1\n1_0", "1 1\n1 \u0661\n5"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_score_text(text)
        for text in ("", "2\n1 1", "1\n1 1 1", "1\n1 0", "1\n1 +1"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_count_text(text)


class FollowUps(unittest.TestCase):
    def test_one_best_assignment(self):
        self.assertEqual(one_best_assignment([[1, 2], [2, 3]], [5, 7, 4]), [1, 2])
        self.assertEqual(one_best_assignment([[1, 2], [1]], [9, 1]), [2, 1])
        self.assertIsNone(one_best_assignment([[1], [1]], [8, 3]))
        self.assertEqual(one_best_assignment([], [8]), [])

    def test_equal_totals_give_the_smallest_list(self):
        self.assertEqual(one_best_assignment([[3, 2, 1], [1, 2, 3]], [4, 4, 4]), [1, 2])

    def test_best_total_tells_zero_from_none(self):
        self.assertEqual(best_total([[1]], [0]), 0)
        self.assertIsNone(best_total([[1], [1]], [0, 0]))
        self.assertEqual(best_total([], [3]), 0)

    def test_best_total_large(self):
        n = 300
        # Person i accepts hats i+1 and i+2. Skipping hat 1 needs everyone to shift.
        chain = [[i + 1, i + 2] for i in range(n)]
        points = [1] + [10] * n
        started = time.perf_counter()
        self.assertEqual(best_total(chain, points), 10 * n)
        self.assertEqual(best_total(chain, points[::-1]), 10 * n)
        self.assertLess(time.perf_counter() - started, 5)


class Adversarial(unittest.TestCase):
    def test_worthless_hats_still_count(self):
        self.assertEqual(assignments_and_best([[1, 2], [1, 2]], [0, 0]), (2, 0))
        self.assertEqual(assignments_and_best([[1, 3], [2, 3]], [0, 0, 1]), (3, 1))

    def test_totals_stay_exact_for_very_large_values(self):
        points = [2**60 + 1, 2**60, 1]
        self.assertEqual(assignments_and_best([[1, 2], [2, 3]], points), (3, 2**61 + 1))
        self.assertEqual(best_total([[1, 2], [2, 3]], points), 2**61 + 1)

    def test_last_hat_moves_every_earlier_hat(self):
        # Hats 2..n first go to people 0..n-2. The cheapest hat, hat 1, then
        # forces everyone to shift, which is deeper than the recursion limit.
        n = 2000
        chain = [[i + 1, i + 2] for i in range(n - 1)] + [[n]]
        self.assertEqual(best_total(chain, list(range(1, n + 1))), n * (n + 1) // 2)

    def test_declared_sizes_far_above_the_input(self):
        for text in (f"{10**30} 1\n1 1\n5", f"1 1\n{10**30} 1\n5", f"1 {10**30}\n1 1\n5"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_score_text(text)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(1434)
        solvable = 0
        for _ in range(1500):
            n, m = rng.randint(1, 5), rng.randint(1, 6)
            preferences = [rng.sample(range(1, m + 1), rng.randint(1, m)) for _ in range(n)]
            points = [rng.randint(0, rng.choice([2, 50])) for _ in range(m)]
            count, top, first = brute(preferences, points)
            solvable += count > 0
            with self.subTest(preferences=preferences, points=points):
                self.assertEqual(assignments_and_best(preferences, points), (count, top or 0))
                self.assertEqual(count_assignments(preferences), count)
                self.assertEqual(best_total(preferences, points), top)
                self.assertEqual(one_best_assignment(preferences, points), first)
                lines = [f"{n} {m}"] + [
                    " ".join(map(str, [len(hats), *hats])) for hats in preferences
                ] + [" ".join(map(str, points))]
                self.assertEqual(solve_score_text("\n".join(lines)), f"{count} {top or 0}")
        self.assertGreater(solvable, 300)
        self.assertLess(solvable, 1450)


if __name__ == "__main__":
    unittest.main()
