import io
import random
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime

from solution import Task, TaskManager, parse_tasks, report_from_text

SOURCE_INPUT = """5
1|Write report|0|2024-05-10|-|-|0|100
2|Fix bug|0|2024-05-10|-|-|1|200
3|Buy milk|0|-|-|-|0|50
4|Write report|0|2024-05-10|-|-|1|300
5|Plan trip|0|2024-04-01|-|-|0|400
"""

SOURCE_OUTPUT = """Task ID: 5, Description: Plan trip
Task ID: 2, Description: Fix bug
Task ID: 1, Description: Write report
Task ID: 3, Description: Buy milk
"""


def day(number):
    return date(2026, 3, number)


def build(tasks):
    manager = TaskManager()
    for task in tasks:
        manager.add_task(task)
    return manager


def as_text(tasks):
    rows = [str(len(tasks))]
    for t in tasks:
        rows.append("|".join([
            str(t.task_id), t.description, "1" if t.completed else "0",
            "-" if t.due_date is None else t.due_date.isoformat(),
            "-" if t.parent_id is None else str(t.parent_id), t.assignee or "-",
            "1" if t.high_priority else "0", str(t.created_at)]))
    return "\n".join(rows) + "\n"


def example_tasks():
    return [
        Task(1, "Launch site", 1, day(10), assignee="Ana"),
        Task(2, "Write copy", 2, day(5), parent_id=1),
        Task(3, "Fix login", 3, day(5), high_priority=True, parent_id=1),
        Task(4, "Write copy", 4, day(5), high_priority=True),
        Task(5, "Order snacks", 5, high_priority=True),
        Task(6, "Check links", 6, day(5), completed=True),
        Task(7, "Draft title", 7, day(20), parent_id=2),
        Task(8, "Tidy wiki", 0),
        Task(9, "Fix login", 9, day(12), parent_id=7),
        Task(10, "Call vendor", 10, day(1), parent_id=8),
    ]


def ids(tasks):
    return [task.task_id for task in tasks]


def shape(pairs):
    return [(depth, task.task_id) for depth, task in pairs]


def printed(method):
    out = io.StringIO()
    with redirect_stdout(out):
        method()
    return out.getvalue()


# ----- brute force: written from the rules, with pairwise comparison -----

def more_urgent(a, b, position):
    if (a.due_date is None) != (b.due_date is None):
        return b.due_date is None
    if a.due_date != b.due_date:
        return a.due_date < b.due_date
    if a.high_priority != b.high_priority:
        return a.high_priority
    if a.created_at != b.created_at:
        return a.created_at < b.created_at
    return position[a.task_id] < position[b.task_id]


def brute_flat(tasks):
    position = {t.task_id: i for i, t in enumerate(tasks)}
    open_tasks = [t for t in tasks if not t.completed and t.assignee is None]
    kept = [
        t for i, t in enumerate(open_tasks)
        if not any(e.description == t.description and e.due_date == t.due_date
                   for e in open_tasks[:i])
    ]
    result = [None] * len(kept)
    for t in kept:
        result[sum(more_urgent(o, t, position) for o in kept if o is not t)] = t
    return result


def brute_report(tasks):
    names = {t.task_id: t.description for t in tasks}
    out = ""
    for t in brute_flat(tasks):
        tail = "" if t.parent_id is None else ", parent: " + names[t.parent_id]
        out += f"Task ID: {t.task_id}, Description: {t.description}{tail}\n"
    return out


def brute_hierarchy(tasks):
    """Order every pair of listed tasks from the rules, without walking a tree."""
    flat = brute_flat(tasks)
    rank = {t.task_id: i for i, t in enumerate(flat)}
    by_id = {t.task_id: t for t in flat}

    def line_of(t):
        """The listed tasks from the top level down to t, following direct parents only."""
        line = [t]
        while line[0].parent_id in by_id:
            line.insert(0, by_id[line[0].parent_id])
        return line

    def child_goes_first(child, parent):
        if child.due_date is not None and parent.due_date is None:
            return True
        return None not in (child.due_date, parent.due_date) and child.due_date < parent.due_date

    def goes_before(a, b):
        line_a, line_b = line_of(a), line_of(b)
        shared = 0
        while (shared < min(len(line_a), len(line_b))
               and line_a[shared] is line_b[shared]):
            shared += 1
        if shared == len(line_a):  # a is above b
            return not child_goes_first(line_b[shared], a)
        if shared == len(line_b):  # b is above a
            return child_goes_first(line_a[shared], b)
        return rank[line_a[shared].task_id] < rank[line_b[shared].task_id]

    result = [None] * len(flat)
    for t in flat:
        result[sum(goes_before(o, t) for o in flat if o is not t)] = t
    return result


def brute_tree(tasks, by_group):
    by_id = {t.task_id: t for t in tasks}
    flat = brute_flat(tasks)
    rank = {t.task_id: i for i, t in enumerate(flat)}

    def listed_parent(t):
        up = t.parent_id
        while up is not None and up not in rank:
            up = by_id[up].parent_id
        return up

    def group_rank(t):
        below = [group_rank(c) for c in flat if listed_parent(c) == t.task_id]
        return min([rank[t.task_id]] + below)

    def visit(parent, depth):
        level = [t for t in flat if listed_parent(t) == parent]
        level.sort(key=group_rank if by_group else lambda t: rank[t.task_id])
        out = []
        for t in level:
            out.append((depth, t.task_id))
            out.extend(visit(t.task_id, depth + 1))
        return out

    return visit(None, 0)


class FlatListTests(unittest.TestCase):
    def test_example_order(self):
        self.assertEqual(ids(build(example_tasks()).prioritized_tasks()), [10, 3, 2, 9, 7, 5, 8])

    def test_example_print(self):
        self.assertEqual(printed(build(example_tasks()).print_prioritized_tasks), (
            "Task ID: 10, Description: Call vendor, parent: Tidy wiki\n"
            "Task ID: 3, Description: Fix login, parent: Launch site\n"
            "Task ID: 2, Description: Write copy, parent: Launch site\n"
            "Task ID: 9, Description: Fix login, parent: Draft title\n"
            "Task ID: 7, Description: Draft title, parent: Write copy\n"
            "Task ID: 5, Description: Order snacks\n"
            "Task ID: 8, Description: Tidy wiki\n"
        ))

    def test_empty(self):
        manager = TaskManager()
        self.assertEqual(manager.prioritized_tasks(), [])
        self.assertEqual(manager.hierarchical_tasks(), [])
        self.assertEqual(printed(manager.print_hierarchical_tasks), "")
        self.assertEqual(manager.task_tree(), [])
        self.assertEqual(manager.task_tree_by_urgency(), [])
        self.assertEqual(printed(manager.print_prioritized_tasks), "")

    def test_first_added_duplicate_wins_even_if_created_later(self):
        manager = build([Task(1, "A", 9, day(1)), Task(2, "A", 1, day(1), high_priority=True)])
        self.assertEqual(ids(manager.prioritized_tasks()), [1])

    def test_undated_duplicates_match_each_other_only(self):
        manager = build([Task(1, "A", 1), Task(2, "A", 2), Task(3, "A", 3, day(1))])
        self.assertEqual(ids(manager.prioritized_tasks()), [3, 1])

    def test_descriptions_compare_exactly(self):
        manager = build([Task(1, "a", 1), Task(2, "A", 2), Task(3, "a ", 3)])
        self.assertEqual(ids(manager.prioritized_tasks()), [1, 2, 3])

    def test_hidden_copy_does_not_suppress_an_open_copy(self):
        manager = build([
            Task(1, "A", 1, completed=True), Task(2, "A", 2, assignee="Bo"), Task(3, "A", 3)])
        self.assertEqual(ids(manager.prioritized_tasks()), [3])

    def test_latest_possible_date_still_precedes_undated(self):
        manager = build([Task(1, "A", 1, high_priority=True), Task(2, "B", 2, date.max)])
        self.assertEqual(ids(manager.prioritized_tasks()), [2, 1])

    def test_full_tie_keeps_order_of_adding(self):
        manager = build([Task(9, "Z", 5), Task(1, "A", 5), Task(4, "M", 5)])
        self.assertEqual(ids(manager.prioritized_tasks()), [9, 1, 4])

    def test_changes_show_up_and_position_is_kept(self):
        manager = build([Task(1, "A", 1), Task(2, "A", 2), Task(3, "B", 1)])
        manager.assign_task(1, "Cy")
        self.assertEqual(ids(manager.prioritized_tasks()), [3, 2])
        manager.assign_task(1, None)
        self.assertEqual(ids(manager.prioritized_tasks()), [1, 3])
        manager.complete_task(1)
        manager.complete_task(1)
        self.assertEqual(ids(manager.prioritized_tasks()), [3, 2])

    def test_top(self):
        manager = build(example_tasks())
        self.assertEqual(manager.top_prioritized_tasks(0), [])
        self.assertEqual(ids(manager.top_prioritized_tasks(3)), [10, 3, 2])
        self.assertEqual(ids(manager.top_prioritized_tasks(99)), [10, 3, 2, 9, 7, 5, 8])
        for bad in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                manager.top_prioritized_tasks(bad)


class SourceInterfaceTests(unittest.TestCase):
    def test_source_example_from_text(self):
        self.assertEqual(report_from_text(SOURCE_INPUT), SOURCE_OUTPUT)
        self.assertEqual(report_from_text(SOURCE_INPUT.replace("\n", "\r\n")), SOURCE_OUTPUT)
        self.assertEqual(report_from_text(SOURCE_INPUT.rstrip("\n")), SOURCE_OUTPUT)

    def test_source_example_from_list(self):
        manager = TaskManager(parse_tasks(SOURCE_INPUT))
        self.assertEqual(printed(manager.print_prioritized_tasks), SOURCE_OUTPUT)

    def test_parse_reads_every_field(self):
        text = "1\n007|a b|1|2024-02-29|12|Ana|1|-5\n"
        self.assertEqual(parse_tasks(text), [
            Task(7, "a b", -5, date(2024, 2, 29), True, True, "Ana", 12)])

    def test_nothing_qualifies(self):
        self.assertEqual(report_from_text("1\n1|A|1|-|-|-|0|1\n"), "")
        self.assertEqual(printed(TaskManager([]).print_prioritized_tasks), "")

    def test_parent_may_come_after_its_child(self):
        tasks = [Task(1, "Leaf", 1, parent_id=2), Task(2, "Mid", 2, parent_id=0),
                 Task(0, "Root", 3, day(1))]
        manager = TaskManager(tasks)
        self.assertEqual(printed(manager.print_prioritized_tasks), (
            "Task ID: 0, Description: Root\n"
            "Task ID: 1, Description: Leaf, parent: Mid\n"
            "Task ID: 2, Description: Mid, parent: Root\n"))
        self.assertEqual(shape(manager.task_tree()), [(0, 0), (1, 2), (2, 1)])
        self.assertEqual(manager.ancestor_path(1), ["Root", "Mid", "Leaf"])

    def test_urgency_with_children_listed_first(self):
        tasks = [Task(3, "C", 3, day(1), parent_id=2), Task(2, "B", 2, parent_id=1),
                 Task(4, "D", 4, day(2)), Task(1, "A", 1)]
        manager = TaskManager(tasks)
        self.assertEqual(shape(manager.task_tree_by_urgency()), [(0, 1), (1, 2), (2, 3), (0, 4)])

    def test_bad_lists(self):
        bad = [
            [Task(1, "A", 1), Task(1, "B", 1)],
            [Task(1, "A", 1, parent_id=9)],
            [Task(1, "A", 1, parent_id=1)],
            [Task(1, "A", 1, parent_id=2), Task(2, "B", 1, parent_id=1)],
            [Task(0, "R", 1), Task(1, "A", 1, parent_id=3), Task(2, "B", 1, parent_id=1),
             Task(3, "C", 1, parent_id=2)],
            [Task(-1, "A", 1)],
            [Task(1, " ", 1)],
            [Task(1, "A", 1, parent_id=True), Task(2, "B", 1)],
        ]
        for tasks in bad:
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                TaskManager(tasks)

    def test_long_chain_listed_children_first(self):
        size = 20000
        tasks = [Task(i, f"t{i}", i, parent_id=i - 1 if i else None) for i in range(size)]
        manager = TaskManager(tasks[::-1])
        expected = [(i, i) for i in range(size)]
        self.assertEqual(shape(manager.task_tree()), expected)
        self.assertEqual(shape(manager.task_tree_by_urgency()), expected)

    def test_bad_text(self):
        good = "1|A|0|2024-05-10|-|-|0|100"
        bad = [
            "", "\n\n", "0\n", "2\n" + good, "1\n" + good + "\n2|B|0|-|-|-|0|1", "x\n" + good,
            " 1\n" + good, "\u0661\n" + good, "100001\n" + good,
        ]
        lines = [
            "1|A|0|2024-05-10|-|-|0", good + "|x", "x|A|0|-|-|-|0|1", "-1|A|0|-|-|-|0|1",
            "\u0661|A|0|-|-|-|0|1", "\u00b2|A|0|-|-|-|0|1", "1| |0|-|-|-|0|1",
            "1|A|2|-|-|-|0|1", "1|A|0|-|-|-|yes|1", "1|A|0|20240510|-|-|0|1",
            "1|A|0|2024-5-10|-|-|0|1", "1|A|0|2023-02-29|-|-|0|1", "1|A|0|2024-13-01|-|-|0|1",
            "1|A|0||-|-|0|1", "1|A|0|-|x|-|0|1", "1|A|0|-|-||0|1", "1|A|0|-|-|-|0|",
            "1|A|0|-|-|-|0|-", "1|A|0|-|-|-|0|1.5", "1|A|0|-|-|-|0|--1", "1|A|0|-|9|-|0|1",
        ]
        bad += ["1\n" + line + "\n" for line in lines]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                report_from_text(text)

    def test_line_limit_is_accepted(self):
        size = 100000
        text = f"{size}\n" + "".join(f"{i}|t{i}|0|-|-|-|0|{i}\n" for i in range(size))
        out = report_from_text(text).splitlines()
        self.assertEqual(len(out), size)
        self.assertEqual(out[-1], "Task ID: 99999, Description: t99999")


class HierarchyTests(unittest.TestCase):
    def order(self, *tasks):
        return ids(TaskManager(tasks).hierarchical_tasks())

    def test_example_order_and_lines(self):
        manager = build(example_tasks())
        self.assertEqual(ids(manager.hierarchical_tasks()), [3, 2, 9, 7, 5, 10, 8])
        self.assertEqual(printed(manager.print_hierarchical_tasks), (
            "Task ID: 3, Description: Fix login, parent: Launch site\n"
            "Task ID: 2, Description: Write copy, parent: Launch site\n"
            "Task ID: 9, Description: Fix login, parent: Draft title\n"
            "Task ID: 7, Description: Draft title, parent: Write copy\n"
            "Task ID: 5, Description: Order snacks\n"
            "Task ID: 10, Description: Call vendor, parent: Tidy wiki\n"
            "Task ID: 8, Description: Tidy wiki\n"
        ))

    def test_four_date_cases_for_one_child(self):
        cases = [
            (day(1), day(2), [2, 1]), (day(2), day(2), [1, 2]), (day(3), day(2), [1, 2]),
            (day(3), None, [2, 1]), (None, day(2), [1, 2]), (None, None, [1, 2]),
        ]
        for child_due, parent_due, expected in cases:
            with self.subTest(child=child_due, parent=parent_due):
                self.assertEqual(self.order(
                    Task(1, "P", 9, parent_due), Task(2, "C", 1, child_due, True, parent_id=1)),
                    expected)

    def test_children_on_both_sides_keep_the_flat_order(self):
        self.assertEqual(self.order(
            Task(1, "P", 1, day(10)), Task(2, "late", 2, day(20), parent_id=1),
            Task(3, "undated", 3, parent_id=1), Task(4, "early", 4, day(9), parent_id=1),
            Task(5, "same day", 5, day(10), parent_id=1),
            Task(6, "first", 6, day(9), True, parent_id=1)), [6, 4, 1, 5, 2, 3])

    def test_same_rules_at_every_level(self):
        # Task 3 is earlier than task 1, but it is compared only with its own parent, task 2.
        self.assertEqual(self.order(
            Task(1, "A", 1, day(10)), Task(2, "B", 2, day(20), parent_id=1),
            Task(3, "C", 3, day(1), parent_id=2), Task(4, "D", 4, day(25), parent_id=2),
            Task(5, "E", 5, day(5))), [5, 1, 3, 2, 4])

    def test_group_of_an_early_child_stays_together(self):
        self.assertEqual(self.order(
            Task(1, "A", 1, day(5)), Task(2, "B", 2, day(1), parent_id=1),
            Task(3, "C", 3, day(30), parent_id=2), Task(4, "D", 4, day(2))), [4, 2, 3, 1])

    def test_child_of_an_unlisted_parent_is_top_level(self):
        hidden = [
            Task(2, "B", 2, day(3), completed=True, parent_id=1),
            Task(2, "B", 2, day(3), assignee="Bo", parent_id=1),
            Task(2, "A", 2, day(9), parent_id=1),  # a dropped duplicate of task 1
        ]
        for middle in hidden:
            with self.subTest(middle=middle):
                self.assertEqual(self.order(
                    Task(1, "A", 1, day(9)), middle, Task(3, "C", 3, day(20), parent_id=2),
                    Task(4, "D", 4, day(10)), Task(5, "E", 5, day(15), parent_id=1)),
                    [1, 5, 4, 3])

    def test_cycle_is_rejected(self):
        with self.assertRaises(ValueError):
            TaskManager([Task(1, "A", 1, parent_id=2), Task(2, "B", 2, parent_id=1)])

    def test_deep_chains_in_both_directions(self):
        size = 20000
        undated = [Task(i, f"t{i}", i, parent_id=i - 1 if i else None) for i in range(size)]
        self.assertEqual(self.order(*undated), list(range(size)))
        start = date(2026, 1, 1).toordinal()
        earlier = [Task(i, f"t{i}", i, date.fromordinal(start + size - i),
                        parent_id=i - 1 if i else None) for i in range(size)]
        self.assertEqual(self.order(*earlier), list(range(size))[::-1])

    def test_groups_follow_changes_of_the_parent(self):
        manager = TaskManager([
            Task(1, "P", 1, day(9), assignee="Ana"), Task(2, "early", 2, day(3), parent_id=1),
            Task(3, "late", 3, day(12), parent_id=1), Task(4, "other", 4, day(10))])
        self.assertEqual(ids(manager.hierarchical_tasks()), [2, 4, 3])
        manager.assign_task(1, None)  # the parent is listed again and collects its children
        self.assertEqual(ids(manager.hierarchical_tasks()), [2, 1, 3, 4])
        manager.add_task(Task(5, "first", 5, day(1), parent_id=3))
        self.assertEqual(ids(manager.hierarchical_tasks()), [2, 1, 5, 3, 4])
        manager.complete_task(3)
        self.assertEqual(ids(manager.hierarchical_tasks()), [5, 2, 1, 4])

    def test_a_wide_group_splits_on_the_due_date_only(self):
        # The children differ in every sort field, but only the date picks the side.
        tasks = [Task(0, "P", 50, day(15), high_priority=False)]
        for i in range(1, 29):
            tasks.append(Task(i, f"c{i}", 100 - i, day(i), high_priority=i % 2 == 0, parent_id=0))
        order = self.order(*tasks)
        self.assertEqual(order, [*range(1, 15), 0, *range(15, 29)])

    def test_listing_changes_nothing(self):
        manager = build(example_tasks())
        flat = manager.prioritized_tasks()
        manager.hierarchical_tasks()
        self.assertEqual(manager.prioritized_tasks(), flat)


class TreeTests(unittest.TestCase):
    def test_example_tree(self):
        manager = build(example_tasks())
        self.assertEqual(shape(manager.task_tree()),
                         [(0, 3), (0, 2), (1, 7), (2, 9), (0, 5), (0, 8), (1, 10)])
        self.assertEqual(
            printed(manager.print_task_tree),
            "Fix login\nWrite copy\n  Draft title\n    Fix login\n"
            "Order snacks\nTidy wiki\n  Call vendor\n")

    def test_example_tree_by_urgency(self):
        self.assertEqual(shape(build(example_tasks()).task_tree_by_urgency()),
                         [(0, 8), (1, 10), (0, 3), (0, 2), (1, 7), (2, 9), (0, 5)])

    def test_urgency_rises_through_several_levels(self):
        manager = build([Task(1, "A", 1), Task(2, "B", 2, parent_id=1),
                         Task(3, "C", 3, day(1), parent_id=2), Task(4, "D", 4, day(2))])
        self.assertEqual(shape(manager.task_tree()), [(0, 4), (0, 1), (1, 2), (2, 3)])
        self.assertEqual(shape(manager.task_tree_by_urgency()), [(0, 1), (1, 2), (2, 3), (0, 4)])

    def test_child_skips_hidden_and_duplicate_parents(self):
        manager = build([
            Task(1, "Root", 1), Task(2, "Done", 2, completed=True, parent_id=1),
            Task(3, "Root", 3, parent_id=2), Task(4, "Leaf", 4, parent_id=3)])
        self.assertEqual(shape(manager.task_tree()), [(0, 1), (1, 4)])

    def test_ancestor_path(self):
        manager = build(example_tasks())
        self.assertEqual(manager.ancestor_path(9),
                         ["Launch site", "Write copy", "Draft title", "Fix login"])
        self.assertEqual(manager.ancestor_path(5), ["Order snacks"])

    def test_deep_chain(self):
        size = 20000
        manager = build(Task(i, f"t{i}", i, parent_id=i - 1 if i else None) for i in range(size))
        expected = [(i, i) for i in range(size)]
        self.assertEqual(shape(manager.task_tree()), expected)
        self.assertEqual(shape(manager.task_tree_by_urgency()), expected)
        self.assertEqual(len(manager.ancestor_path(size - 1)), size)


class AdversarialTests(unittest.TestCase):
    def test_urgency_passes_through_a_hidden_task(self):
        # Task 2 is hidden, so the urgent task 3 must raise task 1 directly.
        manager = build([Task(1, "A", 1, day(9)), Task(2, "B", 2, assignee="Flo", parent_id=1),
                         Task(3, "C", 3, day(1), parent_id=2), Task(4, "D", 4, day(20), parent_id=1),
                         Task(5, "E", 5, day(5))])
        self.assertEqual(shape(manager.task_tree()), [(0, 5), (0, 1), (1, 3), (1, 4)])
        self.assertEqual(shape(manager.task_tree_by_urgency()), [(0, 1), (1, 3), (1, 4), (0, 5)])

    def test_zero_and_negative_creation_times(self):
        manager = build([Task(1, "A", 1), Task(2, "B", 0), Task(3, "C", -5)])
        self.assertEqual(ids(manager.prioritized_tasks()), [3, 2, 1])

    def test_children_of_a_dropped_copy_do_not_move_to_the_kept_copy(self):
        manager = build([Task(1, "Same", 1), Task(2, "Same", 2), Task(3, "Leaf", 3, parent_id=2)])
        self.assertEqual(shape(manager.task_tree()), [(0, 1), (0, 3)])
        self.assertIn("Task ID: 3, Description: Leaf, parent: Same\n",
                      printed(manager.print_prioritized_tasks))

    def test_unicode_line_separator_is_a_line_break(self):
        with self.assertRaises(ValueError):
            TaskManager().add_task(Task(1, "A\u2028B", 1))


    def test_flags_must_be_real_booleans(self):
        # The text "0" is truthy, so accepting it would silently complete a task.
        for bad in ("0", 0, 1, None):
            for task in (Task(1, "A", 1, completed=bad), Task(1, "A", 1, high_priority=bad)):
                with self.subTest(task=task), self.assertRaises(ValueError):
                    TaskManager([task])

    def test_completed_parent_with_id_zero_still_names_itself(self):
        text = "2\n0|Root|1|-|-|-|0|-7\n5|Leaf|0|-|0|-|0|-9\n"
        self.assertEqual(report_from_text(text), "Task ID: 5, Description: Leaf, parent: Root\n")


class ValidationTests(unittest.TestCase):
    def test_bad_tasks_are_rejected_and_change_nothing(self):
        manager = build([Task(0, "A", 1), Task(1, "B", 1)])
        bad = [
            Task(1, "C", 1), Task(-1, "C", 1), Task(True, "C", 1), Task("2", "C", 1),
            Task(2, "", 1), Task(2, "  ", 1), Task(2, "C\nD", 1), Task(2, "C\n", 1),
            Task(2, None, 1), Task(2, "C", 1.5), Task(2, "C", None),
            Task(2, "C", 1, due_date=datetime(2026, 3, 1)), Task(2, "C", 1, due_date="2026-03-01"),
            Task(2, "C", 1, assignee=""), Task(2, "C", 1, parent_id=7),
            Task(2, "C", 1, parent_id=-1), Task(2, "C", 1, parent_id=2),
            Task(2, "C", 1, parent_id=True),
        ]
        for task in bad:
            with self.subTest(task=task), self.assertRaises(ValueError):
                manager.add_task(task)
        self.assertEqual(ids(manager.prioritized_tasks()), [0, 1])
        manager.add_task(Task(2, "C", 1, parent_id=0))
        self.assertEqual(ids(manager.prioritized_tasks()), [0, 1, 2])

    def test_unknown_ids(self):
        manager = build([Task(0, "A", 1)])
        for bad in (-1, 1, False, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    manager.complete_task(bad)
                with self.assertRaises(ValueError):
                    manager.assign_task(bad, "Di")
                with self.assertRaises(ValueError):
                    manager.ancestor_path(bad)
        with self.assertRaises(ValueError):
            manager.assign_task(0, "")


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(36)
        for _ in range(600):
            size = rng.randint(0, 14)
            labels = rng.sample(range(100), size)
            tasks = []
            for i, label in enumerate(labels):
                tasks.append(Task(
                    label, rng.choice("ABCDEF"), rng.randint(-2, 3),
                    rng.choice([None, day(1), day(2), day(3)]),
                    high_priority=rng.random() < 0.5, completed=rng.random() < 0.2,
                    assignee="Ed" if rng.random() < 0.2 else None,
                    parent_id=rng.choice(labels[:i]) if i and rng.random() < 0.7 else None))
            if rng.random() < 0.5:
                manager = build(tasks)  # parents added first
            else:
                rng.shuffle(tasks)  # a child may now stand before its parent
                manager = TaskManager(tasks)
            flat = brute_flat(tasks)
            self.assertEqual(manager.prioritized_tasks(), flat)
            self.assertEqual(printed(manager.print_prioritized_tasks), brute_report(tasks))
            if tasks:
                self.assertEqual(report_from_text(as_text(tasks)), brute_report(tasks))
            count = rng.randint(0, 15)
            self.assertEqual(manager.top_prioritized_tasks(count), flat[:count])
            self.assertEqual(manager.hierarchical_tasks(), brute_hierarchy(tasks))
            self.assertEqual(shape(manager.task_tree()), brute_tree(tasks, False))
            self.assertEqual(shape(manager.task_tree_by_urgency()), brute_tree(tasks, True))


if __name__ == "__main__":
    unittest.main()
