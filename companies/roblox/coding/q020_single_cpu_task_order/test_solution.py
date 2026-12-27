"""Tests for q020. Slow reference models live in this file."""

import random
import unittest

from solution import (
    get_multi_cpu_schedule,
    get_order,
    get_preemptive_segments,
    get_schedule,
)

EXAMPLE_1 = [[0, 6], [1, 4], [2, 2], [3, 2]]


def slow_schedule(tasks):
    """Scan every unfinished task before each choice."""
    left = set(range(len(tasks)))
    clock, out = 0, []
    while left:
        ready = [i for i in left if tasks[i][0] <= clock]
        if not ready:
            clock += 1
            continue
        best = min(ready, key=lambda i: (tasks[i][1], i))
        out.append((best, clock, clock + tasks[best][1]))
        clock += tasks[best][1]
        left.remove(best)
    return out


def slow_preemptive(tasks):
    """Advance one time unit per step."""
    left = [p for _, p in tasks]
    clock, running, out = 0, None, []
    while any(left):
        ready = [i for i in range(len(tasks)) if left[i] and tasks[i][0] <= clock]
        if ready:
            best = min(ready, key=lambda i: (left[i], i))
            if running is None or left[running] == 0 or left[best] < left[running]:
                running = best
            left[running] -= 1
            if out and out[-1][0] == running and out[-1][2] == clock:
                out[-1] = (running, out[-1][1], clock + 1)
            else:
                out.append((running, clock, clock + 1))
        clock += 1
    return out


def slow_multi(tasks, cpu_count):
    """Advance one time unit per step and scan all CPUs and tasks."""
    free_at = [0] * cpu_count
    left = set(range(len(tasks)))
    clock, out = 0, []
    while left:
        for cpu in range(cpu_count):
            ready = [i for i in left if tasks[i][0] <= clock]
            if free_at[cpu] <= clock and ready:
                best = min(ready, key=lambda i: (tasks[i][1], i))
                left.remove(best)
                free_at[cpu] = clock + tasks[best][1]
                out.append((best, cpu, clock, free_at[cpu]))
        clock += 1
    return out


def random_tasks(rng):
    size = rng.randint(0, 9)
    span = rng.choice([0, 3, 12, 40])
    longest = rng.choice([1, 3, 9])
    return [[rng.randint(0, span), rng.randint(1, longest)] for _ in range(size)]


class OrderTests(unittest.TestCase):
    def test_example_1_waiting_tasks_and_tie(self):
        self.assertEqual(get_order(EXAMPLE_1), [0, 2, 3, 1])

    def test_example_2_unsorted_input_and_idle_gaps(self):
        self.assertEqual(get_order([[10, 3], [2, 5], [10, 1]]), [1, 2, 0])

    def test_example_3_arrival_at_finish_time(self):
        self.assertEqual(get_order([[0, 3], [1, 5], [3, 1]]), [0, 2, 1])

    def test_example_4_all_equal(self):
        self.assertEqual(get_order([[4, 2], [4, 2], [4, 2]]), [0, 1, 2])

    def test_arrival_just_after_finish_is_too_late(self):
        self.assertEqual(get_order([[0, 3], [1, 5], [4, 1]]), [0, 1, 2])

    def test_tie_uses_index_and_not_enqueue_time(self):
        # Task 2 blocks the CPU. Task 1 then arrives before task 0.
        self.assertEqual(get_order([[2, 4], [1, 4], [0, 5]]), [2, 0, 1])

    def test_empty_and_single(self):
        self.assertEqual(get_order([]), [])
        self.assertEqual(get_order([(7, 1)]), [0])

    def test_large_times(self):
        big = 10**9
        self.assertEqual(get_order([[big, big], [0, big], [big, big - 1]]), [1, 2, 0])

    def test_input_is_not_changed(self):
        tasks = [[5, 2], [1, 3], [5, 1]]
        get_order(tasks)
        self.assertEqual(tasks, [[5, 2], [1, 3], [5, 1]])

    def test_many_tasks_at_once(self):
        rng = random.Random(3)
        size = 100_000
        tasks = [[0, rng.randint(1, 10**9)] for _ in range(size)]
        expected = sorted(range(size), key=lambda i: (tasks[i][1], i))
        self.assertEqual(get_order(tasks), expected)

    def test_random_against_slow_model(self):
        rng = random.Random(20)
        for _ in range(3000):
            tasks = random_tasks(rng)
            expected = slow_schedule(tasks)
            self.assertEqual(get_schedule(tasks), expected, tasks)
            self.assertEqual(get_order(tasks), [row[0] for row in expected], tasks)


class ScheduleTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(
            get_schedule(EXAMPLE_1), [(0, 0, 6), (2, 6, 8), (3, 8, 10), (1, 10, 14)]
        )

    def test_idle_gap_is_visible(self):
        self.assertEqual(get_schedule([[9, 1], [2, 3]]), [(1, 2, 5), (0, 9, 10)])

    def test_empty(self):
        self.assertEqual(get_schedule([]), [])


class PreemptiveTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(
            get_preemptive_segments(EXAMPLE_1),
            [(0, 0, 1), (1, 1, 2), (2, 2, 4), (3, 4, 6), (1, 6, 9), (0, 9, 14)],
        )

    def test_equal_time_left_does_not_interrupt(self):
        # At time 2, task 1 has 3 units left and task 0 needs exactly 3.
        self.assertEqual(
            get_preemptive_segments([[2, 3], [0, 5]]), [(1, 0, 5), (0, 5, 8)]
        )

    def test_one_unit_less_interrupts(self):
        self.assertEqual(
            get_preemptive_segments([[2, 2], [0, 5]]),
            [(1, 0, 2), (0, 2, 4), (1, 4, 7)],
        )

    def test_two_arrivals_at_the_same_moment(self):
        self.assertEqual(
            get_preemptive_segments([[0, 9], [1, 4], [1, 2]]),
            [(0, 0, 1), (2, 1, 3), (1, 3, 7), (0, 7, 15)],
        )

    def test_arrival_at_finish_and_idle_gap(self):
        self.assertEqual(
            get_preemptive_segments([[0, 2], [2, 1], [8, 1]]),
            [(0, 0, 2), (1, 2, 3), (2, 8, 9)],
        )

    def test_empty(self):
        self.assertEqual(get_preemptive_segments([]), [])

    def test_random_against_slow_model(self):
        rng = random.Random(21)
        for _ in range(3000):
            tasks = random_tasks(rng)
            self.assertEqual(
                get_preemptive_segments(tasks), slow_preemptive(tasks), tasks
            )


class MultiCpuTests(unittest.TestCase):
    def test_example_1_with_two_cpus(self):
        self.assertEqual(
            get_multi_cpu_schedule(EXAMPLE_1, 2),
            [(0, 0, 0, 6), (1, 1, 1, 5), (2, 1, 5, 7), (3, 0, 6, 8)],
        )

    def test_cpus_that_free_up_together_use_the_smallest_number(self):
        self.assertEqual(
            get_multi_cpu_schedule([[0, 2], [0, 2], [2, 5], [2, 1]], 2),
            [(0, 0, 0, 2), (1, 1, 0, 2), (3, 0, 2, 3), (2, 1, 2, 7)],
        )

    def test_far_more_cpus_than_tasks(self):
        self.assertEqual(
            get_multi_cpu_schedule([[0, 2], [0, 1]], 10**12),
            [(1, 0, 0, 1), (0, 1, 0, 2)],
        )

    def test_empty(self):
        self.assertEqual(get_multi_cpu_schedule([], 3), [])

    def test_bad_cpu_count(self):
        for bad in (0, -1, True, 2.0, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                get_multi_cpu_schedule([[0, 1]], bad)
            with self.subTest(bad=bad, tasks="empty"), self.assertRaises(ValueError):
                get_multi_cpu_schedule([], bad)

    def test_random_against_slow_model(self):
        rng = random.Random(22)
        for _ in range(3000):
            tasks = random_tasks(rng)
            cpus = rng.randint(1, 4)
            got = get_multi_cpu_schedule(tasks, cpus)
            self.assertEqual(got, slow_multi(tasks, cpus), (tasks, cpus))
            if cpus == 1:
                self.assertEqual([(i, s, f) for i, _, s, f in got], get_schedule(tasks))


class ValidationTests(unittest.TestCase):
    def test_bad_tasks(self):
        functions = (
            get_order,
            get_schedule,
            get_preemptive_segments,
            lambda tasks: get_multi_cpu_schedule(tasks, 2),
        )
        bad_tasks = (
            [-1, 2], [0, 0], [0, -3], [0], [0, 1, 2], [0.0, 1],
            [0, 1.5], [True, 1], [0, True], ["0", 1], [None, 1], "01", 5,
        )
        for position, function in enumerate(functions):
            for bad in bad_tasks:
                with self.subTest(function=position, bad=bad):
                    with self.assertRaises(ValueError):
                        function([[0, 1], bad])

    def test_smallest_valid_times(self):
        self.assertEqual(get_schedule([[0, 1]]), [(0, 0, 1)])


class AdversarialTests(unittest.TestCase):
    def test_every_arrival_interrupts(self):
        # This input reaches the largest number of runs, which is 2n - 1.
        n = 2000
        tasks = [[i, 2 * (n - i)] for i in range(n)]
        runs = get_preemptive_segments(tasks)
        self.assertEqual(len(runs), 2 * n - 1)
        self.assertEqual([row[0] for row in runs],
                         list(range(n)) + list(range(n - 2, -1, -1)))
        self.assertEqual(sum(end - start for _, start, end in runs),
                         sum(p for _, p in tasks))

    def test_paused_task_ties_with_a_new_one(self):
        # At time 2, tasks 0 and 2 both need 4 units, and task 1 needs 1.
        self.assertEqual(
            get_preemptive_segments([[2, 4], [2, 1], [0, 6]]),
            [(2, 0, 2), (1, 2, 3), (0, 3, 7), (2, 7, 11)],
        )
        self.assertEqual(
            get_preemptive_segments([[0, 6], [2, 1], [2, 4]]),
            [(0, 0, 2), (1, 2, 3), (0, 3, 7), (2, 7, 11)],
        )

    def test_huge_idle_gap_and_values(self):
        big = 10**18
        tasks = [[big, 1], [0, 1], [big, big]]
        expected = [(1, 0, 1), (0, big, big + 1), (2, big + 1, 2 * big + 1)]
        self.assertEqual(get_schedule(tasks), expected)
        self.assertEqual(get_preemptive_segments(tasks), expected)
        self.assertEqual(
            get_multi_cpu_schedule(tasks, 2),
            [(1, 0, 0, 1), (0, 0, big, big + 1), (2, 1, big, 2 * big)],
        )

    def test_text_digits_are_rejected(self):
        for bad in (["\u0660", 1], [0, "\u0661"], {0, 1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                get_order([bad])


if __name__ == "__main__":
    unittest.main()
