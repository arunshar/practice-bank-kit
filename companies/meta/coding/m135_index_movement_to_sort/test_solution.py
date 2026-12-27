import itertools
import random
import unittest

from solution import (
    destinations,
    min_adjacent_swaps,
    min_total_movement,
    min_total_movement_in_range,
    solve_text,
)


def brute_cost(a):
    """Try every one-to-one pairing that keeps values equal."""
    target = sorted(a)
    return min(
        sum(abs(i - j) for i, j in enumerate(perm))
        for perm in itertools.permutations(range(len(a)))
        if all(target[j] == a[i] for i, j in enumerate(perm))
    )


def brute_swaps(a):
    return sum(x > y for x, y in itertools.combinations(a, 2))


class TestMovement(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(min_total_movement([3, 1, 2, 5, 4]), 6)
        self.assertEqual(min_total_movement([2, 2, 1, 1]), 8)
        self.assertEqual(solve_text("5\n3 1 2 5 4\n"), "6")
        self.assertEqual(solve_text("4\n2 2 1 1\n"), "8")

    def test_edges(self):
        self.assertEqual(min_total_movement([]), 0)
        self.assertEqual(min_total_movement([7]), 0)
        self.assertEqual(min_total_movement([1, 2, 2, 3]), 0)
        self.assertEqual(min_total_movement([5, 5, 5]), 0)
        self.assertEqual(min_total_movement([4, 3, 2, 1]), 8)
        self.assertEqual(min_total_movement([10**9, -(10**9)]), 2)

    def test_input_unchanged(self):
        a = [3, 1, 2]
        min_total_movement(a)
        destinations(a)
        min_adjacent_swaps(a)
        min_total_movement_in_range(a, 1, 3)
        self.assertEqual(a, [3, 1, 2])

    def test_large_reversed_exceeds_32_bits(self):
        n = 10**5
        a = list(range(n, 0, -1))
        self.assertEqual(min_total_movement(a), n * n // 2)
        self.assertEqual(min_adjacent_swaps(a), n * (n - 1) // 2)
        self.assertGreater(n * n // 2, 2**31 - 1)

    def test_random_against_brute_force(self):
        rng = random.Random(135)
        for _ in range(600):
            a = [rng.randint(-3, 3) for _ in range(rng.randint(0, 7))]
            expected = brute_cost(a)
            self.assertEqual(min_total_movement(a), expected, a)
            self.assertEqual(min_total_movement_in_range(a, -3, 3), expected, a)


class TestDestinations(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(destinations([3, 1, 2, 5, 4]), [2, 0, 1, 4, 3])
        self.assertEqual(destinations([2, 2, 1, 1]), [2, 3, 0, 1])
        self.assertEqual(destinations([]), [])

    def test_random_properties(self):
        rng = random.Random(7)
        for _ in range(300):
            a = [rng.randint(0, 4) for _ in range(rng.randint(1, 30))]
            dest = destinations(a)
            self.assertEqual(sorted(dest), list(range(len(a))))
            moved = [None] * len(a)
            for i, j in enumerate(dest):
                moved[j] = a[i]
            self.assertEqual(moved, sorted(a))
            for i, j in itertools.combinations(range(len(a)), 2):
                if a[i] == a[j]:
                    self.assertLess(dest[i], dest[j])


class TestAdversarial(unittest.TestCase):
    def test_tie_rule_picks_the_smallest_result_list(self):
        rng = random.Random(1351)
        for _ in range(400):
            a = [rng.randint(-2, 1) for _ in range(rng.randint(0, 6))]
            target = sorted(a)
            legal = [list(p) for p in itertools.permutations(range(len(a)))
                     if all(target[j] == a[i] for i, j in enumerate(p))]
            best = brute_cost(a)
            cheapest = [p for p in legal
                        if sum(abs(i - j) for i, j in enumerate(p)) == best]
            self.assertEqual(destinations(a), min(cheapest), a)

    def test_many_ties_at_the_value_limits(self):
        low, high = -(10**9), 10**9
        a = [high] * 50000 + [low] * 50000
        self.assertEqual(min_total_movement(a), 100000 * 50000)


class TestSwaps(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_adjacent_swaps([]), 0)
        self.assertEqual(min_adjacent_swaps([1, 1, 1]), 0)
        self.assertEqual(min_adjacent_swaps([2, 2, 1, 1]), 4)
        self.assertEqual(min_adjacent_swaps([3, 1, 2, 5, 4]), 3)

    def test_random_against_brute_force_and_bounds(self):
        rng = random.Random(11)
        for _ in range(500):
            a = [rng.randint(-5, 5) for _ in range(rng.randint(0, 40))]
            swaps = min_adjacent_swaps(a)
            self.assertEqual(swaps, brute_swaps(a), a)
            cost = min_total_movement(a)
            self.assertTrue(swaps <= cost <= 2 * swaps, a)


class TestRange(unittest.TestCase):
    def test_bounds_are_inclusive(self):
        self.assertEqual(min_total_movement_in_range([4, 2], 2, 4), 2)
        self.assertEqual(min_total_movement_in_range([5], 5, 5), 0)
        self.assertEqual(min_total_movement_in_range([], 0, 0), 0)

    def test_rejects_bad_range(self):
        for a, low, high in (([1], 2, 3), ([4], 2, 3), ([], 1, 0)):
            with self.assertRaises(ValueError):
                min_total_movement_in_range(a, low, high)


class TestText(unittest.TestCase):
    def test_limits_accepted(self):
        self.assertEqual(solve_text("1 -1000000000"), "0")
        self.assertEqual(solve_text("2\n1000000000 -1000000000"), "2")
        self.assertEqual(solve_text("100000\n" + "1 " * 100000), "0")

    def test_rejects(self):
        bad = [
            "",
            "0\n",
            "-1\n",
            "2\n1",
            "1\n1 2",
            "1\n+1",
            "1\n-",
            "1\n1.5",
            "1\n\u0663",  # an Arabic-Indic digit
            "1\n1_0",
            "1\n1000000001",
            "1\n-1000000001",
            "100001\n" + "1 " * 100001,
        ]
        for text in bad:
            with self.subTest(text=text[:20]):
                with self.assertRaises(ValueError):
                    solve_text(text)


if __name__ == "__main__":
    unittest.main()
