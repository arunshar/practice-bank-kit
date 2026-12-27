"""Tests for b031. Run with: practicebank test b031 --target solution"""
import random
import unittest
from itertools import islice, permutations, product
from types import SimpleNamespace

from solution import (
    all_trees,
    construct_from_pre_post,
    construct_nary,
    construct_recursive,
    construct_with_duplicates,
    count_trees,
    traversals,
)

DISTINCT_BUILDERS = (construct_from_pre_post, construct_recursive)
ALL_BUILDERS = DISTINCT_BUILDERS + (construct_with_duplicates,)

# (name, preorder, postorder, tree with every only child on the left, number of trees)
# A tree is None or (value, left, right).
EXAMPLES = [
    ("mixed", [8, 3, 1, 6, 10, 14], [1, 6, 3, 14, 10, 8],
     (8, (3, (1, None, None), (6, None, None)), (10, (14, None, None), None)), 2),
    ("full tree", [5, 2, 9, 4, 7], [2, 4, 7, 9, 5],
     (5, (2, None, None), (9, (4, None, None), (7, None, None))), 1),
    ("single node", [42], [42], (42, None, None), 1),
    ("empty", [], [], None, 1),
    ("two nodes", [1, 2], [2, 1], (1, (2, None, None), None), 2),
    ("chain", [1, 2, 3], [3, 2, 1], (1, (2, (3, None, None), None), None), 4),
    ("zero and negative values", [0, -1, -2], [-1, -2, 0],
     (0, (-1, None, None), (-2, None, None)), 1),
]

# (reason, preorder, postorder), and none of these fits a binary tree
INVALID = [
    ("different lengths", [1, 2], [1]),
    ("different lengths, postorder longer", [1], [2, 1]),
    ("one side empty", [], [1]),
    ("different single value", [1], [2]),
    ("different value sets", [1, 2, 3], [2, 4, 1]),
    ("root is not last in postorder", [1, 2], [1, 2]),
    ("root finishes too early", [1, 2, 3, 4], [3, 4, 1, 2]),
    ("crossed subtrees", [1, 2, 3, 4], [4, 2, 3, 1]),
    ("three children", [1, 2, 3, 4], [2, 3, 4, 1]),
]


# --- helpers that do not depend on the solution -----------------------------

def spec_of(node):
    """Turn a small binary tree into (value, left, right) tuples."""
    return None if node is None else (node.val, spec_of(node.left), spec_of(node.right))


def nary_spec(node):
    return None if node is None else (node.val, tuple(nary_spec(c) for c in node.children))


def spec_pre(spec):
    return [] if spec is None else [spec[0]] + spec_pre(spec[1]) + spec_pre(spec[2])


def spec_post(spec):
    return [] if spec is None else spec_post(spec[1]) + spec_post(spec[2]) + [spec[0]]


def nary_pre(spec):
    return [spec[0]] + [v for child in spec[1] for v in nary_pre(child)]


def nary_post(spec):
    return [v for child in spec[1] for v in nary_post(child)] + [spec[0]]


def every_tree(preorder):
    """Brute force: every binary tree shape, with the values placed in preorder."""
    if not preorder:
        return [None]
    trees = []
    for left_size in range(len(preorder)):
        for left in every_tree(preorder[1:1 + left_size]):
            for right in every_tree(preorder[1 + left_size:]):
                trees.append((preorder[0], left, right))
    return trees


def trees_by_postorder(preorder):
    """Group the brute-force trees by the postorder that they produce."""
    groups = {}
    for spec in every_tree(tuple(preorder)):
        groups.setdefault(tuple(spec_post(spec)), set()).add(spec)
    return groups


def random_spec(rng, values):
    """Build a random binary tree whose preorder is `values`."""
    if not values:
        return None
    left_size = rng.randint(0, len(values) - 1)
    return (values[0], random_spec(rng, values[1:1 + left_size]),
            random_spec(rng, values[1 + left_size:]))


def random_nary(rng, values):
    children, rest = [], values[1:]
    while rest:
        size = rng.randint(1, len(rest))
        children.append(random_nary(rng, rest[:size]))
        rest = rest[size:]
    return (values[0], tuple(children))


def only_children(spec):
    if spec is None:
        return 0
    here = 1 if (spec[1] is None) != (spec[2] is None) else 0
    return here + only_children(spec[1]) + only_children(spec[2])


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for name, preorder, postorder, expected, _ in EXAMPLES:
            for build in ALL_BUILDERS:
                with self.subTest(name=name, build=build.__name__):
                    self.assertEqual(spec_of(build(preorder, postorder)), expected)

    def test_only_child_goes_left(self):
        for build in ALL_BUILDERS:
            with self.subTest(build=build.__name__):
                root = build([7, 5], [5, 7])
                self.assertEqual(root.left.val, 5)
                self.assertIsNone(root.right)

    def test_invalid_input_raises(self):
        for reason, preorder, postorder in INVALID:
            for build in ALL_BUILDERS + (count_trees, all_trees):
                with self.subTest(reason=reason, build=build.__name__):
                    with self.assertRaises(ValueError):
                        build(preorder, postorder)

    def test_repeated_values_raise(self):
        pairs = [([1, 1], [1, 1]), ([1, 2, 2], [2, 2, 1]),
                 ([1, 2, 3], [2, 2, 1]), ([1, 2, 2], [2, 3, 1])]
        for preorder, postorder in pairs:
            for build in DISTINCT_BUILDERS + (construct_nary, count_trees, all_trees):
                with self.subTest(pre=preorder, post=postorder, build=build.__name__):
                    with self.assertRaises(ValueError):
                        build(preorder, postorder)

    def test_every_postorder_up_to_six_nodes(self):
        """For each permutation, the builders succeed exactly when some tree fits."""
        for size in range(7):
            preorder = list(range(size))
            groups = trees_by_postorder(preorder)
            for postorder in permutations(preorder):
                fitting = groups.get(postorder)
                for build in DISTINCT_BUILDERS:
                    if fitting is None:
                        with self.assertRaises(ValueError):
                            build(preorder, postorder)
                    else:
                        self.assertIn(spec_of(build(preorder, postorder)), fitting)

    def test_random_larger_trees(self):
        rng = random.Random(31)
        for _ in range(300):
            values = rng.sample(range(-500, 500), rng.randint(0, 60))
            source = random_spec(rng, values)
            postorder = spec_post(source)
            for build in DISTINCT_BUILDERS:
                result = spec_of(build(values, postorder))
                self.assertEqual(spec_pre(result), values)
                self.assertEqual(spec_post(result), postorder)

    def test_inputs_are_not_changed(self):
        for build in ALL_BUILDERS + (construct_nary, count_trees):
            preorder, postorder = [8, 3, 1, 6, 10, 14], [1, 6, 3, 14, 10, 8]
            build(preorder, postorder)
            self.assertEqual(preorder, [8, 3, 1, 6, 10, 14])
            self.assertEqual(postorder, [1, 6, 3, 14, 10, 8])

    def test_deep_chain_without_recursion(self):
        size = 50_000
        node = construct_from_pre_post(range(size), range(size - 1, -1, -1))
        for value in range(size):
            self.assertEqual(node.val, value)
            self.assertIsNone(node.right)
            node = node.left
        self.assertIsNone(node)

    def test_deep_tree_with_a_leaf_beside_each_level(self):
        """Every spine node has a left leaf, so the last leaf closes the whole spine at once."""
        levels = 30_000
        spine = [-2 * i for i in range(levels)]  # 0, -2, -4 and so on
        preorder = [v for value in spine for v in (value, value - 1)] + [7]
        postorder = [value - 1 for value in spine] + [7] + spine[::-1]
        node = construct_from_pre_post(preorder, postorder)
        self.assertEqual(count_trees(preorder, postorder), 1)
        # assertTrue avoids a very slow text diff of long lists when the check fails.
        self.assertTrue(traversals(node) == (preorder, postorder))
        for value in spine:
            self.assertEqual((node.val, node.left.val), (value, value - 1))
            node = node.right
        self.assertEqual((node.val, node.left, node.right), (7, None, None))

    def test_swapped_postorder_entries_never_give_a_wrong_tree(self):
        """Swap two entries of a valid postorder. Both builders must agree on the outcome."""
        def outcome(build, preorder, postorder):
            try:
                return spec_of(build(preorder, postorder))
            except ValueError:
                return "invalid"

        rng = random.Random(8890)
        seen = {"valid": 0, "invalid": 0}
        for _ in range(3000):
            values = rng.sample(range(-20, 20), rng.randint(2, 9))
            postorder = spec_post(random_spec(rng, values))
            i, j = rng.sample(range(len(values)), 2)
            postorder[i], postorder[j] = postorder[j], postorder[i]
            results = [outcome(build, values, postorder) for build in ALL_BUILDERS]
            self.assertEqual(results[0], results[1])
            self.assertEqual(results[0], results[2])
            if results[0] == "invalid":
                seen["invalid"] += 1
            else:
                seen["valid"] += 1
                self.assertEqual(spec_pre(results[0]), values)
                self.assertEqual(spec_post(results[0]), postorder)
        self.assertGreater(min(seen.values()), 100)  # the sample must cover both outcomes

    def test_recursive_form_is_limited_by_depth(self):
        """The prose says that only the stack form is safe for a very deep tree."""
        size = 20_000
        with self.assertRaises(RecursionError):
            construct_recursive(range(size), range(size - 1, -1, -1))


class CountAndList(unittest.TestCase):
    def test_example_counts(self):
        for name, preorder, postorder, _, count in EXAMPLES:
            with self.subTest(name=name):
                self.assertEqual(count_trees(preorder, postorder), count)
                self.assertEqual(len(list(all_trees(preorder, postorder))), count)

    def test_matches_brute_force(self):
        for size in range(8):
            preorder = list(range(size))
            for postorder, fitting in trees_by_postorder(preorder).items():
                listed = [spec_of(tree) for tree in all_trees(preorder, postorder)]
                self.assertEqual(len(listed), len(set(listed)))
                self.assertEqual(set(listed), fitting)
                self.assertEqual(count_trees(preorder, postorder), len(fitting))

    def test_large_count_and_lazy_listing(self):
        size = 200
        preorder, postorder = list(range(size)), list(range(size - 1, -1, -1))
        self.assertEqual(count_trees(preorder, postorder), 2 ** 199)
        first, second = islice(all_trees(preorder, postorder), 2)
        self.assertNotEqual(spec_of(first), spec_of(second))

    def test_trees_share_no_nodes(self):
        first, second = all_trees([1, 2], [2, 1])
        first.val = 99
        self.assertEqual(second.val, 1)


class Duplicates(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(spec_of(construct_with_duplicates([1, 1], [1, 1])),
                         (1, (1, None, None), None))
        self.assertEqual(spec_of(construct_with_duplicates([1, 2, 2], [2, 2, 1])),
                         (1, (2, (2, None, None), None), None))

    def test_two_letter_values_against_brute_force(self):
        for size in range(6):
            for preorder in product((1, 2), repeat=size):
                groups = trees_by_postorder(preorder)
                for postorder in product((1, 2), repeat=size):
                    fitting = groups.get(postorder)
                    if fitting is None:
                        with self.assertRaises(ValueError):
                            construct_with_duplicates(preorder, postorder)
                    else:
                        result = spec_of(construct_with_duplicates(preorder, postorder))
                        self.assertIn(result, fitting)

    def test_random_trees_with_repeats(self):
        rng = random.Random(310)
        for _ in range(100):
            values = [rng.randint(-1, 1) for _ in range(rng.randint(0, 18))]
            postorder = spec_post(random_spec(rng, values))
            result = spec_of(construct_with_duplicates(values, postorder))
            self.assertEqual(spec_pre(result), values)
            self.assertEqual(spec_post(result), postorder)


class ManyChildren(unittest.TestCase):
    def test_examples(self):
        self.assertIsNone(construct_nary([], []))
        self.assertEqual(nary_spec(construct_nary([1, 2, 3, 4], [2, 3, 4, 1])),
                         (1, ((2, ()), (3, ()), (4, ()))))

    def test_invalid_input_raises(self):
        for reason, preorder, postorder in INVALID:
            if reason == "three children":
                continue
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                construct_nary(preorder, postorder)

    def test_random_trees_come_back_exactly(self):
        rng = random.Random(3100)
        for _ in range(300):
            values = rng.sample(range(-500, 500), rng.randint(1, 40))
            source = random_nary(rng, values)
            self.assertEqual(nary_pre(source), values)
            self.assertEqual(nary_spec(construct_nary(values, nary_post(source))), source)


class Checker(unittest.TestCase):
    def test_reads_both_orders(self):
        def make(spec):
            if spec is None:
                return None
            return SimpleNamespace(val=spec[0], left=make(spec[1]), right=make(spec[2]))

        self.assertEqual(traversals(None), ([], []))
        rng = random.Random(4)
        for _ in range(200):
            spec = random_spec(rng, [rng.randint(0, 9) for _ in range(rng.randint(1, 25))])
            self.assertEqual(traversals(make(spec)), (spec_pre(spec), spec_post(spec)))

    def test_deep_chain(self):
        root = None
        for value in range(20_000):
            root = SimpleNamespace(val=value, left=None, right=root)
        down = list(range(19_999, -1, -1))
        self.assertEqual(traversals(root), (down, down[::-1]))


if __name__ == "__main__":
    unittest.main()
