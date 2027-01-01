import random
import unittest
from itertools import permutations, product

from solution import (
    balanced_prefix_string,
    balanced_prefix_string_low_memory,
    balanced_prefix_string_with_repeats,
    balanced_prefix_windows,
    count_aligned_steps,
)

# The first two come from the source.
EXAMPLES = [
    ([5, 3, 1, 2, 4], "11111"),
    ([2, 4, 1, 3], "1001"),
    ([3, 1, 4, 2, 5], "10011"),
    ([1], "1"),
]


def brute_windows(a):
    """Check every subarray of length k against the sorted list 1..k."""
    n = len(a)
    result = []
    for k in range(1, n + 1):
        hit = None
        for left in range(n - k + 1):
            if sorted(a[left:left + k]) == list(range(1, k + 1)):
                hit = (left, left + k - 1)
                break
        result.append(hit)
    return result


def brute_string(a):
    return "".join("0" if w is None else "1" for w in brute_windows(a))


class PermutationTests(unittest.TestCase):
    solvers = (balanced_prefix_string, balanced_prefix_string_low_memory)

    def test_examples(self):
        for solve in self.solvers:
            for p, expected in EXAMPLES:
                with self.subTest(solve=solve.__name__, p=p):
                    self.assertEqual(solve(p), expected)

    def test_empty(self):
        for solve in self.solvers:
            self.assertEqual(solve([]), "")
        self.assertEqual(balanced_prefix_windows([]), [])

    def test_one_at_either_edge(self):
        for solve in self.solvers:
            self.assertEqual(solve([1, 2, 3, 4]), "1111")
            self.assertEqual(solve([4, 3, 2, 1]), "1111")
            self.assertEqual(solve([1, 4, 3, 2]), "1001")
            self.assertEqual(solve([2, 3, 4, 1]), "1001")

    def test_blocks_that_end_at_the_edges(self):
        # The window reaches one edge early and must keep growing the other way.
        for solve in self.solvers:
            self.assertEqual(solve([1, 2, 5, 3, 4]), "11001")
            self.assertEqual(solve([4, 3, 5, 2, 1]), "11001")

    def test_windows(self):
        self.assertEqual(
            balanced_prefix_windows([3, 1, 4, 2, 5]),
            [(1, 1), None, None, (0, 3), (0, 4)],
        )

    def test_every_small_permutation(self):
        for n in range(1, 7):
            for p in permutations(range(1, n + 1)):
                expected = brute_string(p)
                for solve in self.solvers:
                    self.assertEqual(solve(p), expected, p)
                self.assertEqual(balanced_prefix_windows(p), brute_windows(p))

    def test_random_permutations(self):
        rng = random.Random(17)
        for _ in range(300):
            n = rng.randint(1, 25)
            # Values grow outward from 1, then a few swaps mix in some 0s.
            values = list(range(1, n + 1))
            p = []
            for v in values:
                p.insert(0 if rng.random() < 0.5 else len(p), v)
            for _ in range(rng.randint(0, 3)):
                i, j = rng.randrange(n), rng.randrange(n)
                p[i], p[j] = p[j], p[i]
            expected = brute_string(p)
            for solve in self.solvers:
                self.assertEqual(solve(p), expected, p)
            self.assertEqual(balanced_prefix_windows(p), brute_windows(p))

    def test_growth_that_switches_sides_at_every_step(self):
        # The values leave the 1 in turn: ..., 5, 3, 1, 2, 4, ... so every k works.
        for n in (2, 3, 8, 9):
            p = list(range(1, n + 1, 2))[::-1] + list(range(2, n + 1, 2))
            for solve in self.solvers:
                self.assertEqual(solve(p), "1" * n)
                self.assertEqual(solve(p[::-1]), "1" * n)

    def test_a_swap_changes_only_the_characters_between_the_two_values(self):
        rng = random.Random(3)
        for _ in range(300):
            n = rng.randint(2, 12)
            p = rng.sample(range(1, n + 1), n)
            i, j = rng.sample(range(n), 2)
            low, high = sorted((p[i], p[j]))
            for solve in self.solvers:
                before = solve(p)
                q = p[:]
                q[i], q[j] = q[j], q[i]
                after = solve(q)
                self.assertEqual(before[: low - 1], after[: low - 1])
                self.assertEqual(before[high - 1:], after[high - 1:])
                self.assertEqual((after[0], after[-1]), ("1", "1"))

    def test_invalid_values(self):
        for bad in ([0, 1], [-1, 1], [1, 3], [1, True], [1, 2.0], ["1"], [None]):
            for solve in self.solvers + (balanced_prefix_windows,):
                with self.subTest(solve=solve.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        solve(bad)

    def test_repeats_and_missing_one(self):
        for bad in ([1, 1], [2, 2], [1, 2, 2]):
            with self.assertRaises(ValueError):
                balanced_prefix_string(bad)
            with self.assertRaises(ValueError):
                balanced_prefix_windows(bad)
        with self.assertRaises(ValueError):
            balanced_prefix_string_low_memory([2, 2])

    def test_input_is_unchanged(self):
        for solve in self.solvers + (
            balanced_prefix_windows,
            balanced_prefix_string_with_repeats,
        ):
            p = [3, 1, 4, 2, 5]
            solve(p)
            self.assertEqual(p, [3, 1, 4, 2, 5])

    def test_large(self):
        n = 200_000
        for solve in self.solvers + (balanced_prefix_string_with_repeats,):
            self.assertEqual(solve(list(range(n, 0, -1))), "1" * n)
            split = [1] + list(range(3, n + 1)) + [2]
            self.assertEqual(solve(split), "1" + "0" * (n - 2) + "1")


class RepeatTests(unittest.TestCase):
    def test_examples(self):
        solve = balanced_prefix_string_with_repeats
        self.assertEqual(solve([2, 1, 2, 1, 3]), "11100")
        self.assertEqual(solve([2, 2]), "00")
        self.assertEqual(solve([1, 3, 1, 3]), "1000")
        self.assertEqual(solve([]), "")
        self.assertEqual(solve([10**12, 1]), "10")

    def test_repeat_at_both_ends_of_a_block(self):
        # Length 6 and sum 21 match 1..6, but 2 appears twice.
        for a in ([2, 7, 3, 1, 6, 2], [2, 6, 1, 3, 7, 2]):
            self.assertEqual(brute_string(a), "100000")
            self.assertEqual(balanced_prefix_string_with_repeats(a), "100000")

    def test_two_ones(self):
        solve = balanced_prefix_string_with_repeats
        self.assertEqual(solve([1, 1]), "10")
        self.assertEqual(solve([3, 2, 1, 1, 2, 3]), "111000")
        # Every block needs the first 1, and a second 1 follows them.
        self.assertEqual(solve([4, 2, 1, 3, 1]), "11110")

    def test_agrees_on_permutations(self):
        for p, expected in EXAMPLES:
            self.assertEqual(balanced_prefix_string_with_repeats(p), expected)

    def test_every_small_list(self):
        for n in range(1, 7):
            for a in product(range(1, 5), repeat=n):
                self.assertEqual(
                    balanced_prefix_string_with_repeats(a), brute_string(a), a
                )

    def test_random_lists(self):
        rng = random.Random(1717)
        for _ in range(400):
            a = []
            for _ in range(rng.randint(1, 5)):
                block = list(range(1, rng.randint(1, 6) + 1))
                rng.shuffle(block)
                a += block
            if rng.random() < 0.5:
                a[rng.randrange(len(a))] = rng.randint(1, 30)
            self.assertEqual(
                balanced_prefix_string_with_repeats(a), brute_string(a), a
            )

    def test_invalid_values(self):
        for bad in ([0], [1, -2], [True], [1.0], ["1"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    balanced_prefix_string_with_repeats(bad)


def brute_steps(order):
    """Compare the set of lit lights with 1..t after every step."""
    return sum(
        set(order[:t]) == set(range(1, t + 1)) for t in range(1, len(order) + 1)
    )


class LightTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_aligned_steps([2, 1, 3, 5, 4]), 3)
        self.assertEqual(count_aligned_steps([1, 2, 3]), 3)
        self.assertEqual(count_aligned_steps([3, 2, 1]), 1)
        self.assertEqual(count_aligned_steps([1]), 1)
        self.assertEqual(count_aligned_steps([]), 0)

    def test_a_block_that_does_not_start_at_the_front_does_not_count(self):
        # The base problem accepts every k here, and the lights need the front.
        self.assertEqual(balanced_prefix_string([5, 3, 1, 2, 4]), "11111")
        self.assertEqual(count_aligned_steps([5, 3, 1, 2, 4]), 1)

    def test_every_small_permutation(self):
        for n in range(1, 7):
            for p in permutations(range(1, n + 1)):
                self.assertEqual(count_aligned_steps(p), brute_steps(p), p)

    def test_invalid_values(self):
        for bad in ([0, 1], [1, 1], [1, 3], [1, True], ["1"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_aligned_steps(bad)


if __name__ == "__main__":
    unittest.main()
