"""Tests for u005. They import only from the module `solution`."""
import functools
import os
import random
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from solution import (
    NO_UNIQUE,
    ConcurrentVisitorTracker,
    DurableVisitorTracker,
    FirstUnique,
    VisitorTracker,
)

TRACKERS = (VisitorTracker, ConcurrentVisitorTracker)


def on_both_trackers(test):
    """Run test(self, tracker) once with a new object of each in-memory class."""
    @functools.wraps(test)
    def run(self):
        for cls in TRACKERS:
            with self.subTest(cls=cls.__name__):
                test(self, cls())
    return run


def brute_first(history):
    """Recount the whole history for each candidate."""
    for cid in history:
        if history.count(cid) == 1:
            return cid
    return None


def drain(tracker):
    """List every one-time customer in order, by giving each head a second visit."""
    found = []
    while True:
        head = tracker.firstUniqueVisitor()
        if head is None:
            return found
        if head in found:
            raise AssertionError(f"{head} is still first after its second visit")
        found.append(head)
        tracker.visit(head)


class SlowId(int):
    """An ID that pauses while it is hashed, so that a missing lock shows up."""

    def __hash__(self):
        time.sleep(0.0002)
        return int.__hash__(self)


def run_threads(targets):
    """Start all targets together and re-raise the first error from any of them."""
    barrier = threading.Barrier(len(targets))
    errors = []

    def wrap(target):
        try:
            barrier.wait()
            target()
        except Exception as exc:  # handed to the main thread below
            errors.append(exc)

    threads = [threading.Thread(target=wrap, args=(t,), daemon=True) for t in targets]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=8)
        if t.is_alive():
            raise AssertionError("a thread did not finish, so there may be a deadlock")
    if errors:
        raise errors[0]


class BaseContract(unittest.TestCase):
    @on_both_trackers
    def test_source_example(self, t):
        for cid in (7, 3, 7):
            t.visit(cid)
        self.assertEqual(t.firstUniqueVisitor(), 3)
        t.visit(3)
        self.assertIsNone(t.firstUniqueVisitor())

    @on_both_trackers
    def test_own_example_middle_then_head(self, t):
        self.assertIsNone(t.firstUniqueVisitor())
        for cid in (1, 2, 3, 2):
            t.visit(cid)
        self.assertEqual(t.firstUniqueVisitor(), 1)
        t.visit(1)
        self.assertEqual(t.firstUniqueVisitor(), 3)
        t.visit(1)
        self.assertEqual(t.firstUniqueVisitor(), 3)

    @on_both_trackers
    def test_tail_repeats_then_a_new_customer_arrives(self, t):
        for cid in (1, 2, 2, 3, 1):
            t.visit(cid)
        self.assertEqual(t.firstUniqueVisitor(), 3)

    @on_both_trackers
    def test_many_visits_never_make_a_customer_unique_again(self, t):
        t.visit(5)
        for _ in range(12):
            t.visit(5)
            self.assertIsNone(t.firstUniqueVisitor())

    @on_both_trackers
    def test_query_does_not_change_the_answer(self, t):
        t.visit(3)
        t.visit(8)
        self.assertEqual([t.firstUniqueVisitor() for _ in range(3)], [3, 3, 3])

    @on_both_trackers
    def test_zero_and_very_large_ids(self, t):
        t.visit(0)
        t.visit(10 ** 30)
        self.assertEqual(t.firstUniqueVisitor(), 0)
        t.visit(0)
        self.assertEqual(t.firstUniqueVisitor(), 10 ** 30)

    @on_both_trackers
    def test_order_is_arrival_and_not_id_value(self, t):
        for cid in (50, 3, 99, 1, 3):
            t.visit(cid)
        self.assertEqual(drain(t), [50, 99, 1])

    @on_both_trackers
    def test_ids_that_are_multiples_of_a_power_of_two(self, t):
        # These IDs collide in any scheme that groups IDs by a small remainder.
        for cid in (0, 64, 128, 64, 192, 0):
            t.visit(cid)
        self.assertEqual(drain(t), [128, 192])

    def test_objects_do_not_share_state(self):
        for cls in TRACKERS:
            with self.subTest(cls=cls.__name__):
                a, b = cls(), cls()
                a.visit(1)
                self.assertIsNone(b.firstUniqueVisitor())
                b.visit(1)
                self.assertEqual(a.firstUniqueVisitor(), 1)

    @on_both_trackers
    def test_invalid_ids_raise_and_change_nothing(self, t):
        t.visit(1)
        for bad in (-1, -7, True, False, "1", 1.0, None):
            with self.assertRaises(ValueError):
                t.visit(bad)
            with self.assertRaises(ValueError):
                t.delete_customer(bad)
        self.assertEqual(drain(t), [1])

    @on_both_trackers
    def test_long_stream_stays_fast(self, t):
        n = 30_000
        for cid in range(n):
            t.visit(cid)
        for cid in range(n):
            self.assertEqual(t.firstUniqueVisitor(), cid)
            t.visit(cid)
        self.assertIsNone(t.firstUniqueVisitor())


class DeleteCustomer(unittest.TestCase):
    @on_both_trackers
    def test_delete_head_middle_and_tail(self, t):
        for cid in (1, 2, 3, 4, 5):
            t.visit(cid)
        self.assertIs(t.delete_customer(3), True)
        self.assertIs(t.delete_customer(1), True)
        self.assertEqual(t.firstUniqueVisitor(), 2)
        self.assertIs(t.delete_customer(5), True)
        t.visit(6)
        self.assertEqual(drain(t), [2, 4, 6])

    @on_both_trackers
    def test_neighbors_leave_in_every_order(self, t):
        for cid in (1, 2, 3, 4):
            t.visit(cid)
        t.visit(2)
        t.delete_customer(3)
        t.visit(4)
        t.visit(5)
        self.assertEqual(drain(t), [1, 5])

    @on_both_trackers
    def test_delete_unknown_or_twice(self, t):
        self.assertIs(t.delete_customer(9), False)
        t.visit(9)
        self.assertIs(t.delete_customer(9), True)
        self.assertIs(t.delete_customer(9), False)
        self.assertIsNone(t.firstUniqueVisitor())

    @on_both_trackers
    def test_deleted_one_time_customer_returns_at_the_end(self, t):
        t.visit(1)
        t.visit(2)
        t.delete_customer(1)
        t.visit(1)
        self.assertEqual(drain(t), [2, 1])

    @on_both_trackers
    def test_deleted_repeat_customer_starts_again(self, t):
        for cid in (1, 1, 2):
            t.visit(cid)
        self.assertIs(t.delete_customer(1), True)
        t.visit(1)
        self.assertEqual(drain(t), [2, 1])

    def test_random_calls_match_brute_force(self):
        rng = random.Random(5)
        for trial in range(250):
            ids = rng.choice((2, 5, 20, 60))
            steps = [(rng.randrange(ids), rng.random() < 0.2) for _ in range(rng.randrange(1, 60))]
            for cls in TRACKERS:
                with self.subTest(cls=cls.__name__, trial=trial):
                    t, history = cls(), []
                    for cid, delete in steps:
                        if delete:
                            self.assertIs(t.delete_customer(cid), cid in history)
                            history = [c for c in history if c != cid]
                        else:
                            t.visit(cid)
                            history.append(cid)
                        self.assertEqual(t.firstUniqueVisitor(), brute_first(history))
                    self.assertEqual(drain(t), [c for c in history if history.count(c) == 1])


class QueueVariant(unittest.TestCase):
    def test_source_sequence(self):
        self.assertEqual(NO_UNIQUE, -1)
        q = FirstUnique([2, 3, 5])
        self.assertEqual(q.showFirstUnique(), 2)
        q.add(5)
        self.assertEqual(q.showFirstUnique(), 2)
        q.add(2)
        self.assertEqual(q.showFirstUnique(), 3)
        q.add(3)
        self.assertEqual(q.showFirstUnique(), -1)

    def test_repeats_inside_the_starting_queue(self):
        nums = [7, 7, 7, 4, 9, 4]
        q = FirstUnique(nums)
        self.assertEqual(q.showFirstUnique(), 9)
        q.add(9)
        self.assertEqual(q.showFirstUnique(), -1)
        self.assertEqual(nums, [7, 7, 7, 4, 9, 4])

    def test_empty_start(self):
        q = FirstUnique([])
        self.assertEqual(q.showFirstUnique(), -1)
        q.add(1)
        self.assertEqual(q.showFirstUnique(), 1)

    def test_invalid_values(self):
        for bad in (0, -1, True, "3", None):
            with self.assertRaises(ValueError):
                FirstUnique([1, bad])
            q = FirstUnique([1])
            with self.assertRaises(ValueError):
                q.add(bad)
            self.assertEqual(q.showFirstUnique(), 1)

    def test_largest_reported_size(self):
        q = FirstUnique(range(1, 100_001))
        for value in range(1, 25_001):
            self.assertEqual(q.showFirstUnique(), value)
            q.add(value)
        self.assertEqual(q.showFirstUnique(), 25_001)

    def test_random_queues_match_brute_force(self):
        rng = random.Random(1429)
        for _ in range(200):
            queue = [rng.randint(1, 12) for _ in range(rng.randrange(0, 12))]
            q = FirstUnique(queue)
            for _ in range(12):
                expected = brute_first(queue)
                self.assertEqual(q.showFirstUnique(), -1 if expected is None else expected)
                queue.append(rng.randint(1, 12))
                q.add(queue[-1])


class ConcurrentCalls(unittest.TestCase):
    def test_two_threads_visiting_with_the_same_ids(self):
        t = ConcurrentVisitorTracker()

        def visit_all():
            for cid in range(100):
                t.visit(SlowId(cid))

        run_threads([visit_all, visit_all])
        self.assertEqual(drain(t), [])

    def test_one_time_customers_keep_each_threads_own_order(self):
        t = ConcurrentVisitorTracker()
        shared = list(range(1000, 1040))
        own = [[k * 100 + i for i in range(40)] for k in range(4)]

        def worker(mine):
            def run():
                for a, b in zip(mine, shared):
                    t.visit(SlowId(a))
                    t.visit(SlowId(b))
            return run

        run_threads([worker(m) for m in own])
        result = drain(t)
        self.assertEqual(sorted(result), sorted(c for m in own for c in m))
        for mine in own:
            members = set(mine)
            self.assertEqual([c for c in result if c in members], mine)

    def test_readers_never_go_back_to_a_repeat_customer(self):
        t = ConcurrentVisitorTracker()
        n = 1500
        for cid in range(n):
            t.visit(cid)

        def writer():
            for cid in range(n):
                t.visit(cid)

        def reader():
            last = 0
            while last != n:
                head = t.firstUniqueVisitor()
                head = n if head is None else head
                if head < last:
                    raise AssertionError(f"{head} came back after {last}")
                last = head

        run_threads([writer, reader, reader])
        self.assertIsNone(t.firstUniqueVisitor())


class Durable(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = self.root / "data"
        self.folder.mkdir()

    def open(self, folder=None):
        t = DurableVisitorTracker(folder or self.folder)
        self.addCleanup(t.close)
        return t

    def order(self, folder=None):
        """List the one-time customers that a reopened copy of the folder reports."""
        copy = Path(tempfile.mkdtemp(dir=self.root)) / "copy"
        shutil.copytree(folder or self.folder, copy)
        t = self.open(copy)
        found = []
        while (head := t.firstUniqueVisitor()) is not None:
            found.append(head)
            self.assertIs(t.visit(head, 10 ** 9 + len(found)), True)
        return found

    def test_state_survives_without_a_close(self):
        t = self.open()
        for number, cid in enumerate((7, 3, 7, 5)):
            self.assertIs(t.visit(cid, number), True)
        self.assertEqual(t.firstUniqueVisitor(), 3)
        self.assertEqual(self.order(), [3, 5])

    def test_repeated_event_counts_once(self):
        t = self.open()
        self.assertIs(t.visit(4, 0), True)
        self.assertIs(t.visit(4, 0), False)
        self.assertEqual(t.firstUniqueVisitor(), 4)
        t.close()
        t = self.open()
        self.assertIs(t.visit(4, 0), False)
        self.assertEqual(t.firstUniqueVisitor(), 4)
        self.assertIs(t.visit(4, 6), True)          # gaps in the numbers are fine
        self.assertIs(t.delete_customer(4, 6), False)
        self.assertIsNone(t.firstUniqueVisitor())

    def test_delete_survives(self):
        t = self.open()
        for number, cid in enumerate((1, 1, 2)):
            t.visit(cid, number)
        self.assertIs(t.delete_customer(1, 3), True)
        self.assertIs(t.delete_customer(99, 4), True)   # a new event, with nothing to forget
        t.visit(1, 5)
        self.assertEqual(self.order(), [2, 1])

    def test_invalid_input_changes_nothing(self):
        t = self.open()
        t.visit(1, 0)
        for bad in (-1, True, "2", None):
            with self.assertRaises(ValueError):
                t.visit(bad, 1)
            with self.assertRaises(ValueError):
                t.visit(2, bad)
        self.assertIs(t.visit(2, 1), True)
        self.assertEqual(self.order(), [1, 2])

    def test_compact_shrinks_and_keeps_every_answer(self):
        t = self.open()
        cids = [8, 6, 9] + [i % 3 for i in range(300)] + [6]
        for number, cid in enumerate(cids):
            t.visit(cid, number)
        before = sum(f.stat().st_size for f in self.folder.iterdir())
        t.compact()
        after = sum(f.stat().st_size for f in self.folder.iterdir())
        self.assertLess(after, before / 5)
        self.assertEqual(t.firstUniqueVisitor(), 8)
        self.assertEqual(self.order(), [8, 9])
        self.assertIs(t.visit(8, len(cids) - 1), False)
        self.assertIs(t.visit(8, len(cids)), True)
        self.assertIs(t.visit(0, len(cids) + 1), True)  # still a repeat customer
        self.assertEqual(self.order(), [9])
        t.compact()
        self.assertEqual(self.order(), [9])

    def test_cut_final_record(self):
        t = self.open()
        t.visit(1, 0)
        t.visit(2, 1)
        sizes = {f.name: f.stat().st_size for f in self.folder.iterdir()}
        t.visit(1, 2)
        t.close()
        grown = [f for f in self.folder.iterdir() if f.stat().st_size > sizes.get(f.name, 0)]
        for path in grown:
            full, old = path.read_bytes(), sizes.get(path.name, 0)
            for size in range(old, len(full)):
                path.write_bytes(full[:size])
                t = self.open()
                self.assertEqual(t.firstUniqueVisitor(), 1)
                self.assertIs(t.visit(1, 2), True)      # the sender tries again
                self.assertEqual(t.firstUniqueVisitor(), 2)
                t.close()
                self.assertEqual(self.order(), [2])

    def test_failed_write_leaves_a_usable_object(self):
        t = self.open()
        t.visit(1, 0)
        with mock.patch("os.fsync", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                t.visit(1, 1)
        self.assertEqual(t.firstUniqueVisitor(), 1)
        t.visit(2, 2)
        self.assertEqual(self.order(), [1, 2])

    def test_failed_write_then_restart_counts_the_event_once(self):
        t = self.open()
        t.visit(1, 0)
        t.visit(2, 1)
        with mock.patch("os.fsync", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                t.visit(1, 2)
        t.close()
        t = self.open()
        t.visit(1, 2)       # new or repeated, depending on what reached the disk
        self.assertEqual(self.order(), [2])

    def test_compact_keeps_arrival_order_after_a_delete(self):
        t = self.open()
        for number, cid in enumerate((9, 4, 7)):
            t.visit(cid, number)
        t.delete_customer(9, 3)
        t.visit(9, 4)
        t.compact()
        self.assertEqual(self.order(), [4, 7, 9])

    def test_crash_at_each_step_of_compact(self):
        real = os.fsync
        for fail_at in range(1, 4):
            with self.subTest(fail_at=fail_at):
                folder = self.root / f"crash{fail_at}"
                folder.mkdir()
                t = self.open(folder)
                for number, cid in enumerate((5, 6, 5, 7)):
                    t.visit(cid, number)
                t.compact()
                t.visit(6, 4)
                t.visit(8, 5)
                calls = [0]

                def fsync(handle):
                    calls[0] += 1
                    if calls[0] == fail_at:
                        raise OSError("crash")
                    real(handle)

                with mock.patch("os.fsync", fsync):
                    with self.assertRaises(OSError):
                        t.compact()
                self.assertEqual(self.order(folder), [7, 8])

    def test_random_restarts_match_brute_force(self):
        rng = random.Random(77)
        for trial in range(15):
            folder = self.root / f"random{trial}"
            folder.mkdir()
            t, history = self.open(folder), []
            for number in range(40):
                cid, roll = rng.randrange(12), rng.random()
                if roll < 0.15:
                    t.delete_customer(cid, number)
                    history = [c for c in history if c != cid]
                else:
                    t.visit(cid, number)
                    history.append(cid)
                if rng.random() < 0.1:
                    t.compact()
                if rng.random() < 0.2:
                    t.close()
                    t = self.open(folder)
                self.assertEqual(t.firstUniqueVisitor(), brute_first(history))


if __name__ == "__main__":
    unittest.main()
