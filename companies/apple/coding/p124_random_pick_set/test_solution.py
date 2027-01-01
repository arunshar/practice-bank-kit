"""Tests for p124: integers with insert, remove and a uniform random pick."""

import random
import sys
import threading
import time
import unittest
from collections import Counter

from solution import RandomizedMultiset, RandomizedSet, SharedRandomizedSet

SET_CLASSES = (RandomizedSet, SharedRandomizedSet)
ALL_CLASSES = (RandomizedSet, RandomizedMultiset, SharedRandomizedSet)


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


class SameHashInt(int):
    """An integer whose hash always collides."""

    def __hash__(self):
        return 1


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
    def test_source_example(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()
                self.assertIs(s.insert(1), True)
                self.assertIs(s.remove(2), False)
                self.assertIs(s.insert(2), True)
                self.assertIn(s.getRandom(), {1, 2})
                self.assertIs(s.remove(1), True)
                self.assertIs(s.insert(2), False)
                self.assertEqual({s.getRandom() for _ in range(20)}, {2})

    def test_bank_example(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()
                self.assertIs(s.insert(7), True)
                self.assertIs(s.insert(-3), True)
                self.assertIs(s.insert(7), False)
                self.assertEqual(len(s), 2)
                self.assertIs(s.remove(7), True)
                self.assertEqual(s.getRandom(), -3)
                self.assertIs(s.remove(-3), True)
                self.assertEqual(len(s), 0)
                self.assertIs(s.insert(7), True)
                self.assertEqual(s.getRandom(), 7)

    def test_remove_at_every_position(self):
        values = [10, 20, 30, 40]
        for cls in SET_CLASSES:
            for victim in values:
                with self.subTest(cls=cls.__name__, victim=victim):
                    s = cls(random.Random(1))
                    for val in values:
                        s.insert(val)
                    self.assertTrue(s.remove(victim))
                    self.assertFalse(s.remove(victim))
                    rest = set(values) - {victim}
                    self.assertEqual({s.getRandom() for _ in range(300)}, rest)
                    for val in rest:
                        self.assertTrue(s.remove(val))
                    self.assertEqual(len(s), 0)

    def test_value_that_a_removal_may_have_moved_goes_next(self):
        # Removing from the front first and then from the back hits every stale position.
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls(random.Random(3))
                left = list(range(40))
                for val in left:
                    s.insert(val)
                while left:
                    for end in (0, -1):
                        if left:
                            val = left.pop(end)
                            self.assertTrue(s.remove(val))
                            self.assertFalse(s.remove(val))
                    self.assertEqual(len(s), len(left))
                    if left:
                        self.assertIn(s.getRandom(), left)

    def test_uniform_after_removals(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls(random.Random(22))
                for val in range(1, 9):
                    s.insert(val)
                for val in (1, 8, 4):
                    s.remove(val)
                s.insert(1)
                s.insert(2)  # A repeat must not raise the chance of 2.
                self.assert_frequencies(s, dict.fromkeys((2, 3, 5, 6, 7, 1), 1))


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

    def test_each_copy_is_equally_likely(self):
        m = RandomizedMultiset(random.Random(5))
        for val in (5, 5, 9):
            m.insert(val)
        self.assert_frequencies(m, {5: 2, 9: 1})

    def test_frequencies_after_mixed_removals(self):
        m = RandomizedMultiset(random.Random(6))
        for val in (1, 2, 1, 3, 1, 2, 1, 4, 4):
            m.insert(val)
        for val in (1, 4, 2):
            m.remove(val)
        self.assert_frequencies(m, {1: 3, 2: 1, 3: 1, 4: 1})

    def test_one_value_disappears_from_between_the_copies_of_another(self):
        m = RandomizedMultiset(random.Random(12))
        for val in (5, 9, 5, 9, 9, 5, 5):
            m.insert(val)
        for _ in range(4):
            self.assertIs(m.remove(5), True)
        self.assertIs(m.remove(5), False)
        self.assertEqual({m.getRandom() for _ in range(50)}, {9})
        self.assertIs(m.insert(5), True)
        for _ in range(3):
            self.assertIs(m.remove(9), True)
        self.assertIs(m.remove(9), False)
        self.assertEqual((len(m), m.getRandom()), (1, 5))

    def test_every_removal_order(self):
        copies = (1, 2, 3, 1, 2, 3)
        for first in (1, 2, 3):
            for second in (1, 2, 3):
                m = RandomizedMultiset(random.Random(3))
                model = Counter(copies)
                for val in copies:
                    m.insert(val)
                for val in (first, second):
                    self.assertTrue(m.remove(val))
                    model[val] -= 1
                seen = {m.getRandom() for _ in range(200)}
                self.assertEqual(seen, set(model.elements()))
                for val in model.elements():
                    self.assertTrue(m.remove(val))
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
            for bad in ("1", None, True, False, 1.0, b"1", [1], (1,)):
                with self.subTest(cls=cls.__name__, bad=bad):
                    self.assertRaises(ValueError, c.insert, bad)
                    self.assertRaises(ValueError, c.remove, bad)
                    self.assertEqual(len(c), 1)

    def test_limits_zero_and_negative_values(self):
        # -1 and -2 have the same hash in CPython.
        values = [0, -1, -2, 1, -(2**31), 2**31 - 1, 2**31, 10**30]
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(2))
                for val in values:
                    self.assertTrue(c.insert(val))
                self.assertFalse(c.insert(2**31 - 1))
                self.assertEqual({c.getRandom() for _ in range(1000)}, set(values))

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
            first, second = cls(), cls()
            first.insert(1)
            self.assertEqual(len(second), 0)

    def test_random_calls_against_brute_force(self):
        rng = random.Random(380)
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                for _ in range(150):
                    values = list(range(-2, rng.randint(-1, 6)))
                    c = cls(random.Random(rng.random()))
                    brute = BruteBag(allow_copies=cls is RandomizedMultiset)
                    for _ in range(120):
                        val = rng.choice(values)
                        if rng.random() < 0.5:
                            self.assertIs(c.insert(val), brute.insert(val))
                        else:
                            self.assertIs(c.remove(val), brute.remove(val))
                        self.assertEqual(len(c), len(brute.rows))
                        if brute.rows:
                            self.assertIn(c.getRandom(), brute.rows)
                    for val in list(brute.rows):
                        self.assertTrue(c.remove(val))
                    self.assertEqual(len(c), 0)

    def test_equal_hashes_do_not_mix_values(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(6))
                for number in range(30):
                    self.assertTrue(c.insert(SameHashInt(number)))
                for number in range(0, 30, 2):
                    self.assertTrue(c.remove(SameHashInt(number)))
                self.assertEqual({int(c.getRandom()) for _ in range(1000)}, set(range(1, 30, 2)))

    def test_few_comparisons_per_call(self):
        size = 2000
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(4))
                CountingInt.comparisons = 0
                for number in range(size):
                    c.insert(CountingInt(number))
                order = list(range(size))
                random.Random(8).shuffle(order)
                for number in order:
                    self.assertTrue(c.remove(CountingInt(number)))
                self.assertLess(CountingInt.comparisons, 20 * size)

    def test_as_many_calls_as_the_source_allows(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(10))
                for number in range(80000):
                    c.insert(number)
                for _ in range(40000):
                    c.getRandom()
                for number in range(80000):
                    self.assertTrue(c.remove(number))
                self.assertEqual(len(c), 0)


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
        for val in values:
            s.insert(val)
        picks = []

        def pick():
            picks.append(s.getRandom())

        def clear():
            started.wait(5)
            for val in values:
                s.remove(val)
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
                        val = label * 1000 + number
                        ok = s.insert(val)
                        s.getRandom()
                        if number % 2:
                            ok = s.remove(val) and ok
                        if not ok:
                            errors.append(val)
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
