import random
import threading
import time
import unittest

from solution import (
    CycleError,
    TaskFailedError,
    parallel_waves,
    remaining_work,
    run_tasks,
    run_tasks_report,
)

WAIT = 5  # seconds before a stuck test gives up

DIAMOND = {"b": ["a"], "c": ["a"], "d": ["b", "c"]}
SMALL_DURATIONS = {"a": 1, "b": 1, "c": 1, "d": 4}
SMALL_DEPENDENCIES = {"d": ["c"]}


def constant(value):
    return lambda inputs: value


def fail(message):
    def action(inputs):
        raise RuntimeError(message)

    return action


def recorder(log, name, value=None):
    def action(inputs):
        log.append(name)
        return value

    return action


def random_dag(rng, size, chance):
    """Names are shuffled, so the input order is not a valid run order."""
    names = [f"t{i}" for i in range(size)]
    rng.shuffle(names)
    dependencies = {}
    for i, name in enumerate(names):
        chosen = [p for p in names[:i] if rng.random() < chance]
        if chosen or rng.random() < 0.5:
            dependencies[name] = chosen
    listed = names[:]
    rng.shuffle(listed)
    return listed, dependencies


def ancestors(task, dependencies):
    """Brute force: every direct and indirect prerequisite."""
    seen = set()
    stack = [task]
    while stack:
        for p in dependencies.get(stack.pop(), []):
            if p not in seen:
                seen.add(p)
                stack.append(p)
    return seen


class RunTasksTest(unittest.TestCase):
    def assert_cycle(self, cycle, dependencies):
        self.assertTrue(cycle)
        self.assertEqual(len(cycle), len(set(cycle)))
        for i, task in enumerate(cycle):
            self.assertIn(cycle[(i + 1) % len(cycle)], dependencies[task])

    def test_diamond_example(self):
        tasks = {
            "a": lambda r: 2,
            "b": lambda r: r["a"] + 1,
            "c": lambda r: r["a"] * 10,
            "d": lambda r: r["b"] + r["c"],
        }
        for workers in (1, 2, 4, 100):
            got = run_tasks(tasks, DIAMOND, workers)
            self.assertEqual(got, {"a": 2, "b": 3, "c": 20, "d": 23})
            self.assertEqual(list(got), ["a", "b", "c", "d"])

    def test_empty_and_single(self):
        self.assertEqual(run_tasks({}, {}), {})
        self.assertEqual(run_tasks({"x": constant(None)}, {}), {"x": None})

    def test_result_order_is_input_order(self):
        tasks = {"late": constant(1), "early": constant(2)}
        got = run_tasks(tasks, {"late": ["early"]}, 1)
        self.assertEqual(list(got), ["late", "early"])

    def test_action_gets_only_direct_prerequisites(self):
        seen = {}

        def look(inputs):
            seen.update(inputs)

        tasks = {"a": constant(1), "b": constant(2), "c": look}
        run_tasks(tasks, {"b": ["a"], "c": ["b"]})
        self.assertEqual(seen, {"b": 2})

    def test_duplicate_prerequisite_counts_once(self):
        tasks = {"a": constant(1), "b": lambda r: r["a"] + 1}
        self.assertEqual(run_tasks(tasks, {"b": ["a", "a"]}), {"a": 1, "b": 2})

    def test_generator_of_prerequisites(self):
        tasks = {"a": constant(1), "b": lambda r: r["a"] + 1}
        got = run_tasks(tasks, {"b": (n for n in ["a"])})
        self.assertEqual(got, {"a": 1, "b": 2})

    def test_independent_tasks_overlap(self):
        # Each action waits until all three are running.
        barrier = threading.Barrier(3)
        tasks = {n: (lambda r: barrier.wait(WAIT) >= 0) for n in "abc"}
        self.assertEqual(run_tasks(tasks, {}, 3), dict.fromkeys("abc", True))

    def test_ready_task_does_not_wait_for_unrelated_task(self):
        # "slow" can end only after "next" has run. "next" needs only "quick".
        released = threading.Event()
        tasks = {
            "slow": lambda r: released.wait(WAIT),
            "quick": constant(None),
            "next": lambda r: released.set(),
        }
        self.assertTrue(run_tasks(tasks, {"next": ["quick"]}, 2)["slow"])

    def test_worker_limit_is_respected_and_reached(self):
        lock = threading.Lock()
        current = peak = 0

        def action(inputs):
            nonlocal current, peak
            with lock:
                current += 1
                peak = max(peak, current)
            time.sleep(0.005)
            with lock:
                current -= 1

        run_tasks({f"t{i}": action for i in range(20)}, {}, 3)
        self.assertEqual(peak, 3)

    def test_cycles_stop_everything_before_the_start(self):
        for dependencies in (
            {"a": ["a"]},
            {"a": ["b"], "b": ["a"]},
            {"b": ["a"], "c": ["b", "e"], "d": ["c"], "e": ["d"], "f": ["e"]},
        ):
            log = []
            tasks = {n: recorder(log, n) for n in "fabcde"}
            for run in (run_tasks, run_tasks_report):
                with self.assertRaises(CycleError) as caught:
                    run(tasks, dependencies)
                self.assert_cycle(caught.exception.cycle, dependencies)
            self.assertEqual(log, [])

    def test_cycle_error_is_a_value_error(self):
        with self.assertRaises(ValueError):
            run_tasks({"a": constant(1)}, {"a": ["a"]})

    def test_malformed_input(self):
        log = []
        tasks = {"a": recorder(log, "a"), "b": recorder(log, "b")}
        bad_calls = [
            (tasks, {"zz": ["a"]}, {}),
            (tasks, {"a": ["zz"]}, {}),
            (tasks, {"a": "b"}, {}),
            (tasks, {"a": None}, {}),
            (tasks, {"a": [["b"]]}, {}),
            (tasks, {"a": [1]}, {}),
            (tasks, {"a": ["b", "\u0661"]}, {}),
            ({1: constant(1)}, {}, {}),
            ({"a": 5}, {}, {}),
            (tasks, {}, {"max_workers": 0}),
            (tasks, {}, {"max_workers": -1}),
            (tasks, {}, {"max_workers": True}),
            (tasks, {}, {"max_workers": 1.5}),
            (tasks, {}, {"priorities": {"zz": 1}}),
            (tasks, {}, {"priorities": {"a": float("nan")}}),
            (tasks, {}, {"priorities": {"a": "high"}}),
        ]
        for given, dependencies, options in bad_calls:
            with self.subTest(dependencies=dependencies, options=options):
                with self.assertRaises(ValueError):
                    run_tasks(given, dependencies, **options)
        for attempts in (0, -1, True):
            with self.assertRaises(ValueError):
                run_tasks_report(tasks, {}, max_attempts=attempts)
        self.assertEqual(log, [])

    def test_failure_stops_new_starts(self):
        log = []
        tasks = {
            "first": recorder(log, "first", 7),
            "bad": fail("boom"),
            "child": recorder(log, "child"),
            "other": recorder(log, "other"),
        }
        with self.assertRaises(TaskFailedError) as caught:
            run_tasks(tasks, {"child": ["bad"]}, 1)
        self.assertEqual(caught.exception.task, "bad")
        self.assertEqual(caught.exception.completed, {"first": 7})
        self.assertEqual(str(caught.exception.__cause__), "boom")
        self.assertEqual(log, ["first"])

    def test_running_action_ends_after_a_failure(self):
        both_running = threading.Barrier(2)

        def bad(inputs):
            both_running.wait(WAIT)
            raise RuntimeError("boom")

        def good(inputs):
            both_running.wait(WAIT)
            time.sleep(0.05)
            return "done"

        log = []
        tasks = {"bad": bad, "good": good, "after": recorder(log, "after")}
        with self.assertRaises(TaskFailedError) as caught:
            run_tasks(tasks, {"after": ["good"]}, 2)
        self.assertEqual(caught.exception.completed, {"good": "done"})
        self.assertEqual(log, [])

    def test_first_of_two_failures_is_reported(self):
        both_running = threading.Barrier(2)

        def late(inputs):
            both_running.wait(WAIT)
            time.sleep(0.1)
            raise RuntimeError("late")

        def early(inputs):
            both_running.wait(WAIT)
            raise RuntimeError("early")

        with self.assertRaises(TaskFailedError) as caught:
            run_tasks({"late": late, "early": early}, {}, 2)
        self.assertEqual(caught.exception.task, "early")

    def test_system_exit_does_not_hang(self):
        def leave(inputs):
            raise SystemExit(3)

        with self.assertRaises(TaskFailedError) as caught:
            run_tasks({"a": leave}, {})
        self.assertIsInstance(caught.exception.__cause__, SystemExit)

    def test_no_threads_left_behind(self):
        before = threading.active_count()
        run_tasks({n: constant(1) for n in "abcd"}, {})
        with self.assertRaises(TaskFailedError):
            run_tasks({"a": fail("x"), "b": constant(1)}, {})
        self.assertEqual(threading.active_count(), before)

    def test_long_chain(self):
        size = 5000
        tasks = {"n0": constant(0)}
        dependencies = {}
        for i in range(1, size):
            before = f"n{i - 1}"
            tasks[f"n{i}"] = lambda r, p=before: r[p] + 1
            dependencies[f"n{i}"] = [before]
        self.assertEqual(run_tasks(tasks, dependencies)[f"n{size - 1}"], size - 1)

    def test_long_cycle_with_a_tail(self):
        # Every task is stuck, but the tail is not part of the cycle.
        size = 5000
        names = ["tail"] + [f"n{i}" for i in range(size)]
        dependencies = {f"n{i}": [f"n{(i + 1) % size}"] for i in range(size)}
        dependencies["tail"] = ["n7"]
        with self.assertRaises(CycleError) as caught:
            parallel_waves(names, dependencies)
        self.assertEqual(len(caught.exception.cycle), size)
        self.assert_cycle(caught.exception.cycle, dependencies)

    def test_falsy_results_still_release_dependents(self):
        for value in (None, 0, False, ""):
            tasks = {"a": constant(value), "b": lambda r: r["a"]}
            self.assertEqual(run_tasks(tasks, {"b": ["a"]}), {"a": value, "b": value})

    def test_random_graphs(self):
        rng = random.Random(59)
        for _ in range(150):
            names, dependencies = random_dag(rng, rng.randint(1, 12), 0.25)
            log = []  # list.append is atomic in CPython

            def make(name):
                def action(inputs):
                    log.append(("start", name))
                    value = 1 + sum(inputs.values())
                    log.append(("end", name))
                    return value

                return action

            def expected(name):
                return 1 + sum(expected(p) for p in dependencies.get(name, []))

            got = run_tasks({n: make(n) for n in names}, dependencies, rng.randint(1, 5))
            self.assertEqual(got, {n: expected(n) for n in names})
            self.assertEqual(len(log), 2 * len(names))
            position = {event: i for i, event in enumerate(log)}
            for name, listed in dependencies.items():
                for p in listed:
                    self.assertLess(position["end", p], position["start", name])

    def test_random_cycle_detection(self):
        rng = random.Random(60)
        found = 0
        for _ in range(300):
            names = [f"t{i}" for i in range(rng.randint(1, 7))]
            dependencies = {
                n: [p for p in names if rng.random() < 0.15] for n in names
            }
            cyclic = any(n in ancestors(n, dependencies) for n in names)
            found += cyclic
            if cyclic:
                with self.assertRaises(CycleError) as caught:
                    parallel_waves(names, dependencies)
                self.assert_cycle(caught.exception.cycle, dependencies)
            else:
                parallel_waves(names, dependencies)
        self.assertTrue(0 < found < 300)


class PriorityTest(unittest.TestCase):
    def test_larger_priority_first_and_ties_in_input_order(self):
        log = []
        tasks = {n: recorder(log, n) for n in "abcde"}
        run_tasks(tasks, {"e": ["c"]}, 1, {"c": 2, "e": 5, "a": -1})
        self.assertEqual(log, ["c", "e", "b", "d", "a"])

    def test_default_order_is_input_order(self):
        log = []
        run_tasks({n: recorder(log, n) for n in "cab"}, {}, 1)
        self.assertEqual(log, ["c", "a", "b"])

    def test_newly_ready_task_passes_waiting_tasks_with_two_workers(self):
        # "hold" keeps one worker busy, so the other worker decides the order.
        log = []
        release = threading.Event()

        def last(inputs):
            log.append("low")
            release.set()

        tasks = {
            "hold": lambda r: release.wait(WAIT),
            "first": recorder(log, "first"),
            "low": last,
            "urgent": recorder(log, "urgent"),
        }
        priorities = {"hold": 9, "first": 8, "urgent": 7}
        run_tasks(tasks, {"urgent": ["first"]}, 2, priorities)
        self.assertEqual(log, ["first", "urgent", "low"])


class ReportTest(unittest.TestCase):
    def test_example_skips_only_descendants(self):
        tasks = {
            "a": constant(1),
            "b": fail("boom"),
            "c": lambda r: r["a"] + 1,
            "d": constant(0),
            "e": constant(0),
        }
        report = run_tasks_report(tasks, {"b": ["a"], "c": ["a"], "d": ["b", "c"], "e": ["d"]})
        self.assertEqual(report.results, {"a": 1, "c": 2})
        self.assertEqual(list(report.errors), ["b"])
        self.assertEqual(str(report.errors["b"]), "boom")
        self.assertEqual(report.skipped, ("d", "e"))

    def test_retry_until_the_limit(self):
        for limit, succeeds in ((1, False), (2, False), (3, True), (4, True)):
            calls = []

            def flaky(inputs):
                calls.append(1)
                if len(calls) < 3:
                    raise RuntimeError(f"call {len(calls)}")
                return "ok"

            tasks = {"x": flaky, "y": lambda r: r["x"]}
            report = run_tasks_report(tasks, {"y": ["x"]}, max_attempts=limit)
            self.assertEqual(len(calls), min(limit, 3))
            if succeeds:
                self.assertEqual(report, ({"x": "ok", "y": "ok"}, {}, ()))
            else:
                self.assertEqual(str(report.errors["x"]), f"call {limit}")
                self.assertEqual(report.skipped, ("y",))

    def test_retry_gets_fresh_inputs(self):
        calls = []

        def action(inputs):
            calls.append(inputs.pop("a"))
            if len(calls) == 1:
                raise RuntimeError("once")
            return "ok"

        report = run_tasks_report(
            {"a": constant(4), "b": action}, {"b": ["a"]}, max_attempts=2
        )
        self.assertEqual(report.results, {"a": 4, "b": "ok"})
        self.assertEqual(calls, [4, 4])

    def test_system_exit_is_not_retried(self):
        calls = []

        def leave(inputs):
            calls.append(1)
            raise SystemExit

        report = run_tasks_report({"x": leave}, {}, max_attempts=3)
        self.assertEqual((len(calls), list(report.errors)), (1, ["x"]))

    def test_empty(self):
        self.assertEqual(run_tasks_report({}, {}), ({}, {}, ()))

    def test_random_failures(self):
        rng = random.Random(61)
        for _ in range(150):
            names, dependencies = random_dag(rng, rng.randint(1, 12), 0.2)
            broken = {n for n in names if rng.random() < 0.2}
            tasks = {n: fail(n) if n in broken else constant(n) for n in names}
            report = run_tasks_report(tasks, dependencies, rng.randint(1, 4))
            skipped = [n for n in names if ancestors(n, dependencies) & broken]
            self.assertEqual(report.skipped, tuple(skipped))
            self.assertEqual(
                list(report.errors), [n for n in names if n in broken - set(skipped)]
            )
            self.assertEqual(
                list(report.results), [n for n in names if n not in broken | set(skipped)]
            )


class PlanningTest(unittest.TestCase):
    def test_waves_examples(self):
        self.assertEqual(parallel_waves("abcd", DIAMOND), [["a"], ["b", "c"], ["d"]])
        self.assertEqual(parallel_waves([], {}), [])
        # "c" has prerequisites in two different waves.
        self.assertEqual(
            parallel_waves("cxba", {"b": ["a"], "c": ["a", "b"]}),
            [["x", "a"], ["b"], ["c"]],
        )

    def test_waves_reject_repeated_name(self):
        with self.assertRaises(ValueError):
            parallel_waves(["a", "a"], {})

    def test_remaining_work_examples(self):
        got = remaining_work(SMALL_DURATIONS, SMALL_DEPENDENCIES)
        self.assertEqual(got, {"a": 1, "b": 1, "c": 5, "d": 4})
        self.assertEqual(
            remaining_work({"a": 2, "b": 3, "c": 0, "d": 1}, DIAMOND),
            {"a": 6, "b": 4, "c": 1, "d": 1},
        )
        self.assertEqual(remaining_work({}, {}), {})

    def test_remaining_work_as_priorities(self):
        log = []
        tasks = {n: recorder(log, n) for n in SMALL_DURATIONS}
        priorities = remaining_work(SMALL_DURATIONS, SMALL_DEPENDENCIES)
        run_tasks(tasks, SMALL_DEPENDENCIES, 1, priorities)
        self.assertEqual(log, ["c", "d", "a", "b"])

    def test_remaining_work_rejects_bad_durations(self):
        for bad in (-1, float("inf"), float("nan"), "3", True, None):
            with self.assertRaises(ValueError):
                remaining_work({"a": bad}, {})
        with self.assertRaises(CycleError):
            remaining_work({"a": 1}, {"a": ["a"]})

    def test_random_plans(self):
        rng = random.Random(62)
        for _ in range(200):
            names, dependencies = random_dag(rng, rng.randint(1, 9), 0.3)
            durations = {n: rng.randint(0, 5) for n in names}

            def level(name):
                return max((level(p) + 1 for p in dependencies.get(name, [])), default=0)

            def longest(name):
                after = [n for n in names if name in dependencies.get(n, [])]
                return durations[name] + max(map(longest, after), default=0)

            depth = max(map(level, names)) + 1
            self.assertEqual(
                parallel_waves(names, dependencies),
                [[n for n in names if level(n) == k] for k in range(depth)],
            )
            self.assertEqual(
                remaining_work(durations, dependencies), {n: longest(n) for n in names}
            )


if __name__ == "__main__":
    unittest.main()
