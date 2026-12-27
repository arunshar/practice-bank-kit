"""Tests for d016. They import only from the module `solution`."""
import functools
import random
import threading
import time
import unittest

from solution import (
    NO_UNIQUE,
    FirstUniqueRestaurant,
    LowContentionFirstUnique,
    ReclaimableFirstUnique,
    ThreadSafeFirstUnique,
)

ALL_CLASSES = (FirstUniqueRestaurant, ThreadSafeFirstUnique,
               LowContentionFirstUnique, ReclaimableFirstUnique)
SHARED_CLASSES = (ThreadSafeFirstUnique, LowContentionFirstUnique)


def on_every_class(test):
    """Run test(self, stream) once with a new object of each class."""
    @functools.wraps(test)
    def run(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                test(self, cls())
    return run


def brute_first_unique(history):
    """Recount the whole history for each candidate."""
    for rid in history:
        if history.count(rid) == 1:
            return rid
    return -1


def drain(stream):
    """List every unique ID in order, by giving each head a second order."""
    found = []
    while True:
        head = stream.showFirstUnique()
        if head == -1:
            return found
        if head in found:
            raise AssertionError(f"{head} is still first after its second order")
        found.append(head)
        stream.add(head)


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


class SequentialContract(unittest.TestCase):
    def test_sentinel_value(self):
        self.assertEqual(NO_UNIQUE, -1)

    @on_every_class
    def test_example_1(self, s):
        self.assertEqual(s.showFirstUnique(), -1)
        s.add(7)
        s.add(4)
        self.assertEqual(s.showFirstUnique(), 7)
        s.add(7)
        self.assertEqual(s.showFirstUnique(), 4)
        s.add(4)
        self.assertEqual(s.showFirstUnique(), -1)
        s.add(7)
        self.assertEqual(s.showFirstUnique(), -1)
        s.add(9)
        self.assertEqual(s.showFirstUnique(), 9)

    @on_every_class
    def test_example_2_middle_then_head(self, s):
        for rid in (1, 2, 3, 2):
            s.add(rid)
        self.assertEqual(s.showFirstUnique(), 1)
        s.add(1)
        self.assertEqual(s.showFirstUnique(), 3)

    @on_every_class
    def test_tail_repeats_then_a_new_id_arrives(self, s):
        for rid in (1, 2, 2, 3, 1):
            s.add(rid)
        self.assertEqual(s.showFirstUnique(), 3)

    @on_every_class
    def test_many_orders_never_make_an_id_unique_again(self, s):
        s.add(5)
        for _ in range(12):
            s.add(5)
            self.assertEqual(s.showFirstUnique(), -1)

    @on_every_class
    def test_show_does_not_change_the_answer(self, s):
        s.add(3)
        s.add(8)
        self.assertEqual([s.showFirstUnique() for _ in range(3)], [3, 3, 3])

    @on_every_class
    def test_zero_and_very_large_ids(self, s):
        s.add(0)
        s.add(10 ** 30)
        self.assertEqual(s.showFirstUnique(), 0)
        s.add(0)
        self.assertEqual(s.showFirstUnique(), 10 ** 30)

    @on_every_class
    def test_order_is_arrival_and_not_id_value(self, s):
        for rid in (50, 3, 99, 1, 3):
            s.add(rid)
        self.assertEqual(drain(s), [50, 99, 1])

    @on_every_class
    def test_neighbors_leave_the_middle_in_either_order(self, s):
        for rid in (1, 2, 3, 4, 3, 2, 5):
            s.add(rid)
        self.assertEqual(drain(s), [1, 4, 5])

    @on_every_class
    def test_ids_that_are_multiples_of_a_power_of_two(self, s):
        # These IDs collide in any scheme that groups IDs by a small remainder.
        for rid in (0, 64, 128, 64, 192, 0):
            s.add(rid)
        self.assertEqual(drain(s), [128, 192])

    def test_objects_do_not_share_state(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                a, b = cls(), cls()
                a.add(1)
                self.assertEqual(b.showFirstUnique(), -1)
                b.add(1)
                self.assertEqual(a.showFirstUnique(), 1)

    @on_every_class
    def test_invalid_ids_raise_and_change_nothing(self, s):
        s.add(1)
        for bad in (-1, -7, True, False, "1", 1.0, None):
            with self.assertRaises(ValueError):
                s.add(bad)
        self.assertEqual(s.showFirstUnique(), 1)
        self.assertEqual(drain(s), [1])

    def test_random_streams_match_brute_force(self):
        rng = random.Random(16)
        for trial in range(250):
            ids = rng.choice((2, 5, 20, 60))
            show_rate = rng.choice((0.1, 0.5, 1.0))
            steps = [(rng.randrange(ids), rng.random() < show_rate)
                     for _ in range(rng.randrange(1, 60))]
            for cls in ALL_CLASSES:
                with self.subTest(cls=cls.__name__, trial=trial):
                    s, history = cls(), []
                    for rid, show in steps:
                        s.add(rid)
                        history.append(rid)
                        if show:
                            self.assertEqual(s.showFirstUnique(), brute_first_unique(history),
                                             history)
                    self.assertEqual(drain(s), [r for r in history if history.count(r) == 1])

    @on_every_class
    def test_long_stream_stays_fast(self, s):
        n = 60_000
        for rid in range(n):
            s.add(rid)
        for rid in range(n):
            self.assertEqual(s.showFirstUnique(), rid)
            s.add(rid)
        self.assertEqual(s.showFirstUnique(), -1)


class ConcurrentCalls(unittest.TestCase):
    def test_two_threads_adding_the_same_ids_leave_none_unique(self):
        for cls in SHARED_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()

                def add_all():
                    for rid in range(60):
                        s.add(SlowId(rid))

                run_threads([add_all, add_all])
                self.assertEqual(drain(s), [])

    def test_unique_ids_survive_in_each_threads_own_order(self):
        for cls in SHARED_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()
                shared = list(range(1000, 1040))
                own = [[t * 100 + i for i in range(40)] for t in range(4)]

                def worker(mine):
                    def run():
                        for a, b in zip(mine, shared):
                            s.add(SlowId(a))
                            s.add(SlowId(b))
                    return run

                run_threads([worker(m) for m in own])
                result = drain(s)
                self.assertEqual(sorted(result), sorted(r for m in own for r in m))
                for mine in own:
                    members = set(mine)
                    self.assertEqual([r for r in result if r in members], mine)

    def test_readers_see_a_stable_head_while_others_repeat(self):
        for cls in SHARED_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()
                s.add(0)

                def writer():
                    for rid in range(1, 1500):
                        s.add(rid)

                def reader():
                    for _ in range(1500):
                        if s.showFirstUnique() != 0:
                            raise AssertionError("the head changed without a second order")

                run_threads([writer, writer, reader, reader])
                self.assertEqual(drain(s), [0])

    def test_readers_never_go_back_to_a_repeated_id(self):
        for cls in SHARED_CLASSES:
            with self.subTest(cls=cls.__name__):
                s = cls()
                n = 1500
                for rid in range(n):
                    s.add(rid)

                def writer():
                    for rid in range(n):
                        s.add(rid)

                def reader():
                    last = 0
                    while last != n:
                        head = s.showFirstUnique()
                        head = n if head == -1 else head
                        if head < last:
                            raise AssertionError(f"{head} came back after {last}")
                        last = head

                run_threads([writer, reader, reader, reader])
                self.assertEqual(s.showFirstUnique(), -1)


class RetireRecords(unittest.TestCase):
    def test_retire_frees_only_repeated_restaurants(self):
        s = ReclaimableFirstUnique()
        for rid in (1, 2, 1, 3):
            s.add(rid)
        self.assertEqual(s.records_held(), 3)
        self.assertIs(s.retire(1), True)
        self.assertEqual(s.records_held(), 2)
        self.assertIs(s.retire(1), False)       # it is already gone
        self.assertIs(s.retire(2), False)       # it is still a correct answer
        self.assertIs(s.retire(77), False)      # it was never seen
        self.assertEqual(s.records_held(), 2)
        self.assertEqual(drain(s), [2, 3])

    def test_records_stay_small_when_every_id_is_retired(self):
        s = ReclaimableFirstUnique()
        for rid in range(1000):
            s.add(rid)
            s.add(rid)
            self.assertIs(s.retire(rid), True)
            self.assertEqual(s.records_held(), 0)
        self.assertEqual(s.showFirstUnique(), -1)

    def test_repeats_do_not_add_records(self):
        s = ReclaimableFirstUnique()
        for _ in range(500):
            s.add(4)
        self.assertEqual(s.records_held(), 1)

    def test_broken_promise_counts_as_a_first_order(self):
        s = ReclaimableFirstUnique()
        s.add(6)
        s.add(6)
        s.retire(6)
        s.add(6)
        self.assertEqual(s.showFirstUnique(), 6)

    def test_a_returning_id_joins_at_the_end(self):
        s = ReclaimableFirstUnique()
        for rid in (6, 7, 6):
            s.add(rid)
        self.assertIs(s.retire(6), True)
        s.add(6)
        self.assertEqual(s.records_held(), 2)
        self.assertEqual(drain(s), [7, 6])

    def test_retire_rejects_invalid_ids(self):
        s = ReclaimableFirstUnique()
        for bad in (-1, True, "1", None):
            with self.assertRaises(ValueError):
                s.retire(bad)


if __name__ == "__main__":
    unittest.main()
