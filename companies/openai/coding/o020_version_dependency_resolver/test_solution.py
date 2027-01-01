import itertools
import random
import time
import unittest

from solution import (
    ConflictError,
    CycleError,
    Registry,
    Requirement,
    build_clauses,
    conflicting_requests,
    install_order,
    parse_requirement,
    parse_version,
    resolve,
    resolve_with_clauses,
    solve_clauses,
)

SHOP = [
    "A v1 requires B >= 2.0",
    "A v2 requires B >= 2.0, C < 2",
    "B 1.0",
    "B 2.0 requires C >= 1",
    "B 3.0 requires C >= 2",
    "C 1.0",
    "C 2.0",
]

OPS = {
    "": lambda a, b: True,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
}


# The brute force uses plain integers for versions. data[package][version] is a list of
# (package, operator, integer) rules.


def rule_text(rule):
    name, op, number = rule
    return f"{name} {op} {number}" if op else name


def to_lines(data):
    lines = []
    for name, releases in data.items():
        for version, rules in releases.items():
            tail = " requires " + ", ".join(map(rule_text, rules)) if rules else ""
            lines.append(f"{name} {version}{tail}")
    return lines


def walk_key(data, requests, selection, locked=None):
    """Return the preference key of a valid selection, or None for an invalid one."""
    locked = locked or {}
    rules = list(requests)
    order, key, position = [], [], 0
    for rule in rules:
        if rule[0] not in order:
            order.append(rule[0])
    while position < len(order):
        name = order[position]
        position += 1
        if name not in selection:
            return None
        version = selection[name]
        ranked = sorted(data[name], key=lambda v: (v != locked.get(name), -v))
        key.append(ranked.index(version))
        for rule in data[name][version]:
            rules.append(rule)
            if rule[0] not in order:
                order.append(rule[0])
    if set(order) != set(selection):
        return None
    if not all(OPS[op](selection[name], number) for name, op, number in rules):
        return None
    return tuple(key)


def brute_force(data, requests, locked=None):
    best = None
    names = list(data)
    for picks in itertools.product(*([None, *data[name]] for name in names)):
        selection = {n: v for n, v in zip(names, picks) if v is not None}
        key = walk_key(data, requests, selection, locked)
        if key is not None and (best is None or key < best[0]):
            best = (key, selection)
    return None if best is None else best[1]


def random_case(rng):
    names = ["a", "b", "c", "d", "e"][: rng.randint(1, 5)]
    targets = names + (["ghost"] if rng.random() < 0.1 else [])

    def rule():
        return (rng.choice(targets), rng.choice(list(OPS)), rng.randint(0, 4))

    data = {
        name: {
            version: [rule() for _ in range(rng.choice([0, 1, 1, 2, 3]))]
            for version in rng.sample([1, 2, 3], rng.randint(1, 3))
        }
        for name in names
    }
    return data, [rule() for _ in range(rng.randint(0, 3))]


def as_ints(selection):
    return {name: int(text) for name, text in selection.items()}


class ParsingTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(parse_version("v1"), (1,))
        self.assertEqual(parse_version("2.0"), (2,))
        self.assertEqual(parse_version("1.20.0"), (1, 20))
        self.assertEqual(parse_version("1.0.3"), (1, 0, 3))
        self.assertEqual(parse_version("0.0"), ())

    def test_numbers_are_not_compared_as_text(self):
        self.assertGreater(parse_version("1.10"), parse_version("1.9"))
        self.assertGreater(parse_version("1.0.1"), parse_version("1"))

    def test_malformed_versions(self):
        for text in ["", "v", "1.", ".1", "1..2", "-1", "1.x", "1 ", "V1", "\u0661", "1.\u00b2", "1\n"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_version(text)

    def test_requirement(self):
        self.assertEqual(parse_requirement("B >= 2.0"), Requirement("B", ">=", (2,)))
        self.assertEqual(parse_requirement(" my-lib<v3.1 "), Requirement("my-lib", "<", (3, 1)))
        self.assertEqual(parse_requirement("B"), Requirement("B"))

    def test_boundaries_of_each_operator(self):
        expected = {
            ">=": (False, True, True),
            "<=": (True, True, False),
            "==": (False, True, False),
            "!=": (True, False, True),
            ">": (False, False, True),
            "<": (True, False, False),
        }
        for op, answers in expected.items():
            rule = parse_requirement(f"B {op} 2.0")
            got = tuple(rule.accepts(parse_version(v)) for v in ("1.9", "2", "2.0.1"))
            self.assertEqual(got, answers, op)
        self.assertTrue(parse_requirement("B").accepts(()))

    def test_malformed_requirements(self):
        for text in ["", "B >=", ">= 2", "B 2.0", "B => 2", "B = 2", "B >= x", "B >= 1 < 3", "9b"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_requirement(text)

    def test_malformed_lines(self):
        for line in ["A", "A one", "A 1 requires", "A 1 requires B,", "A 1 needs B", "A 1 requires B C"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                Registry([line])

    def test_same_version_twice(self):
        with self.assertRaises(ValueError):
            Registry(["A 1.0", "A v1"])

    def test_blank_lines_and_order_of_lines(self):
        registry = Registry(["", "A 1.9", "   ", "A 1.10", "  A 1.2  "])
        self.assertEqual(registry.versions("A"), ["1.10", "1.9", "1.2"])


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry(SHOP)

    def test_versions(self):
        self.assertEqual(self.registry.versions("B"), ["3.0", "2.0", "1.0"])
        self.assertEqual(self.registry.versions("A"), ["v2", "v1"])

    def test_matching(self):
        self.assertEqual(self.registry.matching("B", ["B >= 2.0"]), ["3.0", "2.0"])
        self.assertEqual(self.registry.matching("B", ["B >= 2.0", "B < 3"]), ["2.0"])
        self.assertEqual(self.registry.matching("B", ["B > 3"]), [])
        self.assertEqual(self.registry.matching("B"), ["3.0", "2.0", "1.0"])

    def test_requirements_of(self):
        self.assertEqual(
            self.registry.requirements_of("A", "2.0"),
            [Requirement("B", ">=", (2,)), Requirement("C", "<", (2,))],
        )
        self.assertEqual(self.registry.requirements_of("C", "1"), [])

    def test_dependents(self):
        self.assertEqual(self.registry.dependents("B", "2.0"), [("A", "v2"), ("A", "v1")])
        self.assertEqual(self.registry.dependents("B", "1.0"), [])
        self.assertEqual(self.registry.dependents("C", "1.0"), [("A", "v2"), ("B", "2.0")])
        self.assertEqual(self.registry.dependents("C", "2.0"), [("B", "3.0"), ("B", "2.0")])
        self.assertEqual(self.registry.dependents("A", "v1"), [])

    def test_dependents_checks_all_rules_and_reports_once(self):
        registry = Registry(["X 1 requires Y >= 1, Y < 3", "Y 1", "Y 3"])
        self.assertEqual(registry.dependents("Y", "1"), [("X", "1")])
        self.assertEqual(registry.dependents("Y", "3"), [])

    def test_unknown_names(self):
        calls = [
            lambda: self.registry.versions("Z"),
            lambda: self.registry.matching("Z"),
            lambda: self.registry.matching("B", ["C >= 1"]),
            lambda: self.registry.requirements_of("Z", "1"),
            lambda: self.registry.requirements_of("B", "9"),
            lambda: self.registry.dependents("B", "9"),
        ]
        for call in calls:
            with self.assertRaises(ValueError):
                call()


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry(SHOP)

    def test_examples(self):
        self.assertEqual(resolve(self.registry, ["A"]), {"A": "v2", "B": "2.0", "C": "1.0"})
        self.assertEqual(
            resolve(self.registry, ["A", "C >= 2"]), {"A": "v1", "B": "3.0", "C": "2.0"}
        )
        with self.assertRaises(ConflictError):
            resolve(self.registry, ["B >= 3", "C < 2"])

    def test_small_cases(self):
        self.assertEqual(resolve(self.registry, []), {})
        self.assertEqual(resolve(self.registry, ["C"]), {"C": "2.0"})
        with self.assertRaises(ConflictError):
            resolve(self.registry, ["Z"])
        with self.assertRaises(ConflictError):
            resolve(self.registry, ["C > 2"])
        with self.assertRaises(ValueError):
            resolve(self.registry, ["C >> 2"])

    def test_request_order_decides_who_gets_the_newest(self):
        registry = Registry(["X 1", "X 2 requires Y < 2", "Y 1", "Y 2"])
        self.assertEqual(resolve(registry, ["X", "Y"]), {"X": "2", "Y": "1"})
        self.assertEqual(resolve(registry, ["Y", "X"]), {"Y": "2", "X": "1"})

    def test_missing_package_only_rules_out_its_requirer(self):
        registry = Registry(["X 1", "X 2 requires Gone"])
        self.assertEqual(resolve(registry, ["X"]), {"X": "1"})

    def test_circle_and_self_requirement(self):
        registry = Registry(["P 1 requires Q", "Q 1 requires P", "S 1", "S 2 requires S < 2"])
        self.assertEqual(resolve(registry, ["P", "S"]), {"P": "1", "S": "1", "Q": "1"})

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        solved = failed = 0
        for _ in range(1500):
            data, requests = random_case(rng)
            locked = {n: rng.randint(1, 3) for n in data if rng.random() < 0.3}
            registry = Registry(to_lines(data))
            texts = [rule_text(rule) for rule in requests]
            for lock in ({}, locked):
                expected = brute_force(data, requests, lock)
                lock_text = {name: str(version) for name, version in lock.items()}
                if expected is None:
                    failed += 1
                    with self.assertRaises(ConflictError):
                        resolve(registry, texts, lock_text)
                else:
                    solved += 1
                    self.assertEqual(as_ints(resolve(registry, texts, lock_text)), expected)
        self.assertGreater(solved, 300)
        self.assertGreater(failed, 300)

    def test_unrelated_choices_do_not_multiply_the_work(self):
        names = [f"p{i}" for i in range(10)]
        lines = [f"{name} {v}" for name in names for v in (1, 2, 3)]
        lines += [f"y {v} requires w == 1" for v in (1, 2, 3)]
        lines += [f"z {v} requires w == 2" for v in (1, 2, 3)]
        lines += ["w 1", "w 2"]
        start = time.perf_counter()
        with self.assertRaises(ConflictError):
            resolve(Registry(lines), ["y", *names, "z"])
        self.assertLess(time.perf_counter() - start, 1)

    def test_long_chain(self):
        size = 5000
        lines = [f"n{i} 1 requires n{i + 1}" for i in range(size)] + [f"n{size} 1"]
        registry = Registry(lines)
        selection = resolve(registry, ["n0"])
        self.assertEqual(len(selection), size + 1)
        self.assertEqual(install_order(registry, selection)[0], f"n{size}")


    def test_first_asker_can_change_while_the_package_stays_needed(self):
        # W is first asked for by X 2. After the jump back to X, only Z asks for it.
        registry = Registry(
            ["X 2 requires W == 1", "X 1", "Z 1 requires W == 2", "W 1", "W 2"]
        )
        self.assertEqual(resolve(registry, ["X", "Z"]), {"X": "1", "Z": "1", "W": "2"})

    def test_blame_passes_through_a_chain_to_an_early_choice(self):
        # C fails because of X. B and A have no other version, and U has nothing to do with it.
        registry = Registry(["X 1", "X 2", "U 1", "U 2", "A 1 requires B", "B 1 requires C",
                             "C 1 requires X < 2"])
        self.assertEqual(resolve(registry, ["X", "U", "A"]),
                         {"X": "1", "U": "2", "A": "1", "B": "1", "C": "1"})
        with self.assertRaises(ConflictError):
            resolve(registry, ["X >= 2", "U", "A"])
        self.assertEqual(conflicting_requests(registry, ["X >= 2", "U", "A"]), ["X >= 2", "A"])

    def test_spelling_of_a_version_does_not_matter_in_any_part(self):
        registry = Registry(["B v2", "B 2.0.1", "B 02.1", "A 1.0 requires B != 2.0.0, B < v2.1.0"])
        self.assertEqual(registry.matching("B", ["B >= 2.0.0", "B != 2.1"]), ["2.0.1", "v2"])
        self.assertEqual(registry.dependents("B", "2.0.1.0"), [("A", "1.0")])
        self.assertEqual(registry.dependents("B", "2"), [])
        self.assertEqual(resolve(registry, ["A"], {"B": "2.00"}), {"A": "1.0", "B": "2.0.1"})
        self.assertEqual(resolve(registry, ["B"], {"B": "2.00"}), {"B": "v2"})
        self.assertEqual(install_order(registry, {"A": "v1", "B": "v2.0.1"}), ["B", "A"])

    def test_undo_removes_packages_that_nothing_needs(self):
        registry = Registry(["X 2 requires Extra, Y < 1", "X 1 requires Y", "Extra 1", "Y 1"])
        self.assertEqual(resolve(registry, ["X"]), {"X": "1", "Y": "1"})

    def test_repeated_and_contradicting_requests(self):
        registry = Registry(["B 1", "B 2", "B 3"])
        self.assertEqual(resolve(registry, ["B", "B < 3", "B", "B != 2"]), {"B": "1"})
        with self.assertRaises(ConflictError):
            resolve(registry, ["B > 1", "B < 2"])


class LockedTests(unittest.TestCase):
    def test_locked_version_is_kept_when_possible(self):
        registry = Registry(SHOP)
        self.assertEqual(resolve(registry, ["C"], {"C": "1"}), {"C": "1.0"})
        self.assertEqual(resolve(registry, ["C >= 2"], {"C": "1.0"}), {"C": "2.0"})
        self.assertEqual(resolve(registry, ["C"], {"C": "7", "Z": "1"}), {"C": "2.0"})
        with self.assertRaises(ValueError):
            resolve(registry, ["C"], {"C": "old"})


class InstallOrderTests(unittest.TestCase):
    def test_example(self):
        registry = Registry(SHOP)
        self.assertEqual(
            install_order(registry, {"A": "v2", "B": "2.0", "C": "1.0"}), ["C", "B", "A"]
        )
        self.assertEqual(install_order(registry, {}), [])

    def test_ties_go_by_name_among_ready_packages(self):
        registry = Registry(["z 1", "b 1 requires z", "c 1", "a 1 requires c, c >= 1"])
        self.assertEqual(
            install_order(registry, dict.fromkeys("abcz", "1")), ["c", "a", "z", "b"]
        )

    def test_cycle_and_self_requirement(self):
        registry = Registry(["P 1 requires Q", "Q 1 requires P", "S 1 requires S"])
        with self.assertRaises(CycleError):
            install_order(registry, {"P": "1", "Q": "1", "S": "1"})
        self.assertEqual(install_order(registry, {"S": "1"}), ["S"])

    def test_package_that_only_waits_for_a_circle(self):
        registry = Registry(["A 1 requires P", "P 1 requires Q", "Q 1 requires P", "Z 1"])
        with self.assertRaises(CycleError):
            install_order(registry, dict.fromkeys("APQZ", "1"))

    def test_broken_selection(self):
        registry = Registry(SHOP)
        for selection in [{"A": "v1"}, {"A": "v1", "B": "1.0"}, {"C": "9"}]:
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                install_order(registry, selection)


class ConflictingRequestsTests(unittest.TestCase):
    def test_example(self):
        registry = Registry(SHOP)
        self.assertEqual(
            conflicting_requests(registry, ["A", "B >= 3", "C < 2"]), ["B >= 3", "C < 2"]
        )
        self.assertEqual(conflicting_requests(registry, ["A"]), [])
        self.assertEqual(conflicting_requests(registry, ["A", "Z"]), ["Z"])

    def test_random_results_cannot_shrink(self):
        rng = random.Random(21)
        conflicts = 0
        for _ in range(400):
            data, requests = random_case(rng)
            requests += random_case(rng)[1]
            requests = [r for r in requests if r[0] in data or r[0] == "ghost"]
            texts = [rule_text(rule) for rule in requests]
            back = dict(zip(texts, requests))
            result = conflicting_requests(Registry(to_lines(data)), texts)
            if brute_force(data, requests) is not None:
                self.assertEqual(result, [])
                continue
            conflicts += 1
            rules = [back[text] for text in result]
            self.assertIsNone(brute_force(data, rules))
            for i in range(len(rules)):
                self.assertIsNotNone(brute_force(data, rules[:i] + rules[i + 1 :]))
            remaining = iter(texts)
            self.assertTrue(all(text in remaining for text in result))
        self.assertGreater(conflicts, 50)


class ClauseTests(unittest.TestCase):
    def test_clauses_of_a_small_registry(self):
        registry = Registry(["X 1 requires Y >= 2", "Y 1", "Y 2", "Other 1"])
        variables, clauses = build_clauses(registry, ["X"])
        self.assertEqual(sorted(variables), [("X", "1"), ("Y", "1"), ("Y", "2")])
        number = {pair: i + 1 for i, pair in enumerate(variables)}
        x1, y1, y2 = number["X", "1"], number["Y", "1"], number["Y", "2"]
        self.assertEqual(
            sorted(map(sorted, clauses)), sorted(map(sorted, [[x1], [-y1, -y2], [-x1, y2]]))
        )

    def test_solver_against_truth_tables(self):
        rng = random.Random(22)
        answers = set()
        for _ in range(500):
            count = rng.randint(1, 6)
            clauses = [
                [rng.choice([-1, 1]) * rng.randint(1, count) for _ in range(rng.randint(1, 3))]
                for _ in range(rng.randint(0, 14))
            ]

            def holds(values):
                return all(any(values[abs(x) - 1] == (x > 0) for x in c) for c in clauses)

            possible = any(map(holds, itertools.product([False, True], repeat=count)))
            values = solve_clauses(count, clauses)
            answers.add(possible)
            self.assertEqual(values is not None, possible)
            if values is not None:
                self.assertEqual(len(values), count)
                self.assertTrue(holds(values))
        self.assertEqual(answers, {True, False})

    def test_solver_edges(self):
        self.assertEqual(solve_clauses(0, []), [])
        self.assertIsNone(solve_clauses(1, [[]]))
        for clause in ([0], [3], [-3]):
            with self.assertRaises(ValueError):
                solve_clauses(2, [clause])

    def test_agrees_with_brute_force(self):
        rng = random.Random(23)
        for _ in range(600):
            data, requests = random_case(rng)
            registry = Registry(to_lines(data))
            texts = [rule_text(rule) for rule in requests]
            if brute_force(data, requests) is None:
                with self.assertRaises(ConflictError):
                    resolve_with_clauses(registry, texts)
            else:
                selection = as_ints(resolve_with_clauses(registry, texts))
                self.assertIsNotNone(walk_key(data, requests, selection))

    def test_resolver_can_answer_clause_puzzles(self):
        # Each variable is a package with version 1 (false) or 2 (true). Each clause is a
        # package with one version for each literal.
        rng = random.Random(24)
        answers = set()
        for _ in range(150):
            count = 4
            clauses = [
                [
                    rng.choice([-1, 1]) * x
                    for x in rng.sample(range(1, count + 1), rng.randint(1, 3))
                ]
                for _ in range(rng.randint(1, 8))
            ]
            lines = [f"x{i} {v}" for i in range(1, count + 1) for v in (1, 2)]
            for j, clause in enumerate(clauses):
                for k, literal in enumerate(clause, 1):
                    lines.append(f"c{j} {k} requires x{abs(literal)} == {2 if literal > 0 else 1}")
            try:
                resolve(Registry(lines), [f"c{j}" for j in range(len(clauses))])
                answer = True
            except ConflictError:
                answer = False
            self.assertEqual(answer, solve_clauses(count, clauses) is not None)
            answers.add(answer)
        self.assertEqual(answers, {True, False})


if __name__ == "__main__":
    unittest.main()
