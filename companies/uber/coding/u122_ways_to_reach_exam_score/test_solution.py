import math
import random
import unittest
from itertools import product

from solution import (
    MODULUS,
    count_ways,
    count_ways_distinct_questions,
    count_ways_up_to,
)

SOURCE_TYPES = [[6, 1], [3, 2], [2, 3]]


def plans(target, types):
    """Every list of answered questions per type that scores exactly target."""
    choices = [range(count + 1) for count, _ in types]
    return [
        plan
        for plan in product(*choices)
        if sum(k * marks for k, (_, marks) in zip(plan, types)) == target
    ]


def simple_table(target, types):
    """The direct count: try every number of questions of every type."""
    ways = [1] + [0] * target
    for count, marks in types:
        ways = [
            sum(ways[s - j * marks] for j in range(min(count, s // marks) + 1))
            for s in range(target + 1)
        ]
    return ways


class Examples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_ways(6, SOURCE_TYPES), 7)
        self.assertEqual(len(plans(6, SOURCE_TYPES)), 7)

    def test_own_examples(self):
        self.assertEqual(count_ways(4, [[1, 1], [2, 2]]), 1)
        self.assertEqual(count_ways(5, [[3, 2]]), 0)
        self.assertEqual(count_ways(2, [[2, 1], [2, 1]]), 3)

    def test_follow_up_examples(self):
        self.assertEqual(
            count_ways_up_to(6, SOURCE_TYPES), [1, 1, 2, 3, 4, 5, 7])
        self.assertEqual(count_ways_distinct_questions(2, [[3, 1]]), 3)
        self.assertEqual(count_ways_distinct_questions(6, SOURCE_TYPES), 169)


class Edges(unittest.TestCase):
    def test_count_is_a_hard_limit(self):
        # Exactly count questions are allowed, and count + 1 are not.
        self.assertEqual(count_ways(6, [[3, 2]]), 1)
        self.assertEqual(count_ways(8, [[3, 2]]), 0)
        self.assertEqual(count_ways(8, [[3, 2], [1, 8]]), 1)
        self.assertEqual(count_ways_up_to(5, [[2, 1]]), [1, 1, 1, 0, 0, 0])

    def test_marks_above_target(self):
        self.assertEqual(count_ways(1, [[50, 2]]), 0)
        self.assertEqual(count_ways(1, [[1, 1], [50, 50]]), 1)

    def test_target_equal_to_one_question(self):
        self.assertEqual(count_ways(50, [[1, 50]]), 1)
        self.assertEqual(count_ways(49, [[1, 50]]), 0)

    def test_full_marks_and_one_more(self):
        self.assertEqual(count_ways(18, SOURCE_TYPES), 1)
        self.assertEqual(count_ways(19, SOURCE_TYPES), 0)
        self.assertEqual(count_ways_distinct_questions(18, SOURCE_TYPES), 1)
        self.assertEqual(count_ways_distinct_questions(19, SOURCE_TYPES), 0)

    def test_huge_target_is_rejected_without_a_table(self):
        self.assertEqual(count_ways(10**18, SOURCE_TYPES), 0)
        self.assertEqual(count_ways_distinct_questions(10**18, SOURCE_TYPES), 0)

    def test_target_zero_and_no_types(self):
        self.assertEqual(count_ways(0, SOURCE_TYPES), 1)
        self.assertEqual(count_ways(0, []), 1)
        self.assertEqual(count_ways(1, []), 0)
        self.assertEqual(count_ways_up_to(2, []), [1, 0, 0])

    def test_order_of_types_does_not_matter(self):
        self.assertEqual(count_ways(6, SOURCE_TYPES[::-1]), 7)
        self.assertEqual(count_ways(4, [[2, 2], [1, 1]]), 1)

    def test_low_and_high_scores_mirror_each_other(self):
        table = count_ways_up_to(18, SOURCE_TYPES)
        self.assertEqual(table, table[::-1])

    def test_largest_limits_need_the_modulus(self):
        types = [[50, 1]] * 50
        # Without the modulus this is a plain count with a known exact value.
        exact = simple_table(300, types)[300]
        self.assertGreater(exact, MODULUS)
        self.assertEqual(count_ways(300, types), exact % MODULUS)
        mixed = [[50, m] for m in range(1, 51)]
        self.assertEqual(
            count_ways(1000, mixed), simple_table(1000, mixed)[1000] % MODULUS)

    def test_answer_is_reduced_after_a_subtraction(self):
        # Here a subtraction takes a larger remainder from a smaller one in the last type.
        types = [[50, 1]] * 7
        exact = simple_table(200, types)[200]
        self.assertGreater(exact, MODULUS)
        self.assertEqual(count_ways(200, types), exact % MODULUS)
        for ways in count_ways_up_to(200, types):
            self.assertTrue(0 <= ways < MODULUS)

    def test_huge_counts_do_not_matter(self):
        # Full marks exceed the target by far, and at most one 999-point question fits.
        types = [[10**12, 1], [10**12, 999]]
        self.assertEqual(count_ways(1000, types), 2)
        self.assertEqual(count_ways_up_to(1000, types), [1] * 999 + [2, 2])

    def test_distinct_questions_match_a_binomial(self):
        self.assertEqual(
            count_ways_distinct_questions(1000, [[50, 1]] * 30),
            math.comb(1500, 1000) % MODULUS)

    def test_input_is_not_changed(self):
        types = [[6, 1], [3, 2]]
        count_ways(4, types)
        count_ways_distinct_questions(4, types)
        self.assertEqual(types, [[6, 1], [3, 2]])

    def test_bad_input(self):
        bad = [
            (-1, [[1, 1]]), (True, [[1, 1]]), (2.0, [[1, 1]]), ("2", [[1, 1]]),
            (2, [[0, 1]]), (2, [[1, 0]]), (2, [[-1, 1]]), (2, [[1, -1]]),
            (2, [[1.0, 1]]), (2, [[1, True]]), (2, [[1]]), (2, [[1, 1, 1]]),
            (2, [5]), (2, [[1, 1], None]), (2, ["12"]),
        ]
        for target, types in bad:
            for function in (
                count_ways, count_ways_up_to, count_ways_distinct_questions
            ):
                with self.subTest(target=target, types=types, f=function.__name__):
                    with self.assertRaises(ValueError):
                        function(target, types)


class Randomized(unittest.TestCase):
    def test_against_listing_every_plan(self):
        rng = random.Random(122)
        reachable = 0
        for _ in range(700):
            types = [
                [rng.randint(1, 4), rng.randint(1, 6)]
                for _ in range(rng.randint(1, 4))
            ]
            target = rng.randint(1, 30)
            found = plans(target, types)
            reachable += bool(found)
            with self.subTest(target=target, types=types):
                self.assertEqual(count_ways(target, types), len(found))
                self.assertEqual(
                    count_ways_up_to(target, types), simple_table(target, types))
                sets = sum(
                    math.prod(math.comb(c, k) for k, (c, _) in zip(plan, types))
                    for plan in found
                )
                self.assertEqual(count_ways_distinct_questions(target, types), sets)
        self.assertGreater(reachable, 200)
        self.assertLess(reachable, 690)


if __name__ == "__main__":
    unittest.main()
