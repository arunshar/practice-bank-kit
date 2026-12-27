import random
import unittest

from solution import (
    SupportDesk,
    Task,
    Worker,
    assign_least_busy,
    assign_with_affinity,
    assign_with_affinity_gap,
    assign_with_limits,
    assign_with_shifts,
    assign_with_skills,
)

BATCH_FUNCTIONS = (
    assign_least_busy,
    assign_with_skills,
    assign_with_affinity,
    assign_with_limits,
    assign_with_shifts,
)


def brute(workers, tasks, part, gap=None, shifts=False):
    """Recompute every load, count and history from the past answers for each task."""
    out = []
    for n, task in enumerate(tasks):
        past = list(zip(tasks[:n], out))
        rows = []
        for order, w in enumerate(workers):
            mine = [t for t, name in past if name == w.name]
            if part >= 2 and any(s not in w.skills for s in task.skills):
                continue
            if part >= 4 and w.max_tasks is not None and len(mine) >= w.max_tasks:
                continue
            if shifts and w.shift and task.minute not in range(w.shift[0], w.shift[1]):
                continue
            handled = part >= 3 and task.account != "" and any(
                t.account == task.account for t in mine
            )
            rows.append((sum(t.effort for t in mine), order, handled, w.name))
        if not rows:
            out.append(None)
            continue
        rows.sort()
        first = [r for r in rows if r[2] and (gap is None or r[0] <= rows[0][0] + gap)]
        out.append((first or rows)[0][3])
    return out


def random_case(rng):
    names = ["billing", "fraud", "french"]
    workers = []
    for i in range(rng.randint(0, 5)):
        start = rng.randint(0, 8)
        workers.append(
            Worker(
                f"w{9 - i}",  # names run against the input order, so ties are visible
                {s for s in names if rng.random() < 0.6},
                rng.choice([None, 0, 1, 2, 4]),
                rng.choice([None, (start, start + rng.randint(0, 6))]),
            )
        )
    tasks = [
        Task(
            f"t{i}",
            rng.randint(1, 4),
            {s for s in names if rng.random() < 0.25},
            rng.choice(["", "a", "b", "c"]),
            rng.randint(0, 14),
        )
        for i in range(rng.randint(0, 14))
    ]
    return workers, tasks


class Examples(unittest.TestCase):
    def test_example_1_least_busy(self):
        workers = [Worker("ann"), Worker("bob"), Worker("cat")]
        tasks = [Task(f"t{i}", e) for i, e in enumerate([5, 2, 1, 3, 1, 4], 1)]
        self.assertEqual(
            assign_least_busy(workers, tasks), ["ann", "bob", "cat", "cat", "bob", "bob"]
        )

    def test_example_2_skills(self):
        workers = [Worker("ann", {"billing"}), Worker("bob", {"billing", "fraud"}), Worker("cat")]
        tasks = [
            Task("t1", 1, {"billing"}),
            Task("t2", 4, {"fraud"}),
            Task("t3", 1),
            Task("t4", 1, {"billing", "fraud"}),
            Task("t5", 1, {"french"}),
            Task("t6", 1, {"billing"}),
        ]
        self.assertEqual(
            assign_with_skills(workers, tasks), ["ann", "bob", "cat", "bob", None, "ann"]
        )

    def test_example_3_affinity(self):
        workers = [Worker("ann", {"billing"}), Worker("bob", {"billing", "fraud"})]
        tasks = [
            Task("t1", 5, {"billing"}, "acme"),
            Task("t2", 1, {"billing"}, "zeta"),
            Task("t3", 1, {"billing"}, "acme"),
            Task("t4", 1, {"fraud"}, "acme"),
            Task("t5", 1, {"billing"}, "acme"),
        ]
        self.assertEqual(
            assign_with_affinity(workers, tasks), ["ann", "bob", "ann", "bob", "bob"]
        )

    def test_example_4_limits(self):
        workers = [
            Worker("ann", max_tasks=2),
            Worker("bob", max_tasks=1),
            Worker("cat", max_tasks=0),
        ]
        tasks = [Task(f"t{i}", 1, set(), a) for i, a in enumerate(["acme"] * 3 + ["zeta"], 1)]
        self.assertEqual(assign_with_limits(workers, tasks), ["ann", "ann", "bob", None])

    def test_example_5_gap(self):
        workers = [Worker("ann"), Worker("bob")]
        tasks = [Task(f"t{i}", e, set(), "acme") for i, e in enumerate([2, 1, 1, 1], 1)]
        self.assertEqual(
            assign_with_affinity_gap(workers, tasks, 2), ["ann", "ann", "bob", "bob"]
        )

    def test_example_6_shifts(self):
        workers = [Worker("ann", shift=(0, 60)), Worker("bob", shift=(60, 120))]
        tasks = [Task(f"t{m}", minute=m) for m in (59, 60, 119, 120)]
        self.assertEqual(assign_with_shifts(workers, tasks), ["ann", "bob", "bob", None])

    def test_example_7_live_desk(self):
        desk = SupportDesk([Worker("ann", max_tasks=1), Worker("bob", max_tasks=1)])
        self.assertEqual(desk.assign(Task("t1", 3, set(), "acme")), "ann")
        self.assertEqual(desk.assign(Task("t2", 1)), "bob")
        self.assertIsNone(desk.assign(Task("t3", 1, set(), "acme")))
        desk.complete("t1")
        self.assertEqual(desk.assign(Task("t3", 1, set(), "acme")), "ann")
        desk.complete("t2")
        desk.set_available("bob", False)
        self.assertIsNone(desk.assign(Task("t4")))
        desk.set_available("bob", True)
        self.assertEqual(desk.assign(Task("t4")), "bob")


class EdgeCases(unittest.TestCase):
    def test_empty_inputs(self):
        for f in BATCH_FUNCTIONS:
            self.assertEqual(f([], []), [])
            self.assertEqual(f([Worker("ann")], []), [])
            self.assertEqual(f([], [Task("t1"), Task("t2")]), [None, None])

    def test_tie_uses_input_order_and_not_the_name(self):
        for f in BATCH_FUNCTIONS:
            self.assertEqual(f([Worker("zoe"), Worker("ann")], [Task("t1")]), ["zoe"])

    def test_early_parts_ignore_later_fields(self):
        workers = [Worker("ann", max_tasks=0, shift=(5, 5)), Worker("bob", {"x"}, 0)]
        tasks = [Task("t1", 1, {"x"}, "acme"), Task("t2", 1, {"y"}, "acme")]
        self.assertEqual(assign_least_busy(workers, tasks), ["ann", "bob"])
        self.assertEqual(assign_with_skills(workers, tasks), ["bob", None])
        self.assertEqual(assign_with_affinity(workers, tasks), ["bob", None])
        self.assertEqual(assign_with_limits(workers, tasks), [None, None])

    def test_empty_account_has_no_affinity(self):
        workers = [Worker("ann"), Worker("bob")]
        for f in BATCH_FUNCTIONS:
            self.assertEqual(f(workers, [Task("t1"), Task("t2")]), ["ann", "bob"])

    def test_two_handlers_tie_by_input_order(self):
        workers = [Worker("ann", {"a"}), Worker("bob", {"b"})]
        tasks = [Task("t1", 1, {"b"}, "acme"), Task("t2", 1, {"a"}, "acme"),
                 Task("t3", 1, set(), "acme")]
        self.assertEqual(assign_with_affinity(workers, tasks), ["bob", "ann", "ann"])

    def test_full_handler_gives_way_to_another_handler(self):
        workers = [Worker("ann", {"a"}, 1), Worker("bob", {"b"}), Worker("cat", {"a", "b"})]
        tasks = [Task("t1", 1, {"a"}, "acme"), Task("t2", 9, {"b"}, "acme"),
                 Task("t3", 1, set(), "acme"), Task("t4", 1, {"a"}, "acme"),
                 Task("t5", 1, set(), "acme")]
        # ann is full after t1. bob knows acme, so he gets t3 although cat is idle.
        self.assertEqual(assign_with_limits(workers, tasks), ["ann", "bob", "bob", "cat", "cat"])

    def test_unassigned_task_changes_nothing(self):
        workers = [Worker("ann", {"a"}), Worker("bob")]
        tasks = [Task("t1", 9, {"z"}, "acme"), Task("t2", 1, set(), "acme")]
        self.assertEqual(assign_with_limits(workers, tasks), [None, "ann"])

    def test_skill_names_are_case_sensitive(self):
        self.assertEqual(assign_with_skills([Worker("a", {"Tax"})], [Task("t", 1, {"tax"})]), [None])

    def test_gap_of_zero_needs_an_equal_load(self):
        workers = [Worker("ann"), Worker("bob")]
        tasks = [Task("t1", 1, set(), "a"), Task("t2", 1, set(), "b"), Task("t3", 1, set(), "b"),
                 Task("t4", 1, set(), "b")]
        self.assertEqual(
            assign_with_affinity_gap(workers, tasks, 0), ["ann", "bob", "bob", "ann"]
        )

    def test_zero_length_shift_never_works(self):
        self.assertEqual(assign_with_shifts([Worker("a", shift=(5, 5))], [Task("t", minute=5)]), [None])

    def test_input_is_not_changed(self):
        workers, tasks = random_case(random.Random(3))
        before = (list(workers), list(tasks))
        assign_with_limits(workers, tasks)
        self.assertEqual((workers, tasks), before)


class BadInput(unittest.TestCase):
    def test_bad_workers(self):
        bad = [
            [Worker("")],
            [Worker("ann"), Worker("ann")],
            [Worker("ann", max_tasks=-1)],
            [Worker("ann", max_tasks=True)],
            [Worker("ann", max_tasks=1.5)],
            [Worker("ann", "billing")],
            [Worker("ann", shift=(-1, 4))],
            [Worker("ann", shift=(5, 4))],
        ]
        for workers in bad:
            for f in BATCH_FUNCTIONS + (SupportDesk,):
                with self.subTest(workers=workers, f=f.__name__), self.assertRaises(ValueError):
                    f(workers) if f is SupportDesk else f(workers, [])

    def test_bad_tasks(self):
        bad = [
            [Task("")],
            [Task("t1"), Task("t1")],
            [Task("t1", 0)],
            [Task("t1", -2)],
            [Task("t1", True)],
            [Task("t1", 1.5)],
            [Task("t1", 1, "billing")],
            [Task("t1", minute=-1)],
        ]
        for tasks in bad:
            for f in BATCH_FUNCTIONS:
                with self.subTest(tasks=tasks, f=f.__name__), self.assertRaises(ValueError):
                    f([Worker("ann")], tasks)

    def test_bad_gap(self):
        for gap in (-1, True, 0.5, None):
            with self.subTest(gap=gap), self.assertRaises(ValueError):
                assign_with_affinity_gap([Worker("ann")], [], gap)

    def test_desk_errors(self):
        desk = SupportDesk([Worker("ann")])
        with self.assertRaises(ValueError):
            desk.complete("t1")
        with self.assertRaises(ValueError):
            desk.set_available("bob", True)
        with self.assertRaises(ValueError):
            desk.assign(Task("t1", 0))
        self.assertEqual(desk.assign(Task("t1")), "ann")
        with self.assertRaises(ValueError):
            desk.assign(Task("t1"))
        desk.complete("t1")
        with self.assertRaises(ValueError):
            desk.complete("t1")
        with self.assertRaises(ValueError):
            desk.assign(Task("t1"))


class Randomized(unittest.TestCase):
    def test_batch_functions_match_brute_force(self):
        rng = random.Random(46)
        for _ in range(1500):
            w, t = random_case(rng)
            self.assertEqual(assign_least_busy(w, t), brute(w, t, 1))
            self.assertEqual(assign_with_skills(w, t), brute(w, t, 2))
            self.assertEqual(assign_with_affinity(w, t), brute(w, t, 3))
            self.assertEqual(assign_with_limits(w, t), brute(w, t, 4))
            self.assertEqual(assign_with_shifts(w, t), brute(w, t, 4, shifts=True))
            gap = rng.randint(0, 4)
            self.assertEqual(assign_with_affinity_gap(w, t, gap), brute(w, t, 4, gap=gap))

    def test_desk_matches_a_model_built_from_open_tasks(self):
        rng = random.Random(460)
        for _ in range(400):
            workers, _ = random_case(rng)
            desk = SupportDesk(workers)
            open_tasks, history, away = {}, set(), set()
            for step in range(25):
                roll = rng.random()
                if roll < 0.3 and open_tasks:
                    done = rng.choice(sorted(open_tasks))
                    desk.complete(done)
                    del open_tasks[done]
                elif roll < 0.4 and workers:
                    name = rng.choice(workers).name
                    desk.set_available(name, name in away)
                    away ^= {name}
                else:
                    skills = {s for s in ("billing", "fraud") if rng.random() < 0.3}
                    task = Task(f"t{step}", rng.randint(1, 4), skills, rng.choice(["", "a", "b"]))
                    rows = []
                    for order, w in enumerate(workers):
                        mine = [t.effort for t, name in open_tasks.values() if name == w.name]
                        full = w.max_tasks is not None and len(mine) >= w.max_tasks
                        if w.name not in away and skills <= w.skills and not full:
                            new = (w.name, task.account) not in history
                            rows.append((new, sum(mine), order, w.name))
                    want = min(rows)[3] if rows else None
                    self.assertEqual(desk.assign(task), want)
                    if want is not None:
                        open_tasks[task.task_id] = (task, want)
                        if task.account:
                            history.add((want, task.account))

    def test_one_account_fills_the_team_one_worker_at_a_time(self):
        # A scan that keeps meeting full workers would take several seconds here.
        workers = [Worker(f"w{i}", max_tasks=50) for i in range(2000)]
        tasks = [Task(f"t{i}", account="acme") for i in range(100001)]
        want = [f"w{i // 50}" for i in range(100000)] + [None]
        self.assertEqual(assign_with_limits(workers, tasks), want)

    def test_equal_efforts_rotate_through_a_large_team(self):
        workers = [Worker(f"w{i}") for i in range(2000)]
        tasks = [Task(f"t{i}") for i in range(40000)]
        want = [f"w{i % 2000}" for i in range(40000)]
        self.assertEqual(assign_with_limits(workers, tasks), want)


if __name__ == "__main__":
    unittest.main()
