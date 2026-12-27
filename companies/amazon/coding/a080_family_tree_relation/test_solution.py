"""Tests for a080. Run with: practicebank test a080 --target solution"""

import random
import unittest

from solution import (
    all_relatives,
    closest_shared_ancestor,
    related_pairs,
    related_pairs_json,
    related_pairs_large_batch,
    same_family_pairs,
)

FAMILY_N = 7
FAMILY = [[0, 2], [1, 2], [1, 3], [2, 4], [3, 5]]
QUERIES = [[0, 1], [2, 3], [4, 5], [0, 3], [1, 4], [6, 6], [6, 4]]
PAIR_FUNCTIONS = (related_pairs, related_pairs_large_batch, same_family_pairs)
RELATED_FUNCTIONS = (related_pairs, related_pairs_large_batch)


def distance_table(n, edges):
    """Brute force: shortest directed distances by Floyd-Warshall."""
    far = float("inf")
    table = [[0 if i == j else far for j in range(n)] for i in range(n)]
    for source, target in edges:
        table[source][target] = min(table[source][target], 1)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                table[i][j] = min(table[i][j], table[i][k] + table[k][j])
    return table


def random_family(rng, max_n=9):
    """Random acyclic records with shuffled labels and some repeats."""
    n = rng.randint(1, max_n)
    labels = list(range(n))
    rng.shuffle(labels)
    density = rng.choice([0.1, 0.25, 0.5])
    records = [
        [labels[i], labels[j]]
        for i in range(n)
        for j in range(i + 1, n)
        if rng.random() < density
    ]
    if records and rng.random() < 0.3:
        records.append(list(rng.choice(records)))
    rng.shuffle(records)
    return n, records


class RelatedPairsTest(unittest.TestCase):
    def test_source_example(self):
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(
                    function(4, [[0, 1], [0, 2], [2, 3]], [[1, 3], [0, 3]]),
                    [True, True],
                )

    def test_family_example(self):
        expected = [False, True, True, False, True, True, False]
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(FAMILY_N, FAMILY, QUERIES), expected)

    def test_shared_descendant_is_not_enough(self):
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(
                    function(4, [[0, 2], [1, 2], [2, 3]], [[0, 1], [1, 0]]),
                    [False, False],
                )

    def test_ancestor_and_descendant_in_both_orders(self):
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(
                    function(3, [[2, 1], [1, 0]], [[0, 2], [2, 0]]), [True, True]
                )

    def test_one_person_and_no_records(self):
        for function in PAIR_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(1, [], [[0, 0]]), [True])
                self.assertEqual(
                    function(2, [], [[0, 1], [1, 1]]), [False, True]
                )

    def test_no_queries(self):
        for function in PAIR_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(3, [[0, 1]], []), [])

    def test_more_than_two_parents_and_repeated_record(self):
        records = [[0, 3], [1, 3], [2, 3], [2, 3], [2, 4]]
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(
                    function(5, records, [[3, 4], [0, 4]]), [True, False]
                )

    def test_tuples_and_input_not_changed(self):
        records = ((0, 1), (0, 2))
        self.assertEqual(related_pairs(3, records, ((1, 2),)), [True])
        family = [list(record) for record in FAMILY]
        queries = [list(query) for query in QUERIES]
        related_pairs(FAMILY_N, family, queries)
        self.assertEqual((family, queries), (FAMILY, QUERIES))

    def test_long_chain(self):
        n = 10000
        chain = [[i, i + 1] for i in range(n - 2)]  # person n - 1 is alone
        queries = [[n - 2, 0], [n - 2, n - 3], [n - 2, n - 1]]
        for function in PAIR_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(n, chain, queries), [True, True, False])

    def test_largest_size(self):
        # Two separate halves. Each person has up to two earlier parents.
        rng = random.Random(7)
        n, half = 10000, 5000
        records = []
        for start in (0, half):
            for i in range(1, half):
                records.append([start + i - 1, start + i])
                records.append([start + rng.randrange(i), start + i])
        queries = [[half - 1, n - 1], [half - 1, half - 2]] * 50
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(
                    function(n, records, queries), [False, True] * 50
                )

    def test_many_separate_people(self):
        # Person i and person i + 100 are parent and child. The 100 pairs are
        # separate families, so only the matching pairs are related.
        records = [[i, i + 100] for i in range(100)]
        queries = [[100, 100 + j] for j in range(100)] + [[199, j] for j in range(100)]
        expected = [j == 0 for j in range(100)] + [j == 99 for j in range(100)]
        for function in PAIR_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(200, records, queries), expected)

    def test_relation_is_not_transitive(self):
        # 3 and 4 share parent 0, and 4 and 5 share parent 1. 3 and 5 share nobody.
        records = [[0, 3], [0, 4], [1, 4], [1, 5]]
        queries = [[3, 4], [4, 5], [3, 5], [5, 3]]
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(6, records, queries), [True, True, False, False])

    def test_shared_ancestor_at_very_different_depths(self):
        # Person 0 is a parent of 1 and 50 steps above person 51.
        records = [[0, 1], [0, 2]] + [[i, i + 1] for i in range(2, 51)]
        for function in RELATED_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(53, records, [[1, 51], [51, 1], [52, 51]]), [True, True, False])

    def test_many_ancestor_lines(self):
        # Each layer has two people, and both are parents of the next layer.
        # The number of lines doubles per layer, so each person is seen once.
        layers = 60
        records = [
            [2 * i + p, 2 * i + 2 + c]
            for i in range(layers - 1)
            for p in range(2)
            for c in range(2)
        ]
        n = 2 * layers + 1
        self.assertEqual(
            related_pairs(n, records, [[n - 2, n - 1], [n - 2, n - 3], [0, 1]]),
            [False, True, False],
        )


class JsonTest(unittest.TestCase):
    def test_source_example(self):
        text = '{"n":4,"relations":[[0,1],[0,2],[2,3]],"queries":[[1,3],[0,3]]}'
        self.assertEqual(related_pairs_json(text), "[true,true]")

    def test_false_empty_and_extra_key(self):
        text = '{"n": 3, "relations": [[0, 2], [1, 2]], "queries": [[0, 1]], "x": 1}'
        self.assertEqual(related_pairs_json(text), "[false]")
        self.assertEqual(
            related_pairs_json('{"n":1,"relations":[],"queries":[]}'), "[]"
        )

    def test_bad_text(self):
        for text in (
            "",
            "{",
            "[]",
            "null",
            '{"n":1,"relations":[]}',
            '{"n":1,"queries":[]}',
            '{"relations":[],"queries":[]}',
            '{"n":1,"relations":{},"queries":[]}',
            '{"n":1,"relations":[],"queries":null}',
            '{"n":"1","relations":[],"queries":[]}',
            '{"n":2,"relations":[],"queries":[[0,-1]]}',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                related_pairs_json(text)

    def test_deeply_nested_text(self):
        # Middle depths parse, but printing the value would overflow the stack.
        for depth in (1000, 60_000, 90_000, 1_000_000):
            nested = "[" * depth + "]" * depth
            for text in (nested, '{"n":2,"relations":[[' + nested + ',1]],"queries":[]}'):
                with self.subTest(depth=depth), self.assertRaises(ValueError):
                    related_pairs_json(text)


class ValidationTest(unittest.TestCase):
    def test_bad_number_of_people(self):
        for function in PAIR_FUNCTIONS:
            for n in (0, -1, True, 2.0, "2", None):
                with self.subTest(function=function.__name__, n=n):
                    with self.assertRaises(ValueError):
                        function(n, [], [])

    def test_bad_pairs(self):
        bad_pairs = (
            [-1, 0], [0, -1], [3, 0], [0, 3], [True, 2], [0, 1.0],
            ["0", 1], [None, 1], [0], [0, 1, 2], [], "01", 5, None,
        )
        for function in PAIR_FUNCTIONS:
            for pair in bad_pairs:
                with self.subTest(function=function.__name__, pair=pair):
                    with self.assertRaises(ValueError):
                        function(3, [pair], [])
                    with self.assertRaises(ValueError):
                        function(3, [], [pair])

    def test_bad_single_person(self):
        for label in (-1, 3, True, "0", None):
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    all_relatives(3, [], label)
                with self.assertRaises(ValueError):
                    closest_shared_ancestor(3, [], label, 0)
                with self.assertRaises(ValueError):
                    closest_shared_ancestor(3, [], 0, label)

    def test_person_who_is_their_own_ancestor(self):
        for records in ([[2, 2]], [[0, 1], [1, 0]], [[3, 0], [0, 1], [1, 2], [2, 0]]):
            for function in PAIR_FUNCTIONS:
                with self.subTest(function=function.__name__, records=records):
                    with self.assertRaises(ValueError):
                        function(4, records, [[3, 3]])
            with self.subTest(records=records):
                with self.assertRaises(ValueError):
                    all_relatives(4, records, 3)
                with self.assertRaises(ValueError):
                    closest_shared_ancestor(4, records, 3, 3)


class SameFamilyTest(unittest.TestCase):
    def test_family_example(self):
        self.assertEqual(
            same_family_pairs(FAMILY_N, FAMILY, QUERIES),
            [True, True, True, True, True, True, False],
        )


class ClosestSharedAncestorTest(unittest.TestCase):
    def test_family_example(self):
        cases = {
            (4, 5): (1, 2, 2),
            (2, 3): (1, 1, 1),
            (1, 4): (1, 0, 2),
            (4, 1): (1, 2, 0),
            (6, 6): (6, 0, 0),
            (0, 1): None,
            (6, 4): None,
        }
        for (a, b), expected in cases.items():
            with self.subTest(a=a, b=b):
                self.assertEqual(
                    closest_shared_ancestor(FAMILY_N, FAMILY, a, b), expected
                )

    def test_full_siblings_take_the_smaller_parent(self):
        for records in (
            [[0, 2], [1, 2], [0, 3], [1, 3]],
            [[1, 3], [1, 2], [0, 3], [0, 2]],
        ):
            self.assertEqual(closest_shared_ancestor(4, records, 2, 3), (0, 1, 1))

    def test_tie_with_different_splits(self):
        # Person 1 is (2, 2) away and person 0 is (1, 3) away. Both sum to 4.
        records = [[0, 2], [0, 4], [4, 5], [5, 3], [1, 6], [6, 2], [1, 7], [7, 3]]
        self.assertEqual(closest_shared_ancestor(8, records, 2, 3), (0, 1, 3))

    def test_shortest_line_counts(self):
        # Person 0 is both a parent and a great-grandparent of person 3.
        records = [[0, 1], [1, 2], [2, 3], [0, 3], [0, 4]]
        self.assertEqual(closest_shared_ancestor(5, records, 3, 4), (0, 1, 1))


class AllRelativesTest(unittest.TestCase):
    def test_family_example(self):
        expected = {
            0: [0, 2, 4],
            3: [1, 2, 3, 4, 5],
            4: [0, 1, 2, 3, 4, 5],
            6: [6],
        }
        for person, relatives in expected.items():
            with self.subTest(person=person):
                self.assertEqual(all_relatives(FAMILY_N, FAMILY, person), relatives)

    def test_long_chain(self):
        n = 10000
        chain = [[i, i + 1] for i in range(n - 1)]
        self.assertEqual(all_relatives(n, chain, n - 1), list(range(n)))


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(80)
        far = float("inf")
        for trial in range(400):
            n, records = random_family(rng)
            down = distance_table(n, records)
            joined = distance_table(n, records + [[c, p] for p, c in records])
            pairs = [[a, b] for a in range(n) for b in range(n)]
            closest = []
            for a, b in pairs:
                options = [
                    (down[x][a] + down[x][b], x)
                    for x in range(n)
                    if down[x][a] + down[x][b] < far
                ]
                if options:
                    x = min(options)[1]
                    closest.append((x, down[x][a], down[x][b]))
                else:
                    closest.append(None)
            related = [answer is not None for answer in closest]
            with self.subTest(trial=trial, n=n, records=records):
                self.assertEqual(related_pairs(n, records, pairs), related)
                self.assertEqual(
                    related_pairs_large_batch(n, records, pairs), related
                )
                self.assertEqual(
                    same_family_pairs(n, records, pairs),
                    [joined[a][b] < far for a, b in pairs],
                )
                self.assertEqual(
                    [closest_shared_ancestor(n, records, a, b) for a, b in pairs],
                    closest,
                )
                for person in range(n):
                    self.assertEqual(
                        all_relatives(n, records, person),
                        [b for b in range(n) if related[person * n + b]],
                    )


if __name__ == "__main__":
    unittest.main()
