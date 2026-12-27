"""Tests for a130: Task Scheduler with a cooldown."""

import heapq
import random
import unittest
from collections import Counter, deque
from itertools import combinations

from solution import (
    build_schedule,
    least_time,
    least_time_in_order,
    least_time_with_workers,
)

EXAMPLES = [
    ("XXXYY", 2, 7),
    ("XXYYZZ", 2, 6),
    ("PPQRST", 2, 6),
    ("XXXX", 3, 13),
    ("XXX", 0, 3),
    ("X", 100, 1),
    ("", 5, 0),
]


def brute_least_time(tasks, n, workers=1):
    """Search all timelines, one unit at a time.

    A state holds (runs left, units until ready) for each unfinished label.
    """
    level = {tuple(sorted((c, 0) for c in Counter(tasks).values()))}
    units = 0
    while () not in level:
        following = set()
        for state in level:
            ready = [i for i, (_, wait) in enumerate(state) if wait == 0]
            for size in range(min(workers, len(ready)) + 1):
                for chosen in combinations(ready, size):
                    after = []
                    for i, (left, wait) in enumerate(state):
                        if i in chosen:
                            if left > 1:
                                after.append((left - 1, n))
                        else:
                            after.append((left, max(0, wait - 1)))
                    following.add(tuple(sorted(after)))
        level = following
        units += 1
    return units


def simulated_time(tasks, n):
    """Walk the clock and run the ready label with the most runs left."""
    heap = [-c for c in Counter(tasks).values()]
    heapq.heapify(heap)
    cooling = deque()  # (first unit in which it is ready, negative runs left)
    clock = 0
    while heap or cooling:
        while cooling and cooling[0][0] <= clock:
            heapq.heappush(heap, cooling.popleft()[1])
        if heap:
            left = heapq.heappop(heap) + 1
            if left:
                cooling.append((clock + n + 1, left))
        clock += 1
    return clock


def brute_in_order(tasks, n):
    """Try each unit in turn for the next task and check every earlier run."""
    starts = []
    for i, label in enumerate(tasks):
        unit = starts[-1] + 1 if starts else 0
        while any(tasks[j] == label and unit - starts[j] - 1 < n for j in range(i)):
            unit += 1
        starts.append(unit)
    return starts[-1] + 1 if starts else 0


def partitions(total, largest=None):
    """Yield every way to write total as a non-increasing list of positive counts."""
    if total == 0:
        yield []
        return
    for first in range(min(total, largest or total), 0, -1):
        for rest in partitions(total - first, first):
            yield [first] + rest


class TimelineMixin:
    def assert_timeline(self, tasks, n, length):
        timeline = build_schedule(tasks, n)
        self.assertIsInstance(timeline, list)
        self.assertEqual(len(timeline), length, (tasks, n))
        ran = [label for label in timeline if label is not None]
        self.assertEqual(Counter(ran), Counter(tasks), (tasks, n))
        last = {}
        for unit, label in enumerate(timeline):
            if label is None:
                continue
            if label in last:
                self.assertGreaterEqual(unit - last[label] - 1, n, (tasks, n, timeline))
            last[label] = unit


class LeastTimeTests(unittest.TestCase):
    def test_examples(self):
        for tasks, n, expected in EXAMPLES:
            with self.subTest(tasks=tasks, n=n):
                self.assertEqual(least_time(list(tasks), n), expected)

    def test_plain_string_is_accepted(self):
        self.assertEqual(least_time("XXXYY", 2), 7)

    def test_long_labels_and_case(self):
        self.assertEqual(least_time(["load", "load", "Load"], 1), 3)
        self.assertEqual(least_time(["load", "load", "load"], 1), 5)

    def test_more_than_26_labels(self):
        tasks = [f"job{i}" for i in range(40)] * 2
        self.assertEqual(least_time(tasks, 39), 80)
        self.assertEqual(least_time(tasks, 40), 81)

    def test_gap_of_exactly_n(self):
        # X, three others, X: the gap is exactly 3.
        self.assertEqual(least_time("XXABC", 3), 5)
        self.assertEqual(least_time("XXABC", 4), 6)

    def test_huge_cooldown(self):
        self.assertEqual(least_time("XXYY", 10**9), 10**9 + 3)

    def test_input_is_not_changed(self):
        tasks = ["Y", "X", "Y"]
        least_time(tasks, 2)
        self.assertEqual(tasks, ["Y", "X", "Y"])

    def test_every_small_case(self):
        for total in range(1, 8):
            for counts in partitions(total):
                tasks = [chr(65 + i) for i, c in enumerate(counts) for _ in range(c)]
                for n in range(4):
                    self.assertEqual(least_time(tasks, n), brute_least_time(tasks, n), (tasks, n))

    def test_random_against_simulation(self):
        rng = random.Random(130)
        for _ in range(500):
            labels = "ABCDEFGH"[: rng.randint(1, 8)]
            tasks = [rng.choice(labels) for _ in range(rng.randint(0, 40))]
            n = rng.randint(0, 9)
            self.assertEqual(least_time(tasks, n), simulated_time(tasks, n), (tasks, n))

    def test_large_input(self):
        tasks = ["X"] * 100_000 + ["Y"] * 100_000
        self.assertEqual(least_time(tasks, 1), 200_000)
        self.assertEqual(least_time(tasks, 2), 299_999)


class BuildScheduleTests(TimelineMixin, unittest.TestCase):
    def test_examples(self):
        for tasks, n, expected in EXAMPLES:
            with self.subTest(tasks=tasks, n=n):
                self.assert_timeline(list(tasks), n, expected)

    def test_every_small_case(self):
        for total in range(1, 10):
            for counts in partitions(total):
                tasks = [chr(65 + i) for i, c in enumerate(counts) for _ in range(c)]
                for n in range(7):
                    self.assert_timeline(tasks, n, simulated_time(tasks, n))

    def test_random(self):
        rng = random.Random(131)
        for _ in range(500):
            labels = "ABCDEFGH"[: rng.randint(1, 8)]
            tasks = [rng.choice(labels) for _ in range(rng.randint(0, 40))]
            n = rng.randint(0, 9)
            self.assert_timeline(tasks, n, simulated_time(tasks, n))

    def test_last_short_column_after_the_first_long_one(self):
        # One long column, then a label that continues in the rightmost column.
        self.assert_timeline("AAABBBCCCD", 2, 10)
        self.assert_timeline("AAABBBCCDD", 2, 10)
        self.assert_timeline("AABBCCDDE", 3, 9)

    def test_many_ties_and_long_timeline(self):
        self.assert_timeline([f"job{i}" for i in range(500)] * 40, 499, 20_000)
        self.assert_timeline([f"job{i}" for i in range(500)] * 40, 500, 39 * 501 + 500)

    def test_cooldown_longer_than_the_timeline(self):
        self.assert_timeline(["A", "B", "C"], 10**9, 3)


class InOrderTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(least_time_in_order("XYYX", 2), 6)
        self.assertEqual(least_time("XYYX", 2), 5)

    def test_edges(self):
        self.assertEqual(least_time_in_order([], 3), 0)
        self.assertEqual(least_time_in_order(["X"], 3), 1)
        self.assertEqual(least_time_in_order("XXX", 0), 3)
        self.assertEqual(least_time_in_order("XYX", 1), 3)
        self.assertEqual(least_time_in_order("XYX", 2), 4)
        self.assertEqual(least_time_in_order("XX", 10**9), 10**9 + 2)

    def test_random_against_brute_force(self):
        rng = random.Random(132)
        for _ in range(500):
            tasks = [rng.choice("ABCD") for _ in range(rng.randint(0, 12))]
            n = rng.randint(0, 5)
            answer = least_time_in_order(tasks, n)
            self.assertEqual(answer, brute_in_order(tasks, n), (tasks, n))
            self.assertGreaterEqual(answer, least_time(tasks, n))


class WorkerTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(least_time_with_workers("XXYYZZ", 2, 2), 5)
        self.assertEqual(least_time_with_workers([], 2, 3), 0)

    def test_one_label_never_shares_a_unit(self):
        self.assertEqual(least_time_with_workers("XXX", 0, 3), 3)

    def test_work_that_does_not_divide_evenly(self):
        self.assertEqual(least_time_with_workers("ABCDE", 0, 2), 3)

    def test_ties_that_overflow_the_final_unit(self):
        # Three tied labels on two workers need two final units.
        self.assertEqual(least_time_with_workers("AABBCC", 4, 2), 7)
        self.assertEqual(least_time_with_workers("AABBCC", 4, 3), 6)
        self.assertEqual(least_time_with_workers("AABBCC", 4, 10**9), 6)

    def test_every_small_case(self):
        for total in range(1, 7):
            for counts in partitions(total):
                tasks = [chr(65 + i) for i, c in enumerate(counts) for _ in range(c)]
                for n in range(3):
                    for workers in range(1, 5):
                        self.assertEqual(
                            least_time_with_workers(tasks, n, workers),
                            brute_least_time(tasks, n, workers),
                            (tasks, n, workers),
                        )


class BadInputTests(unittest.TestCase):
    FUNCTIONS = (
        least_time,
        build_schedule,
        least_time_in_order,
        lambda tasks, n: least_time_with_workers(tasks, n, 2),
    )

    def test_bad_cooldown(self):
        for function in self.FUNCTIONS:
            for n in (-1, 1.5, True, "2", None):
                for tasks in (["X"], []):
                    with self.subTest(n=n, tasks=tasks), self.assertRaises(ValueError):
                        function(tasks, n)

    def test_bad_label(self):
        for function in self.FUNCTIONS:
            for label in ("", 3, -1, None):
                with self.subTest(label=label), self.assertRaises(ValueError):
                    function(["X", label], 1)

    def test_bad_workers(self):
        for workers in (0, -2, 1.0, True):
            with self.subTest(workers=workers), self.assertRaises(ValueError):
                least_time_with_workers(["X"], 1, workers)


if __name__ == "__main__":
    unittest.main()
