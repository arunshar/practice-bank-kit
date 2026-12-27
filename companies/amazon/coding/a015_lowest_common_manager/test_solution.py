"""Tests for a015. They import only from the module `solution`."""

import itertools
import random
import unittest

from solution import (
    BinaryNode,
    lowest_common_ancestor,
    lowest_common_manager,
    lowest_common_manager_in_reports,
    lowest_common_manager_of_group,
    lowest_common_manager_of_group_in_reports,
)

MANAGER_OF = {
    "Ana": None, "Ben": "Ana", "Cy": "Ana", "Dev": "Ben",
    "Eve": "Ben", "Fay": "Cy", "Gus": "Dev", "Hal": "Dev",
}
REPORTS = {
    "Ana": ["Ben", "Cy"], "Ben": ["Dev", "Eve"], "Cy": ["Fay"],
    "Dev": ["Gus", "Hal"], "Eve": [],
}
PAIRS = [
    ("Gus", "Hal", "Dev"), ("Gus", "Eve", "Ben"), ("Gus", "Fay", "Ana"),
    ("Ben", "Gus", "Ben"), ("Ana", "Fay", "Ana"), ("Eve", "Eve", "Eve"),
]
GROUPS = [
    (["Gus", "Hal", "Eve"], "Ben"),
    (["Gus", "Hal", "Dev"], "Dev"),
    (["Gus", "Hal", "Gus", "Hal", "Gus"], "Dev"),  # Repeated names.
    (["Gus", "Gus"], "Gus"),
    (["Hal"], "Hal"),
    (["Gus", "Ana", "Eve"], "Ana"),  # The top person is in the list.
    (["Ana"], "Ana"),
    (["Gus", "Hal", "Eve", "Fay"], "Ana"),
    (list(MANAGER_OF), "Ana"),
]


def to_reports(manager_of):
    reports = {}
    for person, manager in manager_of.items():
        if manager is not None:
            reports.setdefault(manager, []).append(person)
        else:
            reports.setdefault(person, [])
    return reports


def brute_force(manager_of, employees):
    """Check every person's whole organization and keep the smallest that fits."""
    def is_under(person, boss):
        while person is not None:
            if person == boss:
                return True
            person = manager_of[person]
        return False

    fits = []
    for boss in manager_of:
        if all(is_under(person, boss) for person in employees):
            size = sum(is_under(person, boss) for person in manager_of)
            fits.append((size, boss))
    return min(fits)[1]


def random_hierarchy(rng, size):
    """Build a random tree over shuffled labels, in shuffled key order."""
    labels = list(range(size))
    rng.shuffle(labels)
    reach = rng.choice([1, 2, size])  # A small reach gives a deep tree.
    links = [(labels[0], None)]
    for i in range(1, size):
        links.append((labels[i], labels[rng.randrange(max(0, i - reach), i)]))
    rng.shuffle(links)
    return dict(links)


class PairTests(unittest.TestCase):
    def test_examples_in_both_orders(self):
        for first, second, expected in PAIRS:
            for a, b in ((first, second), (second, first)):
                with self.subTest(a=a, b=b):
                    self.assertEqual(lowest_common_manager(MANAGER_OF, a, b), expected)
                    self.assertEqual(
                        lowest_common_manager_in_reports(REPORTS, a, b), expected)

    def test_one_person_company(self):
        self.assertEqual(lowest_common_manager({"Ana": None}, "Ana", "Ana"), "Ana")
        self.assertEqual(
            lowest_common_manager_in_reports({"Ana": []}, "Ana", "Ana"), "Ana")

    def test_falsy_names_are_valid(self):
        self.assertEqual(lowest_common_manager({0: None, "": 0, 2: 0}, "", 2), 0)
        self.assertEqual(lowest_common_manager({"": None, 0: "", 2: 0}, 0, 2), 0)
        self.assertEqual(lowest_common_manager_in_reports({0: ["", 2]}, "", 2), 0)

    def test_unknown_names(self):
        for a, b in (("Zed", "Ana"), ("Ana", "Zed"), ("Zed", "Zed"),
                     (None, "Ana"), ("Ana", None)):
            with self.subTest(a=a, b=b):
                with self.assertRaises(ValueError):
                    lowest_common_manager(MANAGER_OF, a, b)
                with self.assertRaises(ValueError):
                    lowest_common_manager_in_reports(REPORTS, a, b)

    def test_bad_manager_maps(self):
        bad = [
            {"a": "b", "b": "a"},              # Both are on one cycle.
            {"a": None, "b": "c", "c": "b"},   # One name leads into a cycle.
            {"a": None, "b": None},            # There are two top people.
            {"a": "ghost", "b": None},         # A manager is not a key.
        ]
        for manager_of in bad:
            for a, b in (("a", "b"), ("b", "a")):
                with self.subTest(manager_of=manager_of, a=a):
                    with self.assertRaises(ValueError):
                        lowest_common_manager(manager_of, a, b)
                    with self.assertRaises(ValueError):
                        lowest_common_manager_of_group(manager_of, [a, b])


class GroupTests(unittest.TestCase):
    def test_examples(self):
        for employees, expected in GROUPS:
            with self.subTest(employees=employees):
                self.assertEqual(
                    lowest_common_manager_of_group(MANAGER_OF, employees), expected)
                self.assertEqual(
                    lowest_common_manager_of_group_in_reports(REPORTS, employees),
                    expected)

    def test_accepts_any_iterable(self):
        self.assertEqual(
            lowest_common_manager_of_group(MANAGER_OF, iter(["Gus", "Eve"])), "Ben")
        self.assertEqual(
            lowest_common_manager_of_group_in_reports(REPORTS, iter(["Gus", "Eve"])),
            "Ben")

    def test_teams_may_be_one_shot_iterables(self):
        reports = {"a": iter(["b", "c"]), "b": iter(["d", "e"])}
        self.assertEqual(
            lowest_common_manager_of_group_in_reports(reports, ["d", "e"]), "b")

    def test_negative_zero_and_non_ascii_names(self):
        # A composed and a decomposed letter are two different names.
        manager_of = {0: None, -1: 0, "\u00e9": -1, "e\u0301": -1, "\u0661": 0}
        cases = [(["\u00e9", "e\u0301"], -1), ([-1, "\u00e9"], -1),
                 (["e\u0301", "\u0661"], 0), ([0, -1], 0)]
        for employees, expected in cases:
            self.assertEqual(
                lowest_common_manager_of_group(manager_of, employees), expected)
            self.assertEqual(
                lowest_common_manager_of_group_in_reports(
                    to_reports(manager_of), employees), expected)

    def test_bad_queries(self):
        for employees in ([], ["Zed"], ["Gus", "Zed"], [None], "Gus"):
            with self.subTest(employees=employees):
                with self.assertRaises(ValueError):
                    lowest_common_manager_of_group(MANAGER_OF, employees)
                with self.assertRaises(ValueError):
                    lowest_common_manager_of_group_in_reports(REPORTS, employees)

    def test_bare_string_is_not_split_into_letters(self):
        with self.assertRaises(ValueError):
            lowest_common_manager_of_group({"a": None, "b": "a"}, "ab")
        with self.assertRaises(ValueError):
            lowest_common_manager_of_group_in_reports({"a": ["b"]}, "ab")
        with self.assertRaises(ValueError):
            lowest_common_manager_of_group_in_reports({"a": "bc"}, ["b"])

    def test_bad_reports(self):
        bad = [
            {},
            {"a": ["b"], "c": ["d"]},            # There are two top people.
            {"a": ["c"], "b": ["c"]},            # c has two managers.
            {"a": ["b", "b"]},                   # b is listed twice.
            {"a": ["a"]},                        # a manages themselves.
            {"a": ["b"], "b": ["a"]},            # Nobody is at the top.
            {"a": [], "b": ["c"], "c": ["b"]},   # A cycle sits beside the tree.
            # The repeats of b hide the missing x and y from a simple head count.
            {"a": ["b", "b", "b"], "x": ["y"], "y": ["x"]},
            {"a": [None]},
            {None: ["a"]},
        ]
        for reports in bad:
            with self.subTest(reports=reports):
                with self.assertRaises(ValueError):
                    lowest_common_manager_of_group_in_reports(reports, ["a"])

    def test_inputs_are_not_changed(self):
        manager_of = dict(MANAGER_OF)
        reports = {boss: list(team) for boss, team in REPORTS.items()}
        employees = ["Gus", "Eve", "Gus"]
        lowest_common_manager_of_group(manager_of, employees)
        lowest_common_manager_of_group_in_reports(reports, employees)
        self.assertEqual(manager_of, MANAGER_OF)
        self.assertEqual(reports, REPORTS)
        self.assertEqual(employees, ["Gus", "Eve", "Gus"])


class LargeTests(unittest.TestCase):
    def test_long_chain(self):
        size = 100_000
        manager_of = {i: i - 1 if i else None for i in range(size)}
        reports = {i: [i + 1] for i in range(size - 1)}
        everyone_low = range(size // 2, size)
        self.assertEqual(lowest_common_manager(manager_of, size - 1, 7), 7)
        self.assertEqual(lowest_common_manager_in_reports(reports, 7, size - 1), 7)
        self.assertEqual(
            lowest_common_manager_of_group(manager_of, everyone_low), size // 2)
        self.assertEqual(
            lowest_common_manager_of_group_in_reports(reports, everyone_low),
            size // 2)

    def test_many_targets_share_one_long_climb(self):
        # Person 0 has a chain below them, and 20,000 people hang off its end.
        chain = {i: i - 1 if i else None for i in range(20_000)}
        fan = {i: 19_999 for i in range(20_000, 40_000)}
        manager_of = {**chain, **fan, "other": 0}
        employees = [*fan, "other"]
        self.assertEqual(lowest_common_manager_of_group(manager_of, employees), 0)
        self.assertEqual(lowest_common_manager_of_group(manager_of, fan), 19_999)


class ExhaustiveTests(unittest.TestCase):
    def test_every_group_in_every_small_hierarchy(self):
        # Person i > 0 reports to any earlier person, which covers every tree shape.
        for size in range(1, 6):
            for bosses in itertools.product(*(range(i) for i in range(1, size))):
                manager_of = {0: None, **{i + 1: boss for i, boss in enumerate(bosses)}}
                reports = to_reports(manager_of)
                for k in range(1, size + 1):
                    for group in itertools.combinations(range(size), k):
                        expected = brute_force(manager_of, group)
                        self.assertEqual(
                            lowest_common_manager_of_group(manager_of, group), expected)
                        self.assertEqual(
                            lowest_common_manager_of_group_in_reports(reports, group),
                            expected)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(1500):
            manager_of = random_hierarchy(rng, rng.randint(1, 12))
            reports = to_reports(manager_of)
            people = list(manager_of)
            a, b = rng.choice(people), rng.choice(people)
            expected = brute_force(manager_of, [a, b])
            self.assertEqual(lowest_common_manager(manager_of, a, b), expected)
            self.assertEqual(
                lowest_common_manager_in_reports(reports, a, b), expected)

            group = rng.choices(people, k=rng.randint(1, 6))
            expected = brute_force(manager_of, group)
            self.assertEqual(
                lowest_common_manager_of_group(manager_of, group), expected)
            self.assertEqual(
                lowest_common_manager_of_group_in_reports(reports, group), expected)


class BinaryTreeTests(unittest.TestCase):
    def test_small_tree(self):
        low_left, low_right = BinaryNode(1), BinaryNode(1)  # The values repeat.
        left = BinaryNode(1, low_left, low_right)
        right = BinaryNode(3)
        root = BinaryNode(0, left, right)
        cases = [
            (low_left, low_right, left), (low_left, right, root),
            (left, low_right, left), (root, low_left, root), (right, right, right),
        ]
        for first, second, expected in cases:
            self.assertIs(lowest_common_ancestor(root, first, second), expected)
            self.assertIs(lowest_common_ancestor(root, second, first), expected)

    def test_missing_nodes(self):
        root = BinaryNode(0, BinaryNode(1))
        for first, second in ((root, BinaryNode(1)), (BinaryNode(1), root),
                              (root, None), (None, root)):
            with self.assertRaises(ValueError):
                lowest_common_ancestor(root, first, second)
        with self.assertRaises(ValueError):
            lowest_common_ancestor(None, root, root)

    def test_deep_tree(self):
        nodes = [BinaryNode(0)]
        for i in range(1, 50_000):
            nodes.append(BinaryNode(i))
            setattr(nodes[-2], "left" if i % 2 else "right", nodes[-1])
        self.assertIs(
            lowest_common_ancestor(nodes[0], nodes[-1], nodes[123]), nodes[123])

    def test_random_trees(self):
        rng = random.Random(236)
        for _ in range(500):
            nodes = [BinaryNode(rng.randint(0, 3))]
            manager_of = {0: None}
            free = [(0, "left"), (0, "right")]
            for i in range(1, rng.randint(1, 12)):
                above, side = free.pop(rng.randrange(len(free)))
                nodes.append(BinaryNode(rng.randint(0, 3)))
                setattr(nodes[above], side, nodes[i])
                manager_of[i] = above
                free += [(i, "left"), (i, "right")]
            a, b = rng.randrange(len(nodes)), rng.randrange(len(nodes))
            self.assertIs(
                lowest_common_ancestor(nodes[0], nodes[a], nodes[b]),
                nodes[brute_force(manager_of, [a, b])])


if __name__ == "__main__":
    unittest.main()
