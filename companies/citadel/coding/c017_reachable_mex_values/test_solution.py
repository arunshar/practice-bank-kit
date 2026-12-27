"""Tests for c017. Every import comes from the module `solution`."""

import itertools
import random
import time
import unittest

from solution import (
    change_for_each_value,
    choices_per_value,
    findValidSizes,
    largest_value_with_budget,
    solve,
    valid_sizes_by_presence,
)

EXAMPLES = [
    ([0, 0], [1, 2]),  # source
    ([0], [1]),
    ([0, 1, 2], [0, 1, 3]),
    ([0, 0, 2], [1, 3]),
    ([0, 2, 2], [0, 1]),
    ([1, 1, 2], [0]),
    ([0, 1, 1, 3], [0, 2, 4]),
]

BAD_BLOCKS = [[], [1], [-1], [0, -1], [0, 2], [0, 1, 3], [0, 1.0], [0, "1"], [0, None], [False, 1]]


def mex_of(values):
    present = set(values)
    answer = 0
    while answer in present:
        answer += 1
    return answer


def outcomes(blocks):
    """Try every choice. Return a list of (choice, MEX) pairs."""
    result = [(None, mex_of(blocks))]
    for index, value in enumerate(blocks):
        if value < len(blocks) - 1:
            changed = list(blocks)
            changed[index] += 1
            result.append((index, mex_of(changed)))
    return result


def brute_reachable(blocks):
    return sorted({mex for _, mex in outcomes(blocks)})


def brute_presence(blocks):
    n = len(blocks)
    arrays = [list(blocks)]
    for index, value in enumerate(blocks):
        if value < n - 1:
            arrays.append(blocks[:index] + [value + 1] + blocks[index + 1:])
    return [k for k in range(n + 1) if any(set(range(k)) <= set(a) for a in arrays)]


def brute_budget(blocks, budget):
    n = len(blocks)
    seen = {tuple(sorted(blocks))}
    frontier = set(seen)
    for _ in range(budget):
        nxt = set()
        for state in frontier:
            for index, value in enumerate(state):
                if value < n - 1:
                    nxt.add(tuple(sorted(state[:index] + (value + 1,) + state[index + 1:])))
        frontier = nxt - seen
        seen |= nxt
    return max(mex_of(state) for state in seen)


def all_small_arrays(limit):
    for n in range(1, limit + 1):
        for values in itertools.product(range(n), repeat=n):
            yield list(values)


def random_blocks(rng):
    n = rng.randint(1, 14)
    if rng.random() < 0.5:
        return [rng.randrange(n) for _ in range(n)]
    # Close to a permutation, so that large answers and the cap appear often.
    blocks = list(range(n))
    for _ in range(rng.randint(0, 3)):
        blocks[rng.randrange(n)] = rng.randrange(n)
    rng.shuffle(blocks)
    return blocks


class ReachableTests(unittest.TestCase):
    def test_examples(self):
        for blocks, expected in EXAMPLES:
            with self.subTest(blocks=blocks):
                self.assertEqual(findValidSizes(blocks), expected)

    def test_cap_blocks_the_top_value(self):
        # The single copy of n - 1 may not be raised, so n - 1 is not reachable.
        self.assertEqual(findValidSizes([3, 1, 0, 2]), [0, 1, 2, 4])

    def test_value_just_below_the_cap_can_be_raised(self):
        self.assertEqual(findValidSizes([0, 1]), [0, 2])
        self.assertEqual(findValidSizes([0, 1, 1]), [0, 2, 3])

    def test_no_zero_means_only_zero(self):
        self.assertEqual(findValidSizes([1, 2, 3, 3]), [0])

    def test_all_zero(self):
        self.assertEqual(findValidSizes([0] * 6), [1, 2])

    def test_every_array_up_to_length_five(self):
        for blocks in all_small_arrays(5):
            self.assertEqual(findValidSizes(blocks), brute_reachable(blocks), blocks)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(3000):
            blocks = random_blocks(rng)
            self.assertEqual(findValidSizes(blocks), brute_reachable(blocks), blocks)

    def test_input_is_not_changed(self):
        blocks = [2, 0, 0, 1]
        for function in (findValidSizes, valid_sizes_by_presence, change_for_each_value,
                         choices_per_value, lambda b: largest_value_with_budget(b, 3)):
            function(blocks)
            self.assertEqual(blocks, [2, 0, 0, 1])

    def test_spare_copy_when_every_other_value_is_present(self):
        # Filling the last hole gives the largest possible answer, n.
        self.assertEqual(findValidSizes([2, 0, 2, 1]), [0, 1, 3, 4])
        self.assertEqual(findValidSizes([0, 0, 2, 3, 4]), [1, 5])

    def test_spare_copies_far_below_the_hole_do_not_help(self):
        self.assertEqual(findValidSizes([0, 0, 0, 1, 4]), [1, 2])
        self.assertEqual(findValidSizes([0, 0, 1, 1, 4, 4]), [2, 3])

    def test_order_of_the_blocks_does_not_matter(self):
        for order in itertools.permutations([0, 1, 1, 3, 3]):
            self.assertEqual(findValidSizes(order), [0, 2, 4])

    def test_bad_blocks(self):
        for function in (findValidSizes, valid_sizes_by_presence, change_for_each_value,
                         choices_per_value, lambda b: largest_value_with_budget(b, 1)):
            for blocks in BAD_BLOCKS:
                with self.subTest(blocks=blocks), self.assertRaises(ValueError):
                    function(blocks)

    def test_large_input_is_fast(self):
        n = 200_000
        start = time.perf_counter()
        self.assertEqual(findValidSizes(list(range(n))), list(range(n - 1)) + [n])
        doubled = [0] + list(range(n - 1))
        self.assertEqual(findValidSizes(doubled), list(range(1, n - 1)) + [n - 1])
        self.assertEqual(valid_sizes_by_presence(doubled), list(range(n)))
        self.assertLess(time.perf_counter() - start, 4.0)


class PresenceTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([0, 0], [0, 1, 2]),  # source
            ([0], [0, 1]),
            ([0, 0, 2], [0, 1, 2, 3]),
            ([0, 2, 2], [0, 1]),
            ([1, 1, 2], [0]),
        ]
        for blocks, expected in cases:
            with self.subTest(blocks=blocks):
                self.assertEqual(valid_sizes_by_presence(blocks), expected)

    def test_every_array_up_to_length_five(self):
        for blocks in all_small_arrays(5):
            self.assertEqual(valid_sizes_by_presence(blocks), brute_presence(blocks), blocks)


class SolveTests(unittest.TestCase):
    def test_both_definitions(self):
        self.assertEqual(solve("2\n0\n0\n"), "1\n2")
        self.assertEqual(solve("2\n0\n0\n", by_presence=True), "0\n1\n2")

    def test_any_whitespace(self):
        self.assertEqual(solve(" 4 0 1\r\n1\t3 "), "0\n2\n4")

    def test_leading_zeros(self):
        self.assertEqual(solve("02\n00\n0"), "1\n2")

    def test_malformed(self):
        for text in ["", "  \n", "0", "2\n0", "2\n0\n0\n0", "2\n0\n-1", "2\n0\n+1",
                     "2\n0\nx", "2\n0\n2", "2\n0\n\u0661", "2\n0\n\u00b2", "2\n0\n1.0"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class FollowUpTests(unittest.TestCase):
    def test_changes_by_hand(self):
        self.assertEqual(change_for_each_value([1, 0, 1, 3]), {0: 1, 2: None, 4: 0})
        self.assertEqual(change_for_each_value([0]), {1: None})

    def test_choices_by_hand(self):
        # Raising either 0 gives 3. The 2 is at the cap, so it adds no choice.
        self.assertEqual(choices_per_value([0, 0, 2]), {1: 1, 3: 2})
        self.assertEqual(choices_per_value([1, 1, 2]), {0: 3})

    def test_changes_and_choices_against_brute_force(self):
        rng = random.Random(170)
        cases = list(all_small_arrays(4)) + [random_blocks(rng) for _ in range(1500)]
        for blocks in cases:
            changes, tally = {}, {}
            for choice, mex in outcomes(blocks):  # nothing first, then index order
                changes.setdefault(mex, choice)
                tally[mex] = tally.get(mex, 0) + 1
            self.assertEqual(change_for_each_value(blocks), changes, blocks)
            self.assertEqual(choices_per_value(blocks), tally, blocks)

    def test_budget_by_hand(self):
        blocks = [0, 0, 0, 0]  # reaching MEX 4 costs 1 + 2 + 3
        self.assertEqual([largest_value_with_budget(blocks, b) for b in range(8)],
                         [1, 2, 2, 3, 3, 3, 4, 4])
        # The spare 1 covers the hole at 2 for less than the spare 0 would.
        self.assertEqual(largest_value_with_budget([0, 0, 1, 1], 1), 3)
        self.assertEqual(largest_value_with_budget([1, 1], 10), 0)

    def test_budget_against_brute_force(self):
        for blocks in all_small_arrays(4):
            for budget in range(7):
                self.assertEqual(largest_value_with_budget(blocks, budget),
                                 brute_budget(blocks, budget), (blocks, budget))
        rng = random.Random(1700)
        for _ in range(150):
            n = rng.randint(5, 6)
            blocks = [rng.randrange(n) for _ in range(n)]
            budget = rng.randint(0, 6)
            self.assertEqual(largest_value_with_budget(blocks, budget),
                             brute_budget(blocks, budget), (blocks, budget))

    def test_budget_of_one_matches_the_base_problem(self):
        for blocks in all_small_arrays(5):
            self.assertEqual(largest_value_with_budget(blocks, 1), findValidSizes(blocks)[-1])

    def test_bad_budget(self):
        for budget in (-1, 1.5, "1", None, True):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                largest_value_with_budget([0, 0], budget)


if __name__ == "__main__":
    unittest.main()
