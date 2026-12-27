"""Tests for a017. Any valid order is accepted."""
import random
import unittest

from solution import (
    CycleError,
    PackageInstaller,
    build_order,
    task_order,
    tasks_to_rerun,
)

DIAMOND = {
    "app": ["lib", "log"],
    "lib": ["core"],
    "log": ["core"],
    "core": [],
    "game": ["core"],
}


class FakePackage:
    """A package that records its installs and can fail a set number of times."""

    def __init__(self, name, log, failures=0):
        self.name = name
        self.log = log
        self.failures = failures

    def install(self):
        if self.failures:
            self.failures -= 1
            raise RuntimeError(self.name)
        self.log.append(self.name)


class BudgetList(list):
    """A list that fails the test when it is read far too many times."""

    reads = 0

    def __iter__(self):
        self.reads += 1
        if self.reads > 1000:
            raise AssertionError("a dependency list was read more than 1000 times")
        return super().__iter__()


def make_packages(graph, failures=None):
    log = []
    failures = failures or {}
    objects = {name: FakePackage(name, log, failures.get(name, 0)) for name in graph}
    links = {objects[a]: [objects[b] for b in needs] for a, needs in graph.items()}
    return objects, links, log


def brute_reach(graph, starts):
    """Return starts and everything reachable, by repeated full scans."""
    found = set(starts)
    while True:
        more = {b for a in found for b in graph[a]} - found
        if not more:
            return found
        found |= more


def brute_has_cycle(graph, nodes):
    """A cycle exists when some node can reach itself in one or more steps."""
    return any(node in brute_reach(graph, graph[node]) for node in nodes)


def random_graph(rng, size, edges, acyclic):
    names = [f"n{i}" for i in range(size)]
    rng.shuffle(names)
    graph = {name: [] for name in rng.sample(names, size)}
    for _ in range(edges):
        i, j = rng.randrange(size), rng.randrange(size)
        if acyclic:
            if i == j:
                continue
            i, j = max(i, j), min(i, j)
        graph[names[i]].append(names[j])
    return graph


class Base(unittest.TestCase):
    def assert_valid(self, graph, order, expected):
        self.assertIsInstance(order, list)
        self.assertEqual(len(order), len(set(order)), "a name is repeated")
        self.assertEqual(set(order), set(expected))
        place = {name: i for i, name in enumerate(order)}
        for name in order:
            for need in graph[name]:
                if need in place:
                    self.assertLess(place[need], place[name], f"{need} before {name}")

    def assert_cycle(self, graph, call):
        with self.assertRaises(CycleError) as caught:
            call()
        cycle = caught.exception.cycle
        self.assertGreaterEqual(len(cycle), 2)
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(len(set(cycle)), len(cycle) - 1)
        for a, b in zip(cycle, cycle[1:]):
            self.assertIn(b, graph[a])

    def assert_plain_value_error(self, call):
        with self.assertRaises(ValueError) as caught:
            call()
        self.assertNotIsInstance(caught.exception, CycleError)


class BuildOrderTests(Base):
    def test_diamond(self):
        order = build_order(DIAMOND, "app")
        self.assertIn(
            order, (["core", "lib", "log", "app"], ["core", "log", "lib", "app"])
        )

    def test_inner_target(self):
        self.assertEqual(build_order(DIAMOND, "lib"), ["core", "lib"])

    def test_dependency_that_points_back(self):
        graph = {"app": ["lib"], "lib": ["core"], "core": ["lib"]}
        self.assert_cycle(graph, lambda: build_order(graph, "app"))

    def test_small_cases(self):
        self.assertEqual(build_order({"core": []}, "core"), ["core"])
        graph = {"app": ["app"]}
        self.assert_cycle(graph, lambda: build_order(graph, "app"))
        self.assert_plain_value_error(lambda: build_order({"app": ["lib"]}, "app"))

    def test_direct_need_that_is_also_indirect(self):
        graph = {"a": ["c", "b"], "b": ["c"], "c": []}
        self.assertEqual(build_order(graph, "a"), ["c", "b", "a"])
        graph = {"a": ["b", "c"], "b": ["c"], "c": []}
        self.assertEqual(build_order(graph, "a"), ["c", "b", "a"])

    def test_repeated_need_counts_once(self):
        self.assertEqual(build_order({"a": ["b", "b"], "b": []}, "a"), ["b", "a"])

    def test_unrelated_problems_are_ignored(self):
        graph = {"a": ["b"], "b": [], "x": ["y"], "y": ["x"], "z": ["missing"]}
        self.assertEqual(build_order(graph, "a"), ["b", "a"])

    def test_cycle_after_a_finished_branch(self):
        graph = {"a": ["ok", "b"], "ok": [], "b": ["ok", "c"], "c": ["ok", "a"]}
        self.assert_cycle(graph, lambda: build_order(graph, "a"))

    def test_bad_names(self):
        self.assert_plain_value_error(lambda: build_order({}, "a"))
        self.assert_plain_value_error(lambda: build_order({"a": []}, ""))
        self.assert_plain_value_error(lambda: build_order({"a": []}, None))
        self.assert_plain_value_error(lambda: build_order({"a": [1], 1: []}, "a"))
        self.assert_plain_value_error(lambda: build_order({"a": [""], "": []}, "a"))

    def test_bare_string_needs(self):
        graph = {"a": "bc", "b": [], "c": []}
        self.assert_plain_value_error(lambda: build_order(graph, "a"))

    def test_input_is_not_changed(self):
        graph = {name: list(needs) for name, needs in DIAMOND.items()}
        build_order(graph, "app")
        self.assertEqual(graph, DIAMOND)

    def test_long_chain(self):
        size = 30_000
        graph = {f"p{i}": [f"p{i + 1}"] for i in range(size - 1)}
        graph[f"p{size - 1}"] = []
        expected = [f"p{i}" for i in reversed(range(size))]
        self.assertEqual(build_order(graph, "p0"), expected)
        graph[f"p{size - 1}"] = ["p0"]
        self.assert_cycle(graph, lambda: build_order(graph, "p0"))

    def test_shared_work_is_not_repeated(self):
        layers = 40
        graph = {"end": BudgetList()}
        for i in range(layers):
            needs = [f"l{i + 1}", f"r{i + 1}"] if i + 1 < layers else ["end"]
            graph[f"l{i}"] = BudgetList(needs)
            graph[f"r{i}"] = BudgetList(needs)
        order = build_order(graph, "l0")
        self.assert_valid(graph, order, set(graph) - {"r0"})

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        cycles = 0
        for trial in range(1500):
            size = rng.randint(1, 8)
            graph = random_graph(rng, size, rng.randint(0, 12), trial % 2 == 0)
            target = rng.choice(list(graph))
            needed = brute_reach(graph, [target])
            if brute_has_cycle(graph, needed):
                cycles += 1
                self.assert_cycle(graph, lambda: build_order(graph, target))
            else:
                order = build_order(graph, target)
                self.assert_valid(graph, order, needed)
                self.assertEqual(order[-1], target)
        self.assertGreater(cycles, 100)


class InstallerTests(Base):
    def test_diamond(self):
        objects, links, log = make_packages(DIAMOND)
        PackageInstaller(links).install_with_dependencies(objects["app"])
        self.assert_valid(DIAMOND, log, {"app", "lib", "log", "core"})

    def test_second_call_installs_only_new_packages(self):
        objects, links, log = make_packages(DIAMOND)
        installer = PackageInstaller(links)
        installer.install_with_dependencies(objects["lib"])
        self.assertEqual(log, ["core", "lib"])
        installer.install_with_dependencies(objects["lib"])
        self.assertEqual(log, ["core", "lib"])
        installer.install_with_dependencies(objects["app"])
        self.assertEqual(log, ["core", "lib", "log", "app"])

    def test_two_installers_do_not_share_memory(self):
        objects, links, log = make_packages({"a": []})
        PackageInstaller(links).install_with_dependencies(objects["a"])
        PackageInstaller(links).install_with_dependencies(objects["a"])
        self.assertEqual(log, ["a", "a"])

    def test_cycle_installs_nothing(self):
        graph = {"a": ["ok", "b"], "ok": [], "b": ["a"]}
        objects, links, log = make_packages(graph)
        installer = PackageInstaller(links)
        for _ in range(2):
            self.assert_cycle(
                links, lambda: installer.install_with_dependencies(objects["a"])
            )
            self.assertEqual(log, [])
        installer.install_with_dependencies(objects["ok"])
        self.assertEqual(log, ["ok"])

    def test_unknown_package_installs_nothing(self):
        objects, links, log = make_packages({"a": ["ok", "b"], "ok": [], "b": []})
        del links[objects["b"]]
        installer = PackageInstaller(links)
        self.assert_plain_value_error(
            lambda: installer.install_with_dependencies(objects["a"])
        )
        self.assertEqual(log, [])

    def test_failed_install_can_be_continued(self):
        graph = {"a": ["b"], "b": ["c"], "c": []}
        objects, links, log = make_packages(graph, failures={"b": 1})
        installer = PackageInstaller(links)
        with self.assertRaises(RuntimeError):
            installer.install_with_dependencies(objects["a"])
        self.assertEqual(log, ["c"])
        installer.install_with_dependencies(objects["a"])
        self.assertEqual(log, ["c", "b", "a"])


class TaskOrderTests(Base):
    def test_all_tasks_are_present(self):
        self.assert_valid(DIAMOND, task_order(DIAMOND), DIAMOND)

    def test_empty_map(self):
        self.assertEqual(task_order({}), [])

    def test_cycle_in_a_separate_part(self):
        graph = {"a": [], "x": ["y"], "y": ["x"]}
        self.assert_cycle(graph, lambda: task_order(graph))

    def test_bad_names(self):
        self.assert_plain_value_error(lambda: task_order({"a": ["b"]}))
        self.assert_plain_value_error(lambda: task_order({"": []}))
        self.assert_plain_value_error(lambda: task_order({3: []}))

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for trial in range(800):
            size = rng.randint(1, 8)
            graph = random_graph(rng, size, rng.randint(0, 12), trial % 2 == 0)
            if brute_has_cycle(graph, graph):
                self.assert_cycle(graph, lambda: task_order(graph))
            else:
                self.assert_valid(graph, task_order(graph), graph)


class RerunTests(Base):
    def test_shared_root_of_the_diamond(self):
        self.assert_valid(DIAMOND, tasks_to_rerun(DIAMOND, ["core"]), DIAMOND)

    def test_unchanged_prerequisites_are_left_out(self):
        self.assertEqual(tasks_to_rerun(DIAMOND, ["lib"]), ["lib", "app"])
        self.assertEqual(tasks_to_rerun(DIAMOND, ["app"]), ["app"])

    def test_two_changed_roots_and_an_unrelated_branch(self):
        graph = {
            "report": ["join"], "join": ["left", "right"], "left": [], "right": [],
            "other": ["base"], "base": [],
        }
        result = tasks_to_rerun(graph, ["left", "right"])
        self.assert_valid(graph, result, {"left", "right", "join", "report"})

    def test_changed_task_above_another_changed_task(self):
        graph = {"c": ["b"], "b": ["a"], "a": []}
        self.assertEqual(tasks_to_rerun(graph, ["c", "a", "c"]), ["a", "b", "c"])

    def test_no_changes(self):
        self.assertEqual(tasks_to_rerun(DIAMOND, []), [])

    def test_cycle_is_rejected_even_when_unaffected(self):
        graph = {"a": [], "x": ["y"], "y": ["x"]}
        self.assert_cycle(graph, lambda: tasks_to_rerun(graph, ["a"]))
        self.assert_cycle(graph, lambda: tasks_to_rerun(graph, []))

    def test_bad_changed_names(self):
        self.assert_plain_value_error(lambda: tasks_to_rerun({"a": []}, ["b"]))
        self.assert_plain_value_error(lambda: tasks_to_rerun({"a": []}, "a"))
        self.assert_plain_value_error(lambda: tasks_to_rerun({"a": []}, [0]))

    def test_changed_can_be_a_one_time_iterator(self):
        self.assertEqual(tasks_to_rerun(DIAMOND, iter(["lib"])), ["lib", "app"])

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(800):
            size = rng.randint(1, 8)
            graph = random_graph(rng, size, rng.randint(0, 12), True)
            changed = rng.sample(list(graph), rng.randint(0, min(3, size)))
            expected = {
                task for task in graph if brute_reach(graph, [task]) & set(changed)
            }
            self.assert_valid(graph, tasks_to_rerun(graph, changed), expected)


class AdversarialTests(Base):
    def test_one_time_iterators_as_needs(self):
        def graph():
            return {"c": iter(["b"]), "b": iter(["a"]), "a": iter([])}

        self.assertEqual(build_order(graph(), "c"), ["a", "b", "c"])
        self.assertEqual(task_order(graph()), ["a", "b", "c"])
        # The rerun needs the edges twice, once for the order and once to walk outward.
        self.assertEqual(tasks_to_rerun(graph(), ["a"]), ["a", "b", "c"])

    def test_names_that_cannot_be_hashed(self):
        for bad in ([["b"]], [{}], [None], None, 5):
            graph = {"a": bad}
            with self.subTest(bad=bad):
                self.assert_plain_value_error(lambda: build_order(graph, "a"))
                self.assert_plain_value_error(lambda: task_order(graph))
                self.assert_plain_value_error(lambda: tasks_to_rerun(graph, ["a"]))
        self.assert_plain_value_error(lambda: build_order({"a": []}, ["a"]))

    def test_non_ascii_digit_is_a_different_name(self):
        graph = {"p1": ["p\u0661"], "p\u0661": []}
        self.assertEqual(build_order(graph, "p1"), ["p\u0661", "p1"])

    def test_cycle_report_leaves_out_the_path_into_it(self):
        graph = {"in": ["x"], "x": ["y"], "y": ["z"], "z": ["y"]}
        with self.assertRaises(CycleError) as caught:
            build_order(graph, "in")
        self.assertEqual(caught.exception.cycle, ["y", "z", "y"])

    def test_deep_rerun_and_deep_install(self):
        size = 20_000
        graph = {f"p{i}": [f"p{i - 1}"] if i else [] for i in range(size)}
        names = [f"p{i}" for i in range(size)]
        self.assertEqual(tasks_to_rerun(graph, ["p0"]), names)
        objects, links, log = make_packages(graph)
        PackageInstaller(links).install_with_dependencies(objects[names[-1]])
        self.assertEqual(log, names)


if __name__ == "__main__":
    unittest.main()
