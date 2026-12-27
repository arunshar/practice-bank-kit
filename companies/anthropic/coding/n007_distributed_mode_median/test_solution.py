"""Tests and a small simulated cluster. Each node is a thread with a simulated clock."""

import queue
import random
import statistics
import struct
import threading
import time
import unittest
from collections import Counter

from solution import (
    first_mode,
    float_median,
    global_median,
    global_mode,
    median_interval,
    mode_and_median,
    mode_with_plain_recv,
    node_seconds,
    predicted_mode_seconds,
    read_counts,
    skewed_mode,
    uneven_mode,
)

LOW, HIGH = -(2**31), 2**31 - 1
WAIT = 5  # real seconds before a blocked recv counts as a deadlock
STOP = object()
MESSAGE_LIMIT = 5000  # per node, so that a loop that never ends fails quickly


class SimNode:
    """One node. `clock` is simulated time: reads run at 10 bytes/sec and links at 1 byte/sec."""

    def __init__(self, cluster, node_id, shard, max_read):
        self.cluster, self.node_id, self.node_count = cluster, node_id, cluster.size
        self.shard, self.position, self.max_read = shard, 0, max_read
        self.clock, self.sent, self.received, self.messages = 0.0, 0, 0, 0

    def read(self, n):
        chunk = self.shard[self.position : self.position + min(n, self.max_read)]
        self.position += len(chunk)
        self.clock += len(chunk) / 10
        return chunk

    def send(self, target, payload):
        assert isinstance(payload, (bytes, bytearray)), "payloads are bytes"
        assert 0 <= target < self.node_count and target != self.node_id, "bad target"
        self.messages += 1
        assert self.messages <= MESSAGE_LIMIT, "too many messages, so the loop may never end"
        start = self.clock
        self.clock += len(payload)
        self.sent += len(payload)
        self.cluster.links[self.node_id, target].put((start, bytes(payload)))

    def recv(self, source):
        item = self.cluster.links[source, self.node_id].get(timeout=WAIT)
        if item is STOP:
            raise ConnectionAbortedError("another node failed")
        start, payload = item
        # The receiver's port is busy for the whole transfer, one message at a time.
        self.clock = max(self.clock, start) + len(payload)
        self.received += len(payload)
        return payload

    def barrier(self):
        self.cluster.meeting.wait(WAIT)


class Cluster:
    """Runs one function on every node and records answers, bytes and simulated seconds."""

    def __init__(self, size, shards=None, max_read=1 << 30):
        self.size = size
        self.links = {(a, b): queue.Queue() for a in range(size) for b in range(size)}
        self.meeting = threading.Barrier(size, action=self._level_clocks)
        shards = shards or [b""] * size
        self.nodes = [SimNode(self, i, shards[i], max_read) for i in range(size)]

    def _level_clocks(self):
        latest = max(node.clock for node in self.nodes)
        for node in self.nodes:
            node.clock = latest

    def run(self, function, inputs=None):
        """Call function(node) or function(node, inputs[id]) on all nodes. Return the results."""
        results, errors = [None] * self.size, []

        def work(i):
            try:
                args = () if inputs is None else (inputs[i],)
                results[i] = function(self.nodes[i], *args)
            except BaseException as error:  # reported on the main thread below
                errors.append(error)
                self.meeting.abort()
                for link in self.links.values():
                    link.put(STOP)

        threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(self.size)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if errors:
            raise errors[0]
        return results

    @property
    def seconds(self):
        return max(node.clock for node in self.nodes)

    @property
    def traffic(self):
        return sum(node.sent for node in self.nodes)


def pack(values):
    return struct.pack(f"<{len(values)}i", *values)


def brute_mode(shards):
    counts = Counter(x for shard in shards for x in shard)
    return min(counts, key=lambda v: (-counts[v], v)) if counts else None


def brute_median(shards):
    ordered = sorted(x for shard in shards for x in shard)
    return ordered[(len(ordered) + 1) // 2 - 1] if ordered else None


def run_counts(function, shards):
    """Run function(node, counts) and check that only node 0 returns something."""
    cluster = Cluster(len(shards))
    results = cluster.run(function, [dict(Counter(shard)) for shard in shards])
    assert results[1:] == [None] * (len(shards) - 1), "only node 0 returns the answer"
    return results[0], cluster


def run_plain(shards, seed=0, late=0.0):
    """The smaller harness: one inbox per worker, and recv picks a random waiting sender.

    Worker 0 sleeps `late` seconds first, so that messages of different kinds pile up there.
    """
    size = len(shards)
    inboxes = [[] for _ in range(size)]
    changed = threading.Condition()
    rng = random.Random(seed)
    results, errors, slept = [None] * size, [], []

    def work(me):
        def send(target, data):
            assert 0 <= target < size
            with changed:
                inboxes[target].append((me, data))
                changed.notify_all()

        def recv():
            if me == 0 and late and not slept:
                slept.append(True)
                time.sleep(late)
            with changed:
                if not changed.wait_for(lambda: inboxes[me] or errors, timeout=WAIT):
                    raise TimeoutError("recv waited for a message that never came")
                if errors:
                    raise ConnectionAbortedError("another worker failed")
                sender = rng.choice(sorted({s for s, _ in inboxes[me]}))
                index = next(i for i, (s, _) in enumerate(inboxes[me]) if s == sender)
                return inboxes[me].pop(index)[1]

        try:
            results[me] = mode_with_plain_recv(me, size, iter(shards[me]), send, recv)
        except BaseException as error:
            with changed:
                errors.append(error)
                changed.notify_all()

    threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(size)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if errors:
        raise errors[0]
    assert results[1:] == [None] * (size - 1)
    assert not any(inboxes), "messages were left unread"
    return results[0]


MODES = (first_mode, global_mode, uneven_mode, skewed_mode)

# The four examples in question.md: shards, mode, median.
EXAMPLES = [
    ([[5, 5, 1], [5, 2, 2], [2, 9, 2]], 2, 2),
    ([[1, 1, 1, 7, 7], [2, 2, 2, 7, 7], [3, 3, 3, 7, 7]], 7, 3),
    ([[4, 8], [8, 4]], 4, 4),
    ([[], [-3], [], [-3, 10, 11]], -3, -3),
]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for shards, mode, median in EXAMPLES:
            for function in MODES:
                self.assertEqual(run_counts(function, shards)[0], mode)
            self.assertEqual(run_counts(global_median, shards)[0], median)
            self.assertEqual(run_plain(shards), mode)
            cluster = Cluster(len(shards), [pack(shard) for shard in shards])
            self.assertEqual(cluster.run(mode_and_median)[0], (mode, median))

    def test_cost_example(self):
        self.assertEqual(node_seconds(100, 7, 5), 22.0)
        self.assertEqual(node_seconds(0, 0, 0), 0.0)


class ReadTests(unittest.TestCase):
    def test_short_reads_that_split_values(self):
        values = [1, -1, LOW, HIGH, 1, 256, 1]
        for max_read in (1, 3, 4, 5, 100):
            for chunk in (1, 6, 1 << 16):
                cluster = Cluster(1, [pack(values)], max_read)
                counts = cluster.run(lambda node: read_counts(node, chunk))[0]
                self.assertEqual(counts, dict(Counter(values)))

    def test_empty_and_damaged_shards(self):
        self.assertEqual(Cluster(1).run(read_counts), [{}])
        with self.assertRaises(ValueError):
            Cluster(1, [pack([1, 2])[:-1]]).run(read_counts)
        with self.assertRaises(ValueError):
            Cluster(1, [pack([1])]).run(lambda node: read_counts(node, 0))

    def test_end_to_end_time(self):
        shards = [pack([i] * 50) for i in range(10)]
        cluster = Cluster(10, shards)
        self.assertEqual(cluster.run(mode_and_median)[0], (0, 4))
        self.assertLess(cluster.seconds, 20 + 1000)


class ModeTests(unittest.TestCase):
    def test_no_data(self):
        for size in (1, 2, 10):
            for function in MODES:
                self.assertIsNone(run_counts(function, [[]] * size)[0])
            self.assertIsNone(run_plain([[]] * size))

    def test_tie_goes_to_smallest_value(self):
        shards = [[3, -9], [-9, 3], [100], [100], [HIGH], [LOW, HIGH]]
        for function in MODES:
            self.assertEqual(run_counts(function, shards)[0], -9)
        self.assertEqual(run_plain(shards), -9)

    def test_extreme_values(self):
        for winner in (LOW, HIGH):
            shards = [[winner, 0], [winner, LOW], [HIGH, winner]]
            for function in MODES:
                self.assertEqual(run_counts(function, shards)[0], winner)

    def test_mode_that_no_node_ranks_high(self):
        # Each node has five private values with count 3. Value 777 has count 2 on each node.
        shards = [[10 * i + j for j in range(5)] * 3 + [777] * 2 for i in range(10)]
        for function in MODES:
            self.assertEqual(run_counts(function, shards)[0], 777)
        self.assertEqual(run_plain(shards), 777)

    def test_every_summary_size(self):
        rng = random.Random(4)
        shards = [[int(rng.paretovariate(1)) for _ in range(40)] for _ in range(5)]
        for buckets in (1, 2, 7, 8, 9, 64):
            answer = run_counts(lambda n, c: skewed_mode(n, c, buckets), shards)[0]
            self.assertEqual(answer, brute_mode(shards))

    def test_invalid_input(self):
        for function in MODES + (global_median,):
            for bad in ({1: 0}, {1: -2}, {HIGH + 1: 1}, {LOW - 1: 1}):
                with self.assertRaises(ValueError):
                    Cluster(1).run(function, [bad])
        with self.assertRaises(ValueError):
            Cluster(1).run(lambda n: skewed_mode(n, {1: 1}, 0))

    def test_invalid_worker_ids(self):
        for worker_id, worker_num in ((-1, 3), (3, 3), (0, 0)):
            with self.assertRaises(ValueError):
                mode_with_plain_recv(worker_id, worker_num, [1], lambda t, d: None, lambda: None)

    def test_plain_recv_in_many_arrival_orders(self):
        shards = [[1, 1, 12], [12, 2, 2], [12, -8], [5, 2, 1, 1]]
        for seed in range(40):
            self.assertEqual(run_plain(shards, seed, late=0.01), 1)


class MedianTests(unittest.TestCase):
    def test_edges(self):
        cases = [
            ([[], [], []], None),
            ([[], [6], []], 6),
            ([[LOW], [HIGH]], LOW),
            ([[LOW], [HIGH, HIGH]], HIGH),
            ([[1, 2, 3, 4]], 2),
            ([[1, 2], [3], [4, 5]], 3),
            ([[-1], [0]], -1),
            ([[8] * 100, [8]], 8),
        ]
        for shards, expected in cases:
            self.assertEqual(run_counts(global_median, shards)[0], expected)

    def test_interval_holds_the_median(self):
        rng = random.Random(9)
        shards = [[rng.randint(-(10**6), 10**6) for _ in range(30)] for _ in range(4)]
        median, costs = brute_median(shards), []
        for width in (0, 1, 10, 1000, 10**5, 10**7):
            (lo, hi), cluster = run_counts(lambda n, c: median_interval(n, c, width), shards)
            self.assertTrue(lo <= median <= hi and hi - lo <= width, (lo, median, hi, width))
            costs.append(cluster.seconds)
        self.assertEqual(costs, sorted(costs, reverse=True))
        self.assertLess(costs[-1], costs[0] / 2)
        self.assertIsNone(run_counts(lambda n, c: median_interval(n, c, 5), [[], []])[0])
        with self.assertRaises(ValueError):
            Cluster(1).run(lambda n: median_interval(n, {1: 1}, -1))


class FloatMedianTests(unittest.TestCase):
    def solve(self, shards, budget=0):
        cluster = Cluster(len(shards))
        results = cluster.run(lambda n, v: float_median(n, v, budget), shards)
        self.assertEqual(results[1:], [None] * (len(shards) - 1))
        return results[0], cluster

    def test_edges(self):
        inf = float("inf")
        cases = [
            ([[], []], None),
            ([[0.1], [0.1 + 2**-56], [0.2]], sorted([0.1, 0.1 + 2**-56, 0.2])[1]),
            ([[-inf, inf], [1.5]], 1.5),
            ([[-2.5, -1.5], [-0.5]], -1.5),
            ([[inf], [inf, 1.0]], inf),
            ([[5e-324], [0.0, 1.0]], 5e-324),
        ]
        for shards, expected in cases:
            for budget in (0, 8, 10**6):
                self.assertEqual(self.solve(shards, budget)[0], expected)
        self.assertEqual(str(self.solve([[-0.0], [-0.0]])[0]), "0.0")

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            self.solve([[float("nan")]])
        with self.assertRaises(ValueError):
            self.solve([[1.0]], -1)

    def test_random_against_library(self):
        rng = random.Random(11)
        for trial in range(25):
            shards = [
                [rng.choice([rng.gauss(0, 1), rng.uniform(-1e300, 1e300), 0.5])
                 for _ in range(rng.randint(0, 12))]
                for _ in range(rng.randint(1, 10))
            ]
            everything = [x for shard in shards for x in shard]
            expected = statistics.median_low(everything) if everything else None
            self.assertEqual(self.solve(shards, rng.choice([0, 1, 40, 5000]))[0], expected)

    def test_budget_saves_time_and_is_respected(self):
        rng = random.Random(12)
        shards = [[rng.random() for _ in range(500)] for _ in range(10)]
        expected = statistics.median_low([x for shard in shards for x in shard])
        answer, without = self.solve(shards, 0)
        self.assertEqual(answer, expected)
        answer, with_budget = self.solve(shards, 200)
        self.assertEqual(answer, expected)
        self.assertLess(with_budget.seconds, without.seconds)
        # Sending every float would cost 9 * 500 * 8 = 36,000 seconds at node 0.
        self.assertLess(without.seconds, 36_000 / 20)

    def test_budget_limit_is_exact(self):
        # Node 0 is empty and node 1 holds floats whose keys differ in the lowest byte only.
        shards = [[], [1.0 + i * 2**-52 for i in range(16)]]
        free = self.solve(shards, 0)[1].traffic
        self.assertGreater(free, 0)
        largest = {}
        for budget in (15, 16):
            cluster = Cluster(2)
            sizes = []
            original = cluster.nodes[1].send
            cluster.nodes[1].send = lambda t, p: (sizes.append(len(p)), original(t, p))
            cluster.run(lambda n, v: float_median(n, v, budget), shards)
            largest[budget] = sum(size for size in sizes[1:] if size > 1)
        self.assertLessEqual(largest[15], 15)
        self.assertLessEqual(largest[16], 16)


class CostTests(unittest.TestCase):
    """The answers must finish inside the written cost model, not only be correct."""

    def test_wide_uniform_data(self):
        rng = random.Random(1)
        shards = [[rng.randint(LOW, HIGH) for _ in range(1000)] for _ in range(10)]
        first = run_counts(first_mode, shards)[1].seconds
        better = run_counts(global_mode, shards)[1].seconds
        self.assertLess(better, first / 3)

    def test_one_distinct_value(self):
        # A toy input: the first solution is already tiny here.
        self.assertLess(run_counts(first_mode, [[7] * 100] * 10)[1].seconds, 100)

    def test_patterned_values_do_not_overload_one_node(self):
        shards = [[10 * i for i in range(1000)] for _ in range(10)]
        first = run_counts(first_mode, shards)[1].seconds
        self.assertLess(run_counts(global_mode, shards)[1].seconds, first / 3)

    def test_skewed_data(self):
        rng = random.Random(2)
        shards = [[42] * 3000 + [rng.randint(LOW, HIGH) for _ in range(3000)] for _ in range(10)]
        answer, plain = run_counts(global_mode, shards)
        self.assertEqual(answer, 42)
        answer, skewed = run_counts(skewed_mode, shards)
        self.assertEqual(answer, 42)
        self.assertLess(skewed.seconds, plain.seconds / 3)

    def test_one_node_holds_most_data(self):
        rng = random.Random(6)
        for heavy in (0, 4):
            shards = [
                [rng.randint(LOW, HIGH) for _ in range(9000 if i == heavy else 111)] for i in range(10)
            ]
            plain = run_counts(global_mode, shards)[1].seconds
            answer, uneven = run_counts(uneven_mode, shards)
            self.assertEqual(answer, brute_mode(shards))
            self.assertLess(uneven.seconds, plain / 3)

    def test_even_data_stays_cheap(self):
        rng = random.Random(8)
        shards = [[rng.randint(LOW, HIGH) for _ in range(1000)] for _ in range(10)]
        plain = run_counts(global_mode, shards)[1].seconds
        self.assertLess(run_counts(uneven_mode, shards)[1].seconds, 1.1 * plain)

    def test_median_cost_does_not_follow_data_size(self):
        rng = random.Random(3)
        seconds = []
        for size in (100, 3000):
            shards = [[rng.randint(LOW, HIGH) for _ in range(size)] for _ in range(10)]
            answer, cluster = run_counts(global_median, shards)
            self.assertEqual(answer, brute_median(shards))
            seconds.append(cluster.seconds)
        self.assertLess(seconds[1], 1000)
        self.assertLess(seconds[1], 2 * seconds[0])

    def test_median_cost_with_huge_counts(self):
        # 200 values per node, each stored 10**11 times, so replies need many digits.
        rng = random.Random(13)
        counts = [{rng.randint(LOW, HIGH): 10**11 for _ in range(200)} for _ in range(10)]
        cluster = Cluster(10)
        answer = cluster.run(global_median, counts)[0]
        self.assertEqual(answer, brute_median([list(c) for c in counts]))
        self.assertLess(cluster.seconds, 1000)

    def test_prediction_by_hand(self):
        copy_all, first, better = predicted_mode_seconds(10, 1000, 100, 5)
        self.assertAlmostEqual(copy_all, 100 + 9000)
        self.assertAlmostEqual(first, 100 + 4500)
        self.assertAlmostEqual(better, 100 + 900 + 20, delta=60)  # designs differ slightly
        self.assertEqual(predicted_mode_seconds(1, 40, 10, 5), (4.0, 4.0, 4.0))
        for bad in ((0, 1, 1, 1), (2, -1, 1, 1), (2, 1, -1, 1), (2, 1, 1, -1)):
            with self.assertRaises(ValueError):
                predicted_mode_seconds(*bad)
        for bad in ((-1, 0, 0), (0, -1, 0), (0, 0, -1)):
            with self.assertRaises(ValueError):
                node_seconds(*bad)

    def test_prediction_matches_simulation(self):
        rng = random.Random(5)
        shards = [rng.sample(range(LOW, HIGH), 1000) for _ in range(10)]
        entry = 4.6  # gaps of 3 to 4 bytes plus one byte for the count
        _, first, better = predicted_mode_seconds(10, 0, 1000, entry)
        self.assertAlmostEqual(run_counts(first_mode, shards)[1].seconds / first, 1, delta=0.2)
        self.assertAlmostEqual(run_counts(global_mode, shards)[1].seconds / better, 1, delta=0.2)


class RandomTests(unittest.TestCase):
    def test_node_counts_around_powers_of_two(self):
        rng = random.Random(14)
        for size in (4, 7, 15, 16, 17, 33):
            shards = [[rng.randint(-4, 4) for _ in range(rng.randint(0, 5))] for _ in range(size)]
            shards[-1] += [-3, -3]  # the last node must take part
            for function in MODES:
                self.assertEqual(run_counts(function, shards)[0], brute_mode(shards), shards)
            self.assertEqual(run_plain(shards, size), brute_mode(shards), shards)
            self.assertEqual(run_counts(global_median, shards)[0], brute_median(shards), shards)

    def test_against_brute_force(self):
        rng = random.Random(2026)
        for trial in range(120):
            size = rng.choice([1, 2, 3, 5, 8, 10, 13])
            span = rng.choice([1, 3, 20, 1000, HIGH])
            shards = [
                [rng.randint(-span, span) for _ in range(rng.choice([0, 1, 4, 30]))]
                for _ in range(size)
            ]
            if trial % 4 == 0:  # one node holds almost everything
                shards[rng.randrange(size)] += [rng.randint(-span, span) for _ in range(200)]
            mode = brute_mode(shards)
            for function in MODES:
                self.assertEqual(run_counts(function, shards)[0], mode, shards)
            self.assertEqual(run_plain(shards, trial), mode, shards)
            self.assertEqual(run_counts(global_median, shards)[0], brute_median(shards), shards)


if __name__ == "__main__":
    unittest.main()
