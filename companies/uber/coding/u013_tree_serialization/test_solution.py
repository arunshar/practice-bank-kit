"""Tests for u013. They import only from the module `solution`."""

import json
import random
import re
import unittest
from itertools import product

from solution import (
    TreeNode,
    deserialize,
    deserialize_brackets,
    deserialize_nary,
    deserialize_rows,
    deserialize_text,
    handle_request,
    serialize,
    serialize_brackets,
    serialize_nary,
    serialize_rows,
    serialize_text,
)

# A tree is written here as None or as (value, left, right).


def leaf(value):
    return (value, None, None)


def build(shape):
    """Turn nested tuples into nodes. Only for shallow trees."""
    if shape is None:
        return None
    value, left, right = shape
    return TreeNode(value, build(left), build(right))


def same(first, second):
    """Compare structure, values and value types without recursion."""
    stack = [(first, second)]
    while stack:
        a, b = stack.pop()
        if a is None or b is None:
            if a is not b:
                return False
            continue
        if type(a.value) is not type(b.value) or a.value != b.value:
            return False
        stack.append((a.left, b.left))
        stack.append((a.right, b.right))
    return True


def nodes_of(root):
    found, stack = [], [root]
    while stack:
        node = stack.pop()
        if node is not None:
            found.append(node)
            stack += [node.left, node.right]
    return found


def chain(values, side):
    """Build a one-sided tree with the first value at the root."""
    root = None
    for value in reversed(values):
        root = TreeNode(value, root, None) if side == "left" else TreeNode(value, None, root)
    return root


def random_shape(rng, size, pick):
    if size == 0:
        return None
    left = rng.randrange(size)
    return (pick(), random_shape(rng, left, pick), random_shape(rng, size - 1 - left, pick))


def all_shapes(size):
    """Every binary tree shape with the given number of nodes, all values 0."""
    if size == 0:
        return [None]
    return [
        (0, left, right)
        for k in range(size)
        for left in all_shapes(k)
        for right in all_shapes(size - 1 - k)
    ]


def rows_by_heap_index(shape):
    """Brute force for the row format: number every position as in a full tree."""
    if shape is None:
        return "[]"
    at = {}

    def place(node, index):
        if node is not None:
            at[index] = node[0]
            place(node[1], 2 * index)
            place(node[2], 2 * index + 1)

    place(shape, 1)
    last = max(at)
    # A position is listed when it is the root or when its parent exists.
    listed = [i for i in range(1, last + 1) if i == 1 or i // 2 in at]
    return "[" + ",".join(str(at[i]) if i in at else "null" for i in listed) + "]"


SAMPLE = (1, leaf(2), (3, leaf(4), leaf(5)))
INT_SHAPES = [
    None,
    leaf(7),
    SAMPLE,
    (1, leaf(2), None),
    (1, None, leaf(2)),
    (5, (5, leaf(5), None), (5, None, leaf(5))),
    (0, leaf(-1), leaf(-10)),
    (12, leaf(3), None),
    (1, leaf(23), None),
    (-(10**30), None, leaf(10**30)),
]


class BaseTest(unittest.TestCase):
    def check(self, shape):
        tree = build(shape)
        text = serialize(tree)
        self.assertIsInstance(text, str)
        self.assertTrue(same(tree, build(shape)), "serialize changed its input")
        self.assertTrue(same(deserialize(text), tree), shape)

    def test_examples_and_edges(self):
        for shape in INT_SHAPES:
            with self.subTest(shape=shape):
                self.check(shape)

    def test_empty_tree(self):
        self.assertIsNone(deserialize(serialize(None)))

    def test_different_trees_get_different_strings(self):
        shapes = [s for size in range(7) for s in all_shapes(size)]
        self.assertEqual(len(shapes), 1 + 1 + 2 + 5 + 14 + 42 + 132)
        self.assertEqual(len({serialize(build(s)) for s in shapes}), len(shapes))
        for shape in shapes:
            self.check(shape)

    def test_random_trees(self):
        rng = random.Random(134)
        for _ in range(500):
            self.check(random_shape(rng, rng.randrange(40), lambda: rng.randint(-12, 12)))

    def test_string_is_the_only_link(self):
        shapes = [SAMPLE, leaf(7), None, (1, None, leaf(2))]
        texts = [serialize(build(s)) for s in shapes]
        for shape, text in reversed(list(zip(shapes, texts))):
            self.assertTrue(same(deserialize(text), build(shape)))

    def test_new_nodes_each_time(self):
        tree = build(SAMPLE)
        text = serialize(tree)
        first, second = deserialize(text), deserialize(text)
        ids = [id(n) for t in (tree, first, second) for n in nodes_of(t)]
        self.assertEqual(len(ids), len(set(ids)))

    def test_deep_chains(self):
        for side in ("left", "right"):
            tree = chain(range(100_000), side)
            self.assertTrue(same(deserialize(serialize(tree)), tree))

    def test_deep_zigzag_with_a_leaf_at_every_level(self):
        root = TreeNode(0)
        for value in range(1, 50_000):
            other = TreeNode(-value)
            root = TreeNode(value, root, other) if value % 2 else TreeNode(value, other, root)
        self.assertTrue(same(deserialize(serialize(root)), root))
        self.assertTrue(same(deserialize_rows(serialize_rows(root)), root))

    def test_bad_input(self):
        for value in ("1", None, 1.0, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                serialize(TreeNode(1, TreeNode(value)))
        shared = TreeNode(2)
        with self.assertRaises(ValueError):
            serialize(TreeNode(1, shared, shared))
        loop = TreeNode(1)
        loop.right = loop
        with self.assertRaises(ValueError):
            serialize(loop)
        for data in (None, 5, b"1"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize(data)

    def test_damaged_text_in_the_reference_format(self):
        if serialize(build((1, leaf(2), None))) != "1,2,#,#,#":
            self.skipTest("the format is free, and this one differs from the reference")
        damaged = [
            "", ",", "1", "1,#", "1,2,#,#", "#,#", "1,#,#,#", "1,#,#,", " 1,#,#",
            "x,#,#", "-,#,#", "--1,#,#", "+1,#,#", "01,#,#", "-0,#,#", "1_0,#,#",
            "1.0,#,#", "\u0661,#,#", "\u00b2,#,#", "1;#;#", "##",
        ]
        for data in damaged:
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize(data)


class RowsTest(unittest.TestCase):
    def test_exact_strings(self):
        cases = [
            (None, "[]"),
            (leaf(7), "[7]"),
            (SAMPLE, "[1,2,3,null,null,4,5]"),
            ((1, None, leaf(2)), "[1,null,2]"),
            ((1, leaf(2), None), "[1,2]"),
            ((1, None, (2, leaf(-3), None)), "[1,null,2,-3]"),
            ((5, (4, None, leaf(6)), None), "[5,4,null,null,6]"),
        ]
        for shape, text in cases:
            with self.subTest(text=text):
                self.assertEqual(serialize_rows(build(shape)), text)
                self.assertTrue(same(deserialize_rows(text), build(shape)))

    def test_nulls_at_the_end_are_optional(self):
        for text in ("[1,null,2]", "[1,null,2,null]", "[1,null,2,null,null]"):
            self.assertTrue(same(deserialize_rows(text), build((1, None, leaf(2)))))
        self.assertIsNone(deserialize_rows("[null]"))

    def test_full_row_of_missing_children_in_the_middle(self):
        shape = (0, (0, None, (0, None, leaf(0))), (0, None, None))
        text = "[0,0,0,null,0,null,null,null,0]"
        self.assertEqual(serialize_rows(build(shape)), text)
        self.assertTrue(same(deserialize_rows(text), build(shape)))

    def test_random_against_brute_force(self):
        rng = random.Random(4134)
        for _ in range(500):
            shape = random_shape(rng, rng.randrange(13), lambda: rng.randint(-9, 9))
            text = serialize_rows(build(shape))
            self.assertEqual(text, rows_by_heap_index(shape))
            self.assertTrue(same(deserialize_rows(text), build(shape)))

    def test_deep_chain(self):
        tree = chain(range(100_000), "right")
        self.assertTrue(same(deserialize_rows(serialize_rows(tree)), tree))

    def test_bad_input(self):
        damaged = [
            None, 3, "", "[", "]", "1", "[1", "1]", "[1,]", "[,1]", "[ 1]", "[1, 2]",
            "[null,1]", "[null,null]", "[1,null,null,2]", "[1,null,null,null]",
            "[1,2,null,null,null,3]", "[None]", "[NULL]", "[#]", "[01]", "[\u0661]",
        ]
        for data in damaged:
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize_rows(data)
        with self.assertRaises(ValueError):
            serialize_rows(TreeNode("null"))
        shared = TreeNode(2)
        with self.assertRaises(ValueError):
            serialize_rows(TreeNode(1, shared, shared))


def n(value, *children):
    """Write an N-ary node briefly."""
    return {"val": value, "children": list(children)}


def same_nary(first, second):
    """Compare two N-ary trees without recursion."""
    stack = [(first, second)]
    while stack:
        a, b = stack.pop()
        if a is None or b is None:
            if a is not b:
                return False
            continue
        if type(a["val"]) is not type(b["val"]) or a["val"] != b["val"]:
            return False
        if len(a["children"]) != len(b["children"]):
            return False
        stack.extend(zip(a["children"], b["children"]))
    return True


def nary_chain(size):
    root = n(size - 1)
    for value in range(size - 2, -1, -1):
        root = n(value, root)
    return root


def random_nary(rng, size, pick):
    """Attach each new node under a random earlier node, at a random place."""
    if size == 0:
        return None
    nodes = [n(pick())]
    for _ in range(size - 1):
        siblings = rng.choice(nodes)["children"]
        nodes.append(n(pick()))
        siblings.insert(rng.randint(0, len(siblings)), nodes[-1])
    return nodes[0]


def all_forests(size):
    """Every ordered list of trees with the given total size, all values 0."""
    if size == 0:
        return [[]]
    return [
        [n(0, *inside)] + rest
        for k in range(size)
        for inside in all_forests(k)
        for rest in all_forests(size - 1 - k)
    ]


def counts_by_recursion(node):
    """Brute force for the record format. Only for shallow trees."""
    if node is None:
        return ""
    kids = node["children"]
    return " ".join([f"{node['val']}:{len(kids)}"] + [counts_by_recursion(k) for k in kids])


def brackets_by_recursion(node):
    if node is None:
        return ""
    kids = ",".join(brackets_by_recursion(k) for k in node["children"])
    return str(node["val"]) + (f"[{kids}]" if kids else "")


def valid_records(text):
    """Independent rule: the number of awaited nodes reaches 0 only at the end."""
    if text == "":
        return True
    awaited = 1
    for record in text.split(" "):
        match = re.fullmatch(r"(0|-?1[01]*):(0|1[01]*)", record)
        if not match or awaited == 0:
            return False
        awaited += int(match[2]) - 1
    return awaited == 0


def valid_brackets(text):
    """Independent rule: shrink innermost brackets until one node is left."""
    if text == "":
        return True
    text = re.sub("1+", "v", text)  # v is a value, and d is a closed node.
    while True:
        smaller = re.sub(r"v\[[vd](,[vd])*\]", "d", text)
        if smaller == text:
            return text in ("v", "d")
        text = smaller


NARY_SAMPLE = n(1, n(2), n(3, n(4)))
NARY_CASES = [
    (None, "", ""),
    (n(7), "7:0", "7"),
    (NARY_SAMPLE, "1:2 2:0 3:1 4:0", "1[2,3[4]]"),
    (n(1, n(3, n(4)), n(2)), "1:2 3:1 4:0 2:0", "1[3[4],2]"),
    (n(5, n(5), n(5, n(5)), n(5)), "5:3 5:0 5:1 5:0 5:0", "5[5,5[5],5]"),
    (n(0, n(-1), n(-20)), "0:2 -1:0 -20:0", "0[-1,-20]"),
    (n(1, n(2, n(3), n(4)), n(5)), "1:2 2:2 3:0 4:0 5:0", "1[2[3,4],5]"),
    (n(-(2**31), n(2**31 - 1)), "-2147483648:1 2147483647:0", "-2147483648[2147483647]"),
]


class NaryTest(unittest.TestCase):
    CODECS = [
        (serialize_nary, deserialize_nary, counts_by_recursion),
        (serialize_brackets, deserialize_brackets, brackets_by_recursion),
    ]

    def test_exact_strings(self):
        for tree, records, brackets in NARY_CASES:
            with self.subTest(records=records):
                self.assertEqual(serialize_nary(tree), records)
                self.assertEqual(serialize_brackets(tree), brackets)
                self.assertEqual(deserialize_nary(records), tree)
                self.assertEqual(deserialize_brackets(brackets), tree)

    def test_every_small_shape(self):
        trees = [n(0, *forest) for size in range(7) for forest in all_forests(size)]
        self.assertEqual(len(trees), 1 + 1 + 2 + 5 + 14 + 42 + 132)
        for write, read, _ in self.CODECS:
            self.assertEqual(len({write(t) for t in trees}), len(trees))
            for tree in trees:
                self.assertEqual(read(write(tree)), tree)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(500):
            tree = random_nary(rng, rng.randrange(40), lambda: rng.randint(-12, 12))
            before = json.dumps(tree)
            for write, read, brute in self.CODECS:
                text = write(tree)
                self.assertEqual(text, brute(tree))
                self.assertEqual(read(text), tree)
            self.assertEqual(json.dumps(tree), before, "the input was changed")

    def test_deep_and_wide(self):
        size = 100_000
        for tree in (nary_chain(size), n(-1, *[n(i) for i in range(size)])):
            for write, read, _ in self.CODECS:
                self.assertTrue(same_nary(read(write(tree)), tree))

    def test_new_nodes_each_time(self):
        for write, read, _ in self.CODECS:
            text = write(NARY_SAMPLE)
            first, second = read(text), read(text)
            first["children"][0]["children"].append(n(9))
            self.assertEqual(second, NARY_SAMPLE)

    def test_bad_nodes(self):
        shared = n(2)
        loop = n(1)
        loop["children"].append(loop)
        bad = [
            n("1"), n(None), n(1.0), n(True), n(1, None), n(1, "]"), n(1, n(2, n("x"))),
            {"val": 1}, {"children": []}, {"val": 1, "children": None},
            {"val": 1, "children": (n(2),)}, {"val": 1, "children": [], "x": 0},
            [], 5, "", "]", n(1, shared, shared), loop,
        ]
        for tree in bad:
            for write, _, _ in self.CODECS:
                with self.subTest(write=write.__name__), self.assertRaises(ValueError):
                    write(tree)

    def test_bad_text(self):
        records = [
            None, 5, b"1:0", " ", "1", "1:", ":0", "1:0 ", " 1:0", "1:1", "1:0 2:0",
            "1:2 2:0", "1:1 2:0 3:0", "1:1  2:0", "1:1\n2:0", "1:-1", "1:-0", "1:00",
            "01:0", "-0:0", "+1:0", "1_0:0", "1:0:0", "\u0661:0", "1:\u0661", "1:x",
        ]
        brackets = [
            None, 5, b"1", " ", "[", "]", "[]", "1[]", "1[2", "1]", "1[2]]", "1[2,]",
            "1[,2]", "1,2", "1[2][3]", "1[2]3", "1[2],3", "[1]", "1[[2]]", "1 [2]",
            "1[2, 3]", "01", "-", "-0", "+1", "\u0661", "1[2,,3]",
        ]
        for read, texts in ((deserialize_nary, records), (deserialize_brackets, brackets)):
            for text in texts:
                with self.subTest(text=text), self.assertRaises(ValueError):
                    read(text)

    def check_every_text(self, alphabet, longest, write, read, valid):
        accepted = 0
        for length in range(longest + 1):
            for symbols in product(alphabet, repeat=length):
                text = "".join(symbols)
                if valid(text):
                    accepted += 1
                    self.assertEqual(write(read(text)), text)
                else:
                    with self.assertRaises(ValueError, msg=repr(text)):
                        read(text)
        self.assertGreater(accepted, 20)

    def test_every_short_text(self):
        self.check_every_text("01: ", 7, serialize_nary, deserialize_nary, valid_records)
        self.check_every_text("1[],", 8, serialize_brackets, deserialize_brackets, valid_brackets)


class RequestTest(unittest.TestCase):
    TREE = '{"val":1,"children":[{"val":2,"children":[]},{"val":3,"children":[{"val":4,"children":[]}]}]}'

    def test_source_examples(self):
        self.assertEqual(
            handle_request('{"op":"serialize","tree":' + self.TREE + "}"), '"1:2 2:0 3:1 4:0"'
        )
        self.assertEqual(
            handle_request('{"op":"deserialize","data":"1:2 2:0 3:1 4:0"}'), self.TREE
        )

    def test_empty_tree(self):
        self.assertEqual(handle_request('{"op":"serialize","tree":null}'), '""')
        self.assertEqual(handle_request('{"op":"deserialize","data":""}'), "null")

    def test_stated_limits(self):
        """10,000 nodes with a longest path of 200 edges."""
        root = nary_chain(201)
        root["children"] += [n(-5) for _ in range(10_000 - 201)]
        text = json.loads(handle_request(json.dumps({"op": "serialize", "tree": root})))
        self.assertEqual(len(text.split(" ")), 10_000)
        answer = handle_request(json.dumps({"op": "deserialize", "data": text}))
        self.assertTrue(same_nary(json.loads(answer), root))

    def test_bad_requests(self):
        for text in (
            '{"op":"serialize","tree":{"val":1e0,"children":[]}}',
            '{"op":"serialize","tree":{"val":true,"children":[]}}',
            '{"op":"serialize","tree":{"val":1,"children":null}}',
            '{"op":"serialize","tree":[]}', '{"op":"deserialize","data":"\\u0661:0"}',
            None, "", "{", "[]", "5", "{}", '{"op":"serialize"}', '{"op":"deserialize"}',
            '{"op":"Serialize","tree":null}', '{"op":"deserialize","tree":null}',
            '{"op":"deserialize","data":null}', '{"op":"deserialize","data":"1:1"}',
            '{"op":"serialize","tree":{"val":1.0,"children":[]}}', '{"op":[],"tree":null}',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                handle_request(text)


class TextTest(unittest.TestCase):
    def check(self, shape):
        text = serialize_text(build(shape))
        self.assertIsInstance(text, str)
        self.assertTrue(same(deserialize_text(text), build(shape)), shape)

    def test_fixed(self):
        for shape in (
            None,
            leaf(""),
            leaf("#"),
            leaf("-"),
            leaf("null"),
            ("a,b", leaf("#"), leaf("")),
            ("3:abc", leaf("-"), ("1:", None, leaf("\\,\"'"))),
            ("12", leaf("3"), None),
            ("caf\u00e9 \U0001f600", None, leaf("line\nbreak\x00")),
        ):
            with self.subTest(shape=shape):
                self.check(shape)

    def test_random(self):
        rng = random.Random(77)
        pick = lambda: "".join(rng.choice("0123:-,#\\\"n ") for _ in range(rng.randrange(13)))
        for _ in range(500):
            self.check(random_shape(rng, rng.randrange(20), pick))

    def test_different_trees_get_different_strings(self):
        shapes = [None] + [
            (a, None if b is None else leaf(b), None if c is None else leaf(c))
            for a in ("", "-", "0:")
            for b in (None, "", "-", "0:")
            for c in (None, "", "-", "0:")
        ]
        self.assertEqual(len({serialize_text(build(s)) for s in shapes}), len(shapes))

    def test_deep_chain(self):
        tree = chain([str(i) for i in range(100_000)], "left")
        self.assertTrue(same(deserialize_text(serialize_text(tree)), tree))

    def test_bad_input(self):
        for value in (1, None, b"a"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                serialize_text(TreeNode(value))
        shared = TreeNode("b")
        with self.assertRaises(ValueError):
            serialize_text(TreeNode("a", shared, shared))
        with self.assertRaises(ValueError):
            deserialize_text(None)

    def test_damaged_text_in_the_reference_format(self):
        if serialize_text(build(("ab", leaf(""), None))) != "2:ab0:---":
            self.skipTest("the format is free, and this one differs from the reference")
        for data in ("", "1:a", "1:a-", "--", "1:a---", "2:a", "3:a--", "1a--", ":--",
                     "01:a--", "+1:a--", "\u0661:a--", "x", "1:a--x"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize_text(data)


if __name__ == "__main__":
    unittest.main()
