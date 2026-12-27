"""Tests for a134. They import only from the module `solution`."""

import random
import unittest

from solution import (
    TreeNode,
    deserialize,
    deserialize_bst,
    deserialize_rows,
    deserialize_text,
    serialize,
    serialize_bst,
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


def search_tree(values):
    """Insert the values one at a time into nested lists, then freeze them."""
    root = None
    for value in values:
        if root is None:
            root = [value, None, None]
            continue
        node = root
        while True:
            side = 1 if value < node[0] else 2
            if node[side] is None:
                node[side] = [value, None, None]
                break
            node = node[side]

    def freeze(node):
        return None if node is None else (node[0], freeze(node[1]), freeze(node[2]))

    return freeze(root)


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


class SearchTreeTest(unittest.TestCase):
    def check(self, shape, values):
        text = serialize_bst(build(shape))
        tokens = text.split(",") if text else []
        self.assertEqual(sorted(map(int, tokens)), sorted(values))
        self.assertTrue(same(deserialize_bst(text), build(shape)), shape)

    def test_fixed(self):
        self.assertEqual(serialize_bst(None), "")
        self.assertIsNone(deserialize_bst(""))
        for values in ([4], [5, 2, 8, 1, 3, 9], [0, -5, -2, -9, 6], [1, 2, 3], [3, 2, 1],
                       [1, 3, 2], [3, 1, 2]):
            with self.subTest(values=values):
                self.check(search_tree(values), values)

    def test_random(self):
        rng = random.Random(9)
        for _ in range(500):
            values = rng.sample(range(-60, 60), rng.randrange(35))
            self.check(search_tree(values), values)

    def test_deep_chains(self):
        n = 100_000
        for tree in (chain(range(n), "right"), chain(range(n, 0, -1), "left")):
            self.assertTrue(same(deserialize_bst(serialize_bst(tree)), tree))

    def test_not_a_search_tree(self):
        bad = [
            (5, leaf(6), None),
            (5, None, leaf(4)),
            (5, leaf(5), None),
            (5, None, leaf(5)),
            (5, (3, None, leaf(6)), None),
            (5, (3, None, leaf(5)), None),
            (5, None, (8, leaf(4), None)),
            (5, None, (8, leaf(5), None)),
        ]
        for shape in bad:
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                serialize_bst(build(shape))
        with self.assertRaises(ValueError):
            serialize_bst(TreeNode("5"))
        # A shared node cannot fit two places in the order, so this fails as well.
        shared = TreeNode(4)
        with self.assertRaises(ValueError):
            serialize_bst(TreeNode(5, TreeNode(3, None, shared), shared))

    def test_malformed_text(self):
        for data in (None, 5, ",", "1,", "1,,2", "1, 2", "x", "01", "\u0661", "1,#"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize_bst(data)

    def test_impossible_or_repeated_values(self):
        if serialize_bst(build((2, leaf(1), leaf(3)))) != "2,1,3":
            self.skipTest("the order of the values is free")
        for data in ("5,8,3", "5,8,5", "5,5", "5,3,5", "5,3,3", "5,3,4,3", "5,3,4,2"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize_bst(data)

    def test_zero_as_a_closed_parent(self):
        """The bound 0 is a real bound, although 0 is false in Python."""
        if serialize_bst(build((2, leaf(1), leaf(3)))) != "2,1,3":
            self.skipTest("the order of the values is free")
        for data in ("5,0,3,-1", "0,2,-1", "0,1,0", "-5,0,2,-1"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize_bst(data)
        self.check((5, (0, leaf(-1), leaf(3)), None), [5, 0, -1, 3])

    def test_every_order_of_four_values(self):
        """An order is accepted exactly when some search tree produces it."""
        from itertools import permutations

        orders = list(permutations((-1, 0, 1, 2)))
        valid = {serialize_bst(build(search_tree(order))) for order in orders}
        self.assertEqual(len(valid), 14)  # There are 14 shapes with 4 nodes.
        for order in orders:
            data = ",".join(map(str, order))
            if data in valid:
                self.assertEqual(serialize_bst(deserialize_bst(data)), data)
            else:
                with self.subTest(data=data), self.assertRaises(ValueError):
                    deserialize_bst(data)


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
