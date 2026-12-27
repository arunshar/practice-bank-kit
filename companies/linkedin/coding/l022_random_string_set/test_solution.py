"""Tests for l022: strings with insert, remove and a uniform random pick."""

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


class CountingStr(str):
    """A string that counts how often it is compared with another object."""

    comparisons = 0

    def __eq__(self, other):
        CountingStr.comparisons += 1
        return str.__eq__(self, other)

    def __hash__(self):
        return str.__hash__(self)


class SameHashStr(str):
    """A string whose hash always collides."""

    def __hash__(self):
        return 1


class SlowHashStr(str):
    """A string whose hash takes a while, which gives other threads time to run."""

    def __hash__(self):
        time.sleep(0.01)
        return str.__hash__(self)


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
                self.assertIs(s.insert("ann"), True)
                self.assertIs(s.insert("bob"), True)
                self.assertIs(s.insert("ann"), False)
                self.assertIn(s.getRandom(), {"ann", "bob"})
                self.assertIs(s.remove("cat"), False)
                self.assertEqual(len(s), 2)
                self.assertIs(s.remove("ann"), True)
                self.assertEqual({s.getRandom() for _ in range(20)}, {"bob"})
                self.assertIs(s.remove("bob"), True)
                self.assertEqual(len(s), 0)
                self.assertIs(s.insert("ann"), True)
                self.assertEqual(s.getRandom(), "ann")

    def test_remove_at_every_position(self):
        names = ["a", "b", "c", "d"]
        for cls in SET_CLASSES:
            for victim in names:
                with self.subTest(cls=cls.__name__, victim=victim):
                    s = cls(random.Random(1))
                    for name in names:
                        s.insert(name)
                    self.assertTrue(s.remove(victim))
                    self.assertFalse(s.remove(victim))
                    rest = set(names) - {victim}
                    self.assertEqual({s.getRandom() for _ in range(300)}, rest)
                    for name in rest:
                        self.assertTrue(s.remove(name))
                    self.assertEqual(len(s), 0)

    def test_uniform_after_removals(self):
        for cls in SET_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls(random.Random(22))
                for name in "abcdefgh":
                    s.insert(name)
                for name in "ahd":
                    s.remove(name)
                s.insert("a")
                s.insert("b")  # A repeat must not raise the chance of "b".
                self.assert_frequencies(s, dict.fromkeys("bcefga", 1))


class TestMultiset(PickChecks):
    def test_return_values(self):
        m = RandomizedMultiset()
        self.assertIs(m.insert("a"), True)
        self.assertIs(m.insert("a"), False)
        self.assertIs(m.insert("b"), True)
        self.assertEqual(len(m), 3)
        self.assertIs(m.remove("a"), True)
        self.assertIs(m.insert("a"), False)
        self.assertIs(m.remove("a"), True)
        self.assertIs(m.remove("a"), True)
        self.assertIs(m.remove("a"), False)
        self.assertIs(m.insert("a"), True)
        self.assertEqual(len(m), 2)

    def test_each_copy_is_equally_likely(self):
        m = RandomizedMultiset(random.Random(5))
        for name in "aab":
            m.insert(name)
        self.assert_frequencies(m, {"a": 2, "b": 1})

    def test_frequencies_after_mixed_removals(self):
        m = RandomizedMultiset(random.Random(6))
        for name in "abacabadd":
            m.insert(name)
        for name in "adb":
            m.remove(name)
        self.assert_frequencies(m, {"a": 3, "b": 1, "c": 1, "d": 1})

    def test_every_removal_order(self):
        for first in "abc":
            for second in "abc":
                m = RandomizedMultiset(random.Random(3))
                model = Counter("abcabc")
                for name in "abcabc":
                    m.insert(name)
                for name in (first, second):
                    self.assertTrue(m.remove(name))
                    model[name] -= 1
                seen = {m.getRandom() for _ in range(200)}
                self.assertEqual(seen, set(model.elements()))
                for name in model.elements():
                    self.assertTrue(m.remove(name))
                self.assertEqual(len(m), 0)


class TestSharedRules(unittest.TestCase):
    def test_empty_collection(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls()
                self.assertEqual(len(c), 0)
                self.assertRaises(ValueError, c.getRandom)
                self.assertIs(c.remove("a"), False)
                c.insert("a")
                c.remove("a")
                self.assertRaises(ValueError, c.getRandom)

    def test_wrong_type(self):
        for cls in ALL_CLASSES:
            c = cls()
            c.insert("1")
            for bad in (1, None, True, b"1", ["1"], ("1",)):
                with self.subTest(cls=cls.__name__, bad=bad):
                    self.assertRaises(ValueError, c.insert, bad)
                    self.assertRaises(ValueError, c.remove, bad)
                    self.assertEqual(len(c), 1)

    def test_exact_string_equality(self):
        names = ["", " ", "a", "A", "a ", "\u00e9", "e\u0301", "\U0001f600", "\u0663", "x" * 10000]
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(2))
                for name in names:
                    self.assertTrue(c.insert(name))
                self.assertFalse(c.insert("".join(["x"] * 10000)))
                self.assertEqual({c.getRandom() for _ in range(1000)}, set(names))

    def test_same_generator_state_gives_same_picks(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                runs = []
                for _ in range(2):
                    c = cls(random.Random(99))
                    for number in range(50):
                        c.insert(str(number))
                    runs.append([c.getRandom() for _ in range(40)])
                self.assertEqual(runs[0], runs[1])

    def test_default_picks_differ_between_collections(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                runs = []
                for _ in range(2):
                    c = cls()
                    for number in range(50):
                        c.insert(str(number))
                    runs.append([c.getRandom() for _ in range(40)])
                self.assertNotEqual(runs[0], runs[1])  # They match with chance 50 ** -40.

    def test_collections_do_not_share_state(self):
        for cls in ALL_CLASSES:
            first, second = cls(), cls()
            first.insert("a")
            self.assertEqual(len(second), 0)

    def test_random_calls_against_brute_force(self):
        rng = random.Random(380)
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                for _ in range(150):
                    names = ["n%d" % i for i in range(rng.randint(1, 8))]
                    c = cls(random.Random(rng.random()))
                    brute = BruteBag(allow_copies=cls is RandomizedMultiset)
                    for _ in range(120):
                        name = rng.choice(names)
                        if rng.random() < 0.5:
                            self.assertIs(c.insert(name), brute.insert(name))
                        else:
                            self.assertIs(c.remove(name), brute.remove(name))
                        self.assertEqual(len(c), len(brute.rows))
                        if brute.rows:
                            self.assertIn(c.getRandom(), brute.rows)
                    for name in list(brute.rows):
                        self.assertTrue(c.remove(name))
                    self.assertEqual(len(c), 0)

    def test_surrogates_and_null_characters(self):
        names = ["\ud800", "\udc00", "\0", "a\0", "a\0b", "a"]
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(5))
                for name in names:
                    self.assertTrue(c.insert(name))
                self.assertTrue(c.remove("a\0"))
                self.assertFalse(c.remove("a\0"))
                rest = set(names) - {"a\0"}
                self.assertEqual({c.getRandom() for _ in range(500)}, rest)

    def test_equal_hashes_do_not_mix_strings(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(6))
                for number in range(30):
                    self.assertTrue(c.insert(SameHashStr(number)))
                for number in range(0, 30, 2):
                    self.assertTrue(c.remove(SameHashStr(number)))
                rest = {str(number) for number in range(1, 30, 2)}
                self.assertEqual({str(c.getRandom()) for _ in range(1000)}, rest)

    def test_few_comparisons_per_call(self):
        size = 2000
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                c = cls(random.Random(4))
                CountingStr.comparisons = 0
                for number in range(size):
                    c.insert(CountingStr(number))
                order = list(range(size))
                random.Random(8).shuffle(order)
                for number in order:
                    self.assertTrue(c.remove(CountingStr(number)))
                self.assertLess(CountingStr.comparisons, 20 * size)


class TestThreads(unittest.TestCase):
    def test_only_one_thread_inserts_or_removes_a_string(self):
        s = SharedRandomizedSet()
        for method in (s.insert, s.remove):
            results = []
            start = threading.Barrier(4)

            def work():
                val = SlowHashStr("same")
                start.wait()
                results.append(method(val))

            run_threads([work] * 4)
            self.assertEqual(sorted(results), [False, False, False, True])

    def test_pick_is_not_split_by_a_removal(self):
        started, resume = threading.Event(), threading.Event()
        s = SharedRandomizedSet(PausingRandom(started, resume))
        names = ["a", "b", "c", "d"]
        for name in names:
            s.insert(name)
        picks = []

        def pick():
            picks.append(s.getRandom())

        def clear():
            started.wait(5)
            for name in names:
                s.remove(name)
            resume.set()

        run_threads([pick, clear])
        self.assertEqual(len(picks), 1)
        self.assertIn(picks[0], names)
        self.assertEqual(len(s), 0)

    def test_many_threads_leave_a_consistent_collection(self):
        s = SharedRandomizedSet()
        errors = []

        def worker(label):
            def work():
                try:
                    for number in range(400):
                        name = "%s-%d" % (label, number)
                        ok = s.insert(name)
                        s.getRandom()
                        if number % 2:
                            ok = s.remove(name) and ok
                        if not ok:
                            errors.append(name)
                except Exception as error:  # Reported by the main thread below.
                    errors.append(repr(error))
            return work

        old_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            run_threads([worker(label) for label in "abcdef"])
        finally:
            sys.setswitchinterval(old_interval)
        self.assertEqual(errors, [])
        self.assertEqual(len(s), 6 * 200)
        for label in "abcdef":
            for number in range(0, 400, 2):
                self.assertTrue(s.remove("%s-%d" % (label, number)))
        self.assertEqual(len(s), 0)


if __name__ == "__main__":
    unittest.main()
