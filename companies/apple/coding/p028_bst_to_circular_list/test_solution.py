"""Tests for p028. Expected rings are known from how each tree is built."""

import random
import tracemalloc
import unittest

from solution import (
    MAX_ENTRIES,
    MAX_SHALLOW_HEIGHT,
    TreeNode,
    build_tree,
    ring_values,
    run_program,
    tree_to_circular_list,
    tree_to_circular_list_frugal,
    tree_to_circular_list_shallow,
)

ANY_HEIGHT = (tree_to_circular_list, tree_to_circular_list_frugal)
CONVERTERS = ANY_HEIGHT + (tree_to_circular_list_shallow,)


def all_shapes(size):
    """List every binary tree shape with size nodes, as nested (left, right) pairs."""
    table = [[None]]
    for total in range(1, size + 1):
        table.append(
            [
                (left, right)
                for left_size in range(total)
                for left in table[left_size]
                for right in table[total - 1 - left_size]
            ]
        )
    return table[size]


def realize(shape, values):
    """Build the shape and return (root, nodes in sorted order)."""
    ordered = []

    def make(part):
        if part is None:
            return None
        node = TreeNode(0)
        node.left = make(part[0])
        node.val = values[len(ordered)]
        ordered.append(node)
        node.right = make(part[1])
        return node

    return make(shape), ordered


def insert_all(values):
    """Insert distinct values one by one and return (root, all nodes)."""
    root = None
    nodes = []
    for value in values:
        fresh = TreeNode(value)
        nodes.append(fresh)
        if root is None:
            root = fresh
            continue
        node = root
        while True:
            side = "left" if value < node.val else "right"
            child = getattr(node, side)
            if child is None:
                setattr(node, side, fresh)
                break
            node = child
    return root, nodes


def chain(length, kind):
    """Return (root, nodes in sorted order) for a tree with one node per level."""
    nodes = [TreeNode(value) for value in range(length)]
    low, high = 0, length - 1
    path = []
    for step in range(length):
        take_high = kind == "left" or (kind == "zigzag" and step % 2 == 0)
        if take_high:
            path.append((nodes[high], "left"))
            high -= 1
        else:
            path.append((nodes[low], "right"))
            low += 1
    for (parent, side), (child, _) in zip(path, path[1:]):
        setattr(parent, side, child)
    return path[0][0], nodes


class RingCase(unittest.TestCase):
    def assert_ring(self, head, ordered):
        """Check every link by identity, including the four boundary links."""
        if not ordered:
            self.assertIsNone(head)
            return
        self.assertIs(head, ordered[0])
        for index, node in enumerate(ordered):
            if node.left is not ordered[index - 1]:
                self.fail(f"left link of node {index} is wrong")
            if node.right is not ordered[(index + 1) % len(ordered)]:
                self.fail(f"right link of node {index} is wrong")


class ConverterTests(RingCase):
    def test_example_1_five_nodes(self):
        for convert in CONVERTERS:
            with self.subTest(convert.__name__):
                one, three, five = TreeNode(1), TreeNode(3), TreeNode(5)
                two = TreeNode(2, one, three)
                four = TreeNode(4, two, five)
                self.assert_ring(convert(four), [one, two, three, four, five])

    def test_example_2_empty(self):
        for convert in CONVERTERS:
            self.assertIsNone(convert(None))

    def test_example_3_one_node_links_to_itself(self):
        for convert in CONVERTERS:
            node = TreeNode(7)
            self.assertIs(convert(node), node)
            self.assertIs(node.left, node)
            self.assertIs(node.right, node)

    def test_two_nodes_both_ways(self):
        for convert in CONVERTERS:
            small, large = TreeNode(1), TreeNode(2)
            large.left = small
            self.assert_ring(convert(large), [small, large])
            small, large = TreeNode(1), TreeNode(2)
            small.right = large
            self.assert_ring(convert(small), [small, large])

    def test_example_5_equal_values_keep_tree_order(self):
        for convert in CONVERTERS:
            a, c = TreeNode(5), TreeNode(5)
            b = TreeNode(5, a, c)
            self.assert_ring(convert(b), [a, b, c])

    def test_every_shape_up_to_eight_nodes(self):
        for size in range(9):
            for shape in all_shapes(size):
                for convert in CONVERTERS:
                    root, ordered = realize(shape, range(-3, size - 3))
                    self.assert_ring(convert(root), ordered)

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(300):
            values = rng.sample(range(-1000, 1000), rng.randint(0, 80))
            for convert in CONVERTERS:
                root, nodes = insert_all(values)
                # Brute force: gather all nodes and sort them by value.
                expected = sorted(nodes, key=lambda node: node.val)
                self.assert_ring(convert(root), expected)
                self.assertEqual([node.val for node in expected], sorted(values))

    def test_very_high_trees(self):
        for convert in ANY_HEIGHT:
            for kind in ("left", "right", "zigzag"):
                with self.subTest(convert=convert.__name__, kind=kind):
                    root, ordered = chain(50_000, kind)
                    self.assert_ring(convert(root), ordered)

    def test_shallow_accepts_the_limit(self):
        for kind in ("left", "right", "zigzag"):
            root, ordered = chain(MAX_SHALLOW_HEIGHT, kind)
            self.assert_ring(tree_to_circular_list_shallow(root), ordered)

    def test_shallow_rejects_above_the_limit_without_changes(self):
        for kind in ("left", "right", "zigzag"):
            root, ordered = chain(MAX_SHALLOW_HEIGHT + 1, kind)
            before = [(node.left, node.right) for node in ordered]
            with self.assertRaises(ValueError):
                tree_to_circular_list_shallow(root)
            for node, (left, right) in zip(ordered, before):
                self.assertIs(node.left, left)
                self.assertIs(node.right, right)

    def test_frugal_memory_does_not_grow(self):
        for kind in ("left", "right", "zigzag"):
            root, ordered = chain(20_000, kind)
            tracemalloc.start()
            try:
                head = tree_to_circular_list_frugal(root)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assert_ring(head, ordered)
            # One reference per level would already need 160,000 bytes.
            self.assertLess(peak, 20_000)


class BuildTreeTests(unittest.TestCase):
    def test_empty_inputs(self):
        self.assertIsNone(build_tree([]))
        self.assertIsNone(build_tree([None]))

    def test_children_of_missing_nodes_are_not_listed(self):
        root = build_tree([5, 3, None, None, 4])
        self.assertIsNone(root.right)
        self.assertEqual(root.left.val, 3)
        self.assertIsNone(root.left.left)
        self.assertEqual(root.left.right.val, 4)

    def test_trailing_missing_entries_are_optional(self):
        for values in ([2, 1], [2, 1, None], [2, 1, None, None, None]):
            root = build_tree(values)
            self.assertEqual((root.val, root.left.val), (2, 1))
            self.assertIsNone(root.right)
            self.assertIsNone(root.left.left)

    def test_entry_without_parent(self):
        for values in ([None, 1], [None, None], [1, None, None, 2], [1, None, None, None]):
            with self.assertRaises(ValueError):
                build_tree(values)

    def test_bad_values(self):
        for value in ("1", 1.0, True):
            with self.assertRaises(ValueError):
                build_tree([value])


class RingValuesTests(unittest.TestCase):
    def test_counts(self):
        head = tree_to_circular_list(TreeNode(2, TreeNode(1), TreeNode(3)))
        self.assertEqual(ring_values(head, 0), [])
        self.assertEqual(ring_values(head, 3), [1, 2, 3])
        self.assertEqual(ring_values(head, 7), [1, 2, 3, 1, 2, 3, 1])
        self.assertEqual(ring_values(None, 0), [])

    def test_bad_counts(self):
        with self.assertRaises(ValueError):
            ring_values(TreeNode(1), -1)
        with self.assertRaises(ValueError):
            ring_values(None, 1)


class ProgramTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run_program("5\n4 2 5 1 3\n"), "1 2 3 4 5")
        self.assertEqual(run_program("0\n\n"), "")
        self.assertEqual(run_program("1\n7\n"), "7")
        self.assertEqual(run_program("7\n10 -5 null null 0 -2 3"), "-5 -2 0 3 10")
        self.assertEqual(run_program("3\n5 5 5"), "5 5 5")

    def test_empty_tree_spellings(self):
        self.assertEqual(run_program("0"), "")
        self.assertEqual(run_program("1\nnull"), "")

    def test_largest_input_is_a_chain_of_1001_nodes(self):
        entries = ["1001"]
        for value in range(1000, 0, -1):
            entries += [str(value), "null"]
        entries.pop()  # the last missing child may be left out
        self.assertEqual(len(entries), MAX_ENTRIES)
        output = run_program(f"{len(entries)}\n{' '.join(entries)}")
        self.assertEqual(output, " ".join(map(str, range(1, 1002))))

    def test_malformed_inputs(self):
        too_long = f"{MAX_ENTRIES + 1}\n" + "1 " * (MAX_ENTRIES + 1)
        bad = [
            "",
            "-1\n",
            "x\n1",
            "2\n1",
            "1\n1 2",
            "0\n1",
            "1\n1\n1",
            "1\n+1",
            "1\n-",
            "1\n1.5",
            "1\nNone",
            "1\n\u0663",
            "1\n\u00b2",
            "\u0661\n1",
            too_long,
        ]
        for text in bad:
            with self.subTest(text=text[:20]):
                with self.assertRaises(ValueError):
                    run_program(text)

    def test_not_a_search_tree(self):
        for text in ("3\n2 3 1", "5\n4 2 6 1 5"):
            with self.assertRaises(ValueError):
                run_program(text)


class AdversarialTests(RingCase):
    def test_blank_lines_and_line_endings(self):
        for text in ("\n2\n\n2 1\n\n", "2\r\n2 1\r\n", " 2 \n \n  2   1  "):
            with self.subTest(text=text):
                self.assertEqual(run_program(text), "1 2")

    def test_non_ascii_digits_in_the_count_and_the_entries(self):
        for text in ("\uff11\n5", "1\n\uff15", "1\n-\u0967", "1\n--5", "1\nNULL"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_program(text)

    def test_equal_values_on_both_sides_keep_every_node(self):
        for convert in CONVERTERS:
            for kind in ("left", "right", "zigzag"):
                root, ordered = chain(400, kind)
                for node in ordered:
                    node.val = 0
                self.assert_ring(convert(root), ordered)

    def test_smallest_node_has_a_right_subtree(self):
        # The head's right link must change from its child 4 to the node 2.
        for convert in CONVERTERS:
            two, three = TreeNode(2), TreeNode(3)
            four = TreeNode(4, three)
            three.left = two
            one = TreeNode(1, None, four)
            nine = TreeNode(9, one)
            self.assert_ring(convert(nine), [one, two, three, four, nine])


if __name__ == "__main__":
    unittest.main()
