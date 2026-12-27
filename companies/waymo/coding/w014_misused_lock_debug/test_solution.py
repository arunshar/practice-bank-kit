"""Tests for w014. The helper locks make most checks independent of thread timing."""

import itertools
import random
import sys
import threading
import unittest
from collections.abc import MutableSequence

from solution import (
    move_vehicles,
    move_vehicles_per_depot,
    read_counts,
    run_while_locked,
)


class TrackedLock:
    """A non-reentrant lock that knows its owner and reports misuse at once."""

    def __init__(self):
        self._inner = threading.Lock()
        self.owner = None
        self.acquired = 0

    def acquire(self, blocking=True, timeout=-1):
        if self.owner == threading.get_ident():
            raise AssertionError("this thread already holds the lock")
        got = self._inner.acquire(blocking, timeout)
        if got:
            self.owner = threading.get_ident()
            self.acquired += 1
        return got

    def release(self):
        if self.owner != threading.get_ident():
            raise AssertionError("release by a thread that does not hold the lock")
        self.owner = None
        self._inner.release()

    def held_by_me(self):
        return self.owner == threading.get_ident()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc_info):
        self.release()


class GuardedCounts(MutableSequence):
    """Counts that may be touched only by a thread that holds the right lock."""

    def __init__(self, values, locks):
        self.raw = list(values)
        self.locks = list(locks)

    def _check(self, index):
        if not self.locks[index].held_by_me():
            raise AssertionError(f"counts[{index}] was touched without its lock")

    def __len__(self):
        return len(self.raw)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self.raw)))]
        self._check(index)
        return self.raw[index]

    def __setitem__(self, index, value):
        self._check(index)
        self.raw[index] = value

    def __delitem__(self, index):
        raise AssertionError("the number of depots must not change")

    def insert(self, index, value):
        raise AssertionError("the number of depots must not change")


class HookLock(TrackedLock):
    """Run hook(n) just before acquire number n, as if another thread got in first."""

    def __init__(self, hook):
        super().__init__()
        self.hook = hook

    def acquire(self, blocking=True, timeout=-1):
        self.hook(self.acquired + 1)
        return super().acquire(blocking, timeout)


class PausingLock(TrackedLock):
    """After taking the lock, wait briefly for a second thread to take one too."""

    def __init__(self, barrier):
        super().__init__()
        self.barrier = barrier

    def acquire(self, blocking=True, timeout=-1):
        got = super().acquire(blocking, timeout)
        if got:
            try:
                self.barrier.wait(0.2)
            except threading.BrokenBarrierError:
                pass
        return got


def run_threads(actions, limit=5.0):
    """Run every action in its own thread. Return results, or None after a hang."""
    results = [None] * len(actions)
    start = threading.Barrier(len(actions))

    def work(i):
        start.wait()
        try:
            results[i] = actions[i]()
        except BaseException as error:  # Reported to the main thread below.
            results[i] = error

    threads = [
        threading.Thread(target=work, args=(i,), daemon=True)
        for i in range(len(actions))
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(limit)
    if any(thread.is_alive() for thread in threads):
        return None
    for result in results:
        if isinstance(result, BaseException):
            raise result
    return results


def slow_move(counts, capacity, source, target, amount):
    """Brute force for one thread: build the new state, then check every rule."""
    if counts[source] < amount:
        return False, list(counts)
    after = list(counts)
    after[source] -= amount
    after[target] += amount
    if source != target and after[target] > capacity:
        return False, list(counts)
    return True, after


def all_serial_outcomes(counts, capacity, moves):
    """Brute force: every result that some one-at-a-time order can give."""
    outcomes = set()
    for order in itertools.permutations(range(len(moves))):
        state = list(counts)
        results = [False] * len(moves)
        for i in order:
            results[i], state = slow_move(state, capacity, *moves[i])
        outcomes.add((tuple(results), tuple(state)))
    return outcomes


class MoveRules:
    """Rules that both move functions must follow. Subclasses choose the function."""

    def build(self, values):
        """Return (guarded counts, lock argument, list of distinct locks)."""
        raise NotImplementedError

    def move(self, *args):
        raise NotImplementedError

    def check(self, values, capacity, source, target, amount, expected, after):
        counts, lock_arg, locks = self.build(values)
        result = self.move(counts, capacity, source, target, amount, lock_arg)
        self.assertIs(result, expected)
        self.assertEqual(counts.raw, after)
        self.assertTrue(all(lock.owner is None for lock in locks), "a lock was kept")

    def test_example_1_move(self):
        self.check([5, 2, 0], 6, 0, 1, 3, True, [2, 5, 0])

    def test_example_2_source_too_small(self):
        self.check([5, 2, 0], 6, 2, 1, 1, False, [5, 2, 0])

    def test_example_3_target_too_full(self):
        self.check([5, 2, 0], 6, 0, 1, 5, False, [5, 2, 0])

    def test_example_4_target_exactly_full(self):
        self.check([5, 2, 0], 6, 0, 1, 4, True, [1, 6, 0])

    def test_example_5_two_threads(self):
        for _ in range(100):
            counts, lock_arg, _ = self.build([5, 0, 0])
            results = run_threads([
                lambda: self.move(counts, 6, 0, 1, 5, lock_arg),
                lambda: self.move(counts, 6, 0, 2, 5, lock_arg),
            ])
            self.assertIsNotNone(results, "the threads hang")
            expected = [0, 5, 0] if results[0] else [0, 0, 5]
            self.assertEqual(sorted(results), [False, True])
            self.assertEqual(counts.raw, expected)

    def test_source_reaches_zero(self):
        self.check([3, 0], 9, 0, 1, 3, True, [0, 3])

    def test_one_more_than_source(self):
        self.check([3, 0], 9, 0, 1, 4, False, [3, 0])

    def test_one_more_than_capacity(self):
        self.check([3, 4], 6, 0, 1, 3, False, [3, 4])

    def test_zero_amount(self):
        self.check([0, 4], 4, 0, 1, 0, True, [0, 4])

    def test_zero_capacity(self):
        self.check([0, 0], 0, 1, 0, 0, True, [0, 0])
        self.check([0, 0], 0, 1, 0, 1, False, [0, 0])

    def test_higher_index_to_lower(self):
        self.check([1, 0, 4], 5, 2, 0, 4, True, [5, 0, 0])

    def test_same_depot(self):
        self.check([4, 1], 4, 0, 0, 4, True, [4, 1])
        self.check([4, 1], 4, 0, 0, 5, False, [4, 1])
        self.check([4], 4, 0, 0, 1, True, [4])

    def test_bad_arguments(self):
        bad = [
            (6, -1, 1, 1), (6, 3, 1, 1), (6, 0, -1, 1), (6, 0, 3, 1),
            (6, 0, 1, -1), (-1, 0, 1, 1), (-1, 0, 0, 0),
        ]
        for capacity, source, target, amount in bad:
            with self.subTest(args=(capacity, source, target, amount)):
                counts, lock_arg, locks = self.build([5, 2, 0])
                with self.assertRaises(ValueError):
                    self.move(counts, capacity, source, target, amount, lock_arg)
                self.assertEqual(counts.raw, [5, 2, 0])
                self.assertTrue(all(lock.acquired == 0 for lock in locks))

    def test_no_depots(self):
        counts, lock_arg, _ = self.build([])
        with self.assertRaises(ValueError):
            self.move(counts, 5, 0, 0, 0, lock_arg)

    def test_lock_works_again_after_failure(self):
        counts, lock_arg, _ = self.build([1, 5])
        results = run_threads([lambda: self.move(counts, 5, 0, 1, 1, lock_arg)])
        self.assertEqual(results, [False])
        results = run_threads([lambda: self.move(counts, 5, 1, 0, 2, lock_arg)])
        self.assertEqual(results, [True])
        self.assertEqual(counts.raw, [3, 3])

    def test_random_single_thread(self):
        rng = random.Random(1401)
        for _ in range(3000):
            size = rng.randint(1, 5)
            capacity = rng.randint(0, 6)
            values = [rng.randint(0, capacity) for _ in range(size)]
            args = (rng.randrange(size), rng.randrange(size), rng.randint(0, 7))
            expected, after = slow_move(values, capacity, *args)
            self.check(values, capacity, *args, expected, after)

    def test_random_threads_match_some_order(self):
        rng = random.Random(1402)
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for _ in range(200):
                size = rng.randint(2, 3)
                capacity = rng.randint(2, 5)
                values = [rng.randint(0, capacity) for _ in range(size)]
                moves = [
                    (rng.randrange(size), rng.randrange(size), rng.randint(1, 4))
                    for _ in range(4)
                ]
                counts, lock_arg, _ = self.build(values)
                results = run_threads([
                    lambda m=m: self.move(counts, capacity, *m, lock_arg)
                    for m in moves
                ])
                self.assertIsNotNone(results, "the threads hang")
                self.assertIn(
                    (tuple(results), tuple(counts.raw)),
                    all_serial_outcomes(values, capacity, moves),
                )
        finally:
            sys.setswitchinterval(old)


class MoveVehiclesTest(MoveRules, unittest.TestCase):
    def build(self, values):
        lock = TrackedLock()
        return GuardedCounts(values, [lock] * len(values)), lock, [lock]

    def move(self, *args):
        return move_vehicles(*args)

    def test_waits_for_the_callers_lock(self):
        counts, lock, _ = self.build([5, 0])
        done = threading.Event()

        def work():
            move_vehicles(counts, 9, 0, 1, 5, lock)
            done.set()

        lock.acquire()
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        self.assertFalse(done.wait(0.05), "the call did not wait for the lock")
        self.assertEqual(counts.raw, [5, 0])
        lock.release()
        self.assertTrue(done.wait(5))
        self.assertEqual(counts.raw, [0, 5])

    def test_change_while_waiting_is_seen(self):
        # Another thread empties the source just before this call gets the lock.
        plain = [5, 0]

        def empty_source(number):
            plain[0] = 0

        self.assertIs(move_vehicles(plain, 9, 0, 1, 5, HookLock(empty_source)), False)
        self.assertEqual(plain, [0, 0])

    def test_check_and_update_are_not_split(self):
        # If the lock is dropped between the check and the update, another
        # thread empties the source in that gap.
        plain = [5, 0]

        def empty_source_in_gap(number):
            if number == 2:
                plain[0] = 0

        move_vehicles(plain, 9, 0, 1, 5, HookLock(empty_source_in_gap))
        self.assertEqual(plain, [0, 5])

    def test_plain_threading_lock(self):
        lock = threading.Lock()
        counts = [5, 2]
        self.assertIs(move_vehicles(counts, 6, 0, 1, 4, lock), True)
        self.assertIs(move_vehicles(counts, 6, 0, 1, 1, lock), False)
        self.assertEqual(counts, [1, 6])
        self.assertFalse(lock.locked())


class MovePerDepotTest(MoveRules, unittest.TestCase):
    def build(self, values):
        locks = [TrackedLock() for _ in values]
        return GuardedCounts(values, locks), locks, locks

    def move(self, *args):
        return move_vehicles_per_depot(*args)

    def test_opposite_moves_do_not_block_forever(self):
        barrier = threading.Barrier(2)
        locks = [PausingLock(barrier), PausingLock(barrier)]
        counts = GuardedCounts([5, 5], locks)
        results = run_threads([
            lambda: move_vehicles_per_depot(counts, 9, 0, 1, 2, locks),
            lambda: move_vehicles_per_depot(counts, 9, 1, 0, 3, locks),
        ], limit=2.0)
        self.assertEqual(results, [True, True])
        self.assertEqual(counts.raw, [6, 4])

    def test_ring_of_moves_does_not_block_forever(self):
        barrier = threading.Barrier(3)
        locks = [PausingLock(barrier) for _ in range(3)]
        counts = GuardedCounts([4, 4, 4], locks)
        results = run_threads([
            lambda i=i: move_vehicles_per_depot(counts, 9, i, (i + 1) % 3, 1, locks)
            for i in range(3)
        ], limit=2.0)
        self.assertEqual(results, [True, True, True])
        self.assertEqual(counts.raw, [4, 4, 4])

    def test_failed_move_waits_for_both_locks(self):
        # The answer "target is full" must also be read under the target's lock.
        counts, locks, _ = self.build([5, 9])
        done = threading.Event()
        results = []

        def work():
            results.append(move_vehicles_per_depot(counts, 9, 0, 1, 1, locks))
            done.set()

        locks[1].acquire()
        threading.Thread(target=work, daemon=True).start()
        self.assertFalse(done.wait(0.05), "the call did not wait for the target")
        counts[1] = 8  # This thread still holds lock 1 and makes room.
        locks[1].release()
        self.assertTrue(done.wait(5))
        self.assertEqual(results, [True])
        self.assertEqual(counts.raw, [4, 9])

    def test_other_depots_are_not_blocked(self):
        counts, locks, _ = self.build([5, 5, 5, 5])
        locks[0].acquire()
        try:
            results = run_threads(
                [lambda: move_vehicles_per_depot(counts, 9, 2, 3, 1, locks)], limit=2.0
            )
        finally:
            locks[0].release()
        self.assertEqual(results, [True])
        self.assertEqual(counts.raw, [5, 5, 4, 6])

    def test_wrong_number_of_locks(self):
        for size in (1, 3):
            with self.assertRaises(ValueError):
                move_vehicles_per_depot(
                    [1, 1], 5, 0, 1, 1, [threading.Lock() for _ in range(size)]
                )

    def test_shared_lock_object(self):
        lock = TrackedLock()
        counts = [1, 1]
        with self.assertRaises(ValueError):
            move_vehicles_per_depot(counts, 5, 0, 1, 1, [lock, lock])
        self.assertEqual(counts, [1, 1])
        self.assertIsNone(lock.owner)


class RunWhileLockedTest(unittest.TestCase):
    def test_result_and_lock_state(self):
        lock = TrackedLock()
        self.assertIs(run_while_locked(lock, lock.held_by_me), True)
        self.assertIsNone(lock.owner)
        self.assertEqual(lock.acquired, 1)

    def test_none_result(self):
        self.assertIsNone(run_while_locked(TrackedLock(), lambda: None))

    def test_exception_frees_lock_and_reaches_caller(self):
        lock = TrackedLock()
        error = KeyError("broken")

        def fail():
            raise error

        with self.assertRaises(KeyError) as caught:
            run_while_locked(lock, fail)
        self.assertIs(caught.exception, error)
        self.assertIsNone(lock.owner)

    def test_keyboard_interrupt_frees_the_lock(self):
        # KeyboardInterrupt is not an Exception, so "except Exception" misses it.
        lock = TrackedLock()

        def interrupted():
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            run_while_locked(lock, interrupted)
        self.assertIsNone(lock.owner)

    def test_failed_acquire_is_not_released(self):
        class BrokenLock:
            released = 0

            def acquire(self):
                raise OSError("cannot lock")

            def release(self):
                self.released += 1

        lock = BrokenLock()
        calls = []
        with self.assertRaises(OSError):
            run_while_locked(lock, lambda: calls.append(1))
        self.assertEqual(lock.released, 0)
        self.assertEqual(calls, [])


class ReadCountsTest(unittest.TestCase):
    def test_copy_under_lock(self):
        lock = TrackedLock()
        counts = GuardedCounts([3, 0, 7], [lock] * 3)
        self.assertEqual(read_counts(counts, lock), [3, 0, 7])
        self.assertIsNone(lock.owner)
        self.assertEqual(lock.acquired, 1)

    def test_result_is_separate(self):
        counts = [1, 2]
        seen = read_counts(counts, threading.Lock())
        counts[0] = 9
        self.assertEqual(seen, [1, 2])

    def test_empty(self):
        self.assertEqual(read_counts([], threading.Lock()), [])

    def test_total_never_changes_while_moves_run(self):
        lock = TrackedLock()
        counts = GuardedCounts([10, 10, 10], [lock] * 3)

        def mover(seed):
            rng = random.Random(seed)
            for _ in range(500):
                move_vehicles(
                    counts, 20, rng.randrange(3), rng.randrange(3), rng.randint(0, 5), lock
                )

        def reader():
            return [read_counts(counts, lock) for _ in range(500)]

        results = run_threads([lambda: mover(1), lambda: mover(2), reader])
        self.assertIsNotNone(results, "the threads hang")
        for seen in results[2]:
            self.assertEqual(sum(seen), 30)
            self.assertTrue(all(0 <= value <= 20 for value in seen))


if __name__ == "__main__":
    unittest.main()
