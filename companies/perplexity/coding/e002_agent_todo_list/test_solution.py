"""Tests for e002. Run: practicebank test e002 --target solution"""

import random
import unittest

from solution import (
    RELAXED_TRANSITIONS,
    STRICT_TRANSITIONS,
    TaskStatus,
    ToDoList,
    execution_order,
)

READY = TaskStatus.READY
RUNNING = TaskStatus.IN_PROGRESS
DONE = TaskStatus.SUCCEEDED
FAILED = TaskStatus.FAILED
BLOCKED = TaskStatus.BLOCKED


def ids(tasks):
    return [task.task_id for task in tasks]


def statuses(todo, names):
    return [todo.get_task(name).status for name in names]


def build(edges, **options):
    """Build a list from (task ID, parent IDs) pairs."""
    todo = ToDoList(**options)
    for name, parents in edges:
        todo.add_task(name, "", dependencies=parents)
    return todo


def is_valid_order(order, parents):
    if sorted(order) != sorted(parents):
        return False
    place = {name: index for index, name in enumerate(order)}
    return all(place[p] < place[c] for c in parents for p in parents[c])


class NaiveModel:
    """Brute force: rescan every task after each change."""

    def __init__(self, inherit_failure):
        self.inherit = inherit_failure
        self.parents = {}
        self.status = {}

    def start_status(self, name):
        found = [self.status[p] for p in self.parents[name]]
        if all(s is DONE for s in found):
            return READY
        if self.inherit and FAILED in found:
            return FAILED
        return BLOCKED

    def add(self, name, parents):
        self.parents[name] = set(parents)
        self.status[name] = self.start_status(name)

    def below(self, name):
        found = set()
        while True:
            more = {
                c for c, ps in self.parents.items()
                if c not in found and (name in ps or ps & found)
            }
            if not more:
                return found
            found |= more

    def update(self, name, new):
        self.status[name] = new
        if new is DONE:
            for child, ps in self.parents.items():
                if (name in ps and self.status[child] is BLOCKED
                        and all(self.status[p] is DONE for p in ps)):
                    self.status[child] = READY
        elif new is FAILED:
            for child in self.below(name):
                self.status[child] = FAILED

    def link(self, name, parent):
        """Return False when the link must be refused."""
        if parent in self.parents[name]:
            return True
        if self.status[name] not in (READY, BLOCKED):
            return False
        if parent == name or parent in self.below(name):
            return False
        self.parents[name].add(parent)
        self.status[name] = self.start_status(name)
        if self.status[name] is FAILED:
            for child in self.below(name):
                self.status[child] = FAILED
        return True


class Part1Basics(unittest.TestCase):
    def test_source_example(self):
        todo = ToDoList()
        task = todo.add_task("task1", "First task")
        self.assertEqual((task.task_id, task.description), ("task1", "First task"))
        self.assertIs(task.status, READY)
        self.assertEqual(todo.get_task("task1").task_id, "task1")
        todo.update_status("task1", RUNNING)
        self.assertIs(todo.get_task("task1").status, RUNNING)
        todo.update_status("task1", DONE)
        self.assertIs(todo.get_task("task1").status, DONE)
        with self.assertRaises(ValueError):
            todo.add_task("task1", "Duplicate")
        self.assertEqual(todo.get_task("task1").description, "First task")
        with self.assertRaises(ValueError):
            todo.get_task("nonexistent")

    def test_bad_updates(self):
        todo = build([("a", [])])
        with self.assertRaises(ValueError):
            todo.update_status("missing", DONE)
        with self.assertRaises(ValueError):
            todo.update_status("a", "SUCCEEDED")
        self.assertIs(todo.get_task("a").status, READY)

    def test_bad_ids(self):
        for bad in ("", None, 7):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ToDoList().add_task(bad, "x")


class Part2Dependencies(unittest.TestCase):
    def test_source_chain(self):
        todo = build([("task1", []), ("task2", ["task1"]), ("task3", ["task2"])])
        names = ["task1", "task2", "task3"]
        self.assertEqual(statuses(todo, names), [READY, BLOCKED, BLOCKED])
        todo.update_status("task1", DONE)
        self.assertEqual(statuses(todo, names), [DONE, READY, BLOCKED])
        todo.update_status("task2", FAILED)
        self.assertEqual(statuses(todo, names), [DONE, FAILED, FAILED])

    def test_source_two_parents(self):
        todo = build([("t1", []), ("t2", []), ("t3", ["t1", "t2"])])
        self.assertIs(todo.get_task("t3").status, BLOCKED)
        todo.update_status("t1", DONE)
        self.assertIs(todo.get_task("t3").status, BLOCKED)
        todo.update_status("t2", DONE)
        self.assertIs(todo.get_task("t3").status, READY)

    def test_empty_parent_list_and_finished_parents(self):
        todo = build([("a", []), ("b", [])])
        self.assertIs(todo.get_task("a").status, READY)
        todo.update_status("a", DONE)
        self.assertIs(todo.add_task("c", "", ["a"]).status, READY)
        self.assertIs(todo.add_task("d", "", ["a", "b"]).status, BLOCKED)

    def test_in_progress_parent_blocks(self):
        todo = build([("a", [])])
        todo.update_status("a", RUNNING)
        self.assertIs(todo.add_task("b", "", ["a"]).status, BLOCKED)

    def test_repeated_parent_counts_once(self):
        todo = build([("a", []), ("b", ["a", "a"])])
        todo.update_status("a", DONE)
        self.assertIs(todo.get_task("b").status, READY)

    def test_repeated_success_counts_once(self):
        todo = build([("a", []), ("b", []), ("c", ["a", "b"])])
        todo.update_status("a", DONE)
        todo.update_status("a", DONE)
        self.assertIs(todo.get_task("c").status, BLOCKED)

    def test_failed_add_changes_nothing(self):
        todo = build([("a", [])])
        for bad in (["a", "ghost"], ["b"], "a", [1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                todo.add_task("b", "", bad)
        with self.assertRaises(ValueError):
            todo.get_task("b")
        self.assertEqual(todo.get_task_dependencies_info("a")["dependents"], [])
        self.assertIs(todo.add_task("b", "", ["a"]).status, BLOCKED)

    def test_wrong_collections_are_value_errors(self):
        todo = build([("a", [])])
        for bad in (5, [["a"]], [None], b"a"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    todo.add_task("b", "", bad)
                with self.assertRaises(ValueError):
                    todo.add_task("b", "", tags=bad)
        self.assertEqual(ids(todo.get_ready_tasks()), ["a"])

    def test_success_leaves_a_child_that_is_not_blocked(self):
        # The child already ran, so a second success of the parent must not reset it.
        for state in (RUNNING, DONE, FAILED):
            with self.subTest(state=state):
                todo = build([("a", []), ("b", ["a"])])
                todo.update_status("a", DONE)
                todo.update_status("b", state)
                todo.update_status("a", DONE)
                self.assertIs(todo.get_task("b").status, state)

    def test_caller_list_is_copied(self):
        parents = ["a"]
        todo = build([("a", []), ("x", [])])
        todo.add_task("b", "", parents)
        parents.append("x")
        self.assertEqual(todo.get_task("b").dependencies, {"a"})

    def test_failure_reaches_diamond_but_not_siblings(self):
        todo = build([("a", []), ("b", ["a"]), ("c", ["a"]),
                      ("d", ["b", "c"]), ("e", ["d"]), ("free", [])])
        todo.update_status("a", DONE)
        todo.update_status("b", FAILED)
        self.assertEqual(statuses(todo, "abcde"),
                         [DONE, FAILED, READY, FAILED, FAILED])
        self.assertIs(todo.get_task("free").status, READY)
        todo.update_status("c", DONE)
        self.assertIs(todo.get_task("d").status, FAILED)

    def test_failure_overrides_finished_child(self):
        todo = build([("a", []), ("b", ["a"])])
        todo.update_status("a", DONE)
        todo.update_status("b", DONE)
        todo.update_status("a", FAILED)
        self.assertIs(todo.get_task("b").status, FAILED)

    def test_failure_passes_through_a_failed_child(self):
        todo = build([("a", []), ("b", ["a"])])
        todo.update_status("b", FAILED)
        todo.add_task("c", "", ["b"])
        self.assertIs(todo.get_task("c").status, BLOCKED)
        todo.update_status("a", FAILED)
        self.assertIs(todo.get_task("c").status, FAILED)

    def test_failed_parent_at_creation(self):
        for inherit, expected in ((False, BLOCKED), (True, FAILED)):
            with self.subTest(inherit=inherit):
                todo = build([("a", []), ("ok", [])], inherit_failure=inherit)
                todo.update_status("a", FAILED)
                self.assertIs(
                    todo.add_task("b", "", ["ok", "a"]).status, expected)

    def test_retry_of_failed_parent(self):
        todo = build([("a", []), ("old", ["a"])])
        todo.update_status("a", FAILED)
        todo.add_task("new", "", ["a"])
        todo.update_status("a", READY)
        todo.update_status("a", DONE)
        self.assertEqual(statuses(todo, ["old", "new"]), [FAILED, READY])

    def test_reopened_parent_blocks_only_new_children(self):
        todo = build([("a", []), ("b", ["a"])])
        todo.update_status("a", DONE)
        todo.update_status("a", RUNNING)
        self.assertIs(todo.get_task("b").status, READY)
        self.assertIs(todo.add_task("c", "", ["a"]).status, BLOCKED)

    def test_deep_chain(self):
        size = 5000
        todo = build([(str(i), [str(i - 1)] if i else []) for i in range(size)])
        self.assertEqual(todo.get_topological_order(),
                         [str(i) for i in range(size)])
        todo.update_status("0", FAILED)
        self.assertEqual(len(todo.get_tasks_by_status(FAILED)), size)


class Part3Queries(unittest.TestCase):
    def test_filters(self):
        todo = ToDoList()
        self.assertEqual(todo.get_ready_tasks(), [])
        todo = build([("z", []), ("b", ["z"]), ("a", []), ("c", ["a"])])
        self.assertEqual(ids(todo.get_ready_tasks()), ["z", "a"])
        self.assertEqual(ids(todo.get_blocked_tasks()), ["b", "c"])
        todo.update_status("a", FAILED)
        self.assertEqual(ids(todo.get_tasks_by_status(FAILED)), ["a", "c"])
        self.assertEqual(todo.get_tasks_by_status(DONE), [])

    def test_debug_view(self):
        todo = build([("b", []), ("a", []), ("c", ["b", "a"]), ("d", ["c"])])
        todo.update_status("a", DONE)
        self.assertEqual(todo.get_task_dependencies_info("c"), {
            "task_id": "c",
            "status": BLOCKED,
            "dependencies": ["a", "b"],
            "dependency_statuses": {"a": "SUCCEEDED", "b": "READY"},
            "dependents": ["d"],
        })
        self.assertEqual(todo.get_task_dependencies_info("d")["dependents"], [])
        with self.assertRaises(ValueError):
            todo.get_task_dependencies_info("ghost")


class Part4TagsPriorityOrder(unittest.TestCase):
    def test_defaults_keep_old_calls_working(self):
        task = ToDoList().add_task("id", "desc")
        self.assertEqual((task.tags, task.priority), (set(), 0))

    def test_tags(self):
        todo = ToDoList()
        todo.add_task("a", "", tags={"Backend", "Cleanup"})
        todo.add_task("b", "", tags=["Cleanup"])
        self.assertEqual(ids(todo.get_tasks_by_tag("Cleanup")), ["a", "b"])
        self.assertEqual(ids(todo.get_tasks_by_tag("Backend")), ["a"])
        self.assertEqual(todo.get_tasks_by_tag("backend"), [])
        with self.assertRaises(ValueError):
            todo.add_task("c", "", tags="Backend")

    def test_priority_and_ties(self):
        todo = ToDoList()
        for name, priority in (("low", -1), ("m1", 0), ("top", 9), ("m2", 0)):
            todo.add_task(name, "", priority=priority)
        todo.add_task("stuck", "", ["low"], priority=99)
        self.assertEqual(ids(todo.get_ready_tasks_sorted_by_priority()),
                         ["top", "m1", "m2", "low"])
        for bad in (True, 1.5, "3", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                todo.add_task("bad", "", priority=bad)

    def test_order_of_a_mapping(self):
        parents = {"d": ["b", "c"], "b": ["a"], "c": ["a", "a"], "a": []}
        self.assertTrue(is_valid_order(execution_order(parents), parents))
        self.assertEqual(execution_order({}), [])

    def test_order_errors(self):
        for bad in ({"a": ["a"]}, {"a": ["b"], "b": ["a"]},
                    {"ok": [], "a": ["c", "ok"], "b": ["a"], "c": ["b"]},
                    {"a": ["ghost"]}, {"a": [], "b": "a"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                execution_order(bad)


class Transitions(unittest.TestCase):
    def check_table(self, table, allowed):
        setup = {
            READY: [], RUNNING: [RUNNING], DONE: [RUNNING, DONE],
            FAILED: [FAILED],
        }
        for old in TaskStatus:
            for new in TaskStatus:
                todo = ToDoList(transitions=table)
                todo.add_task("p", "")
                name = "p"
                if old is BLOCKED:
                    name = "c"
                    todo.add_task("c", "", ["p"])
                else:
                    for step in setup[old]:
                        todo.update_status("p", step)
                with self.subTest(old=old, new=new):
                    if (old, new) in allowed:
                        todo.update_status(name, new)
                        self.assertIs(todo.get_task(name).status, new)
                    else:
                        with self.assertRaises(ValueError):
                            todo.update_status(name, new)
                        self.assertIs(todo.get_task(name).status, old)

    def test_tables(self):
        strict = {(READY, RUNNING), (READY, FAILED), (RUNNING, DONE),
                  (RUNNING, FAILED), (BLOCKED, READY), (BLOCKED, FAILED)}
        self.check_table(STRICT_TRANSITIONS, strict)
        self.check_table(RELAXED_TRANSITIONS, strict | {(READY, DONE)})

    def test_automatic_changes_under_the_strict_table(self):
        todo = build([("a", []), ("b", ["a"]), ("c", ["b"])],
                     transitions=STRICT_TRANSITIONS)
        todo.update_status("a", RUNNING)
        todo.update_status("a", DONE)
        self.assertEqual(statuses(todo, "abc"), [DONE, READY, BLOCKED])
        todo.update_status("b", FAILED)
        self.assertIs(todo.get_task("c").status, FAILED)


class LateDependencies(unittest.TestCase):
    def test_ready_becomes_blocked_then_ready(self):
        todo = build([("a", []), ("b", [])])
        todo.add_dependency("a", "b")
        todo.add_dependency("a", "b")
        self.assertIs(todo.get_task("a").status, BLOCKED)
        order = todo.get_topological_order()
        self.assertLess(order.index("b"), order.index("a"))
        todo.update_status("b", DONE)
        self.assertIs(todo.get_task("a").status, READY)

    def test_finished_parent_keeps_ready(self):
        todo = build([("a", []), ("b", [])])
        todo.update_status("b", DONE)
        todo.add_dependency("a", "b")
        self.assertIs(todo.get_task("a").status, READY)

    def test_cycles_are_refused(self):
        todo = build([("a", []), ("b", ["a"]), ("c", ["b"])])
        for parent in "abc":
            with self.subTest(parent=parent), self.assertRaises(ValueError):
                todo.add_dependency("a", parent)
        self.assertIs(todo.get_task("a").status, READY)
        self.assertEqual(todo.get_topological_order(), ["a", "b", "c"])

    def test_unknown_or_started(self):
        todo = build([("a", []), ("b", [])])
        for pair in (("a", "ghost"), ("ghost", "a")):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                todo.add_dependency(*pair)
        for status in (RUNNING, DONE, FAILED):
            todo.update_status("a", status)
            with self.subTest(status=status), self.assertRaises(ValueError):
                todo.add_dependency("a", "b")

    def test_inherited_failure_cascades(self):
        todo = build([("a", []), ("b", ["a"]), ("bad", [])],
                     inherit_failure=True)
        todo.update_status("bad", FAILED)
        todo.add_dependency("a", "bad")
        self.assertEqual(statuses(todo, "ab"), [FAILED, FAILED])


class RandomAgainstBruteForce(unittest.TestCase):
    def test_random_operations(self):
        rng = random.Random(20260526)
        for trial in range(300):
            inherit = trial % 2 == 1
            table = (None, STRICT_TRANSITIONS, RELAXED_TRANSITIONS)[trial % 3]
            todo = ToDoList(transitions=table, inherit_failure=inherit)
            model = NaiveModel(inherit)
            for step in range(40):
                names = list(model.status)
                roll = rng.random()
                if not names or (roll < 0.35 and len(names) < 12):
                    name = f"t{len(names)}"
                    parents = rng.sample(names, rng.randint(0, min(3, len(names))))
                    todo.add_task(name, "", parents)
                    model.add(name, parents)
                elif roll < 0.5:
                    name, parent = rng.choice(names), rng.choice(names)
                    if model.link(name, parent):
                        todo.add_dependency(name, parent)
                    else:
                        with self.assertRaises(ValueError):
                            todo.add_dependency(name, parent)
                else:
                    name = rng.choice(names)
                    new = rng.choice([READY, RUNNING, DONE, DONE, FAILED, BLOCKED])
                    if table and new not in table[model.status[name]]:
                        with self.assertRaises(ValueError):
                            todo.update_status(name, new)
                    else:
                        todo.update_status(name, new)
                        model.update(name, new)
                for name, expected in model.status.items():
                    self.assertIs(todo.get_task(name).status, expected)
            self.assertTrue(
                is_valid_order(todo.get_topological_order(), model.parents))

    def test_random_graphs_with_cycles(self):
        rng = random.Random(7)
        outcomes = set()
        for _ in range(500):
            names = [str(i) for i in range(rng.randint(1, 6))]
            parents = {n: rng.sample(names, rng.randint(0, min(2, len(names))))
                       for n in names}
            # Brute force: peel off tasks whose parents are all gone.
            left = set(names)
            while True:
                free = {n for n in left if not left & set(parents[n])}
                if not free:
                    break
                left -= free
            outcomes.add(bool(left))
            if left:
                with self.assertRaises(ValueError):
                    execution_order(parents)
            else:
                self.assertTrue(is_valid_order(execution_order(parents), parents))
        self.assertEqual(outcomes, {True, False})


if __name__ == "__main__":
    unittest.main()
