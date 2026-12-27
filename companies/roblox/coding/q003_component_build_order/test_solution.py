"""Tests for q003. Run with: practicebank test q003 --target solution"""
import copy
import itertools
import random
import unittest

from solution import build_order, build_order_with_rules, build_order_without_waves, course_order

ERROR = ["Error"]
BODY = [["hair", "head"], ["torso"], ["leg", "torso"], ["head"]]


def slow_order(rows, tie_rule="row", release_rule="wave", allow_undeclared=False):
    """Rescan everything after each output. This follows the statement and nothing else."""
    declared, seen, needs = [], [], {}
    for row in rows:
        if row[0] not in declared:
            declared.append(row[0])
        for name in row:
            if name not in seen:
                seen.append(name)
        needs[row[0]] = needs.get(row[0], []) + list(row[1:])
    missing = [name for name in seen if name not in declared]
    if missing and not allow_undeclared:
        return ["Error"]
    ranked = {"row": declared + missing, "first_seen": seen, "name": sorted(seen)}[tie_rule]
    done = []
    while len(done) < len(ranked):
        ready = [n for n in ranked if n not in done and all(d in done for d in needs.get(n, []))]
        if not ready:
            return ["Error"]
        done += ready if release_rule == "wave" else ready[:1]
    return done


def random_rows(rng):
    """Small random input. It mixes legal graphs, cycles, missing names and repeated rows."""
    names = [str(i) for i in range(rng.randint(1, 7))]
    rng.shuffle(names)
    position = {name: i for i, name in enumerate(names)}
    keep_legal = rng.random() < 0.7
    rows = []
    for name in names:
        choices = names[: position[name]] if keep_legal else names
        rows.append([name] + [c for c in choices if rng.random() < 0.3])
    if rng.random() < 0.2:
        rows.append(list(rng.choice(rows)))
    rng.shuffle(rows)
    if rng.random() < 0.25:
        rows.pop()
    return rows


class SourceExamples(unittest.TestCase):
    def test_independent(self):
        self.assertEqual(build_order([["head"], ["torso"], ["leg"]]), ["head", "torso", "leg"])

    def test_two_component_cycle(self):
        self.assertEqual(build_order([["head", "leg"], ["leg", "head"]]), ERROR)

    def test_missing_dependency(self):
        self.assertEqual(build_order([["head"], ["leg", "torso"]]), ERROR)

    def test_two_waves(self):
        self.assertEqual(build_order(BODY), ["torso", "head", "hair", "leg"])

    def test_chain(self):
        rows = [["Hair", "Head"], ["Hat", "Hair"], ["Head"]]
        self.assertEqual(build_order(rows), ["Head", "Hair", "Hat"])


class BaseProblem(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(build_order([]), [])

    def test_self_dependency(self):
        self.assertEqual(build_order([["head", "head"]]), ERROR)

    def test_diamond_uses_declaration_order(self):
        rows = [["d", "b", "c"], ["c", "a"], ["b", "a"], ["a"]]
        self.assertEqual(build_order(rows), ["a", "c", "b", "d"])

    def test_waits_for_the_later_dependency(self):
        rows = [["c", "a", "b"], ["d"], ["b", "a"], ["a"]]
        self.assertEqual(build_order(rows), ["d", "a", "b", "c"])

    def test_one_cycle_spoils_everything(self):
        self.assertEqual(build_order([["a"], ["b", "c"], ["c", "b"], ["d", "a"]]), ERROR)

    def test_repeated_dependency_counts_once(self):
        self.assertEqual(build_order([["b", "a", "a"], ["a"]]), ["a", "b"])

    def test_component_declared_twice(self):
        rows = [["x", "a"], ["y", "a"], ["a"], ["b", "a"], ["x", "b"]]
        self.assertEqual(build_order(rows), ["a", "y", "b", "x"])
        self.assertEqual(build_order([["x"], ["y"], ["x"]]), ["x", "y"])

    def test_names_are_exact(self):
        self.assertEqual(build_order([["hat", "Head"], ["head"]]), ERROR)
        self.assertEqual(build_order([["a", ""], [""]]), ["", "a"])

    def test_component_named_error(self):
        self.assertEqual(build_order([["b", "Error"], ["Error"]]), ["Error", "b"])

    def test_input_is_unchanged(self):
        rows = copy.deepcopy(BODY)
        build_order(rows)
        build_order_with_rules(rows, "first_seen", "immediate", True)
        self.assertEqual(rows, BODY)

    def test_malformed_input(self):
        for rows in ([[]], [["a"], []], ["ab"], [["a", 1]], [[None]], [None]):
            for function in (build_order, build_order_without_waves, build_order_with_rules):
                with self.subTest(rows=rows, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(rows)

    def test_long_chain(self):
        size = 50_000
        rows = [[str(i), str(i + 1)] for i in range(size)] + [[str(size)]]
        expected = [str(i) for i in range(size, -1, -1)]
        self.assertEqual(build_order(rows), expected)
        self.assertEqual(build_order_without_waves(rows), expected)

    def test_wide_input(self):
        size = 50_000
        rows = [[str(i), "root"] for i in range(size)] + [["root"]]
        self.assertEqual(build_order(rows), ["root"] + [str(i) for i in range(size)])

    def test_random_against_rescan(self):
        rng = random.Random(3)
        errors = 0
        for _ in range(3000):
            rows = random_rows(rng)
            expected = slow_order(rows)
            errors += expected == ERROR
            self.assertEqual(build_order(rows), expected, rows)
        self.assertGreater(errors, 300)
        self.assertLess(errors, 2700)


class Adversarial(unittest.TestCase):
    def test_non_ascii_digits_are_different_names(self):
        self.assertEqual(build_order([["a", "3"], ["\u0663"]]), ERROR)
        self.assertEqual(build_order([["3", "\u0663"], ["\u0663"]]), ["\u0663", "3"])

    def test_zero_and_negative_labels(self):
        rows = [["0", "-1"], ["-1"], ["-2"]]
        self.assertEqual(build_order(rows), ["-1", "-2", "0"])
        self.assertEqual(build_order_with_rules(rows, "name"), ["-1", "-2", "0"])
        self.assertEqual(build_order_without_waves(rows), ["-1", "0", "-2"])

    def test_short_path_does_not_pull_a_component_forward(self):
        # z depends on wave 0 and on wave 2, so it belongs to wave 3.
        rows = [["z", "a", "c"], ["c", "b"], ["b", "a"], ["a"], ["y", "b"]]
        self.assertEqual(build_order(rows), ["a", "b", "c", "y", "z"])

    def test_second_row_can_close_a_cycle(self):
        self.assertEqual(build_order([["a"], ["b", "a"], ["a", "b"]]), ERROR)


class Variants(unittest.TestCase):
    def test_without_waves_differs_from_base(self):
        self.assertEqual(build_order_without_waves(BODY), ["torso", "leg", "head", "hair"])

    def test_without_waves_errors(self):
        self.assertEqual(build_order_without_waves([["a", "b"], ["b", "a"]]), ERROR)
        self.assertEqual(build_order_without_waves([["a", "b"]]), ERROR)
        self.assertEqual(build_order_without_waves([]), [])

    def test_without_waves_is_smallest_legal_permutation(self):
        rng = random.Random(4)
        for _ in range(200):
            size = rng.randint(1, 6)
            hidden = rng.sample(range(size), size)
            rows = [
                [str(i)] + [str(j) for j in range(size) if hidden[j] < hidden[i] and rng.random() < 0.4]
                for i in range(size)
            ]
            legal = (
                order
                for order in itertools.permutations(range(size))
                if all(order.index(int(d)) < order.index(int(row[0])) for row in rows for d in row[1:])
            )
            self.assertEqual(build_order_without_waves(rows), [str(i) for i in next(legal)])

    def test_defaults_match_base(self):
        self.assertEqual(build_order_with_rules(BODY), build_order(BODY))

    def test_first_seen(self):
        rows = [["hair", "head"], ["torso"], ["head"]]
        self.assertEqual(build_order_with_rules(rows, "row"), ["torso", "head", "hair"])
        self.assertEqual(build_order_with_rules(rows, "first_seen"), ["head", "torso", "hair"])

    def test_name_rule_compares_strings(self):
        self.assertEqual(build_order_with_rules([["9"], ["10"], ["1"]], "name"), ["1", "10", "9"])

    def test_undeclared_names(self):
        rows = [["b", "y", "x"], ["a"]]
        self.assertEqual(build_order_with_rules(rows), ERROR)
        self.assertEqual(
            build_order_with_rules(rows, "row", "wave", True), ["a", "y", "x", "b"]
        )
        self.assertEqual(
            build_order_with_rules(rows, "first_seen", "wave", True), ["y", "x", "a", "b"]
        )

    def test_undeclared_names_do_not_excuse_a_cycle(self):
        rows = [["a", "x", "b"], ["b", "a"]]
        self.assertEqual(build_order_with_rules(rows, "row", "wave", True), ERROR)

    def test_unknown_rules(self):
        with self.assertRaises(ValueError):
            build_order_with_rules(BODY, "column")
        with self.assertRaises(ValueError):
            build_order_with_rules(BODY, "row", "later")

    def test_random_against_rescan(self):
        rng = random.Random(5)
        for _ in range(500):
            rows = random_rows(rng)
            for options in itertools.product(
                ("row", "first_seen", "name"), ("wave", "immediate"), (False, True)
            ):
                self.assertEqual(
                    build_order_with_rules(rows, *options), slow_order(rows, *options), (rows, options)
                )


class Courses(unittest.TestCase):
    def test_small(self):
        self.assertEqual(course_order(4, [[1, 0], [2, 0], [3, 1], [3, 2]]), [0, 1, 2, 3])
        self.assertEqual(course_order(4, [[0, 3], [1, 2]]), [2, 1, 3, 0])
        self.assertEqual(course_order(3, []), [0, 1, 2])
        self.assertEqual(course_order(0, []), [])

    def test_ids_compare_as_numbers(self):
        self.assertEqual(course_order(11, [[0, 10]]), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0])

    def test_cycles(self):
        self.assertEqual(course_order(3, [[0, 1], [1, 0]]), [])
        self.assertEqual(course_order(1, [[0, 0]]), [])

    def test_repeated_pair(self):
        self.assertEqual(course_order(2, [[0, 1], [0, 1]]), [1, 0])

    def test_bad_input(self):
        cases = [(-1, []), (True, []), (2, [[0, -1]]), (2, [[2, 0]]), (2, [[0]]), (2, [[0, True]]), (2, [3])]
        for count, pairs in cases:
            with self.subTest(count=count, pairs=pairs):
                with self.assertRaises(ValueError):
                    course_order(count, pairs)

    def test_random_against_permutations(self):
        rng = random.Random(6)
        for _ in range(300):
            count = rng.randint(1, 5)
            pairs = [[rng.randrange(count), rng.randrange(count)] for _ in range(rng.randint(0, 5))]
            legal = (
                list(order)
                for order in itertools.permutations(range(count))
                if all(a != b and order.index(b) < order.index(a) for a, b in pairs)
            )
            self.assertEqual(course_order(count, pairs), next(legal, []), pairs)


if __name__ == "__main__":
    unittest.main()
