"""Tests for b037. They import only from `solution`."""
import copy
import json
import random
import unittest

from solution import (
    build_comment_tree,
    build_partial_forest,
    flatten_comment_tree,
    tree_to_json,
)


def rec(node_id, parent_id, text="t", **extra):
    return {"id": node_id, "parent_id": parent_id, "text": text, **extra}


def shape(roots):
    """Nested (id, [children]) pairs. Recursive, so only for shallow forests."""
    return [(node["id"], shape(node.get("children", []))) for node in roots]


def brute_tree(records, parent_id=None):
    """Scan the whole list again for the replies of each comment. Valid input only."""
    result = []
    for record in records:
        if record["parent_id"] == parent_id and (record["parent_id"] is None) == (parent_id is None):
            node = dict(record)
            replies = brute_tree(records, record["id"])
            if replies:
                node["children"] = replies
            result.append(node)
    return result


def brute_placed(records):
    """Positions of the records whose parent chain ends at a root, first id wins."""
    first = {}
    for position, record in enumerate(records):
        first.setdefault(record["id"], position)
    placed = set()
    for position, record in enumerate(records):
        if first[record["id"]] != position:
            continue
        current = record
        for _ in range(len(records) + 1):  # A longer climb means a cycle.
            if current["parent_id"] is None:
                placed.add(position)
                break
            if current["parent_id"] not in first:
                break
            current = records[first[current["parent_id"]]]
    return placed


def random_records(rng, size):
    """A valid shuffled forest. The ids include zero and negative numbers."""
    ids = rng.sample(range(-size, 2 * size + 1), size)
    records = []
    for index, node_id in enumerate(ids):
        parent = None if index == 0 or rng.random() < 0.25 else rng.choice(ids[:index])
        records.append(rec(node_id, parent, f"c{node_id}", likes=rng.randrange(5)))
    rng.shuffle(records)
    return records


SOURCE_INPUT = [
    rec(1, None, "This is the first root comment."),
    rec(2, None, "This is the second root comment."),
    rec(3, 1, "Reply to the first root comment."),
    rec(4, 2, "Reply to the second root comment."),
    rec(5, 3, "Reply to the first reply on the first root comment."),
]
SOURCE_OUTPUT = [
    {
        "id": 1, "parent_id": None, "text": "This is the first root comment.",
        "children": [
            {
                "id": 3, "parent_id": 1, "text": "Reply to the first root comment.",
                "children": [
                    {"id": 5, "parent_id": 3,
                     "text": "Reply to the first reply on the first root comment."},
                ],
            },
        ],
    },
    {
        "id": 2, "parent_id": None, "text": "This is the second root comment.",
        "children": [
            {"id": 4, "parent_id": 2, "text": "Reply to the second root comment."},
        ],
    },
]


class TestBuild(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(build_comment_tree(SOURCE_INPUT), SOURCE_OUTPUT)

    def test_source_example_with_the_other_text(self):
        records = copy.deepcopy(SOURCE_INPUT)
        records[3]["text"] = "Another reply to the first root comment."
        result = build_comment_tree(records)
        self.assertEqual(shape(result), [(1, [(3, [(5, [])])]), (2, [(4, [])])])
        self.assertEqual(result[1]["children"][0], records[3])

    def test_replies_before_parents(self):
        result = build_comment_tree([rec(5, 3), rec(4, 1), rec(3, 1), rec(1, None)])
        self.assertEqual(shape(result), [(1, [(4, []), (3, [(5, [])])])])

    def test_input_order_is_kept_and_ids_are_not_sorted(self):
        result = build_comment_tree(
            [rec(9, None), rec(8, 9), rec(2, None), rec(3, 9), rec(5, 9), rec(1, 2)])
        self.assertEqual(shape(result), [(9, [(8, []), (3, []), (5, [])]), (2, [(1, [])])])

    def test_zero_and_negative_ids(self):
        result = build_comment_tree([rec(0, None), rec(-1, 0), rec(7, -1)])
        self.assertEqual(shape(result), [(0, [(-1, [(7, [])])])])

    def test_empty_single_and_roots_only(self):
        self.assertEqual(build_comment_tree([]), [])
        self.assertEqual(build_comment_tree([rec(1, None)]), [rec(1, None)])
        self.assertEqual(build_comment_tree([rec(2, None), rec(1, None)]), [rec(2, None), rec(1, None)])

    def test_leaf_has_no_children_key(self):
        root = build_comment_tree([rec(1, None), rec(2, 1)])[0]
        self.assertIn("children", root)
        self.assertNotIn("children", root["children"][0])

    def test_leaf_children_option(self):
        result = build_comment_tree([rec(1, None), rec(2, 1), rec(3, None)], leaf_children=True)
        self.assertEqual(result, [
            rec(1, None, children=[rec(2, 1, children=[])]),
            rec(3, None, children=[]),
        ])

    def test_extra_fields_and_empty_text_are_kept(self):
        records = [rec(1, None, "", author="a", likes=0)]
        self.assertEqual(build_comment_tree(records), records)

    def test_input_is_not_changed(self):
        records = copy.deepcopy(SOURCE_INPUT)
        result = build_comment_tree(records, leaf_children=True)
        self.assertEqual(records, SOURCE_INPUT)
        result[0]["text"] = "edited"
        self.assertEqual(records, SOURCE_INPUT)

    def test_a_generator_works(self):
        self.assertEqual(build_comment_tree(record for record in SOURCE_INPUT), SOURCE_OUTPUT)

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(500):
            records = random_records(rng, rng.randrange(1, 14))
            self.assertEqual(build_comment_tree(records), brute_tree(records))


class TestBadInput(unittest.TestCase):
    def assert_rejected(self, *records):
        with self.assertRaises(ValueError):
            build_comment_tree(list(records))

    def test_repeated_id(self):
        self.assert_rejected(rec(1, None), rec(1, None))
        self.assert_rejected(rec(1, None), rec(2, 1), rec(2, None))

    def test_missing_parent(self):
        self.assert_rejected(rec(1, None), rec(2, 99))
        self.assert_rejected(rec(1, None), rec(2, 0))
        self.assert_rejected(rec(1, None), rec(2, -1))

    def test_self_link_and_cycles(self):
        self.assert_rejected(rec(1, 1))
        self.assert_rejected(rec(1, None), rec(2, 2))
        self.assert_rejected(rec(1, 2), rec(2, 1))
        self.assert_rejected(rec(1, None), rec(2, 4), rec(3, 2), rec(4, 3), rec(5, 4))

    def test_malformed_records(self):
        self.assert_rejected([1, None, "t"])
        self.assert_rejected({"parent_id": None, "text": "t"})
        self.assert_rejected({"id": 1, "text": "t"})
        self.assert_rejected({"id": 1, "parent_id": None})
        self.assert_rejected(rec("1", None))
        self.assert_rejected(rec(None, None))
        self.assert_rejected(rec(True, None))
        self.assert_rejected(rec(1.0, None))
        self.assert_rejected(rec(1, None), rec(2, True))
        self.assert_rejected(rec(1, None), rec(2, "1"))
        self.assert_rejected(rec(1, None), rec(2, ""))
        self.assert_rejected(rec(1, None, None))

    def test_a_flat_record_with_children_is_rejected_and_not_changed(self):
        records = [rec(1, None, children=[]), rec(2, 1)]
        for build in (build_comment_tree, build_partial_forest):
            with self.assertRaises(ValueError):
                build(records)
        self.assertEqual(records[0]["children"], [])


class TestPartialForest(unittest.TestCase):
    def test_table_example(self):
        records = [rec(1, None), rec(2, 9), rec(3, 2), rec(1, None, "again"),
                   rec(4, 5), rec(5, 4), rec(6, 5), rec(7, 1)]
        before = copy.deepcopy(records)
        roots, unplaced = build_partial_forest(records)
        self.assertEqual(roots, [rec(1, None, children=[rec(7, 1)])])
        self.assertEqual(unplaced, records[1:7])
        self.assertEqual(records, before)

    def test_valid_and_empty_input(self):
        self.assertEqual(build_partial_forest(SOURCE_INPUT), (SOURCE_OUTPUT, []))
        self.assertEqual(build_partial_forest([]), ([], []))

    def test_first_record_with_an_id_wins(self):
        roots, unplaced = build_partial_forest([rec(1, 8), rec(1, None), rec(2, 1), rec(3, 3)])
        self.assertEqual(roots, [])
        self.assertEqual([record["id"] for record in unplaced], [1, 1, 2, 3])

    def test_malformed_record_still_raises(self):
        with self.assertRaises(ValueError):
            build_partial_forest([rec(1, None), rec("2", 1)])

    def test_random_against_brute_force(self):
        rng = random.Random(370)
        strict_ok = strict_bad = 0
        for _ in range(1500):
            records = random_records(rng, rng.randrange(1, 9))
            ids = [record["id"] for record in records]
            # Damage up to three records. The new parent can be anything, even the record itself.
            for _ in range(rng.randrange(4)):
                record = rng.choice(records)
                record[rng.choice(["id", "parent_id"])] = rng.choice([*ids, 99])
            placed = brute_placed(records)
            roots, unplaced = build_partial_forest(records)
            good = [r for i, r in enumerate(records) if i in placed]
            self.assertEqual(roots, brute_tree(good))
            self.assertEqual(unplaced, [r for i, r in enumerate(records) if i not in placed])
            # The strict builder accepts exactly the inputs with nothing left over.
            if unplaced:
                strict_bad += 1
                with self.assertRaises(ValueError):
                    build_comment_tree(records)
            else:
                strict_ok += 1
                self.assertEqual(build_comment_tree(records), roots)
        self.assertGreater(strict_ok, 50)
        self.assertGreater(strict_bad, 50)


class TestAdversarial(unittest.TestCase):
    def test_two_cycles_with_tails_next_to_a_valid_tree(self):
        # No link is missing here, so only the walk from the roots can find the damage.
        records = [rec(0, None), rec(3, 2), rec(2, 3), rec(-5, 0), rec(9, 2),
                   rec(7, 7), rec(8, 7), rec(6, -5)]
        with self.assertRaises(ValueError):
            build_comment_tree(records)
        roots, unplaced = build_partial_forest(records)
        self.assertEqual(shape(roots), [(0, [(-5, [(6, [])])])])
        self.assertEqual([record["id"] for record in unplaced], [3, 2, 9, 7, 8])
        self.assertTrue(all("children" not in record for record in unplaced))

    def test_first_copy_is_an_orphan_and_the_repeat_is_valid(self):
        # The reply points at an id that exists, but the kept record is not placed.
        records = [rec(0, None), rec(4, 99), rec(4, 0), rec(5, 4)]
        roots, unplaced = build_partial_forest(records)
        self.assertEqual(roots, [rec(0, None)])
        self.assertEqual(unplaced, records[1:])

    def test_nested_extra_field_with_the_name_children(self):
        # Only the top-level key is reserved. The nested one is ordinary data.
        meta = {"children": [1, 2], "note": '"children": ['}
        records = [rec(2, 1, meta=meta), rec(1, None, "", meta=meta)]
        roots = build_comment_tree(records)
        self.assertEqual(shape(roots), [(1, [(2, [])])])
        self.assertEqual(roots[0]["meta"], meta)
        self.assertEqual(tree_to_json(roots), json.dumps(roots))
        self.assertEqual([row for _, row in flatten_comment_tree(roots)], [records[1], records[0]])

    def test_ids_beyond_64_bits(self):
        big = 2**70
        roots = build_comment_tree([rec(-big, big), rec(big, None), rec(big + 1, -big)])
        self.assertEqual(shape(roots), [(big, [(-big, [(big + 1, [])])])])


class TestFlattenAndJson(unittest.TestCase):
    def test_flatten_source_example(self):
        rows = flatten_comment_tree(SOURCE_OUTPUT)
        self.assertEqual([(depth, row["id"]) for depth, row in rows],
                         [(0, 1), (1, 3), (2, 5), (0, 2), (1, 4)])
        self.assertTrue(all("children" not in row for _, row in rows))
        self.assertEqual(flatten_comment_tree([]), [])

    def test_flatten_keeps_sibling_order_and_input(self):
        roots = build_comment_tree([rec(1, None), rec(5, 1), rec(2, 1), rec(4, 5)])
        before = copy.deepcopy(roots)
        rows = flatten_comment_tree(roots)
        self.assertEqual([(d, r["id"]) for d, r in rows], [(0, 1), (1, 5), (2, 4), (1, 2)])
        self.assertEqual(roots, before)

    def test_json_edge_cases(self):
        self.assertEqual(tree_to_json([]), "[]")
        records = [rec(1, None, 'a "quote", ] } \n and \u00e9'), rec(2, 1), rec(3, 1)]
        for leaf_children in (False, True):
            roots = build_comment_tree(records, leaf_children=leaf_children)
            self.assertEqual(tree_to_json(roots), json.dumps(roots))

    def test_random_round_trips(self):
        rng = random.Random(3700)
        for _ in range(200):
            roots = build_comment_tree(random_records(rng, rng.randrange(1, 14)))
            self.assertEqual(build_comment_tree([row for _, row in flatten_comment_tree(roots)]), roots)
            self.assertEqual(tree_to_json(roots), json.dumps(roots))


class TestScale(unittest.TestCase):
    def test_deep_chain_with_replies_first(self):
        n = 100_000
        records = [rec(i, i - 1 if i else None) for i in range(n)]
        records.reverse()
        roots = build_comment_tree(records)
        rows = flatten_comment_tree(roots)
        self.assertEqual([(depth, row["id"]) for depth, row in rows], [(i, i) for i in range(n)])
        text = tree_to_json(roots)
        self.assertEqual(text.count('"children"'), n - 1)
        self.assertTrue(text.endswith("}" + "]}" * (n - 1) + "]"))
        self.assertEqual(build_partial_forest(records).unplaced, [])

    def test_many_replies_under_one_comment(self):
        n = 50_000
        roots = build_comment_tree([rec(0, None)] + [rec(i, 0) for i in range(n, 0, -1)])
        self.assertEqual([c["id"] for c in roots[0]["children"]], list(range(n, 0, -1)))


if __name__ == "__main__":
    unittest.main()
