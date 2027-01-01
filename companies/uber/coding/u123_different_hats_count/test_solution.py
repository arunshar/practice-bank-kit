import math
import random
import unittest
from itertools import product

from solution import (
    MODULUS,
    assignments_and_best,
    count_assignments,
    one_assignment,
)


def all_assignments(hats):
    """Every valid assignment, found by trying every combination."""
    lists = [sorted(set(liked)) for liked in hats]
    return [pick for pick in product(*lists) if len(set(pick)) == len(pick)]


class Examples(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(count_assignments([[3, 4], [4, 5], [5]]), 1)
        self.assertEqual(count_assignments([[3, 5, 1], [3, 5]]), 4)

    def test_own_examples(self):
        self.assertEqual(count_assignments([[1, 2, 40]] * 3), 6)
        self.assertEqual(count_assignments([[1, 2], [1, 2], [1, 2]]), 0)
        self.assertEqual(count_assignments([[7], [7], [1, 2, 3]]), 0)

    def test_practice_examples(self):
        self.assertEqual(
            assignments_and_best([[1, 2], [2, 3]], [5, 7, 4]), (3, 12))
        self.assertEqual(assignments_and_best([[1], [1]], [8, 3]), (0, 0))
        self.assertEqual(assignments_and_best([[1]], [0]), (1, 0))
        self.assertEqual(one_assignment([[3, 4], [4, 5], [5]]), [3, 4, 5])
        self.assertIsNone(one_assignment([[7], [7], [1, 2, 3]]))


class CountForm(unittest.TestCase):
    def test_one_person(self):
        self.assertEqual(count_assignments([[40]]), 1)
        self.assertEqual(count_assignments([list(range(1, 41))]), 40)

    def test_modulus_at_the_largest_limits(self):
        full = [list(range(1, 41))] * 10
        exact = math.perm(40, 10)
        self.assertGreater(exact, MODULUS)
        self.assertEqual(count_assignments(full), exact % MODULUS)

    def test_four_people_who_share_three_hats_block_everyone(self):
        # There are 40 hats for 10 people, and no single hat shows the problem.
        few, many = [7, 21, 40], list(range(1, 41))
        hats = [many] * 3 + [few] * 2 + [many] * 3 + [few] * 2
        self.assertEqual(count_assignments(hats), 0)
        self.assertEqual(assignments_and_best(hats, [1] * 40), (0, 0))
        self.assertIsNone(one_assignment(hats))
        hats[-1] = many
        want = math.factorial(3) * math.perm(37, 7)
        self.assertEqual(count_assignments(hats), want % MODULUS)

    def test_as_many_hats_as_people(self):
        self.assertEqual(
            count_assignments([list(range(31, 41))] * 10), math.factorial(10))

    def test_repeated_hat_in_a_list_counts_once(self):
        self.assertEqual(count_assignments([[2, 2]]), 1)
        self.assertEqual(count_assignments([[2, 2], [2, 3, 3]]), 1)

    def test_hat_numbers_may_be_large_and_sparse(self):
        self.assertEqual(count_assignments([[10**12, 7], [7, 10**15]]), 3)

    def test_empty_list_and_no_people(self):
        self.assertEqual(count_assignments([]), 1)
        self.assertEqual(count_assignments([[], [1], [2]]), 0)
        self.assertEqual(count_assignments([[], [1, 2]]), 0)

    def test_many_people_who_share_few_hats(self):
        # A table over sets of 200 people cannot be built, and none is needed.
        self.assertEqual(count_assignments([[1, 2, 3]] * 200), 0)

    def test_input_is_not_changed(self):
        hats = [[4, 3], [5, 4]]
        count_assignments(hats)
        one_assignment(hats)
        assignments_and_best(hats, [0, 0, 1, 2, 3])
        self.assertEqual(hats, [[4, 3], [5, 4]])


class ValueForm(unittest.TestCase):
    def test_first_and_last_hat_use_their_own_value(self):
        self.assertEqual(assignments_and_best([[1]], [3, 5, 8]), (1, 3))
        self.assertEqual(assignments_and_best([[3]], [3, 5, 8]), (1, 8))

    def test_best_total_needs_a_low_first_choice(self):
        # Person 0 must give up the best hat, and the best total then uses hats 2 and 1.
        self.assertEqual(assignments_and_best([[1, 2], [1]], [10, 1]), (1, 11))
        self.assertEqual(
            assignments_and_best([[1, 2], [1, 3]], [10, 9, 1]), (3, 19))

    def test_worthless_hats_still_count(self):
        self.assertEqual(assignments_and_best([[1, 2], [1, 2]], [0, 0]), (2, 0))

    def test_count_is_exact_beyond_the_modulus(self):
        everyone = [list(range(1, 15))] * 10
        exact = math.perm(14, 10)
        self.assertGreater(exact, MODULUS)
        self.assertEqual(
            assignments_and_best(everyone, list(range(14))),
            (exact, sum(range(4, 14))))

    def test_no_people(self):
        self.assertEqual(assignments_and_best([], [5, 6]), (1, 0))


class OneAssignment(unittest.TestCase):
    def check(self, hats):
        found = one_assignment(hats)
        self.assertIsNotNone(found)
        self.assertEqual(len(found), len(hats))
        self.assertEqual(len(set(found)), len(found))
        for hat, liked in zip(found, hats):
            self.assertIn(hat, liked)

    def test_last_person_moves_everyone(self):
        # Person i likes hats i+1 and i+2, and the last person likes only hat 1.
        # Everyone else must then move up by one hat.
        n = 1500
        self.check([[i + 1, i + 2] for i in range(n)] + [[1]])

    def test_few_hundred_people(self):
        self.check([list(range(1, 301))] * 300)
        self.assertIsNone(one_assignment([list(range(1, 300))] * 300))

    def test_empty_cases(self):
        self.assertEqual(one_assignment([]), [])
        self.assertIsNone(one_assignment([[1], []]))


class BadInput(unittest.TestCase):
    def test_bad_hat_numbers(self):
        for hat in (0, -1, True, 1.0, "1", None):
            with self.subTest(hat=hat):
                with self.assertRaises(ValueError):
                    count_assignments([[2], [hat]])
                with self.assertRaises(ValueError):
                    one_assignment([[2], [hat]])
                with self.assertRaises(ValueError):
                    assignments_and_best([[2], [hat]], [5, 6])

    def test_hat_without_a_value_and_bad_values(self):
        with self.assertRaises(ValueError):
            assignments_and_best([[3]], [5, 6])
        for value in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                assignments_and_best([[1]], [5, value])


class Randomized(unittest.TestCase):
    def test_against_listing_every_assignment(self):
        rng = random.Random(123)
        solvable = 0
        for _ in range(1500):
            n, m = rng.randint(1, 5), rng.randint(1, 6)
            hats = [
                rng.sample(range(1, m + 1), rng.randint(1, m)) for _ in range(n)
            ]
            points = [rng.randint(0, rng.choice([2, 50])) for _ in range(m)]
            found = all_assignments(hats)
            top = max((sum(points[h - 1] for h in pick) for pick in found), default=0)
            solvable += bool(found)
            with self.subTest(hats=hats, points=points):
                self.assertEqual(count_assignments(hats), len(found))
                self.assertEqual(
                    assignments_and_best(hats, points), (len(found), top))
                one = one_assignment(hats)
                if found:
                    self.assertIn(tuple(one), found)
                else:
                    self.assertIsNone(one)
        self.assertGreater(solvable, 300)
        self.assertLess(solvable, 1450)


if __name__ == "__main__":
    unittest.main()
