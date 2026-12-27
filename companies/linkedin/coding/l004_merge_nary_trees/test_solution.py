"""Tests for l004. Trees are written as (key, value, [children]) tuples."""
import random
import threading
import time
import unittest

from solution import (BinaryNode, Node, SharedTree, deserialize_tree, merge_binary_trees,
                      merge_records, merge_trees, overwrite_value, serialize_tree, sum_values)

DEEP = 100_000


def build(spec):
    """Build a tree from nested (key, value, children) tuples. Shallow trees only."""
    if spec is None:
        return None
    key, value, children = spec
    return Node(key, value, [build(child) for child in children])


def dump(node):
    """Turn a shallow tree back into nested tuples, with child order kept."""
    if node is None:
        return None
    return (node.key, node.value, [dump(child) for child in node.children])


def nodes_of(root):
    found, stack = [], [root] if root is not None else []
    while stack:
        node = stack.pop()
        found.append(node)
        stack.extend(node.children)
    return found


def chain(size, value):
    root = tail = Node("k0", value)
    for i in range(1, size):
        child = Node(f"k{i}", value)
        tail.children.append(child)
        tail = child
    return root


def random_spec(rng, key, depth, alphabet="abcd"):
    value = rng.choice([None, 0, rng.randint(-9, 9)])
    children = []
    if depth:
        for child_key in rng.sample(alphabet, rng.randint(0, len(alphabet))):
            children.append(random_spec(rng, child_key, depth - 1, alphabet))
    return (key, value, children)


def by_path(spec, prefix=()):
    """Brute force view: map the full key path of each node to its value."""
    key, value, children = spec
    path = prefix + (key,)
    table = {path: value}
    for child in children:
        table.update(by_path(child, path))
    return table


def brute_merge(first, second, rule):
    a, b = by_path(first), by_path(second)
    merged = {}
    for path in set(a) | set(b):
        x, y = a.get(path), b.get(path)
        merged[path] = y if x is None else x if y is None else rule(x, y)
    return merged


SOURCE_INPUT = """4
root 2 a b
a 1 x
b 0
x 0
4
root 2 a c
a 1 y
c 0
y 0
"""
SOURCE_OUTPUT = """6
root 3 a b c
a 2 x y
x 0
y 0
b 0
c 0"""


class MergeTests(unittest.TestCase):
    def test_overwrite_and_sum(self):
        first = build(("r", 1, [("a", 2, [("x", 3, [])]), ("b", 4, [])]))
        second = build(("r", 10, [("c", 5, []), ("a", 20, [("y", 6, [])])]))
        self.assertEqual(
            dump(merge_trees(first, second)),
            ("r", 10, [("a", 20, [("x", 3, []), ("y", 6, [])]), ("b", 4, []), ("c", 5, [])]))
        self.assertEqual(
            dump(merge_trees(first, second, sum_values)),
            ("r", 11, [("a", 22, [("x", 3, []), ("y", 6, [])]), ("b", 4, []), ("c", 5, [])]))

    def test_rules_directly(self):
        self.assertEqual(overwrite_value(3, 8), 8)
        self.assertEqual(sum_values(3, 8), 11)

    def test_custom_rule_gets_arguments_in_input_order(self):
        merged = merge_trees(Node("r", 9), Node("r", 4), lambda x, y: x - y)
        self.assertEqual(merged.value, 5)

    def test_missing_value_never_wins_but_zero_does(self):
        self.assertEqual(merge_trees(Node("r", 7), Node("r")).value, 7)
        self.assertEqual(merge_trees(Node("r"), Node("r", 7)).value, 7)
        self.assertEqual(merge_trees(Node("r", 7), Node("r", 0)).value, 0)
        self.assertEqual(merge_trees(Node("r"), Node("r", 7), sum_values).value, 7)
        self.assertEqual(merge_trees(Node("r", 0), Node("r", 7), lambda x, y: x).value, 0)
        self.assertIsNone(merge_trees(Node("r"), Node("r"), sum_values).value)

    def test_empty_string_and_false_are_real_values(self):
        for value in ("", False, [], 0.0):
            with self.subTest(value=value):
                self.assertEqual(merge_trees(Node("r", 7), Node("r", value)).value, value)
                self.assertEqual(merge_trees(Node("r", value), Node("r", 7), lambda x, y: x).value, value)

    def test_empty_inputs(self):
        self.assertIsNone(merge_trees(None, None))
        spec = ("r", 1, [("a", 2, []), ("b", None, [("c", 3, [])])])
        self.assertEqual(dump(merge_trees(build(spec), None)), spec)
        self.assertEqual(dump(merge_trees(None, build(spec))), spec)

    def test_same_key_under_different_parents_stays_apart(self):
        first = build(("r", None, [("a", None, [("x", 1, [])])]))
        second = build(("r", None, [("b", None, [("x", 2, [])])]))
        self.assertEqual(dump(merge_trees(first, second, sum_values)),
                         ("r", None, [("a", None, [("x", 1, [])]), ("b", None, [("x", 2, [])])]))

    def test_same_key_at_different_depth_stays_apart(self):
        first = build(("r", None, [("x", 1, [])]))
        second = build(("r", None, [("a", None, [("x", 2, [])])]))
        self.assertEqual(dump(merge_trees(first, second)),
                         ("r", None, [("x", 1, []), ("a", None, [("x", 2, [])])]))

    def test_different_root_keys_are_rejected(self):
        with self.assertRaises(ValueError):
            merge_trees(Node("r"), Node("s"))
        with self.assertRaises(ValueError):
            merge_trees(Node("r"), Node("R"))

    def test_duplicate_siblings_are_rejected_everywhere(self):
        bad = ("r", None, [("a", None, []), ("a", None, [])])
        deep_bad = ("r", None, [("only", None, [("a", None, []), ("a", None, [])])])
        for spec in (bad, deep_bad):
            for pair in ((build(spec), Node("r")), (Node("r"), build(spec)),
                         (build(spec), None), (None, build(spec))):
                with self.assertRaises(ValueError):
                    merge_trees(*pair)

    def test_invalid_keys_are_rejected(self):
        for key in ("", None, 3):
            with self.assertRaises(ValueError):
                merge_trees(Node(key), None)
            with self.assertRaises(ValueError):
                merge_trees(Node("r"), Node("r", None, [Node(key)]))

    def test_inputs_unchanged_and_no_shared_nodes(self):
        spec_a = ("r", 1, [("a", 2, [("x", 3, [])]), ("b", 4, [("z", 1, [])])])
        spec_b = ("r", 5, [("a", 6, []), ("c", 7, [("w", 8, [])])])
        a, b = build(spec_a), build(spec_b)
        merged = merge_trees(a, b, sum_values)
        self.assertEqual(dump(a), spec_a)
        self.assertEqual(dump(b), spec_b)
        inputs = {id(node) for node in nodes_of(a) + nodes_of(b)}
        lists = {id(node.children) for node in nodes_of(a) + nodes_of(b)}
        for node in nodes_of(merged):
            self.assertNotIn(id(node), inputs)
            self.assertNotIn(id(node.children), lists)

    def test_tree_merged_with_itself(self):
        tree = build(("r", 1, [("a", 2, [])]))
        self.assertEqual(dump(merge_trees(tree, tree, sum_values)), ("r", 2, [("a", 4, [])]))

    def test_deep_chains(self):
        merged = merge_trees(chain(DEEP, 1), chain(DEEP // 2, 1), sum_values)
        values = [node.value for node in nodes_of(merged)]
        self.assertEqual(values, [2] * (DEEP // 2) + [1] * (DEEP // 2))

    def test_wide_siblings_finish_quickly(self):
        size = 50_000
        first = Node("r", None, [Node(f"k{i}", 1) for i in range(size)])
        second = Node("r", None, [Node(f"k{i}", 1) for i in reversed(range(size))])
        merged = merge_trees(first, second, sum_values)
        self.assertEqual([c.key for c in merged.children], [f"k{i}" for i in range(size)])
        self.assertTrue(all(c.value == 2 for c in merged.children))

    def test_random_against_brute_force(self):
        rng = random.Random(4004)
        for _ in range(500):
            first = random_spec(rng, "r", rng.randint(0, 3))
            second = random_spec(rng, "r", rng.randint(0, 3))
            for rule, plain in ((overwrite_value, lambda x, y: y), (sum_values, lambda x, y: x + y)):
                merged = dump(merge_trees(build(first), build(second), rule))
                self.assertEqual(by_path(merged), brute_merge(first, second, plain))
                order = [child[0] for child in merged[2]]
                in_first = [child[0] for child in first[2]]
                extra = [child[0] for child in second[2] if child[0] not in in_first]
                self.assertEqual(order, in_first + extra)


class RecordTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(merge_records(SOURCE_INPUT), SOURCE_OUTPUT)

    def test_single_nodes(self):
        self.assertEqual(merge_records("1\nr 0\n1\nr 0"), "1\nr 0")

    def test_record_order_after_the_root_is_free_and_blank_lines_are_skipped(self):
        text = "3\nr 1 b\n\na 0\nb 1 a\n1\nr 0\n"
        self.assertEqual(merge_records(text), "3\nr 1 b\nb 1 a\na 0")

    def test_lexicographic_order_is_string_order(self):
        text = "4\nr 3 k10 k9 B\nk9 0\nk10 0\nB 0\n2\nr 1 a\na 0"
        self.assertEqual(merge_records(text), "5\nr 4 B a k10 k9\nB 0\na 0\nk10 0\nk9 0")

    def test_numeric_looking_keys(self):
        self.assertEqual(merge_records("2\n7 1 0\n0 0\n1\n7 0"), "2\n7 1 0\n0 0")

    def test_same_key_in_two_places_is_printed_twice(self):
        text = "3\nr 1 a\na 1 x\nx 0\n3\nr 1 b\nb 1 x\nx 0"
        self.assertEqual(merge_records(text), "5\nr 2 a b\na 1 x\nx 0\nb 1 x\nx 0")

    def test_bad_text(self):
        good = "1\nr 0\n"
        bad = [
            "", "1\nr 0", "0\n1\nr 0", "-1\nr 0\n" + good, "2\nr 0\n", good + "2\nr 0\n",
            good + good + "x 0",                      # text after the second tree
            good + "1\ns 0",                          # different roots
            good + "1\nr",                            # no child count
            good + "2\nr 2 a\na 0",                   # count too large
            good + "2\nr 0 a\na 0",                   # count too small
            good + "2\nr -1 a\na 0",
            good + "2\nr \u0661 a\na 0",              # a non-ASCII digit one
            good + "1\nr 1 a",                        # child without a record
            good + "2\nr 0\nr 0",                     # two records for one key
            good + "2\nr 2 a a\na 0",                 # repeated child
            good + "4\nr 2 a b\na 1 x\nb 1 x\nx 0",   # two parents
            good + "2\nr 1 a\na 1 r",                 # root is a child
            good + "1\nr 1 r",
            good + "3\nr 0\na 1 b\nb 1 a",            # cycle away from the root
            good + "2\nr 0\na 0",                     # unreachable record
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                merge_records(text)

    def test_deep_records_at_the_size_limit(self):
        lines = [f"k{i} 1 k{i + 1}" for i in range(DEEP - 1)] + [f"k{DEEP - 1} 0"]
        block = "\n".join([str(DEEP), *lines])
        self.assertEqual(merge_records(block + "\n" + block), block)

    def test_random_against_sorted_paths(self):
        rng = random.Random(77)
        for _ in range(200):
            texts, tables = [], []
            for _ in range(2):
                # Keys are unique in one tree, and each later node hangs under an earlier one.
                keys = ["r"] + rng.sample("abcdefgh", rng.randint(0, 8))
                kids = {key: [] for key in keys}
                paths = {("r",)}
                for i in range(1, len(keys)):
                    parent = rng.choice(sorted(paths))
                    kids[parent[-1]].append(keys[i])
                    paths.add(parent + (keys[i],))
                rows = [" ".join([k, str(len(kids[k])), *kids[k]]) for k in keys]
                texts.append("\n".join([str(len(keys)), *rows]))
                tables.append(paths)
            union = sorted(tables[0] | tables[1])
            expected = [str(len(union))]
            for path in union:
                below = [p[-1] for p in union if p[:-1] == path]
                expected.append(" ".join([path[-1], str(len(below)), *below]))
            self.assertEqual(merge_records("\n".join(texts)), "\n".join(expected))


class SerializeTests(unittest.TestCase):
    def test_round_trip_keeps_order_values_and_odd_keys(self):
        spec = ("r t", 1.5, [("z", None, [("\u00e9\n", "v,]", [])]), ('a"[', [1, 2], []), ("z2", False, [])])
        self.assertEqual(dump(deserialize_tree(serialize_tree(build(spec)))), spec)

    def test_empty(self):
        self.assertIsNone(deserialize_tree(serialize_tree(None)))

    def test_random_round_trip(self):
        rng = random.Random(9)
        seen = {}
        for _ in range(300):
            spec = random_spec(rng, "r", rng.randint(0, 3))
            text = serialize_tree(build(spec))
            self.assertEqual(dump(deserialize_tree(text)), spec)
            self.assertEqual(seen.setdefault(text, repr(spec)), repr(spec))

    def test_deep_round_trip(self):
        copy = deserialize_tree(serialize_tree(chain(DEEP, 1)))
        self.assertEqual([n.key for n in nodes_of(copy)], [f"k{i}" for i in range(DEEP)])

    def test_serialize_rejects_bad_trees(self):
        for tree in (Node(""), Node("r", None, [Node("a"), Node("a")]), Node("r", float("nan"))):
            with self.assertRaises(ValueError):
                serialize_tree(tree)

    def test_every_cut_of_a_valid_text_is_rejected(self):
        text = serialize_tree(build(("r", 1, [("a", 2, [("b", 3, [])]), ("c", 4, [])])))
        for end in range(len(text)):
            with self.subTest(end=end), self.assertRaises(ValueError):
                deserialize_tree(text[:end])

    def test_deserialize_rejects_text_that_the_writer_never_produces(self):
        for text in ('[["r",NaN,0]]', '[["r",Infinity,0]]', '[["r",1e999,0]]', '[["r",[-Infinity],0]]',
                     '[["r", 1, 0]]', '[ ]', ' []', '[["r",{"a":1,"a":2},0]]', "[" * 200_000,
                     '[["r",' + "[" * 200_000 + "]" * 200_000 + ',0]]'):
            with self.subTest(text=text[:30]), self.assertRaises(ValueError):
                deserialize_tree(text)

    def test_serialize_rejects_a_value_nested_too_deeply(self):
        value = []
        for _ in range(200_000):
            value = [value]
        with self.assertRaises(ValueError):
            serialize_tree(Node("r", value))

    def test_deserialize_rejects_bad_text(self):
        for text in ("", "{}", "3", "null", "[1]", '[["r",1]]', '[["r",1,1]]', '[["r",1,-1]]',
                     '[["r",1,true],["a",1,0]]', '[["r",1,1.0],["a",1,0]]', '[["",1,0]]', '[[3,1,0]]',
                     '[["r",1,0],["a",1,0]]', '[["r",1,2],["a",1,0]]',
                     '[["r",1,2],["a",1,0],["a",1,0]]'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                deserialize_tree(text)


class SharedTreeTests(unittest.TestCase):
    def test_versions_and_stable_snapshots(self):
        start = build(("r", 1, [("a", 2, [])]))
        shared = SharedTree(start, sum_values)
        start.children[0].value = 99  # the caller's tree is separate
        version, old = shared.snapshot()
        self.assertEqual((version, dump(old)), (0, ("r", 1, [("a", 2, [])])))
        self.assertEqual(shared.merge_in(build(("r", 10, [("b", 5, [])]))), 1)
        self.assertEqual(dump(old), ("r", 1, [("a", 2, [])]))
        version, new = shared.snapshot()
        self.assertEqual((version, dump(new)), (1, ("r", 11, [("a", 2, []), ("b", 5, [])])))

    def test_starts_empty_and_defaults_to_overwrite(self):
        shared = SharedTree()
        self.assertEqual(shared.snapshot(), (0, None))
        update = Node("r", 1)
        shared.merge_in(update)
        update.value = 50
        self.assertEqual(shared.snapshot()[1].value, 1)
        self.assertEqual(shared.merge_in(Node("r", 2)), 2)
        self.assertEqual(shared.snapshot()[1].value, 2)

    def test_empty_update_still_makes_a_version(self):
        shared = SharedTree(Node("r", 1))
        self.assertEqual(shared.merge_in(None), 1)
        self.assertEqual(dump(shared.snapshot()[1]), ("r", 1, []))

    def test_failed_update_changes_nothing(self):
        shared = SharedTree(Node("r", 1))
        with self.assertRaises(ValueError):
            shared.merge_in(Node("other", 2))
        version, root = shared.snapshot()
        self.assertEqual((version, dump(root)), (0, ("r", 1, [])))
        self.assertEqual(shared.merge_in(Node("r", 3)), 1)  # still usable

    def test_no_update_is_lost_between_threads(self):
        def slow_sum(x, y):
            time.sleep(0.001)  # makes the writers overlap
            return x + y

        shared = SharedTree(Node("r", 0), slow_sum)
        versions, errors = [], []

        def writer(name):
            try:
                for i in range(4):
                    versions.append(shared.merge_in(Node("r", 1, [Node(f"{name}-{i}", 1)])))
            except Exception as error:  # reported by the main thread
                errors.append(error)

        threads = [threading.Thread(target=writer, args=(n,), daemon=True) for n in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=8)
        self.assertEqual(errors, [])
        self.assertEqual(sorted(versions), list(range(1, 25)))
        version, root = shared.snapshot()
        self.assertEqual((version, root.value), (24, 24))
        self.assertEqual({c.key for c in root.children}, {f"{n}-{i}" for n in range(6) for i in range(4)})


class BinaryTests(unittest.TestCase):
    @staticmethod
    def as_tuple(node):
        if node is None:
            return None
        return (node.value, BinaryTests.as_tuple(node.left), BinaryTests.as_tuple(node.right))

    def test_overlap(self):
        first = BinaryNode(1, BinaryNode(3, BinaryNode(5)), BinaryNode(2))
        second = BinaryNode(2, BinaryNode(1, None, BinaryNode(4)), BinaryNode(3, None, BinaryNode(7)))
        merged = merge_binary_trees(first, second)
        self.assertEqual(self.as_tuple(merged),
                         (3, (4, (5, None, None), (4, None, None)), (5, None, (7, None, None))))
        self.assertIsNot(merged.left.left, first.left.left)
        self.assertEqual(self.as_tuple(first), (1, (3, (5, None, None), None), (2, None, None)))

    def test_empty_and_one_sided(self):
        self.assertIsNone(merge_binary_trees(None, None))
        one = BinaryNode(0, None, BinaryNode(-2))
        for merged in (merge_binary_trees(one, None), merge_binary_trees(None, one)):
            self.assertEqual(self.as_tuple(merged), (0, None, (-2, None, None)))

    def test_deep(self):
        def left_chain(size):
            root = tail = BinaryNode(1)
            for _ in range(size - 1):
                tail.left = BinaryNode(1)
                tail = tail.left
            return root

        node, values = merge_binary_trees(left_chain(20_000), left_chain(10_000)), []
        while node:
            values.append(node.value)
            node = node.left
        self.assertEqual(values, [2] * 10_000 + [1] * 10_000)


if __name__ == "__main__":
    unittest.main()
