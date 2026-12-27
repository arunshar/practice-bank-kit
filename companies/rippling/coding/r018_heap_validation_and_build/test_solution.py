import itertools
import random
import unittest

from solution import (
    TreeNode,
    first_violation,
    heapify,
    is_dfs_order,
    is_heap,
    is_tree_heap,
    max_heap_after_build,
    replace_at,
    sort_in_place,
    valid_max_heaps,
)


def brute_violations(values, kind, arity):
    """Every index that breaks the rule, found from the definition of children."""
    bad = []
    for parent in range(len(values)):
        for child in range(arity * parent + 1, arity * parent + arity + 1):
            if child < len(values):
                a, b = values[parent], values[child]
                if (kind == "min" and a > b) or (kind == "max" and a < b):
                    bad.append(child)
    return sorted(bad)


def tree_from_slots(slots):
    """Build a tree from {slot: value}, with children of i at 2i+1 and 2i+2."""
    nodes = {i: TreeNode(v) for i, v in slots.items()}
    for i, node in nodes.items():
        node.left = nodes.get(2 * i + 1)
        node.right = nodes.get(2 * i + 2)
    return nodes.get(0)


class CountingInt(int):
    """An integer that counts how often it is compared for order."""

    count = 0

    def __lt__(self, other):
        CountingInt.count += 1
        return int(self) < int(other)

    def __gt__(self, other):
        CountingInt.count += 1
        return int(self) > int(other)

    def __le__(self, other):
        CountingInt.count += 1
        return int(self) <= int(other)

    def __ge__(self, other):
        CountingInt.count += 1
        return int(self) >= int(other)


def brute_build(values):
    """The procedure of variant 6, written with plain swaps."""
    a = list(values)
    for start in reversed(range(len(a))):
        i = start
        while 2 * i + 1 < len(a):
            child = 2 * i + 1
            if child + 1 < len(a) and a[child + 1] > a[child]:
                child += 1
            if not a[child] > a[i]:
                break
            a[i], a[child] = a[child], a[i]
            i = child
    return a


def all_dfs_orders(n, edges):
    """Every first-visit order, found by trying each neighbor choice."""
    found = set()

    def walk(stack, seen):
        if not stack:
            found.add(tuple(seen))
            return
        top = stack[-1]
        choices = [
            v for v in range(n)
            if v not in seen and ((top, v) in edges or (v, top) in edges)
        ]
        if not choices:
            walk(stack[:-1], seen)
        for v in choices:
            walk(stack + [v], seen + [v])

    walk([0], [0])
    return found


class HeapCase(unittest.TestCase):
    def assert_builds(self, values, kind="min", arity=2):
        work = list(values)
        self.assertIsNone(heapify(work, kind, arity))
        self.assertEqual(sorted(work), sorted(values))
        self.assertEqual(brute_violations(work, kind, arity), [], (values, work))


class TestIsHeap(HeapCase):
    def test_examples(self):
        self.assertIs(is_heap([1, 3, 2, 7, 4, 5]), True)
        self.assertIs(is_heap([1, 3, 2, 7, 4, 0]), False)
        self.assertIs(is_heap([9, 7, 8, 1, 7], "max"), True)
        for kind in ("min", "max"):
            for values in ([5, 5, 5], [], [4]):
                self.assertIs(is_heap(values, kind), True)

    def test_building_examples_are_valid(self):
        self.assertTrue(is_heap([1, 2, 3, 5, 4]))
        self.assertTrue(is_heap([1, 2, 3, 4, 5]))
        self.assertTrue(is_heap([5, 4, 3, 1, 2], "max"))

    def test_two_values(self):
        self.assertTrue(is_heap([1, 2]))
        self.assertFalse(is_heap([2, 1]))
        self.assertFalse(is_heap([1, 2], "max"))
        self.assertTrue(is_heap([2, 1], "max"))

    def test_left_and_right_child_each_checked(self):
        self.assertFalse(is_heap([2, 1, 3]))
        self.assertFalse(is_heap([2, 3, 1]))

    def test_last_child_is_checked_for_every_length(self):
        for n in range(2, 40):
            values = [0] * (n - 1) + [-1]
            self.assertFalse(is_heap(values), n)
            self.assertEqual(first_violation(values), n - 1)

    def test_heap_that_is_not_sorted(self):
        self.assertTrue(is_heap([1, 5, 2, 6, 7, 3]))

    def test_input_unchanged(self):
        values = [3, 1, 2]
        is_heap(values)
        first_violation(values)
        self.assertEqual(values, [3, 1, 2])

    def test_big_values(self):
        self.assertTrue(is_heap([10**30, 10**30 + 1]))
        self.assertFalse(is_heap([10**30 + 1, 10**30]))


class TestFirstViolation(HeapCase):
    def test_smallest_index(self):
        self.assertEqual(first_violation([1, 3, 2, 7, 4, 0]), 5)
        self.assertEqual(first_violation([5, 4, 3, 2, 1]), 1)
        self.assertEqual(first_violation([5, 6, 3, 2, 1]), 2)
        self.assertEqual(first_violation([1, 2, 3], "max"), 1)

    def test_none_when_valid(self):
        self.assertIsNone(first_violation([]))
        self.assertIsNone(first_violation([0]))
        self.assertIsNone(first_violation([1, 1, 1, 1]))

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(4000):
            n, arity = rng.randint(0, 9), rng.randint(2, 4)
            kind = rng.choice(["min", "max"])
            values = [rng.randint(-2, 2) for _ in range(n)]
            if rng.random() < 0.5:
                values.sort(reverse=kind == "max")
                if n and rng.random() < 0.5:
                    values[rng.randrange(n)] = rng.randint(-2, 2)
            bad = brute_violations(values, kind, arity)
            self.assertEqual(first_violation(values, kind, arity), bad[0] if bad else None)
            self.assertIs(is_heap(values, kind, arity), not bad)


class TestHeapify(HeapCase):
    def test_examples(self):
        self.assert_builds([5, 4, 3, 2, 1], "min")
        self.assert_builds([1, 2, 3, 4, 5], "max")

    def test_edges(self):
        for kind in ("min", "max"):
            for values in ([], [1], [2, 1], [1, 2], [7, 7, 7], [0, -5, 3]):
                self.assert_builds(values, kind)

    def test_only_left_child_and_right_child(self):
        self.assert_builds([3, 2, 4, 1])
        self.assert_builds([3, 5, 4, 6, 1])
        self.assert_builds([9, 5, 4, 6, 7, 8, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(81)
        for _ in range(4000):
            values = [rng.randint(-6, 6) for _ in range(rng.randint(0, 24))]
            self.assert_builds(values, rng.choice(["min", "max"]), rng.randint(2, 5))

    def test_arity_changes_the_answer(self):
        # Index 3 is a child of the root only when each parent has 3 children.
        self.assertTrue(is_heap([2, 1, 0, 1], "max", 3))
        self.assertTrue(is_heap([1, 4, 5, 2], "min", 3))
        self.assertFalse(is_heap([1, 4, 5, 2], "min", 2))

    def test_arity_larger_than_list(self):
        self.assert_builds([4, 3, 2, 1], "min", 100)

    def test_linear_number_of_comparisons(self):
        n = 50_000
        shuffled = list(range(n))
        random.Random(5).shuffle(shuffled)
        for order in (list(range(n, 0, -1)), shuffled):
            values = [CountingInt(v) for v in order]
            CountingInt.count = 0
            heapify(values)
            self.assertLess(CountingInt.count, 2 * n)
            CountingInt.count = 0
            self.assertTrue(is_heap(values))
            self.assertEqual(CountingInt.count, n - 1)

    def test_every_order_of_small_lists_with_ties(self):
        for n in range(7):
            for values in itertools.product((-1, 0, 1), repeat=n):
                for kind in ("min", "max"):
                    self.assert_builds(values, kind)

    def test_large_input(self):
        rng = random.Random(7)
        self.assert_builds([rng.randint(-10**9, 10**9) for _ in range(200_000)])


class TestBadInput(HeapCase):
    def test_bad_values_leave_list_unchanged(self):
        for bad in (True, 1.0, float("nan"), "3", None):
            for call in (is_heap, first_violation, heapify, sort_in_place):
                values = [3, 2, 1, bad]
                with self.assertRaises(ValueError):
                    call(values)
                self.assertEqual(values[:3], [3, 2, 1])
                self.assertIs(values[3], bad)

    def test_bad_kind(self):
        for kind in ("MIN", "", None, 1):
            for call in (is_heap, first_violation, heapify):
                with self.assertRaises(ValueError):
                    call([2, 1], kind)
            with self.assertRaises(ValueError):
                replace_at([1, 2], 0, 1, kind)
            with self.assertRaises(ValueError):
                is_tree_heap(None, kind)

    def test_bad_arity(self):
        for arity in (1, 0, -2, 2.0, True, None):
            for call in (is_heap, first_violation, heapify):
                with self.assertRaises(ValueError):
                    call([2, 1], "min", arity)

    def test_not_a_list(self):
        for values in ((1, 2), "12", None):
            for call in (is_heap, first_violation, heapify, sort_in_place):
                with self.assertRaises(ValueError):
                    call(values)
            with self.assertRaises(ValueError):
                replace_at(values, 0, 1)


class TestAdversarial(HeapCase):
    def test_astronomical_arity(self):
        # Every value after the root is its child.
        values = [5, 4, 3, 2, 1]
        heapify(values, "min", 10**30)
        self.assertEqual(values[0], 1)
        self.assertEqual(sorted(values), [1, 2, 3, 4, 5])
        self.assertTrue(is_heap(values, "min", 10**30))
        self.assertEqual(first_violation([1, 2, 0], "min", 10**30), 2)

    def test_replace_with_an_equal_value_moves_nothing(self):
        for kind in ("min", "max"):
            values = [4, 4, 4, 4, 4]
            marker = values[3]
            replace_at(values, 3, marker, kind)
            self.assertEqual(values, [4, 4, 4, 4, 4])

    def test_search_backs_up_several_levels(self):
        edges = [(0, 1), (1, 2), (2, 3), (0, 4)]
        self.assertTrue(is_dfs_order(5, edges, [0, 1, 2, 3, 4]))
        self.assertFalse(is_dfs_order(5, edges, [0, 1, 2, 4, 3]))
        self.assertFalse(is_dfs_order(5, edges, [0, 1, 2, 3]))


class TestSortInPlace(HeapCase):
    def test_small(self):
        for values in ([], [1], [2, 1], [1, 2, 3], [3, 3, 1], [0, -1, 5, -1]):
            work = list(values)
            self.assertIsNone(sort_in_place(work))
            self.assertEqual(work, sorted(values))

    def test_random(self):
        rng = random.Random(3)
        for _ in range(1500):
            values = [rng.randint(-9, 9) for _ in range(rng.randint(0, 30))]
            work = list(values)
            sort_in_place(work)
            self.assertEqual(work, sorted(values))


class TestReplaceAt(HeapCase):
    def test_up_down_and_same(self):
        for index, value in ((5, 0), (0, 9), (2, 2), (5, 5), (1, 100)):
            values = [1, 3, 2, 7, 4, 5]
            expected = list(values)
            expected[index] = value
            self.assertIsNone(replace_at(values, index, value))
            self.assertEqual(sorted(values), sorted(expected))
            self.assertEqual(brute_violations(values, "min", 2), [])

    def test_bad_index_or_value(self):
        for index, value in ((-1, 0), (3, 0), (True, 0), (1.0, 0), (0, 1.5), (0, True)):
            values = [1, 2, 3]
            with self.assertRaises(ValueError):
                replace_at(values, index, value)
            self.assertEqual(values, [1, 2, 3])
        with self.assertRaises(ValueError):
            replace_at([], 0, 1)

    def test_logarithmic_number_of_comparisons(self):
        n = 2**12 - 1  # Eleven steps lead from the root to a leaf.
        for index, value in ((0, n + 1), (n - 1, -1)):
            values = [CountingInt(v) for v in range(n)]
            CountingInt.count = 0
            replace_at(values, index, CountingInt(value))
            self.assertLessEqual(CountingInt.count, 2 * 11 + 1)
            self.assertTrue(is_heap(values))

    def test_random(self):
        rng = random.Random(4)
        for _ in range(3000):
            kind = rng.choice(["min", "max"])
            n = rng.randint(1, 20)
            # A sorted list is a heap. Random swaps that keep it valid add variety.
            values = sorted((rng.randint(-9, 9) for _ in range(n)), reverse=kind == "max")
            for _ in range(10):
                i, j = rng.randrange(n), rng.randrange(n)
                values[i], values[j] = values[j], values[i]
                if brute_violations(values, kind, 2):
                    values[i], values[j] = values[j], values[i]
            index, value = rng.randrange(n), rng.randint(-10, 10)
            expected = list(values)
            expected[index] = value
            replace_at(values, index, value, kind)
            self.assertEqual(sorted(values), sorted(expected))
            self.assertEqual(brute_violations(values, kind, 2), [])


class TestTree(HeapCase):
    def test_small_trees(self):
        self.assertIs(is_tree_heap(None), True)
        self.assertIs(is_tree_heap(TreeNode(1)), True)
        self.assertIs(is_tree_heap(TreeNode(1, TreeNode(1), TreeNode(2))), True)
        self.assertIs(is_tree_heap(TreeNode(1, TreeNode(1), TreeNode(0))), False)
        self.assertIs(is_tree_heap(TreeNode(3, TreeNode(2)), "max"), True)

    def test_shape(self):
        # A right child without a left child is a hole.
        self.assertFalse(is_tree_heap(TreeNode(1, None, TreeNode(2))))
        # Slots 0, 1, 2, 5: the left subtree has no children, but the right has.
        self.assertFalse(is_tree_heap(tree_from_slots({0: 1, 1: 2, 2: 3, 5: 4})))
        # Slots 0, 1, 3: the last level starts before the level above is full.
        self.assertFalse(is_tree_heap(tree_from_slots({0: 1, 1: 2, 3: 3})))

    def test_random_against_slots(self):
        rng = random.Random(6)
        for _ in range(3000):
            n = rng.randint(1, 12)
            slots = {i: v for i, v in enumerate(sorted(rng.randint(0, 9) for _ in range(n)))}
            if rng.random() < 0.4:
                slots[rng.randrange(n)] = rng.randint(0, 9)
            if n > 2 and rng.random() < 0.4:
                # Move the last leaf to a random free slot under an existing node.
                value = slots.pop(n - 1)
                free = [c for i in slots for c in (2 * i + 1, 2 * i + 2) if c not in slots]
                slots[rng.choice(free)] = value
            size = len(slots)
            complete = set(slots) == set(range(size))
            expected = complete and not brute_violations(
                [slots[i] for i in range(size)], "min", 2
            )
            self.assertIs(is_tree_heap(tree_from_slots(slots)), expected, slots)

    def test_deep_chain(self):
        root = node = TreeNode(0)
        for value in range(1, 20_000):
            node.left = TreeNode(value)
            node = node.left
        self.assertFalse(is_tree_heap(root))

    def test_bad_trees(self):
        loop = TreeNode(1)
        loop.left = loop
        shared = TreeNode(2)
        late_bad = TreeNode(5, TreeNode(1), TreeNode(True))
        for root in (loop, TreeNode(1, shared, shared), TreeNode("1"), late_bad):
            with self.assertRaises(ValueError):
                is_tree_heap(root)


class TestValidMaxHeaps(HeapCase):
    def test_example(self):
        options = [[9, 7, 8, 3, 6, 5], [9, 5, 8, 7, 1, 2], [9, 8, 7, 8, 8, 7]]
        self.assertEqual(valid_max_heaps(options), [0, 2])

    def test_edges(self):
        self.assertEqual(valid_max_heaps([]), [])
        self.assertEqual(valid_max_heaps([[], [1], [1, 2], [2, 2]]), [0, 1, 3])

    def test_bad_input(self):
        for options in (None, "x", [(2, 1)], [[1, 2], [True]]):
            with self.assertRaises(ValueError):
                valid_max_heaps(options)


class TestMaxHeapAfterBuild(HeapCase):
    def test_example(self):
        values = [3, 9, 2, 1, 4, 5]
        self.assertEqual(max_heap_after_build(values), [9, 4, 5, 1, 3, 2])
        self.assertEqual(values, [3, 9, 2, 1, 4, 5])

    def test_returns_a_new_list(self):
        for values in ([], [1], [2, 1]):
            result = max_heap_after_build(values)
            self.assertEqual(result, values)
            self.assertIsNot(result, values)

    def test_left_child_wins_a_tie(self):
        # The two children are equal numbers that can be told apart.
        class Tagged(int):
            pass

        left, right = Tagged(5), Tagged(5)
        result = max_heap_after_build([1, left, right])
        self.assertIs(result[0], left)
        self.assertIs(result[2], right)

    def test_random_against_brute_force(self):
        rng = random.Random(66)
        for _ in range(3000):
            values = [rng.randint(-5, 5) for _ in range(rng.randint(0, 20))]
            self.assertEqual(max_heap_after_build(values), brute_build(values), values)

    def test_bad_input(self):
        for values in ((1, 2), [1, 2.0], None):
            with self.assertRaises(ValueError):
                max_heap_after_build(values)


class TestDfsOrder(HeapCase):
    RING = [(0, 1), (1, 3), (3, 2), (2, 0)]

    def test_examples(self):
        self.assertIs(is_dfs_order(4, self.RING, [0, 1, 3, 2]), True)
        self.assertIs(is_dfs_order(4, self.RING, [0, 2, 3, 1]), True)
        self.assertIs(is_dfs_order(4, self.RING, [0, 1, 2, 3]), False)

    def test_backing_up(self):
        star = [(0, 1), (0, 2), (1, 3)]
        self.assertTrue(is_dfs_order(4, star, [0, 1, 3, 2]))
        self.assertTrue(is_dfs_order(4, star, [0, 2, 1, 3]))
        self.assertFalse(is_dfs_order(4, star, [0, 1, 2, 3]))

    def test_short_long_repeated_and_wrong_start(self):
        edges = [(0, 1), (1, 2)]
        self.assertTrue(is_dfs_order(3, edges, [0, 1, 2]))
        for order in ([], [0], [0, 1], [1, 0, 2], [0, 1, 1], [0, 1, 2, 0],
                      [0, 1, 0], [2, 1, 2]):  # repeats that hide a gap
            self.assertIs(is_dfs_order(3, edges, order), False, order)

    def test_unreached_nodes(self):
        self.assertTrue(is_dfs_order(1, [], [0]))
        self.assertTrue(is_dfs_order(3, [(1, 2)], [0]))
        self.assertFalse(is_dfs_order(3, [(1, 2)], [0, 1, 2]))

    def test_self_loops_and_repeated_edges(self):
        self.assertTrue(is_dfs_order(2, [(0, 0), (0, 1), (1, 0), [0, 1]], [0, 1]))

    def test_bad_input(self):
        cases = [
            (0, [], []), (True, [], [0]), (2.0, [], [0]),
            (2, None, [0]), (2, [], (0,)),
            (2, [(0, -1)], [0]), (2, [(0, 2)], [0]), (2, [(0,)], [0]),
            (2, [(0, 1.0)], [0]), (2, [5], [0]),
            (2, [(0, 1)], [0, -1]), (2, [(0, 1)], [0, 2]),
            (2, [(0, 1)], [1, True]),
        ]
        for n, edges, order in cases:
            with self.assertRaises(ValueError, msg=(n, edges, order)):
                is_dfs_order(n, edges, order)

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(700):
            n = rng.randint(1, 6)
            pairs = list(itertools.combinations(range(n), 2))
            edges = [pair for pair in pairs if rng.random() < 0.45]
            good = all_dfs_orders(n, set(edges))
            for size in range(len(next(iter(good))) - 1, len(next(iter(good))) + 2):
                if size < 1 or size > n:
                    continue
                for tail in itertools.permutations(range(1, n), size - 1):
                    order = [0, *tail]
                    self.assertIs(
                        is_dfs_order(n, edges, order), tuple(order) in good,
                        (n, edges, order),
                    )

    def test_long_chain_and_wide_star(self):
        n = 200_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertTrue(is_dfs_order(n, chain, list(range(n))))
        star = [(0, i) for i in range(1, n)]
        self.assertTrue(is_dfs_order(n, star, [0, *range(n - 1, 0, -1)]))


if __name__ == "__main__":
    unittest.main()
