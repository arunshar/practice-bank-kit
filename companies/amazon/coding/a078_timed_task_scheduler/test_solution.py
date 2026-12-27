import gc
import json
import random
import threading
import time
import types
import unittest

from solution import (
    BackgroundScheduler,
    TaskScheduler,
    run_commands,
    run_commands_with_cooldown,
    run_json,
)

BIG = 10**18


def brute_force(commands):
    """Follow the rules literally with a list that is scanned every time."""
    pending, out = [], []

    def run(is_due):
        while True:
            due = [task for task in pending if is_due(task[0])]
            if not due:
                return
            first = min(due, key=lambda task: task[:2])
            pending.remove(first)
            out.append((first[0], first[2]))

    for number, command in enumerate(commands):
        now = command[1]
        run(lambda run_at: run_at < now)
        if command[0] == "schedule":
            pending.append((command[3], number, command[2]))
        else:
            pending[:] = [task for task in pending if task[2] != command[2]]
        run(lambda run_at: run_at == now)
    run(lambda run_at: True)
    return out


def brute_force_cooldown(commands, cooldown):
    """Step through every instant, one at a time."""
    by_time = {command[1]: (n, command) for n, command in enumerate(commands)}
    last_command = max(by_time, default=-1)
    pending, last_start, out = [], {}, []
    now = 0
    while now <= last_command or pending:
        if now in by_time:
            number, command = by_time[now]
            if command[0] == "schedule":
                pending.append((command[3], number, command[2], command[4]))
            else:
                pending = [task for task in pending if task[2] != command[2]]
        while True:
            ready = [
                task
                for task in pending
                if task[0] <= now
                and (task[3] not in last_start or now - last_start[task[3]] >= cooldown)
            ]
            if not ready:
                break
            first = min(ready)
            pending.remove(first)
            last_start[first[3]] = now
            out.append((now, first[2]))
        now += 1
    return out


def random_commands(rng, kinds=None):
    commands, now, ids = [], rng.randint(0, 2), []
    for i in range(rng.randint(0, 14)):
        if ids and rng.random() < 0.4:
            commands.append(["cancel", now, rng.choice(ids + ["ghost"])])
        else:
            task_id = f"t{rng.randint(0, 9)}-{i}"
            ids.append(task_id)
            command = ["schedule", now, task_id, now + rng.randint(0, 8)]
            if kinds:
                command.append(rng.choice(kinds))
            commands.append(command)
        now += rng.randint(1, 3)
    return commands


class RunCommandsTest(unittest.TestCase):
    def test_source_example(self):
        text = '{"commands":[["schedule",0,"A",5],["schedule",1,"B",3],["cancel",2,"A"]]}'
        self.assertEqual(run_json(text), '[[3,"B"]]')

    def test_cancel_at_due_time_wins(self):
        self.assertEqual(run_commands([["schedule", 0, "A", 5], ["cancel", 5, "A"]]), [])

    def test_cancel_after_due_time_is_too_late(self):
        commands = [["schedule", 0, "A", 5], ["cancel", 6, "A"]]
        self.assertEqual(run_commands(commands), [(5, "A")])

    def test_ties_follow_submission_order_and_not_the_id(self):
        commands = [["schedule", 0, "Z", 4], ["schedule", 1, "A", 4], ["schedule", 4, "M", 4]]
        self.assertEqual(run_commands(commands), [(4, "Z"), (4, "A"), (4, "M")])

    def test_task_due_on_arrival(self):
        commands = [["schedule", 3, "A", 3], ["cancel", 4, "A"]]
        self.assertEqual(run_commands(commands), [(3, "A")])

    def test_no_op_cancels(self):
        commands = [
            ["cancel", 0, "A"],  # unknown now, so the later task still runs
            ["schedule", 1, "A", 9],
            ["schedule", 2, "B", 3],
            ["cancel", 4, "B"],  # already executed
            ["schedule", 5, "C", 8],
            ["cancel", 6, "C"],
            ["cancel", 7, "C"],  # already cancelled
        ]
        self.assertEqual(run_commands(commands), [(3, "B"), (9, "A")])

    def test_empty_and_largest_times(self):
        self.assertEqual(run_commands([]), [])
        self.assertEqual(run_json('{"commands":[]}'), "[]")
        self.assertEqual(run_commands([["schedule", 0, "A", BIG]]), [(BIG, "A")])
        self.assertEqual(run_commands([["schedule", 0, "A", BIG], ["cancel", BIG, "A"]]), [])

    def test_id_lengths(self):
        self.assertEqual(run_commands([["schedule", 0, "x" * 100, 1]]), [(1, "x" * 100)])
        for bad in ("", "x" * 101, 7, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run_commands([["schedule", 0, bad, 1]])

    def test_bad_commands(self):
        bad_inputs = [
            [["schedule", 0, "A"]],
            [["schedule", 0, "A", 1, 2]],
            [["cancel", 0, "A", 1]],
            [["cancel", 0]],
            [[]],
            ["cancel"],
            [["pause", 0, "A"]],
            [[["x"], 0, "A"]],
            [["schedule", -1, "A", 1]],
            [["schedule", 5, "A", 4]],
            [["schedule", 0, "A", BIG + 1]],
            [["schedule", 0, "A", 1.5]],
            [["schedule", 0, "A", True]],
            [["schedule", "0", "A", 1]],
            [["cancel", 3, "A"], ["cancel", 3, "A"]],
            [["cancel", 3, "A"], ["cancel", 2, "A"]],
            [["schedule", 0, "A", 5], ["schedule", 1, "A", 6]],
            [["schedule", 0, "A", 1], ["schedule", 3, "A", 6]],
        ]
        for commands in bad_inputs:
            with self.subTest(commands=commands), self.assertRaises(ValueError):
                run_commands(commands)
        for text in ("nonsense", "[]", "{}", '{"commands":3}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_json(text)

    def test_cancel_at_due_time_spares_the_other_tied_tasks(self):
        commands = [
            ["schedule", 0, "A", 5],
            ["schedule", 1, "B", 5],
            ["schedule", 2, "C", 4],
            ["cancel", 5, "A"],
            ["cancel", 6, "B"],  # too late, because B ran at 5
        ]
        self.assertEqual(run_commands(commands), [(4, "C"), (5, "B")])

    def test_non_ascii_digits(self):
        # The id is free text, but a time must be an integer.
        self.assertEqual(run_commands([["schedule", 0, "\u0663", 1]]), [(1, "\u0663")])
        with self.assertRaises(ValueError):
            run_commands([["schedule", 0, "A", "\u0663"]])

    def test_deeply_nested_text(self):
        # Middle depths parse, but printing the value would overflow the stack.
        for depth in (1000, 60_000, 90_000, 1_000_000):
            nested = "[" * depth + "]" * depth
            for text in (nested, '{"commands":[' + nested + ']}'):
                with self.subTest(depth=depth), self.assertRaises(ValueError):
                    run_json(text)

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(4000):
            commands = random_commands(rng)
            self.assertEqual(run_commands(commands), brute_force(commands), commands)

    def test_full_size_input(self):
        rng = random.Random(1)
        commands, expected = [], []
        for i in range(50_000):
            run_at = BIG - rng.randint(0, 1000)
            commands.append(["schedule", 2 * i, f"t{i}", run_at])
            if i % 3:
                commands.append(["cancel", 2 * i + 1, f"t{i}"])
            else:
                expected.append((run_at, i))
        want = [(run_at, f"t{i}") for run_at, i in sorted(expected)]
        self.assertEqual(run_commands(commands), want)


def objects_held(root):
    """Count the objects that root keeps in memory, leaving out code and modules."""
    code = (type, types.ModuleType, types.FunctionType, types.BuiltinFunctionType)
    seen, todo = {id(root)}, [root]
    while todo:
        for item in gc.get_referents(todo.pop()):
            if id(item) not in seen and not isinstance(item, code):
                seen.add(id(item))
                todo.append(item)
    return len(seen)


class TaskSchedulerTest(unittest.TestCase):
    def test_due_boundary(self):
        s = TaskScheduler()
        s.schedule("A", 5)
        s.schedule("B", 4)
        self.assertEqual(s.execute_due_tasks(4), [(4, "B")])
        self.assertEqual(s.execute_due_tasks(5), [(5, "A")])
        self.assertEqual(s.execute_due_tasks(5), [])

    def test_cancel_result_and_count(self):
        s = TaskScheduler()
        s.schedule("A", 1)
        s.schedule("B", 1)
        self.assertEqual(s.pending_count(), 2)
        self.assertIs(s.cancel("A"), True)
        self.assertIs(s.cancel("A"), False)
        self.assertIs(s.cancel("ghost"), False)
        self.assertEqual(s.execute_due_tasks(1), [(1, "B")])
        self.assertIs(s.cancel("B"), False)
        self.assertEqual(s.pending_count(), 0)

    def test_reused_id_keeps_only_the_new_time(self):
        s = TaskScheduler()
        s.schedule("A", 3)
        s.cancel("A")
        s.schedule("A", 7)
        self.assertEqual(s.execute_due_tasks(5), [])
        self.assertEqual(s.execute_due_tasks(9), [(7, "A")])
        s.schedule("A", 9)
        self.assertEqual(s.execute_due_tasks(9), [(9, "A")])

    def test_errors(self):
        s = TaskScheduler()
        s.schedule("A", 5)
        with self.assertRaises(ValueError):
            s.schedule("A", 6)
        with self.assertRaises(ValueError):
            s.schedule("B", -1)
        s.execute_due_tasks(5)
        with self.assertRaises(ValueError):
            s.execute_due_tasks(4)
        with self.assertRaises(ValueError):
            s.schedule("B", 4)
        s.schedule("B", 5)
        self.assertEqual(s.execute_due_tasks(5), [(5, "B")])

    def test_memory_follows_pending_tasks(self):
        s = TaskScheduler()
        s.schedule("keep", BIG)
        for i in range(20_000):
            s.schedule(f"t{i}", BIG - 1)
            s.cancel(f"t{i}")
            if i % 1000 == 999:
                self.assertLess(objects_held(s), 2000)
        self.assertEqual(s.execute_due_tasks(BIG), [(BIG, "keep")])

    def test_memory_bound_holds_after_execution(self):
        s = TaskScheduler()
        for i in range(5000):
            s.schedule(f"near{i}", 1)
            s.schedule(f"far{i}", 100)
        for i in range(10, 5000):  # the earliest far tasks stay pending
            s.cancel(f"far{i}")
        self.assertEqual(len(s.execute_due_tasks(1)), 5000)
        self.assertLess(objects_held(s), 2000)
        self.assertEqual(
            s.execute_due_tasks(100), [(100, f"far{i}") for i in range(10)]
        )


class CooldownTest(unittest.TestCase):
    def test_example(self):
        commands = [
            ["schedule", 0, "A", 5, "mail"],
            ["schedule", 1, "B", 5, "mail"],
            ["schedule", 2, "C", 6, "log"],
        ]
        self.assertEqual(
            run_commands_with_cooldown(commands, 3), [(5, "A"), (6, "C"), (8, "B")]
        )

    def test_cancel_while_waiting_for_the_kind(self):
        base = [["schedule", 0, "A", 5, "k"], ["schedule", 1, "B", 5, "k"]]
        self.assertEqual(
            run_commands_with_cooldown(base + [["cancel", 8, "B"]], 3), [(5, "A")]
        )
        self.assertEqual(
            run_commands_with_cooldown(base + [["cancel", 9, "B"]], 3),
            [(5, "A"), (8, "B")],
        )

    def test_zero_cooldown_matches_the_base_problem(self):
        rng = random.Random(5)
        for _ in range(500):
            commands = random_commands(rng, ["x", "y"])
            plain = [command[:4] for command in commands]
            self.assertEqual(run_commands_with_cooldown(commands, 0), run_commands(plain))

    def test_random_against_brute_force(self):
        rng = random.Random(130)
        for _ in range(3000):
            commands = random_commands(rng, ["x", "y", "z"][: rng.randint(1, 3)])
            cooldown = rng.randint(0, 6)
            self.assertEqual(
                run_commands_with_cooldown(commands, cooldown),
                brute_force_cooldown(commands, cooldown),
                (commands, cooldown),
            )

    def test_many_tasks_of_one_kind(self):
        n = 30_000
        # Each new task is due earlier than all the older ones.
        commands = [["schedule", i, f"t{i}", 3 * n - i, "k"] for i in range(n)]
        got = run_commands_with_cooldown(commands, 10)
        first = 2 * n + 1
        self.assertEqual(got, [(first + 10 * j, f"t{n - 1 - j}") for j in range(n)])

    def test_errors(self):
        good = ["schedule", 0, "A", 5, "k"]
        with self.assertRaises(ValueError):
            run_commands_with_cooldown([good], -1)
        for bad in (good[:4], good[:4] + [""], ["schedule", 6, "B", 5, "k"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run_commands_with_cooldown([bad], 1)
        with self.assertRaises(ValueError):
            run_commands_with_cooldown([good, ["schedule", 1, "A", 7, "k"]], 1)


class BackgroundSchedulerTest(unittest.TestCase):
    def test_order_cancel_and_not_early(self):
        log, done = [], threading.Event()
        begin = time.monotonic()
        with BackgroundScheduler() as s:
            s.schedule("late", 0.4, lambda: (log.append("late"), done.set()))
            s.schedule("dropped", 0.3, lambda: log.append("dropped"))
            s.schedule("early", 0.03, lambda: log.append("early"))
            self.assertIs(s.cancel("dropped"), True)
            self.assertIs(s.cancel("dropped"), False)
            self.assertTrue(done.wait(5))
            self.assertGreaterEqual(time.monotonic() - begin, 0.4)
            self.assertIs(s.cancel("late"), False)
        self.assertEqual(log, ["early", "late"])

    def test_short_delay_is_not_early(self):
        done = threading.Event()
        with BackgroundScheduler() as s:
            begin = time.monotonic()
            s.schedule("A", 0.04, done.set)
            self.assertTrue(done.wait(5))
            self.assertGreaterEqual(time.monotonic() - begin, 0.04)

    def test_new_earliest_task_wakes_the_scheduler(self):
        done = threading.Event()
        with BackgroundScheduler() as s:
            s.schedule("far", 3600, lambda: None)
            time.sleep(0.05)
            s.schedule("near", 0.0, done.set)
            self.assertTrue(done.wait(2))

    def test_a_failing_action_does_not_stop_the_rest(self):
        done = threading.Event()

        def fail():
            raise KeyError("boom")

        with BackgroundScheduler() as s:
            s.schedule("bad", 0, fail)
            s.schedule("good", 0.02, done.set)
            self.assertTrue(done.wait(5))
            failures = s.failures()
        self.assertEqual([task_id for task_id, _ in failures], ["bad"])
        self.assertIsInstance(failures[0][1], KeyError)

    def test_action_can_schedule_and_running_task_cannot_be_cancelled(self):
        started, release, done = (threading.Event() for _ in range(3))
        with BackgroundScheduler() as s:

            def first():
                s.schedule("second", 0, done.set)
                started.set()
                release.wait(5)

            s.schedule("first", 0, first)
            self.assertTrue(started.wait(5))
            self.assertIs(s.cancel("first"), False)
            self.assertFalse(done.is_set())  # actions run one at a time
            release.set()
            self.assertTrue(done.wait(5))

    def test_system_exit_in_an_action_does_not_stop_the_rest(self):
        done = threading.Event()

        def leave():
            raise SystemExit(1)

        with BackgroundScheduler() as s:
            s.schedule("bad", 0, leave)
            s.schedule("good", 0.02, done.set)
            self.assertTrue(done.wait(5))
            self.assertEqual([task_id for task_id, _ in s.failures()], ["bad"])

    def test_close_drops_pending_tasks(self):
        log = []
        s = BackgroundScheduler()
        s.schedule("A", 0.3, lambda: log.append("A"))
        s.close()
        s.close()
        time.sleep(0.35)
        self.assertEqual(log, [])
        with self.assertRaises(RuntimeError):
            s.schedule("B", 0, lambda: None)

    def test_errors_and_huge_delay(self):
        with BackgroundScheduler() as s:
            s.schedule("A", 1e18, lambda: None)
            with self.assertRaises(ValueError):
                s.schedule("A", 1, lambda: None)
            for bad in (-0.1, float("nan"), float("inf"), 10**400):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    s.schedule("B", bad, lambda: None)


if __name__ == "__main__":
    unittest.main()
