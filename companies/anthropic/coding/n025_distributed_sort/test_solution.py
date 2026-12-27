"""Tests and a small simulated cluster. Each node is a thread, and messages are counted."""

import copy
import os
import queue
import random
import tempfile
import threading
import tracemalloc
import unittest
from collections import Counter

from solution import (
    distributed_sort,
    exact_sort,
    external_sort,
    gather_sort,
    is_globally_sorted,
    sort_records,
)

WAIT = 5  # real seconds before a blocked recv counts as a deadlock
STOP = object()


def size_of(payload):
    """The cost of a message: how many values it holds, with nested ones counted too."""
    if isinstance(payload, (list, tuple)):
        return sum(map(size_of, payload))
    return 1


class SimNode:
    def __init__(self, links, node_id, node_count):
        self.links, self.node_id, self.node_count = links, node_id, node_count
        self.sent = self.received = 0

    def send(self, target, payload):
        assert isinstance(payload, list), "a payload is a list"
        assert 0 <= target < self.node_count and target != self.node_id, "bad target"
        self.sent += size_of(payload)
        self.links[self.node_id, target].put(copy.copy(payload))

    def recv(self, source):
        assert 0 <= source < self.node_count and source != self.node_id, "bad source"
        payload = self.links[source, self.node_id].get(timeout=WAIT)
        if payload is STOP:
            raise ConnectionAbortedError("another node failed")
        self.received += size_of(payload)
        return payload


def run(function, shards, *extra):
    """Run function(node, shard, *extra) on every node. Return the results and the nodes."""
    p = len(shards)
    links = {(a, b): queue.Queue() for a in range(p) for b in range(p) if a != b}
    nodes = [SimNode(links, i, p) for i in range(p)]
    results, errors = [None] * p, []

    def work(i):
        try:
            results[i] = function(nodes[i], shards[i], *extra)
        except BaseException as error:  # pass every failure to the test thread
            errors.append(error)
            for other in range(p):
                if other != i:
                    links[i, other].put(STOP)

    threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(p)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if errors:
        raise next((e for e in errors if not isinstance(e, ConnectionAbortedError)), errors[0])
    assert all(link.empty() for link in links.values()), "a message was never received"
    return results, nodes


def even_split(ordered, p):
    """Cut a sorted list into p parts whose sizes differ by at most one, larger parts first."""
    parts, start = [], 0
    for k in range(p):
        size = len(ordered) // p + (k < len(ordered) % p)
        parts.append(ordered[start : start + size])
        start += size
    return parts


def flat(shards):
    return [value for shard in shards for value in shard]


def random_shards(rng):
    p = rng.randint(1, 7)
    style = rng.choice(["wide", "narrow", "one value", "one node", "sorted", "reversed"])
    top = {"narrow": 3, "one value": 0}.get(style, 10**6)
    shards = [
        [rng.randint(-top, top) for _ in range(rng.choice([0, 1, 2, 10, 150]))] for _ in range(p)
    ]
    if style == "one node":
        everything = flat(shards)
        shards = [[] for _ in range(p)]
        shards[rng.randrange(p)] = everything
    elif style in ("sorted", "reversed"):
        shards = even_split(sorted(flat(shards)), p)
        if style == "reversed":
            shards.reverse()
    return shards


EXAMPLES = [
    ([[9, 1, 5], [4, 8, 2], [7, 3, 6]], [[1, 2, 3], [4, 5, 6], [7, 8, 9]]),
    ([[5, 5, 5, 5], [5], [5, 1]], [[1, 5, 5], [5, 5], [5, 5]]),
    ([[], [2, -7], []], [[-7], [2], []]),
]


class SortChecks(unittest.TestCase):
    def check_sort(self, function, shards):
        """The base contract: the right values in the right order, within the size limit."""
        before = copy.deepcopy(shards)
        results, nodes = run(function, shards)
        self.assertEqual(shards, before, "the input lists must not change")
        self.assertTrue(all(isinstance(shard, list) for shard in results))
        self.assertEqual(flat(results), sorted(flat(shards)))
        total, p = len(flat(shards)), len(shards)
        self.assertLessEqual(max(map(len, results)), 1.5 * total / p + 1)
        return results, nodes


class TestGatherSort(SortChecks):
    def test_examples(self):
        for shards, expected in EXAMPLES:
            self.assertEqual(run(gather_sort, shards)[0], expected)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(60):
            shards = random_shards(rng)
            expected = even_split(sorted(flat(shards)), len(shards))
            self.assertEqual(run(gather_sort, shards)[0], expected)

    def test_nan(self):
        with self.assertRaises(ValueError):
            run(gather_sort, [[1.0], [float("nan")]])


class TestDistributedSort(SortChecks):
    def test_examples(self):
        for shards, _ in EXAMPLES:
            self.check_sort(distributed_sort, shards)

    def test_one_node_and_no_data(self):
        self.assertEqual(run(distributed_sort, [[3, 1, 2]])[0], [[1, 2, 3]])
        self.assertEqual(run(distributed_sort, [[]])[0], [[]])
        self.assertEqual(run(distributed_sort, [[], [], []])[0], [[], [], []])

    def test_fewer_values_than_nodes(self):
        self.check_sort(distributed_sort, [[], [], [4], [], [1], [], [], []])

    def test_floats_and_strings(self):
        inf = float("inf")
        self.check_sort(distributed_sort, [[0.5, inf], [-inf, 0.25, -1.5], [0.5]])
        self.check_sort(distributed_sort, [["pear", "fig"], ["", "apple"], ["zoo", "fig"]])

    def test_nan(self):
        with self.assertRaises(ValueError):
            run(distributed_sort, [[1.0, 2.0], [float("nan")], []])

    def test_random(self):
        rng = random.Random(2)
        for _ in range(250):
            self.check_sort(distributed_sort, random_shards(rng))

    def test_equal_values_stay_balanced(self):
        self.check_sort(distributed_sort, [[7] * 1000 for _ in range(8)])
        self.check_sort(distributed_sort, [[7] * 8000] + [[] for _ in range(7)])
        rng = random.Random(3)
        half = [[rng.choice([5, rng.randrange(10)]) for _ in range(1000)] for _ in range(8)]
        self.check_sort(distributed_sort, half)

    def test_uneven_shards_stay_balanced(self):
        # One node holds nearly all data, and the small nodes hold only large or small values.
        rng = random.Random(4)
        big = [rng.randrange(10**6) for _ in range(9000)]
        self.check_sort(distributed_sort, [[2 * 10**6] * 30, big, [-1] * 30, [], list(range(40))])

    def test_rare_groups_of_values(self):
        # The values of each node lie in a narrow band, and the bands do not follow node order.
        rng = random.Random(5)
        for _ in range(10):
            bands = rng.sample(range(10), 10)
            shards = [
                [band * 10**4 + rng.randrange(50) for _ in range(rng.randrange(1500))]
                for band in bands
            ]
            self.check_sort(distributed_sort, shards)

    def test_small_groups_that_a_coarse_plan_misses(self):
        # Node 0 holds only small values, and every other node hides a few small ones.
        p, size = 8, 800
        for hidden in (size // p - 1, size // (2 * p) - 1, size // (4 * p) - 1):
            shards = [list(range(size))]
            for i in range(1, p):
                large = [10**6 + i + p * j for j in range(size - hidden)]
                shards.append(list(range(hidden)) + large)
            self.check_sort(distributed_sort, shards)

    def test_network_limits(self):
        rng = random.Random(6)
        shards = [[rng.randrange(10**9) for _ in range(4000)] for _ in range(10)]
        _, nodes = self.check_sort(distributed_sort, shards)
        self.assertLessEqual(max(n.sent + n.received for n in nodes), 0.35 * 40_000)
        self.assertLessEqual(sum(n.sent for n in nodes), 1.2 * 40_000)


    def test_sizes_where_the_plan_changes(self):
        # The sample spacing depends on N and p, so try sizes on both sides of p * p multiples.
        rng = random.Random(14)
        for p in (2, 3, 5):
            for total in [k * p * p + d for k in (1, 4, 8, 12) for d in (-1, 0, 1)]:
                values = [rng.randrange(-2, 3) for _ in range(total)]
                spot = rng.randrange(p)
                self.check_sort(distributed_sort, [values if i == spot else [] for i in range(p)])
                self.check_sort(distributed_sort, even_split(values, p))

    def test_network_limits_with_equal_values(self):
        _, nodes = self.check_sort(distributed_sort, [[0] * 4000 for _ in range(10)])
        self.assertLessEqual(max(n.sent + n.received for n in nodes), 0.35 * 40_000)
        self.assertLessEqual(sum(n.sent for n in nodes), 1.2 * 40_000)


class TestExactSort(SortChecks):
    def test_examples(self):
        for shards, expected in EXAMPLES:
            self.assertEqual(run(exact_sort, shards)[0], expected)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(200):
            shards = random_shards(rng)
            expected = even_split(sorted(flat(shards)), len(shards))
            self.assertEqual(run(exact_sort, shards)[0], expected)

    def test_large_uneven(self):
        rng = random.Random(8)
        shards = [[rng.randrange(5000) for _ in range(n)] for n in (9001, 0, 17, 400, 2500)]
        expected = even_split(sorted(flat(shards)), 5)
        self.assertEqual(run(exact_sort, shards)[0], expected)

    def test_network_limits(self):
        rng = random.Random(9)
        shards = [[rng.randrange(10**9) for _ in range(4000)] for _ in range(10)]
        _, nodes = self.check_sort(exact_sort, shards)
        self.assertLessEqual(max(n.sent + n.received for n in nodes), 0.4 * 40_000)
        self.assertLessEqual(sum(n.sent for n in nodes), 1.5 * 40_000)


class TestSortRecords(unittest.TestCase):
    def test_equal_keys_keep_their_order(self):
        rng = random.Random(10)
        for _ in range(120):
            p = rng.randint(1, 6)
            shards = [
                [(rng.randrange(4), f"n{i}-{j}") for j in range(rng.choice([0, 3, 200]))]
                for i in range(p)
            ]
            results, _ = run(sort_records, shards, lambda record: record[0])
            # sorted() is stable, so it gives the required order.
            self.assertEqual(flat(results), sorted(flat(shards), key=lambda record: record[0]))
            limit = 1.5 * len(flat(shards)) / p + 1
            self.assertLessEqual(max(map(len, results)), limit)

    def test_records_that_do_not_compare(self):
        shards = [[{"id": 3}, {"id": 1}], [{"id": 1}, {"id": 2}]]
        results, _ = run(sort_records, shards, lambda record: record["id"])
        self.assertEqual([record["id"] for record in flat(results)], [1, 1, 2, 3])

    def test_nan_key(self):
        with self.assertRaises(ValueError):
            run(sort_records, [[("a", float("nan"))], [("b", 1.0)]], lambda record: record[1])


class TestIsGloballySorted(unittest.TestCase):
    def check(self, shards, expected):
        results, nodes = run(is_globally_sorted, shards)
        self.assertEqual(results, [expected] * len(shards))
        for node in nodes[1:]:
            self.assertLessEqual(node.sent + node.received, 10)

    def test_cases(self):
        self.check([[1, 2], [2, 3], [3]], True)  # equal values may touch at a boundary
        self.check([[1, 3], [2, 4]], False)
        self.check([[1, 2], [4, 3], [5]], False)
        self.check([[5], [], [], [4]], False)  # empty shards must not hide the problem
        self.check([[], [4], [], [5], []], True)
        self.check([[], []], True)
        self.check([[2, 1]], False)
        self.check([[1, 9, 2], [2, 3]], False)  # both ends look right

    def test_random(self):
        rng = random.Random(11)
        seen = Counter()
        for _ in range(300):
            shards = [
                [rng.randrange(4) for _ in range(rng.randrange(3))]
                for _ in range(rng.randint(1, 4))
            ]
            expected = flat(shards) == sorted(flat(shards))
            seen[expected] += 1
            self.check(shards, expected)
        self.assertGreater(min(seen[True], seen[False]), 20)


class TestExternalSort(unittest.TestCase):
    def test_random(self):
        rng = random.Random(12)
        for _ in range(60):
            values = [rng.randint(-50, 50) for _ in range(rng.choice([0, 1, 2, 7, 8, 9, 200]))]
            memory = rng.choice([2, 3, 8, 1000])
            self.assertEqual(list(external_sort(iter(values), memory)), sorted(values))

    def test_memory_and_files(self):
        def stream():
            rng = random.Random(13)
            return (rng.randrange(10**9) for _ in range(60_000))

        with tempfile.TemporaryDirectory() as folder:
            # The 60,000 integers need about 2 MB in one list.
            tracemalloc.start()
            try:
                count, previous, checksum = 0, -1, 0
                for value in external_sort(stream(), 1000, folder):
                    self.assertLessEqual(previous, value)
                    count, previous, checksum = count + 1, value, checksum + value
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertEqual((count, checksum), (60_000, sum(stream())))
            self.assertLess(peak, 1_000_000)
            self.assertEqual(os.listdir(folder), [])

    def test_closing_early_removes_files(self):
        with tempfile.TemporaryDirectory() as folder:
            result = external_sort([3, 1, 2, 5, 4], 2, folder)
            self.assertEqual(next(result), 1)
            result.close()
            self.assertEqual(os.listdir(folder), [])

    def test_huge_integers(self):
        values = [10**5000, -(10**5000), 0, -1, 10**5000 - 1]
        self.assertTrue(list(external_sort(values, 2)) == sorted(values))

    def test_bad_input(self):
        for memory in (1, 0, -5):
            with self.assertRaises(ValueError):
                external_sort([1, 2], memory)
        with self.assertRaises(ValueError):
            list(external_sort([1, "2", 3], 2))


if __name__ == "__main__":
    unittest.main()
