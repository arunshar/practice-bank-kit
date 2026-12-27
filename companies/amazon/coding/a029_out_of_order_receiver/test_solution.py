import random
import time
import tracemalloc
import unittest
from itertools import permutations

from solution import PackageReceiver, SparsePackageReceiver


def brute_state(arrived):
    """Return (prefix_end, missing, largest) straight from the definitions."""
    largest = max(arrived, default=-1)
    prefix_end = -1
    while prefix_end + 1 in arrived:
        prefix_end += 1
    missing = [i for i in range(largest) if i not in arrived]
    return prefix_end, missing, largest


def brute_ranges(missing):
    """Group a sorted list of ids into maximal inclusive ranges."""
    ranges = []
    for i in missing:
        if ranges and ranges[-1][1] + 1 == i:
            ranges[-1] = (ranges[-1][0], i)
        else:
            ranges.append((i, i))
    return ranges


def feed(receiver, ids):
    for package_id in ids:
        receiver.receive_package(package_id)
    return receiver


class SharedBehavior:
    """Tests that both classes must pass. Subclasses set make."""

    make = None

    def test_source_example(self):
        receiver = feed(self.make(), [0, 1, 2, 3, 100])
        self.assertEqual(receiver.query(), (3, list(range(4, 100))))

    def test_mixed_calls_example(self):
        receiver = self.make()
        steps = [
            (2, (-1, [0, 1])),
            (0, (0, [1])),
            (5, (0, [1, 3, 4])),
            (1, (2, [3, 4])),
        ]
        for package_id, expected in steps:
            receiver.receive_package(package_id)
            self.assertEqual(receiver.query(), expected)

    def test_empty_state(self):
        self.assertEqual(self.make().query(), (-1, []))

    def test_receive_returns_none(self):
        self.assertIsNone(self.make().receive_package(0))

    def test_only_id_zero(self):
        self.assertEqual(feed(self.make(), [0]).query(), (0, []))

    def test_first_arrival_above_zero(self):
        self.assertEqual(feed(self.make(), [1]).query(), (-1, [0]))
        self.assertEqual(feed(self.make(), [4]).query(), (-1, [0, 1, 2, 3]))

    def test_duplicates_have_no_effect(self):
        # Repeat an id in the prefix, at its end, inside a later run and at the top.
        receiver = feed(self.make(), [0, 1, 2, 5, 6, 7])
        for package_id in [0, 1, 2, 5, 6, 7, 7]:
            receiver.receive_package(package_id)
            self.assertEqual(receiver.query(), (2, [3, 4]))
        receiver.receive_package(3)
        receiver.receive_package(3)
        self.assertEqual(receiver.query(), (3, [4]))

    def test_filling_first_gap_jumps_over_waiting_ids(self):
        receiver = feed(self.make(), [0, 2, 3, 4, 6])
        self.assertEqual(receiver.query(), (0, [1, 5]))
        receiver.receive_package(1)
        self.assertEqual(receiver.query(), (4, [5]))
        receiver.receive_package(5)
        self.assertEqual(receiver.query(), (6, []))

    def test_filling_a_later_gap_keeps_the_prefix(self):
        receiver = feed(self.make(), [0, 3, 5])
        receiver.receive_package(4)
        self.assertEqual(receiver.query(), (0, [1, 2]))

    def test_in_order_and_reverse_order(self):
        self.assertEqual(feed(self.make(), range(50)).query(), (49, []))
        receiver = self.make()
        for package_id in range(49, 0, -1):
            receiver.receive_package(package_id)
            self.assertEqual(receiver.query(), (-1, list(range(package_id))))
        receiver.receive_package(0)
        self.assertEqual(receiver.query(), (49, []))

    def test_invalid_ids_raise_and_change_nothing(self):
        receiver = feed(self.make(), [0, 3])
        for bad in [-1, -100, True, False, 1.0, "1", None]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    receiver.receive_package(bad)
                self.assertEqual(receiver.query(), (0, [1, 2]))

    def test_caller_can_change_the_returned_list(self):
        receiver = feed(self.make(), [0, 3])
        receiver.query()[1].clear()
        self.assertEqual(receiver.query(), (0, [1, 2]))

    def test_receivers_do_not_share_state(self):
        feed(self.make(), [0, 1, 5])
        self.assertEqual(self.make().query(), (-1, []))

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(400):
            top = rng.randint(1, 25)
            receiver, arrived = self.make(), set()
            for _ in range(rng.randint(1, 40)):
                package_id = rng.randint(0, top)
                receiver.receive_package(package_id)
                arrived.add(package_id)
                prefix_end, missing, _ = brute_state(arrived)
                self.assertEqual(receiver.query(), (prefix_end, missing))

    def test_large_shuffled_stream(self):
        ids = list(range(200_000))
        random.Random(7).shuffle(ids)
        ids.remove(150_000)
        receiver = feed(self.make(), ids)
        self.assertEqual(receiver.query(), (149_999, [150_000]))

    def test_query_does_not_rescan_the_prefix(self):
        receiver = feed(self.make(), range(200_000))
        started = time.perf_counter()
        for _ in range(2_000):
            receiver.query()
        self.assertLess(time.perf_counter() - started, 3)


class PackageReceiverTest(SharedBehavior, unittest.TestCase):
    make = PackageReceiver

    def test_largest_variant(self):
        receiver = self.make()
        self.assertEqual(receiver.query_with_largest(), (-1, []))
        feed(receiver, [0, 1, 2, 3, 100])
        self.assertEqual(receiver.query_with_largest(), (100, list(range(4, 100))))
        receiver.receive_package(50)  # A smaller id must not lower the maximum.
        self.assertEqual(receiver.query_with_largest()[0], 100)

    def test_largest_variant_without_gaps(self):
        receiver = feed(self.make(), [1, 0, 2])
        self.assertEqual(receiver.query_with_largest(), (2, []))

    def test_largest_variant_random(self):
        rng = random.Random(290)
        for _ in range(200):
            ids = [rng.randint(0, 30) for _ in range(rng.randint(0, 25))]
            _, missing, largest = brute_state(set(ids))
            receiver = feed(self.make(), ids)
            self.assertEqual(receiver.query_with_largest(), (largest, missing))


class SparsePackageReceiverTest(SharedBehavior, unittest.TestCase):
    make = SparsePackageReceiver

    def test_ranges_examples(self):
        self.assertEqual(self.make().missing_ranges(), [])
        self.assertEqual(feed(self.make(), [0]).missing_ranges(), [])
        self.assertEqual(feed(self.make(), [1]).missing_ranges(), [(0, 0)])
        receiver = feed(self.make(), [0, 1, 2, 3, 100])
        self.assertEqual(receiver.missing_ranges(), [(4, 99)])

    def test_ranges_split_shrink_and_vanish(self):
        receiver = feed(self.make(), [0, 10])
        steps = [
            (5, [(1, 4), (6, 9)]),
            (1, [(2, 4), (6, 9)]),
            (9, [(2, 4), (6, 8)]),
            (7, [(2, 4), (6, 6), (8, 8)]),
            (6, [(2, 4), (8, 8)]),
            (8, [(2, 4)]),
        ]
        for package_id, expected in steps:
            receiver.receive_package(package_id)
            self.assertEqual(receiver.missing_ranges(), expected)

    def test_huge_ids(self):
        top = 10**18
        receiver = feed(self.make(), [top, 0, top // 2])
        self.assertEqual(
            receiver.missing_ranges(),
            [(1, top // 2 - 1), (top // 2 + 1, top - 1)],
        )

    def test_random_ranges_against_brute_force(self):
        rng = random.Random(2900)
        for _ in range(400):
            ids = [rng.randint(0, 40) for _ in range(rng.randint(0, 40))]
            _, missing, _ = brute_state(set(ids))
            receiver = feed(self.make(), ids)
            self.assertEqual(receiver.missing_ranges(), brute_ranges(missing))

    def test_memory_stays_flat_for_in_order_arrivals(self):
        receiver = self.make()
        tracemalloc.start()
        try:
            feed(receiver, range(50_000))
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 100_000)  # Storing every id would take far more.
        self.assertEqual(receiver.query(), (49_999, []))

    def test_query_does_not_scan_received_ids_after_the_gap(self):
        # Id 0 is missing and 200,000 later ids have arrived.
        receiver = feed(self.make(), range(1, 200_001))
        started = time.perf_counter()
        for _ in range(2_000):
            answer = receiver.query()
        self.assertLess(time.perf_counter() - started, 3)
        self.assertEqual(answer, (-1, [0]))


class AdversarialShared:
    """Harder orders that both classes must handle."""

    make = None

    def test_every_order_of_a_small_set(self):
        for ids in permutations([0, 1, 3, 4, 6]):
            receiver, arrived = self.make(), set()
            for package_id in ids:
                receiver.receive_package(package_id)
                arrived.add(package_id)
                self.assertEqual(receiver.query(), brute_state(arrived)[:2])

    def test_whole_stream_sent_twice(self):
        # The second copy reaches ids at every place in a run, including both ends.
        receiver = feed(self.make(), [0, 1, 2, 4, 5, 6, 9])
        before = receiver.query()
        for package_id in [9, 6, 5, 4, 2, 1, 0]:
            receiver.receive_package(package_id)
            self.assertEqual(receiver.query(), before)

    def test_every_second_id_then_the_rest(self):
        receiver = feed(self.make(), range(0, 2_001, 2))
        self.assertEqual(receiver.query(), (0, list(range(1, 2_000, 2))))
        for package_id in range(1_999, 1, -2):
            receiver.receive_package(package_id)
        self.assertEqual(receiver.query(), (0, [1]))
        receiver.receive_package(1)
        self.assertEqual(receiver.query(), (2_000, []))


class AdversarialPackageReceiverTest(AdversarialShared, unittest.TestCase):
    make = PackageReceiver


class AdversarialSparseReceiverTest(AdversarialShared, unittest.TestCase):
    make = SparsePackageReceiver

    def test_neighbors_of_a_huge_id(self):
        # Floats cannot tell these ids apart, so any float arithmetic would fail.
        top = 10**18
        receiver = feed(self.make(), [top, top - 2, 0])
        self.assertEqual(receiver.missing_ranges(), [(1, top - 3), (top - 1, top - 1)])
        receiver.receive_package(top - 1)
        self.assertEqual(receiver.missing_ranges(), [(1, top - 3)])

    def test_caller_can_change_the_returned_ranges(self):
        receiver = feed(self.make(), [0, 3])
        receiver.missing_ranges().clear()
        self.assertEqual(receiver.missing_ranges(), [(1, 2)])


if __name__ == "__main__":
    unittest.main()
