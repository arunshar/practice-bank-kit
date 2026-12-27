"""Tests for u035: integers with insert, remove and a uniform random pick."""

import random
import sys
import threading
import time
import unittest
from collections import Counter

from solution import RandomizedMultiset, RandomizedSet, SharedRandomizedSet

SET_CLASSES = (RandomizedSet, SharedRandomizedSet)
ALL_CLASSES = (RandomizedSet, RandomizedMultiset, SharedRandomizedSet)

# CPython hashes an integer modulo this prime on 64-bit builds, so all of its
# multiples share one hash. The tests stay correct when a build differs.
HASH_PRIME = 2 ** 61 - 1


class BruteBag:
    """A plain list of copies. Every call scans it."""

    def __init__(self, allow_copies):
        self.allow_copies = allow_copies
        self.rows = []

    def insert(self, val):
        is_new = val not in self.rows
        if is_new or self.allow_copies:
            self.rows.append(val)
        return is_new

    def remove(self, val):
        if val not in self.rows:
            return False
        self.rows.remove(val)
        return True


class CountingInt(int):
    """An integer that counts how often it is compared with another object."""

    comparisons = 0

    def __eq__(self, other):
        CountingInt.comparisons += 1
        return int.__eq__(self, other)

    def __hash__(self):
        return int.__hash__(self)


class SlowHashInt(int):
    """An integer whose hash takes a while, which gives other threads time to run."""

    def __hash__(self):
        time.sleep(0.01)
        return int.__hash__(self)


class PausingRandom(random.Random):
    """A generator that signals when a draw starts and then waits for a second signal."""

    def __init__(self, started, resume):
        super().__init__(7)
        self.started = started
        self.resume = resume

    def pause(self):
        self.started.set()
        self.resume.wait(0.3)

    def getrandbits(self, k):
        self.pause()
        return super().getrandbits(k)

    def random(self):
        self.pause()
        return super().random()


def run_threads(targets):
    threads = [threading.Thread(target=target) for target in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


class PickChecks(unittest.TestCase):
    def assert_frequencies(self, collection, weights, draws=30000):
        """Check each count against its expected value, within five standard deviations."""
        counts = Counter(collection.getRandom() for _ in range(draws))
        self.assertEqual(set(counts), set(weights))
        total = sum(weights.values())
        for val, weight in weights.items():
            p = weight / total
            margin = 5 * (draws * p * (1 - p)) ** 0.5
            self.assertLessEqual(abs(counts[val] - draws * p), margin, val)


class TestSets(PickChecks):
    def test_example(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()
                self.assertIs(s.insert(10), True)
                self.assertIs(s.insert(20), True)
                self.assertIs(s.insert(10), False)
                self.assertIn(s.getRandom(), {10, 20})
                self.assertIs(s.remove(30), False)
                self.assertEqual(len(s), 2)
                self.assertIs(s.remove(10), True)
                self.assertEqual({s.getRandom() for _ in range(20)}, {20})
                self.assertIs(s.remove(20), True)
                self.assertEqual(len(s), 0)
                self.assertIs(s.insert(10), True)
                self.assertEqual(s.getRandom(), 10)

    def test_remove_at_every_position(self):
        values = [5, 6, 7, 8]
        for cls in SET_CLASSES:
            for victim in values:
                with self.subTest(cls=cls.__name__, victim=victim):
                    s = cls(random.Random(1))
                    for value in values:
                        s.insert(value)
                    self.assertTrue(s.remove(victim))
                    self.assertFalse(s.remove(victim))
                    rest = set(values) - {victim}
                    self.assertEqual({s.getRandom() for _ in range(300)}, rest)
                    for value in rest:
                        self.assertTrue(s.remove(value))
                    self.assertEqual(len(s), 0)

    def test_last_value_returns_after_removal(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls(random.Random(12))
                for value in (0, -1, 3):
                    s.insert(value)
                for _ in range(3):
                    self.assertTrue(s.remove(3))
                    self.assertFalse(s.remove(3))
                    self.assertTrue(s.insert(3))
                self.assertTrue(s.remove(0))
                self.assert_frequencies(s, {-1: 1, 3: 1})

    def test_uniform_after_removals(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls(random.Random(35))
                for value in range(8):
                    s.insert(value)
                for value in (0, 7, 3):
                    s.remove(value)
                s.insert(0)
                s.insert(1)  # A repeat must not raise the chance of 1.
                self.assert_frequencies(s, dict.fromkeys((1, 2, 4, 5, 6, 0), 1))


class TestMultiset(PickChecks):
    def test_return_values(self):
        m = RandomizedMultiset()
        self.assertIs(m.insert(1), True)
        self.assertIs(m.insert(1), False)
        self.assertIs(m.insert(2), True)
        self.assertEqual(len(m), 3)
        self.assertIs(m.remove(1), True)
        self.assertIs(m.insert(1), False)
        self.assertIs(m.remove(1), True)
        self.assertIs(m.remove(1), True)
        self.assertIs(m.remove(1), False)
        self.assertIs(m.insert(1), True)
        self.assertEqual(len(m), 2)

    def test_moved_copy_has_the_removed_value(self):
        # The last item is always a 5, and it fills a hole that another 5 left.
        m = RandomizedMultiset(random.Random(9))
        for value in (5, 0, 5, -5, 5):
            m.insert(value)
        self.assertTrue(m.remove(-5))  # A 5 moves into the hole of -5.
        self.assertTrue(m.remove(5))
        self.assert_frequencies(m, {5: 2, 0: 1})
        self.assertTrue(m.remove(0))
        self.assertEqual([m.remove(5) for _ in range(3)], [True, True, False])
        self.assertEqual(len(m), 0)

    def test_example_each_copy_is_equally_likely(self):
        m = RandomizedMultiset(random.Random(5))
        for value in (7, 7, 9):
            m.insert(value)
        self.assert_frequencies(m, {7: 2, 9: 1})

    def test_frequencies_after_mixed_removals(self):
        m = RandomizedMultiset(random.Random(6))
        for value in (1, 2, 1, 3, 1, 2, 1, 4, 4):
            m.insert(value)
        for value in (1, 4, 2):
            m.remove(value)
        self.assert_frequencies(m, {1: 3, 2: 1, 3: 1, 4: 1})

    def test_every_removal_order(self):
        copies = (1, 2, 3, 1, 2, 3)
        for first in (1, 2, 3):
            for second in (1, 2, 3):
                m = RandomizedMultiset(random.Random(3))
                model = Counter(copies)
                for value in copies:
                    m.insert(value)
                for value in (first, second):
                    self.assertTrue(m.remove(value))
                    model[value] -= 1
                seen = {m.getRandom() for _ in range(200)}
                self.assertEqual(seen, set(model.elements()))
                for value in model.elements():
                    self.assertTrue(m.remove(value))
                self.assertEqual(len(m), 0)


class TestSharedRules(unittest.TestCase):
    def test_empty_collection(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls()
                self.assertEqual(len(c), 0)
                self.assertRaises(ValueError, c.getRandom)
                self.assertIs(c.remove(1), False)
                c.insert(1)
                c.remove(1)
                self.assertRaises(ValueError, c.getRandom)

    def test_wrong_type(self):
        for cls in ALL_CLASSES:
            c = cls()
            c.insert(1)
            for bad in (True, False, 1.0, None, "1", b"1", [1], (1,)):
                with self.subTest(cls=cls.__name__, bad=bad):
                    self.assertRaises(ValueError, c.insert, bad)
                    self.assertRaises(ValueError, c.remove, bad)
                    self.assertEqual(len(c), 1)
                    self.assertEqual(c.getRandom(), 1)

    def test_zero_negative_and_huge_values(self):
        values = [0, -1, -2, 1, 2, -2 ** 31, 2 ** 31 - 1, 2 ** 64, -10 ** 100]
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(2))
                for value in values:
                    self.assertTrue(c.insert(value))
                self.assertFalse(c.insert(-10 ** 100))
                self.assertEqual({c.getRandom() for _ in range(1000)}, set(values))
                self.assertTrue(c.remove(-1))
                self.assertFalse(c.remove(-1))
                rest = set(values) - {-1}
                self.assertEqual({c.getRandom() for _ in range(1000)}, rest)

    def test_equal_hashes_do_not_mix_values(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(6))
                for number in range(30):
                    self.assertTrue(c.insert(number * HASH_PRIME))
                for number in range(0, 30, 2):
                    self.assertTrue(c.remove(number * HASH_PRIME))
                rest = {number * HASH_PRIME for number in range(1, 30, 2)}
                self.assertEqual({c.getRandom() for _ in range(1000)}, rest)

    def test_same_generator_state_gives_same_picks(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                runs = []
                for _ in range(2):
                    c = cls(random.Random(99))
                    for number in range(50):
                        c.insert(number)
                    runs.append([c.getRandom() for _ in range(40)])
                self.assertEqual(runs[0], runs[1])

    def test_default_picks_differ_between_collections(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                runs = []
                for _ in range(2):
                    c = cls()
                    for number in range(50):
                        c.insert(number)
                    runs.append([c.getRandom() for _ in range(40)])
                self.assertNotEqual(runs[0], runs[1])  # They match with chance 50 ** -40.

    def test_collections_do_not_share_state(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                first, second = cls(), cls()
                first.insert(1)
                self.assertEqual(len(first), 1)
                self.assertEqual(len(second), 0)

    def test_random_calls_against_brute_force(self):
        rng = random.Random(380)
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                for _ in range(150):
                    values = rng.sample(range(-10, 11), rng.randint(1, 8))
                    c = cls(random.Random(rng.random()))
                    brute = BruteBag(allow_copies=cls is RandomizedMultiset)
                    for _ in range(120):
                        value = rng.choice(values)
                        if rng.random() < 0.5:
                            self.assertIs(c.insert(value), brute.insert(value))
                        else:
                            self.assertIs(c.remove(value), brute.remove(value))
                        self.assertEqual(len(c), len(brute.rows))
                        if brute.rows:
                            self.assertIn(c.getRandom(), brute.rows)
                    for value in list(brute.rows):
                        self.assertTrue(c.remove(value))
                    self.assertEqual(len(c), 0)

    def test_few_comparisons_per_call(self):
        size = 2000
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(4))
                CountingInt.comparisons = 0
                for number in range(size):
                    self.assertTrue(c.insert(CountingInt(number)))
                order = list(range(size))
                random.Random(8).shuffle(order)
                for number in order:
                    self.assertTrue(c.remove(CountingInt(number)))
                self.assertLess(CountingInt.comparisons, 20 * size)


class TestThreads(unittest.TestCase):
    def test_only_one_thread_inserts_or_removes_a_value(self):
        s = SharedRandomizedSet()
        for method in (s.insert, s.remove):
            results = []
            start = threading.Barrier(4)

            def work():
                val = SlowHashInt(5)
                start.wait()
                results.append(method(val))

            run_threads([work] * 4)
            self.assertEqual(sorted(results), [False, False, False, True])

    def test_pick_is_not_split_by_a_removal(self):
        started, resume = threading.Event(), threading.Event()
        s = SharedRandomizedSet(PausingRandom(started, resume))
        values = [1, 2, 3, 4]
        for value in values:
            s.insert(value)
        picks = []

        def pick():
            picks.append(s.getRandom())

        def clear():
            started.wait(5)
            for value in values:
                s.remove(value)
            resume.set()

        run_threads([pick, clear])
        self.assertEqual(len(picks), 1)
        self.assertIn(picks[0], values)
        self.assertEqual(len(s), 0)

    def test_many_threads_leave_a_consistent_collection(self):
        s = SharedRandomizedSet()
        errors = []

        def worker(label):
            def work():
                try:
                    for number in range(400):
                        value = label * 1000 + number
                        ok = s.insert(value)
                        s.getRandom()
                        if number % 2:
                            ok = s.remove(value) and ok
                        if not ok:
                            errors.append(value)
                except Exception as error:  # Reported by the main thread below.
                    errors.append(repr(error))
            return work

        old_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            run_threads([worker(label) for label in range(6)])
        finally:
            sys.setswitchinterval(old_interval)
        self.assertEqual(errors, [])
        self.assertEqual(len(s), 6 * 200)
        for label in range(6):
            for number in range(0, 400, 2):
                self.assertTrue(s.remove(label * 1000 + number))
        self.assertEqual(len(s), 0)


if __name__ == "__main__":
    unittest.main()
