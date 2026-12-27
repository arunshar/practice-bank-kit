"""Tests for p022. Run: practicebank test p022 --target solution"""

import itertools
import random
import sys
import threading
import unittest

from solution import (
    MAX_VALUE,
    MIN_VALUE,
    NaryNode,
    StoredTree,
    TreeNode,
    TreeStore,
    VersionConflict,
    deserialize,
    deserialize_nary,
    serialize,
    serialize_nary,
)


def same_tree(a, b):
    """Compare shape and values without recursion."""
    stack = [(a, b)]
    while stack:
        x, y = stack.pop()
        if x is None or y is None:
            if x is not y:
                return False
            continue
        if x.val != y.val:
            return False
        stack.append((x.left, y.left))
        stack.append((x.right, y.right))
    return True


def same_nary(a, b):
    stack = [(a, b)]
    while stack:
        x, y = stack.pop()
        if x is None or y is None:
            if x is not y:
                return False
            continue
        if x.val != y.val or len(x.children) != len(y.children):
            return False
        stack.extend(zip(x.children, y.children))
    return True


def random_paths(rng, size):
    """Make a random binary tree as a map from an L/R path to a value."""
    values, open_spots = {}, [""]
    for _ in range(size):
        path = open_spots.pop(rng.randrange(len(open_spots)))
        values[path] = rng.randint(-1000, 1000)
        open_spots += [path + "L", path + "R"]
    return values


def tree_from_paths(values):
    nodes = {path: TreeNode(value) for path, value in values.items()}
    for path, node in nodes.items():
        node.left = nodes.get(path + "L")
        node.right = nodes.get(path + "R")
    return nodes.get("")


def brute_string(values):
    """Sort every position by depth and then by path. L sorts before R."""
    spots = {""}
    for path in values:
        spots |= {path + "L", path + "R"}
    ordered = sorted(spots, key=lambda path: (len(path), path))
    return ",".join(str(values[p]) if p in values else "#" for p in ordered)


def sample_tree():
    return TreeNode(1, TreeNode(2), TreeNode(3, TreeNode(4), TreeNode(5)))


def sample_nary():
    three = NaryNode(3, [NaryNode(5), NaryNode(6)])
    return NaryNode(1, [three, NaryNode(2), NaryNode(4)])


class BinaryCodecTest(unittest.TestCase):
    def test_source_example_one(self):
        text = "1,2,3,#,#,4,5,#,#,#,#"
        self.assertEqual(serialize(sample_tree()), text)
        self.assertTrue(same_tree(deserialize(text), sample_tree()))

    def test_source_example_two_empty(self):
        self.assertEqual(serialize(None), "#")
        self.assertIsNone(deserialize("#"))

    def test_single_node_and_zero(self):
        self.assertEqual(serialize(TreeNode(0)), "0,#,#")
        self.assertTrue(same_tree(deserialize("0,#,#"), TreeNode(0)))

    def test_left_and_right_child_differ(self):
        left = TreeNode(1, TreeNode(2), None)
        right = TreeNode(1, None, TreeNode(2))
        self.assertEqual(serialize(left), "1,2,#,#,#")
        self.assertEqual(serialize(right), "1,#,2,#,#")
        self.assertTrue(same_tree(deserialize("1,2,#,#,#"), left))
        self.assertTrue(same_tree(deserialize("1,#,2,#,#"), right))

    def test_duplicates_and_value_limits(self):
        root = TreeNode(-1000, TreeNode(1000), TreeNode(-1000, TreeNode(1000)))
        self.assertEqual(serialize(root), "-1000,1000,-1000,#,#,1000,#,#,#")
        self.assertTrue(same_tree(deserialize(serialize(root)), root))
        self.assertEqual((MIN_VALUE, MAX_VALUE), (-1000, 1000))

    def test_serialize_rejects_bad_values(self):
        for value in (-1001, 1001, True, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                serialize(TreeNode(0, TreeNode(value)))

    def test_serialize_leaves_input_alone(self):
        root = sample_tree()
        serialize(root)
        self.assertTrue(same_tree(root, sample_tree()))

    def test_every_proper_token_prefix_is_rejected(self):
        tokens = serialize(sample_tree()).split(",")
        for size in range(len(tokens)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                deserialize(",".join(tokens[:size]))

    def test_extra_tokens_are_rejected(self):
        for data in ("#,#", "1,#,#,#", "1,#,#,2", "1,#,#,", "#,1"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize(data)

    def test_bad_tokens_are_rejected(self):
        bad = ["", " 1", "1 ", "+1", "-", "--1", "-0", "01", "-01", "00", "1.0",
               "1_0", "x", "##", "\u0663", "\u00b2", "1001", "-1001", "9" * 5000]
        for token in bad:
            with self.subTest(token=token[:10]), self.assertRaises(ValueError):
                deserialize(token + ",#,#")
            with self.subTest(child=token[:10]), self.assertRaises(ValueError):
                deserialize("1," + token + ",#,#,#")

    def test_non_string_is_rejected(self):
        for data in (None, 1, b"#", ["#"]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize(data)

    def test_deep_chains(self):
        for side in ("left", "right"):
            root = node = TreeNode(0)
            for i in range(1, 10_000):
                child = TreeNode(i % 1000)
                setattr(node, side, child)
                node = child
            text = serialize(root)
            self.assertEqual(text.count("#"), 10_001)
            self.assertTrue(same_tree(deserialize(text), root))

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(1500):
            values = random_paths(rng, rng.randint(0, 14))
            root, expected = tree_from_paths(values), brute_string(values)
            self.assertEqual(serialize(root), expected)
            self.assertTrue(same_tree(deserialize(expected), root))

    def test_every_short_string_is_canonical_or_rejected(self):
        # Two different strings must never stand for the same tree.
        accepted = 0
        for size in range(1, 8):
            for tokens in itertools.product(("#", "0", "-1", ""), repeat=size):
                data = ",".join(tokens)
                try:
                    root = deserialize(data)
                except ValueError:
                    continue
                accepted += 1
                self.assertEqual(serialize(root), data)
        # Shapes with 0 to 3 nodes number 1, 1, 2 and 5, with 2 values per node.
        self.assertEqual(accepted, 1 + 1 * 2 + 2 * 4 + 5 * 8)

    def test_line_ends_and_wide_digits_are_rejected(self):
        for data in ("#\n", "\n#", "1,#,#\n", "\uff11,#,#", "1\u200b,#,#", "1,\uff03,#"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize(data)

    def test_full_tree_with_a_wide_last_level(self):
        nodes = [TreeNode(i % 2001 - 1000) for i in range(8191)]
        for i in range(4095):
            nodes[i].left, nodes[i].right = nodes[2 * i + 1], nodes[2 * i + 2]
        text = serialize(nodes[0])
        self.assertEqual(text.split(",")[:8191], [str(n.val) for n in nodes])
        self.assertTrue(same_tree(deserialize(text), nodes[0]))


class NaryCodecTest(unittest.TestCase):
    def test_example(self):
        text = "1,3,3,2,2,0,4,0,5,0,6,0"
        self.assertEqual(serialize_nary(sample_nary()), text)
        self.assertTrue(same_nary(deserialize_nary(text), sample_nary()))

    def test_empty_and_single(self):
        self.assertEqual(serialize_nary(None), "#")
        self.assertIsNone(deserialize_nary("#"))
        self.assertEqual(serialize_nary(NaryNode(-7)), "-7,0")
        self.assertTrue(same_nary(deserialize_nary("-7,0"), NaryNode(-7)))

    def test_nodes_do_not_share_child_lists(self):
        first, second = NaryNode(1), NaryNode(2)
        first.children.append(NaryNode(3))
        self.assertEqual(second.children, [])

    def test_bad_trees(self):
        for root in (NaryNode(1001), NaryNode(True), NaryNode(1, [None])):
            with self.assertRaises(ValueError):
                serialize_nary(root)

    def test_bad_strings(self):
        for data in ("", "1", "1,", "1,-1", "1,1", "1,1,2", "1,0,2", "1,0,2,0",
                     "1,0,#", "#,0", "#,#", "1,#", "1,01", "1,-0", "1001,0",
                     "1,\u0661,2,0", "1,999999999", "1,2,3,0", None, 5):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize_nary(data)

    def test_child_count_may_exceed_the_value_limit(self):
        root = NaryNode(1, [NaryNode(i % 1000) for i in range(9_999)])
        text = serialize_nary(root)
        self.assertTrue(text.startswith("1,9999,0,0,1,0"))
        self.assertTrue(same_nary(deserialize_nary(text), root))

    def test_deep_chain(self):
        root = node = NaryNode(0)
        for _ in range(9_999):
            node.children.append(NaryNode(1))
            node = node.children[0]
        self.assertTrue(same_nary(deserialize_nary(serialize_nary(root)), root))

    def test_random_against_brute_force(self):
        rng = random.Random(428)
        for _ in range(800):
            nodes = [NaryNode(rng.randint(-1000, 1000))]
            depth = {id(nodes[0]): 0}
            for _ in range(rng.randint(0, 14)):
                parent = rng.choice(nodes)
                child = NaryNode(rng.randint(-1000, 1000))
                parent.children.append(child)
                nodes.append(child)
                depth[id(child)] = depth[id(parent)] + 1
            # Brute force: scan the whole tree again for every level.
            preorder, stack = [], [nodes[0]]
            while stack:
                node = stack.pop()
                preorder.append(node)
                stack.extend(reversed(node.children))
            tokens = []
            for level in range(max(depth.values()) + 1):
                for node in preorder:
                    if depth[id(node)] == level:
                        tokens += [str(node.val), str(len(node.children))]
            expected = ",".join(tokens)
            self.assertEqual(serialize_nary(nodes[0]), expected)
            self.assertTrue(same_nary(deserialize_nary(expected), nodes[0]))


class TreeStoreTest(unittest.TestCase):
    def setUp(self):
        # Frequent thread switches make a missing guard more likely to show.
        previous = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, previous)
        sys.setswitchinterval(1e-6)

    def run_threads(self, targets):
        errors = []

        def guarded(target):
            try:
                target()
            except BaseException as error:  # Report it in the main thread.
                errors.append(error)

        threads = [threading.Thread(target=guarded, args=(t,), daemon=True)
                   for t in targets]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(8)
            self.assertFalse(thread.is_alive(), "a thread did not finish")
        self.assertEqual(errors, [])

    def test_versions_and_keys(self):
        store = TreeStore()
        self.assertEqual(store.put("a", sample_tree()), 1)
        self.assertEqual(store.put("a", None), 2)
        self.assertEqual(store.put("b", TreeNode(9)), 1)
        self.assertEqual(store.get("a"), StoredTree(2, None))
        self.assertEqual(store.get("b").root.val, 9)

    def test_missing_key_and_bad_key(self):
        store = TreeStore()
        with self.assertRaises(KeyError):
            store.get("absent")
        for key in ("", None, 3):
            with self.assertRaises(ValueError):
                store.get(key)
            with self.assertRaises(ValueError):
                store.put(key, None)

    def test_expected_version(self):
        store = TreeStore()
        with self.assertRaises(VersionConflict):
            store.put("a", None, expected_version=1)
        with self.assertRaises(KeyError):
            store.get("a")
        self.assertEqual(store.put("a", TreeNode(1), expected_version=0), 1)
        for stale in (0, 2):
            with self.assertRaises(VersionConflict):
                store.put("a", TreeNode(5), expected_version=stale)
        self.assertEqual(store.get("a").root.val, 1)
        self.assertEqual(store.put("a", TreeNode(2), expected_version=1), 2)
        for bad in (-1, True, "1", 1.0):
            with self.assertRaises(ValueError):
                store.put("a", None, expected_version=bad)

    def test_invalid_tree_changes_nothing(self):
        store = TreeStore()
        store.put("a", TreeNode(1))
        with self.assertRaises(ValueError):
            store.put("a", TreeNode(2, TreeNode(5000)))
        got = store.get("a")
        self.assertEqual(got.version, 1)
        self.assertTrue(same_tree(got.root, TreeNode(1)))

    def test_trees_are_copies(self):
        store, mine = TreeStore(), sample_tree()
        store.put("a", mine)
        mine.val = 99
        first = store.get("a").root
        first.left = None
        self.assertTrue(same_tree(store.get("a").root, sample_tree()))

    def test_readers_see_whole_versions(self):
        # A tree tagged v is a chain of v + 1 nodes, and every value is v.
        def chain(v):
            root = None
            for _ in range(v + 1):
                root = TreeNode(v, root)
            return root

        store = TreeStore()
        store.put("k", chain(0))

        def write():
            for i in range(150):
                store.put("k", chain(i % 25))

        def read():
            last = 0
            for _ in range(150):
                version, node = store.get("k")
                self.assertGreaterEqual(version, last)
                last, tag, size = version, node.val, 0
                while node is not None:
                    self.assertEqual(node.val, tag)
                    node, size = node.left, size + 1
                self.assertEqual(size, tag + 1)

        self.run_threads([write] * 3 + [read] * 5)
        self.assertEqual(store.get("k").version, 451)

    def test_no_update_is_lost(self):
        store = TreeStore()
        store.put("n", TreeNode(0))

        def add():
            for _ in range(40):
                while True:
                    version, root = store.get("n")
                    try:
                        store.put("n", TreeNode(root.val + 1), version)
                        break
                    except VersionConflict:
                        continue

        self.run_threads([add] * 6)
        self.assertEqual(store.get("n").root.val, 240)
        self.assertEqual(store.get("n").version, 241)

    def test_a_slow_write_does_not_block_readers(self):
        started, release = threading.Event(), threading.Event()

        class SlowNode(TreeNode):
            @property
            def val(self):
                started.set()
                release.wait(5)
                return 7

            @val.setter
            def val(self, value):
                pass

        store = TreeStore()
        store.put("k", TreeNode(1))
        got = []

        def read():
            self.assertTrue(started.wait(5))
            try:
                reader = threading.Thread(
                    target=lambda: got.append(store.get("k").root.val), daemon=True
                )
                reader.start()
                reader.join(2)
                self.assertEqual(got, [1])  # The old version, with no waiting.
            finally:
                release.set()

        self.run_threads([lambda: store.put("k", SlowNode(0)), read])
        self.assertEqual(store.get("k").version, 2)
        self.assertEqual(store.get("k").root.val, 7)


if __name__ == "__main__":
    unittest.main()
