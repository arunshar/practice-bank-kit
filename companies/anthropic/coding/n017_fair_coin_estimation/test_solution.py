"""Tests for n017. Run with: practicebank test n017 --target solution"""

import math
import random
import threading
import unittest
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from fractions import Fraction

from solution import (
    estimate_expectation,
    estimate_expectation_parallel,
    estimate_pi,
    estimate_with_error,
    fair_flip,
    heads_in_random_flips,
    uniform_1_to_n,
)


class OutOfFlips(Exception):
    """The script ended before the routine returned."""


class Script:
    """A coin that plays back a fixed list of sides."""

    def __init__(self, sides):
        self.sides = list(sides)
        self.used = 0

    def __call__(self):
        if self.used == len(self.sides):
            raise OutOfFlips
        self.used += 1
        return self.sides[self.used - 1]


class SeededCoin:
    """A biased coin with its own generator."""

    def __init__(self, p_heads, seed):
        self.p_heads = p_heads
        self.rng = random.Random(seed)

    def __call__(self):
        return 1 if self.rng.random() < self.p_heads else 0


def identity(x):
    return x


def square(x):
    return x * x


def coin_for_worker(index):
    return SeededCoin(0.3, 1000 + index)


def outcome_masses(routine, p_heads, max_flips):
    """Brute force: try every flip sequence of up to max_flips flips.

    Return the exact probability of each result that is reached in time,
    and the probability that the routine is still running.
    """
    masses = {}
    running = Fraction(0)
    stack = [((), Fraction(1))]
    while stack:
        sides, mass = stack.pop()
        try:
            result = routine(Script(sides))
        except OutOfFlips:
            if len(sides) == max_flips:
                running += mass
            else:
                stack.append((sides + (1,), mass * p_heads))
                stack.append((sides + (0,), mass * (1 - p_heads)))
        else:
            masses[result] = masses.get(result, 0) + mass
    return masses, running


def exact_expectation(n, formula):
    """Brute force: sum over every K and every count of heads."""
    total = Fraction(0)
    for flips in range(1, n + 1):
        for heads in range(flips + 1):
            weight = Fraction(math.comb(flips, heads), n * 2**flips)
            total += weight * formula(heads)
    return total


# The three routines printed in question.md.


def routine_a(n, coin):
    width = n.bit_length()
    value = 0
    for _ in range(width):
        value = value * 2 + fair_flip(coin)
    return value % n + 1


def routine_b(n, coin):
    value = 1
    for _ in range(n - 1):
        value += fair_flip(coin)
    return value


def routine_c(n, coin):
    width = n.bit_length()
    while True:
        value = 0
        for _ in range(width):
            value = value * 2 + fair_flip(coin)
        if value <= n:
            return value + 1


class FairFlipTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(fair_flip(Script([1, 0])), 1)
        self.assertEqual(fair_flip(Script([0, 1])), 0)

    def test_equal_pairs_are_dropped_whole(self):
        for sides, expected in [
            ([1, 1, 0, 1], 0),
            ([0, 0, 1, 0], 1),
            ([1, 1, 0, 0, 1, 1, 0, 1], 0),
        ]:
            coin = Script(sides)
            self.assertEqual(fair_flip(coin), expected)
            self.assertEqual(coin.used, len(sides))

    def test_exactly_fair_for_several_biases(self):
        for p in (Fraction(1, 10), Fraction(1, 2), Fraction(4, 5)):
            masses, running = outcome_masses(fair_flip, p, 10)
            self.assertEqual(masses[0], masses[1])
            self.assertEqual(masses[0] + masses[1] + running, 1)

    def test_bad_coin_value(self):
        for bad in (2, -1, None, "H"):
            with self.assertRaises(ValueError):
                fair_flip(lambda: bad)


class UniformTests(unittest.TestCase):
    def assert_uniform(self, n, p_heads, max_flips):
        masses, running = outcome_masses(
            lambda coin: uniform_1_to_n(n, coin), p_heads, max_flips
        )
        self.assertEqual(set(masses), set(range(1, n + 1)))
        for mass in masses.values():
            # Any exact method meets both bounds at every cutoff.
            self.assertLessEqual(mass, Fraction(1, n))
            self.assertGreaterEqual(mass + running, Fraction(1, n))

    def test_exact_bounds_by_enumeration(self):
        for n in range(2, 7):
            for p in (Fraction(1, 2), Fraction(1, 3)):
                with self.subTest(n=n, p=p):
                    self.assert_uniform(n, p, 12)

    def test_counts_for_seeded_coin(self):
        draws = 14_000
        for n in (3, 7, 8, 10):
            coin = SeededCoin(0.4, n)
            counts = [0] * (n + 2)
            for _ in range(draws):
                value = uniform_1_to_n(n, coin)
                self.assertTrue(1 <= value <= n)
                counts[value] += 1
            expected = draws / n
            spread = math.sqrt(draws * (1 / n) * (1 - 1 / n))
            for value in range(1, n + 1):
                self.assertLess(abs(counts[value] - expected), 5 * spread)

    def test_one_needs_no_coin(self):
        self.assertEqual(uniform_1_to_n(1, Script([])), 1)

    def test_mean_cost(self):
        for n in (2, 5, 6, 8, 9, 100):
            coin = SeededCoin(0.5, 5)
            calls = [0]

            def counted():
                calls[0] += 1
                return coin()

            for _ in range(2000):
                uniform_1_to_n(n, counted)
            self.assertLess(calls[0] / 2000, 8 * math.ceil(math.log2(n)))

    def test_bad_n(self):
        for bad in (0, -1, 2.0, True, None, "3"):
            with self.assertRaises(ValueError):
                uniform_1_to_n(bad, SeededCoin(0.5, 1))


class SuppliedRoutineTests(unittest.TestCase):
    """These confirm the claims in solution.md about the printed routines."""

    @staticmethod
    def fair_bit_distribution(routine, n, bits):
        """Exact distribution when the routine uses exactly `bits` fair bits."""
        counts = {}
        for code in range(2**bits):
            sides = []
            for i in range(bits):
                sides += [1, 0] if code >> i & 1 else [0, 1]
            result = routine(n, Script(sides))
            counts[result] = counts.get(result, 0) + 1
        return {k: Fraction(v, 2**bits) for k, v in counts.items()}

    def test_routine_a(self):
        self.assertEqual(
            self.fair_bit_distribution(routine_a, 3, 2),
            {1: Fraction(1, 2), 2: Fraction(1, 4), 3: Fraction(1, 4)},
        )
        self.assertEqual(
            set(self.fair_bit_distribution(routine_a, 4, 3).values()), {Fraction(1, 4)}
        )

    def test_routine_b(self):
        self.assertEqual(
            self.fair_bit_distribution(routine_b, 3, 2),
            {1: Fraction(1, 4), 2: Fraction(1, 2), 3: Fraction(1, 4)},
        )

    def test_routine_c(self):
        self.assertEqual(routine_c(6, Script([1, 0, 1, 0, 0, 1])), 7)


class EstimateTests(unittest.TestCase):
    def test_one_trial_by_hand(self):
        self.assertEqual(heads_in_random_flips(1, Script([1, 0])), 1)
        self.assertEqual(heads_in_random_flips(1, Script([0, 1])), 0)

    def test_trial_distribution(self):
        # For n = 2: P(0) = 3/8, P(1) = 1/2, P(2) = 1/8.
        masses, running = outcome_masses(
            lambda coin: heads_in_random_flips(2, coin), Fraction(1, 2), 12
        )
        exact = {0: Fraction(3, 8), 1: Fraction(1, 2), 2: Fraction(1, 8)}
        self.assertEqual(set(masses), set(exact))
        for value, share in exact.items():
            self.assertLessEqual(masses[value], share)
            self.assertGreaterEqual(masses[value] + running, share)

    def test_average_by_hand(self):
        sides = [1, 0, 0, 1, 1, 0, 1, 0]
        coin = Script(sides)
        self.assertEqual(estimate_expectation(1, identity, 4, coin), 0.75)
        self.assertEqual(coin.used, 8)
        self.assertEqual(
            estimate_expectation(1, lambda x: 10 * x + 1, 4, Script(sides)), 8.5
        )

    def test_exact_values_in_question(self):
        self.assertEqual(exact_expectation(6, identity), Fraction(7, 4))
        self.assertEqual(exact_expectation(6, square), Fraction(14, 3))

    def test_random_cases_against_brute_force(self):
        rng = random.Random(17)
        for case in range(12):
            n = rng.randint(1, 9)
            p = rng.uniform(0.2, 0.8)
            formula = rng.choice([identity, square, lambda x: 2.0**-x])
            trials = 4000
            exact = exact_expectation(n, lambda x: Fraction(formula(x)))
            second = exact_expectation(n, lambda x: Fraction(formula(x)) ** 2)
            spread = math.sqrt(float(second - exact**2) / trials)
            got = estimate_expectation(n, formula, trials, SeededCoin(p, case))
            self.assertLess(abs(got - float(exact)), 5 * spread + 1e-12)

    def test_bad_arguments(self):
        coin = SeededCoin(0.5, 1)
        for bad in (0, -2, 1.5, True):
            with self.assertRaises(ValueError):
                estimate_expectation(3, identity, bad, coin)
            with self.assertRaises(ValueError):
                estimate_expectation(bad, identity, 3, coin)
            with self.assertRaises(ValueError):
                heads_in_random_flips(bad, coin)


class ParallelTests(unittest.TestCase):
    @staticmethod
    def reference(n, formula, trials, workers):
        """Deal the trials out one at a time and run the shares in turn."""
        shares = [0] * workers
        for i in range(trials):
            shares[i % workers] += 1
        total = Fraction(0)
        for i, share in enumerate(shares):
            coin = coin_for_worker(i)
            for _ in range(share):
                total += formula(heads_in_random_flips(n, coin))
        return float(total / trials)

    def test_matches_reference_for_every_split(self):
        for trials in (1, 2, 5, 7, 12):
            for workers in (1, 2, 3, 4, 8):
                with self.subTest(trials=trials, workers=workers):
                    self.assertAlmostEqual(
                        estimate_expectation_parallel(
                            6, square, trials, coin_for_worker, workers
                        ),
                        self.reference(6, square, trials, workers),
                        places=12,
                    )

    def test_one_worker_equals_serial(self):
        self.assertEqual(
            estimate_expectation_parallel(5, square, 300, coin_for_worker, 1),
            estimate_expectation(5, square, 300, coin_for_worker(0)),
        )

    def test_repeatable_and_close(self):
        runs = {
            estimate_expectation_parallel(6, identity, 8000, coin_for_worker, 4)
            for _ in range(3)
        }
        self.assertEqual(len(runs), 1)
        # The variance of X is 14/3 - (7/4)**2.
        spread = math.sqrt((14 / 3 - 49 / 16) / 8000)
        self.assertLess(abs(runs.pop() - 1.75), 5 * spread)

    def test_each_working_worker_gets_one_coin(self):
        lock = threading.Lock()
        built = []

        def make_coin(index):
            with lock:
                built.append(index)
            return SeededCoin(0.5, index)

        estimate_expectation_parallel(3, identity, 10, make_coin, 4)
        self.assertEqual(sorted(built), [0, 1, 2, 3])
        built.clear()
        estimate_expectation_parallel(3, identity, 2, make_coin, 5)
        self.assertEqual(sorted(built), [0, 1])

    def test_workers_overlap(self):
        # Each worker waits for the other, so a serial loop would time out.
        barrier = threading.Barrier(2, timeout=5)

        def make_coin(index):
            barrier.wait()
            return SeededCoin(0.5, index)

        estimate_expectation_parallel(2, identity, 2, make_coin, 2)

    def test_worker_error_reaches_caller(self):
        def make_coin(index):
            return SeededCoin(0.5, index) if index != 1 else (lambda: 7)

        with self.assertRaises(ValueError):
            estimate_expectation_parallel(3, identity, 9, make_coin, 3)

    def test_custom_pool(self):
        sizes = []

        def make_executor(count):
            sizes.append(count)
            return ThreadPoolExecutor(count)

        estimate_expectation_parallel(
            3, identity, 9, coin_for_worker, 3, make_executor
        )
        self.assertEqual(sizes, [3])

    def test_processes_give_the_same_answer(self):
        try:
            ProcessPoolExecutor(1).shutdown()
        except (OSError, NotImplementedError) as reason:
            self.skipTest(f"this machine does not allow process pools: {reason}")
        self.assertEqual(
            estimate_expectation_parallel(
                6, square, 101, coin_for_worker, 2, ProcessPoolExecutor
            ),
            estimate_expectation_parallel(6, square, 101, coin_for_worker, 2),
        )

    def test_bad_arguments(self):
        for bad in (0, -1, 2.0, True):
            with self.assertRaises(ValueError):
                estimate_expectation_parallel(bad, identity, 4, coin_for_worker, 2)
            with self.assertRaises(ValueError):
                estimate_expectation_parallel(3, identity, bad, coin_for_worker, 2)
            with self.assertRaises(ValueError):
                estimate_expectation_parallel(3, identity, 4, coin_for_worker, bad)


class ErrorBarTests(unittest.TestCase):
    def test_by_hand(self):
        # The values are 1, 0, 1, 1, so s**2 = 0.25 and the error is 0.25.
        mean, error = estimate_with_error(
            1, identity, 4, Script([1, 0, 0, 1, 1, 0, 1, 0])
        )
        self.assertAlmostEqual(mean, 0.75)
        self.assertAlmostEqual(error, 0.25)

    def test_constant_formula(self):
        self.assertEqual(
            estimate_with_error(4, lambda x: 3, 50, SeededCoin(0.5, 1)), (3.0, 0.0)
        )

    def test_coverage(self):
        hits = 0
        for seed in range(200):
            mean, error = estimate_with_error(3, identity, 200, SeededCoin(0.5, seed))
            hits += abs(mean - 1.0) <= 1.96 * error
        self.assertTrue(178 <= hits <= 199, hits)

    def test_needs_two_trials(self):
        for bad in (1, 0, -3, True, 2.0):
            with self.assertRaises(ValueError):
                estimate_with_error(3, identity, bad, SeededCoin(0.5, 1))


class PiTests(unittest.TestCase):
    def test_one_cell(self):
        self.assertEqual(estimate_pi(5, 1, Script([])), 4.0)

    def test_two_by_two(self):
        # Three of the four centers are inside, so the target is 3.
        got = estimate_pi(8000, 2, SeededCoin(0.6, 3))
        self.assertLess(abs(got - 3.0), 5 * 4 * math.sqrt(0.75 * 0.25 / 8000))

    def test_close_to_pi(self):
        got = estimate_pi(8000, 256, SeededCoin(0.5, 9))
        self.assertLess(abs(got - math.pi), 0.1)

    def test_bad_arguments(self):
        for bad in (0, -1, 1.0, True):
            with self.assertRaises(ValueError):
                estimate_pi(bad, 4, SeededCoin(0.5, 1))
            with self.assertRaises(ValueError):
                estimate_pi(4, bad, SeededCoin(0.5, 1))



class AdversarialTests(unittest.TestCase):
    def test_rejected_draw_leaves_nothing_behind(self):
        # n = 5 uses 3 fair flips. The first draw is 7 and the second draw is 0.
        coin = Script([1, 0] * 3 + [0, 1] * 3)
        self.assertEqual(uniform_1_to_n(5, coin), 1)
        self.assertEqual(coin.used, 12)

    def test_both_ends_just_around_a_power_of_two(self):
        def draw(n, value, width):
            bits = [value >> i & 1 for i in reversed(range(width))]
            return uniform_1_to_n(n, Script([s for b in bits for s in ((1, 0) if b else (0, 1))]))

        for n, width in ((2, 1), (4, 2), (5, 3), (8, 3), (9, 4)):
            self.assertEqual(draw(n, 0, width), 1)
            self.assertEqual(draw(n, n - 1, width), n)
        with self.assertRaises(OutOfFlips):  # the value n is one too large
            draw(5, 5, 3)

    def test_very_large_n(self):
        n = 10**40
        self.assertTrue(1 <= uniform_1_to_n(n, SeededCoin(0.5, 2)) <= n)

    def test_negative_formula_and_uneven_shares(self):
        # Shares are 3 and 2, so an average of the two averages would differ.
        coins = {0: [1, 0] * 6, 1: [0, 1] * 4}
        got = estimate_expectation_parallel(1, lambda x: -x, 5, lambda i: Script(coins[i]), 2)
        self.assertEqual(got, -0.6)


if __name__ == "__main__":
    unittest.main()
