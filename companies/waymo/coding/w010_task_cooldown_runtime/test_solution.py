import itertools
import random
import time
import unittest
from collections import Counter

from solution import (
    best_order,
    fixed_order_runtime,
    fixed_order_starts,
    min_runtime_any_order,
)


def is_valid(tasks, starts, cooldown, task_time, from_start):
    """Check the written rules directly, pair by pair."""
    for j in range(len(tasks)):
        if starts[j] < 0:
            return False
        if j and starts[j] < starts[j - 1] + task_time:
            return False
        for i in range(j):
            if tasks[i] == tasks[j]:
                origin = starts[i] if from_start else starts[i] + task_time
                if starts[j] < origin + cooldown:
                    return False
    return True


def brute_fixed(tasks, cooldown, task_time, from_start):
    """Try every set of start times and keep the earliest finish."""
    if not tasks:
        return 0
    horizon = len(tasks) * (task_time + cooldown)
    return min(
        starts[-1] + task_time
        for starts in itertools.combinations(range(horizon), len(tasks))
        if is_valid(tasks, starts, cooldown, task_time, from_start)
    )


def simulate(tasks, cooldown, task_time, from_start):
    """Advance one second at a time and start the next task once it is allowed."""
    now, starts = 0, []
    while len(starts) < len(tasks):
        if is_valid(tasks[: len(starts) + 1], starts + [now], cooldown, task_time, from_start):
            starts.append(now)
        now += 1
    return starts


def brute_any(tasks, cooldown, from_start, task_time=1):
    if not tasks:
        return 0
    return min(
        simulate(order, cooldown, task_time, from_start)[-1] + task_time
        for order in set(itertools.permutations(tasks))
    )


class FixedOrderTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("ABBCC", 3, 11, [0, 1, 5, 6, 10]),
            ("ABC", 3, 3, [0, 1, 2]),
            ("AAA", 3, 9, [0, 4, 8]),
            ("ABA", 3, 5, [0, 1, 4]),
            ("ABCDA", 3, 5, [0, 1, 2, 3, 4]),
            ("ABBA", 3, 7, [0, 1, 5, 6]),
            ("AAB", 0, 3, [0, 1, 2]),
            ("", 3, 0, []),
        ]
        for tasks, cooldown, total, starts in cases:
            with self.subTest(tasks=tasks):
                self.assertEqual(fixed_order_runtime(tasks, cooldown), total)
                self.assertEqual(fixed_order_starts(tasks, cooldown), starts)

    def test_default_cooldown_is_three(self):
        self.assertEqual(fixed_order_runtime("ABBCC"), 11)
        self.assertEqual(fixed_order_starts("AA"), [0, 4])

    def test_measured_from_start(self):
        self.assertEqual(fixed_order_runtime("ABBCC", 3, measured_from_start=True), 9)
        self.assertEqual(
            fixed_order_starts("ABBCC", 3, measured_from_start=True), [0, 1, 4, 5, 8]
        )

    def test_longer_tasks(self):
        self.assertEqual(fixed_order_runtime("ABBCC", 3, 2), 16)
        self.assertEqual(fixed_order_starts("ABBCC", 3, 2), [0, 2, 7, 9, 14])

    def test_cooldown_hidden_by_task_time(self):
        for cooldown in (0, 1, 4, 5):
            self.assertEqual(
                fixed_order_starts("AAA", cooldown, 5, measured_from_start=True), [0, 5, 10]
            )
        self.assertEqual(
            fixed_order_starts("AAA", 6, 5, measured_from_start=True), [0, 6, 12]
        )

    def test_exact_expiry_is_allowed(self):
        # Three other tasks fill the cooldown exactly. Two leave one idle second.
        self.assertEqual(fixed_order_starts("ABCDA", 3)[-1], 4)
        self.assertEqual(fixed_order_starts("ABCA", 3)[-1], 4)

    def test_single_task_has_no_trailing_cooldown(self):
        self.assertEqual(fixed_order_runtime("A", 100), 1)
        self.assertEqual(fixed_order_runtime("A", 100, 7), 7)

    def test_every_character_is_a_type(self):
        self.assertEqual(fixed_order_runtime("aA", 3), 2)
        self.assertEqual(fixed_order_runtime(" \u00e9 ", 3), 5)
        self.assertEqual(fixed_order_runtime("1\u0661", 3), 2)

    def test_random_against_all_start_times(self):
        rng = random.Random(10)
        for _ in range(150):
            tasks = "".join(rng.choice("ABC") for _ in range(rng.randint(0, 4)))
            cooldown, task_time = rng.randint(0, 3), rng.randint(1, 2)
            from_start = rng.random() < 0.5
            with self.subTest(tasks=tasks, c=cooldown, d=task_time, from_start=from_start):
                self.assertEqual(
                    fixed_order_runtime(
                        tasks, cooldown, task_time, measured_from_start=from_start
                    ),
                    brute_fixed(tasks, cooldown, task_time, from_start),
                )

    def test_random_against_simulation(self):
        rng = random.Random(11)
        for _ in range(300):
            tasks = "".join(rng.choice("ABCDEF") for _ in range(rng.randint(0, 14)))
            cooldown, task_time = rng.randint(0, 7), rng.randint(1, 3)
            from_start = rng.random() < 0.5
            with self.subTest(tasks=tasks, c=cooldown, d=task_time, from_start=from_start):
                self.assertEqual(
                    fixed_order_starts(
                        tasks, cooldown, task_time, measured_from_start=from_start
                    ),
                    simulate(tasks, cooldown, task_time, from_start),
                )

    def test_wait_uses_the_delayed_start_of_the_latest_task(self):
        # The second A starts late, at 4, and the third A must count from there.
        self.assertEqual(fixed_order_starts("AABA", 3), [0, 4, 5, 8])
        # The wait for B is over by the time A has caused its own wait.
        self.assertEqual(fixed_order_starts("ABAB", 3), [0, 1, 4, 5])

    def test_large_input_and_huge_cooldown(self):
        begin = time.perf_counter()
        self.assertEqual(fixed_order_runtime("ABCD" * 50_000, 3), 200_000)
        self.assertEqual(fixed_order_runtime("AB" * 1000, 10**12), 999 * (10**12 + 1) + 2)
        self.assertLess(time.perf_counter() - begin, 5)


class AnyOrderTests(unittest.TestCase):
    def check_order(self, tasks, cooldown, from_start=False):
        order = best_order(tasks, cooldown, measured_from_start=from_start)
        self.assertEqual(Counter(order), Counter(tasks))
        starts = simulate(order, cooldown, 1, from_start)
        total = starts[-1] + 1 if starts else 0
        self.assertEqual(
            total, min_runtime_any_order(tasks, cooldown, measured_from_start=from_start)
        )

    def test_known_values(self):
        cases = [
            ("ABBCC", 3, 6),
            ("AAABBB", 2, 8),
            ("AAABBBCCDD", 2, 10),
            ("AAAAAABCDEFG", 2, 16),
            ("AAAB", 3, 9),
            ("ABCDE", 3, 5),
            ("AAA", 0, 3),
            ("AAA", 3, 9),
            ("A", 50, 1),
            ("", 3, 0),
        ]
        for tasks, cooldown, expected in cases:
            with self.subTest(tasks=tasks, cooldown=cooldown):
                self.assertEqual(min_runtime_any_order(tasks, cooldown), expected)
                self.check_order(tasks, cooldown)

    def test_default_cooldown_is_three(self):
        self.assertEqual(min_runtime_any_order("ABBCC"), 6)
        self.assertEqual(sorted(best_order("ABBCC")), list("ABBCC"))

    def test_measured_from_start(self):
        self.assertEqual(min_runtime_any_order("ABBCC", 3, measured_from_start=True), 5)
        self.assertEqual(min_runtime_any_order("AAA", 0, measured_from_start=True), 3)
        self.assertEqual(min_runtime_any_order("AAA", 1, measured_from_start=True), 3)
        self.assertEqual(min_runtime_any_order("AAA", 2, measured_from_start=True), 5)

    def test_random_against_all_orders(self):
        rng = random.Random(12)
        for _ in range(120):
            tasks = "".join(rng.choice("ABCD") for _ in range(rng.randint(0, 6)))
            cooldown, from_start = rng.randint(0, 4), rng.random() < 0.5
            with self.subTest(tasks=tasks, c=cooldown, from_start=from_start):
                self.assertEqual(
                    min_runtime_any_order(tasks, cooldown, measured_from_start=from_start),
                    brute_any(tasks, cooldown, from_start),
                )
                self.check_order(tasks, cooldown, from_start)

    def test_best_order_on_longer_inputs(self):
        rng = random.Random(13)
        for _ in range(600):
            letters = "ABCDEFGH"[: rng.randint(1, 8)]
            tasks = "".join(rng.choice(letters) for _ in range(rng.randint(0, 24)))
            with self.subTest(tasks=tasks):
                self.check_order(tasks, rng.randint(0, 8), rng.random() < 0.5)

    def test_every_small_mix_of_counts_reaches_the_bound(self):
        # Covers frames below, at and above the gap, for every count pattern.
        for counts in itertools.product(range(5), repeat=4):
            tasks = "".join(kind * count for kind, count in zip("ABCD", counts))
            for cooldown in range(5):
                with self.subTest(tasks=tasks, cooldown=cooldown):
                    self.check_order(tasks, cooldown)

    def test_uneven_task_time_costs_more_than_the_unit_answer_suggests(self):
        # solution.md uses this input: with 2-second tasks and cooldown 3, the
        # scaled bound max(6 * 2, 2 * 5 + 2) is 12, but no order beats 13.
        orders = {"".join(p) for p in itertools.permutations("AAABCD")}
        self.assertEqual(min(fixed_order_runtime(o, 3, 2) for o in orders), 13)


class ValidationTests(unittest.TestCase):
    def test_bad_cooldown(self):
        functions = (
            fixed_order_runtime, fixed_order_starts, min_runtime_any_order, best_order,
        )
        for function in functions:
            for bad in (-1, 1.5, "3", None, True):
                for tasks in ("AA", ""):
                    with self.subTest(function=function.__name__, bad=bad, tasks=tasks):
                        with self.assertRaises(ValueError):
                            function(tasks, bad)

    def test_bad_task_time(self):
        for function in (fixed_order_runtime, fixed_order_starts):
            for bad in (0, -2, 1.0, None, True):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function("AA", 3, bad)


if __name__ == "__main__":
    unittest.main()
