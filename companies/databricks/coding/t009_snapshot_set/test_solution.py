"""Tests for t009. The brute force copies the whole list each time an iterator is created."""

import gc
import random
import time
import tracemalloc
import unittest

from solution import (
    OriginalPlaceSnapshotSet,
    ReclaimingSnapshotSet,
    SingleIteratorSnapshotSet,
    SnapshotMap,
    SnapshotSet,
    SparseSnapshotSet,
)

# These accept any number of iterators and put a returning element last.
STANDARD = (SnapshotSet, SparseSnapshotSet, ReclaimingSnapshotSet)
ALL_SETS = STANDARD + (SingleIteratorSnapshotSet, OriginalPlaceSnapshotSet)


def drain(iterator):
    """Read the rest of an iterator through hasNext() and next()."""
    out = []
    while iterator.hasNext():
        out.append(iterator.next())
    return out


class BruteSet:
    """Reference: a plain list, copied for every iterator."""

    def __init__(self, keep_place=False):
        self.items = []
        self.first_seen = []
        self.keep_place = keep_place

    def add(self, x):
        if x not in self.first_seen:
            self.first_seen.append(x)
        if x not in self.items:
            self.items.append(x)
            if self.keep_place:
                self.items.sort(key=self.first_seen.index)

    def remove(self, x):
        if x in self.items:
            self.items.remove(x)

    def copy(self):
        return list(self.items)


class SourceExamples(unittest.TestCase):
    def test_example_1(self):
        for cls in ALL_SETS:
            with self.subTest(cls=cls.__name__):
                ss = cls([1, 2, 3])
                ss.add(4)
                it1 = ss.iterator()
                self.assertEqual([it1.next(), it1.next()], [1, 2])
                ss.remove(3)
                self.assertEqual([it1.next(), it1.next()], [3, 4])
                it2 = ss.iterator()
                ss.add(6)
                self.assertEqual([it2.next(), it2.next(), it2.next()], [1, 2, 4])
                self.assertIs(it2.hasNext(), False)
                self.assertIs(ss.contains(3), False)
                self.assertIs(ss.contains(6), True)

    def test_example_2_three_iterators(self):
        for cls in STANDARD + (OriginalPlaceSnapshotSet,):
            with self.subTest(cls=cls.__name__):
                ss = cls([1, 2, 3])
                ss.add(4)
                it1 = ss.iterator()
                self.assertEqual([it1.next(), it1.next()], [1, 2])
                ss.remove(3)
                it2 = ss.iterator()
                self.assertEqual(it1.next(), 3)
                self.assertEqual(it2.next(), 1)
                ss.add(6)
                it3 = ss.iterator()
                self.assertEqual([it1.next(), it2.next(), it3.next()], [4, 2, 1])
                self.assertEqual([drain(it1), drain(it2), drain(it3)], [[], [4], [2, 4, 6]])


class SetRules(unittest.TestCase):
    def each(self, classes=ALL_SETS):
        for cls in classes:
            with self.subTest(cls=cls.__name__):
                yield cls

    def test_empty_set(self):
        for cls in self.each():
            ss = cls()
            it = ss.iterator()
            ss.add(1)
            self.assertFalse(it.hasNext())
            with self.assertRaises(StopIteration):
                it.next()
            self.assertEqual(drain(ss.iterator()), [1])

    def test_changes_before_the_first_read_are_hidden(self):
        for cls in self.each():
            ss = cls([1, 2, 3])
            it = ss.iterator()
            ss.remove(1)
            ss.remove(3)
            ss.add(9)
            self.assertEqual(drain(it), [1, 2, 3])
            self.assertEqual(drain(ss.iterator()), [2, 9])

    def test_duplicate_add_and_missing_remove(self):
        for cls in self.each():
            ss = cls([2, 1, 2])
            ss.add(2)
            ss.remove(7)
            self.assertFalse(ss.contains(7))
            self.assertEqual(drain(ss.iterator()), [2, 1])
            ss.remove(2)
            ss.remove(2)
            self.assertEqual(drain(ss.iterator()), [1])

    def test_has_next_is_stable_and_end_is_permanent(self):
        for cls in self.each():
            ss = cls([5, 6])
            it = ss.iterator()
            self.assertEqual([it.hasNext() for _ in range(3)], [True] * 3)
            self.assertEqual([it.next(), it.next()], [5, 6])
            for _ in range(2):
                self.assertFalse(it.hasNext())
                self.assertRaises(StopIteration, it.next)
                ss.add(7)

    def test_for_loop_may_change_the_set(self):
        for cls in self.each():
            ss = cls([1, 2, 3])
            seen = []
            for x in ss.iterator():
                seen.append(x)
                ss.remove(x)
                ss.add(x + 10)
            self.assertEqual(seen, [1, 2, 3])
            self.assertEqual(drain(ss.iterator()), [11, 12, 13])

    def test_returning_element_goes_last(self):
        for cls in self.each(STANDARD + (SingleIteratorSnapshotSet,)):
            ss = cls([1, 2, 3])
            ss.remove(1)
            ss.add(1)
            self.assertEqual(drain(ss.iterator()), [2, 3, 1])

    def test_returning_element_goes_last_while_an_iterator_is_open(self):
        for cls in self.each(STANDARD + (SingleIteratorSnapshotSet,)):
            ss = cls([1, 2, 3])
            it = ss.iterator()
            self.assertEqual(it.next(), 1)
            ss.remove(2)
            ss.add(2)
            self.assertTrue(ss.contains(2))
            self.assertEqual(drain(it), [2, 3])  # shown once, at its old place
            self.assertEqual(drain(ss.iterator()), [1, 3, 2])

    def test_returning_element_keeps_its_first_place(self):
        ss = OriginalPlaceSnapshotSet([1, 2, 3])
        ss.remove(1)
        ss.add(1)
        self.assertEqual(drain(ss.iterator()), [1, 2, 3])
        without = OriginalPlaceSnapshotSet([1, 2, 3])
        without.remove(1)
        it = without.iterator()
        without.add(1)
        self.assertEqual(drain(it), [2, 3])
        self.assertEqual(drain(without.iterator()), [1, 2, 3])

    def test_other_element_types(self):
        for cls in self.each():
            ss = cls([None, "b", (1, 2), False])
            self.assertTrue(ss.contains(None))
            self.assertEqual(drain(ss.iterator()), [None, "b", (1, 2), False])
            ss.remove(None)
            self.assertFalse(ss.contains(None))
            self.assertRaises(TypeError, ss.add, [1])
            self.assertEqual(drain(ss.iterator()), ["b", (1, 2), False])

    def test_close(self):
        for cls in self.each():
            ss = cls([1, 2])
            it = ss.iterator()
            self.assertTrue(it.hasNext())
            it.close()
            it.close()
            self.assertFalse(it.hasNext())
            self.assertRaises(StopIteration, it.next)
            self.assertEqual(drain(ss.iterator()), [1, 2])

    def test_iterator_does_not_copy_the_set(self):
        for cls in self.each(STANDARD):
            ss = cls(range(2000))
            tracemalloc.start()
            try:
                iterators = [ss.iterator() for _ in range(1000)]
                used = tracemalloc.get_traced_memory()[0]
            finally:
                tracemalloc.stop()
            self.assertLess(used, 4_000_000)  # copies would need about 16 MB
            self.assertEqual(iterators[0].next(), 0)


class RandomizedSets(unittest.TestCase):
    def run_case(self, cls, rng, keep_place):
        ss, brute = cls(), BruteSet(keep_place)
        open_iterators = []  # pairs (iterator, remaining expected items)
        for _ in range(rng.randint(1, 60)):
            x, action = rng.randrange(5), rng.random()
            if action < 0.35:
                ss.add(x)
                brute.add(x)
            elif action < 0.6:
                ss.remove(x)
                brute.remove(x)
            elif action < 0.72:
                open_iterators.append((ss.iterator(), brute.copy()))
            elif action < 0.76 and open_iterators:
                iterator, _ = open_iterators.pop(rng.randrange(len(open_iterators)))
                if rng.random() < 0.5:
                    iterator.close()
            elif open_iterators:
                iterator, expected = rng.choice(open_iterators)
                if rng.random() < 0.5:
                    self.assertEqual(iterator.hasNext(), bool(expected))
                if expected:
                    self.assertEqual(iterator.next(), expected.pop(0))
                else:
                    self.assertRaises(StopIteration, iterator.next)
            for y in range(5):
                self.assertEqual(ss.contains(y), y in brute.items)
        for iterator, expected in open_iterators:
            self.assertEqual(drain(iterator), expected)
        self.assertEqual(drain(ss.iterator()), brute.items)

    def test_many_iterators(self):
        for cls in STANDARD + (OriginalPlaceSnapshotSet,):
            rng = random.Random(9)
            for case in range(800):
                with self.subTest(cls=cls.__name__, case=case):
                    self.run_case(cls, rng, cls is OriginalPlaceSnapshotSet)

    def test_single_iterator(self):
        rng = random.Random(10)
        for case in range(1500):
            with self.subTest(case=case):
                ss, brute = SingleIteratorSnapshotSet(), BruteSet()
                iterator, expected = None, []
                for _ in range(rng.randint(1, 60)):
                    x, action = rng.randrange(5), rng.random()
                    if action < 0.35:
                        ss.add(x)
                        brute.add(x)
                    elif action < 0.6:
                        ss.remove(x)
                        brute.remove(x)
                    elif action < 0.75:
                        if expected:
                            self.assertRaises(RuntimeError, ss.iterator)
                        else:
                            iterator, expected = ss.iterator(), brute.copy()
                    elif action < 0.78 and iterator is not None:
                        iterator.close()
                        expected = []
                    elif expected:
                        self.assertEqual(iterator.next(), expected.pop(0))
                    for y in range(5):
                        self.assertEqual(ss.contains(y), y in brute.items)
                if expected:
                    self.assertEqual(drain(iterator), expected)
                self.assertEqual(drain(ss.iterator()), brute.items)


class SingleIteratorRules(unittest.TestCase):
    def test_second_iterator_must_wait(self):
        ss = SingleIteratorSnapshotSet([1, 2])
        it = ss.iterator()
        self.assertRaises(RuntimeError, ss.iterator)
        it.next()
        self.assertRaises(RuntimeError, ss.iterator)
        it.next()  # the last item was read, so the iterator is finished
        self.assertEqual(drain(ss.iterator()), [1, 2])

    def test_closed_or_dropped_iterator_does_not_block(self):
        ss = SingleIteratorSnapshotSet([1, 2])
        it = ss.iterator()
        ss.add(3)
        it.close()
        self.assertEqual(drain(ss.iterator()), [1, 2, 3])
        dropped = ss.iterator()
        dropped.next()
        ss.remove(1)
        del dropped
        gc.collect()
        self.assertEqual(drain(ss.iterator()), [2, 3])


class SnapshotMapRules(unittest.TestCase):
    def test_example_3(self):
        store = SnapshotMap()
        store.put("a", 1)
        store.put("b", 2)
        self.assertEqual(store.snapshot(), 0)
        it = store.iterator(0)
        self.assertEqual(it.next(), ("a", 1))
        store.put("b", 20)
        store.delete("a")
        store.put("c", 3)
        self.assertEqual(store.snapshot(), 1)
        self.assertEqual(it.next(), ("b", 2))
        self.assertFalse(it.hasNext())
        self.assertEqual(drain(store.iterator(1)), [("b", 20), ("c", 3)])
        self.assertEqual((store.get_at(0, "a"), store.get_at(1, "a")), (1, None))
        self.assertEqual((store.get("b"), store.get("a", "none")), (20, "none"))

    def test_bad_snapshot_ids(self):
        store = SnapshotMap()
        self.assertRaises(ValueError, store.iterator, 0)
        store.put("a", 1)
        store.snapshot()
        for bad in (-1, 1, True, 0.0, "0", None):
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, store.iterator, bad)
                self.assertRaises(ValueError, store.get_at, bad, "a")

    def test_none_value_is_a_value(self):
        store = SnapshotMap()
        store.put("a", None)
        store.snapshot()
        self.assertIsNone(store.get("a", "default"))
        self.assertIsNone(store.get_at(0, "a", "default"))
        self.assertEqual(store.get_at(0, "z", "default"), "default")
        self.assertEqual(drain(store.iterator(0)), [("a", None)])

    def test_random_against_copies(self):
        rng = random.Random(11)
        for case in range(600):
            with self.subTest(case=case):
                store, now, copies, readers = SnapshotMap(), {}, [], []
                for step in range(rng.randint(1, 50)):
                    key, action = rng.randrange(4), rng.random()
                    if action < 0.4:
                        store.put(key, step)
                        now[key] = step  # dict keeps the place of a present key
                    elif action < 0.6:
                        store.delete(key)
                        now.pop(key, None)
                    elif action < 0.75:
                        self.assertEqual(store.snapshot(), len(copies))
                        copies.append(dict(now))
                    elif copies:
                        sid = rng.randrange(len(copies))
                        readers.append((store.iterator(sid), list(copies[sid].items())))
                    if readers:
                        iterator, expected = rng.choice(readers)
                        if expected:
                            self.assertEqual(iterator.next(), expected.pop(0))
                    self.assertEqual(store.get(key, -1), now.get(key, -1))
                for iterator, expected in readers:
                    self.assertEqual(drain(iterator), expected)
                for sid, copy in enumerate(copies):
                    self.assertEqual(drain(store.iterator(sid)), list(copy.items()))
                    for key in range(4):
                        self.assertEqual(store.get_at(sid, key, -1), copy.get(key, -1))


class ManyRemovals(unittest.TestCase):
    def test_sparse_iteration_is_fast(self):
        n = 30_000
        ss = SparseSnapshotSet(range(n))
        first = ss.iterator()  # an old iterator that still needs every element
        self.assertEqual(first.next(), 0)
        for x in range(n - 1):
            ss.remove(x)
        start = time.perf_counter()
        for i in range(n):
            it = ss.iterator()
            self.assertEqual(it.next(), n - 1)
            if i % 1000 == 0:  # a slow version stops here and fails, and does not hang
                self.assertLess(time.perf_counter() - start, 4)
        self.assertEqual(drain(first), list(range(1, n)))


class Reclaiming(unittest.TestCase):
    def test_nothing_is_kept_without_iterators(self):
        ss = ReclaimingSnapshotSet()
        for x in range(100):
            ss.add(x)
            ss.remove(x)
        self.assertEqual(ss.stored_count(), 0)

    def test_oldest_unfinished_iterator_decides(self):
        ss = ReclaimingSnapshotSet([1, 2, 3])
        old = ss.iterator()
        ss.remove(1)
        new = ss.iterator()
        ss.remove(2)
        self.assertEqual(ss.stored_count(), 3)  # old needs both 1 and 2
        self.assertEqual(drain(old), [1, 2, 3])
        self.assertEqual(ss.stored_count(), 2)  # new still needs 2, and nobody needs 1
        self.assertEqual(drain(new), [2, 3])
        self.assertEqual(ss.stored_count(), 1)

    def test_newer_iterator_may_finish_first(self):
        ss = ReclaimingSnapshotSet([1, 2])
        old = ss.iterator()
        new = ss.iterator()
        ss.remove(1)
        new.close()
        self.assertEqual(ss.stored_count(), 2)
        self.assertEqual(drain(old), [1, 2])
        self.assertEqual(ss.stored_count(), 1)

    def test_closed_and_dropped_iterators_release(self):
        ss = ReclaimingSnapshotSet([1, 2])
        it = ss.iterator()
        ss.remove(1)
        it.close()
        self.assertEqual(ss.stored_count(), 1)
        it = ss.iterator()
        it.next()
        ss.remove(2)
        self.assertEqual(ss.stored_count(), 1)
        del it
        gc.collect()
        self.assertEqual(ss.stored_count(), 0)

    def test_freeing_around_a_paused_iterator(self):
        ss = ReclaimingSnapshotSet([1, 2, 3, 4])
        old = ss.iterator()
        ss.remove(2)
        ss.remove(3)
        paused = ss.iterator()
        self.assertEqual(paused.next(), 1)
        ss.remove(1)
        old.close()
        self.assertEqual(ss.stored_count(), 2)  # 2 and 3 are freed next to the paused place
        ss.add(5)
        self.assertEqual(drain(paused), [4])
        self.assertEqual(drain(ss.iterator()), [4, 5])


class Adversarial(unittest.TestCase):
    def test_unhashable_element_raises_in_every_method(self):
        for cls in ALL_SETS:
            for items in ([], [1]):
                with self.subTest(cls=cls.__name__, items=items):
                    ss = cls(items)
                    for method in (ss.add, ss.remove, ss.contains):
                        self.assertRaises(TypeError, method, [1])
                    self.assertEqual(drain(ss.iterator()), items)
        store = SnapshotMap()
        self.assertRaises(TypeError, store.delete, [1])
        self.assertRaises(TypeError, store.put, [1], 1)

    def test_one_element_with_many_stays(self):
        # Iterator i is created while the element is present only for even i.
        for cls in STANDARD + (OriginalPlaceSnapshotSet,):
            with self.subTest(cls=cls.__name__):
                ss, iterators = cls(["fixed"]), []
                for i in range(200):
                    (ss.add if i % 2 == 0 else ss.remove)("x")
                    iterators.append(ss.iterator())
                for i in reversed(range(200)):  # the newest one finishes first
                    expected = ["fixed", "x"] if i % 2 == 0 else ["fixed"]
                    self.assertEqual(drain(iterators[i]), expected)

    def test_add_and_remove_between_two_iterators_is_never_seen(self):
        for cls in STANDARD + (OriginalPlaceSnapshotSet,):
            with self.subTest(cls=cls.__name__):
                ss = cls([1])
                before = ss.iterator()
                ss.add(2)
                ss.remove(2)
                after = ss.iterator()
                self.assertEqual((drain(before), drain(after)), ([1], [1]))


if __name__ == "__main__":
    unittest.main()
