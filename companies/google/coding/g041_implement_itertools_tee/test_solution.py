"""Tests for g041. Run: practicebank test g041 --target solution"""

import copy
import gc
import itertools
import random
import threading
import unittest
import weakref

from solution import SharedBufferTee, TeeIterator, _Node, tee, tee_indexed, tee_queues

IMPLS = {"queues": tee_queues, "linked": tee, "indexed": tee_indexed}


class CountingSource:
    """An iterator that records how many values were pulled."""

    def __init__(self, data):
        self._it = iter(data)
        self.pulls = 0

    def __iter__(self):
        return self

    def __next__(self):
        value = next(self._it)
        self.pulls += 1
        return value


class TestExamples(unittest.TestCase):
    def test_example1_interleaved(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                a, b = f(iter([1, 2, 3]), 2)
                self.assertEqual(next(a), 1)
                self.assertEqual(next(a), 2)
                self.assertEqual(next(b), 1)
                self.assertEqual(list(a), [3])
                self.assertEqual(list(b), [2, 3])

    def test_example2_three_copies(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                ts = f(range(5), 3)
                self.assertEqual([list(t) for t in reversed(ts)], [[0, 1, 2, 3, 4]] * 3)

    def test_example3_empty(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                a, b = f(iter([]), 2)
                self.assertRaises(StopIteration, next, a)
                self.assertRaises(StopIteration, next, b)
                self.assertRaises(StopIteration, next, a)

    def test_example4_n_values(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                self.assertEqual(f([1, 2], 0), ())
                self.assertRaises(ValueError, f, [1], -1)
                self.assertRaises(TypeError, f, [1], 1.5)

    def test_example5_infinite_source_bounded_buffer(self):
        st = SharedBufferTee(itertools.count(), 2)
        fast, slow = st.iterators()
        self.assertEqual([next(fast) for _ in range(3)], [0, 1, 2])
        self.assertEqual(next(slow), 0)
        self.assertEqual(st.buffered_count(), 2)


class TestEdgeCases(unittest.TestCase):
    def test_single_iterator(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                (t,) = f("abc", 1)
                self.assertEqual(list(t), ["a", "b", "c"])

    def test_duplicates_and_large_values(self):
        data = [7, 7, 7, 10**30, -(10**30), None, 7]
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                a, b = f(data, 2)
                self.assertEqual(list(b), data)
                self.assertEqual(list(a), data)

    def test_lazy_and_single_read(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                src = CountingSource(range(10))
                ts = f(src, 4)
                self.assertEqual(src.pulls, 0)
                for t in ts:
                    self.assertEqual(list(t), list(range(10)))
                self.assertEqual(src.pulls, 10)

    def test_stays_exhausted(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                a, b = f([1], 2)
                self.assertEqual(list(a), [1])
                self.assertEqual(list(a), [])
                self.assertEqual(list(b), [1])

    def test_source_error_propagates(self):
        def bad():
            yield 1
            raise RuntimeError("boom")

        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                a, b = f(bad(), 2)
                self.assertEqual(next(a), 1)
                self.assertRaises(RuntimeError, next, a)
                self.assertEqual(next(b), 1)

    def test_indexed_buffer_drains(self):
        st = SharedBufferTee(range(100), 3)
        ts = st.iterators()
        for t in ts:
            list(t)
        self.assertEqual(st.buffered_count(), 0)

    def test_linked_frees_consumed_nodes(self):
        a, b = tee(iter(range(1000)), 2)
        for _ in range(10):
            next(a)
        first = a._node  # node holding value 9, still needed by b
        ref = weakref.ref(first)
        del first
        for _ in range(500):
            next(a)
            next(b)
        gc.collect()
        self.assertIsNone(ref())

    def test_copy_starts_at_current_position(self):
        a, _ = tee(range(5), 2)
        next(a)
        c = copy.copy(a)
        self.assertIsInstance(c, TeeIterator)
        self.assertEqual(list(c), [1, 2, 3, 4])
        self.assertEqual(list(a), [1, 2, 3, 4])

    def test_thread_safe_linked(self):
        n_threads, size = 4, 5000
        ts = tee(iter(range(size)), n_threads, thread_safe=True)
        results = [None] * n_threads

        def work(i):
            results[i] = list(ts[i])

        threads = [threading.Thread(target=work, args=(i,)) for i in range(n_threads)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        for r in results:
            self.assertEqual(r, list(range(size)))


class TestRandomized(unittest.TestCase):
    def test_against_materialized_brute_force(self):
        rng = random.Random(41)
        for trial in range(300):
            length = rng.randint(0, 30)
            data = [rng.randint(-5, 5) for _ in range(length)]
            n = rng.randint(1, 5)
            # Brute force: materialize the whole list, keep an index per consumer.
            expected_pos = [0] * n
            impls = {name: f(iter(data), n) for name, f in IMPLS.items()}
            st = SharedBufferTee(iter(data), n)
            st_its = st.iterators()
            for _ in range(rng.randint(0, 4 * (length + 1) * n)):
                i = rng.randrange(n)
                if expected_pos[i] < length:
                    want = data[expected_pos[i]]
                    expected_pos[i] += 1
                else:
                    want = StopIteration
                for name, its in list(impls.items()) + [("indexed-st", st_its)]:
                    got = next(its[i], StopIteration)
                    self.assertEqual(got, want, (trial, name))
                # Memory bound: buffer holds exactly the values between slowest
                # cursor and the furthest value pulled so far.
                gap = max(expected_pos) - min(expected_pos)
                self.assertEqual(st.buffered_count(), gap)



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_lockstep_keeps_buffer_tiny(self):
        st = SharedBufferTee(itertools.count(), 3)
        its = st.iterators()
        for _ in range(10_000):
            for it in its:
                next(it)
            self.assertEqual(st.buffered_count(), 0)

    def test_large_gap_buffer_equals_gap(self):
        st = SharedBufferTee(range(200_000), 2)
        fast, slow = st.iterators()
        for _ in range(150_000):
            next(fast)
        self.assertEqual(st.buffered_count(), 150_000)
        self.assertEqual(sum(slow), sum(range(200_000)))
        self.assertEqual(st.buffered_count(), 50_000)
        self.assertEqual(sum(fast), sum(range(150_000, 200_000)))
        self.assertEqual(st.buffered_count(), 0)

    def test_bool_and_float_n_rejected(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                self.assertRaises(TypeError, f, [1], True)
                self.assertRaises(TypeError, f, [1], 2.0)

    def test_linked_retry_after_transient_error(self):
        class Flaky:
            def __init__(self):
                self.calls = 0

            def __iter__(self):
                return self

            def __next__(self):
                self.calls += 1
                if self.calls == 2:
                    raise RuntimeError("transient")
                if self.calls > 4:
                    raise StopIteration
                return self.calls

        a, b = tee(Flaky(), 2)
        self.assertEqual(next(a), 1)
        self.assertRaises(RuntimeError, next, a)
        self.assertEqual(list(a), [3, 4])
        self.assertEqual(list(b), [1, 3, 4])

    def test_tee_of_tee(self):
        for name, f in IMPLS.items():
            with self.subTest(impl=name):
                a, b = f(iter("abc"), 2)
                c, d = f(a, 2)
                self.assertEqual(list(c), list("abc"))
                self.assertEqual(list(b), list("abc"))
                self.assertEqual(list(d), list("abc"))

if __name__ == "__main__":
    unittest.main()
