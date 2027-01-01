"""Tests for b071. Run with: practicebank test b071 --target solution"""
import random
import unittest
from functools import lru_cache
from itertools import combinations_with_replacement, product

from solution import (
    Node,
    increment_plan,
    min_increments,
    min_increments_from_parents,
    min_increments_leaves_only,
    min_increments_recursive,
    min_steps_up_or_down,
    most_frequent,
)

BASE_FUNCTIONS = (min_increments, min_increments_recursive)

# A tree literal is (value, child, child, ...), and a leaf may be written as its value alone.
# Each row is (tree, increments on any node, increments on leaves only, steps up or down).
EXAMPLES = [
    ((2, 3, 4), 1, 1, 1),  # source example 1, stated answer 1
    ((1, (2, 2, 2), (3, 3, 3)), 2, 4, 2),  # source example 2, stated answer 4
    ((1, 2, 3, 5), 5, 5, 3),
    ((1, (2, 4, 5), 3), 5, 5, 4),
    ((0, (1, 1, 1, 1), 5), 3, 9, 3),
    ((4, (7, 1)), 0, 0, 0),
    ((-1, -5, (-2, -4)), 1, 1, 1),
    (9, 0, 0, 0),
    ((0, 0, 0, 9), 18, 18, 9),
]


def tree(spec):
    """Build nodes from a tree literal."""
    if isinstance(spec, tuple):
        return Node(spec[0], [tree(child) for child in spec[1:]])
    return Node(spec)


def random_parents(rng, size):
    """Give each node after the first a random earlier parent."""
    return [-1] + [rng.randrange(i) for i in range(1, size)]


def tree_from_parents(parents, values):
    nodes = [Node(value) for value in values]
    for i, parent in enumerate(parents):
        if parent >= 0:
            nodes[parent].children.append(nodes[i])
    return nodes[0]


def path_positions(root):
    """List each root-to-leaf path as preorder positions, and list the values in preorder."""
    values, paths = [], []

    def walk(node, above):
        here = above + [len(values)]
        values.append(node.val)
        if not node.children:
            paths.append(here)
        for child in node.children:
            walk(child, here)

    walk(root, [])
    return values, paths


def is_equal(values, paths):
    return len({sum(values[i] for i in path) for path in paths}) == 1


def brute_by_enumeration(root, leaves_only=False):
    """Try every way to spend 0 increments, then 1, then 2, and so on."""
    values, paths = path_positions(root)
    allowed = [path[-1] for path in paths] if leaves_only else range(len(values))
    count = 0
    while True:
        for picks in combinations_with_replacement(allowed, count):
            raised = list(values)
            for i in picks:
                raised[i] += 1
            if is_equal(raised, paths):
                return count
        count += 1


def brute_by_target(root, changes):
    """Try every final downward sum and every change from `changes` at every node."""
    values, paths = path_positions(root)
    sums = [sum(values[i] for i in path) for path in paths]
    reach = max(changes)

    @lru_cache(maxsize=None)
    def cost(node, target):
        best = float("inf")
        for change in changes:
            rest = target - node.val - change
            if node.children:
                best = min(best, abs(change) + sum(cost(c, rest) for c in node.children))
            elif rest == 0:
                best = min(best, abs(change))
        return best

    return min(cost(root, t) for t in range(min(sums) - reach, max(sums) + reach + 1))


class MostFrequentTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(most_frequent([2, 9, 2]), 2)
        self.assertEqual(most_frequent([3, 1, 3, 1, 2]), 1)
        self.assertEqual(most_frequent([-1, 4, -1, 4]), -1)

    def test_higher_count_beats_smaller_number(self):
        self.assertEqual(most_frequent([1, 7, 7]), 7)
        self.assertEqual(most_frequent([-9, 0, 0]), 0)

    def test_single_and_all_distinct(self):
        self.assertEqual(most_frequent([5]), 5)
        self.assertEqual(most_frequent([4, -2, 8]), -2)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            most_frequent([])

    def test_random_against_brute_force(self):
        rng = random.Random(7101)
        for _ in range(500):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(1, 9))]
            top = max(nums.count(x) for x in nums)
            expected = min(x for x in nums if nums.count(x) == top)
            self.assertEqual(most_frequent(nums), expected, nums)


class MinIncrementsTest(unittest.TestCase):
    def test_examples(self):
        for spec, expected, _, _ in EXAMPLES:
            for solve in BASE_FUNCTIONS:
                with self.subTest(spec=spec, solve=solve.__name__):
                    self.assertEqual(solve(tree(spec)), expected)

    def test_empty_tree(self):
        for solve in BASE_FUNCTIONS:
            self.assertEqual(solve(None), 0)

    def test_already_equal(self):
        self.assertEqual(min_increments(tree((1, (2, 3), 5, (4, 1)))), 0)

    def test_all_negative_children(self):
        # A best child that starts at 0 would give 5 here.
        self.assertEqual(min_increments(tree((0, -2, -3))), 1)

    def test_root_value_does_not_matter(self):
        for value in (-100, 0, 100):
            self.assertEqual(min_increments(tree((value, 2, 3, 5))), 5)

    def test_large_values(self):
        self.assertEqual(min_increments(tree((0, 0, 10**30))), 10**30)

    def test_input_is_not_changed(self):
        root = tree((1, (2, 4, 5), 3))
        min_increments(root)
        self.assertEqual(path_positions(root)[0], [1, 2, 4, 5, 3])

    def test_deep_tree(self):
        # A chain of 50,000 ones where every level also has a leaf of value 0.
        depth = 50_000
        parents, values = [-1], [1]
        spine = 0
        for _ in range(depth - 1):
            parents += [spine, spine]
            values += [0, 1]
            spine = len(parents) - 1
        # The leaf that sits beside a spine of m nodes lacks m.
        expected = depth * (depth - 1) // 2
        self.assertEqual(min_increments(tree_from_parents(parents, values)), expected)
        self.assertEqual(min_increments_from_parents(parents, values), expected)

    def test_wide_tree(self):
        root = Node(0, [Node(i) for i in range(50_000)])
        self.assertEqual(min_increments(root), 50_000 * 49_999 // 2)

    def test_shared_node_and_cycle_raise(self):
        shared = Node(1)
        with self.assertRaises(ValueError):
            min_increments(Node(0, [shared, shared]))
        loop = Node(1)
        loop.children.append(loop)
        with self.assertRaises(ValueError):
            min_increments(loop)

    def test_recursive_form_fails_on_a_deep_tree(self):
        root = Node(1)
        for _ in range(3000):
            root = Node(1, [root])
        self.assertEqual(min_increments(root), 0)
        with self.assertRaises(RecursionError):
            min_increments_recursive(root)

    def test_tied_best_children_and_a_long_only_child_chain(self):
        # The paths sum to 3, 3 and -6. The chain of only children is fixed by one node.
        spec = (0, 3, (1, 2), (-1, (-2, -3)))
        for solve in BASE_FUNCTIONS:
            self.assertEqual(solve(tree(spec)), 9)
        self.assertEqual(increment_plan(tree(spec)), [0, 0, 0, 0, 9, 0, 0])

    def test_every_small_tree(self):
        for size in range(1, 5):
            for tail in product(*(range(i) for i in range(1, size))):
                for values in product((-1, 0, 2), repeat=size):
                    root = tree_from_parents([-1, *tail], values)
                    expected = brute_by_target(root, range(0, 10))
                    for solve in BASE_FUNCTIONS:
                        self.assertEqual(solve(root), expected, (tail, values))

    def test_random_against_enumeration(self):
        rng = random.Random(7102)
        for _ in range(250):
            size = rng.randint(1, 6)
            values = [rng.randint(-1, 1) for _ in range(size)]
            root = tree_from_parents(random_parents(rng, size), values)
            expected = brute_by_enumeration(root)
            for solve in BASE_FUNCTIONS:
                self.assertEqual(solve(root), expected, path_positions(root))

    def test_random_against_target_search(self):
        rng = random.Random(7103)
        for _ in range(150):
            size = rng.randint(1, 8)
            values = [rng.randint(-2, 2) for _ in range(size)]
            root = tree_from_parents(random_parents(rng, size), values)
            self.assertEqual(min_increments(root), brute_by_target(root, range(0, 13)),
                             path_positions(root))


class LeavesOnlyTest(unittest.TestCase):
    def test_examples(self):
        for spec, _, expected, _ in EXAMPLES:
            with self.subTest(spec=spec):
                self.assertEqual(min_increments_leaves_only(tree(spec)), expected)

    def test_source_example_2_separates_the_two_readings(self):
        root = tree((1, (2, 2, 2), (3, 3, 3)))
        self.assertEqual(min_increments_leaves_only(root), 4)
        self.assertEqual(min_increments(root), 2)
        self.assertEqual(path_positions(root)[0], [1, 2, 2, 2, 3, 3, 3])  # nothing changed

    def test_empty_tree(self):
        self.assertEqual(min_increments_leaves_only(None), 0)

    def test_shared_node_raises(self):
        shared = Node(1)
        with self.assertRaises(ValueError):
            min_increments_leaves_only(Node(0, [shared, shared]))

    def test_deep_tree(self):
        depth = 50_000
        parents, values = [-1], [1]
        spine = 0
        for _ in range(depth - 1):
            parents += [spine, spine]
            values += [0, 1]
            spine = len(parents) - 1
        root = tree_from_parents(parents, values)
        self.assertEqual(min_increments_leaves_only(root), depth * (depth - 1) // 2)

    def test_random_against_enumeration(self):
        rng = random.Random(7107)
        for _ in range(250):
            size = rng.randint(1, 6)
            values = [rng.randint(-1, 1) for _ in range(size)]
            root = tree_from_parents(random_parents(rng, size), values)
            answer = min_increments_leaves_only(root)
            self.assertEqual(answer, brute_by_enumeration(root, leaves_only=True),
                             path_positions(root))
            self.assertGreaterEqual(answer, min_increments(root))


class IncrementPlanTest(unittest.TestCase):
    def test_exact_plans(self):
        self.assertEqual(increment_plan(None), [])
        self.assertEqual(increment_plan(tree(9)), [0])
        self.assertEqual(increment_plan(tree((1, 2, 3, 5))), [0, 3, 2, 0])
        self.assertEqual(increment_plan(tree((1, (2, 4, 5), 3))), [0, 0, 1, 0, 4])

    def test_shared_shortfall_sits_on_the_highest_node(self):
        self.assertEqual(increment_plan(tree((0, (1, 1, 1, 1), 5))), [0, 3, 0, 0, 0, 0])
        self.assertEqual(increment_plan(tree((0, (1, 1), 5))), [0, 3, 0, 0])

    def test_random_plans_equalize_at_the_minimum(self):
        rng = random.Random(7104)
        for _ in range(500):
            size = rng.randint(1, 25)
            values = [rng.randint(-9, 9) for _ in range(size)]
            root = tree_from_parents(random_parents(rng, size), values)
            before, paths = path_positions(root)
            plan = increment_plan(root)
            self.assertEqual(len(plan), size)
            self.assertGreaterEqual(min(plan), 0)
            self.assertEqual(plan[0], 0)
            self.assertTrue(is_equal([v + p for v, p in zip(before, plan)], paths))
            self.assertEqual(sum(plan), min_increments_recursive(root))


class ParentArrayTest(unittest.TestCase):
    def test_example_with_root_in_the_middle(self):
        self.assertEqual(min_increments_from_parents([1, -1, 1, 2], [-5, -1, -2, -4]), 1)

    def test_empty_and_single(self):
        self.assertEqual(min_increments_from_parents([], []), 0)
        self.assertEqual(min_increments_from_parents([-1], [3]), 0)

    def test_bad_input_raises(self):
        cases = {
            "length mismatch": ([-1, 0], [1]),
            "values without parents": ([], [1]),
            "index below -1": ([-1, -2], [1, 2]),
            "index equal to n": ([-1, 2], [1, 2]),
            "no root": ([1, 0], [1, 2]),
            "two roots": ([-1, -1], [1, 2]),
            "self loop": ([-1, 1], [1, 2]),
            "cycle beside the root": ([-1, 2, 1], [1, 2, 3]),
            # True would act as index 1 and build a tree that looks valid.
            "a bool is not an index": ([-1, 0, True], [1, 2, 3]),
            "a float is not an index": ([-1, 0.0], [1, 2]),
            "None is not a root marker": ([None, 0], [1, 2]),
        }
        for name, (parents, values) in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                min_increments_from_parents(parents, values)

    def test_random_relabeling(self):
        rng = random.Random(7105)
        for _ in range(200):
            size = rng.randint(1, 15)
            parents = random_parents(rng, size)
            values = [rng.randint(-9, 9) for _ in range(size)]
            expected = min_increments_recursive(tree_from_parents(parents, values))
            label = list(range(size))
            rng.shuffle(label)
            new_parents, new_values = [0] * size, [0] * size
            for i in range(size):
                new_parents[label[i]] = -1 if parents[i] < 0 else label[parents[i]]
                new_values[label[i]] = values[i]
            self.assertEqual(min_increments_from_parents(new_parents, new_values), expected)


class StepsUpOrDownTest(unittest.TestCase):
    def test_examples(self):
        for spec, _, _, expected in EXAMPLES:
            with self.subTest(spec=spec):
                self.assertEqual(min_steps_up_or_down(tree(spec)), expected)

    def test_empty_tree(self):
        self.assertEqual(min_steps_up_or_down(None), 0)

    def test_interval_is_kept(self):
        # The pair (0, 4) can meet anywhere in 0..4 for 4 steps, so the sibling 3 is free.
        self.assertEqual(min_steps_up_or_down(tree((0, (0, 0, 4), 3))), 4)
        self.assertEqual(min_steps_up_or_down(tree((0, (0, 0, 4), 6))), 6)

    def test_shared_node_raises(self):
        shared = Node(1)
        with self.assertRaises(ValueError):
            min_steps_up_or_down(Node(0, [shared, shared]))

    def test_random_against_target_search(self):
        rng = random.Random(7106)
        for _ in range(200):
            size = rng.randint(1, 8)
            values = [rng.randint(-2, 2) for _ in range(size)]
            root = tree_from_parents(random_parents(rng, size), values)
            self.assertEqual(min_steps_up_or_down(root), brute_by_target(root, range(-8, 9)),
                             path_positions(root))


class ReviewTest(unittest.TestCase):
    def test_changes_that_must_not_move_the_answer(self):
        rng = random.Random(7108)
        for _ in range(300):
            size = rng.randint(1, 12)
            parents = random_parents(rng, size)
            values = [rng.randint(-5, 5) for _ in range(size)]
            root = tree_from_parents(parents, values)
            # Negating every value turns each step up into a step down.
            negated = tree_from_parents(parents, [-value for value in values])
            self.assertEqual(min_steps_up_or_down(root), min_steps_up_or_down(negated))
            # A new root with one child adds the same amount to every path.
            above = Node(rng.randint(-50, 50), [root])
            for solve in (min_increments, min_increments_leaves_only, min_steps_up_or_down):
                self.assertEqual(solve(above), solve(root), (solve.__name__, parents, values))

    def test_shallow_best_path_over_a_deep_tie(self):
        # The leaf 10 sets the target. The subtree 1(...) has two inner children that already
        # tie at 3, so one raise of 6 on their parent replaces raises on three leaves.
        spec = (0, 10, (1, (2, 1, 1), (-4, 7)))
        root = tree(spec)
        for solve in BASE_FUNCTIONS:
            self.assertEqual(solve(root), 6)
        self.assertEqual(increment_plan(root), [0, 0, 6, 0, 0, 0, 0, 0])
        self.assertEqual(min_increments_leaves_only(root), 18)
        self.assertEqual(min_steps_up_or_down(root), 6)
        self.assertEqual(brute_by_target(root, range(-10, 11)), 6)


if __name__ == "__main__":
    unittest.main()
