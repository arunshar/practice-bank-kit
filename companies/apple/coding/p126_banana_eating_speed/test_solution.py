"""Tests for p126. Every brute force plays out the hours and tries speeds from 1 upward."""
import itertools
import random
import unittest

from solution import (
    min_eating_speed,
    min_speed_shared,
    min_speed_with_deadlines,
    min_speed_without_loss,
)


def play_hours(pile, speed):
    """Eat one pile hour by hour and count the hours."""
    hours = 0
    while pile > 0:
        pile -= speed
        hours += 1
    return hours


def total_hours(piles, speed):
    """Count the hours of a long list, where playing hour by hour would be too slow."""
    return sum(pile // speed + (pile % speed > 0) for pile in piles)


def first_speed(piles, works):
    """Try speeds upward. Past the largest pile no pile gets faster."""
    for speed in range(1, max(piles, default=1) + 1):
        if works(speed):
            return speed
    return None


def brute_base(piles, h):
    return first_speed(piles, lambda k: sum(play_hours(pile, k) for pile in piles) <= h)


def brute_without_loss(piles, h):
    speed = 1
    while speed * h < sum(piles):
        speed += 1
    return speed


def brute_shared(piles, h, eaters):
    def works(speed):
        left = list(piles)
        for _ in range(h):
            for _ in range(eaters):
                if left:
                    left[-1] -= speed
                    if left[-1] <= 0:
                        left.pop()
        return not left

    return first_speed(piles, works)


def brute_deadlines(piles):
    def works(speed):
        for sequence in itertools.permutations(piles):
            clock = 0
            for size, deadline in sequence:
                clock += play_hours(size, speed)
                if clock > deadline:
                    break
            else:
                return True
        return False

    return first_speed([size for size, _ in piles], works)


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(min_eating_speed([3, 6, 7, 11], 8), 4)
        self.assertEqual(min_eating_speed([30, 11, 23, 4, 20], 5), 30)
        self.assertEqual(min_eating_speed([30, 11, 23, 4, 20], 6), 23)

    def test_bank_examples(self):
        self.assertEqual(min_eating_speed([10], 4), 3)
        self.assertEqual(min_eating_speed([4, 4], 100), 1)
        self.assertIsNone(min_eating_speed([6, 2, 5], 2))

    def test_single_pile(self):
        self.assertEqual(min_eating_speed([1], 1), 1)
        self.assertEqual(min_eating_speed([9], 1), 9)
        self.assertEqual(min_eating_speed([9], 2), 5)
        self.assertEqual(min_eating_speed([9], 8), 2)
        self.assertEqual(min_eating_speed([9], 9), 1)

    def test_hours_near_the_pile_count(self):
        self.assertEqual(min_eating_speed([2, 11, 7], 3), 11)
        self.assertEqual(min_eating_speed([2, 11, 7], 4), 7)
        self.assertIsNone(min_eating_speed([2, 11, 7], 2))

    def test_hours_near_the_total(self):
        self.assertEqual(min_eating_speed([3, 1, 4], 8), 1)
        self.assertEqual(min_eating_speed([3, 1, 4], 7), 2)

    def test_no_piles(self):
        self.assertEqual(min_eating_speed([], 5), 1)

    def test_largest_source_values(self):
        big = 10**9
        self.assertEqual(min_eating_speed([big] * 10**4, 10**4), big)
        self.assertEqual(min_eating_speed([big] * 10**4, big), 10**4)
        self.assertEqual(min_eating_speed([1] * 10**4, big), 1)
        self.assertEqual(min_eating_speed([big], big), 1)

    def test_values_beyond_floats_stay_exact(self):
        self.assertEqual(min_eating_speed([2**53 + 1], 2**53), 2)
        self.assertEqual(min_eating_speed([10**18 + 1], 10**9), 10**9 + 1)

    def test_input_is_not_changed(self):
        piles = [9, 2, 5]
        min_eating_speed(piles, 4)
        self.assertEqual(piles, [9, 2, 5])

    def test_answer_is_the_first_speed_of_a_long_plateau(self):
        # Many speeds need the same hours, so a search that stops early returns a higher one.
        big = 10**9
        self.assertEqual(min_eating_speed([big - 1, big], 3), big - 1)
        self.assertEqual(min_eating_speed([big - 7], 2), 499_999_997)
        self.assertEqual(min_eating_speed([big, 1, 1], 4), big // 2)

    def test_many_piles(self):
        rng = random.Random(5)
        piles = [rng.randint(1, 10**9) for _ in range(10**4)]
        speed = min_eating_speed(piles, 25_000)
        self.assertLessEqual(total_hours(piles, speed), 25_000)
        self.assertGreater(total_hours(piles, speed - 1), 25_000)

    def test_random_against_brute_force(self):
        rng = random.Random(126)
        for _ in range(3000):
            piles = [rng.randint(1, 20) for _ in range(rng.randint(0, 6))]
            h = rng.randint(1, 30)
            with self.subTest(piles=piles, h=h):
                self.assertEqual(min_eating_speed(piles, h), brute_base(piles, h))


class ValidationTests(unittest.TestCase):
    BAD = (0, -1, 2.0, True, "3", None)

    def test_bad_piles(self):
        for bad in self.BAD:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, min_eating_speed, [4, bad], 9)
                self.assertRaises(ValueError, min_speed_without_loss, [4, bad], 9)
                self.assertRaises(ValueError, min_speed_shared, [4, bad], 9, 2)
                self.assertRaises(ValueError, min_speed_with_deadlines, [(4, 9), (bad, 9)])

    def test_bad_hours_and_eaters(self):
        for bad in self.BAD:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, min_eating_speed, [4], bad)
                self.assertRaises(ValueError, min_eating_speed, [], bad)
                self.assertRaises(ValueError, min_speed_without_loss, [4], bad)
                self.assertRaises(ValueError, min_speed_shared, [4], bad, 2)
                self.assertRaises(ValueError, min_speed_shared, [4], 2, bad)
                self.assertRaises(ValueError, min_speed_with_deadlines, [(4, bad)])


class WithoutLossTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(min_speed_without_loss([1, 1, 10], 4), 3)
        self.assertEqual(min_eating_speed([1, 1, 10], 4), 5)

    def test_edges(self):
        self.assertEqual(min_speed_without_loss([], 4), 1)
        self.assertEqual(min_speed_without_loss([1], 9), 1)
        self.assertEqual(min_speed_without_loss([6, 6], 4), 3)
        self.assertEqual(min_speed_without_loss([6, 7], 4), 4)
        self.assertEqual(min_speed_without_loss([2, 2, 2], 1), 6)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(800):
            piles = [rng.randint(1, 30) for _ in range(rng.randint(0, 6))]
            h = rng.randint(1, 40)
            self.assertEqual(min_speed_without_loss(piles, h), brute_without_loss(piles, h))


class SharedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_speed_shared([10], 2, 2), 3)
        self.assertEqual(min_speed_shared([4, 4, 4], 3, 2), 2)

    def test_edges(self):
        self.assertEqual(min_speed_shared([], 1, 3), 1)
        self.assertEqual(min_speed_shared([7] * 4, 2, 2), 7)
        self.assertIsNone(min_speed_shared([1] * 5, 2, 2))
        self.assertEqual(min_speed_shared([9], 1, 10**9), 1)

    def test_an_eater_cannot_split_one_hour(self):
        # Below speed 5 each pile needs two eater-hours, and three are not enough for both.
        self.assertEqual(min_speed_shared([5, 5], 1, 3), 5)
        self.assertEqual(min_speed_shared([5, 5], 1, 4), 3)
        self.assertEqual(min_speed_shared([5], 1, 3), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(99)
        for _ in range(1500):
            piles = [rng.randint(1, 12) for _ in range(rng.randint(0, 6))]
            h, eaters = rng.randint(1, 8), rng.randint(1, 4)
            with self.subTest(piles=piles, h=h, eaters=eaters):
                self.assertEqual(min_speed_shared(piles, h, eaters),
                                 brute_shared(piles, h, eaters))


class DeadlineTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(min_speed_with_deadlines([(4, 1), (6, 4)]), 4)
        self.assertEqual(min_eating_speed([4, 6], 4), 3)

    def test_edges(self):
        self.assertEqual(min_speed_with_deadlines([]), 1)
        self.assertEqual(min_speed_with_deadlines([(6, 4), (4, 1)]), 4)
        self.assertIsNone(min_speed_with_deadlines([(1, 1), (1, 1)]))
        self.assertEqual(min_speed_with_deadlines([(5, 2), (5, 2)]), 5)
        # A deadline that is met exactly is in time, and one hour less is not.
        self.assertEqual(min_speed_with_deadlines([(3, 3), (2, 5)]), 1)
        self.assertEqual(min_speed_with_deadlines([(3, 3), (2, 4)]), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(800):
            piles = [(rng.randint(1, 9), rng.randint(1, 12)) for _ in range(rng.randint(0, 4))]
            with self.subTest(piles=piles):
                self.assertEqual(min_speed_with_deadlines(piles), brute_deadlines(piles))


if __name__ == "__main__":
    unittest.main()
