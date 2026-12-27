"""Tests for c043. They import only public names from solution."""

import random
import unittest

from solution import (
    Metrics,
    RoundRobinScheduler,
    Slice,
    Task,
    completion_times,
    round_robin,
    round_robin_with_switch_cost,
    task_metrics,
    weighted_round_robin,
)


def as_tuples(slices):
    return [tuple(piece) for piece in slices]


def tick_simulator(tasks, quantum, switch_cost=0, weights=None):
    """Slow reference: move the clock one unit at a time."""
    left = {name: burst for name, _, burst in tasks}
    line, turns = [], []
    clock, last = 0, None
    current, started, switching = None, None, 0

    def arrive():
        for name, arrival, _ in tasks:
            if arrival == clock:
                line.append(name)

    arrive()
    while any(left.values()):
        if current is None and line:
            current = line.pop(0)
            switching = switch_cost if last not in (None, current) else 0
            started = None
        if current is not None and switching == 0 and started is None:
            started = clock
        clock += 1
        arrive()
        if current is None:
            continue
        if switching:
            switching -= 1
            continue
        left[current] -= 1
        allowed = quantum * (weights[current] if weights else 1)
        if left[current] == 0 or clock - started == allowed:
            turns.append((current, started, clock))
            if left[current]:
                line.append(current)
            last, current = current, None
    return turns


def random_tasks(rng, max_tasks=6, max_arrival=14, max_burst=8):
    count = rng.randint(0, max_tasks)
    return [
        Task(f"t{i}", rng.randint(0, max_arrival), rng.randint(1, max_burst))
        for i in range(count)
    ]


EXAMPLE_1 = [Task("A", 0, 5), Task("B", 1, 3), Task("C", 2, 1)]


class RoundRobinTests(unittest.TestCase):
    def test_example_1_tie_at_end_of_turn(self):
        self.assertEqual(
            as_tuples(round_robin(EXAMPLE_1, 2)),
            [("A", 0, 2), ("B", 2, 4), ("C", 4, 5),
             ("A", 5, 7), ("B", 7, 8), ("A", 8, 9)],
        )

    def test_example_1_metrics(self):
        self.assertEqual(
            task_metrics(EXAMPLE_1, 2),
            {"A": Metrics(9, 9, 4, 0), "B": Metrics(8, 7, 4, 1),
             "C": Metrics(5, 3, 2, 2)},
        )

    def test_example_2_idle_gap_and_unmerged_turns(self):
        tasks = [Task("A", 0, 2), Task("B", 5, 4)]
        self.assertEqual(
            as_tuples(round_robin(tasks, 3)),
            [("A", 0, 2), ("B", 5, 8), ("B", 8, 9)],
        )

    def test_example_3_no_tasks(self):
        self.assertEqual(round_robin([], 1), [])
        self.assertEqual(task_metrics([], 1), {})

    def test_burst_equal_to_quantum_is_one_turn(self):
        self.assertEqual(
            as_tuples(round_robin([Task("A", 0, 4), Task("B", 0, 1)], 4)),
            [("A", 0, 4), ("B", 4, 5)],
        )

    def test_arrival_one_unit_after_the_turn_goes_behind(self):
        tasks = [Task("A", 0, 4), Task("B", 0, 2), Task("C", 3, 1)]
        self.assertEqual(
            [piece.name for piece in round_robin(tasks, 2)], ["A", "B", "A", "C"]
        )

    def test_unsorted_input_and_equal_arrivals(self):
        tasks = [Task("late", 3, 1), Task("x", 1, 1), Task("w", 1, 1)]
        self.assertEqual(
            as_tuples(round_robin(tasks, 5)),
            [("x", 1, 2), ("w", 2, 3), ("late", 3, 4)],
        )

    def test_large_quantum_is_first_come_first_served(self):
        tasks = [Task("A", 0, 7), Task("B", 1, 2), Task("C", 1, 9)]
        self.assertEqual(
            as_tuples(round_robin(tasks, 100)),
            [("A", 0, 7), ("B", 7, 9), ("C", 9, 18)],
        )

    def test_huge_idle_gap_is_fast(self):
        far = 10**15
        self.assertEqual(
            as_tuples(round_robin([Task("A", far, 1), Task("B", 0, 1)], 1)),
            [("B", 0, 1), ("A", far, far + 1)],
        )

    def test_many_tasks(self):
        tasks = [Task(str(i), 0, 3) for i in range(50_000)]
        slices = round_robin(tasks, 1)
        self.assertEqual(len(slices), 150_000)
        self.assertEqual(slices[-1], Slice("49999", 149_999, 150_000))

    def test_input_is_not_changed(self):
        tasks = [Task("B", 4, 2), Task("A", 0, 5)]
        copy = list(tasks)
        round_robin(tasks, 2)
        task_metrics(tasks, 2)
        self.assertEqual(tasks, copy)

    def test_random_against_ticks(self):
        rng = random.Random(43)
        for _ in range(1500):
            tasks, quantum = random_tasks(rng), rng.randint(1, 5)
            expected = tick_simulator(tasks, quantum)
            self.assertEqual(as_tuples(round_robin(tasks, quantum)), expected)
            metrics = task_metrics(tasks, quantum)
            self.assertEqual(list(metrics), [task.name for task in tasks])
            for name, arrival, burst in tasks:
                mine = [turn for turn in expected if turn[0] == name]
                done = mine[-1][2]
                self.assertEqual(
                    tuple(metrics[name]),
                    (done, done - arrival, done - arrival - burst,
                     mine[0][1] - arrival),
                )


class ValidationTests(unittest.TestCase):
    def test_bad_quantum(self):
        for bad in (0, -1, 1.5, True, "2", None):
            with self.subTest(bad=bad):
                for call in (
                    lambda: round_robin([], bad),
                    lambda: task_metrics([], bad),
                    lambda: round_robin_with_switch_cost([], bad, 0),
                    lambda: weighted_round_robin([], bad, {}),
                    lambda: completion_times([], bad),
                    lambda: RoundRobinScheduler(bad),
                ):
                    with self.assertRaises(ValueError):
                        call()

    def test_bad_tasks(self):
        bad_lists = (
            [Task("A", -1, 1)],
            [Task("A", 0, 0)],
            [Task("A", 0, -2)],
            [Task("A", 0.5, 1)],
            [Task("A", 0, True)],
            [Task(7, 0, 1)],
            [Task("A", 0, 1), Task("A", 3, 1)],
        )
        for tasks in bad_lists:
            with self.subTest(tasks=tasks):
                with self.assertRaises(ValueError):
                    round_robin(tasks, 1)
                with self.assertRaises(ValueError):
                    task_metrics(tasks, 1)
                with self.assertRaises(ValueError):
                    round_robin_with_switch_cost(tasks, 1, 0)

    def test_bad_switch_cost(self):
        for bad in (-1, 0.5, True):
            with self.assertRaises(ValueError):
                round_robin_with_switch_cost([], 1, bad)

    def test_bad_weights(self):
        tasks = [Task("A", 0, 1), Task("B", 0, 1)]
        for weights in ({"A": 1}, {"A": 1, "B": 0}, {"A": 1, "B": -1},
                        {"A": 1, "B": 1, "C": 1}, {"A": 1, "B": 1.5}):
            with self.subTest(weights=weights):
                with self.assertRaises(ValueError):
                    weighted_round_robin(tasks, 1, weights)

    def test_bad_bursts(self):
        for bad in (0, -3, 2.0, True):
            with self.assertRaises(ValueError):
                completion_times([1, bad], 2)


class SwitchCostTests(unittest.TestCase):
    def test_example(self):
        tasks = [Task("A", 0, 3), Task("B", 0, 2)]
        self.assertEqual(
            as_tuples(round_robin_with_switch_cost(tasks, 2, 1)),
            [("A", 0, 2), ("B", 3, 5), ("A", 6, 7)],
        )

    def test_same_task_pays_nothing(self):
        self.assertEqual(
            as_tuples(round_robin_with_switch_cost([Task("A", 2, 4)], 2, 9)),
            [("A", 2, 4), ("A", 4, 6)],
        )

    def test_cost_is_paid_after_an_idle_gap(self):
        tasks = [Task("A", 0, 1), Task("B", 10, 1)]
        self.assertEqual(
            as_tuples(round_robin_with_switch_cost(tasks, 2, 3)),
            [("A", 0, 1), ("B", 13, 14)],
        )

    def test_random_against_ticks(self):
        rng = random.Random(44)
        for _ in range(1000):
            tasks, quantum = random_tasks(rng), rng.randint(1, 4)
            cost = rng.randint(0, 3)
            self.assertEqual(
                as_tuples(round_robin_with_switch_cost(tasks, quantum, cost)),
                tick_simulator(tasks, quantum, switch_cost=cost),
            )


    def test_arrivals_during_a_switch_and_at_its_end(self):
        # The switch to B lasts from 2 to 5. C and D arrive inside it and at its end.
        tasks = [Task("D", 5, 1), Task("A", 0, 3), Task("B", 1, 3), Task("C", 3, 1)]
        self.assertEqual(
            as_tuples(round_robin_with_switch_cost(tasks, 2, 3)),
            [("A", 0, 2), ("B", 5, 7), ("A", 10, 11), ("C", 14, 15),
             ("D", 18, 19), ("B", 22, 23)],
        )


class WeightTests(unittest.TestCase):
    def test_example(self):
        tasks = [Task("A", 0, 4), Task("B", 0, 2)]
        self.assertEqual(
            as_tuples(weighted_round_robin(tasks, 1, {"A": 2, "B": 1})),
            [("A", 0, 2), ("B", 2, 3), ("A", 3, 5), ("B", 5, 6)],
        )

    def test_random_against_ticks(self):
        rng = random.Random(45)
        for _ in range(1000):
            tasks, quantum = random_tasks(rng), rng.randint(1, 3)
            weights = {task.name: rng.randint(1, 3) for task in tasks}
            self.assertEqual(
                as_tuples(weighted_round_robin(tasks, quantum, weights)),
                tick_simulator(tasks, quantum, weights=weights),
            )


class LiveSchedulerTests(unittest.TestCase):
    def test_submit_run_cancel(self):
        scheduler = RoundRobinScheduler(2)
        self.assertIsNone(scheduler.run_slice())
        self.assertEqual((scheduler.now, len(scheduler)), (0, 0))
        scheduler.submit("A", 3)
        scheduler.submit("B", 5)
        self.assertEqual(scheduler.run_slice(), Slice("A", 0, 2))
        scheduler.submit("C", 2)  # goes behind A, whose turn already ended
        self.assertEqual(len(scheduler), 3)
        self.assertIs(scheduler.cancel("B"), True)
        self.assertIs(scheduler.cancel("B"), False)
        self.assertEqual(scheduler.run_slice(), Slice("A", 2, 3))
        self.assertEqual(scheduler.run_slice(), Slice("C", 3, 5))
        self.assertIsNone(scheduler.run_slice())
        self.assertEqual((scheduler.now, len(scheduler)), (5, 0))

    def test_names_can_be_used_again(self):
        scheduler = RoundRobinScheduler(1)
        scheduler.submit("A", 1)
        with self.assertRaises(ValueError):
            scheduler.submit("A", 1)
        scheduler.run_slice()
        self.assertIs(scheduler.cancel("A"), False)
        scheduler.submit("A", 1)
        scheduler.cancel("A")
        scheduler.submit("A", 2)
        self.assertEqual(scheduler.run_slice(), Slice("A", 1, 2))

    def test_bad_submit(self):
        scheduler = RoundRobinScheduler(1)
        for name, burst in (("A", 0), ("A", -1), ("A", True), (3, 1)):
            with self.assertRaises(ValueError):
                scheduler.submit(name, burst)
        self.assertEqual(len(scheduler), 0)

    def test_bad_cancel(self):
        scheduler = RoundRobinScheduler(1)
        scheduler.submit("A", 1)
        for name in (3, None, ["A"]):
            with self.subTest(name=name), self.assertRaises(ValueError):
                scheduler.cancel(name)
        self.assertEqual(len(scheduler), 1)

    def test_random_against_a_plain_list(self):
        rng = random.Random(46)
        for _ in range(200):
            quantum = rng.randint(1, 4)
            scheduler, model, clock = RoundRobinScheduler(quantum), [], 0
            for _ in range(60):
                action = rng.random()
                name = f"t{rng.randint(0, 7)}"
                names = [entry[0] for entry in model]
                if action < 0.4:
                    burst = rng.randint(1, 9)
                    if name in names:
                        with self.assertRaises(ValueError):
                            scheduler.submit(name, burst)
                    else:
                        scheduler.submit(name, burst)
                        model.append([name, burst])
                elif action < 0.55:
                    self.assertIs(scheduler.cancel(name), name in names)
                    model = [entry for entry in model if entry[0] != name]
                elif not model:
                    self.assertIsNone(scheduler.run_slice())
                else:
                    head, left = model.pop(0)
                    used = min(left, quantum)
                    self.assertEqual(
                        scheduler.run_slice(), Slice(head, clock, clock + used)
                    )
                    clock += used
                    if left > used:
                        model.append([head, left - used])
                self.assertEqual((scheduler.now, len(scheduler)), (clock, len(model)))

    def test_many_cancels_are_fast(self):
        scheduler = RoundRobinScheduler(1)
        for i in range(100_000):
            scheduler.submit(str(i), 1)
        for i in range(99_999, 0, -1):
            self.assertTrue(scheduler.cancel(str(i)))
        self.assertEqual(scheduler.run_slice(), Slice("0", 0, 1))


class CompletionTimeTests(unittest.TestCase):
    def test_equal_bursts_against_the_turns(self):
        for quantum in (1, 2, 3, 7, 8):
            bursts = [7] * 33 + [1] + [14] * 33
            tasks = [Task(str(i), 0, burst) for i, burst in enumerate(bursts)]
            metrics = task_metrics(tasks, quantum)
            self.assertEqual(
                completion_times(bursts, quantum),
                [metrics[task.name].completion for task in tasks],
            )

    def test_examples(self):
        self.assertEqual(completion_times([5, 3, 1], 2), [9, 8, 5])
        self.assertEqual(completion_times([], 2), [])
        self.assertEqual(completion_times([7], 2), [7])

    def test_exact_multiples_of_the_quantum(self):
        self.assertEqual(completion_times([4, 2, 4], 2), [8, 4, 10])

    def test_huge_bursts(self):
        big = 10**15
        self.assertEqual(completion_times([big, 1, big], 1), [2 * big, 2, 2 * big + 1])

    def test_many_tasks(self):
        rng = random.Random(47)
        bursts = [rng.randint(1, 10**12) for _ in range(50_000)]
        self.assertEqual(max(completion_times(bursts, 7)), sum(bursts))

    def test_random_against_ticks(self):
        rng = random.Random(48)
        for _ in range(1500):
            bursts = [rng.randint(1, 12) for _ in range(rng.randint(0, 8))]
            quantum = rng.randint(1, 5)
            tasks = [(str(i), 0, burst) for i, burst in enumerate(bursts)]
            done = {name: end for name, _, end in tick_simulator(tasks, quantum)}
            self.assertEqual(
                completion_times(bursts, quantum),
                [done[str(i)] for i in range(len(bursts))],
            )


if __name__ == "__main__":
    unittest.main()
