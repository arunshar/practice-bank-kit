"""Tests for x024. They import only public names from the module solution."""

import random
import sys
import threading
import time
import unittest

from solution import (
    AtomicCell,
    AtomicCounter,
    BoundedCounter,
    CompareAndSetCounter,
    WriteHeavyCounter,
)


def run_threads(targets, shake_seed=None):
    """Run the callables at once and re-raise the first error of any thread.

    CPython switches threads at few places, so a missing lock can survive a
    plain stress test. With shake_seed set, a trace function pauses at random
    between single bytecodes of the module under test and exposes the gap.
    """
    errors = []
    barrier = threading.Barrier(len(targets))
    tested_file = AtomicCounter.increment.__code__.co_filename

    def runner(number, target):
        rng = random.Random(f"{shake_seed}-{number}")

        def trace(frame, event, arg):
            if frame.f_code.co_filename != tested_file:
                return None
            frame.f_trace_opcodes = True
            if event == "opcode" and rng.random() < 0.2:
                time.sleep(1e-6)
            return trace

        try:
            barrier.wait()
            if shake_seed is not None:
                sys.settrace(trace)
            target()
        except BaseException as error:  # noqa: B902 - reported below
            errors.append(error)
        finally:
            if shake_seed is not None:
                sys.settrace(None)

    threads = [
        threading.Thread(target=runner, args=(i, t), daemon=True)
        for i, t in enumerate(targets)
    ]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + 30
    for thread in threads:
        thread.join(max(0.0, deadline - time.monotonic()))
    if any(thread.is_alive() for thread in threads):
        raise AssertionError("a thread did not finish")
    if errors:
        raise errors[0]


def collect_increments(method, threads, per_thread, shake_seed=None):
    """Return one list of returned values per thread."""
    results = [[] for _ in range(threads)]

    def worker(out):
        for _ in range(per_thread):
            out.append(method())

    run_threads([lambda out=out: worker(out) for out in results], shake_seed)
    return results


def explains(history, returns_value):
    """Brute force: does some legal one-at-a-time order explain the history?

    history holds (name, start, end, result). An operation that ended before
    another one started must come first in the order.
    """

    def search(left, value):
        if not left:
            return True
        first_end = min(op[2] for op in left)
        for op in left:
            name, start, _, result = op
            if start > first_end:
                continue
            after = value + 1 if name == "inc" else value
            wanted = after if (name == "get" or returns_value) else None
            if result == wanted and search([o for o in left if o is not op], after):
                return True
        return False

    return search(history, 0)


def record_history(counter, plan, seed):
    """Run plan, a list of operation-name lists, one list per thread."""
    ticket_lock = threading.Lock()
    tickets = [0]
    history = []

    def ticket():
        with ticket_lock:
            tickets[0] += 1
            return tickets[0]

    def worker(names):
        for name in names:
            start = ticket()
            result = counter.increment() if name == "inc" else counter.get()
            history.append((name, start, ticket(), result))

    run_threads([lambda names=names: worker(names) for names in plan], seed)
    return history


class ContractTests:
    """Shared by the two classes that return the new value."""

    make = None

    def test_example_one_thread(self):
        counter = self.make()
        self.assertEqual(counter.get(), 0)
        self.assertEqual([counter.increment() for _ in range(3)], [1, 2, 3])
        self.assertEqual(counter.get(), 3)
        self.assertEqual(counter.get(), 3)

    def test_example_two_threads_get_one_and_two(self):
        for seed in range(20):
            counter = self.make()
            results = collect_increments(counter.increment, 2, 1, seed)
            self.assertEqual(sorted(results[0] + results[1]), [1, 2])
            self.assertEqual(counter.get(), 2)

    def test_counters_are_independent(self):
        first, second = self.make(), self.make()
        first.increment()
        self.assertEqual((first.get(), second.get()), (1, 0))

    def test_every_value_is_returned_once(self):
        for seed in range(5):
            counter = self.make()
            results = collect_increments(counter.increment, 6, 20, seed)
            self.assertEqual(sorted(sum(results, [])), list(range(1, 121)))
            for values in results:
                self.assertEqual(values, sorted(values))
            self.assertEqual(counter.get(), 120)

    def test_random_sequence_against_plain_integer(self):
        rng = random.Random(24)
        counter, expected = self.make(), 0
        for _ in range(2000):
            if rng.random() < 0.5:
                expected += 1
                self.assertEqual(counter.increment(), expected)
            else:
                self.assertEqual(counter.get(), expected)

    def test_random_histories_have_a_legal_order(self):
        rng = random.Random(2024)
        for seed in range(80):
            plan = [[rng.choice(["inc", "get"]) for _ in range(3)] for _ in range(3)]
            history = record_history(self.make(), plan, seed)
            self.assertTrue(explains(history, True), history)


class TestAtomicCounter(ContractTests, unittest.TestCase):
    make = AtomicCounter

    def test_reported_scale(self):
        counter = AtomicCounter()
        results = collect_increments(counter.increment, 100, 10_000)
        self.assertEqual(sorted(sum(results, [])), list(range(1, 1_000_001)))
        self.assertEqual(counter.get(), 1_000_000)


class TestCompareAndSetCounter(ContractTests, unittest.TestCase):
    make = CompareAndSetCounter

    def test_starts_from_the_given_cell(self):
        cell = AtomicCell(41)
        counter = CompareAndSetCounter(cell)
        self.assertEqual(counter.get(), 41)
        self.assertEqual(counter.increment(), 42)
        self.assertEqual(cell.get(), 42)

    def test_retries_after_another_thread_wins(self):
        class LosingCell(AtomicCell):
            losses = 3

            def compare_and_set(self, expected, new):
                if self.losses:
                    self.losses -= 1
                    held = super().get()
                    super().compare_and_set(held, held + 1)
                return super().compare_and_set(expected, new)

        cell = LosingCell()
        self.assertEqual(CompareAndSetCounter(cell).increment(), 4)
        self.assertEqual(cell.get(), 4)

    def test_returns_its_own_value_when_others_follow_at_once(self):
        class BusyCell(AtomicCell):
            def compare_and_set(self, expected, new):
                done = super().compare_and_set(expected, new)
                if done:
                    super().compare_and_set(new, new + 10)
                return done

        counter = CompareAndSetCounter(BusyCell())
        self.assertEqual(counter.increment(), 1)
        self.assertEqual(counter.get(), 11)


class TestAdversarial(unittest.TestCase):
    def test_cell_that_starts_below_zero_or_is_replaced_by_zero(self):
        # 0 is falsy, so a truth test in place of a comparison would fail here.
        counter = CompareAndSetCounter(AtomicCell(-2))
        self.assertEqual([counter.increment() for _ in range(3)], [-1, 0, 1])

    def test_two_counters_on_one_cell(self):
        cell = AtomicCell()
        pair = [CompareAndSetCounter(cell), CompareAndSetCounter(cell)]
        results = [[], []]

        def worker(index):
            for _ in range(20):
                results[index].append(pair[index].increment())

        run_threads([lambda: worker(0), lambda: worker(1)], 5)
        self.assertEqual(sorted(results[0] + results[1]), list(range(1, 41)))

    def test_one_free_place_goes_to_one_thread(self):
        for seed in range(30):
            counter = BoundedCounter(1)
            results = collect_increments(counter.try_increment, 4, 1, seed)
            self.assertEqual(sorted(str(r[0]) for r in results), ["1", "None", "None", "None"])


class TestAtomicCell(unittest.TestCase):
    def test_compare_and_set(self):
        cell = AtomicCell()
        self.assertEqual(cell.get(), 0)
        self.assertIs(cell.compare_and_set(1, 9), False)
        self.assertEqual(cell.get(), 0)
        self.assertIs(cell.compare_and_set(0, 9), True)
        self.assertEqual(cell.get(), 9)

    def test_only_one_thread_wins(self):
        for seed in range(30):
            cell = AtomicCell()
            wins = []
            run_threads(
                [lambda i=i: wins.append((i, cell.compare_and_set(0, i))) for i in range(1, 5)],
                seed,
            )
            winners = [i for i, won in wins if won]
            self.assertEqual(winners, [cell.get()])

    def test_rejects_non_integers(self):
        for bad in (1.0, "1", None, True):
            with self.assertRaises(ValueError):
                AtomicCell(bad)


class TestWriteHeavyCounter(unittest.TestCase):
    def test_example(self):
        counter = WriteHeavyCounter(parts=4)
        self.assertEqual(counter.get(), 0)
        self.assertEqual(counter.part_values(), [0, 0, 0, 0])
        for _ in range(3):
            self.assertIsNone(counter.increment())
        self.assertEqual(counter.get(), 3)
        self.assertEqual(sorted(counter.part_values()), [0, 0, 0, 3])

    def test_first_threads_get_different_parts(self):
        counter = WriteHeavyCounter(parts=4)
        collect_increments(counter.increment, 4, 5)
        self.assertEqual(counter.part_values(), [5, 5, 5, 5])
        # Four more threads must share, and nothing may be lost.
        collect_increments(counter.increment, 4, 5)
        self.assertEqual(counter.get(), 40)

    def test_parts_are_assigned_safely(self):
        for seed in range(30):
            counter = WriteHeavyCounter(parts=4)
            collect_increments(counter.increment, 4, 1, seed)
            self.assertEqual(counter.part_values(), [1, 1, 1, 1])

    def test_no_increment_is_lost(self):
        for parts in (1, 2, 3, 16):
            counter = WriteHeavyCounter(parts)
            collect_increments(counter.increment, 6, 20, parts)
            self.assertEqual(len(counter.part_values()), parts)
            self.assertEqual(counter.get(), 120)

    def test_changing_the_returned_list_is_harmless(self):
        counter = WriteHeavyCounter(parts=2)
        counter.part_values()[0] = 99
        self.assertEqual(counter.get(), 0)

    def test_two_counters_in_one_thread(self):
        first, second = WriteHeavyCounter(8), WriteHeavyCounter(1)
        # This thread has a late part in first. It must not leak into second.
        collect_increments(first.increment, 5, 1)
        first.increment()
        second.increment()
        self.assertEqual((first.get(), second.get()), (6, 1))

    def test_random_histories_have_a_legal_order(self):
        rng = random.Random(77)
        for seed in range(80):
            plan = [[rng.choice(["inc", "get"]) for _ in range(3)] for _ in range(3)]
            history = record_history(WriteHeavyCounter(parts=2), plan, seed)
            self.assertTrue(explains(history, False), history)

    def test_rejects_bad_parts(self):
        for bad in (0, -1, 2.0, "2", None, True):
            with self.assertRaises(ValueError):
                WriteHeavyCounter(bad)


class TestBoundedCounter(unittest.TestCase):
    def test_example(self):
        counter = BoundedCounter(2)
        self.assertEqual([counter.try_increment() for _ in range(4)], [1, 2, None, None])
        self.assertEqual(counter.get(), 2)

    def test_limit_zero(self):
        counter = BoundedCounter(0)
        self.assertIsNone(counter.try_increment())
        self.assertEqual(counter.get(), 0)

    def test_threads_never_pass_the_limit(self):
        for seed in range(10):
            counter = BoundedCounter(25)
            results = sum(collect_increments(counter.try_increment, 6, 10, seed), [])
            granted = sorted(value for value in results if value is not None)
            self.assertEqual(granted, list(range(1, 26)))
            self.assertEqual(results.count(None), 35)
            self.assertEqual(counter.get(), 25)

    def test_rejects_bad_limits(self):
        for bad in (-1, 1.5, "3", None, False):
            with self.assertRaises(ValueError):
                BoundedCounter(bad)


class TestHistoryChecker(unittest.TestCase):
    """The brute force itself must reject wrong histories."""

    def test_accepts_and_rejects(self):
        overlap = [("inc", 1, 4, 2), ("inc", 2, 3, 1)]
        self.assertTrue(explains(overlap, True))
        self.assertFalse(explains([("inc", 1, 2, 2), ("inc", 3, 4, 1)], True))
        self.assertFalse(explains([("inc", 1, 4, 1), ("inc", 2, 3, 1)], True))
        self.assertFalse(explains([("inc", 1, 2, None), ("get", 3, 4, 0)], False))


if __name__ == "__main__":
    unittest.main()
