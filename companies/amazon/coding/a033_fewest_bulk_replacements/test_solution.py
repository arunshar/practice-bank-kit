"""Tests for a033. The brute force applies operations exactly as stated."""

import random
import unittest
from itertools import groupby

from solution import (
    fewest_replacements,
    fewest_replacements_and_changes,
    fewest_replacements_on_ring,
    replacement_steps,
    running_fewest_replacements,
)

EXAMPLES = [
    ([3, 1, 1, 2], 0),
    ([1, 2, 1], 1),
    ([5, 8, 8, 8, 5], 1),
    ([1, 2, 1, 3, 2, 3], 2),
    ([4, 1, 4, 2, 2, 6, 2, 6], 2),
    ([-1, 0, -1, 9, 9], 1),
]


def is_finished(row, ring=False):
    keys = [key for key, _ in groupby(row)]
    if ring and len(keys) > 1 and keys[0] == keys[-1]:
        keys.pop()
    return len(keys) == len(set(keys))


def apply_step(row, x, y):
    return tuple(y if value == x else value for value in row)


def brute(row, ring=False):
    """Search level by level over real rows. Return (operations, changes)."""
    level = {tuple(row): 0}  # row -> fewest changes using exactly this many steps
    operations = 0
    while True:
        done = [cost for state, cost in level.items() if is_finished(state, ring)]
        if done:
            return operations, min(done)
        following = {}
        for state, cost in level.items():
            present = set(state)
            fresh = max(present) + 1  # one value from outside the row
            for x in present:
                for y in present | {fresh}:
                    if x == y:
                        continue
                    changed = apply_step(state, x, y)
                    total = cost + state.count(x)
                    if total < following.get(changed, total + 1):
                        following[changed] = total
        level = following
        operations += 1


def random_row(rng, max_length=8, pool=(-2, -1, 0, 5)):
    return [rng.choice(pool) for _ in range(rng.randint(1, max_length))]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for row, expected in EXAMPLES:
            with self.subTest(row=row):
                self.assertEqual(fewest_replacements(row), expected)

    def test_empty_and_single(self):
        self.assertEqual(fewest_replacements([]), 0)
        self.assertEqual(fewest_replacements([0]), 0)
        self.assertEqual(fewest_replacements([7, 7, 7]), 0)

    def test_touching_runs_stay_separate(self):
        self.assertEqual(fewest_replacements([1, 1, 2, 2]), 0)
        self.assertEqual(fewest_replacements([1, 2, 1, 3, 4, 3]), 2)

    def test_nested_values(self):
        self.assertEqual(fewest_replacements([1, 2, 3, 2, 4, 1]), 3)

    def test_input_is_not_modified(self):
        row = [1, 2, 1, 3]
        fewest_replacements(row)
        replacement_steps(row)
        fewest_replacements_and_changes(row)
        fewest_replacements_on_ring(row)
        running_fewest_replacements(row)
        self.assertEqual(row, [1, 2, 1, 3])

    def test_random_against_brute(self):
        rng = random.Random(33)
        for _ in range(400):
            row = random_row(rng)
            with self.subTest(row=row):
                self.assertEqual(fewest_replacements(row), brute(row)[0])

    def test_large_rows(self):
        n = 100_000
        nested = list(range(n)) + list(range(n - 1, -1, -1))
        self.assertEqual(fewest_replacements(nested), n - 1)
        self.assertEqual(fewest_replacements(list(range(2 * n))), 0)


class AdversarialTests(unittest.TestCase):
    def test_long_chain_of_neighbor_overlaps(self):
        # Each span overlaps only the next one: 0 1 0 2 1 3 2 4 3 ...
        k = 50_000
        row = [0]
        for value in range(1, k):
            row += [value, value - 1]
        self.assertEqual(fewest_replacements(row), k - 1)
        self.assertEqual(fewest_replacements_and_changes(row), (k - 1, 2 * k - 3))
        self.assertEqual(running_fewest_replacements(row)[-1], k - 1)

    def test_group_that_ends_right_before_the_next_starts(self):
        self.assertEqual(fewest_replacements([0, -1, 0, -2, 7, -2]), 2)
        self.assertEqual(replacement_steps([0, -1, 0, -2, 7, -2]), [(-1, 0), (7, -2)])

    def test_tied_counts_and_extreme_values(self):
        big = 10**9
        self.assertEqual(
            fewest_replacements_and_changes([big, -big, big, -big]), (1, 2))

    def test_every_rotation_of_a_ring_agrees(self):
        row = [0, -1, 0, 4, 4, 5, 6, 5, 0]
        for cut in range(len(row)):
            self.assertEqual(fewest_replacements_on_ring(row[cut:] + row[:cut]), 2)


class StepTests(unittest.TestCase):
    def test_exact_steps_and_tie_rule(self):
        self.assertEqual(replacement_steps([1, 2, 1]), [(2, 1)])
        self.assertEqual(replacement_steps([1, 2, 1, 3, 2, 3]), [(2, 1), (3, 1)])
        self.assertEqual(
            replacement_steps([4, 1, 4, 2, 2, 6, 2, 6]), [(1, 4), (6, 2)]
        )
        self.assertEqual(replacement_steps([5, 8, 8, 8, 5]), [(8, 5)])
        self.assertEqual(replacement_steps([1, 1, 2]), [])
        self.assertEqual(replacement_steps([]), [])

    def test_random_steps_finish_the_row(self):
        rng = random.Random(34)
        for _ in range(500):
            row = random_row(rng, max_length=14, pool=(-3, -1, 0, 2, 4, 9))
            steps = replacement_steps(row)
            state = tuple(row)
            for x, y in steps:
                state = apply_step(state, x, y)
            with self.subTest(row=row):
                self.assertTrue(is_finished(state))
                self.assertEqual(len(steps), fewest_replacements(row))


class ChangeTests(unittest.TestCase):
    def test_known_pairs(self):
        self.assertEqual(fewest_replacements_and_changes([5, 8, 8, 8, 5]), (1, 2))
        self.assertEqual(fewest_replacements_and_changes([1, 2, 1, 3, 2, 3]), (2, 4))
        self.assertEqual(fewest_replacements_and_changes([1, 1, 2]), (0, 0))
        self.assertEqual(fewest_replacements_and_changes([]), (0, 0))

    def test_random_against_brute(self):
        rng = random.Random(35)
        for _ in range(400):
            row = random_row(rng)
            with self.subTest(row=row):
                self.assertEqual(fewest_replacements_and_changes(row), brute(row))


class RingTests(unittest.TestCase):
    def test_known_rings(self):
        self.assertEqual(fewest_replacements([1, 2, 3, 1]), 2)
        self.assertEqual(fewest_replacements_on_ring([1, 2, 3, 1]), 0)
        self.assertEqual(fewest_replacements_on_ring([1, 2, 1, 3]), 1)
        self.assertEqual(fewest_replacements_on_ring([1, 2, 1, 2]), 1)
        self.assertEqual(fewest_replacements_on_ring([2, 3, 3, 2, 4, 5, 4]), 2)

    def test_small_rings(self):
        for row in ([], [0], [4, 4, 4], [1, 2], [1, 2, 1]):
            with self.subTest(row=row):
                self.assertEqual(fewest_replacements_on_ring(row), 0)

    def test_random_against_brute(self):
        rng = random.Random(36)
        for _ in range(400):
            row = random_row(rng)
            with self.subTest(row=row):
                self.assertEqual(
                    fewest_replacements_on_ring(row), brute(row, ring=True)[0]
                )


class RunningTests(unittest.TestCase):
    def test_known_prefixes(self):
        self.assertEqual(
            running_fewest_replacements([1, 2, 1, 3, 2, 3]), [0, 0, 1, 1, 2, 2]
        )
        self.assertEqual(running_fewest_replacements([]), [])

    def test_random_prefixes_against_brute(self):
        rng = random.Random(37)
        for _ in range(100):
            row = random_row(rng)
            expected = [brute(row[: i + 1])[0] for i in range(len(row))]
            with self.subTest(row=row):
                self.assertEqual(running_fewest_replacements(row), expected)

    def test_longer_prefixes_match_the_base_function(self):
        rng = random.Random(38)
        for _ in range(60):
            row = [rng.randint(-15, 15) for _ in range(40)]
            expected = [fewest_replacements(row[: i + 1]) for i in range(len(row))]
            self.assertEqual(running_fewest_replacements(row), expected)


if __name__ == "__main__":
    unittest.main()
