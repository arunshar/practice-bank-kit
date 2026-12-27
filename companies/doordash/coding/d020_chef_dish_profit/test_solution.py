"""Tests for d020: assign chefs to dishes for the most profit."""
import random
import unittest

from solution import (
    ProfitLookup,
    assign_dishes,
    build_profit_table,
    max_total_profit,
    max_total_profit_by_level,
    max_total_profit_from_table,
    max_total_profit_one_chef_per_dish,
)

EXAMPLES = [
    ([3, 7, 5], [2, 5, 8], [10, 40, 90], 90),
    ([5, 9], [1, 6, 4], [50, 20, 30], 100),
    ([1, 4], [2, 4], [10, 15], 15),
    ([6, 6], [3, 3], [5, 8], 16),
    ([4], [1], [-5], 0),
]


def brute_best(skill, difficulties, profits):
    """Try every dish for one chef."""
    return max([0] + [p for d, p in zip(difficulties, profits) if d <= skill])


def brute_total(chefs, difficulties, profits):
    return sum(brute_best(skill, difficulties, profits) for skill in chefs)


def brute_assignment(chefs, difficulties, profits):
    result = []
    for skill in chefs:
        best = brute_best(skill, difficulties, profits)
        choice = None
        if best > 0:
            for dish, (d, p) in enumerate(zip(difficulties, profits)):
                if d <= skill and p == best:
                    choice = dish
                    break
        result.append(choice)
    return result


def brute_single_use(chefs, difficulties, profits, used=frozenset()):
    """Try every choice for the first chef, then solve the rest."""
    if not chefs:
        return 0
    best = brute_single_use(chefs[1:], difficulties, profits, used)
    for dish, (d, p) in enumerate(zip(difficulties, profits)):
        if dish not in used and d <= chefs[0]:
            rest = brute_single_use(chefs[1:], difficulties, profits, used | {dish})
            best = max(best, p + rest)
    return best


def random_case(rng, max_chefs, max_dishes):
    dishes = rng.randint(0, max_dishes)
    return (
        [rng.randint(0, 9) for _ in range(rng.randint(0, max_chefs))],
        [rng.randint(0, 9) for _ in range(dishes)],
        [rng.randint(-4, 12) for _ in range(dishes)],
    )


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for chefs, difficulties, profits, expected in EXAMPLES:
            with self.subTest(chefs=chefs):
                self.assertEqual(max_total_profit(chefs, difficulties, profits), expected)

    def test_empty_inputs(self):
        self.assertEqual(max_total_profit([], [1], [5]), 0)
        self.assertEqual(max_total_profit([3, 4], [], []), 0)
        self.assertEqual(max_total_profit([], [], []), 0)

    def test_equal_skill_is_enough_and_one_less_is_not(self):
        self.assertEqual(max_total_profit([5], [5], [7]), 7)
        self.assertEqual(max_total_profit([4], [5], [7]), 0)

    def test_level_zero(self):
        self.assertEqual(max_total_profit([0], [0], [3]), 3)

    def test_huge_levels_with_ties_and_a_hard_dish_that_pays_less(self):
        big = 10**9
        chefs, levels = [big - 1, big, big, 0], [big, 1, big, big]
        self.assertEqual(max_total_profit(chefs, levels, [7, 9, 12, 12]), 9 + 12 + 12)
        self.assertEqual(max_total_profit(chefs, levels, [7, 9, 8, -3]), 27)

    def test_many_chefs_share_one_dish(self):
        self.assertEqual(max_total_profit([2, 2, 2], [2], [4]), 12)

    def test_inputs_are_not_changed(self):
        chefs, difficulties, profits = [5, 1], [4, 2], [9, 3]
        max_total_profit(chefs, difficulties, profits)
        self.assertEqual((chefs, difficulties, profits), ([5, 1], [4, 2], [9, 3]))

    def test_large_input(self):
        n = 50_000
        self.assertEqual(
            max_total_profit(list(range(n, 0, -1)), list(range(1, n + 1)), list(range(1, n + 1))),
            n * (n + 1) // 2,
        )

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(2000):
            case = random_case(rng, 7, 7)
            self.assertEqual(max_total_profit(*case), brute_total(*case), case)


class Validation(unittest.TestCase):
    def test_bad_chefs_and_dishes(self):
        bad_cases = [
            ([-1], [1], [1]),
            ([1], [-1], [1]),
            ([1], [1, 2], [1]),
            ([1], [1], [1, 2]),
            ([1.5], [1], [1]),
            ([1], ["1"], [1]),
            ([1], [1], [None]),
            ([True], [1], [1]),
            ([1], [1], [False]),
        ]
        functions = [max_total_profit, assign_dishes, max_total_profit_one_chef_per_dish]
        for function in functions:
            for case in bad_cases:
                with self.subTest(function=function.__name__, case=case):
                    with self.assertRaises(ValueError):
                        function(*case)

    def test_bad_menu(self):
        for function in (build_profit_table, ProfitLookup):
            for menu in (([-1], [1]), ([1], [1, 2]), ([1], [2.5]), ([True], [1])):
                with self.subTest(function=function.__name__, menu=menu):
                    with self.assertRaises(ValueError):
                        function(*menu)


class ProfitsByLevel(unittest.TestCase):
    def test_lookup(self):
        # Level 2 pays the most, but no dish uses it.
        self.assertEqual(max_total_profit_by_level([1, 3], [1, 3], [0, 5, 99, 8]), 13)

    def test_difficulty_outside_the_list(self):
        for difficulty in (-1, 2):
            with self.subTest(difficulty=difficulty):
                with self.assertRaises(ValueError):
                    max_total_profit_by_level([5], [difficulty], [1, 2])

    def test_bad_values(self):
        with self.assertRaises(ValueError):
            max_total_profit_by_level([-1], [0], [1])
        with self.assertRaises(ValueError):
            max_total_profit_by_level([1], [0], [1.5])

    def test_random(self):
        rng = random.Random(21)
        for _ in range(500):
            chefs, difficulties, _ = random_case(rng, 6, 6)
            levels = [rng.randint(-4, 12) for _ in range(10)]
            expected = brute_total(chefs, difficulties, [levels[d] for d in difficulties])
            self.assertEqual(max_total_profit_by_level(chefs, difficulties, levels), expected)


class ProfitTable(unittest.TestCase):
    def test_build(self):
        self.assertEqual(build_profit_table([4, 1, 3, 1], [30, 20, 5, 10]), [0, 20, 20, 20, 30])

    def test_build_edge_cases(self):
        self.assertEqual(build_profit_table([], []), [])
        self.assertEqual(build_profit_table([0], [6]), [6])
        self.assertEqual(build_profit_table([2], [-3]), [0, 0, 0])

    def test_use(self):
        self.assertEqual(max_total_profit_from_table([0, 2, 4, 100], [0, 20, 20, 20, 30]), 80)
        self.assertEqual(max_total_profit_from_table([3], []), 0)
        self.assertEqual(max_total_profit_from_table([], [1, 2]), 0)

    def test_bad_table_or_skill(self):
        for chefs, table in (([1], [5, 4]), ([1], [-1, 3]), ([1], [1.5]), ([-1], [1, 2]), ([-1], [])):
            with self.subTest(chefs=chefs, table=table):
                with self.assertRaises(ValueError):
                    max_total_profit_from_table(chefs, table)

    def test_random_table(self):
        rng = random.Random(22)
        for _ in range(1000):
            chefs, difficulties, profits = random_case(rng, 6, 6)
            table = build_profit_table(difficulties, profits)
            size = max(difficulties) + 1 if difficulties else 0
            expected = [brute_best(level, difficulties, profits) for level in range(size)]
            self.assertEqual(table, expected)
            self.assertEqual(
                max_total_profit_from_table(chefs, table),
                brute_total(chefs, difficulties, profits),
            )


class Assignment(unittest.TestCase):
    def test_original_order_and_idle_chef(self):
        self.assertEqual(assign_dishes([7, 1, 3], [5, 2], [40, 10]), [0, None, 1])

    def test_tie_goes_to_lowest_index(self):
        self.assertEqual(assign_dishes([9, 2], [6, 2, 2], [10, 10, 10]), [0, 1])

    def test_tie_across_levels_keeps_the_lowest_reachable_index(self):
        # The weak chef cannot reach dish 0, which ties with dish 2.
        self.assertEqual(assign_dishes([3, 8, 8], [7, 9, 3], [6, 99, 6]), [2, 0, 0])

    def test_zero_profit_means_idle(self):
        self.assertEqual(assign_dishes([5], [1, 2], [0, -1]), [None])

    def test_random(self):
        rng = random.Random(23)
        for _ in range(2000):
            case = random_case(rng, 7, 7)
            self.assertEqual(assign_dishes(*case), brute_assignment(*case), case)


class OneChefPerDish(unittest.TestCase):
    def test_weak_chef_takes_the_shared_best_dish(self):
        # The strong chef must leave dish 0 to the weak one, whatever the input order.
        self.assertEqual(max_total_profit_one_chef_per_dish([9, 1], [1, 9], [10, 9]), 19)
        self.assertEqual(max_total_profit_one_chef_per_dish([2, 2, 2], [2, 2], [5, 5]), 10)

    def test_small_cases(self):
        self.assertEqual(max_total_profit_one_chef_per_dish([5, 5], [1, 5], [50, 20]), 70)
        self.assertEqual(max_total_profit_one_chef_per_dish([5, 5, 5], [5], [9]), 9)
        self.assertEqual(max_total_profit_one_chef_per_dish([1, 9], [1, 9], [10, 3]), 13)
        self.assertEqual(max_total_profit_one_chef_per_dish([4, 4], [1, 1], [6, -2]), 6)
        self.assertEqual(max_total_profit_one_chef_per_dish([], [], []), 0)

    def test_random(self):
        rng = random.Random(24)
        for _ in range(400):
            case = random_case(rng, 4, 5)
            self.assertEqual(
                max_total_profit_one_chef_per_dish(*case), brute_single_use(*case), case
            )


class Lookup(unittest.TestCase):
    def test_boundaries_with_large_levels(self):
        lookup = ProfitLookup([10**9, 5], [70, 20])
        self.assertEqual(
            [lookup.best_for(s) for s in (0, 4, 5, 10**9 - 1, 10**9, 10**9 + 1)],
            [0, 0, 20, 20, 70, 70],
        )

    def test_empty_menu_and_bad_skill(self):
        self.assertEqual(ProfitLookup([], []).best_for(3), 0)
        for skill in (-1, 1.0, True):
            with self.subTest(skill=skill):
                with self.assertRaises(ValueError):
                    ProfitLookup([1], [1]).best_for(skill)

    def test_random(self):
        rng = random.Random(25)
        for _ in range(500):
            _, difficulties, profits = random_case(rng, 0, 7)
            lookup = ProfitLookup(difficulties, profits)
            for skill in range(12):
                self.assertEqual(lookup.best_for(skill), brute_best(skill, difficulties, profits))


if __name__ == "__main__":
    unittest.main()
