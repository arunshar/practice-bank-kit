import random
import tracemalloc
import unittest

from solution import (
    BinaryNode,
    TreeNode,
    link_leaves,
    link_leaves_binary,
    link_leaves_constant_space,
    sum_and_link_leaves,
    tree_sum,
)


def link_with_sum_function(root):
    return sum_and_link_leaves(root)[1]


LINKERS = (link_leaves, link_leaves_constant_space, link_with_sum_function)


def example_tree():
    return TreeNode(1, [
        TreeNode(2, [TreeNode(5), TreeNode(6)]),
        TreeNode(3),
        TreeNode(4, [TreeNode(7)]),
    ])


def brute_nodes(root):
    """Every node in preorder. Recursive, so only for shallow trees."""
    if root is None:
        return []
    found = [root]
    for child in root.children:
        found += brute_nodes(child)
    return found


def brute_binary_nodes(root):
    if root is None:
        return []
    return [root] + brute_binary_nodes(root.left) + brute_binary_nodes(root.right)


def random_tree(rng, size):
    """Attach each new node to a random earlier node, at a random place."""
    nodes = [TreeNode(rng.randint(-5, 5))]
    for _ in range(size - 1):
        node = TreeNode(rng.randint(-5, 5))
        siblings = rng.choice(nodes).children
        siblings.insert(rng.randint(0, len(siblings)), node)
        nodes.append(node)
    return nodes[0], nodes


def random_binary_tree(rng, size):
    nodes = [BinaryNode(rng.randint(-5, 5))]
    while len(nodes) < size:
        parent, side = rng.choice(nodes), rng.choice(("left", "right"))
        if getattr(parent, side) is None:
            node = BinaryNode(rng.randint(-5, 5))
            setattr(parent, side, node)
            nodes.append(node)
    return nodes[0], nodes


def chain_tree(size):
    root = tip = TreeNode(1)
    for _ in range(size - 1):
        child = TreeNode(1)
        tip.children.append(child)
        tip = child
    return root, tip


class LinkChecks(unittest.TestCase):
    def assert_same_nodes(self, actual, expected):
        self.assertEqual([id(n) for n in actual], [id(n) for n in expected])

    def assert_chain(self, first, leaves):
        """The chain from first is exactly leaves, by identity, and then it ends."""
        node = first
        for leaf in leaves:
            self.assertIs(node, leaf)
            node = node.next
        self.assertIsNone(node)

    def assert_linked(self, root, first):
        nodes = brute_nodes(root)
        self.assert_chain(first, [n for n in nodes if not n.children])
        for node in nodes:
            if node.children:
                self.assertIsNone(node.next)


class TestNode(unittest.TestCase):
    def test_fields(self):
        leaf = TreeNode(3)
        self.assertEqual((leaf.value, leaf.children, leaf.next), (3, [], None))
        self.assertIsNot(TreeNode(1).children, TreeNode(1).children)

    def test_caller_list_is_not_shared(self):
        kids = [TreeNode(2)]
        root = TreeNode(1, kids)
        kids.append(TreeNode(3))
        self.assertEqual(len(root.children), 1)

    def test_bad_children_are_rejected(self):
        for bad in ([None], [5], [TreeNode(1), "x"], [BinaryNode(1)]):
            with self.assertRaises(ValueError):
                TreeNode(0, bad)
        with self.assertRaises(ValueError):
            BinaryNode(0, 5)
        with self.assertRaises(ValueError):
            BinaryNode(0, None, TreeNode(1))


class TestSum(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(tree_sum(example_tree()), 28)
        self.assertEqual(tree_sum(TreeNode(9)), 9)
        self.assertEqual(tree_sum(TreeNode(4, [TreeNode(-4, [TreeNode(10)])])), 10)
        self.assertEqual(tree_sum(None), 0)

    def test_sum_in_combined_call(self):
        self.assertEqual(sum_and_link_leaves(example_tree())[0], 28)
        self.assertEqual(sum_and_link_leaves(None), (0, None))

    def test_sum_ignores_and_keeps_links(self):
        root = example_tree()
        first = link_leaves(root)
        self.assertEqual(tree_sum(root), 28)
        values = []
        while first is not None:
            values.append(first.value)
            first = first.next
        self.assertEqual(values, [5, 6, 3, 7])


class TestLinks(LinkChecks):
    def test_example_1(self):
        for link in LINKERS:
            with self.subTest(link=link.__name__):
                root = example_tree()
                two, three, four = root.children
                first = link(root)
                self.assert_chain(first, [two.children[0], two.children[1], three, four.children[0]])
                for internal in (root, two, four):
                    self.assertIsNone(internal.next)

    def test_small_shapes(self):
        for link in LINKERS:
            with self.subTest(link=link.__name__):
                self.assertIsNone(link(None))
                single = TreeNode(9)
                self.assert_chain(link(single), [single])
                tip = TreeNode(10)
                chain = TreeNode(4, [TreeNode(-4, [tip])])
                self.assert_chain(link(chain), [tip])
                self.assertIsNone(chain.next)
                self.assertIsNone(chain.children[0].next)

    def test_equal_values_stay_separate(self):
        for link in LINKERS:
            leaves = [TreeNode(1) for _ in range(4)]
            root = TreeNode(1, [TreeNode(1, leaves[:2]), TreeNode(1, leaves[2:])])
            self.assert_chain(link(root), leaves)

    def test_leftover_values_do_not_matter(self):
        for link in LINKERS:
            with self.subTest(link=link.__name__):
                root = example_tree()
                stranger = TreeNode(100, [TreeNode(200)])
                for node in brute_nodes(root):
                    node.next = stranger
                self.assert_linked(root, link(root))
                self.assertIsNone(stranger.next)
                single = TreeNode(9)
                single.next = stranger
                self.assert_chain(link(single), [single])
                single.next = stranger
                self.assertEqual(sum_and_link_leaves(single), (9, single))

    def test_old_links_that_form_loops(self):
        for link in LINKERS:
            with self.subTest(link=link.__name__):
                root = example_tree()
                for node in brute_nodes(root):
                    node.next = node  # every node points to itself
                self.assert_linked(root, link(root))
                for node in brute_nodes(root):
                    node.next = root  # every node points back to the root
                self.assert_linked(root, link(root))

    def test_run_again_after_the_tree_changes(self):
        for link in LINKERS:
            with self.subTest(link=link.__name__):
                root = example_tree()
                self.assert_linked(root, link(root))
                self.assert_linked(root, link(root))
                root.children[1].children.append(TreeNode(8))  # leaf 3 becomes internal
                root.children[2].children.clear()  # node 4 becomes a leaf
                self.assert_linked(root, link(root))

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(500):
            root, nodes = random_tree(rng, rng.randint(1, 25))
            total = sum(n.value for n in nodes)
            before = [list(n.children) for n in nodes]
            self.assertEqual(tree_sum(root), total)
            self.assertEqual(sum_and_link_leaves(root)[0], total)
            for link in LINKERS:
                for node in nodes:
                    node.next = rng.choice(nodes + [None])
                self.assert_linked(root, link(root))
            for node, children in zip(nodes, before):
                self.assert_same_nodes(node.children, children)


class TestSize(LinkChecks):
    def test_long_chain(self):
        root, tip = chain_tree(100_000)
        self.assertEqual(tree_sum(root), 100_000)
        for link in LINKERS:
            self.assert_chain(link(root), [tip])

    def test_extra_space_does_not_grow(self):
        """The peak allocation stays small on a deep tree and on a wide one."""
        deep, _ = chain_tree(20_000)
        wide = TreeNode(0, [TreeNode(1) for _ in range(20_000)])
        for link in (link_leaves_constant_space, link_with_sum_function):
            for root in (deep, wide):
                tracemalloc.start()
                try:
                    link(root)
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 8_000)

    def test_binary_extra_space_does_not_grow(self):
        root = None
        for _ in range(20_000):
            root = BinaryNode(1, root)
        tracemalloc.start()
        try:
            link_leaves_binary(root)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 8_000)


class TestBinary(LinkChecks):
    def check(self, root, nodes):
        marker = BinaryNode(99)
        for node in nodes:
            node.next = marker
        shape = [(n.left, n.right) for n in nodes]
        leaves = [n for n in brute_binary_nodes(root) if n.left is None and n.right is None]
        self.assert_chain(link_leaves_binary(root), leaves)
        for node, (left, right) in zip(nodes, shape):
            self.assertIs(node.left, left)
            self.assertIs(node.right, right)
            if left is not None or right is not None:
                self.assertIs(node.next, marker)

    def test_small_shapes(self):
        self.assertIsNone(link_leaves_binary(None))
        for root in (
            BinaryNode(1),
            BinaryNode(1, BinaryNode(2)),
            BinaryNode(1, None, BinaryNode(2)),
            BinaryNode(1, BinaryNode(2), BinaryNode(3)),
            BinaryNode(1, BinaryNode(2, BinaryNode(3)), BinaryNode(4)),
            BinaryNode(1, BinaryNode(2, None, BinaryNode(3)), BinaryNode(4, BinaryNode(5))),
        ):
            self.check(root, brute_binary_nodes(root))

    def test_every_shape_up_to_six_nodes(self):
        def shapes(size):
            if size == 0:
                return [None]
            return [(left, right) for k in range(size)
                    for left in shapes(k) for right in shapes(size - 1 - k)]

        def build(shape):
            return None if shape is None else BinaryNode(0, build(shape[0]), build(shape[1]))

        for size in range(1, 7):
            for shape in shapes(size):
                root = build(shape)
                self.check(root, brute_binary_nodes(root))

    def test_long_binary_chains(self):
        """Left, right and zigzag chains have one leaf and keep their shape."""
        for side_of in (lambda i: "left", lambda i: "right", lambda i: ("left", "right")[i % 2]):
            tip = root = BinaryNode(0)
            path = []
            for i in range(50_000):
                parent = BinaryNode(0)
                setattr(parent, side_of(i), root)
                path.append((parent, side_of(i), root))
                root = parent
            self.assert_chain(link_leaves_binary(root), [tip])
            for parent, side, child in path:
                other = "right" if side == "left" else "left"
                self.assertIs(getattr(parent, side), child)
                self.assertIsNone(getattr(parent, other))
            self.assertIsNone(tip.right)

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(800):
            self.check(*random_binary_tree(rng, rng.randint(1, 25)))


if __name__ == "__main__":
    unittest.main()
