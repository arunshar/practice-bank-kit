import copy
import random
import time
import unittest

from solution import (
    SupportDesk,
    assign_tasks,
    assign_with_affinity_gap,
    assign_with_limits,
    assign_with_status_events,
)


def worker(name, specialty):
    return {"name": name, "specialty": specialty}


def task(task_id, duration, required=None, account=None):
    row = {"id": task_id, "duration": duration}
    if required is not None:
        row["requiredSpecialties"] = required.split()
    if account is not None:
        row["accountId"] = account
    return row


def leave(name, index):
    return {"worker": name, "afterTaskIndex": index}


def change(name, index, status):
    return {"worker": name, "afterTaskIndex": index, "status": status}


def pairs(answer):
    """Shorten the answer to (task id, worker), and check the keys of each row."""
    for row in answer:
        assert set(row) == {"taskId", "worker"}, row
    return [(row["taskId"], row["worker"]) for row in answer]


def names(answer):
    return [name for _, name in pairs(answer)]


def brute(workers, tasks, events=(), gap=None, every_skill=False):
    """Recompute every load, count, status and history from the past for each task."""
    out = []  # one worker name or None per task
    for n, job in enumerate(tasks):
        past = list(zip(tasks[:n], out))
        rows = []
        for order, w in enumerate(workers):
            w = {"name": w} if isinstance(w, str) else w
            status = "online"
            for index in range(n):  # the events after each finished task, in list order
                for e in events:
                    if e["afterTaskIndex"] == index and e["worker"] == w["name"]:
                        status = e.get("status", "offline")
            mine = [t for t, name in past if name == w["name"]]
            needed = job.get("requiredSpecialties")
            if status == "offline":
                continue
            if every_skill:
                if any(s not in w["specialties"] for s in needed or []):
                    continue
                if w.get("maxTasks") is not None and len(mine) >= w["maxTasks"]:
                    continue
            elif needed is not None and not any(s == w.get("specialty") for s in needed):
                continue
            account = job.get("accountId")
            handled = bool(account) and any(t.get("accountId") == account for t in mine)
            rows.append((sum(t["duration"] for t in mine), order, handled, w["name"]))
        rows.sort()
        first = [r for r in rows if r[2] and (gap is None or r[0] <= rows[0][0] + gap)]
        out.append((first or rows)[0][3] if rows else None)
    return [(t["id"], name) for t, name in zip(tasks, out) if name is not None]


SKILLS = ["billing", "technical", "legal"]


def random_case(rng):
    workers = []
    for i in range(rng.randint(0, 6)):
        name = f"w{9 - i}"  # names run against the list order, so ties are visible
        workers.append(name if rng.random() < 0.1 else worker(name, rng.choice(SKILLS)))
    tasks = []
    for i in range(rng.randint(0, 14)):
        row = {"id": f"t{i}", "duration": rng.randint(0, 4)}
        if rng.random() < 0.85:
            row["requiredSpecialties"] = rng.choices(SKILLS, k=rng.randint(0, 3))
        if rng.random() < 0.85:
            row["accountId"] = rng.choice(["", "a", "b", "c"])
        tasks.append(row)
    return workers, tasks


def random_events(rng, workers, with_status=False):
    events = []
    for _ in range(rng.randint(0, 5) if workers else 0):
        w = rng.choice(workers)
        row = leave(w if isinstance(w, str) else w["name"], rng.randint(0, 15))
        if with_status:
            row["status"] = rng.choice(["online", "offline"])
        events.append(row)
    return events


BILLING_TEAM = [worker(name, "billing") for name in ("alice", "bob", "charlie")]
ACCOUNT_TASKS = [task(f"task{i}", d, "billing", a) for i, (d, a) in enumerate(
    zip([5, 3, 7, 2, 4], ["acme", "globex", "acme", "acme", "globex"]), 1)]
IDS = [f"task{i}" for i in range(1, 6)]


class SourceExamples(unittest.TestCase):
    def test_step_1(self):
        tasks = [task(i, d) for i, d in zip(IDS, [5, 3, 7, 2, 4])]
        self.assertEqual(assign_tasks(["alice", "bob", "charlie"], tasks), [
            {"taskId": "task1", "worker": "alice"}, {"taskId": "task2", "worker": "bob"},
            {"taskId": "task3", "worker": "charlie"}, {"taskId": "task4", "worker": "bob"},
            {"taskId": "task5", "worker": "alice"}])

    def test_step_2(self):
        workers = [worker("alice", "billing"), worker("bob", "technical"),
                   worker("charlie", "billing"), worker("diana", "technical")]
        needs = ["billing", "technical", "billing technical", "billing", "technical"]
        tasks = [task(i, d, n) for i, d, n in zip(IDS, [5, 3, 7, 2, 4], needs)]
        self.assertEqual(names(assign_tasks(workers, tasks)),
                         ["alice", "bob", "charlie", "alice", "diana"])

    def test_step_3(self):
        self.assertEqual(names(assign_tasks(BILLING_TEAM, ACCOUNT_TASKS)),
                         ["alice", "bob", "alice", "alice", "bob"])

    def test_step_4(self):
        self.assertEqual(names(assign_tasks(BILLING_TEAM, ACCOUNT_TASKS, [leave("alice", 2)])),
                         ["alice", "bob", "alice", "charlie", "bob"])


class MoreExamples(unittest.TestCase):
    def test_example_5_event_after_a_skipped_task(self):
        workers = [worker("alice", "billing"), worker("bob", "billing")]
        tasks = [task("t1", 1, "legal"), task("t2", 1, "billing")]
        self.assertEqual(pairs(assign_tasks(workers, tasks)), [("t2", "alice")])
        self.assertEqual(pairs(assign_tasks(workers, tasks, [leave("alice", 0)])), [("t2", "bob")])

    def test_example_6_history_without_the_skill(self):
        workers = [worker("alice", "billing"), worker("bob", "technical")]
        tasks = [task("t1", 1, "billing", "acme"), task("t2", 9, "technical", "acme"),
                 task("t3", 1, "billing technical", "acme"), task("t4", 1, "technical", "acme")]
        self.assertEqual(names(assign_tasks(workers, tasks)), ["alice", "bob", "alice", "bob"])

    def test_example_7_everyone_leaves(self):
        events = [leave("bob", 1), leave("alice", 0), leave("charlie", 2)]
        self.assertEqual(pairs(assign_tasks(BILLING_TEAM, ACCOUNT_TASKS, events)),
                         [("task1", "alice"), ("task2", "bob"), ("task3", "charlie")])

    def test_example_8_coming_back(self):
        tasks = [task("t1", 3, None, "acme"), task("t2", 1, None, "globex"), task("t3", 1, None, "acme")]
        events = [change("alice", 0, "offline"), change("alice", 1, "online")]
        self.assertEqual(names(assign_with_status_events(["alice", "bob"], tasks, events)),
                         ["alice", "bob", "alice"])

    def test_example_9_gap(self):
        tasks = [task(f"t{i}", d, None, "acme") for i, d in enumerate([2, 1, 1, 1], 1)]
        self.assertEqual(names(assign_with_affinity_gap(["alice", "bob"], tasks, [], 2)),
                         ["alice", "alice", "bob", "bob"])

    def test_example_10_limits(self):
        workers = [{"name": "alice", "specialties": ["billing"], "maxTasks": 1},
                   {"name": "bob", "specialties": ["billing", "technical"], "maxTasks": 2}]
        tasks = [task("t1", 1, "billing technical"), task("t2", 1, "billing"),
                 task("t3", 1, "billing"), task("t4", 1, "billing")]
        self.assertEqual(pairs(assign_with_limits(workers, tasks)),
                         [("t1", "bob"), ("t2", "alice"), ("t3", "bob")])

    def test_example_11_live_desk(self):
        desk = SupportDesk([worker("alice", "billing"), worker("bob", "billing")])
        self.assertEqual(desk.assign(task("t1", 3, "billing", "acme")), "alice")
        self.assertEqual(desk.assign(task("t2", 1, "billing")), "bob")
        desk.complete("t1")
        self.assertEqual(desk.assign(task("t3", 1, "billing")), "alice")
        desk.set_available("alice", False)
        self.assertEqual(desk.assign(task("t4", 1, "billing", "acme")), "bob")
        desk.set_available("bob", False)
        self.assertIsNone(desk.assign(task("t5", 1, "billing", "acme")))
        desk.set_available("alice", True)
        self.assertEqual(desk.assign(task("t5", 1, "billing", "acme")), "alice")


class EdgeCases(unittest.TestCase):
    def test_empty_inputs(self):
        self.assertEqual(assign_tasks([], []), [])
        self.assertEqual(assign_tasks(BILLING_TEAM, [], []), [])
        self.assertEqual(assign_tasks([], ACCOUNT_TASKS), [])

    def test_one_worker_gets_everything(self):
        self.assertEqual(names(assign_tasks(BILLING_TEAM[:1], ACCOUNT_TASKS)), ["alice"] * 5)

    def test_ties_use_list_order_and_not_the_name(self):
        tasks = [task(f"t{i}", 1) for i in range(5)]
        self.assertEqual(names(assign_tasks(["zoe", "bob", "ann"], tasks)),
                         ["zoe", "bob", "ann", "zoe", "bob"])

    def test_zero_duration_keeps_the_worker_least_busy(self):
        tasks = [task("t1", 0), task("t2", 0), task("t3", 2), task("t4", 0)]
        self.assertEqual(names(assign_tasks(["ann", "bob"], tasks)), ["ann", "ann", "ann", "bob"])

    def test_repeated_skill_in_a_task(self):
        self.assertEqual(names(assign_tasks(BILLING_TEAM, [task("t", 1, "billing billing")])), ["alice"])

    def test_empty_skill_list_and_missing_skill_list(self):
        self.assertEqual(assign_tasks(BILLING_TEAM, [task("t", 1, "")]), [])
        self.assertEqual(names(assign_tasks(BILLING_TEAM, [task("t", 1)])), ["alice"])
        # A plain name has no specialty, so it fits only a task with no skill rule.
        mixed = ["zoe", worker("bob", "billing")]
        tasks = [task("t1", 1, "billing"), task("t2", 1), task("t3", 1)]
        self.assertEqual(names(assign_tasks(mixed, tasks)), ["bob", "zoe", "zoe"])

    def test_empty_account_has_no_affinity(self):
        for account in (None, ""):
            tasks = [task("t1", 1, None, account), task("t2", 1, None, account)]
            self.assertEqual(names(assign_tasks(["ann", "bob"], tasks)), ["ann", "bob"])

    def test_skipped_task_leaves_no_history(self):
        tasks = [task("t1", 9, "legal", "acme"), task("t2", 1, "billing", "globex"),
                 task("t3", 1, "billing", "acme")]
        self.assertEqual(pairs(assign_tasks(BILLING_TEAM, tasks)), [("t2", "alice"), ("t3", "bob")])

    def test_event_position(self):
        tasks = [task(f"t{i}", 1, "billing", "acme") for i in range(4)]
        for index, count in ((0, 1), (1, 2), (2, 3), (3, 4), (99, 4)):
            with self.subTest(index=index):
                got = names(assign_tasks(BILLING_TEAM, tasks, [leave("alice", index)]))
                self.assertEqual(got, ["alice"] * count + ["bob"] * (4 - count))

    def test_repeated_event_uses_the_first_one(self):
        events = [leave("alice", 3), leave("alice", 0)]
        self.assertEqual(names(assign_tasks(BILLING_TEAM, ACCOUNT_TASKS, events))[1:],
                         ["bob", "charlie", "charlie", "bob"])

    def test_handler_by_affinity_is_not_at_the_top(self):
        # alice works for acme again and again, so her entry in the heap gets old.
        tasks = [task("t1", 1, "billing", "acme"), task("t2", 5, "billing", "acme"),
                 task("t3", 2, "billing"), task("t4", 2, "billing"), task("t5", 1, "billing"),
                 task("t6", 1, "billing")]
        self.assertEqual(names(assign_tasks(BILLING_TEAM, tasks)),
                         ["alice", "alice", "bob", "charlie", "bob", "charlie"])

    def test_account_moves_to_the_next_worker_after_a_departure(self):
        # bob inherits acme when alice leaves. Later he keeps it, although charlie is idle.
        tasks = [task("t1", 1, "billing", "acme"), task("t2", 5, "billing", "acme"),
                 task("t3", 5, "billing", "acme"), task("t4", 1, "billing", "other"),
                 task("t5", 1, "billing", "acme")]
        events = [leave("alice", 0), leave("bob", 3)]
        self.assertEqual(names(assign_tasks(BILLING_TEAM, tasks, events)),
                         ["alice", "bob", "bob", "charlie", "charlie"])

    def test_two_workers_with_different_skills_know_one_account(self):
        workers = [worker("alice", "billing"), worker("bob", "technical"), worker("cy", "billing")]
        tasks = [task("t1", 3, "billing", "acme"), task("t2", 1, "technical", "acme"),
                 task("t3", 2, None, "acme"), task("t4", 1, "technical billing", "acme"),
                 task("t5", 1, None, "acme"), task("t6", 1, None)]
        self.assertEqual(names(assign_tasks(workers, tasks)),
                         ["alice", "bob", "bob", "alice", "bob", "cy"])

    def test_input_is_not_changed(self):
        data = (BILLING_TEAM, ACCOUNT_TASKS, [leave("alice", 2)])
        before = copy.deepcopy(data)
        assign_tasks(*data)
        assign_with_affinity_gap(*data, 3)
        self.assertEqual(data, before)

    def test_events_after_one_task_apply_in_order(self):
        tasks = [task("t1", 1), task("t2", 0)]
        both = [change("bob", 0, "offline"), change("bob", 0, "online")]
        self.assertEqual(names(assign_with_status_events(["ann", "bob"], tasks, both)), ["ann", "bob"])
        self.assertEqual(names(assign_with_status_events(["ann", "bob"], tasks, both[::-1])),
                         ["ann", "ann"])

    def test_gap_of_zero_needs_an_equal_load(self):
        tasks = [task(f"t{i}", 1, None, a) for i, a in enumerate("abbb")]
        self.assertEqual(names(assign_with_affinity_gap(["ann", "bob"], tasks, [], 0)),
                         ["ann", "bob", "bob", "ann"])


class BadInput(unittest.TestCase):
    def test_bad_workers(self):
        for workers in ([""], ["ann", "ann"], [worker("ann", "x"), "ann"], [worker("ann", "")],
                        [worker("ann", ["x"])], [worker(7, "x")]):
            for call in (lambda w: assign_tasks(w, []), SupportDesk,
                         lambda w: assign_with_affinity_gap(w, [], [], 1)):
                with self.subTest(workers=workers), self.assertRaises(ValueError):
                    call(workers)
        for row in ({"specialties": "billing"}, {"specialties": [], "maxTasks": -1},
                    {"specialties": [], "maxTasks": True}, {"specialties": [""]}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                assign_with_limits([{"name": "ann", **row}], [])

    def test_bad_tasks(self):
        good = task("t1", 1)
        for tasks in ([task("", 1)], [good, good], [task("t1", -1)], [task("t1", True)],
                      [task("t1", 1.5)], [{**good, "requiredSpecialties": "billing"}],
                      [{**good, "requiredSpecialties": [3]}]):
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                assign_tasks(["ann"], tasks)

    def test_bad_events(self):
        for event in (leave("bob", 0), leave("ann", -1), leave("ann", True), leave("ann", 1.0)):
            with self.subTest(event=event), self.assertRaises(ValueError):
                assign_tasks(["ann"], [], [event])
        with self.assertRaises(ValueError):
            assign_with_status_events(["ann"], [], [change("ann", 0, "busy")])

    def test_bad_gap(self):
        for gap in (-1, True, 0.5, None):
            with self.subTest(gap=gap), self.assertRaises(ValueError):
                assign_with_affinity_gap(["ann"], [], [], gap)

    def test_desk_errors(self):
        desk = SupportDesk(["ann"])
        calls = [lambda: desk.complete("t1"), lambda: desk.set_available("bob", True),
                 lambda: desk.assign(task("t1", -1))]
        for call in calls:
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(desk.assign(task("t1", 1)), "ann")
        with self.assertRaises(ValueError):
            desk.assign(task("t1", 1))
        desk.complete("t1")
        for call in (lambda: desk.complete("t1"), lambda: desk.assign(task("t1", 1))):
            with self.assertRaises(ValueError):
                call()


class Randomized(unittest.TestCase):
    def test_functions_match_brute_force(self):
        rng = random.Random(46)
        for _ in range(2000):
            workers, tasks = random_case(rng)
            events = random_events(rng, workers)
            self.assertEqual(pairs(assign_tasks(workers, tasks)), brute(workers, tasks))
            self.assertEqual(pairs(assign_tasks(workers, tasks, events)), brute(workers, tasks, events))
            gap = rng.randint(0, 4)
            self.assertEqual(pairs(assign_with_affinity_gap(workers, tasks, events, gap)),
                             brute(workers, tasks, events, gap))
            mixed = random_events(rng, workers, with_status=True)
            self.assertEqual(pairs(assign_with_status_events(workers, tasks, mixed)),
                             brute(workers, tasks, mixed))
            team = [{"name": f"w{9 - i}", "specialties": rng.sample(SKILLS, rng.randint(0, 3)),
                     "maxTasks": rng.choice([None, 0, 1, 2, 4])} for i in range(rng.randint(0, 5))]
            self.assertEqual(pairs(assign_with_limits(team, tasks)),
                             brute(team, tasks, every_skill=True))

    def test_desk_matches_a_model_built_from_open_tasks(self):
        rng = random.Random(460)
        for _ in range(300):
            team = [worker(f"w{9 - i}", rng.choice(SKILLS)) for i in range(rng.randint(0, 5))]
            desk = SupportDesk(team)
            open_tasks, history, away = {}, set(), set()
            for step in range(25):
                roll = rng.random()
                if roll < 0.3 and open_tasks:
                    done = rng.choice(sorted(open_tasks))
                    desk.complete(done)
                    del open_tasks[done]
                elif roll < 0.4 and team:
                    name = rng.choice(team)["name"]
                    desk.set_available(name, name in away)
                    away ^= {name}
                else:
                    needed, account = rng.sample(SKILLS, rng.randint(1, 3)), rng.choice(["", "a", "b"])
                    job = task(f"t{step}", rng.randint(0, 4), " ".join(needed), account)
                    rows = []
                    for order, w in enumerate(team):
                        if w["name"] not in away and w["specialty"] in needed:
                            load = sum(d for d, name in open_tasks.values() if name == w["name"])
                            new = (w["name"], account) not in history
                            rows.append((new, load, order, w["name"]))
                    want = min(rows)[3] if rows else None
                    self.assertEqual(desk.assign(job), want)
                    if want is not None:
                        open_tasks[job["id"]] = (job["duration"], want)
                        if account:
                            history.add((want, account))

    def test_large_inputs(self):
        team = [worker(f"w{i}", f"s{i % 4}") for i in range(2000)]
        start = time.perf_counter()
        # Every task fits two specialties, so equal durations rotate through half of the team.
        tasks = [task(f"t{i}", 1, "s0 s2") for i in range(30_000)]
        half = [f"w{i}" for i in range(0, 2000, 2)]
        self.assertEqual(names(assign_tasks(team, tasks)), [half[i % 1000] for i in range(30_000)])
        # One account, and its worker leaves after every task.
        tasks = [task(f"t{i}", 1, "s0", "acme") for i in range(501)]
        events = [leave(f"w{4 * i}", i) for i in range(500)]
        self.assertEqual(names(assign_tasks(team, tasks, events)), [f"w{4 * i}" for i in range(500)])
        self.assertLess(time.perf_counter() - start, 4)


if __name__ == "__main__":
    unittest.main()
