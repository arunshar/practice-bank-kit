"""Tests for g147. Run: practicebank test g147 --target solution"""

import random
import unittest

from solution import FastInsertFinder, FixedRankFinder, LargestFinder, SmallRangeFinder


def any_rank_finders():
    """One new collection of each kind that answers every rank."""
    return [LargestFinder(), FastInsertFinder(), SmallRangeFinder(-50, 50)]


class AnyRankTests(unittest.TestCase):
    def check_all_ranks(self, finder, values):
        expected = sorted(values, reverse=True)
        found = [finder.findLargest(k) for k in range(len(values))]
        self.assertEqual(found, expected, type(finder).__name__)
        for bad in (-1, len(values), len(values) + 5):
            with self.assertRaises(IndexError):
                finder.findLargest(bad)

    def test_source_example(self):
        for finder in any_rank_finders():
            for num in (3, 3, 2):
                finder.insert(num)
            self.assertEqual(finder.findLargest(0), 3)
            self.assertEqual(finder.findLargest(1), 3)
            self.assertEqual(finder.findLargest(2), 2)
            self.check_all_ranks(finder, [3, 3, 2])

    def test_empty(self):
        for finder in any_rank_finders():
            self.check_all_ranks(finder, [])

    def test_queries_between_inserts(self):
        for finder in any_rank_finders():
            finder.insert(5)
            self.assertEqual(finder.findLargest(0), 5)
            finder.insert(8)
            self.assertEqual(finder.findLargest(0), 8)
            self.assertEqual(finder.findLargest(1), 5)
            finder.insert(8)
            self.assertEqual(finder.findLargest(1), 8)
            self.assertEqual(finder.findLargest(2), 5)

    def test_random_against_sorting(self):
        rng = random.Random(147)
        for _ in range(60):
            finders, values = any_rank_finders(), []
            spread = rng.choice([1, 4, 50])
            for _ in range(rng.randint(1, 40)):
                num = rng.randint(-spread, spread)
                values.append(num)
                for finder in finders:
                    finder.insert(num)
                    self.check_all_ranks(finder, values)


class FastInsertTests(unittest.TestCase):
    def test_sorted_input(self):
        size = 20_000
        for values in (range(size), range(size, 0, -1)):
            finder = FastInsertFinder()
            for num in values:
                finder.insert(num)
            for k in (0, 1, 777, size - 1):
                self.assertEqual(finder.findLargest(k), max(values) - k)

    def test_remove(self):
        finder = FastInsertFinder()
        self.assertFalse(finder.remove(3))
        for num in (3, 3, 2):
            finder.insert(num)
        self.assertFalse(finder.remove(9))
        self.assertTrue(finder.remove(3))
        self.assertEqual([finder.findLargest(k) for k in range(2)], [3, 2])
        self.assertTrue(finder.remove(3))
        self.assertFalse(finder.remove(3))
        self.assertEqual(finder.findLargest(0), 2)
        with self.assertRaises(IndexError):
            finder.findLargest(1)
        finder.insert(3)
        self.assertEqual([finder.findLargest(k) for k in range(2)], [3, 2])

    def test_random_inserts_and_removes(self):
        rng = random.Random(5)
        for _ in range(40):
            finder, values = FastInsertFinder(), []
            for _ in range(150):
                num = rng.randint(0, 25)
                if rng.random() < 0.45:
                    self.assertEqual(finder.remove(num), num in values)
                    if num in values:
                        values.remove(num)
                else:
                    finder.insert(num)
                    values.append(num)
                found = [finder.findLargest(k) for k in range(len(values))]
                self.assertEqual(found, sorted(values, reverse=True))


class AdversarialTests(unittest.TestCase):
    def test_values_arrive_from_both_ends(self):
        size = 4000
        order = [v for i in range(size // 2) for v in (i, size - 1 - i)]
        finder = FastInsertFinder()
        for num in order:
            finder.insert(num)
        found = [finder.findLargest(k) for k in range(size)]
        self.assertEqual(found, list(range(size - 1, -1, -1)))

    def test_ranks_after_everything_in_the_middle_is_removed(self):
        finder = FastInsertFinder()
        for num in range(200):
            finder.insert(num)
        for num in range(10, 190):
            self.assertTrue(finder.remove(num))
        expected = [*range(199, 189, -1), *range(9, -1, -1)]
        self.assertEqual([finder.findLargest(k) for k in range(20)], expected)
        with self.assertRaises(IndexError):
            finder.findLargest(20)
        for num in (*range(10), *range(190, 200)):
            self.assertTrue(finder.remove(num))
        with self.assertRaises(IndexError):
            finder.findLargest(0)
        finder.insert(100)
        self.assertEqual(finder.findLargest(0), 100)


class SmallRangeTests(unittest.TestCase):
    def test_range_rules(self):
        finder = SmallRangeFinder(10, 12)
        for num in (10, 12):
            finder.insert(num)
        for bad in (9, 13):
            with self.assertRaises(ValueError):
                finder.insert(bad)
        self.assertEqual([finder.findLargest(k) for k in range(2)], [12, 10])
        with self.assertRaises(ValueError):
            SmallRangeFinder(5, 4)

    def test_one_possible_value(self):
        finder = SmallRangeFinder(7, 7)
        finder.insert(7)
        finder.insert(7)
        self.assertEqual(finder.findLargest(1), 7)

    def test_every_range_size(self):
        for slots in range(1, 35):
            finder = SmallRangeFinder(0, slots - 1)
            for num in range(slots):
                finder.insert(num)
            found = [finder.findLargest(k) for k in range(slots)]
            self.assertEqual(found, list(range(slots - 1, -1, -1)))


class FixedRankTests(unittest.TestCase):
    def test_source_example(self):
        for k, expected in enumerate((3, 3, 2)):
            finder = FixedRankFinder(k)
            for num in (3, 3, 2):
                finder.insert(num)
            self.assertEqual(finder.findLargest(), expected)

    def test_not_enough_values(self):
        finder = FixedRankFinder(1)
        finder.insert(4)
        with self.assertRaises(IndexError):
            finder.findLargest()
        finder.insert(1)
        self.assertEqual(finder.findLargest(), 1)
        with self.assertRaises(ValueError):
            FixedRankFinder(-1)

    def test_random_against_sorting(self):
        rng = random.Random(6)
        for _ in range(200):
            k = rng.randint(0, 6)
            finder, values = FixedRankFinder(k), []
            for _ in range(25):
                values.append(rng.randint(-6, 6))
                finder.insert(values[-1])
                if len(values) > k:
                    expected = sorted(values, reverse=True)[k]
                    self.assertEqual(finder.findLargest(), expected)


if __name__ == "__main__":
    unittest.main()
