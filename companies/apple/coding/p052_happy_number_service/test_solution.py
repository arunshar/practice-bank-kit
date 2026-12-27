import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from solution import (
    HappyNumberService,
    digit_square_sum,
    is_happy,
    is_happy_decimal,
    is_happy_fixed_memory,
    steps_to_fall_below,
)

HAPPY_TO_100 = [1, 7, 10, 13, 19, 23, 28, 31, 32, 44,
                49, 68, 70, 79, 82, 86, 91, 94, 97, 100]
BAD_INTEGERS = [0, -1, -19, True, False, 1.0, 19.0, "19", None]
# Values on each side of the places where the size of a value matters.
EDGES = [1, 2, 4, 7, 9, 10, 99, 100, 243, 244, 999, 1000, 1001, 1003, 1457,
         1458, 1539, 9999, 10**12 - 1, 10**12, 10**13 - 1, 10**17,
         10**18 - 1, 10**18, 2**63 - 1]


def brute_step(n):
    return sum(int(character) ** 2 for character in str(n))


def brute_happy(n):
    """Take 400 steps blindly. That is more than any path without a repeat."""
    for _ in range(400):
        n = brute_step(n)
    return n == 1


def brute_steps_below(n, bound):
    steps = 0
    while n >= bound:
        n = brute_step(n)
        steps += 1
    return steps


class DigitSquareSumTest(unittest.TestCase):
    def test_source_chain(self):
        chain = [19, 82, 68, 100, 1, 1]
        for current, following in zip(chain, chain[1:]):
            self.assertEqual(digit_square_sum(current), following)

    def test_largest_sums(self):
        self.assertEqual(digit_square_sum(999), 243)
        self.assertEqual(digit_square_sum(10**18 - 1), 1458)
        self.assertEqual(digit_square_sum(10**19 - 1), 1539)

    def test_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                digit_square_sum(bad)


class SingleCheckTest(unittest.TestCase):
    def setUp(self):
        self.checks = [is_happy, is_happy_fixed_memory, HappyNumberService().answer]

    def test_source_examples(self):
        for check in self.checks:
            self.assertIs(check(19), True)
            self.assertIs(check(2), False)

    def test_first_hundred(self):
        for check in self.checks:
            self.assertEqual([n for n in range(1, 101) if check(n)], HAPPY_TO_100)

    def test_every_value_to_2000(self):
        expected = [brute_happy(n) for n in range(1, 2001)]
        for check in self.checks:
            self.assertEqual([check(n) for n in range(1, 2001)], expected)

    def test_edges(self):
        for n in EDGES:
            expected = brute_happy(n)
            for check in self.checks:
                with self.subTest(n=n):
                    self.assertIs(check(n), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(1500):
            n = rng.randrange(1, 10 ** rng.randint(1, 30))
            expected = brute_happy(n)
            for check in self.checks:
                self.assertIs(check(n), expected, n)

    def test_bad_input(self):
        for check in self.checks:
            for bad in BAD_INTEGERS:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    check(bad)


class DecimalTextTest(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_happy_decimal("19"), True)
        self.assertIs(is_happy_decimal("2"), False)
        self.assertIs(is_happy_decimal("0019"), True)
        self.assertIs(is_happy_decimal("1"), True)

    def test_very_long_text(self):
        # A 1 and many zeros sum to 1. A thousand 1s sum to 1000, then to 1.
        self.assertIs(is_happy_decimal("1" + "0" * 1_000_000), True)
        self.assertIs(is_happy_decimal("1" * 1000), True)
        self.assertIs(is_happy_decimal("1" * 20_000), False)

    def test_random_against_brute_force(self):
        rng = random.Random(520)
        for _ in range(500):
            n = rng.randrange(1, 10 ** rng.randint(1, 60))
            text = "0" * rng.randint(0, 3) + str(n)
            self.assertIs(is_happy_decimal(text), brute_happy(n), text)

    def test_bad_text(self):
        bad_texts = ["", "0", "000", "-19", "+19", " 19", "19\n", "1_9", "1.9",
                     "x", "\u0661\u0669", "\u00b2", 19, None, b"19"]
        for bad in bad_texts:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                is_happy_decimal(bad)


class StepsTest(unittest.TestCase):
    def test_two_steps_are_enough_for_64_bits(self):
        # One step maps a 64-bit value to at most 1539, so these starts cover all.
        self.assertLessEqual(
            max(steps_to_fall_below(n, 1000) for n in range(1, 1540)), 1)
        # Thirteen nines is the first all-nines value that needs a second step.
        self.assertEqual(steps_to_fall_below(10**13 - 1, 1000), 2)

    def test_sum_that_lands_exactly_on_the_bound(self):
        # 1000 ones sum to 1000, which is not below 1000, so one more step is due.
        n = (10**1000 - 1) // 9
        self.assertEqual(steps_to_fall_below(n, 1000), 2)
        self.assertEqual(steps_to_fall_below(n, 1001), 1)
        self.assertIs(HappyNumberService().answer(n), True)

    def test_bound_is_strict(self):
        self.assertEqual(steps_to_fall_below(999, 1000), 0)
        self.assertEqual(steps_to_fall_below(1000, 1000), 1)

    def test_examples(self):
        self.assertEqual(steps_to_fall_below(10**12 - 1, 1000), 1)
        self.assertEqual(steps_to_fall_below(10**18 - 1, 1000), 2)
        self.assertEqual(steps_to_fall_below(5, 5), 8)

    def test_smallest_bound_ends_for_every_start(self):
        for n in range(1, 1001):
            self.assertEqual(steps_to_fall_below(n, 5), brute_steps_below(n, 5))

    def test_random_against_brute_force(self):
        rng = random.Random(5200)
        for _ in range(1000):
            n = rng.randrange(1, 10 ** rng.randint(1, 25))
            bound = rng.randint(5, 2000)
            self.assertEqual(steps_to_fall_below(n, bound), brute_steps_below(n, bound))

    def test_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                steps_to_fall_below(bad, 1000)
            with self.subTest(bound=bad), self.assertRaises(ValueError):
                steps_to_fall_below(19, bad)
        with self.assertRaises(ValueError):
            steps_to_fall_below(1, 4)


class ServiceTest(unittest.TestCase):
    def test_batch_keeps_order_and_duplicates(self):
        service = HappyNumberService()
        self.assertEqual(service.answer_many([19, 2, 19, 1000, 999]),
                         [True, False, True, True, False])
        self.assertEqual(service.answer_many([]), [])
        self.assertEqual(service.answer_many(n for n in (7, 4)), [True, False])

    def test_batch_refuses_any_bad_number(self):
        service = HappyNumberService()
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                service.answer_many([19, bad, 2])

    def test_many_threads_share_one_service(self):
        rng = random.Random(7)
        batches = [[rng.randrange(1, 10**18) for _ in range(100)] for _ in range(16)]
        expected = [[brute_happy(n) for n in batch] for batch in batches]
        service = HappyNumberService()
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(list(pool.map(service.answer_many, batches)), expected)


if __name__ == "__main__":
    unittest.main()
