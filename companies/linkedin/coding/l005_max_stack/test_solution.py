"""Tests for l005: Max stack with popMax."""
from __future__ import annotations

import itertools
import random
import sys
import threading
import tracemalloc
import unittest
from collections import Counter

from solution import MaxStack, MinStack, RarePopMaxStack, ThreadSafeMaxStack


class BruteMaxStack:
    """A plain list that scans for the maximum on every call."""

    def __init__(self) -> None:
        self.items: list[int] = []

    def push(self, x: int) -> None:
        self.items.append(x)

    def pop(self) -> int:
        return self.items.pop()

    def top(self) -> int:
        return self.items[-1]

    def peek_max(self) -> int:
        return max(self.items)

    def pop_max(self) -> int:
        best = 0
        for i, value in enumerate(self.items):
            if value >= self.items[best]:
                best = i
        return self.items.pop(best)


def filled(cls, values):
    stack = cls()
    for value in values:
        stack.push(value)
    return stack


def drain(stack) -> list[int]:
    """Pop everything and return the values from top to bottom."""
    return [stack.pop() for _ in range(len(stack))]


class MaxStackContract:
    """These tests run against every class that offers pop_max."""

    cls: type

    def test_source_example(self):
        s = self.cls()
        for value in (5, 1, 5):
            s.push(value)
            self.assertEqual(s.peek_max(), 5)
        self.assertEqual(s.peek_max(), 5)
        self.assertEqual(s.pop_max(), 5)
        self.assertEqual(s.peek_max(), 5)
        self.assertEqual(s.top(), 1)
        self.assertEqual(s.pop_max(), 5)
        self.assertEqual(s.peek_max(), 1)
        self.assertEqual(s.top(), 1)
        self.assertEqual(len(s), 1)

    def test_pop_max_from_the_middle(self):
        s = filled(self.cls, [2, 9, 4, 3])
        self.assertEqual(s.pop_max(), 9)
        self.assertEqual(s.top(), 3)
        self.assertEqual(s.peek_max(), 4)
        self.assertEqual(drain(s), [3, 4, 2])

    def test_tie_removes_the_newest_copy(self):
        s = filled(self.cls, [7, 1, 7, 2])
        self.assertEqual(s.pop_max(), 7)
        self.assertEqual(drain(s), [2, 1, 7])

    def test_three_equal_copies(self):
        s = filled(self.cls, [7, 1, 7, 2, 7, 3])
        self.assertEqual(s.pop_max(), 7)
        self.assertEqual(s.pop_max(), 7)
        self.assertEqual(drain(s), [3, 2, 1, 7])

    def test_pop_of_the_maximum_updates_the_maximum(self):
        s = filled(self.cls, [3, 8])
        self.assertEqual(s.pop(), 8)
        self.assertEqual(s.peek_max(), 3)

    def test_pop_of_one_copy_keeps_the_other(self):
        s = filled(self.cls, [8, 8])
        self.assertEqual(s.pop(), 8)
        self.assertEqual(s.peek_max(), 8)
        self.assertEqual(s.pop_max(), 8)
        self.assertEqual(len(s), 0)

    def test_pop_max_at_the_top_and_at_the_bottom(self):
        s = filled(self.cls, [1, 2, 3])
        self.assertEqual(s.pop_max(), 3)
        self.assertEqual(s.top(), 2)
        s = filled(self.cls, [3, 2, 1])
        self.assertEqual(s.pop_max(), 3)
        self.assertEqual(drain(s), [1, 2])

    def test_push_after_pop_max(self):
        s = filled(self.cls, [4, 9, 1])
        s.pop_max()
        s.push(6)
        self.assertEqual(s.peek_max(), 6)
        self.assertEqual(drain(s), [6, 1, 4])

    def test_negative_zero_and_large_values(self):
        s = filled(self.cls, [-5, -2, -9])
        self.assertEqual(s.peek_max(), -2)
        self.assertEqual(s.pop_max(), -2)
        self.assertEqual(s.peek_max(), -5)
        s.push(0)
        self.assertEqual(s.peek_max(), 0)
        s.push(10**30)
        self.assertEqual(s.pop_max(), 10**30)
        self.assertEqual(s.pop_max(), 0)

    def test_reads_do_not_change_anything(self):
        s = filled(self.cls, [1, 6, 2])
        for _ in range(3):
            self.assertEqual((s.top(), s.peek_max(), len(s)), (2, 6, 3))
        self.assertEqual(drain(s), [2, 6, 1])

    def test_empty_raises_index_error(self):
        s = self.cls()
        for _ in range(2):  # a fresh stack, then one that became empty again
            for name in ("pop", "top", "peek_max", "pop_max"):
                with self.subTest(name=name), self.assertRaises(IndexError):
                    getattr(s, name)()
            self.assertEqual(len(s), 0)
            s.push(4)
            self.assertEqual(s.pop_max(), 4)

    def test_failed_push_changes_nothing(self):
        s = filled(self.cls, [2])
        for bad in (None, "3", 1.5, float("nan"), True):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                s.push(bad)
        self.assertEqual((len(s), s.top(), s.peek_max()), (1, 2, 2))

    def test_instances_are_independent(self):
        a, b = filled(self.cls, [1]), filled(self.cls, [2])
        self.assertEqual((a.peek_max(), b.peek_max()), (1, 2))

    def test_every_short_call_sequence(self):
        calls = [("push", 0), ("push", 1), ("pop", None), ("pop_max", None)]
        for sequence in itertools.product(calls, repeat=6):
            s, brute = self.cls(), BruteMaxStack()
            for name, value in sequence:
                if name == "push":
                    s.push(value)
                    brute.push(value)
                elif brute.items:
                    self.assertEqual(getattr(s, name)(), getattr(brute, name)(), sequence)
                if brute.items:
                    self.assertEqual(s.peek_max(), brute.peek_max(), sequence)
            self.assertEqual(drain(s), brute.items[::-1], sequence)

    def test_random_against_brute_force(self):
        rng = random.Random(5005)
        for trial in range(150):
            s, brute = self.cls(), BruteMaxStack()
            spread = rng.choice([1, 3, 50])  # a small spread makes many ties
            push_share = rng.choice([0.35, 0.5, 0.7])
            for _ in range(200):
                if not brute.items or rng.random() < push_share:
                    value = rng.randint(-spread, spread)
                    s.push(value)
                    brute.push(value)
                else:
                    name = rng.choice(["pop", "pop_max"])
                    self.assertEqual(getattr(s, name)(), getattr(brute, name)(), (trial, name))
                self.assertEqual(len(s), len(brute.items))
                if brute.items:
                    self.assertEqual(s.top(), brute.top())
                    self.assertEqual(s.peek_max(), brute.peek_max())
            self.assertEqual(drain(s), brute.items[::-1])


class TestMaxStack(MaxStackContract, unittest.TestCase):
    cls = MaxStack

    def test_peek_is_the_other_name_for_top(self):
        s = filled(MaxStack, [5, 1])
        self.assertEqual(s.peek(), 1)
        self.assertEqual(len(s), 2)
        s.pop_max()
        self.assertEqual(s.peek(), s.top())
        s.pop()
        with self.assertRaises(IndexError):
            s.peek()

    def test_many_pop_max_calls_with_the_maximum_at_the_bottom(self):
        n = 30_000
        s = filled(MaxStack, range(n, 0, -1))
        self.assertEqual([s.pop_max() for _ in range(n - 1)], list(range(n, 1, -1)))
        self.assertEqual(s.top(), 1)

    def test_memory_follows_the_number_of_stored_values(self):
        s = filled(MaxStack, [10**6])
        tracemalloc.start()
        try:
            for value in range(20_000):
                s.push(value)
                s.pop()
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(len(s), 1)
        self.assertLess(used, 200_000)


    def test_a_waiting_removed_value_keeps_no_other_value_in_memory(self):
        steps = 20_000
        s = filled(MaxStack, [steps + 1, -1])
        s.pop()  # -1 is smaller than every later value
        tracemalloc.start()
        try:
            for value in range(steps, 0, -1):
                s.push(value)
                s.pop_max()  # removes the value below the one just pushed
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual((len(s), s.top()), (1, 1))
        self.assertLess(used, 200_000)


class TestRarePopMaxStack(MaxStackContract, unittest.TestCase):
    cls = RarePopMaxStack


class TestThreadSafeMaxStack(MaxStackContract, unittest.TestCase):
    cls = ThreadSafeMaxStack

    def test_or_none_calls(self):
        s = filled(ThreadSafeMaxStack, [3, 9, 0])
        self.assertEqual(s.pop_max_or_none(), 9)
        self.assertEqual(s.pop_or_none(), 0)  # 0 is a value and must not look like "empty"
        self.assertEqual(s.pop_or_none(), 3)
        self.assertIsNone(s.pop_or_none())
        self.assertIsNone(s.pop_max_or_none())

    def test_threads_lose_and_repeat_nothing(self):
        s = ThreadSafeMaxStack()
        workers, per_worker = 4, 1500
        taken: list[list[int]] = [[] for _ in range(workers)]
        errors: list[BaseException] = []
        gate = threading.Barrier(2 * workers)

        def produce(k: int) -> None:
            try:
                gate.wait()
                for i in range(per_worker):
                    s.push(k * per_worker + i)
            except BaseException as exc:  # reported in the main thread below
                errors.append(exc)

        def consume(k: int) -> None:
            try:
                gate.wait()
                for i in range(per_worker):
                    value = s.pop_or_none() if i % 2 else s.pop_max_or_none()
                    if value is not None:
                        taken[k].append(value)
            except BaseException as exc:
                errors.append(exc)

        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)  # switch threads often, so a race has a chance to show
        try:
            threads = [threading.Thread(target=f, args=(k,), daemon=True)
                       for k in range(workers) for f in (produce, consume)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=8)
            self.assertFalse(any(t.is_alive() for t in threads))
        finally:
            sys.setswitchinterval(old)
        self.assertEqual(errors, [])
        seen = Counter(v for part in taken for v in part) + Counter(drain(s))
        self.assertEqual(seen, Counter(range(workers * per_worker)))


class TestMinStack(unittest.TestCase):
    def test_trace(self):
        s = filled(MinStack, [4, 2, 2, 6])
        self.assertEqual((s.top(), s.get_min(), len(s)), (6, 2, 4))
        self.assertEqual(s.pop(), 6)
        self.assertEqual(s.pop(), 2)
        self.assertEqual(s.get_min(), 2)
        self.assertEqual(s.pop(), 2)
        self.assertEqual(s.get_min(), 4)

    def test_empty_and_bad_input(self):
        s = MinStack()
        for name in ("pop", "top", "get_min"):
            with self.subTest(name=name), self.assertRaises(IndexError):
                getattr(s, name)()
        with self.assertRaises(TypeError):
            s.push("1")
        self.assertEqual(len(s), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(716)
        for _ in range(100):
            s, items = MinStack(), []
            for _ in range(150):
                if not items or rng.random() < 0.55:
                    value = rng.randint(-4, 4)
                    s.push(value)
                    items.append(value)
                else:
                    self.assertEqual(s.pop(), items.pop())
                self.assertEqual(len(s), len(items))
                if items:
                    self.assertEqual((s.top(), s.get_min()), (items[-1], min(items)))


if __name__ == "__main__":
    unittest.main()
