"""Tests for b033. Run with: practicebank test b033 --target solution"""
import itertools
import random
import signal
import unittest

from solution import (
    TreeNode,
    build_forest,
    create_binary_tree,
    create_binary_tree_checked,
    tree_to_records,
)

BUILDERS = (create_binary_tree, create_binary_tree_checked)

TOP_DOWN = [[7, 3, 1], [7, 9, 0], [9, 8, 1], [3, 5, 0]]
ROOT_LAST = [[3, 5, 0], [9, 8, 1], [7, 9, 0], [7, 3, 1]]
EXAMPLE_TREE = (7, (3, None, (5, None, None)), (9, (8, None, None), None))


def spec_of(node):
    """Turn a small tree into nested (value, left, right) tuples."""
    return None if node is None else (node.val, spec_of(node.left), spec_of(node.right))


def tree(spec):
    """Build a tree from nested (value, left, right) tuples."""
    return None if spec is None else TreeNode(spec[0], tree(spec[1]), tree(spec[2]))


def all_values(records):
    return {value for parent, child, _ in records for value in (parent, child)}


def brute_spec(records, value):
    """Rescan every record to find the children of each node. This takes O(n^2) time."""
    left = right = None
    for parent, child, is_left in records:
        if parent == value:
            if is_left:
                left = brute_spec(records, child)
            else:
                right = brute_spec(records, child)
    return (value, left, right)


def brute_roots(records):
    """List the values that no record names as a child, in order of first appearance."""
    ordered = [value for parent, child, _ in records for value in (parent, child)]
    roots = []
    for value in ordered:
        if value not in roots and all(child != value for _, child, _ in records):
            roots.append(value)
    return roots


def is_forest(records):
    """Check validity through undirected components, which the solution does not use."""
    if len({child for _, child, _ in records}) != len(records):
        return False
    if len({(parent, bool(side)) for parent, _, side in records}) != len(records):
        return False
    label = {value: value for value in all_values(records)}
    for parent, child, _ in records:
        old, new = label[child], label[parent]
        if old == new:
            return False  # this edge closes a loop
        label = {value: new if name == old else name for value, name in label.items()}
    return True


def random_records(rng, node_count):
    """Hang each new node from a random free slot, then shuffle the records."""
    values = rng.sample(range(-60, 61), node_count)
    free = [(values[0], 1), (values[0], 0)]
    records = []
    for value in values[1:]:
        parent, side = free.pop(rng.randrange(len(free)))
        records.append((parent, value, side))
        free += [(value, 1), (value, 0)]
    rng.shuffle(records)
    return records


class TimedTestCase(unittest.TestCase):
    """Fail after five seconds, because a missed cycle can make a tree walk run forever."""

    def setUp(self):
        if hasattr(signal, "SIGALRM"):  # Windows has no SIGALRM, so tests run unlimited there
            def stop(signum, frame):
                raise TimeoutError("the test ran for five seconds, so look for an endless loop")

            previous = signal.signal(signal.SIGALRM, stop)
            self.addCleanup(signal.signal, signal.SIGALRM, previous)
            self.addCleanup(signal.alarm, 0)
            signal.alarm(5)


class TestBase(TimedTestCase):
    def check(self, records, expected):
        for build in BUILDERS:
            with self.subTest(build=build.__name__, records=records):
                self.assertEqual(spec_of(build(records)), expected)

    def test_records_from_the_top_down(self):
        self.check(TOP_DOWN, EXAMPLE_TREE)

    def test_root_in_the_last_records(self):
        self.check(ROOT_LAST, EXAMPLE_TREE)

    def test_every_order_gives_the_same_tree(self):
        for order in itertools.permutations(TOP_DOWN):
            self.check(list(order), EXAMPLE_TREE)

    def test_chain(self):
        self.check([[3, 4, 1], [1, 2, 1], [2, 3, 0]],
                   (1, (2, None, (3, (4, None, None), None)), None))

    def test_one_record_with_zero_and_negative_values(self):
        self.check([[0, -5, 0]], (0, None, (-5, None, None)))
        self.check([[-5, 0, 1]], (-5, (0, None, None), None))

    def test_no_records(self):
        for build in BUILDERS:
            self.assertIsNone(build([]))

    def test_boolean_flags(self):
        self.check([(1, 2, True), (1, 3, False)], (1, (2, None, None), (3, None, None)))

    def test_bad_flags_are_rejected(self):
        for build in (*BUILDERS, build_forest):
            for flag in (2, -1, None, "left", "right", ""):
                with self.subTest(build=build.__name__, flag=flag):
                    with self.assertRaises(ValueError):
                        build([(1, 2, flag)])

    def test_wrong_record_length_is_rejected(self):
        for build in (*BUILDERS, build_forest):
            for record in ((), (1, 2), (1, 2, 1, 0)):
                with self.subTest(build=build.__name__, record=record):
                    with self.assertRaises(ValueError):
                        build([record])

    def test_base_rejects_zero_or_two_roots(self):
        for records in ([[1, 2, 1], [2, 1, 1]], [[1, 2, 1], [3, 4, 1]]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                create_binary_tree(records)

    def test_input_is_unchanged_and_nodes_are_new(self):
        for build in BUILDERS:
            records = [list(record) for record in TOP_DOWN]
            first, second = build(records), build(records)
            self.assertEqual(records, TOP_DOWN)
            self.assertIsNot(first, second)
            self.assertIsNot(first.left, second.left)

    def test_deep_chain(self):
        size = 100_000
        records = [(i, i + 1, i % 2) for i in range(size)]
        random.Random(33).shuffle(records)
        for build in BUILDERS:
            with self.subTest(build=build.__name__):
                node = build(records)
                for i in range(size):
                    self.assertEqual(node.val, i)
                    child, other = (node.left, node.right) if i % 2 else (node.right, node.left)
                    self.assertIsNone(other)
                    node = child
                self.assertEqual((node.val, node.left, node.right), (size, None, None))

    def test_random_trees_match_brute_force(self):
        rng = random.Random(2196)
        for _ in range(1500):
            records = random_records(rng, rng.randint(2, 14))
            (root,) = brute_roots(records)
            self.check(records, brute_spec(records, root))


class TestChecked(TimedTestCase):
    def test_invalid_records(self):
        cases = {
            "two parents": [[1, 3, 1], [2, 3, 1]],
            "two parents under one root": [[1, 2, 1], [1, 3, 0], [2, 4, 1], [3, 4, 1]],
            "two left children": [[1, 2, 1], [1, 3, 1]],
            "two right children": [[1, 2, 0], [1, 3, 0]],
            "same child on both sides": [[1, 2, 1], [1, 2, 0]],
            "exact copy": [[1, 2, 1], [1, 2, 1]],
            "two roots": [[1, 2, 1], [3, 4, 1]],
            "cycle without a root": [[1, 2, 1], [2, 1, 1]],
            "node is its own child": [[1, 1, 1]],
            "root and a separate cycle": [[1, 2, 1], [3, 4, 1], [4, 3, 1]],
            "root and a separate self loop": [[1, 2, 1], [3, 3, 0]],
            "cycle with a tail": [[1, 2, 1], [3, 4, 1], [4, 3, 1], [4, 5, 0]],
        }
        for name, records in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                create_binary_tree_checked(records)

    def test_every_short_record_list(self):
        """Try every list of up to three records over four values."""
        values = (-1, 0, 1, 2)
        every_record = list(itertools.product(values, values, (0, 1)))
        for length in range(4):
            for records in itertools.product(every_record, repeat=length):
                if not is_forest(records):
                    self.assertRaises(ValueError, build_forest, records)
                    self.assertRaises(ValueError, create_binary_tree_checked, records)
                    continue
                roots = brute_roots(records)
                expected = [brute_spec(records, root) for root in roots]
                self.assertEqual([spec_of(r) for r in build_forest(records)], expected)
                if len(roots) > 1:
                    self.assertRaises(ValueError, create_binary_tree_checked, records)
                else:
                    self.assertEqual(spec_of(create_binary_tree_checked(records)),
                                     expected[0] if expected else None)

    def test_long_cycle_beside_a_small_tree(self):
        """The cycle has no root, so counting roots cannot find it."""
        size = 50_000
        cycle = [(i, (i + 1) % size, i % 2) for i in range(size)]
        for records in ([(-1, -2, 1)] + cycle, cycle + [(-1, -2, 1)]):
            for build in (build_forest, create_binary_tree_checked):
                with self.subTest(build=build.__name__), self.assertRaises(ValueError):
                    build(records)

    def test_one_corrupted_record_in_a_valid_tree(self):
        """Point one record at another child. The independent checker decides the outcome."""
        rng = random.Random(21960)
        accepted = rejected = 0
        for _ in range(2000):
            records = random_records(rng, rng.randint(3, 10))
            at = rng.randrange(len(records))
            parent, _, side = records[at]
            records[at] = (parent, rng.choice(sorted(all_values(records))), side)
            roots = brute_roots(records)
            if is_forest(records) and len(roots) == 1:
                accepted += 1
                self.assertEqual(spec_of(create_binary_tree_checked(records)),
                                 brute_spec(records, roots[0]))
            else:
                rejected += 1
                with self.assertRaises(ValueError):
                    create_binary_tree_checked(records)
        self.assertGreater(min(accepted, rejected), 100)


class TestForest(TimedTestCase):
    def test_example_and_root_order(self):
        roots = build_forest([[4, 6, 0], [1, 2, 1], [2, 3, 1]])
        self.assertEqual([spec_of(root) for root in roots], [
            (4, None, (6, None, None)),
            (1, (2, (3, None, None), None), None),
        ])

    def test_empty_and_one_tree(self):
        self.assertEqual(build_forest([]), [])
        self.assertEqual([spec_of(root) for root in build_forest(ROOT_LAST)], [EXAMPLE_TREE])

    def test_cycle_beside_a_tree(self):
        with self.assertRaises(ValueError):
            build_forest([[1, 2, 1], [3, 4, 1], [4, 3, 1]])

    def test_random_forests_match_brute_force(self):
        rng = random.Random(330)
        for _ in range(600):
            records = random_records(rng, rng.randint(3, 14))
            for _ in range(rng.randint(0, 3)):
                if len(records) > 1:
                    records.pop()  # removing an edge splits a tree or drops a leaf
            expected = [brute_spec(records, root) for root in brute_roots(records)]
            self.assertEqual([spec_of(root) for root in build_forest(records)], expected)


class TestTreeToRecords(TimedTestCase):
    def test_example(self):
        self.assertEqual(tree_to_records(tree(EXAMPLE_TREE)),
                         [(7, 3, 1), (7, 9, 0), (3, 5, 0), (9, 8, 1)])

    def test_empty_tree(self):
        self.assertEqual(tree_to_records(None), [])

    def test_single_node_is_rejected(self):
        with self.assertRaises(ValueError):
            tree_to_records(TreeNode(1))

    def test_repeated_value_is_rejected(self):
        for spec in ((1, (1, None, None), None),
                     (1, (2, None, None), (2, None, None))):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                tree_to_records(tree(spec))

    def test_round_trip(self):
        rng = random.Random(3300)
        for _ in range(500):
            records = random_records(rng, rng.randint(2, 14))
            (root,) = brute_roots(records)
            spec = brute_spec(records, root)
            back = tree_to_records(tree(spec))
            self.assertEqual(sorted(back), sorted(records))
            self.assertEqual(spec_of(create_binary_tree(back)), spec)

    def test_deep_chain(self):
        root = node = TreeNode(0)
        for i in range(1, 50_001):
            node.right = TreeNode(i)
            node = node.right
        self.assertEqual(tree_to_records(root), [(i, i + 1, 0) for i in range(50_000)])


if __name__ == "__main__":
    unittest.main()
