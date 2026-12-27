"""Tests for a028. Run with: practicebank test a028 --target solution"""
import random
import unittest
from collections import Counter
from itertools import combinations_with_replacement, permutations

from solution import (
    arrange_digit_string,
    arrange_weights,
    arrange_weights_baseline,
    arrange_with_limit,
    can_arrange,
)


def brute_exists(weights, limit=9):
    """Try every order."""
    return any(
        all(a + b <= limit for a, b in zip(order, order[1:]))
        for order in permutations(weights)
    )


FEASIBLE = [
    [9, 0, 8, 1, 7],            # source example
    [7, 8, 9, 1, 0],
    [5, 5, 4],
    [5, 4],
    [9],
    [],
    [0, 0, 0, 0],
    [4, 4, 4, 4],
    [9, 9, 9, 0, 0],
    [9, 9, 0, 0, 5],
    [0, 0, 0, 0, 9, 1, 8],
    [5, 5, 5, 4, 4],
]
INFEASIBLE = [
    [5, 5],
    [9, 1],
    [6, 4],
    [9, 9, 0, 1],               # a yes/no check that ignores the leftover 1 fails here
    [9, 9, 9, 0],
    [9, 9, 9, 9],
    [8, 8, 1, 2],
    [7, 7, 2, 3],
    [6, 6, 3, 4],
    [9, 9, 0, 5],
]


class ArrangeCase(unittest.TestCase):
    def check_order(self, weights, order, limit=9):
        self.assertIsNotNone(order, f"no order returned for {weights}")
        self.assertEqual(Counter(order), Counter(weights))
        for a, b in zip(order, order[1:]):
            self.assertLessEqual(a + b, limit)


class TestArrange(ArrangeCase):
    def test_feasible(self):
        for solve in (arrange_weights, arrange_weights_baseline):
            for weights in FEASIBLE:
                with self.subTest(solve=solve.__name__, weights=weights):
                    order = solve(weights)
                    self.assertIsInstance(order, list)
                    self.check_order(weights, order)

    def test_infeasible(self):
        for solve in (arrange_weights, arrange_weights_baseline):
            for weights in INFEASIBLE:
                with self.subTest(solve=solve.__name__, weights=weights):
                    self.assertIsNone(solve(weights))

    def test_every_pair_of_digits(self):
        for a in range(10):
            for b in range(10):
                fits = a + b <= 9
                self.assertEqual(arrange_weights([a, b]) is not None, fits)
                self.assertEqual(can_arrange([a, b]), fits)

    def test_input_is_not_changed(self):
        for solve in (arrange_weights, arrange_weights_baseline, can_arrange):
            weights = [1, 9, 0, 8, 7]
            solve(weights)
            self.assertEqual(weights, [1, 9, 0, 8, 7])

    def test_large_input(self):
        weights = [9] * 50_000 + [0] * 50_000 + [5] * 50_000 + [4] * 49_999
        self.check_order(weights, arrange_weights(weights))
        self.assertTrue(can_arrange(weights))
        # One more 5 leaves two heavy packages without a separator.
        self.assertIsNone(arrange_weights(weights + [5]))
        self.assertFalse(can_arrange(weights + [5]))


class TestCanArrange(unittest.TestCase):
    def test_known_answers(self):
        for weights in FEASIBLE:
            self.assertIs(can_arrange(weights), True, weights)
        for weights in INFEASIBLE:
            self.assertIs(can_arrange(weights), False, weights)

    def test_accepts_an_iterator(self):
        self.assertTrue(can_arrange(iter([9, 0, 8, 1, 7])))
        self.assertFalse(can_arrange(w for w in [9, 9, 0, 1]))


class TestDigitString(ArrangeCase):
    def test_valid_strings(self):
        for digits in ("90817", "17890", "554", "9", "0000"):
            result = arrange_digit_string(digits)
            self.assertIsInstance(result, str)
            self.check_order([int(c) for c in digits], [int(c) for c in result])

    def test_empty_string(self):
        self.assertEqual(arrange_digit_string(""), "")

    def test_no_order(self):
        self.assertIsNone(arrange_digit_string("55"))
        self.assertIsNone(arrange_digit_string("9901"))

    def test_bad_strings(self):
        for bad in ("9 0", "-1", "1a", "\u0663", "\u00b2", "\uff15", 90, None, [9, 0]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                arrange_digit_string(bad)


class TestLimit(ArrangeCase):
    def test_examples(self):
        for weights, limit in [
            ([100, 1, 50, 50], 101),
            ([5, 5], 10),           # a sum equal to the limit is allowed
            ([-3, 7, -8, 2], 0),
            ([1000], 0),
            ([], -5),
        ]:
            self.check_order(weights, arrange_with_limit(weights, limit), limit)

    def test_no_order(self):
        self.assertIsNone(arrange_with_limit([5, 6], 10))
        self.assertIsNone(arrange_with_limit([0, 0], -1))
        self.assertIsNone(arrange_with_limit([100, 100, 1, 2], 101))

    def test_bad_arguments(self):
        for weights, limit in [([1.0], 9), ([True], 9), (["1"], 9), ([1], 9.0), ([1], True)]:
            with self.subTest(weights=weights, limit=limit), self.assertRaises(ValueError):
                arrange_with_limit(weights, limit)


class TestValidation(unittest.TestCase):
    def test_bad_weights(self):
        for solve in (arrange_weights, arrange_weights_baseline, can_arrange):
            for bad in (-1, -10, 10, 1.0, True, "1", None):
                with self.subTest(solve=solve.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        solve([0, bad])


class TestAgainstBruteForce(ArrangeCase):
    def compare(self, weights):
        expected = brute_exists(weights)
        self.assertEqual(can_arrange(weights), expected, weights)
        for solve in (arrange_weights, arrange_weights_baseline):
            order = solve(weights)
            if expected:
                self.check_order(weights, order)
            else:
                self.assertIsNone(order, weights)

    def test_all_small_inputs(self):
        for size in range(6):
            for weights in combinations_with_replacement(range(10), size):
                self.compare(list(weights))

    def test_random_digits(self):
        rng = random.Random(28)
        for _ in range(400):
            size = rng.randint(6, 7)
            # Mirrored pairs keep many inputs close to the feasible boundary.
            weights = []
            while len(weights) < size:
                w = rng.randint(0, 9)
                weights += [w, max(0, min(9, 9 - w + rng.choice((-1, 0, 0, 1))))]
            weights = weights[:size]
            rng.shuffle(weights)
            self.compare(weights)

    def test_random_limits(self):
        rng = random.Random(2028)
        for _ in range(1500):
            limit = rng.randint(-6, 14)
            weights = [rng.randint(-6, 14) for _ in range(rng.randint(0, 6))]
            order = arrange_with_limit(weights, limit)
            if brute_exists(weights, limit):
                self.check_order(weights, order, limit)
            else:
                self.assertIsNone(order, (weights, limit))


class TestAdversarial(ArrangeCase):
    def test_methods_agree_on_all_larger_multisets(self):
        # Trying every order is too slow here, but three different methods must agree.
        for weights in combinations_with_replacement(range(10), 8):
            order = arrange_weights(weights)
            self.assertEqual(order is not None, can_arrange(weights), weights)
            self.assertEqual(order is not None, arrange_weights_baseline(weights) is not None)
            if order is not None:
                self.check_order(weights, order)

    def test_exact_number_of_separators(self):
        # k heavy packages need k - 1 light ones, and one more when a middle weight remains.
        for heavy in range(5, 10):
            light = 9 - heavy
            for k in (2, 3, 50):
                exact = [heavy] * k + [light] * (k - 1)
                self.check_order(exact, arrange_weights(exact))
                self.assertIsNone(arrange_weights(exact[:-1]))
                if heavy > 5:
                    self.assertIsNone(arrange_weights(exact + [light + 1]))
                    self.assertFalse(can_arrange(exact + [light + 1]))
                    relaxed = exact + [light + 1, light]
                    self.check_order(relaxed, arrange_weights(relaxed))

    def test_limit_around_zero_and_odd_negative_limits(self):
        self.check_order([-1, -2], arrange_with_limit([-1, -2], -3), -3)
        self.assertIsNone(arrange_with_limit([-1, -1], -3))
        self.check_order([-2, -2], arrange_with_limit([-2, -2], -3), -3)
        self.check_order([0, 0, 0], arrange_with_limit([0, 0, 0], 0), 0)
        self.check_order([10**30, -(10**30)], arrange_with_limit([10**30, -(10**30)], 0), 0)

    def test_limit_version_keeps_its_input(self):
        weights = [3, 9, 1]
        arrange_with_limit(weights, 10)
        self.assertEqual(weights, [3, 9, 1])

    def test_mostly_zeros(self):
        weights = [0] * 199_000 + [9] * 1_000
        self.check_order(weights, arrange_weights(weights))


if __name__ == "__main__":
    unittest.main()
