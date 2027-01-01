import random
import sys
import threading
import unittest

from solution import (
    SharedTree,
    NonBlockingTree,
    TreeNode,
    ValueIndex,
    count_in_values,
    count_value,
    count_value_constant_memory,
    count_value_parallel,
    flatten_values,
)


def source_tree():
    return TreeNode(3, TreeNode(1, TreeNode(3), TreeNode(2)),
                    TreeNode(3, None, TreeNode(3)))


def random_tree(rng, size, values):
    """Attach each new node at a random free place."""
    if size == 0:
        return None
    root = TreeNode(rng.choice(values))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        owner, side = free.pop(rng.randrange(len(free)))
        node = TreeNode(rng.choice(values))
        setattr(owner, side, node)
        free += [(node, "left"), (node, "right")]
    return root


def chain(length, side, val=1):
    root = None
    for _ in range(length):
        root = TreeNode(val) if root is None else TreeNode(val, **{side: root})
    return root


def brute(node, x):
    return 0 if node is None else (node.val == x) + brute(node.left, x) + brute(node.right, x)


def shape(node):
    return None if node is None else (id(node), node.val, shape(node.left), shape(node.right))


ALL_COUNTERS = [
    count_value,
    count_value_parallel,
    count_value_constant_memory,
    lambda root, x: count_in_values(flatten_values(root), x),
    lambda root, x: ValueIndex(root).count(x),
    lambda root, x: SharedTree(root).count(x),
    lambda root, x: NonBlockingTree(root).count(x),
]


class CountTests(unittest.TestCase):
    def test_source_example(self):
        for counter in ALL_COUNTERS:
            for x, expected in ((3, 4), (2, 1), (9, 0), (1, 1)):
                self.assertEqual(counter(source_tree(), x), expected)

    def test_empty_and_single(self):
        for counter in ALL_COUNTERS:
            self.assertEqual(counter(None, 1), 0)
            self.assertEqual(counter(TreeNode(0), 0), 1)
            self.assertEqual(counter(TreeNode(-5), 5), 0)

    def test_equal_values_on_both_sides(self):
        # A search tree rule would miss some of these nodes.
        root = TreeNode(5, TreeNode(9, None, TreeNode(5)), TreeNode(1, TreeNode(5)))
        for counter in ALL_COUNTERS:
            self.assertEqual(counter(root, 5), 3)

    def test_deep_chains(self):
        for side in ("left", "right"):
            root = chain(100_000, side)
            for counter in ALL_COUNTERS:
                self.assertEqual(counter(root, 1), 100_000)

    def test_random_against_brute_force(self):
        rng = random.Random(115)
        for _ in range(250):
            root = random_tree(rng, rng.randint(0, 40), range(4))
            for x in range(5):
                expected = brute(root, x)
                for counter in ALL_COUNTERS:
                    self.assertEqual(counter(root, x), expected)


class ParallelTests(unittest.TestCase):
    def test_every_worker_count(self):
        root = random_tree(random.Random(1), 3000, range(3))
        expected = count_value(root, 1)
        self.assertEqual(sum(v == 1 for v in flatten_values(root)), expected)
        for workers in (1, 2, 3, 8):
            self.assertEqual(count_value_parallel(root, 1, workers), expected)

    def test_two_workers_run_at_the_same_time(self):
        caller, seen = threading.get_ident(), threading.local()
        meeting = threading.Barrier(2, timeout=10)

        class Meet:
            def __eq__(self, other):
                # Each worker waits once, until a second worker arrives.
                if threading.get_ident() != caller and not hasattr(seen, "met"):
                    seen.met = True
                    meeting.wait()
                return True

        root = random_tree(random.Random(4), 2000, range(3))
        self.assertEqual(count_value_parallel(root, Meet(), 2), 2000)

    def test_bad_worker_count(self):
        for bad in (0, -1, 1.5, True, None):
            with self.assertRaises(ValueError):
                count_value_parallel(None, 1, bad)


class ConstantMemoryTests(unittest.TestCase):
    def test_links_are_restored(self):
        rng = random.Random(2)
        for _ in range(150):
            root = random_tree(rng, rng.randint(0, 30), range(3))
            before = shape(root)
            count_value_constant_memory(root, 1)
            self.assertEqual(shape(root), before)


class FlatTests(unittest.TestCase):
    def test_every_node_once(self):
        self.assertEqual(sorted(flatten_values(source_tree())), [1, 2, 3, 3, 3, 3])
        self.assertEqual(flatten_values(None), [])
        self.assertEqual(count_in_values([], 1), 0)


class IndexTests(unittest.TestCase):
    def test_changes(self):
        index = ValueIndex(source_tree())
        index.added(9)
        index.removed(3)
        index.removed(2)
        self.assertEqual([index.count(x) for x in (1, 2, 3, 9)], [1, 0, 3, 1])
        for missing in (2, 77):
            with self.assertRaises(ValueError):
                index.removed(missing)
            self.assertEqual(index.count(missing), 0)

    def test_index_does_not_see_silent_changes(self):
        root = source_tree()
        index = ValueIndex(root)
        root.val = 2
        self.assertEqual(index.count(3), 4)


class Pause:
    """Equal to one value, and stops at a chosen comparison until released."""

    def __init__(self, val, stop_at):
        self.val, self.left_to_stop = val, stop_at
        self.reached, self.release = threading.Event(), threading.Event()

    def __eq__(self, other):
        self.left_to_stop -= 1
        if self.left_to_stop == 0:
            self.reached.set()
            self.release.wait(10)
        return self.val == other

    __hash__ = None


class SharedTreeTests(unittest.TestCase):
    def test_changes(self):
        for kind in (SharedTree, NonBlockingTree):
            with self.subTest(kind=kind.__name__):
                tree = kind()
                self.assertEqual(tree.count(5), 0)
                tree.update([("", 5), ("L", 5), ("LR", 7)])
                self.assertEqual((tree.count(5), tree.count(7)), (2, 1))
                tree.update([("L", 7)])  # a new value keeps the children
                self.assertEqual((tree.count(5), tree.count(7)), (1, 2))
                tree.update([])
                self.assertEqual((tree.count(5), tree.count(7)), (1, 2))

    def test_bad_change_leaves_the_tree_alone(self):
        for kind in (SharedTree, NonBlockingTree):
            for bad in ("RL", "LLL", "X", "l", None, 3):
                with self.subTest(kind=kind.__name__, bad=bad):
                    tree = kind(TreeNode(1, TreeNode(1)))
                    with self.assertRaises(ValueError):
                        tree.update([("", 2), ("L", 2), ("LR", 2), ("", 3), (bad, 2)])
                    self.assertEqual([tree.count(v) for v in (1, 2, 3)], [2, 0, 0])

    def test_empty_tree_needs_a_root_first(self):
        for kind in (SharedTree, NonBlockingTree):
            tree = kind()
            with self.assertRaises(ValueError):
                tree.update([("L", 1)])
            self.assertEqual(tree.count(1), 0)

    def test_caller_keeps_its_own_tree(self):
        for kind in (SharedTree, NonBlockingTree):
            root = source_tree()
            tree = kind(root)
            root.val = 9
            tree.update([("L", 9)])
            self.assertEqual((tree.count(3), tree.count(9)), (4, 1))
            self.assertEqual(root.left.val, 1)

    def test_random_changes_give_the_same_tree(self):
        rng = random.Random(3)
        for _ in range(60):
            model = {}
            trees = [SharedTree(), NonBlockingTree()]
            for _ in range(25):
                path = "".join(rng.choice("LR") for _ in range(rng.randint(0, 4)))
                val = rng.randrange(3)
                fits = path == "" or path[:-1] in model
                for tree in trees:
                    if fits:
                        tree.update([(path, val)])
                    else:
                        with self.assertRaises(ValueError):
                            tree.update([(path, val)])
                if fits:
                    model[path] = val
                for x in range(3):
                    expected = sum(v == x for v in model.values())
                    self.assertEqual([tree.count(x) for tree in trees], [expected] * 2)

    def start_paused_count(self, tree):
        """Count 7 in another thread, and stop it at the second node."""
        pause, result = Pause(7, stop_at=2), []
        reader = threading.Thread(target=lambda: result.append(tree.count(pause)), daemon=True)
        reader.start()
        self.assertTrue(pause.reached.wait(10))
        return pause, reader, result

    def test_locked_update_waits_for_a_running_count(self):
        # One step moves the 7 between the children, so every count is 1.
        for values, step in (((7, 0), [("L", 0), ("R", 7)]), ((0, 7), [("L", 7), ("R", 0)])):
            tree = SharedTree(TreeNode(1, TreeNode(values[0]), TreeNode(values[1])))
            pause, reader, result = self.start_paused_count(tree)
            done = threading.Event()
            writer = threading.Thread(target=lambda: (tree.update(step), done.set()), daemon=True)
            writer.start()
            self.assertFalse(done.wait(0.05))
            pause.release.set()
            reader.join(10)
            self.assertTrue(done.wait(10))
            self.assertEqual(result, [1])
            self.assertEqual(tree.count(7), 1)

    def test_locked_update_waits_for_every_running_count(self):
        tree = SharedTree(TreeNode(1, TreeNode(7), TreeNode(0)))
        first, first_reader, first_result = self.start_paused_count(tree)
        second, second_reader, second_result = self.start_paused_count(tree)
        done = threading.Event()
        writer = threading.Thread(
            target=lambda: (tree.update([("L", 0), ("R", 7), ("", 7)]), done.set()), daemon=True)
        writer.start()
        first.release.set()
        first_reader.join(10)
        self.assertFalse(done.wait(0.05))
        second.release.set()
        second_reader.join(10)
        self.assertTrue(done.wait(10))
        self.assertEqual((first_result, second_result, tree.count(7)), ([1], [1], 2))

    def test_snapshot_update_does_not_wait(self):
        for values, step, later in (((7, 0), [("L", 0)], 0), ((0, 7), [("R", 0)], 0),
                                    ((7, 0), [("L", 0), ("R", 7)], 1),
                                    ((0, 7), [("L", 7), ("R", 0)], 1)):
            tree = NonBlockingTree(TreeNode(1, TreeNode(values[0]), TreeNode(values[1])))
            pause, reader, result = self.start_paused_count(tree)
            tree.update(step)  # finishes while the other count is stopped
            self.assertEqual(tree.count(7), later)
            pause.release.set()
            reader.join(10)
            self.assertEqual(result, [1])

    def test_two_counts_run_together(self):
        for kind in (SharedTree, NonBlockingTree):
            meeting = threading.Barrier(2, timeout=10)

            class Meet:
                def __eq__(self, other):
                    meeting.wait()
                    return True

            tree, result = kind(TreeNode(1)), []
            readers = [threading.Thread(target=lambda: result.append(tree.count(Meet())),
                                        daemon=True) for _ in range(2)]
            for reader in readers:
                reader.start()
            for reader in readers:
                reader.join(20)
            self.assertEqual(result, [1, 1])

    def test_many_threads(self):
        for kind in (SharedTree, NonBlockingTree):
            tree = kind(TreeNode(1, TreeNode(7), TreeNode(0)))
            finished, wrong = threading.Event(), []

            def read():
                while not finished.is_set():
                    if tree.count(7) != 1:
                        wrong.append("torn count")
                        return

            def write():
                for i in range(150):
                    tree.update([("L", 7 * (i % 2)), ("R", 7 * (1 - i % 2))])

            readers = [threading.Thread(target=read, daemon=True) for _ in range(3)]
            writer = threading.Thread(target=write, daemon=True)
            for thread in [*readers, writer]:
                thread.start()
            writer.join(20)
            self.assertFalse(writer.is_alive())
            finished.set()
            for reader in readers:
                reader.join(20)
            self.assertEqual(wrong, [])

    def test_writers_do_not_lose_changes(self):
        # Frequent thread switches make a lost change very likely without a lock.
        interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for kind in (SharedTree, NonBlockingTree):
                tree = kind(TreeNode(0, TreeNode(0), TreeNode(0)))

                def build(side):
                    for depth in range(1, 150):
                        tree.update([(side + "L" * depth, 7)])

                writers = [threading.Thread(target=build, args=(s,), daemon=True) for s in "LR"]
                for writer in writers:
                    writer.start()
                for writer in writers:
                    writer.join(20)
                self.assertEqual(tree.count(7), 2 * 149)
        finally:
            sys.setswitchinterval(interval)


class AdversarialTests(unittest.TestCase):
    def test_zigzag_chain(self):
        # The chain turns at every node, and each node on the way has one leaf.
        size = 5000
        root = None
        for i in range(size):
            leaf = TreeNode(7)
            root = TreeNode(i % 2, root, leaf) if i % 2 else TreeNode(i % 2, leaf, root)
        for counter in ALL_COUNTERS:
            self.assertEqual([counter(root, x) for x in (0, 1, 7)], [size // 2, size // 2, size])

    def test_running_count_ignores_several_later_updates(self):
        tree = NonBlockingTree(TreeNode(1, TreeNode(7), TreeNode(7)))
        pause = Pause(7, stop_at=2)
        result = []
        reader = threading.Thread(target=lambda: result.append(tree.count(pause)), daemon=True)
        reader.start()
        self.assertTrue(pause.reached.wait(10))
        # These updates add nodes below both children, change both and replace the root value.
        tree.update([("LL", 7), ("RR", 7)])
        tree.update([("L", 0), ("R", 0)])
        tree.update([("", 7)])
        self.assertEqual(tree.count(7), 3)
        pause.release.set()
        reader.join(10)
        self.assertEqual(result, [2])


if __name__ == "__main__":
    unittest.main()
