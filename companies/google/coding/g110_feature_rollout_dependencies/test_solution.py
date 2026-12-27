import random
import unittest

from solution import (
    REASON_BOTH,
    REASON_COUNTRY,
    REASON_ENABLED,
    REASON_VERSION,
    FeatureRule,
    ResultDecision,
    RolloutSystem,
    User,
    parse_manifest,
    parse_version,
)

ON = ResultDecision(True, REASON_ENABLED)
USER = User("US", "android", "14")


def rule(countries=("US",), android="12", ios="16"):
    return FeatureRule(frozenset(countries), android, ios)


def system(manifest, names="ABCDEXY", released=(), **special):
    rules = {name: special.get(name, rule()) for name in names}
    return RolloutSystem(rules, manifest, released)


def loop(*members):
    text = " -> ".join(members + members[:1])
    return ResultDecision(False, "dependency cycle: " + text, members)


class ParserTest(unittest.TestCase):
    def test_several_dependencies_become_several_entries(self):
        self.assertEqual(parse_manifest("A: B, C,D"), {"A": ["B", "C", "D"]})

    def test_empty_lines_and_lists(self):
        text = "\n  \nA:\nB\nC: D,\nE: ,F,, F\r\n"
        self.assertEqual(
            parse_manifest(text),
            {"A": [], "B": [], "C": ["D"], "E": ["F"]},
        )
        self.assertEqual(parse_manifest(""), {})

    def test_bad_lines(self):
        for text in (": B", "A B: C", "A: B C", "A: B:C", "A: B\nA: C"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_manifest(text)


class VersionTest(unittest.TestCase):
    def test_numeric_order(self):
        self.assertLess(parse_version("9"), parse_version("10"))
        self.assertLess(parse_version("14.9"), parse_version("14.10"))
        self.assertEqual(parse_version("14.0.0"), parse_version("14"))
        self.assertEqual(parse_version("0"), ())

    def test_bad_versions(self):
        for text in ("", "1.", ".1", "-1", "1a", " 1", "\u0661", "\u00b2"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_version(text)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            User("US", "windows", "1")
        with self.assertRaises(ValueError):
            User("US", "ios", "x")
        with self.assertRaises(ValueError):
            rule(android="")
        with self.assertRaises(ValueError):
            rule(ios="1..0")
        with self.assertRaises(ValueError):
            system("").evaluate("Q", USER)
        with self.assertRaises(ValueError):
            system("", names="A", released=["A"])
        with self.assertRaises(ValueError):
            RolloutSystem({"A B": rule()})


class GateTest(unittest.TestCase):
    def test_each_rejection(self):
        app = system("")
        cases = [
            (User("US", "android", "12"), ON),
            (User("US", "android", "12.0"), ON),
            (User("US", "android", "11.9"), ResultDecision(False, REASON_VERSION)),
            (User("US", "ios", "16"), ON),
            (User("US", "ios", "14"), ResultDecision(False, REASON_VERSION)),
            (User("FR", "android", "14"), ResultDecision(False, REASON_COUNTRY)),
            (User("FR", "android", "1"), ResultDecision(False, REASON_BOTH)),
            (User("us", "android", "14"), ResultDecision(False, REASON_COUNTRY)),
        ]
        for user, expected in cases:
            with self.subTest(user=user):
                self.assertEqual(app.evaluate("A", user), expected)

    def test_rejected_entry_does_not_read_dependencies(self):
        app = system("A: B\nB: A", A=rule(countries=()))
        self.assertEqual(
            app.evaluate("A", USER), ResultDecision(False, REASON_COUNTRY)
        )


class ExampleTest(unittest.TestCase):
    def test_table_in_question(self):
        app = system(
            "A: B\nB: C, D\nD: R\nE: F\nF: E\nG: E",
            names="ABCDEFG",
            released=["R"],
            C=rule(android="15"),
        )
        abroad = User("FR", "android", "14")
        old = ResultDecision(False, REASON_VERSION)
        table = [
            ("D", USER, ON),
            ("C", USER, old),
            ("A", USER, old),
            ("C", abroad, ResultDecision(False, REASON_BOTH)),
            ("D", abroad, ResultDecision(False, REASON_COUNTRY)),
            ("E", USER, loop("E", "F")),
            ("G", USER, loop("E", "F")),
        ]
        for name, user, expected in table:
            with self.subTest(name=name, user=user):
                self.assertEqual(app.evaluate(name, user), expected)


class DependencyTest(unittest.TestCase):
    def test_single_dependency_is_evaluated(self):
        self.assertEqual(system("A: B").evaluate("A", USER), ON)

    def test_dependency_result_is_passed_up(self):
        app = system("A: B\nB: C", C=rule(android="15"))
        self.assertEqual(
            app.evaluate("A", USER), ResultDecision(False, REASON_VERSION)
        )

    def test_released_dependency_is_satisfied(self):
        app = system("A: R\nR: A", names="A", released=["R"])
        self.assertEqual(app.evaluate("A", USER), ON)
        self.assertEqual(app.evaluate("R", User("FR", "ios", "1")), ON)

    def test_unknown_dependency(self):
        self.assertEqual(
            system("A: Z").evaluate("A", USER),
            ResultDecision(False, "unknown dependency: Z"),
        )

    def test_shared_dependency_is_not_a_cycle(self):
        app = system("A: B, C\nB: D\nC: D")
        self.assertEqual(app.evaluate("A", USER), ON)

    def test_direct_cycle(self):
        app = system("A: B\nB: A")
        self.assertEqual(app.evaluate("A", USER), loop("A", "B"))
        self.assertEqual(app.evaluate("B", USER), loop("B", "A"))

    def test_self_cycle(self):
        self.assertEqual(system("A: A").evaluate("A", USER), loop("A"))

    def test_long_cycle_names_every_member(self):
        app = system("A: B\nB: C\nC: D\nD: A")
        self.assertEqual(app.evaluate("A", USER), loop("A", "B", "C", "D"))

    def test_cycle_below_the_entry(self):
        app = system("X: Y\nY: B\nB: C\nC: B")
        self.assertEqual(app.evaluate("X", USER), loop("B", "C"))

    def test_cycle_behind_second_dependency(self):
        app = system("A: E, B\nB: A")
        self.assertEqual(app.evaluate("A", USER), loop("A", "B"))

    def test_first_failure_in_written_order_wins(self):
        app = system("A: E, B\nB: A", E=rule(countries=()))
        self.assertEqual(
            app.evaluate("A", USER), ResultDecision(False, REASON_COUNTRY)
        )
        app = system("A: B, E\nB: A", E=rule(countries=()))
        self.assertEqual(app.evaluate("A", USER), loop("A", "B"))

    def test_calls_do_not_share_state(self):
        app = system("A: B")
        old = User("US", "android", "1")
        self.assertEqual(app.evaluate("A", USER), ON)
        self.assertFalse(app.evaluate("A", old).enable)
        self.assertEqual(app.evaluate("A", USER), ON)

    def test_shared_dependencies_are_not_checked_again(self):
        checks = []

        class CountingRule(FeatureRule):
            def allows_country(self, country):
                checks.append(country)
                return super().allows_country(country)

        names, lines = ["t0"], []
        for i in range(10):
            lines += [f"t{i}: l{i}, r{i}", f"l{i}: t{i+1}", f"r{i}: t{i+1}"]
            names += [f"l{i}", f"r{i}", f"t{i+1}"]
        counting = CountingRule(frozenset({"US"}), "12", "16")
        app = RolloutSystem({n: counting for n in names}, "\n".join(lines))
        self.assertEqual(app.evaluate("t0", USER), ON)
        dependency_entries = 40
        self.assertLessEqual(len(checks), dependency_entries + 1)

    def test_very_long_chain_and_cycle(self):
        size = 5000
        names = [f"f{i}" for i in range(size)]
        lines = [f"{a}: {b}" for a, b in zip(names, names[1:])]
        rules = {name: rule() for name in names}
        chain = RolloutSystem(rules, "\n".join(lines))
        self.assertEqual(chain.evaluate("f0", USER), ON)
        ring = RolloutSystem(rules, "\n".join(lines + [f"{names[-1]}: f0"]))
        self.assertEqual(ring.evaluate("f0", USER).cycle, tuple(names))


class AdversarialTest(unittest.TestCase):
    def test_gate_failure_on_a_loop_member_hides_the_loop(self):
        app = system("A: B\nB: A", B=rule(android="15"))
        self.assertEqual(
            app.evaluate("A", USER), ResultDecision(False, REASON_VERSION)
        )

    def test_released_member_breaks_a_long_loop(self):
        app = system("A: B\nB: R\nR: A", names="AB", released=["R"])
        self.assertEqual(app.evaluate("A", USER), ON)

    def test_loop_after_a_finished_shared_subtree(self):
        app = system("A: B, C\nB: D\nC: D, E\nE: C")
        self.assertEqual(app.evaluate("A", USER), loop("C", "E"))

    def test_repeated_dependency_and_patch_level_version(self):
        app = system("A: B, B, B")
        self.assertEqual(app.evaluate("A", USER), ON)
        self.assertEqual(app.evaluate("A", User("US", "ios", "16.0.1")), ON)
        self.assertFalse(app.evaluate("A", User("US", "ios", "15.99.99")).enable)

    def test_non_ascii_feature_names(self):
        app = system("\u00e9: \u00f1\n\u00f1: \u00e9", names="\u00e9\u00f1")
        self.assertEqual(app.evaluate("\u00e9", USER), loop("\u00e9", "\u00f1"))


def slow_answer(feature, allowed, graph, released, path):
    """Follow the written rules directly, with no memory between branches."""
    if feature in released:
        return ON
    if feature in path:
        return loop(*path[path.index(feature):])
    if feature not in allowed:
        return ResultDecision(False, "unknown dependency: " + feature)
    if not allowed[feature]:
        return ResultDecision(False, REASON_COUNTRY)
    for name in graph.get(feature, []):
        result = slow_answer(name, allowed, graph, released, path + (feature,))
        if not result.enable:
            return result
    return ON


class RandomTest(unittest.TestCase):
    def test_against_direct_rules(self):
        rng = random.Random(110)
        seen = set()
        for _ in range(3000):
            names = list("ABCDEF")[: rng.randint(1, 6)]
            released = ["R"] if rng.random() < 0.3 else []
            targets = names + released + (["Z"] if rng.random() < 0.1 else [])
            graph = {
                n: rng.sample(targets, rng.randint(0, min(2, len(targets))))
                for n in names
            }
            ok = {n: rng.random() < 0.9 for n in names}
            rules = {n: rule() if ok[n] else rule(countries=()) for n in names}
            text = "\n".join(f"{n}: {', '.join(d)}" for n, d in graph.items())
            app = RolloutSystem(rules, text, released)
            for name in names:
                expected = slow_answer(name, ok, graph, set(released), ())
                self.assertEqual(app.evaluate(name, USER), expected, (text, ok))
                seen.add(expected.reason.split(":")[0])
        self.assertEqual(len(seen), 4)


if __name__ == "__main__":
    unittest.main()
