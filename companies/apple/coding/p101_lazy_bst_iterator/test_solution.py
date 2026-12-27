import random
import threading
import tracemalloc
import unittest

from solution import (
    BSTIterator,
    DescendingBSTIterator,
    PeekingBSTIterator,
    ThreadSafeBSTIterator,
)

ALL_CLASSES = (BSTIterator, PeekingBSTIterator, DescendingBSTIterator, ThreadSafeBSTIterator)


class Node:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right


def from_levels(values):
    """Build a tree from a level-order list in which None marks a missing child."""
    if not values:
        return None
    root = Node(values[0])
    queue, i = [root], 1
    for node in queue:
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = Node(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def balanced(lo, hi):
    if lo > hi:
        return None
    mid = (lo + hi) // 2
    return Node(mid, balanced(lo, mid - 1), balanced(mid + 1, hi))


def chain(n, side):
    """A chain of n nodes holding 0..n-1 in search tree order."""
    root = None
    for v in (range(n) if side == "left" else range(n - 1, -1, -1)):
        root = Node(v, left=root) if side == "left" else Node(v, right=root)
    return root


def brute_inorder(node):
    if node is None:
        return []
    return brute_inorder(node.left) + [node.val] + brute_inorder(node.right)


def drain(it):
    out = []
    while it.hasNext():
        out.append(it.next())
    return out


class Watched:
    """A node that records which nodes had a child link read."""

    def __init__(self, val, left, right, log):
        self.val, self._left, self._right, self._log = val, left, right, log

    @property
    def left(self):
        self._log.add(self.val)
        return self._left

    @property
    def right(self):
        self._log.add(self.val)
        return self._right


def watched(lo, hi, log):
    if lo > hi:
        return None
    mid = (lo + hi) // 2
    return Watched(mid, watched(lo, mid - 1, log), watched(mid + 1, hi, log), log)


class Gated:
    """A node whose child links can be made to wait, to hold a caller inside next()."""

    def __init__(self, val, right=None):
        self.val, self._right = val, right
        self.armed = False
        self.entered, self.release = threading.Event(), threading.Event()

    left = None

    @property
    def right(self):
        if self.armed:
            self.armed = False
            self.entered.set()
            self.release.wait(2)
        return self._right


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        it = BSTIterator(from_levels([7, 3, 15, None, None, 9, 20]))
        got = [it.next(), it.next(), it.hasNext(), it.next(), it.hasNext(),
               it.next(), it.hasNext(), it.next(), it.hasNext()]
        self.assertEqual(got, [3, 7, True, 9, True, 15, True, 20, False])

    def test_own_examples(self):
        it = BSTIterator(from_levels([5]))
        self.assertEqual((it.hasNext(), it.next(), it.hasNext()), (True, 5, False))
        it = BSTIterator(from_levels([3, 2, None, 1]))
        self.assertEqual((it.next(), it.next(), it.next(), it.hasNext()), (1, 2, 3, False))


class EdgeTests(unittest.TestCase):
    def test_empty_tree(self):
        for cls in ALL_CLASSES:
            it = cls(None)
            self.assertFalse(it.hasNext())
            with self.assertRaises(StopIteration):
                it.next()
        with self.assertRaises(StopIteration):
            PeekingBSTIterator(None).peek()
        self.assertIsNone(ThreadSafeBSTIterator(None).try_next())

    def test_past_the_end_stays_at_the_end(self):
        for cls in ALL_CLASSES:
            it = cls(Node(1))
            self.assertEqual(it.next(), 1)
            for _ in range(2):
                with self.assertRaises(StopIteration):
                    it.next()
                self.assertFalse(it.hasNext())

    def test_zero_value_is_a_value(self):
        it = ThreadSafeBSTIterator(Node(0))
        self.assertEqual((it.try_next(), it.try_next()), (0, None))

    def test_repeated_values(self):
        tree = Node(2, Node(2), Node(2))
        for cls in ALL_CLASSES:
            self.assertEqual(drain(cls(tree)), [2, 2, 2])

    def test_deep_chains(self):
        n = 100_000
        for side in ("left", "right"):
            tree = chain(n, side)
            self.assertEqual(drain(BSTIterator(tree)), list(range(n)))
            self.assertEqual(drain(DescendingBSTIterator(tree)), list(range(n - 1, -1, -1)))

    def test_has_next_does_not_move(self):
        it = BSTIterator(from_levels([2, 1, 3]))
        self.assertTrue(it.hasNext() and it.hasNext())
        self.assertEqual(it.next(), 1)

    def test_iterators_do_not_share_state_or_change_the_tree(self):
        tree = balanced(1, 7)
        first, second = BSTIterator(tree), BSTIterator(tree)
        self.assertEqual([first.next(), first.next(), first.next()], [1, 2, 3])
        self.assertEqual(second.next(), 1)
        self.assertEqual(first.next(), 4)
        self.assertEqual(drain(second), [2, 3, 4, 5, 6, 7])
        self.assertEqual(brute_inorder(tree), [1, 2, 3, 4, 5, 6, 7])


class CostTests(unittest.TestCase):
    HEIGHT = 10

    def test_reads_only_what_it_needs(self):
        for cls in (BSTIterator, DescendingBSTIterator):
            log = set()
            it = cls(watched(0, 2 ** self.HEIGHT - 2, log))
            self.assertLessEqual(len(log), self.HEIGHT)
            for _ in range(20):
                it.next()
            self.assertLessEqual(len(log), 20 + self.HEIGHT)

    def test_extra_memory_does_not_grow_with_the_node_count(self):
        tree = balanced(0, 2 ** 14 - 2)
        tracemalloc.start()
        try:
            it = BSTIterator(tree)
            while it.hasNext():
                it.next()
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 20_000)


class ThreadTests(unittest.TestCase):
    def run_second_caller_during_first(self, method):
        root = Gated(1, right=Gated(2))
        it = ThreadSafeBSTIterator(root)
        root.armed = True
        results = {}

        def call(name):
            results[name] = getattr(it, method)()

        first = threading.Thread(target=call, args=("first",), daemon=True)
        second = threading.Thread(target=call, args=("second",), daemon=True)
        first.start()
        self.assertTrue(root.entered.wait(2))
        second.start()
        second.join(0.1)
        waited = second.is_alive()
        root.release.set()
        first.join(2)
        second.join(2)
        self.assertTrue(waited, "the second caller did not wait for the first")
        return results

    def test_next_is_exclusive(self):
        self.assertEqual(self.run_second_caller_during_first("next"), {"first": 1, "second": 2})

    def test_try_next_is_exclusive(self):
        self.assertEqual(self.run_second_caller_during_first("try_next"), {"first": 1, "second": 2})

    def test_has_next_waits_for_a_running_next(self):
        root = Gated(1, right=Gated(2))
        it = ThreadSafeBSTIterator(root)
        root.armed = True
        seen = []
        first = threading.Thread(target=it.next, daemon=True)
        second = threading.Thread(target=lambda: seen.append(it.hasNext()), daemon=True)
        first.start()
        self.assertTrue(root.entered.wait(2))
        second.start()
        second.join(0.1)
        waited = second.is_alive()
        root.release.set()
        first.join(2)
        second.join(2)
        self.assertTrue(waited)
        self.assertEqual(seen, [True])

    def test_many_threads_take_each_value_once(self):
        it = ThreadSafeBSTIterator(balanced(0, 4999))
        taken = [[] for _ in range(8)]

        def work(mine):
            while (value := it.try_next()) is not None:
                mine.append(value)

        threads = [threading.Thread(target=work, args=(m,)) for m in taken]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for mine in taken:
            self.assertEqual(mine, sorted(mine))
        self.assertEqual(sorted(v for mine in taken for v in mine), list(range(5000)))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(101)
        for _ in range(500):
            root = None
            for _ in range(rng.randint(0, 25)):
                value = rng.randint(0, 15)
                if root is None:
                    root = Node(value)
                    continue
                node = root
                while True:
                    side = "left" if value < node.val else "right"
                    if getattr(node, side) is None:
                        setattr(node, side, Node(value))
                        break
                    node = getattr(node, side)
            expected = brute_inorder(root)
            self.assertEqual(drain(BSTIterator(root)), expected)
            self.assertEqual(drain(DescendingBSTIterator(root)), expected[::-1])
            self.assertEqual(drain(ThreadSafeBSTIterator(root)), expected)

            it, at = PeekingBSTIterator(root), 0
            for _ in range(60):
                op = rng.choice(("next", "peek", "hasNext"))
                if op == "hasNext":
                    self.assertEqual(it.hasNext(), at < len(expected))
                elif at >= len(expected):
                    with self.assertRaises(StopIteration):
                        getattr(it, op)()
                else:
                    self.assertEqual(getattr(it, op)(), expected[at])
                    at += op == "next"


class AdversarialTests(unittest.TestCase):
    def test_deep_zigzag(self):
        # Sides alternate on the way down, so a walk that handles one side only fails.
        n = 100_000
        root, lo, hi, spans = None, 0, n - 1, []
        while lo <= hi:
            left_turn = len(spans) % 2 == 0
            spans.append((hi if left_turn else lo))
            lo, hi = (lo, hi - 1) if left_turn else (lo + 1, hi)
        for value in reversed(spans):
            node = Node(value)
            if root is not None:
                setattr(node, "left" if root.val < value else "right", root)
            root = node
        self.assertEqual(drain(BSTIterator(root)), list(range(n)))
        self.assertEqual(drain(DescendingBSTIterator(root)), list(range(n - 1, -1, -1)))

    def test_plain_binary_tree_and_negative_values(self):
        # The order is left, node, right, even when the values are not in search order.
        tree = Node(0, Node(9, None, Node(-4)), Node(-1, Node(7)))
        self.assertEqual(drain(BSTIterator(tree)), [9, -4, 0, 7, -1])
        self.assertEqual(drain(DescendingBSTIterator(tree)), [-1, 7, 0, -4, 9])


if __name__ == "__main__":
    unittest.main()
