import io
import json
import random
import unittest
from contextlib import redirect_stdout
from dataclasses import replace

from solution import (
    Task,
    TaskBoard,
    TaskRecord,
    display_order,
    execution_lines,
    execution_order,
    print_execution_order,
    print_tasks,
    scheduler_order,
    select_tasks,
    task_lines,
)

# The four tasks of the source example, in the same argument order.
SOURCE = [
    Task(1, "Grandparent - should not appear because assigned", False, "2026-06-01", -1,
         "user123", False, 1000),
    Task(2, "Parent - should not appear because grandparent is filtered", False, "2026-06-02", 1,
         "", False, 2000),
    Task(3, "Grandchild - should not appear because grandparent is filtered", False, "2026-06-03",
         2, "", True, 3000),
    Task(4, "Unrelated task - should appear", False, "2026-06-10", -1, "", False, 4000),
]

OFFICE = [
    Task(1, "Set up payroll", False, "2026-07-10", -1, "", False, 100),
    Task(2, "Send offer letter", False, "2026-07-05", 1, "", False, 200),
    Task(3, "Order laptop", False, "2026-07-05", 1, "", True, 300),
    Task(4, "Send offer letter", False, "2026-07-05", -1, "", True, 50),
    Task(5, "Book desk", True, "2026-07-01", -1, "", False, 60),
    Task(6, "Print badge", False, "2026-07-02", 5, "", False, 400),
    Task(7, "Plan lunch", False, None, -1, "", True, 10),
    Task(8, "Check tax form", False, "2026-07-03", 2, "", False, 500),
]


def task(task_id, description=None, done=False, due="2026-01-05", parent=-1, who="", high=False,
         created=1):
    return Task(task_id, description or f"task {task_id}", done, due, parent, who, high, created)


def ids(tasks):
    return [t.task_id for t in tasks]


def printed(function, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        function(*args)
    return out.getvalue()


# ----- brute force, written from the rules with pairwise comparison ----------


def comes_before(a, b, position):
    if a.due_date != b.due_date:
        if a.due_date is None or b.due_date is None:
            return b.due_date is None
        return a.due_date < b.due_date
    if a.is_high_priority != b.is_high_priority:
        return a.is_high_priority
    if a.created_at != b.created_at:
        return a.created_at < b.created_at
    return position[a.task_id] < position[b.task_id]


def slow_sort(pool, position):
    left, result = list(pool), []
    while left:
        best = left[0]
        for other in left[1:]:
            if comes_before(other, best, position):
                best = other
        left.remove(best)
        result.append(best)
    return result


def slow_dedupe(pool):
    return [t for i, t in enumerate(pool)
            if not any(p.description == t.description and p.due_date == t.due_date
                       for p in pool[:i])]


def is_open(t):
    return not t.is_done and t.assignee == ""


def slow_select(tasks, dedupe_first):
    position = {t.task_id: i for i, t in enumerate(tasks)}
    if dedupe_first:
        kept = [t for t in slow_dedupe(tasks) if is_open(t)]
    else:
        kept = slow_dedupe([t for t in tasks if is_open(t)])
    return slow_sort(kept, position)


def slow_nest(pool, parent_of, position):
    def visit(parent):
        result = []
        for t in slow_sort([t for t in pool if parent_of[t.task_id] == parent], position):
            result.append(t)
            result.extend(visit(t.task_id))
        return result
    return visit(-1)


def slow_execution(tasks, dedupe_first):
    position = {t.task_id: i for i, t in enumerate(tasks)}
    by_id = {t.task_id: t for t in tasks}

    def chain_in(t, allowed):
        while True:
            if t not in allowed:
                return False
            if t.parent_id == -1:
                return True
            t = by_id[t.parent_id]

    if dedupe_first:
        kept = [t for t in slow_dedupe(tasks) if is_open(t)]
    else:
        opened = [t for t in tasks if is_open(t)]
        kept = slow_dedupe([t for t in tasks if chain_in(t, opened)])
    live = [t for t in kept if chain_in(t, kept)]
    return slow_nest(live, {t.task_id: t.parent_id for t in live}, position)


def due_after(a, b):
    if a.due_date is None:
        return b.due_date is not None
    return b.due_date is not None and a.due_date > b.due_date


def slow_scheduler(tasks):
    position = {t.task_id: i for i, t in enumerate(tasks)}
    by_id = {t.task_id: t for t in tasks}
    unique = slow_dedupe(tasks)

    def runs(t):
        if t not in unique or not is_open(t):
            return False
        if t.parent_id == -1:
            return True
        parent = by_id[t.parent_id]
        if parent.is_done and parent in unique:
            return not due_after(t, parent)
        return runs(parent)

    pool = [t for t in tasks if runs(t)]
    parent_of = {}
    for t in pool:
        parent = t.parent_id
        # Climb the original chain. It ends at the top or at a done task.
        while parent != -1 and not by_id[parent].is_done and due_after(by_id[parent], t):
            parent = by_id[parent].parent_id
        if parent != -1 and by_id[parent].is_done:
            parent = -1
        parent_of[t.task_id] = parent
    return slow_nest(pool, parent_of, position)


def random_tasks(rng, size):
    """A random forest whose rows are shuffled, so a child may come before its parent."""
    names = rng.sample(range(1, 40), size)
    rows = []
    for i, task_id in enumerate(names):
        parent = rng.choice(names[:i]) if i and rng.random() < 0.7 else -1
        rows.append(Task(
            task_id, rng.choice("abcdef"), rng.random() < 0.15,
            rng.choice([None, "2026-01-02", "2026-01-10", "2026-02-01", "2025-12-31"]), parent,
            "ann" if rng.random() < 0.1 else "", rng.random() < 0.5, rng.randint(1, 3)))
    rng.shuffle(rows)
    return rows


class PartOneTest(unittest.TestCase):
    def test_office_example(self):
        self.assertEqual(printed(print_tasks, OFFICE), (
            "Task ID: 6, Description: Print badge, parent: Book desk\n"
            "Task ID: 8, Description: Check tax form, parent: Send offer letter\n"
            "Task ID: 3, Description: Order laptop, parent: Set up payroll\n"
            "Task ID: 2, Description: Send offer letter, parent: Set up payroll\n"
            "Task ID: 1, Description: Set up payroll\n"
            "Task ID: 7, Description: Plan lunch\n"))

    def test_source_tasks_under_part_one_only(self):
        self.assertEqual(ids(select_tasks(SOURCE)), [2, 3, 4])

    def test_empty(self):
        self.assertEqual(select_tasks([]), [])
        self.assertEqual(printed(print_tasks, []), "")

    def test_all_filtered(self):
        self.assertEqual(task_lines([task(1, done=True), task(2, who="ann")]), [])

    def test_each_sort_key(self):
        self.assertEqual(ids(select_tasks([
            task(1, due=None, high=True),
            task(2, due="9999-12-31"),
            task(3, due="2026-01-05", created=1),
            task(4, due="2026-01-05", high=True, created=9),
            task(5, due="2026-01-05", high=True, created=8),
            task(6, due="2025-12-31", created=99),
        ])), [6, 5, 4, 3, 2, 1])

    def test_full_tie_keeps_input_order(self):
        self.assertEqual(ids(select_tasks([task(9), task(2), task(5)])), [9, 2, 5])

    def test_first_duplicate_is_by_input_order(self):
        rows = [task(5, "same", created=9), task(1, "same", created=1, high=True)]
        self.assertEqual(ids(select_tasks(rows)), [5])

    def test_duplicate_needs_both_fields(self):
        rows = [task(1, "same"), task(2, "same", due=None), task(3, "Same"), task(4, "same", due=None)]
        self.assertEqual(ids(select_tasks(rows)), [1, 3, 2])

    def test_dedupe_before_or_after_filter(self):
        rows = [task(1, "same", done=True), task(2, "same")]
        self.assertEqual(ids(select_tasks(rows)), [])
        self.assertEqual(ids(select_tasks(rows, dedupe_first=False)), [2])
        self.assertEqual(execution_lines(rows, dedupe_first=False),
                         ["Task ID: 2, Description: same"])

    def test_spaces_are_stripped(self):
        rows = [task(1, "  pay rent "), task(2, "pay rent")]
        self.assertEqual(task_lines(rows), ["Task ID: 1, Description: pay rent"])

    def test_input_is_not_changed(self):
        rows = list(OFFICE)
        task_lines(rows)
        execution_lines(rows)
        self.assertEqual(rows, OFFICE)

    def test_bad_input(self):
        bad_lists = [
            [task(0)], [task(-1)], [task(True)], [task("1")],
            [task(1), task(1, "other")],
            [task(1, "   ")], [task(1, "a\nb")], [task(1, 5)],
            [task(1, due="2026-02-30")], [task(1, due="20260601")], [task(1, due="")],
            [task(1, due="2026-6-1")], [task(1, due="\u0662\u0660\u0662\u0666-01-05")], [task(1, due=-1)],
            [task(1, created=0)], [task(1, created=-1)],
            [task(1, done=0)], [task(1, high="yes")],
            [task(1, who=None)], [task(1, who=" ")],
            [task(1, parent=2)], [task(1, parent=0)], [task(1, parent=-2)],
            [task(1, parent=None)],
            [task(1, parent=1)],
            [task(1, parent=2), task(2, parent=1), task(3)],
        ]
        for rows in bad_lists:
            for function in (select_tasks, execution_order, scheduler_order):
                with self.subTest(rows=rows, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(rows)


class PartTwoTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(printed(print_execution_order, SOURCE),
                         "Task ID: 4, Description: Unrelated task - should appear\n")

    def test_office_example(self):
        self.assertEqual(execution_lines(OFFICE), [
            "Task ID: 1, Description: Set up payroll",
            "Task ID: 3, Description: Order laptop, parent: Set up payroll",
            "Task ID: 2, Description: Send offer letter, parent: Set up payroll",
            "Task ID: 8, Description: Check tax form, parent: Send offer letter",
            "Task ID: 7, Description: Plan lunch",
        ])

    def test_child_listed_before_parent(self):
        self.assertEqual(ids(execution_order([task(1, parent=2), task(2)])), [2, 1])

    def test_dropped_duplicate_removes_its_children(self):
        rows = [task(1, "same"), task(2, "same"), task(3, parent=2)]
        self.assertEqual(ids(execution_order(rows)), [1])

    def test_removed_copy_can_hide_another_copy(self):
        # Task 3 is open but sits below an assigned task. Task 4 is a later copy of it.
        rows = [task(1, who="ann"), task(3, "same", parent=1), task(4, "same")]
        self.assertEqual(ids(execution_order(rows)), [])
        self.assertEqual(ids(execution_order(rows, dedupe_first=False)), [4])

    def test_deep_chain(self):
        size = 5000
        rows = [task(1)] + [task(i, parent=i - 1) for i in range(2, size + 1)]
        expected = list(range(1, size + 1))
        self.assertEqual(ids(execution_order(rows[::-1])), expected)
        self.assertEqual(ids(scheduler_order(rows)), expected)
        self.assertEqual(execution_order([replace(rows[0], assignee="ann")] + rows[1:]), [])


class SchedulerTest(unittest.TestCase):
    def test_reported_chain(self):
        rows = [task(1, due="2026-01-01"), task(2, due="2026-01-03", parent=1),
                task(3, due="2026-01-09", parent=2), task(4, due="2026-01-05", parent=3)]
        self.assertEqual(ids(scheduler_order(rows)), [1, 2, 4, 3])

    def test_office_example(self):
        self.assertEqual(ids(scheduler_order(OFFICE)), [8, 3, 2, 1, 7])

    def test_equal_due_date_does_not_move_up(self):
        rows = [task(1, created=5), task(2, parent=1, high=True, created=1)]
        self.assertEqual(ids(scheduler_order(rows)), [1, 2])

    def test_done_parent(self):
        def order(parent_due, child_due):
            return ids(scheduler_order([task(1, done=True, due=parent_due, who="ann"),
                                        task(2, due=child_due, parent=1)]))
        self.assertEqual(order("2026-01-05", "2026-01-06"), [])
        self.assertEqual(order("2026-01-05", "2026-01-05"), [2])
        self.assertEqual(order("2026-01-05", "2026-01-04"), [2])
        self.assertEqual(order("2026-01-05", None), [])
        self.assertEqual(order(None, None), [2])

    def test_assigned_parent_still_removes_the_child(self):
        rows = [task(1, who="ann"), task(2, due="2025-01-01", parent=1)]
        self.assertEqual(scheduler_order(rows), [])

    def test_skipped_child_also_skips_its_children(self):
        rows = [task(1, done=True), task(2, due="2026-02-01", parent=1),
                task(3, due="2026-01-01", parent=2)]
        self.assertEqual(scheduler_order(rows), [])


    def test_many_urgent_tasks_below_a_long_chain(self):
        # A climb of one step at a time would need 400 million steps here.
        size = 20_000
        rows = [task(i, parent=i - 1 if i > 1 else -1) for i in range(1, size + 1)]
        rows += [task(size + i, due="2026-01-01", parent=size) for i in range(1, size + 1)]
        self.assertEqual(ids(scheduler_order(rows)),
                         list(range(size + 1, 2 * size + 1)) + list(range(1, size + 1)))

    def test_climb_stops_at_every_level_of_a_chain(self):
        # Task i of the chain is due on day i. Each urgent leaf must stop at its own day.
        days = [f"2026-01-{day:02d}" for day in range(1, 32)]
        chain = [task(i, due=days[i - 1], parent=i - 1 if i > 1 else -1) for i in range(1, 32)]
        for stop in range(1, 32):
            leaf = task(99, due=days[stop - 1], parent=31, created=2)
            expected = list(range(1, stop + 1)) + [99] + list(range(stop + 1, 32))
            self.assertEqual(ids(scheduler_order(chain + [leaf])), expected)


    def test_climb_on_long_chains_with_equal_dates(self):
        rng = random.Random(41)
        days = [f"2026-01-{day:02d}" for day in range(1, 7)]
        for _ in range(60):
            dues = sorted(rng.choices(days, k=40))
            rows = [task(i, due=dues[i - 1], parent=i - 1 if i > 1 else -1) for i in range(1, 41)]
            rows += [task(50 + i, due=day, parent=rng.randint(1, 40)) for i, day in enumerate(days)]
            self.assertEqual(scheduler_order(rows), slow_scheduler(rows))


class RandomListTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2002)
        for _ in range(1500):
            rows = random_tasks(rng, rng.randint(0, 12))
            for first in (True, False):
                self.assertEqual(select_tasks(rows, first), slow_select(rows, first), rows)
                self.assertEqual(execution_order(rows, first), slow_execution(rows, first), rows)
            self.assertEqual(scheduler_order(rows), slow_scheduler(rows), rows)


class AdversarialTest(unittest.TestCase):
    def test_done_parent_that_is_a_dropped_copy_removes_the_child(self):
        rows = [task(1, "same"), task(2, "same", done=True), task(3, parent=2)]
        self.assertEqual(ids(scheduler_order(rows)), [1])
        self.assertEqual(ids(execution_order(rows)), [1])

    def test_repeating_a_change_changes_nothing_more(self):
        board = TaskBoard()
        board.add_task(TaskRecord(1, "a", 5, False, 1))
        board.add_task(TaskRecord(2, "b", 5, False, 2, parent_task_id=1))
        for _ in range(2):
            board.assign_task(2, "ann")
        board.assign_task(2, "")
        board.assign_task(2, "")
        self.assertEqual(board.task_lines(), ["1: a", "2: b: 1: a"])
        board.complete_task(2)
        board.complete_task(2)
        board.assign_task(2, "")
        self.assertEqual(board.nested_task_lines(), ["1: a"])

    def test_very_deeply_nested_json_is_bad_input(self):
        for payload in ("[" * 200_000, '{"a":' * 200_000):
            with self.assertRaises(ValueError):
                display_order(payload)

    def test_non_ascii_ids_and_descriptions(self):
        payload = json.dumps({"priority_rank": {"P": 0}, "tasks": [
            {"id": name, "description": name, "due_date": "2026-01-01", "priority": "P",
             "completed": False, "parent_id": None} for name in ("\u00e9", "z", "\u0661", "1")]})
        self.assertEqual(json.loads(display_order(payload)), ["1", "z", "\u00e9", "\u0661"])


# ----- record form -----------------------------------------------------------


def record(task_id, description=None, due=5, high=False, created=1, who="", done=False, parent=-1):
    return TaskRecord(task_id, description or f"task {task_id}", due, high, created, who, done, parent)


def board_of(*records, drop_duplicates=False):
    board = TaskBoard(drop_duplicates)
    for item in records:
        board.add_task(item)
    return board


def slow_board_lines(records, nested):
    """Recompute everything from the plain records, which are in the order of adding."""
    by_id = {r.task_id: r for r in records}
    opened = [r for r in records if not r.is_done and r.assignee == ""]

    def rank(r):
        due = float("inf") if r.due_date == -1 else r.due_date
        return (due, 0 if r.is_priority_task else 1, r.created_date)

    def line(r):
        if r.parent_task_id == -1:
            return f"{r.task_id}: {r.description}"
        parent = by_id[r.parent_task_id]
        return f"{r.task_id}: {r.description}: {parent.task_id}: {parent.description}"

    def visit(parent):
        result = []
        for r in sorted((r for r in opened if r.parent_task_id == parent), key=rank):
            result.append(line(r))
            result.extend(visit(r.task_id))
        return result

    return visit(-1) if nested else [line(r) for r in sorted(opened, key=rank)]


class BoardTest(unittest.TestCase):
    def example(self):
        return board_of(
            record(1, "Launch", due=20, created=1),
            record(2, "Write docs", due=-1, high=True, created=2, parent=1),
            record(3, "Fix bug", due=8, created=3, parent=1),
            record(4, "Buy domain", due=8, high=True, created=4),
            record(5, "Add test", due=3, created=5, parent=3),
        )

    def test_example(self):
        board = self.example()
        self.assertEqual(printed(board.print_tasks), (
            "5: Add test: 3: Fix bug\n4: Buy domain\n3: Fix bug: 1: Launch\n"
            "1: Launch\n2: Write docs: 1: Launch\n"))
        self.assertEqual(printed(board.print_nested_tasks), (
            "4: Buy domain\n1: Launch\n3: Fix bug: 1: Launch\n5: Add test: 3: Fix bug\n"
            "2: Write docs: 1: Launch\n"))
        self.assertEqual(board.child_task_ids(1), [2, 3])
        self.assertEqual(board.child_task_ids(5), [])

    def test_changes_show_in_the_next_read(self):
        board = self.example()
        board.complete_task(3)
        self.assertEqual(board.task_lines(), [
            "5: Add test: 3: Fix bug", "4: Buy domain", "1: Launch", "2: Write docs: 1: Launch"])
        self.assertEqual(board.nested_task_lines(), [
            "4: Buy domain", "1: Launch", "2: Write docs: 1: Launch"])
        board.assign_task(1, "ann")
        self.assertEqual(board.nested_task_lines(), ["4: Buy domain"])
        board.assign_task(1, "")
        self.assertEqual(board.nested_task_lines(), [
            "4: Buy domain", "1: Launch", "2: Write docs: 1: Launch"])
        self.assertEqual(board.child_task_ids(1), [2, 3])

    def test_no_due_date_sorts_last_and_zero_is_a_date(self):
        board = board_of(record(1, due=-1, high=True), record(2, due=10**9), record(3, due=0),
                         record(4, due=-1))
        self.assertEqual(board.task_lines(), ["3: task 3", "2: task 2", "1: task 1", "4: task 4"])

    def test_full_tie_keeps_order_of_adding(self):
        self.assertEqual(board_of(record(9), record(2)).task_lines(), ["9: task 9", "2: task 2"])

    def test_duplicates(self):
        rows = [record(1, "same", done=True), record(2, " same "), record(3, "same", due=6)]
        self.assertEqual([TaskBoard().add_task(r) for r in rows], [True] * 3)
        self.assertEqual(board_of(*rows).task_lines(), ["2: same", "3: same"])
        board = TaskBoard(drop_duplicates=True)
        self.assertEqual([board.add_task(r) for r in rows], [True, False, True])
        self.assertEqual(board.task_lines(), ["3: same"])
        with self.assertRaises(ValueError):  # task 2 was never stored
            board.add_task(record(4, parent=2))

    def test_bad_records_change_nothing(self):
        board = self.example()
        before = board.task_lines()
        for bad in [
            record(0), record(-1), record(True), record(1, "again"), record(9, "  "),
            record(9, "a\nb"), record(9, due=-2), record(9, due=None), record(9, created=0),
            record(9, created=-1), record(9, high=1), record(9, done=None), record(9, who=None),
            record(9, who=" "), record(9, parent=9), record(9, parent=0), record(9, parent=77),
        ]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    board.add_task(bad)
        for call in (lambda: board.complete_task(9), lambda: board.complete_task(-1),
                     lambda: board.assign_task(9, "ann"), lambda: board.assign_task(1, None),
                     lambda: board.child_task_ids(0)):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(board.task_lines(), before)
        self.assertEqual(board.child_task_ids(1), [2, 3])

    def test_empty(self):
        board = TaskBoard()
        self.assertEqual((board.task_lines(), board.nested_task_lines()), ([], []))

    def test_deep_chain(self):
        board = board_of(*(record(i, parent=i - 1 if i > 1 else -1) for i in range(1, 3001)))
        self.assertEqual(len(board.nested_task_lines()), 3000)

    def test_random_changes_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(150):
            board, model = TaskBoard(), []
            for _ in range(40):
                action = rng.random()
                if action < 0.5 or not model:
                    parent = rng.choice(model).task_id if model and rng.random() < 0.6 else -1
                    new = record(len(model) + 1, rng.choice("abc"), rng.randint(-1, 3),
                                 rng.random() < 0.5, rng.randint(1, 2),
                                 rng.choice(["", "", "ann"]), rng.random() < 0.1, parent)
                    board.add_task(new)
                    model.append(new)
                else:
                    i = rng.randrange(len(model))
                    if action < 0.65:
                        board.complete_task(i + 1)
                        model[i] = replace(model[i], is_done=True)
                    else:
                        who = rng.choice(["", "", "bob"])
                        board.assign_task(i + 1, who)
                        model[i] = replace(model[i], assignee=who)
                self.assertEqual(board.task_lines(), slow_board_lines(model, False))
                self.assertEqual(board.nested_task_lines(), slow_board_lines(model, True))


# ----- JSON form -------------------------------------------------------------

RANKS = {"P0": 0, "P1": 1, "P2": 2}


def item(task_id, description=None, due="2026-01-05", priority="P1", done=False, parent=None):
    return {"id": task_id, "description": task_id if description is None else description,
            "due_date": due, "priority": priority, "completed": done, "parent_id": parent}


def request(*items, ranks=RANKS):
    return json.dumps({"priority_rank": ranks, "tasks": list(items)})


def decode(text):
    return json.loads(text)


def shown(*items, ranks=RANKS):
    return decode(display_order(request(*items, ranks=ranks)))


def slow_display(ranks, items):
    opened = [t for t in items
              if not t["completed"]
              and not any(o["description"] == t["description"] and o["due_date"] == t["due_date"]
                          and o["id"] < t["id"] for o in items)]
    present = [t["id"] for t in opened]

    def rank(t):
        return (ranks[t["priority"]], t["description"], t["due_date"], t["id"])

    def visit(parent):
        group = [t for t in opened
                 if (t["parent_id"] if t["parent_id"] in present else None) == parent]
        result = []
        while group:
            best = min(group, key=rank)
            group.remove(best)
            result.append(best["id"])
            result.extend(visit(best["id"]))
        return result

    return visit(None)


class DisplayOrderTest(unittest.TestCase):
    def test_source_example(self):
        payload = (
            '{"priority_rank":{"P0":0,"P1":1,"P2":2},"tasks":['
            '{"id":"1","description":"Parent","due_date":"2025-07-10","priority":"P1",'
            '"completed":false,"parent_id":null},'
            '{"id":"2","description":"Child B","due_date":"2025-07-12","priority":"P2",'
            '"completed":false,"parent_id":"1"},'
            '{"id":"3","description":"Child A","due_date":"2025-07-11","priority":"P0",'
            '"completed":false,"parent_id":"1"},'
            '{"id":"4","description":"Standalone","due_date":"2025-07-01","priority":"P0",'
            '"completed":false,"parent_id":null}]}')
        self.assertEqual(display_order(payload), '["4","1","3","2"]')

    def test_empty(self):
        self.assertEqual(display_order('{"priority_rank":{},"tasks":[]}'), "[]")

    def test_duplicate_keeps_the_smallest_id_as_text(self):
        self.assertEqual(shown(item("2", "same"), item("10", "same")), ["10"])
        self.assertEqual(shown(item("10", "same"), item("2", "same")), ["10"])

    def test_duplicate_needs_the_exact_pair(self):
        rows = [item("1", "a"), item("2", "A"), item("3", "a "), item("4", "a", due="2026-01-06")]
        self.assertEqual(shown(*rows), ["2", "1", "4", "3"])

    def test_completed_smallest_copy_hides_the_group(self):
        self.assertEqual(shown(item("1", "same", done=True), item("2", "same")), [])

    def test_child_of_a_removed_parent_becomes_a_root(self):
        rows = [item("1", "z"), item("2", "done", done=True), item("3", "z"),
                item("4", "a", parent="2"), item("5", "b", parent="3"),
                item("6", "c", parent="missing"), item("7", "d", parent="1")]
        self.assertEqual(shown(*rows), ["4", "5", "6", "1", "7"])

    def test_each_sort_key(self):
        rows = [item("9", "a", priority="P2", due="2020-01-01"), item("8", "b", priority="P0"),
                item("7", "a", priority="P1", due="2026-02-01"), item("6", "a", priority="P1"),
                item("5", "Z", priority="P1", due="2030-01-01")]
        self.assertEqual(shown(*rows), ["8", "5", "6", "7", "9"])

    def test_labels_with_one_rank_fall_through_to_the_description(self):
        rows = [item("1", "b", priority="x"), item("2", "a", priority="y")]
        self.assertEqual(shown(*rows, ranks={"x": -1, "y": -1}), ["2", "1"])

    def test_id_is_the_last_tie_break(self):
        # Two descriptions cannot tie after duplicates are dropped, unless the dates differ.
        rows = [item("b", "same", due="2026-01-02"), item("a", "same", due="2026-01-03")]
        self.assertEqual(shown(*rows), ["b", "a"])

    def test_whole_subtree_comes_before_the_next_sibling(self):
        rows = [item("1", "a"), item("2", "c"), item("3", "z", parent="1"),
                item("4", "y", parent="3"), item("5", "b", parent="2")]
        self.assertEqual(shown(*rows), ["1", "3", "4", "2", "5"])

    def test_cycle_through_a_removed_task_is_no_cycle(self):
        rows = [item("1", parent="2"), item("2", parent="1", done=True)]
        self.assertEqual(shown(*rows), ["1"])

    def test_deep_chain(self):
        rows = [item(str(i), parent=str(i - 1) if i > 1 else None) for i in range(1, 20_001)]
        self.assertEqual(shown(*rows[::-1]), [str(i) for i in range(1, 20_001)])

    def test_bad_input(self):
        missing = item("1")
        del missing["parent_id"]
        bad = [
            "", "{", "[]", "null", "{}", '{"priority_rank":{}}', '{"tasks":[]}',
            '{"priority_rank":{},"tasks":{}}', '{"priority_rank":[],"tasks":[]}',
            request(ranks={"P1": "1"}), request(ranks={"P1": True}), request(ranks={"P1": 1.5}),
            request(5), request(missing),
            request(item("")), request(item(1)), request(item("1"), item("1", "other")),
            request(item("1", 5)), request(item("1", due=None)), request(item("1", due="")),
            request(item("1", due="2026-02-30")), request(item("1", due="20260105")),
            request(item("1", priority="P9")), request(item("1", priority=None)),
            request(item("1", priority=["P1"])),
            request(item("1", done=0)), request(item("1", done="false")),
            request(item("1", parent=2)), request(item("1", parent=["2"])),
            request(item("1", parent="1")),
            request(item("1", parent="2"), item("2", parent="1"), item("3")),
        ]
        for payload in bad:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    display_order(payload)

    def test_against_brute_force(self):
        rng = random.Random(303)
        for _ in range(1500):
            names = rng.sample([str(i) for i in range(1, 25)], rng.randint(0, 12))
            rows = []
            for i, name in enumerate(names):
                # A parent comes from earlier names, or is unknown, so no cycle can form.
                parent = rng.choice(names[:i] + ["99"]) if i and rng.random() < 0.7 else None
                rows.append(item(name, rng.choice("abcde"), rng.choice(["2026-01-01", "2026-03-01"]),
                                 rng.choice(list(RANKS)), rng.random() < 0.2, parent))
            rng.shuffle(rows)
            self.assertEqual(shown(*rows), slow_display(RANKS, rows), rows)


if __name__ == "__main__":
    unittest.main()
