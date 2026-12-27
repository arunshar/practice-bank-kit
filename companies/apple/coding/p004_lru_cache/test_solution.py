"""Tests for p004. They import only from the module `solution`."""
import copy
import json
import random
import sys
import threading
import time
import unittest

from solution import (
    ExactLowWriteCache,
    IntervalLowWriteCache,
    LRUCache,
    OverlappingReadCache,
    PartitionedCache,
    RoughOrderCache,
    ThreadSafeLRUCache,
    run_json,
    run_operations,
)

SOURCE_OPS = [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 2],
              ["put", 4, 4], ["get", 1], ["get", 3], ["get", 4]]
SOURCE_OUT = [None, None, 1, None, -1, None, -1, 3, 4]
WAIT = 5.0  # seconds before a stuck thread counts as a failure


# ------------------------------------------------ slow models written for the tests

class SlowLRU:
    """A list of [key, value] from least to most recently used."""

    def __init__(self, capacity):
        self.capacity, self.rows = capacity, []

    def _take(self, key):
        for i, row in enumerate(self.rows):
            if row[0] == key:
                return self.rows.pop(i)
        return None

    def get(self, key):
        row = self._take(key)
        if row is None:
            return -1
        self.rows.append(row)
        return row[1]

    def put(self, key, value):
        self._take(key)
        self.rows.append([key, value])
        if len(self.rows) > self.capacity:
            self.rows.pop(0)

    def __len__(self):
        return len(self.rows)


class SlowInterval:
    """key -> [value, refresh tick]. Refresh ticks are unique, so min has no ties."""

    def __init__(self, capacity, gap):
        self.capacity, self.gap, self.tick, self.moves, self.data = capacity, gap, 0, 0, {}

    def get(self, key):
        self.tick += 1
        if key not in self.data:
            return -1
        row = self.data[key]
        if self.tick - row[1] >= self.gap:
            row[1] = self.tick
            self.moves += 1
        return row[0]

    def put(self, key, value):
        self.tick += 1
        self.data[key] = [value, self.tick]
        if len(self.data) > self.capacity:
            del self.data[min(self.data, key=lambda k: self.data[k][1])]

    def __len__(self):
        return len(self.data)


class SlowLine:
    """A plain list of [key, value, used] from the front of the line to the back."""

    def __init__(self, capacity):
        self.capacity, self.line = capacity, []

    def _find(self, key):
        return next((row for row in self.line if row[0] == key), None)

    def get(self, key):
        row = self._find(key)
        if row is None:
            return -1
        row[2] = True
        return row[1]

    def put(self, key, value):
        row = self._find(key)
        if row is not None:
            row[1], row[2] = value, True
            return
        if len(self.line) == self.capacity:
            while self.line[0][2]:
                front = self.line.pop(0)
                front[2] = False
                self.line.append(front)
            self.line.pop(0)
        self.line.append([key, value, False])

    def __len__(self):
        return len(self.line)


class SlowParts:
    def __init__(self, capacity, parts):
        self.parts = [SlowLRU(len(range(i, capacity, parts))) for i in range(parts)]

    def get(self, key):
        return self.parts[key % len(self.parts)].get(key)

    def put(self, key, value):
        self.parts[key % len(self.parts)].put(key, value)

    def __len__(self):
        return sum(len(p) for p in self.parts)


# ------------------------------------------------ keys that pause inside a lookup

class SleepyKey(int):
    """Equal to the plain integer, but every lookup of it lets other threads run."""

    def __hash__(self):
        time.sleep(0.0005)
        return int.__hash__(self)


class StallingKey(int):
    """Equal to the plain integer, but a lookup stops until `gate` is set."""

    def __new__(cls, number):
        self = super().__new__(cls, number)
        self.entered, self.gate = threading.Event(), threading.Event()
        return self

    def __hash__(self):
        self.entered.set()
        self.gate.wait(WAIT)
        return int.__hash__(self)


class MeetingKey(int):
    """Equal to the plain integer, but a lookup needs a second thread in a lookup too."""

    def __new__(cls, number, barrier):
        self = super().__new__(cls, number)
        self.barrier = barrier
        return self

    def __hash__(self):
        self.barrier.wait(WAIT)
        return int.__hash__(self)


def run_threads(jobs):
    """Run the callables in threads and return the exceptions that they raised."""
    errors = []

    def guarded(job):
        try:
            job()
        except Exception as exc:  # noqa: BLE001 (the test reports it)
            errors.append(exc)

    threads = [threading.Thread(target=guarded, args=(job,), daemon=True) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(WAIT)
        if thread.is_alive():
            errors.append(TimeoutError("a thread did not finish"))
    return errors


def every_kind(capacity):
    return [LRUCache(capacity), ExactLowWriteCache(capacity, 3),
            IntervalLowWriteCache(capacity, 2), RoughOrderCache(capacity),
            ThreadSafeLRUCache(capacity), PartitionedCache(capacity, 1),
            OverlappingReadCache(capacity)]


class RandomMixin:
    def compare(self, make_fast, make_slow, seed, rounds=150, steps=120, after=None):
        rng = random.Random(seed)
        for _ in range(rounds):
            capacity = rng.randint(1, 7)
            fast, slow = make_fast(capacity, rng), make_slow(capacity, rng)
            for step in range(steps):
                key = rng.randint(0, capacity + 3)
                if rng.random() < 0.6:
                    self.assertEqual(fast.get(key), slow.get(key), (capacity, step))
                else:
                    fast.put(key, step)
                    slow.put(key, step)
                self.assertEqual(len(fast), len(slow))
            if after:
                after(fast, slow)


class TestBase(unittest.TestCase, RandomMixin):
    def test_source_example(self):
        self.assertEqual(run_operations(2, SOURCE_OPS), SOURCE_OUT)

    def test_source_example_as_json(self):
        text = json.dumps({"capacity": 2, "operations": SOURCE_OPS})
        self.assertEqual(json.loads(run_json(text)), SOURCE_OUT)

    def test_source_format_snippet(self):
        text = '{"capacity": 2, "operations": [["put", 1, 1], ["get", 1]]}'
        self.assertEqual(json.loads(run_json(text)), [None, 1])

    def test_capacity_one(self):
        ops = [["put", 1, 10], ["get", 1], ["put", 2, 20], ["get", 1], ["get", 2]]
        self.assertEqual(run_operations(1, ops), [None, 10, None, -1, 20])

    def test_update_refreshes_and_does_not_evict(self):
        ops = [["put", 1, 1], ["put", 2, 2], ["put", 1, 9], ["get", 2], ["get", 1]]
        self.assertEqual(run_operations(2, ops), [None, None, None, 2, 9])
        ops = [["put", 1, 1], ["put", 2, 2], ["put", 1, 9], ["put", 3, 3],
               ["get", 1], ["get", 2], ["get", 3]]
        self.assertEqual(run_operations(2, ops), [None] * 4 + [9, -1, 3])

    def test_exactly_full_does_not_evict(self):
        cache = LRUCache(3)
        for key in range(3):
            cache.put(key, key)
        self.assertEqual([cache.get(k) for k in range(3)], [0, 1, 2])
        self.assertEqual(len(cache), 3)

    def test_miss_changes_nothing(self):
        cache = LRUCache(2)
        self.assertEqual(cache.get(5), -1)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.get(7)
        cache.put(3, 3)
        self.assertEqual([cache.get(1), cache.get(2), cache.get(3)], [-1, 2, 3])

    def test_zero_is_a_normal_key_and_value(self):
        for cache in every_kind(2):
            cache.put(0, 0)
            self.assertEqual(cache.get(0), 0, type(cache).__name__)

    def test_update_when_full_with_capacity_one(self):
        for cache in every_kind(1):
            cache.put(7, 1)
            cache.put(7, 0)
            self.assertEqual((cache.get(7), len(cache)), (0, 1), type(cache).__name__)

    def test_reading_the_newest_key_keeps_the_order(self):
        cache = LRUCache(3)
        for key in (1, 2, 3):
            cache.put(key, key)
        for key in (3, 3, 1, 1):
            cache.get(key)
        cache.put(4, 4)
        cache.put(5, 5)
        self.assertEqual([cache.get(k) for k in (1, 2, 3, 4, 5)], [1, -1, -1, 4, 5])

    def test_evicted_key_can_return(self):
        for cache in every_kind(1):
            cache.put(1, 1)
            cache.put(2, 2)
            cache.put(1, 5)
            self.assertEqual((cache.get(1), cache.get(2), len(cache)), (5, -1, 1),
                             type(cache).__name__)

    def test_empty_operation_list(self):
        self.assertEqual(run_operations(1, []), [])

    def test_random_against_slow_model(self):
        self.compare(lambda c, r: LRUCache(c), lambda c, r: SlowLRU(c), 4)

    def test_largest_source_limits(self):
        # 100,000 pairs and 200,000 calls. The deadline is far above the needed time.
        rng = random.Random(8)
        cache, n = LRUCache(100_000), 100_000
        start = time.perf_counter()
        for key in range(n):
            cache.put(key, key)
        for step in range(n):
            key = rng.randrange(n)
            self.assertEqual(cache.get(key), key)
            if step % 1000 == 0:
                self.assertLess(time.perf_counter() - start, 6.0, "calls are too slow")


class TestBadInput(unittest.TestCase):
    def test_bad_capacity(self):
        makers = [LRUCache, RoughOrderCache, ThreadSafeLRUCache, OverlappingReadCache,
                  lambda c: ExactLowWriteCache(c, 1), lambda c: IntervalLowWriteCache(c, 1),
                  lambda c: PartitionedCache(c, 1)]
        for make in makers:
            for bad in (0, -1, 1.5, "2", None, True):
                with self.assertRaises(ValueError):
                    make(bad)

    def test_bad_second_argument(self):
        for make in (ExactLowWriteCache, IntervalLowWriteCache, PartitionedCache):
            for bad in (0, -1, 1.5, True):
                with self.assertRaises(ValueError):
                    make(4, bad)

    def test_more_parts_than_capacity(self):
        with self.assertRaises(ValueError):
            PartitionedCache(2, 3)
        self.assertEqual(len(PartitionedCache(3, 3)), 0)

    def test_bad_keys_and_values_change_nothing(self):
        for cache in every_kind(2):
            cache.put(1, 1)
            for bad in (-1, 1.0, "1", None, True):
                with self.assertRaises(ValueError):
                    cache.get(bad)
                with self.assertRaises(ValueError):
                    cache.put(bad, 1)
                with self.assertRaises(ValueError):
                    cache.put(1, bad)
            self.assertEqual((len(cache), cache.get(1)), (1, 1), type(cache).__name__)

    def test_bad_operations(self):
        for bad in (["pop", 1], ["get"], ["get", 1, 2], ["put", 1], []):
            with self.assertRaises(ValueError):
                run_operations(2, [bad])


class TestFewerWrites(unittest.TestCase, RandomMixin):
    def test_exact_version_matches_lru(self):
        self.compare(lambda c, r: ExactLowWriteCache(c, r.randint(1, 9)),
                     lambda c, r: SlowLRU(c), 11)

    def test_exact_version_moves_less(self):
        cache = ExactLowWriteCache(3, 10)
        for key in (1, 2, 3):
            cache.put(key, key)
        for _ in range(100):
            cache.get(1)
        cache.put(4, 4)
        self.assertLessEqual(cache.recency_moves, 10)
        self.assertEqual([cache.get(k) for k in (1, 2, 3, 4)], [1, -1, 3, 4])

    def test_exact_version_with_every_hit_unapplied_until_a_put(self):
        cache = ExactLowWriteCache(3, 1000)
        for key in (1, 2, 3):
            cache.put(key, key)
        for key in (1, 2, 1, 3, 1, 2):  # last uses in time order: 3, 1, 2
            cache.get(key)
        cache.put(4, 4)
        self.assertLessEqual(cache.recency_moves, 3)
        self.assertEqual([cache.get(k) for k in (3, 1, 2, 4)], [-1, 1, 2, 4])

    def test_exact_version_applies_hits_at_the_limit(self):
        for limit in (1, 3):
            cache = ExactLowWriteCache(2, limit)
            cache.put(1, 1)
            cache.put(2, 2)
            for _ in range(limit):
                cache.get(1)
            self.assertGreaterEqual(cache.recency_moves, 1, limit)

    def test_interval_boundary(self):
        # The hit on key 1 comes exactly two ticks after its refresh.
        ops = [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 1], ["get", 2]]
        for gap, expected in ((2, [1, -1]), (3, [-1, 2])):
            out = run_operations(2, ops, lambda c, g=gap: IntervalLowWriteCache(c, g))
            self.assertEqual(out[-2:], expected, gap)

    def test_interval_counts_misses_as_ticks(self):
        cache = IntervalLowWriteCache(2, 3)
        cache.put(1, 1)
        cache.put(2, 2)
        cache.get(9)
        cache.get(1)  # tick 4, three ticks after the put
        self.assertEqual(cache.recency_moves, 1)

    def test_interval_random(self):
        def same_moves(fast, slow):
            self.assertEqual(fast.recency_moves, slow.moves)

        gaps = []

        def fast(capacity, rng):
            gaps.append(rng.randint(1, 8))
            return IntervalLowWriteCache(capacity, gaps[-1])

        self.compare(fast, lambda c, r: SlowInterval(c, gaps[-1]), 12, after=same_moves)

    def test_interval_gap_one_is_exact(self):
        self.compare(lambda c, r: IntervalLowWriteCache(c, 1), lambda c, r: SlowLRU(c), 13)

    def test_interval_eviction_error_stays_inside_the_bound(self):
        # The evicted key was last used at most refresh_gap - 1 ticks after the true oldest key.
        rng = random.Random(15)
        for _ in range(200):
            capacity, gap = rng.randint(2, 6), rng.randint(1, 9)
            cache, last_use = IntervalLowWriteCache(capacity, gap), {}
            for tick in range(1, 150):
                key = rng.randrange(capacity + 3)
                if key in last_use and rng.random() < 0.8:
                    self.assertEqual(cache.get(key), key)
                    last_use[key] = tick
                    continue
                full = key not in last_use and len(last_use) == capacity
                cache.put(key, key)
                if full:
                    # Look for the lost key in a copy, so that the cache itself sees no extra ticks.
                    twin = copy.deepcopy(cache)
                    lost = [k for k in last_use if twin.get(k) == -1]
                    self.assertEqual(len(lost), 1)
                    self.assertLessEqual(last_use.pop(lost[0]) - min(
                        list(last_use.values()) + [tick]), gap - 1)
                last_use[key] = tick

    def test_rough_order_differs_from_lru(self):
        ops = [["put", 1, 1], ["put", 2, 2], ["put", 3, 3], ["get", 2], ["get", 1],
               ["put", 4, 4], ["put", 5, 5], ["get", 1], ["get", 2]]
        self.assertEqual(run_operations(3, ops)[-2:], [1, -1])
        self.assertEqual(run_operations(3, ops, RoughOrderCache)[-2:], [-1, 2])

    def test_rough_order_when_every_entry_was_used(self):
        ops = [["put", 1, 1], ["put", 2, 2], ["get", 2], ["get", 1], ["put", 3, 3],
               ["get", 1], ["get", 2], ["get", 3]]
        self.assertEqual(run_operations(2, ops, RoughOrderCache)[-3:], [-1, 2, 3])

    def test_rough_order_random(self):
        self.compare(lambda c, r: RoughOrderCache(c), lambda c, r: SlowLine(c), 14)


class TestThreads(unittest.TestCase, RandomMixin):
    def setUp(self):
        self.addCleanup(sys.setswitchinterval, sys.getswitchinterval())
        sys.setswitchinterval(1e-5)

    def test_single_thread_behavior(self):
        self.compare(lambda c, r: ThreadSafeLRUCache(c), lambda c, r: SlowLRU(c), 21, 60)
        self.compare(lambda c, r: OverlappingReadCache(c), lambda c, r: SlowLine(c), 22, 60)
        parts = []

        def fast(capacity, rng):
            parts.append(rng.randint(1, capacity))
            return PartitionedCache(capacity, parts[-1])

        self.compare(fast, lambda c, r: SlowParts(c, parts[-1]), 23, 60)

    def test_part_can_evict_while_another_has_room(self):
        cache = PartitionedCache(4, 2)
        for key in (0, 2, 4):
            cache.put(key, key)
        self.assertEqual((cache.get(0), len(cache)), (-1, 2))

    def test_same_new_key_from_many_threads(self):
        makers = [ThreadSafeLRUCache, OverlappingReadCache, lambda c: PartitionedCache(c, 1)]
        for make in makers:
            for _ in range(15):
                cache = make(2)
                errors = run_threads([lambda v=v: cache.put(SleepyKey(1), v) for v in range(4)])
                self.assertEqual(errors, [])
                self.assertEqual(len(cache), 1)
                self.assertIn(cache.get(1), range(4))
                cache.put(2, 2)
                cache.put(3, 3)  # evicts 1 or 2 by the rule, and keeps two pairs
                cache.put(4, 4)
                cache.put(5, 5)
                self.assertEqual([cache.get(k) for k in (1, 4, 5)], [-1, 4, 5])
                self.assertEqual(len(cache), 2)

    def test_mixed_load(self):
        for cache in (ThreadSafeLRUCache(8), PartitionedCache(8, 3), OverlappingReadCache(8)):
            wrong = []

            def work(seed, cache=cache, wrong=wrong):
                rng = random.Random(seed)
                for _ in range(1500):
                    key = rng.randrange(14)
                    if rng.random() < 0.5:
                        cache.put(key, key * 100 + seed)
                    else:
                        value = cache.get(key)
                        if value != -1 and not key * 100 <= value < key * 100 + 6:
                            wrong.append((key, value))

            errors = run_threads([lambda s=s: work(s) for s in range(6)])
            self.assertEqual((errors, wrong), ([], []))
            self.assertEqual(len(cache), 8)
            for key in range(100, 124):  # new keys push out every old one
                cache.put(key, key)
            self.assertEqual([cache.get(k) for k in range(14)], [-1] * 14)
            self.assertEqual(len(cache), 8)

    def test_parts_do_not_wait_for_each_other(self):
        cache = PartitionedCache(4, 2)
        cache.put(0, 10)
        cache.put(1, 11)
        stalled, seen = StallingKey(0), []
        slow = threading.Thread(target=lambda: seen.append(cache.get(stalled)), daemon=True)
        slow.start()
        self.assertTrue(stalled.entered.wait(WAIT))
        other = threading.Thread(target=lambda: seen.append(cache.get(1)), daemon=True)
        other.start()
        other.join(1.0)
        first_seen = list(seen)
        stalled.gate.set()
        slow.join(WAIT)
        self.assertEqual(first_seen, [11])
        self.assertEqual(seen, [11, 10])

    def test_reads_overlap(self):
        cache = OverlappingReadCache(2)
        cache.put(1, 1)
        cache.put(2, 2)
        barrier, seen = threading.Barrier(2), []
        errors = run_threads([
            lambda: seen.append(cache.get(MeetingKey(1, barrier))),
            lambda: seen.append(cache.get(MeetingKey(2, barrier))),
        ])
        self.assertEqual((errors, sorted(seen)), ([], [1, 2]))

    def test_put_waits_for_a_running_read(self):
        cache = OverlappingReadCache(1)
        cache.put(1, 1)
        stalled, seen, done = StallingKey(1), [], threading.Event()
        reader = threading.Thread(target=lambda: seen.append(cache.get(stalled)), daemon=True)
        reader.start()
        self.assertTrue(stalled.entered.wait(WAIT))
        writer = threading.Thread(target=lambda: (cache.put(2, 2), done.set()), daemon=True)
        writer.start()
        finished_early = done.wait(0.1)
        stalled.gate.set()
        self.assertTrue(done.wait(WAIT))
        reader.join(WAIT)
        self.assertFalse(finished_early)
        self.assertEqual((seen, cache.get(1), cache.get(2)), ([1], -1, 2))


if __name__ == "__main__":
    unittest.main()
