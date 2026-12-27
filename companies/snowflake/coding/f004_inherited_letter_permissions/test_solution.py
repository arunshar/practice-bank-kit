"""Tests for f004. They import only from the module `solution`."""

import copy
import random
import unittest

from solution import (
    effective_letters,
    effective_letters_final_state,
    effective_letters_local_disallow,
    inherited_privileges,
)

RULES = (
    effective_letters,
    effective_letters_local_disallow,
    effective_letters_final_state,
)

DIAMOND = [[0, 1], [0, 2], [1, 3], [2, 3]]


def ancestors_or_self(node, edges):
    """Walk the edges backwards, scanning the whole edge list at every step."""
    seen, stack = {node}, [node]
    while stack:
        current = stack.pop()
        for parent, child in edges:
            if child == current and parent not in seen:
                seen.add(parent)
                stack.append(parent)
    return seen


def brute_inherited(allow, disallow, edges):
    result = []
    for node in range(len(allow)):
        family = ancestors_or_self(node, edges)
        yes = {x for f in family for x in allow[f]}
        no = {x for f in family for x in disallow[f]}
        result.append(sorted(yes - no))
    return result


def brute_local(allow, disallow, edges):
    result = []
    for node in range(len(allow)):
        family = ancestors_or_self(node, edges)
        yes = {x for f in family for x in allow[f]}
        result.append(sorted(yes - set(disallow[node])))
    return result


def brute_final(allow, disallow, edges):
    """A letter survives if some path from a node that allows it has no denier.

    Dropping every node that denies the letter leaves exactly those paths.
    """
    alphabet = {x for letters in allow for x in letters}
    result = []
    for node in range(len(allow)):
        kept = []
        for letter in alphabet:
            if letter in disallow[node]:
                continue
            clean = [
                (p, c)
                for p, c in edges
                if letter not in disallow[p] and letter not in disallow[c]
            ]
            if any(letter in allow[f] for f in ancestors_or_self(node, clean)):
                kept.append(letter)
        result.append(sorted(kept))
    return result


def random_case(rng):
    n = rng.randint(0, 8)
    # Shuffled labels make sure that label order is not a valid processing order.
    rank = list(range(n))
    rng.shuffle(rank)
    density = rng.choice([0.1, 0.3, 0.6])
    edges = [
        [rank[i], rank[j]]
        for i in range(n)
        for j in range(i + 1, n)
        if rng.random() < density
    ]
    if edges and rng.random() < 0.3:
        edges.append(list(rng.choice(edges)))
    rng.shuffle(edges)
    alphabet = "abZ\u00e97"

    def letters(chance):
        return [x for x in alphabet if rng.random() < chance]

    allow = [letters(0.3) for _ in range(n)]
    disallow = [letters(0.15) for _ in range(n)]
    return allow, disallow, edges


class SourceExample(unittest.TestCase):
    def test_allow_only_chain(self):
        self.assertEqual(
            inherited_privileges([["A"], ["B"], ["C"]], [[0, 1], [1, 2]]),
            [["A"], ["A", "B"], ["A", "B", "C"]],
        )


class OwnExamples(unittest.TestCase):
    def test_diamond_where_one_branch_disallows(self):
        allow = [["x", "y"], [], ["x"], ["z"]]
        disallow = [[], ["x"], [], []]
        self.assertEqual(
            effective_letters(allow, disallow, DIAMOND),
            [["x", "y"], ["y"], ["x", "y"], ["y", "z"]],
        )
        both = [["x", "y"], ["y"], ["x", "y"], ["x", "y", "z"]]
        self.assertEqual(
            effective_letters_local_disallow(allow, disallow, DIAMOND), both
        )
        self.assertEqual(effective_letters_final_state(allow, disallow, DIAMOND), both)

    def test_chain_that_separates_the_three_rules(self):
        allow = [["x", "y"], [], [], ["x"]]
        disallow = [[], ["x"], [], []]
        edges = [[0, 1], [1, 2], [2, 3]]
        self.assertEqual(
            effective_letters(allow, disallow, edges),
            [["x", "y"], ["y"], ["y"], ["y"]],
        )
        self.assertEqual(
            effective_letters_local_disallow(allow, disallow, edges),
            [["x", "y"], ["y"], ["x", "y"], ["x", "y"]],
        )
        self.assertEqual(
            effective_letters_final_state(allow, disallow, edges),
            [["x", "y"], ["y"], ["y"], ["x", "y"]],
        )


class EdgeCases(unittest.TestCase):
    def test_empty_graph(self):
        for rule in RULES:
            self.assertEqual(rule([], [], []), [])
        self.assertEqual(inherited_privileges([], []), [])

    def test_isolated_nodes_do_not_affect_each_other(self):
        for rule in RULES:
            self.assertEqual(
                rule([["a"], ["a", "b"], []], [["b"], [], ["a"]], []),
                [["a"], ["a", "b"], []],
            )

    def test_same_node_allows_and_disallows(self):
        for rule in RULES:
            self.assertEqual(rule([["a", "b"]], [["a"]], []), [["b"]])

    def test_disallow_above_the_only_allow(self):
        args = ([[], ["a"]], [["a"], []], [[0, 1]])
        self.assertEqual(effective_letters(*args), [[], []])
        self.assertEqual(effective_letters_local_disallow(*args), [[], ["a"]])
        self.assertEqual(effective_letters_final_state(*args), [[], ["a"]])

    def test_disallow_does_not_flow_upwards(self):
        for rule in RULES:
            self.assertEqual(
                rule([["a"], []], [[], ["a"]], [[0, 1]]), [["a"], []]
            )

    def test_disallowed_letter_that_nobody_allows(self):
        for rule in RULES:
            self.assertEqual(rule([["a"]], [["q"]], []), [["a"]])

    def test_labels_need_not_follow_the_edge_direction(self):
        self.assertEqual(
            effective_letters([["c"], ["b"], ["a"]], [[], ["a"], []], [[2, 1], [1, 0]]),
            [["b", "c"], ["b"], ["a"]],
        )

    def test_parent_waits_for_all_of_its_own_parents(self):
        # Node 1 is reached both directly and through node 2.
        edges = [[0, 1], [0, 2], [2, 1], [1, 3]]
        self.assertEqual(
            effective_letters([["a"], [], ["b"], []], [[], [], ["a"], []], edges),
            [["a"], ["b"], ["b"], ["b"]],
        )

    def test_repeated_edges_and_letters(self):
        for rule in RULES:
            self.assertEqual(
                rule([["b", "a", "b"], []], [[], []], [[0, 1], [0, 1]]),
                [["a", "b"], ["a", "b"]],
            )

    def test_letters_outside_lowercase_ascii(self):
        self.assertEqual(
            effective_letters([["b", "B", "\u00e9", "7"]], [["b"]], []),
            [["7", "B", "\u00e9"]],
        )

    def test_letters_that_look_alike_stay_apart(self):
        # Latin a and Cyrillic a, then an ASCII 3 and an Arabic-Indic 3.
        self.assertEqual(
            effective_letters([["a", "3"], ["\u0430", "\u0663"]], [["a"], ["3"]], [[0, 1]]),
            [["3"], ["\u0430", "\u0663"]],
        )

    def test_denial_reaches_a_node_only_through_the_long_way(self):
        # Node 3 sees node 0 directly, and node 1 only through node 2.
        allow, disallow = [["q"], [], [], ["q"]], [[], ["q"], [], []]
        edges = [[0, 3], [2, 3], [1, 2]]
        self.assertEqual(effective_letters(allow, disallow, edges), [["q"], [], [], []])
        self.assertEqual(
            effective_letters_final_state(allow, disallow, edges), [["q"], [], [], ["q"]])

    def test_longer_privilege_names(self):
        self.assertEqual(
            inherited_privileges([["SELECT"], ["INSERT"]], [[0, 1]]),
            [["SELECT"], ["INSERT", "SELECT"]],
        )

    def test_more_than_64_letters(self):
        names = [chr(0x4E00 + i) for i in range(200)]
        self.assertEqual(
            effective_letters([names, []], [[], names[::2]], [[0, 1]]),
            [names, names[1::2]],
        )

    def test_sets_and_tuples_are_accepted_and_not_changed(self):
        allow, disallow, edges = [{"a", "b"}, set()], [set(), {"a"}], [(0, 1)]
        before = copy.deepcopy((allow, disallow, edges))
        for rule in RULES:
            self.assertEqual(rule(allow, disallow, edges), [["a", "b"], ["b"]])
        self.assertEqual((allow, disallow, edges), before)


class BadInput(unittest.TestCase):
    def check(self, allow, disallow, edges):
        for rule in RULES:
            with self.subTest(rule=rule.__name__), self.assertRaises(ValueError):
                rule(allow, disallow, edges)

    def test_cycles(self):
        self.check([[], []], [[], []], [[0, 1], [1, 0]])
        self.check([[]], [[]], [[0, 0]])
        # The cycle sits below a normal root.
        self.check([[]] * 3, [[]] * 3, [[0, 1], [1, 2], [2, 1]])

    def test_bad_labels(self):
        for label in (-1, 2, True, 1.0, "1", None):
            self.check([[], []], [[], []], [[0, label]])
            self.check([[], []], [[], []], [[label, 0]])

    def test_bad_edge_length(self):
        self.check([[], []], [[], []], [[0]])
        self.check([[], []], [[], []], [[0, 1, 1]])

    def test_different_lengths(self):
        self.check([[], []], [[]], [])
        self.check([[]], [[], []], [])

    def test_bad_letters(self):
        self.check([[""]], [[]], [])
        self.check([[]], [[3]], [])
        self.check(["ab"], [[]], [])
        self.check([[]], ["ab"], [])

    def test_edges_and_letter_sets_of_the_wrong_type(self):
        for edge in (5, None, "01", {}):
            self.check([[], []], [[], []], [edge])
        for letters in (None, 3, b"ab", iter(["a"])):
            self.check([letters], [[]], [])
            self.check([[]], [letters], [])

    def test_allow_only_form_rejects_bad_input_too(self):
        for privileges, grants in (
            ([["A"], ["B"]], [[0, 1], [1, 0]]),
            ([["A"], ["B"]], [[-1, 0]]),
            (["AB"], []),
        ):
            with self.assertRaises(ValueError):
                inherited_privileges(privileges, grants)


class Larger(unittest.TestCase):
    def test_deep_chain(self):
        n = 20_000
        allow = [["a"]] + [[] for _ in range(n - 1)]
        disallow = [[] for _ in range(n)]
        disallow[n // 2] = ["a"]
        edges = [[i, i + 1] for i in range(n - 1)]
        half = n // 2
        main = [["a"]] * half + [[]] * half
        self.assertEqual(effective_letters(allow, disallow, edges), main)
        self.assertEqual(effective_letters_final_state(allow, disallow, edges), main)
        self.assertEqual(
            effective_letters_local_disallow(allow, disallow, edges),
            [["a"]] * half + [[]] + [["a"]] * (half - 1),
        )

    def test_many_paths(self):
        # 40 stacked diamonds give 2**40 paths, so walking every path cannot finish.
        edges = []
        for top in range(0, 120, 3):
            edges += [[top, top + 1], [top, top + 2]]
            edges += [[top + 1, top + 3], [top + 2, top + 3]]
        allow = [["a", "b"]] + [[] for _ in range(120)]
        disallow = [[] for _ in range(121)]
        disallow[1] = ["b"]
        self.assertEqual(effective_letters(allow, disallow, edges)[120], ["a"])
        self.assertEqual(
            effective_letters_final_state(allow, disallow, edges)[120], ["a", "b"]
        )


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(1500):
            allow, disallow, edges = random_case(rng)
            with self.subTest(allow=allow, disallow=disallow, edges=edges):
                main = effective_letters(allow, disallow, edges)
                local = effective_letters_local_disallow(allow, disallow, edges)
                final = effective_letters_final_state(allow, disallow, edges)
                self.assertEqual(main, brute_inherited(allow, disallow, edges))
                self.assertEqual(local, brute_local(allow, disallow, edges))
                self.assertEqual(final, brute_final(allow, disallow, edges))
                self.assertEqual(
                    inherited_privileges(allow, edges),
                    brute_inherited(allow, [[] for _ in allow], edges),
                )
                for m, f, l in zip(main, final, local):
                    self.assertLessEqual(set(m), set(f))
                    self.assertLessEqual(set(f), set(l))


if __name__ == "__main__":
    unittest.main()
