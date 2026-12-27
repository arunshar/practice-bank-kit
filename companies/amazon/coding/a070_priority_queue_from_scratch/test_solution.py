import random
import unittest

from solution import (
    MinPriorityQueue,
    TaskPriorityQueue,
    k_largest,
    run_operations,
)

LOW = -2147483648
HIGH = 2147483647


class CountingInt(int):
    """An int that counts how many order comparisons it takes part in."""

    compared = 0

    def __lt__(self, other):
        CountingInt.compared += 1
        return int(self) < int(other)

    def __le__(self, other):
        CountingInt.compared += 1
        return int(self) <= int(other)

    def __gt__(self, other):
        CountingInt.compared += 1
        return int(self) > int(other)

    def __ge__(self, other):
        CountingInt.compared += 1
        return int(self) >= int(other)

    __hash__ = int.__hash__


def fill(values):
    queue = MinPriorityQueue()
    for value in values:
        queue.push(value)
    return queue


def drain(queue):
    result = []
    while queue.size() > 0:
        result.append(queue.pop())
    return result


class TestMinPriorityQueue(unittest.TestCase):
    def test_empty(self):
        queue = MinPriorityQueue()
        self.assertIsNone(queue.peek())
        self.assertIsNone(queue.pop())
        self.assertEqual(queue.size(), 0)

    def test_failed_pop_does_not_change_size(self):
        queue = MinPriorityQueue()
        queue.pop()
        queue.push(4)
        self.assertEqual(queue.size(), 1)
        self.assertEqual(queue.pop(), 4)

    def test_one_value_then_reuse(self):
        queue = fill([7])
        self.assertEqual(queue.pop(), 7)
        self.assertIsNone(queue.pop())
        queue.push(9)
        self.assertEqual(queue.peek(), 9)

    def test_peek_does_not_remove(self):
        queue = fill([3, 1])
        self.assertEqual([queue.peek(), queue.peek()], [1, 1])
        self.assertEqual(queue.size(), 2)

    def test_zero_is_a_value(self):
        queue = fill([0])
        self.assertEqual(queue.peek(), 0)
        self.assertEqual(queue.pop(), 0)

    def test_repeats_leave_one_at_a_time(self):
        queue = fill([2, 2, 1, 2, 1])
        self.assertEqual(drain(queue), [1, 1, 2, 2, 2])

    def test_every_small_order(self):
        from itertools import product

        for length in range(1, 7):
            for values in product(range(4), repeat=length):
                self.assertEqual(drain(fill(values)), sorted(values))
                self.assertEqual(
                    drain(MinPriorityQueue.from_values(values)), sorted(values)
                )

    def test_ends_of_the_range(self):
        self.assertEqual(drain(fill([HIGH, 0, LOW])), [LOW, 0, HIGH])

    def test_bad_values_leave_queue_unchanged(self):
        queue = fill([5])
        for bad in (LOW - 1, HIGH + 1, True, 1.0, "3", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    queue.push(bad)
                with self.assertRaises(ValueError):
                    MinPriorityQueue.from_values([1, bad])
        self.assertEqual(queue.size(), 1)
        self.assertEqual(queue.peek(), 5)

    def test_queues_are_independent(self):
        first, second = MinPriorityQueue(), MinPriorityQueue()
        first.push(1)
        self.assertEqual(second.size(), 0)

    def test_random_against_sorted_list(self):
        rng = random.Random(70)
        for trial in range(150):
            span = rng.choice([2, 10, 1000])
            start = [rng.randint(-span, span) for _ in range(rng.randint(0, 20))]
            queue, model = MinPriorityQueue.from_values(start), sorted(start)
            for _ in range(200):
                action = rng.random()
                if action < 0.5:
                    value = rng.randint(-span, span)
                    queue.push(value)
                    model.append(value)
                    model.sort()
                elif action < 0.9:
                    expected = model.pop(0) if model else None
                    self.assertEqual(queue.pop(), expected)
                self.assertEqual(queue.peek(), model[0] if model else None)
                self.assertEqual(queue.size(), len(model))
            self.assertEqual(drain(queue), model)

    def test_push_and_pop_use_few_comparisons(self):
        # 2048 values give 11 or 12 levels, so 40 is a loose limit per call.
        n = 2048
        orders = (range(n), range(n, 0, -1), random.Random(1).sample(range(n), n))
        for order in orders:
            queue = MinPriorityQueue()
            for value in order:
                CountingInt.compared = 0
                queue.push(CountingInt(value))
                self.assertLessEqual(CountingInt.compared, 40)
            for _ in range(n):
                CountingInt.compared = 0
                queue.pop()
                self.assertLessEqual(CountingInt.compared, 40)

    def test_right_child_is_the_last_item(self):
        # After one pop, the smaller child is the right one at the last index.
        self.assertEqual(drain(fill([1, 5, 2, 9])), [1, 2, 5, 9])
        queue = fill([-3, 0, -2, 4])
        self.assertEqual([queue.pop(), queue.peek()], [-3, -2])

    def test_empty_and_refill_many_times(self):
        queue = MinPriorityQueue()
        for value in (0, -1, LOW, HIGH, 0):
            queue.push(value)
            queue.push(value)
            self.assertEqual(drain(queue), [value, value])
            self.assertIsNone(queue.peek())
            self.assertIsNone(queue.pop())
            self.assertEqual(queue.size(), 0)


class TestFromValues(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertIsNone(MinPriorityQueue.from_values([]).peek())
        self.assertEqual(MinPriorityQueue.from_values([6]).peek(), 6)

    def test_copies_the_input(self):
        values = [3, 1, 2]
        queue = MinPriorityQueue.from_values(values)
        values.append(0)
        self.assertEqual(drain(queue), [1, 2, 3])
        self.assertEqual(values, [3, 1, 2, 0])

    def test_accepts_a_generator(self):
        queue = MinPriorityQueue.from_values(x for x in (2, 1))
        self.assertEqual(drain(queue), [1, 2])

    def test_build_cost_grows_linearly(self):
        # Follow-up 1 asks for a build in time proportional to n.
        for n in (512, 4096):
            values = [CountingInt(x) for x in range(n, 0, -1)]
            CountingInt.compared = 0
            queue = MinPriorityQueue.from_values(values)
            # The range check may use up to two comparisons for each value.
            self.assertLessEqual(CountingInt.compared, 5 * n)
            self.assertEqual(queue.peek(), 1)


class TestRunOperations(unittest.TestCase):
    def test_source_example(self):
        lines = [
            "8", "push 5", "push 2", "push 8", "peek", "pop", "peek", "size", "pop",
        ]
        self.assertEqual(run_operations(lines), ["2", "2", "5", "2", "5"])

    def test_second_example(self):
        lines = [
            "9", "pop", "size", "push 3", "push -1", "push -1",
            "pop", "pop", "pop", "peek",
        ]
        self.assertEqual(
            run_operations(lines), ["EMPTY", "0", "-1", "-1", "3", "EMPTY"]
        )

    def test_zero_is_not_empty(self):
        self.assertEqual(run_operations(["3", "push 0", "peek", "pop"]), ["0", "0"])

    def test_push_only_prints_nothing(self):
        self.assertEqual(run_operations(["1", "push 1"]), [])

    def test_spaces_newlines_and_trailing_blanks(self):
        lines = ["2\n", "  push   007 \n", "pop\r\n", "\n", ""]
        self.assertEqual(run_operations(lines), ["7"])

    def test_range_ends(self):
        lines = ["4", f"push {HIGH}", f"push {LOW}", "pop", "pop"]
        self.assertEqual(run_operations(lines), [str(LOW), str(HIGH)])

    def test_malformed_scripts(self):
        bad_scripts = [
            [],
            [""],
            ["0"],
            ["-1", "peek"],
            ["x", "peek"],
            ["1 1", "peek"],
            ["2", "peek"],
            ["1", "peek", "peek"],
            ["2", "peek", "", "peek"],
            ["1", "push"],
            ["1", "push 1 2"],
            ["1", "pop 1"],
            ["1", "top"],
            ["1", "PEEK"],
            ["1", "push +5"],
            ["1", "push 1_0"],
            ["1", "push 1.0"],
            ["1", "push -"],
            ["1", "push --1"],
            ["1", "push \u0663"],
            ["1", "push \u00b2"],
            ["1", f"push {HIGH + 1}"],
            ["1", f"push {LOW - 1}"],
        ]
        for lines in bad_scripts:
            with self.subTest(lines=lines):
                with self.assertRaises(ValueError):
                    run_operations(lines)

    def test_operation_limit(self):
        self.assertEqual(run_operations(["200000"] + ["size"] * 200000)[-1], "0")
        with self.assertRaises(ValueError):
            run_operations(["200001"] + ["size"] * 200001)

    def test_largest_input(self):
        n = 100000
        lines = ["200000"] + [f"push {x}" for x in range(n, 0, -1)] + ["pop"] * n
        self.assertEqual(run_operations(lines), [str(x) for x in range(1, n + 1)])


class TestKLargest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(k_largest([3, 9, 9, 1], 3), [9, 9, 3])
        self.assertEqual(k_largest([3, 1], 0), [])
        self.assertEqual(k_largest([], 0), [])
        self.assertEqual(k_largest([-3, -1, -2], 3), [-1, -2, -3])

    def test_bad_k(self):
        for k in (-1, 3, True, 1.0, None):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    k_largest([1, 2], k)

    def test_bad_value(self):
        with self.assertRaises(ValueError):
            k_largest([1, HIGH + 1], 1)

    def test_random_against_sorting(self):
        rng = random.Random(71)
        for _ in range(300):
            values = [rng.randint(-9, 9) for _ in range(rng.randint(0, 25))]
            before = list(values)
            k = rng.randint(0, len(values))
            self.assertEqual(k_largest(values, k), sorted(values, reverse=True)[:k])
            self.assertEqual(values, before)

    def test_k_zero_one_and_all_with_ties(self):
        values = [LOW, HIGH, 0, HIGH, LOW]
        self.assertEqual(k_largest(values, 0), [])
        self.assertEqual(k_largest(values, 1), [HIGH])
        self.assertEqual(k_largest(values, 5), [HIGH, HIGH, 0, LOW, LOW])


class TestTaskPriorityQueue(unittest.TestCase):
    def test_empty(self):
        queue = TaskPriorityQueue()
        self.assertIsNone(queue.peek())
        self.assertIsNone(queue.pop())
        self.assertFalse(queue.cancel("a"))
        self.assertEqual(queue.size(), 0)

    def test_equal_priorities_leave_in_arrival_order(self):
        queue = TaskPriorityQueue()
        for name in "zyxwvu":
            queue.set_priority(name, 1)
        self.assertEqual([queue.pop()[0] for _ in range(6)], list("zyxwvu"))

    def test_names_that_cannot_be_ordered(self):
        queue = TaskPriorityQueue()
        for name in ("a", 1, (2, 3), None):
            queue.set_priority(name, 0)
        self.assertEqual([queue.pop()[0] for _ in range(4)], ["a", 1, (2, 3), None])

    def test_change_keeps_arrival_place(self):
        queue = TaskPriorityQueue()
        queue.set_priority("a", 5)
        queue.set_priority("b", 1)
        queue.set_priority("a", 1)
        self.assertEqual(queue.size(), 2)
        self.assertEqual(queue.peek(), ("a", 1))

    def test_added_again_is_a_new_arrival(self):
        queue = TaskPriorityQueue()
        queue.set_priority("a", 1)
        queue.set_priority("b", 1)
        self.assertTrue(queue.cancel("a"))
        queue.set_priority("a", 1)
        self.assertEqual([queue.pop(), queue.pop()], [("b", 1), ("a", 1)])

    def test_bad_priority_changes_nothing(self):
        queue = TaskPriorityQueue()
        queue.set_priority("a", 1)
        for bad in (True, 1.5, HIGH + 1):
            with self.assertRaises(ValueError):
                queue.set_priority("a", bad)
            with self.assertRaises(ValueError):
                queue.set_priority("b", bad)
        self.assertEqual(queue.size(), 1)
        self.assertEqual(queue.pop(), ("a", 1))

    def test_cancel_moves_the_last_task_up(self):
        # Removing 11 brings 3 in from another branch, where its parent is 10.
        queue = TaskPriorityQueue()
        for priority in (0, 10, 1, 11, 12, 2, 3):
            queue.set_priority(priority, priority)
        self.assertTrue(queue.cancel(11))
        self.assertEqual([queue.pop()[0] for _ in range(6)], [0, 1, 2, 3, 10, 12])

    def test_unhashable_name_changes_nothing(self):
        queue = TaskPriorityQueue()
        with self.assertRaises(TypeError):
            queue.set_priority(["a"], 1)
        self.assertEqual(queue.size(), 0)
        self.assertIsNone(queue.pop())

    def check_cancel_then_add(self, first, gone, later):
        priorities = first + later
        queue = TaskPriorityQueue()
        for name, priority in enumerate(first):
            queue.set_priority(name, priority)
        self.assertTrue(queue.cancel(gone))
        for name, priority in enumerate(later, start=len(first)):
            queue.set_priority(name, priority)
        expected = sorted(
            (priority, name)
            for name, priority in enumerate(priorities)
            if name != gone
        )
        for priority, name in expected:
            self.assertEqual(queue.pop(), (name, priority))
        self.assertIsNone(queue.pop())

    def test_cancel_add_more_then_drain(self):
        # Tasks added after a cancel keep the result of the cancel in place,
        # so a wrong order inside the queue shows up in the drain.
        self.check_cancel_then_add([1, 4, 0, 3, 5, 2], 4, [7, 6])
        rng = random.Random(73)
        for _ in range(1000):
            size, extra = rng.randint(1, 8), rng.randint(0, 4)
            priorities = rng.sample(range(100), size + extra)
            for gone in range(size):
                self.check_cancel_then_add(
                    priorities[:size], gone, priorities[size:]
                )

    def test_random_against_scan(self):
        rng = random.Random(72)
        for _ in range(100):
            queue, model, arrivals = TaskPriorityQueue(), {}, 0

            def best():
                if not model:
                    return None
                name = min(model, key=model.get)
                return name, model[name][0]

            for _ in range(300):
                action, name = rng.random(), rng.randrange(25)
                if action < 0.6:
                    priority = rng.randint(-5, 5)
                    queue.set_priority(name, priority)
                    if name in model:
                        model[name] = (priority, model[name][1])
                    else:
                        model[name] = (priority, arrivals)
                        arrivals += 1
                elif action < 0.8:
                    self.assertEqual(queue.cancel(name), name in model)
                    model.pop(name, None)
                else:
                    expected = best()
                    self.assertEqual(queue.pop(), expected)
                    if expected is not None:
                        del model[expected[0]]
                self.assertEqual(queue.peek(), best())
                self.assertEqual(queue.size(), len(model))


if __name__ == "__main__":
    unittest.main()
