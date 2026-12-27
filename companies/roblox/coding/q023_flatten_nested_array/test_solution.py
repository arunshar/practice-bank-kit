import copy
import itertools
import random
import unittest

from solution import (
    NestedIterator,
    flatten,
    flatten_in_place,
    flatten_to_depth,
    iter_flatten,
)

EXAMPLES = [
    ([1, [2, 3], 4], [1, 2, 3, 4]),
    ([1, [2, [3, [4]], 5], 6], [1, 2, 3, 4, 5, 6]),
    ([[[]], [], [7, []]], [7]),
    ([], []),
    ([[0, -1], [0]], [0, -1, 0]),
]
BAD_ITEMS = [True, False, None, 1.0, "1", "", (1, 2), {3}, {}]
BAD_OUTER = [None, 5, "12", (1, 2), {1: 2}, True]
DEEP = 100_000


def brute(nested):
    """Plain recursion with list joins. Only for shallow test inputs."""
    out = []
    for item in nested:
        out = out + (brute(item) if isinstance(item, list) else [item])
    return out


def brute_one_level(nested):
    out = []
    for item in nested:
        out = out + (item if isinstance(item, list) else [item])
    return out


def random_nested(rng, level):
    items = []
    for _ in range(rng.randint(0, 4)):
        if level > 0 and rng.random() < 0.5:
            items.append(random_nested(rng, level - 1))
        else:
            items.append(rng.randint(-3, 3))
    return items


def deep_list(levels):
    """[0, [0, [... [7] ..., 1], 1], 1] with the given number of wraps."""
    nested = [7]
    for _ in range(levels):
        nested = [0, nested, 1]
    return nested


def drain(iterator):
    out = []
    while iterator.hasNext():
        out.append(iterator.next())
    return out


class FlattenTest(unittest.TestCase):
    def test_examples(self):
        for nested, expected in EXAMPLES:
            with self.subTest(nested=nested):
                self.assertEqual(flatten(nested), expected)

    def test_input_is_unchanged_and_result_is_new(self):
        for nested in ([1, [2, [3]], []], [1, 2]):
            before = copy.deepcopy(nested)
            result = flatten(nested)
            self.assertIsNot(result, nested)
            result.append(99)
            self.assertEqual(nested, before)

    def test_large_integers(self):
        self.assertEqual(flatten([[10**30], -(10**30)]), [10**30, -(10**30)])

    def test_bad_items_raise(self):
        for bad in BAD_ITEMS:
            for nested in ([bad], [1, [2, [bad]]], [[], bad, 3]):
                with self.subTest(nested=nested):
                    with self.assertRaises(ValueError):
                        flatten(nested)

    def test_bad_outer_value_raises(self):
        for bad in BAD_OUTER:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    flatten(bad)

    def test_list_that_contains_itself_raises(self):
        direct = [1]
        direct.append(direct)
        inner = [2]
        outer = [1, [inner]]
        inner.append(outer)
        for nested in (direct, outer, [0, direct]):
            with self.assertRaises(ValueError):
                flatten(nested)

    def test_loop_at_the_bottom_of_a_deep_input_raises(self):
        bottom = [7]
        nested = bottom
        for _ in range(5000):
            nested = [nested]
        bottom.append(nested)
        for function in (flatten, flatten_in_place):
            with self.assertRaises(ValueError):
                function(nested)
        bottom.pop()  # break the loop again
        self.assertEqual(flatten(nested), [7])

    def test_shared_list_is_allowed(self):
        shared = [1, [2]]
        self.assertEqual(flatten([shared, shared, [shared]]), [1, 2] * 3)

    def test_equal_but_separate_lists_are_not_a_loop(self):
        nested = [1, [1, [1]]]
        nested = [nested, copy.deepcopy(nested), [copy.deepcopy(nested)]]
        self.assertEqual(flatten(nested), [1] * 9)
        self.assertEqual(drain(NestedIterator([[], [[]], [[], [[]]], 5])), [5])

    def test_shared_list_next_to_a_loop(self):
        shared = [1]
        looped = [shared, shared]
        self.assertEqual(flatten(looped), [1, 1])
        looped.append([shared, looped])
        for function in (flatten, flatten_in_place):
            with self.assertRaises(ValueError):
                function(looped)
        self.assertEqual(len(looped), 3)

    def test_deep_input(self):
        expected = [0] * DEEP + [7] + [1] * DEEP
        self.assertTrue(flatten(deep_list(DEEP)) == expected)

    def test_wide_input(self):
        nested = [[i, []] for i in range(200_000)]
        self.assertTrue(flatten(nested) == list(range(200_000)))

    def test_random_against_brute_force(self):
        rng = random.Random(40)
        for _ in range(3000):
            nested = random_nested(rng, rng.randint(0, 5))
            expected = brute(nested)
            self.assertEqual(flatten(nested), expected, nested)
            self.assertEqual(list(iter_flatten(nested)), expected, nested)
            self.assertEqual(drain(NestedIterator(nested)), expected, nested)
            self.assertEqual(flatten_to_depth(nested, 9), expected, nested)


class IterFlattenTest(unittest.TestCase):
    def test_examples(self):
        for nested, expected in EXAMPLES:
            self.assertEqual(list(iter_flatten(nested)), expected)

    def test_values_before_a_bad_item_arrive_first(self):
        iterator = iter_flatten([1, [2, "x"], 3])
        self.assertEqual(next(iterator), 1)
        self.assertEqual(next(iterator), 2)
        with self.assertRaises(ValueError):
            next(iterator)

    def test_loop_raises_before_any_value_repeats(self):
        nested = [1]
        nested.append([2, nested])
        iterator = iter_flatten(nested)
        self.assertEqual([next(iterator), next(iterator)], [1, 2])
        with self.assertRaises(ValueError):
            next(iterator)

    def test_deep_prefix(self):
        first = itertools.islice(iter_flatten(deep_list(DEEP)), 10)
        self.assertEqual(list(first), [0] * 10)

    def test_bad_outer_value_raises(self):
        for bad in BAD_OUTER:
            with self.assertRaises(ValueError):
                iter_flatten(bad)  # raises before the first next()


class NestedIteratorTest(unittest.TestCase):
    def test_examples(self):
        for nested, expected in EXAMPLES:
            with self.subTest(nested=nested):
                self.assertEqual(drain(NestedIterator(nested)), expected)

    def test_has_next_uses_up_nothing(self):
        iterator = NestedIterator([[], [1, [[2]]], []])
        for value in (1, 2):
            for _ in range(3):
                self.assertIs(iterator.hasNext(), True)
            self.assertEqual(iterator.next(), value)
        for _ in range(3):
            self.assertIs(iterator.hasNext(), False)

    def test_next_without_has_next(self):
        iterator = NestedIterator([[], [1], [[], 2]])
        self.assertEqual([iterator.next(), iterator.next()], [1, 2])
        for _ in range(2):
            with self.assertRaises(StopIteration):
                iterator.next()

    def test_only_empty_lists(self):
        iterator = NestedIterator([[], [[]], [[], [[]]]])
        self.assertIs(iterator.hasNext(), False)
        with self.assertRaises(StopIteration):
            iterator.next()

    def test_bad_item_raises_on_every_call(self):
        for bad in BAD_ITEMS:
            iterator = NestedIterator([1, [bad, 2]])
            self.assertEqual(iterator.next(), 1)
            for _ in range(2):
                with self.assertRaises(ValueError):
                    iterator.hasNext()
                with self.assertRaises(ValueError):
                    iterator.next()

    def test_bad_outer_value_raises_in_constructor(self):
        for bad in BAD_OUTER:
            with self.assertRaises(ValueError):
                NestedIterator(bad)

    def test_list_that_contains_itself_raises_on_every_call(self):
        nested = [1]
        nested.append([nested])
        iterator = NestedIterator(nested)
        self.assertEqual(iterator.next(), 1)
        for _ in range(2):
            with self.assertRaises(ValueError):
                iterator.hasNext()

    def test_shared_list_is_allowed(self):
        shared = [1, [2]]
        self.assertEqual(drain(NestedIterator([shared, [shared]])), [1, 2, 1, 2])

    def test_deep_input_and_unchanged_input(self):
        nested = deep_list(DEEP)
        expected = [0] * DEEP + [7] + [1] * DEEP
        self.assertTrue(drain(NestedIterator(nested)) == expected)
        self.assertEqual(len(nested), 3)


class FlattenToDepthTest(unittest.TestCase):
    def test_examples(self):
        nested = [1, [2, [3, [4]]]]
        expected = {
            0: [1, [2, [3, [4]]]],
            1: [1, 2, [3, [4]]],
            2: [1, 2, 3, [4]],
            3: [1, 2, 3, 4],
            4: [1, 2, 3, 4],
        }
        for depth, result in expected.items():
            with self.subTest(depth=depth):
                self.assertEqual(flatten_to_depth(nested, depth), result)

    def test_depth_zero_gives_a_new_outer_list(self):
        inner = [2]
        nested = [1, inner]
        result = flatten_to_depth(nested, 0)
        self.assertIsNot(result, nested)
        self.assertIs(result[1], inner)

    def test_limit_applies_again_after_a_deep_part(self):
        self.assertEqual(
            flatten_to_depth([[1, [2]], [3, [4]], [], [[]]], 1),
            [1, [2], 3, [4], []],
        )

    def test_random_against_repeated_single_levels(self):
        rng = random.Random(41)
        for _ in range(1500):
            nested = random_nested(rng, 4)
            before = copy.deepcopy(nested)
            expected = list(nested)
            for depth in range(6):
                self.assertEqual(flatten_to_depth(nested, depth), expected)
                expected = brute_one_level(expected)
            self.assertEqual(nested, before)

    def test_depth_just_below_the_real_nesting(self):
        nested = deep_list(DEEP)
        expected = [0] * DEEP + [7] + [1] * DEEP
        self.assertTrue(flatten_to_depth(nested, DEEP) == expected)
        almost = flatten_to_depth(nested, DEEP - 1)
        self.assertEqual(almost[DEEP], [7])
        self.assertEqual(len(almost), 2 * DEEP + 1)

    def test_kept_lists_are_not_checked(self):
        self.assertEqual(flatten_to_depth([1, [2, ["x"]]], 1), [1, 2, ["x"]])
        with self.assertRaises(ValueError):
            flatten_to_depth([1, [2, ["x"]]], 2)

    def test_bad_arguments_raise(self):
        for depth in (-1, True, 1.0, "1", None):
            with self.subTest(depth=depth):
                with self.assertRaises(ValueError):
                    flatten_to_depth([1, [2]], depth)
        for bad in BAD_OUTER:
            with self.assertRaises(ValueError):
                flatten_to_depth(bad, 1)


class FlattenInPlaceTest(unittest.TestCase):
    def test_examples(self):
        for source, expected in EXAMPLES:
            nested = copy.deepcopy(source)
            alias = nested
            self.assertIsNone(flatten_in_place(nested))
            self.assertEqual(alias, expected)

    def test_inner_lists_are_unchanged(self):
        inner = [2, [3]]
        nested = [1, inner]
        flatten_in_place(nested)
        self.assertEqual(nested, [1, 2, 3])
        self.assertEqual(inner, [2, [3]])

    def test_failure_leaves_the_list_unchanged(self):
        nested = [[1, 2], [3, None]]
        with self.assertRaises(ValueError):
            flatten_in_place(nested)
        self.assertEqual(nested, [[1, 2], [3, None]])

    def test_bad_outer_value_raises(self):
        for bad in BAD_OUTER:
            with self.assertRaises(ValueError):
                flatten_in_place(bad)


if __name__ == "__main__":
    unittest.main()
