"""Tests for s048. The reference model keeps one cell per unit."""

import random
import time
import tracemalloc
import unittest

from solution import FastPool, MemoryPool, PowerOfTwoPool, SmallestFitPool

RUN_POOLS = (MemoryPool, SmallestFitPool, FastPool)
ALL_POOLS = RUN_POOLS + (PowerOfTwoPool,)


class CellModel:
    """Brute force: cells[i] is True when unit i is reserved."""

    def __init__(self, n):
        self.cells = [False] * n
        self.live = {}

    def runs(self):
        found, start = [], None
        for i, used in enumerate(self.cells + [True]):
            if not used and start is None:
                start = i
            elif used and start is not None:
                found.append((start, i - start))
                start = None
        return found

    def is_free_piece(self, offset, length):
        end = offset + length
        return end <= len(self.cells) and not any(self.cells[offset:end])

    def pieces(self):
        """Largest free power-of-two pieces, as (length, offset)."""
        found, length = [], 1
        while length <= len(self.cells):
            for offset in range(0, len(self.cells), length):
                parent = offset - offset % (2 * length)
                if self.is_free_piece(offset, length) and not self.is_free_piece(
                    parent, 2 * length
                ):
                    found.append((length, offset))
            length *= 2
        return found

    def reserve(self, offset, size):
        assert self.is_free_piece(offset, size), "overlap or out of range"
        self.cells[offset:offset + size] = [True] * size
        self.live[offset] = size

    def release(self, offset):
        size = self.live.pop(offset)
        self.cells[offset:offset + size] = [False] * size
        return size


def rounded(size):
    power = 1
    while power < size:
        power *= 2
    return power


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        for make in (MemoryPool, SmallestFitPool):
            with self.subTest(make.__name__):
                pool = make(10)
                self.assertEqual([pool.allocate(s) for s in (4, 3, 3)], [0, 4, 7])
                self.assertEqual(pool.free_runs(), [])
                self.assertIsNone(pool.allocate(1))
                self.assertEqual(pool.free(0), 4)
                self.assertEqual(pool.free(7), 3)
                self.assertEqual(pool.free_runs(), [(0, 4), (7, 3)])
                self.assertIsNone(pool.allocate(5))
                self.assertEqual(pool.free_runs(), [(0, 4), (7, 3)])
                self.assertEqual(pool.free(4), 3)
                self.assertEqual(pool.free_runs(), [(0, 10)])
                self.assertEqual(pool.allocate(10), 0)

    def test_example_2(self):
        pool = MemoryPool(6)
        self.assertEqual(pool.allocate(2), 0)
        self.assertEqual(pool.free_runs(), [(2, 4)])
        self.assertEqual(pool.allocate(1), 2)
        self.assertEqual(pool.free_runs(), [(3, 3)])
        self.assertEqual(pool.free(0), 2)
        self.assertEqual(pool.free_runs(), [(0, 2), (3, 3)])
        self.assertEqual(pool.allocate(1), 0)
        with self.assertRaises(ValueError):
            pool.free(1)
        self.assertEqual(pool.free_runs(), [(1, 1), (3, 3)])

    def test_shortest_run_example(self):
        pool = SmallestFitPool(10)
        self.assertEqual([pool.allocate(s) for s in (4, 1, 2, 1, 2)], [0, 4, 5, 7, 8])
        for offset in (0, 5, 8):
            pool.free(offset)
        self.assertEqual(pool.free_runs(), [(0, 4), (5, 2), (8, 2)])
        self.assertEqual(pool.allocate(2), 5)
        self.assertEqual(pool.allocate(4), 0)

    def test_power_of_two_examples(self):
        pool = PowerOfTwoPool(8)
        self.assertEqual([pool.allocate(s) for s in (3, 1, 2, 2)], [0, 4, 6, None])
        self.assertEqual([pool.free(o) for o in (0, 4, 6)], [4, 1, 2])
        self.assertEqual(pool.allocate(8), 0)
        self.assertIsNone(PowerOfTwoPool(6).allocate(5))


class StrategyTests(unittest.TestCase):
    """Neither lowest offset nor shortest run is better on every input."""

    def test_shortest_run_wins(self):
        outcome = {}
        for make in (MemoryPool, SmallestFitPool):
            pool = make(10)
            for size in (4, 1, 2, 1, 2):
                pool.allocate(size)
            pool.free(0)
            pool.free(5)
            outcome[make] = [pool.allocate(2), pool.allocate(4)]
        self.assertEqual(outcome[MemoryPool], [0, None])
        self.assertEqual(outcome[SmallestFitPool], [5, 0])

    def test_lowest_offset_wins(self):
        outcome = {}
        for make in (MemoryPool, SmallestFitPool):
            pool = make(10)
            for size in (5, 1, 4):
                pool.allocate(size)
            pool.free(0)
            pool.free(6)
            outcome[make] = [pool.allocate(size) for size in (3, 2, 4)]
        self.assertEqual(outcome[MemoryPool], [0, 3, 6])
        self.assertEqual(outcome[SmallestFitPool], [6, 0, None])


class EdgeTests(unittest.TestCase):
    def test_empty_pool_and_oversized_request(self):
        for make in ALL_POOLS:
            with self.subTest(make.__name__):
                self.assertIsNone(make(0).allocate(1))
                pool = make(4)
                self.assertIsNone(pool.allocate(5))
                self.assertEqual(pool.allocate(4), 0)

    def test_joins_in_every_release_order(self):
        for make in RUN_POOLS:
            for order in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
                with self.subTest(make.__name__, order=order):
                    pool = make(3)
                    for _ in range(3):
                        pool.allocate(1)
                    for offset in order:
                        self.assertEqual(pool.free(offset), 1)
                    self.assertEqual(pool.free_runs(), [(0, 3)])
                    self.assertEqual(pool.allocate(3), 0)

    def test_touching_regions_stay_separate(self):
        for make in RUN_POOLS:
            with self.subTest(make.__name__):
                pool = make(4)
                pool.allocate(2)
                pool.allocate(2)
                self.assertEqual(pool.free(0), 2)
                self.assertEqual(pool.free_runs(), [(0, 2)])

    def test_bad_release_changes_nothing(self):
        for make in ALL_POOLS:
            pool = make(8)
            pool.allocate(4)
            pool.allocate(4)
            pool.free(4)
            for bad in (4, 1, 8, -1, -8, None, True, 0.0, "0"):
                with self.subTest(make.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        pool.free(bad)
            self.assertIsNone(pool.allocate(5))
            self.assertEqual(pool.allocate(4), 4)

    def test_bad_sizes(self):
        for make in ALL_POOLS:
            pool = make(4)
            for bad in (0, -1, None, True, 1.0, "1"):
                with self.subTest(make.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        pool.allocate(bad)
                    if bad != 0:
                        with self.assertRaises(ValueError):
                            make(bad)
            self.assertEqual(pool.allocate(4), 0)

    def test_fast_pool_finds_the_only_fit_in_a_crowded_group(self):
        # Many free runs of length 4 and one last run of length 7.
        pool = FastPool(40 * 5 + 7)
        offsets = []
        for _ in range(40):
            offsets.append(pool.allocate(4))
            pool.allocate(1)
        last = pool.allocate(7)
        for offset in offsets + [last]:
            pool.free(offset)
        self.assertIsNone(pool.allocate(8))
        self.assertEqual(pool.allocate(6), last)

    def test_fast_pool_finds_the_only_fit_at_every_position(self):
        # One run of length 7 is released at each place among runs of length 4.
        for place in range(20):
            with self.subTest(place=place):
                pool = FastPool(20 * 5 + 3)
                offsets = []
                for i in range(20):
                    offsets.append(pool.allocate(7 if i == place else 4))
                    pool.allocate(1)
                for offset in offsets:
                    pool.free(offset)
                self.assertEqual(pool.allocate(5), offsets[place])

    def test_huge_pool(self):
        n = 10 ** 15
        for make in RUN_POOLS:
            with self.subTest(make.__name__):
                pool = make(n)
                first = pool.allocate(n - 1)
                self.assertEqual(first, 0)
                self.assertEqual(pool.allocate(1), n - 1)
                self.assertIsNone(pool.allocate(1))
        pool = PowerOfTwoPool(n)
        self.assertEqual(pool.allocate(2 ** 49), 0)
        self.assertIsNone(pool.allocate(2 ** 49))

    def test_fast_pool_speed(self):
        # 5000 free holes of one unit sit in front of the only useful run.
        pool = FastPool(100_000)
        offsets = [pool.allocate(1) for _ in range(10_000)]
        for offset in offsets[::2]:
            pool.free(offset)
        begin = time.perf_counter()
        for _ in range(5_000):
            pool.free(pool.allocate(2))
        self.assertLess(time.perf_counter() - begin, 3.0)


    def test_fast_pool_drains_one_group_quickly(self):
        # Every hole has two units, so all of them are in one group.
        def drain(holes):
            pool = FastPool(3 * holes)
            offsets = []
            for _ in range(holes):
                offsets.append(pool.allocate(2))
                pool.allocate(1)
            for offset in offsets:
                pool.free(offset)
            begin = time.perf_counter()
            got = {pool.allocate(2) for _ in range(holes)}
            seconds = time.perf_counter() - begin
            self.assertEqual(got, set(offsets))
            self.assertIsNone(pool.allocate(1))
            return seconds

        # Eight times the holes cost about 8 times as much, or 64 times if a call rescans.
        small = min(drain(10_000) for _ in range(3))
        large = min(drain(80_000) for _ in range(2))
        self.assertLess(large, 30 * small)

    def test_long_use_does_not_leak_memory(self):
        for make in ALL_POOLS:
            with self.subTest(make.__name__):
                pool = make(1024)
                for _ in range(200):
                    pool.free(pool.allocate(1))
                tracemalloc.start()
                try:
                    for _ in range(3_000):
                        pool.free(pool.allocate(1))
                    grown = tracemalloc.get_traced_memory()[0]
                finally:
                    tracemalloc.stop()
                self.assertLess(grown, 20_000)

    def test_power_of_two_order_after_many_joins(self):
        # The lowest offset must still win after stale entries have been cleaned up.
        pool = PowerOfTwoPool(64)
        for _ in range(50):
            offsets = [pool.allocate(1) for _ in range(64)]
            self.assertEqual(offsets, list(range(64)))
            for offset in reversed(offsets):
                self.assertEqual(pool.free(offset), 1)
        self.assertEqual(pool.allocate(64), 0)


class RandomTests(unittest.TestCase):
    def run_random(self, make, seed):
        rng = random.Random(seed)
        n = rng.randint(0, 40)
        pool, model = make(n), CellModel(n)
        for _ in range(60):
            if model.live and rng.random() < 0.48:
                offset = rng.choice(sorted(model.live))
                self.assertEqual(pool.free(offset), model.release(offset))
            else:
                size = rng.randint(1, rng.choice((3, 8, n + 2)))
                got = pool.allocate(size)
                self.check_choice(make, model, size, got)
                if got is not None:
                    is_power = make is PowerOfTwoPool
                    model.reserve(got, rounded(size) if is_power else size)
            if make is not PowerOfTwoPool:
                self.assertEqual(pool.free_runs(), model.runs())

    def check_choice(self, make, model, size, got):
        if make is PowerOfTwoPool:
            fits = [p for p in model.pieces() if p[0] >= size]
            self.assertEqual(got, min(fits)[1] if fits else None)
            return
        fits = [run for run in model.runs() if run[1] >= size]
        if not fits:
            self.assertIsNone(got)
        elif make is MemoryPool:
            self.assertEqual(got, fits[0][0])
        elif make is SmallestFitPool:
            self.assertEqual(got, min((length, start) for start, length in fits)[1])
        else:
            self.assertIsNotNone(got)  # reserve() checks that it is legal

    def test_against_cell_model(self):
        for make in ALL_POOLS:
            for seed in range(400):
                with self.subTest(make.__name__, seed=seed):
                    self.run_random(make, seed)


if __name__ == "__main__":
    unittest.main()
