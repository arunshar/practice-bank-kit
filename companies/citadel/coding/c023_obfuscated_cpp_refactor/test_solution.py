"""Tests for c023. The *_listing functions are ports of the C++ listings."""
import random
import time
import unittest

from solution import leaf_node, root_node

TOP = 1_000_000_000


def root_node_listing(output):
    """Port of the C++ root_node. Python's >> on a negative int also keeps the sign."""
    depth = 1 << 5
    branch = 2.0
    mask = (depth >> 5) - 1
    left_child = mask
    heap_size = len(output)
    parity = heap_size & 1
    checksum = mask
    visited = [mask] * heap_size
    for level, right_child in enumerate(output):
        checksum += int(branch ** (level % 5)) * right_child
        for parent in range(level + 1, heap_size):
            weight = int(output[parent] ** (branch - 1.0))
            gap = weight - right_child
            sign = gap >> (depth - 1)
            gap &= ~sign
            visited[level] ^= (visited[level] ^ gap) & -(visited[level] < gap)
        carry = visited[level]
        left_child += (carry - left_child) & -(carry > left_child)
    parity ^= checksum & 1
    if parity > 1:
        left_child = ~left_child
    return (left_child << 1) >> 1


def leaf_node_listing(output):
    """Port of the C++ leaf_node."""
    subtree = 0
    pivot = output[0] if output else 0
    for level, node in enumerate(output):
        gap = int(2.0 ** (level & 0)) * (node - pivot)
        subtree += gap & ~(gap >> 31)
        pivot ^= pivot ^ node
    return subtree


def second_listing(output):
    """Port of the C++ second_listing::root_node."""
    leaf = 0
    for start, node in enumerate(output):
        stop = next((k for k in range(start, len(output)) if output[k] < node), len(output))
        for k in range(start, stop):
            gap = output[k] - node
            leaf ^= (leaf ^ gap) & -int(leaf < gap)
    ff = 0
    while ff <= leaf // max(ff, 1):
        if ff * ff == leaf:
            return ff * ff
        ff += 1
    return leaf


def search_one(values):
    """Try every pair of positions."""
    best = 0
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            best = max(best, values[j] - values[i])
    return best


def search_many(values, start=0):
    """Try every set of pairs that do not overlap."""
    best = 0
    for i in range(start, len(values)):
        for j in range(i + 1, len(values)):
            best = max(best, values[j] - values[i] + search_many(values, j))
    return best


# (list, root_node, leaf_node)
EXAMPLES = [
    ([1, 5, 3, 6, 4], 5, 7),  # the list and the first number come from the source
    ([4, 9, 2, 6, 11, 3], 9, 14),
    ([12, 8, 5, 1], 0, 0),
    ([7, 7, 7], 0, 0),
    ([], 0, 0),
    ([6], 0, 0),
    ([3, 10, 1, 5], 7, 11),
    ([0, TOP, 0, TOP, 0, TOP], TOP, 3 * TOP),
]


class ExampleTests(unittest.TestCase):
    def test_root_node_examples(self):
        for values, want, _ in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(root_node(values), want)

    def test_leaf_node_examples(self):
        for values, _, want in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(leaf_node(values), want)

    def test_ports_give_the_example_answers(self):
        for values, one, many in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(root_node_listing(values), one)
                self.assertEqual(leaf_node_listing(values), many)
                self.assertEqual(second_listing(values), one)


class EdgeTests(unittest.TestCase):
    def test_two_values(self):
        self.assertEqual((root_node([1, 2]), leaf_node([1, 2])), (1, 1))
        self.assertEqual((root_node([2, 1]), leaf_node([2, 1])), (0, 0))
        self.assertEqual((root_node([2, 2]), leaf_node([2, 2])), (0, 0))

    def test_largest_value_before_smallest(self):
        self.assertEqual(root_node([9, 1, 4]), 3)
        self.assertEqual(leaf_node([9, 1, 4]), 3)

    def test_answer_uses_first_and_last_positions(self):
        self.assertEqual(root_node([1, 5, 4, 8]), 7)
        self.assertEqual(leaf_node([1, 5, 4, 8]), 8)

    def test_best_sale_comes_before_the_lowest_value(self):
        # The lowest value is 0, but the best pair is 2 and 9.
        self.assertEqual(root_node([2, 9, 0, 6]), 7)
        self.assertEqual(leaf_node([2, 9, 0, 6]), 13)
        # The highest value also comes first here, so neither extreme is used.
        self.assertEqual(root_node([20, 3, 11, 1, 8]), 8)

    def test_flat_stretches_do_not_reset_the_answer(self):
        self.assertEqual(root_node([4, 4, 1, 1, 5, 5, 5, 0, 0]), 4)
        self.assertEqual(leaf_node([4, 4, 1, 1, 5, 5, 5, 0, 0]), 4)

    def test_perfect_square_answers(self):
        # A rewrite must not return the square root when the profit is a square.
        for values, want in (([1, 2], 1), ([1, 5], 4), ([1, 10], 9), ([0, 961_000_000], 961_000_000)):
            with self.subTest(values=values):
                self.assertEqual(root_node(values), want)
                self.assertEqual(second_listing(values), want)

    def test_range_limits_are_accepted(self):
        self.assertEqual(root_node([0, TOP]), TOP)
        self.assertEqual(leaf_node([0, TOP]), TOP)
        self.assertEqual(root_node([TOP, 0]), 0)

    def test_input_is_unchanged(self):
        values = [5, 1, 6, 2]
        root_node(values)
        leaf_node(values)
        self.assertEqual(values, [5, 1, 6, 2])

    def test_bad_values_raise(self):
        for function in (root_node, leaf_node):
            for bad in ([-1], [3, -1], [TOP + 1], [1, 2.0], [True], [1, "2"], [None]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)


    def test_long_falling_list_earns_nothing(self):
        values = list(range(12_000, -1, -1))
        self.assertEqual((root_node(values), leaf_node(values)), (0, 0))
        self.assertEqual((root_node(tuple(values[-3:])), leaf_node(tuple(values[-3:]))), (0, 0))

    def test_digit_strings_from_any_script_raise(self):
        for function in (root_node, leaf_node):
            for bad in ("12", ["\u0661"], [1, "\uff19"], [float("nan")], [float("inf")]):
                with self.subTest(function=function.__name__, bad=ascii(bad)):
                    with self.assertRaises(ValueError):
                        function(bad)


class RandomTests(unittest.TestCase):
    def test_against_listing_and_search(self):
        rng = random.Random(23)
        for round_number in range(1500):
            top = 5 if round_number % 2 == 0 else TOP
            values = [rng.randint(0, top) for _ in range(rng.randint(0, 8))]
            with self.subTest(values=values):
                self.assertEqual(root_node_listing(values), search_one(values))
                self.assertEqual(root_node(values), search_one(values))
                self.assertEqual(second_listing(values), search_one(values))
                self.assertEqual(leaf_node_listing(values), search_many(values))
                self.assertEqual(leaf_node(values), search_many(values))

    def test_long_list_is_fast(self):
        rng = random.Random(7)
        values = [rng.randint(1, TOP - 1) for _ in range(12_000)]
        values[0], values[-1] = 0, TOP
        start = time.perf_counter()
        self.assertEqual(root_node(values), TOP)
        self.assertGreaterEqual(leaf_node(values), TOP)
        self.assertLess(time.perf_counter() - start, 1.5)


if __name__ == "__main__":
    unittest.main()
