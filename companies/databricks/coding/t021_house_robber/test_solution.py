"""Tests for t021. Run with: practicebank test t021 --target solution"""

import functools
import itertools
import random
import unittest

from solution import (
    choose_houses_circle,
    max_loot_circle,
    max_loot_circle_with_gap,
    max_loot_row,
    max_loot_tree,
)

ROW_CASES = [
    ([2, 7, 9, 3, 1], 12),
    ([1, 2, 3, 1], 4),
    ([10, 1, 1, 10], 20),
    ([3, 4, 3, 0], 6),
    ([4, 9], 9),
    ([7], 7),
    ([], 0),
]

CIRCLE_CASES = [
    ([2, 3, 2], 3),
    ([1, 2, 3, 1], 4),
    ([1, 2, 3], 3),
    ([7], 7),
    ([4, 9], 9),
    ([5, 1, 1, 5, 1, 1], 10),
    ([3, 4, 3, 0], 6),
    ([10, 1, 1, 10], 11),
]


def leaf(amount):
    """Build a tree with one house."""
    return (amount, None, None)


TREE_CASES = [
    ((3, (2, None, leaf(3)), (3, None, leaf(1))), 7),
    ((3, (4, leaf(1), leaf(3)), (5, None, leaf(1))), 9),
    ((10, (1, (1, leaf(10), None), None), None), 20),
    (None, 0),
    (leaf(7), 7),
    (leaf(0), 0),
    ((4, leaf(9), None), 9),
    ((4, None, leaf(9)), 9),
    ((9, leaf(4), leaf(4)), 9),
    ((9, leaf(5), leaf(5)), 10),
]


def random_tree(rng, size):
    """Return a random tree with size houses, plus its amounts and edges."""
    amounts = [rng.randint(0, 9) for _ in range(size)]
    children = [[None, None] for _ in range(size)]
    free = [(0, 0), (0, 1)]
    edges = []
    for house in range(1, size):
        parent, side = free.pop(rng.randrange(len(free)))
        children[parent][side] = house
        edges.append((parent, house))
        free += [(house, 0), (house, 1)]
    built = [None] * size
    for house in reversed(range(size)):
        left, right = (
            None if child is None else built[child] for child in children[house]
        )
        built[house] = (amounts[house], left, right)
    return (built[0] if size else None), amounts, edges


def brute_force_edges(amounts, edges):
    """Return the best total over subsets that hold no edge's two ends."""
    n = len(amounts)
    return max(
        sum(amounts[i] for i in range(n) if mask >> i & 1)
        for mask in range(1 << n)
        if not any(mask >> a & 1 and mask >> b & 1 for a, b in edges)
    )


def brute_force(nums, gap, ring):
    """Try every subset of houses and return the best allowed total."""
    n = len(nums)
    best = 0
    for mask in range(1 << n):
        chosen = [i for i in range(n) if mask >> i & 1]
        allowed = True
        for a, i in enumerate(chosen):
            for j in chosen[a + 1:]:
                distance = min(j - i, n - j + i) if ring else j - i
                if distance <= gap:
                    allowed = False
        if allowed:
            best = max(best, sum(nums[i] for i in chosen))
    return best


@functools.lru_cache(maxsize=None)
def allowed_sets(n, gap):
    """List every set of ring houses in which all distances are above gap."""
    result = set()
    for size in range(n + 1):
        for chosen in itertools.combinations(range(n), size):
            pairs = itertools.combinations(chosen, 2)
            if all(min(j - i, n - j + i) > gap for i, j in pairs):
                result.add(chosen)
    return result


def brute_force_cached(nums, gap):
    """Return the best ring total over the allowed sets."""
    return max(sum(nums[i] for i in s) for s in allowed_sets(len(nums), gap))


class CircleTests(unittest.TestCase):
    def test_examples(self):
        for nums, expected in CIRCLE_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(max_loot_circle(nums), expected)

    def test_empty(self):
        self.assertEqual(max_loot_circle([]), 0)

    def test_two_houses_in_both_orders(self):
        self.assertEqual(max_loot_circle([9, 4]), 9)
        self.assertEqual(max_loot_circle([4, 9]), 9)

    def test_rich_first_and_last_cannot_both_be_used(self):
        self.assertEqual(max_loot_circle([10, 1, 1, 10]), 11)

    def test_best_choice_needs_the_first_house(self):
        self.assertEqual(max_loot_circle([10, 1, 5, 1]), 15)

    def test_best_choice_needs_the_last_house(self):
        self.assertEqual(max_loot_circle([1, 5, 1, 10]), 15)

    def test_all_zero(self):
        self.assertEqual(max_loot_circle([0, 0, 0, 0]), 0)

    def test_large_ring(self):
        self.assertEqual(max_loot_circle([1] * 100_000), 50_000)
        self.assertEqual(max_loot_circle([1] * 99_999), 49_999)

    def test_input_is_not_changed(self):
        nums = [5, 1, 1, 5, 1, 1]
        max_loot_circle(nums)
        choose_houses_circle(nums)
        max_loot_circle_with_gap(nums, 2)
        max_loot_row(nums)
        self.assertEqual(nums, [5, 1, 1, 5, 1, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(500):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(0, 9))]
            with self.subTest(nums=nums):
                self.assertEqual(
                    max_loot_circle(nums), brute_force(nums, 1, True)
                )


class RowTests(unittest.TestCase):
    def test_examples(self):
        for nums, expected in ROW_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(max_loot_row(nums), expected)

    def test_ends_are_not_neighbors(self):
        self.assertEqual(max_loot_row([2, 3, 2]), 4)

    def test_large_street(self):
        self.assertEqual(max_loot_row([1] * 100_000), 50_000)
        self.assertEqual(max_loot_row([1] * 99_999), 50_000)

    def test_every_short_street(self):
        for n in range(7):
            for nums in itertools.product((0, 1, 3), repeat=n):
                self.assertEqual(
                    max_loot_row(nums), brute_force(nums, 1, False), nums
                )

    def test_random_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(300):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(0, 9))]
            with self.subTest(nums=nums):
                self.assertEqual(
                    max_loot_row(nums), brute_force(nums, 1, False)
                )


class TreeTests(unittest.TestCase):
    def test_examples(self):
        for root, expected in TREE_CASES:
            with self.subTest(root=root):
                self.assertEqual(max_loot_tree(root), expected)

    def test_long_path_matches_the_street(self):
        rng = random.Random(30)
        nums = [rng.randint(0, 9) for _ in range(100_000)]
        root = None
        for number, amount in enumerate(reversed(nums)):
            # Switch sides so that both kinds of child are used.
            root = (amount, root, None) if number % 2 else (amount, None, root)
        # assertEqual would only print the two totals, never the deep tree.
        self.assertEqual(max_loot_tree(root), max_loot_row(nums))

    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(500):
            root, amounts, edges = random_tree(rng, rng.randint(0, 9))
            with self.subTest(root=root):
                self.assertEqual(
                    max_loot_tree(root), brute_force_edges(amounts, edges)
                )

    def test_bad_nodes(self):
        bad = [
            (1, None),
            (1, None, None, None),
            [1, None, None],
            5,
            (),
            (1, 2, None),
            (1, None, (1, None)),
            leaf(-1),
            (1, leaf(-1), None),
            (1, None, leaf(2.5)),
            leaf(True),
            leaf("3"),
            leaf(None),
        ]
        for root in bad:
            with self.subTest(root=root):
                with self.assertRaises(ValueError):
                    max_loot_tree(root)


class AdversarialTests(unittest.TestCase):
    """Added in review: exact big integers, plateaus and other sequence types."""

    def test_amounts_beyond_float_precision(self):
        big = 10**30
        nums = [big + 1, big, 0, big, big + 2]
        self.assertEqual(max_loot_row(nums), 2 * big + 3)
        self.assertEqual(max_loot_circle(nums), 2 * big + 2)
        self.assertEqual(max_loot_circle_with_gap(nums, 1), 2 * big + 2)
        self.assertEqual(sum(nums[i] for i in choose_houses_circle(nums)), 2 * big + 2)
        root = (big + 1, (big, (0, (big, leaf(big + 2), None), None), None), None)
        self.assertEqual(max_loot_tree(root), 2 * big + 3)

    def test_tuples_and_ranges_are_accepted(self):
        self.assertEqual(max_loot_row(range(5)), 6)
        self.assertEqual(max_loot_circle(range(5)), 6)
        self.assertEqual(choose_houses_circle((0, 1, 2, 3, 4)), [2, 4])

    def test_tree_may_skip_two_levels_on_both_sides(self):
        side = (1, (1, leaf(9), leaf(9)), None)
        self.assertEqual(max_loot_tree((5, side, side)), 41)

    def test_equal_amounts_on_an_odd_ring(self):
        for n in (3, 5, 7, 9):
            chosen = choose_houses_circle([4] * n)
            self.assertEqual(len(chosen), n // 2)
            self.assertFalse({0, n - 1} <= set(chosen))


class ChooseHousesTests(unittest.TestCase):
    def check_choice(self, nums, expected_total):
        chosen = choose_houses_circle(nums)
        n = len(nums)
        self.assertEqual(chosen, sorted(set(chosen)))
        for index in chosen:
            self.assertTrue(0 <= index < n)
        if n >= 2:
            for index in chosen:
                self.assertNotIn((index + 1) % n, chosen)
        self.assertEqual(sum(nums[i] for i in chosen), expected_total)

    def test_examples(self):
        for nums, expected in CIRCLE_CASES:
            with self.subTest(nums=nums):
                self.check_choice(nums, expected)

    def test_unique_choices(self):
        self.assertEqual(choose_houses_circle([1, 2, 3, 1]), [0, 2])
        self.assertEqual(choose_houses_circle([5, 1, 1, 5, 1, 1]), [0, 3])
        self.assertEqual(choose_houses_circle([1, 5, 1, 10]), [1, 3])
        self.assertEqual(choose_houses_circle([7]), [0])

    def test_empty(self):
        self.assertEqual(choose_houses_circle([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(500):
            nums = [rng.randint(0, 6) for _ in range(rng.randint(0, 9))]
            with self.subTest(nums=nums):
                self.check_choice(nums, brute_force(nums, 1, True))


class GapTests(unittest.TestCase):
    def test_distance_equal_to_gap_is_not_allowed(self):
        nums = [5, 1, 1, 5, 1, 1]
        self.assertEqual(max_loot_circle_with_gap(nums, 2), 10)
        self.assertEqual(max_loot_circle_with_gap(nums, 3), 5)

    def test_gap_zero_allows_every_house(self):
        self.assertEqual(max_loot_circle_with_gap([1, 2, 3], 0), 6)
        self.assertEqual(max_loot_circle_with_gap([4], 0), 4)

    def test_gap_larger_than_ring(self):
        self.assertEqual(max_loot_circle_with_gap([1, 2, 3], 50), 3)

    def test_empty(self):
        self.assertEqual(max_loot_circle_with_gap([], 2), 0)

    def test_gap_one_matches_the_ring_task(self):
        for nums, expected in CIRCLE_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(max_loot_circle_with_gap(nums, 1), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(600):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(0, 10))]
            gap = rng.randint(0, 5)
            with self.subTest(nums=nums, gap=gap):
                self.assertEqual(
                    max_loot_circle_with_gap(nums, gap),
                    brute_force(nums, gap, True),
                )


class ExhaustiveTests(unittest.TestCase):
    """Cover every short ring, so ties, zeros and the ring seam are all hit."""

    def test_every_short_ring_and_gap(self):
        for n in range(8):
            for nums in itertools.product((0, 1, 3), repeat=n):
                for gap in range(n // 2 + 2):
                    expected = brute_force_cached(nums, gap)
                    self.assertEqual(
                        max_loot_circle_with_gap(nums, gap), expected, (nums, gap)
                    )
                    if gap == 1:
                        self.assertEqual(max_loot_circle(nums), expected, nums)
                        chosen = choose_houses_circle(nums)
                        self.assertIn(tuple(chosen), allowed_sets(n, 1), nums)
                        self.assertEqual(sum(nums[i] for i in chosen), expected, nums)

    def test_wrap_distance_at_the_gap_limit(self):
        # Houses 1 and 6 are 5 steps apart one way and 3 steps the other way.
        nums = [0, 9, 0, 0, 0, 0, 9, 0]
        self.assertEqual(max_loot_circle_with_gap(nums, 2), 18)
        self.assertEqual(max_loot_circle_with_gap(nums, 3), 9)


class ValidationTests(unittest.TestCase):
    def test_bad_amounts(self):
        functions = [
            max_loot_circle,
            max_loot_row,
            choose_houses_circle,
            lambda nums: max_loot_circle_with_gap(nums, 1),
        ]
        for number, function in enumerate(functions):
            for nums in ([-1], [1, -2, 3], [1, 2.5], [True, 2], ["3"], [None]):
                with self.subTest(function=number, nums=nums):
                    with self.assertRaises(ValueError):
                        function(nums)

    def test_bad_gap(self):
        for gap in (-1, 1.0, True, "1", None):
            with self.subTest(gap=gap):
                with self.assertRaises(ValueError):
                    max_loot_circle_with_gap([1, 2, 3], gap)


if __name__ == "__main__":
    unittest.main()
