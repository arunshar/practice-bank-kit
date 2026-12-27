"""Tests for m017. The helpers in this file build every tree."""
import random
import unittest

from solution import FixedTreeRanges, TreeNode, range_average, range_sum


def t(val, left=None, right=None):
    return TreeNode(val, left, right)


def source_tree():
    """The tree [10, 5, 15, 3, 7, null, 18]."""
    return t(10, t(5, t(3), t(7)), t(15, None, t(18)))


class CountingNode(TreeNode):
    """A node that records its own id whenever its value is read."""

    reads = set()

    @property
    def val(self):
        CountingNode.reads.add(id(self))
        return self._val

    @val.setter
    def val(self, value):
        self._val = value


def balanced(values, make=TreeNode):
    """Build a tree of minimum height from sorted values."""
    if not values:
        return None
    mid = len(values) // 2
    return make(values[mid], balanced(values[:mid], make), balanced(values[mid + 1:], make))


def insert_all(values):
    """Build a search tree by inserting distinct values in the given order."""
    root = None
    for value in values:
        if root is None:
            root = t(value)
            continue
        node = root
        while True:
            side = "left" if value < node.val else "right"
            child = getattr(node, side)
            if child is None:
                setattr(node, side, t(value))
                break
            node = child
    return root


def chain(values, side):
    """Build a tree in which each node hangs on the same side of the one before it."""
    root = node = t(values[0])
    for value in values[1:]:
        child = t(value)
        setattr(node, side, child)
        node = child
    return root


class Base(unittest.TestCase):
    def check(self, root, low, high, total, average):
        """Check the one-shot functions and the repeated-query class together."""
        with self.subTest(low=low, high=high):
            self.assertEqual(range_sum(root, low, high), total)
            self.assertEqual(range_average(root, low, high), average)
            ranges = FixedTreeRanges(root)
            self.assertEqual(ranges.range_sum(low, high), total)
            self.assertEqual(ranges.range_average(low, high), average)


class Examples(Base):
    def test_source_example(self):
        self.assertEqual(range_sum(source_tree(), 7, 15), 32)

    def test_source_tree_average(self):
        self.assertEqual(range_average(source_tree(), 7, 15), 32 / 3)

    def test_table(self):
        root = source_tree()
        self.check(root, 7, 15, 32, 32 / 3)
        self.check(root, 0, 100, 58, 58 / 6)
        self.check(root, 3, 3, 3, 3.0)
        self.check(root, 6, 14, 17, 8.5)
        self.check(root, 8, 9, 0, None)
        self.check(root, 15, 7, 0, None)
        self.check(t(0), 0, 0, 0, 0.0)


class Edges(Base):
    def test_empty_tree(self):
        self.check(None, 0, 10, 0, None)

    def test_both_ends_are_inclusive(self):
        root = source_tree()
        self.check(root, 5, 10, 22, 22 / 3)
        self.check(root, 6, 9, 7, 7.0)
        self.check(root, 3, 18, 58, 58 / 6)
        self.check(root, 4, 17, 37, 37 / 4)

    def test_range_outside_all_values(self):
        root = source_tree()
        self.check(root, -5, 2, 0, None)
        self.check(root, 19, 99, 0, None)

    def test_reversed_range_around_values(self):
        root = source_tree()
        self.check(root, 100, 0, 0, None)
        self.check(root, 11, 10, 0, None)

    def test_zero_in_range_is_not_an_empty_range(self):
        root = t(0, None, t(5))
        self.check(root, 0, 4, 0, 0.0)
        self.check(root, 1, 4, 0, None)

    def test_negative_values(self):
        root = t(-2, t(-7), t(4, t(0)))
        self.check(root, -7, -2, -9, -4.5)
        self.check(root, -2, 4, 2, 2 / 3)

    def test_in_range_node_below_out_of_range_node(self):
        self.check(t(1, None, t(20, t(10, t(5), t(12)))), 5, 12, 27, 9.0)

    def test_average_is_a_float(self):
        self.assertIsInstance(range_average(source_tree(), 5, 5), float)
        self.assertIsInstance(FixedTreeRanges(source_tree()).range_average(5, 5), float)

    def test_deep_chains(self):
        n = 20_000
        total = 100 * (9_900 + 9_999) // 2
        self.check(chain(range(n), "right"), 9_900, 9_999, total, total / 100)
        self.check(chain(range(n - 1, -1, -1), "left"), 9_900, 9_999, total, total / 100)
        everything = n * (n - 1) // 2
        self.check(chain(range(n), "right"), 0, n, everything, everything / n)

    def test_largest_reported_sum(self):
        values = list(range(80_001, 100_001))
        self.check(balanced(values), 0, 100_000, 1_800_010_000, 90_000.5)


class NodesRead(unittest.TestCase):
    def test_narrow_range_reads_few_nodes(self):
        height = 12
        size = 2 ** height - 1
        root = balanced(list(range(size)), CountingNode)
        for function in (range_sum, range_average):
            for low, high in ((0, 3), (2000, 2010), (size - 4, size), (-9, -1), (size, size + 9)):
                with self.subTest(function=function.__name__, low=low, high=high):
                    inside = max(0, min(high, size - 1) - max(low, 0) + 1)
                    CountingNode.reads.clear()
                    function(root, low, high)
                    self.assertLessEqual(len(CountingNode.reads), 2 * (inside + 2 * height))

    def test_out_of_range_nodes_lie_on_two_paths(self):
        height = 9
        size = 2 ** height - 1
        root = balanced(list(range(size)), CountingNode)
        for low in range(0, size, 7):
            for high in (low, low + 1, low + 40, size):
                inside = min(high, size - 1) - low + 1
                CountingNode.reads.clear()
                range_sum(root, low, high)
                self.assertLessEqual(len(CountingNode.reads), inside + 2 * height, (low, high))

    def test_deep_zigzag(self):
        # The nodes are 0, n-1, 1, n-2, ... and each one turns the other way.
        n = 20_000
        root = node = t(0)
        low, high = 1, n - 1
        go_right = True
        while low <= high:
            if go_right:
                child = t(high)
                node.right = child
                high -= 1
            else:
                child = t(low)
                node.left = child
                low += 1
            go_right = not go_right
            node = child
        self.assertEqual(range_sum(root, 9_999, 10_001), 30_000)
        self.assertEqual(range_average(root, 9_999, 10_001), 10_000.0)
        self.assertEqual(FixedTreeRanges(root).range_sum(9_999, 10_001), 30_000)


class RepeatedQueries(unittest.TestCase):
    def test_queries_do_not_touch_the_tree(self):
        ranges = FixedTreeRanges(balanced(list(range(100)), CountingNode))
        CountingNode.reads.clear()
        self.assertEqual(ranges.range_sum(10, 12), 33)
        self.assertEqual(ranges.range_average(10, 12), 11.0)
        self.assertEqual(CountingNode.reads, set())

    def test_later_edits_are_not_seen(self):
        root = source_tree()
        ranges = FixedTreeRanges(root)
        root.right.right.val = 40
        self.assertEqual(ranges.range_sum(16, 50), 18)

    def test_bad_trees_are_rejected(self):
        bad = {
            "left child too large": t(5, t(6)),
            "right child too small": t(5, None, t(4)),
            "deep violation": t(10, t(5, None, t(12)), t(15)),
            "duplicate": t(5, t(5)),
        }
        for name, root in bad.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    FixedTreeRanges(root)


class Randomized(Base):
    def test_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(400):
            values = rng.sample(range(-30, 31), rng.randint(0, 25))
            root = insert_all(values)
            ranges = FixedTreeRanges(root)
            for _ in range(12):
                low, high = rng.randint(-33, 33), rng.randint(-33, 33)
                inside = [v for v in values if low <= v <= high]
                total = sum(inside)
                average = total / len(inside) if inside else None
                message = f"values={values} low={low} high={high}"
                self.assertEqual(range_sum(root, low, high), total, message)
                self.assertEqual(range_average(root, low, high), average, message)
                self.assertEqual(ranges.range_sum(low, high), total, message)
                self.assertEqual(ranges.range_average(low, high), average, message)


if __name__ == "__main__":
    unittest.main()
