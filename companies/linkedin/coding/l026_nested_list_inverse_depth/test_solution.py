"""Tests for l026: Nested list sum weighted by inverse depth."""

import copy
import itertools
import json
import random
import unittest

from solution import (
    depth_sum,
    inverse_depth_sum,
    inverse_depth_sum_any_element,
    inverse_depth_sum_text,
)

LIST_FUNCTIONS = (inverse_depth_sum, inverse_depth_sum_any_element, depth_sum)


def integers_with_depth(nested, depth=1):
    """Every (value, depth) pair, found by plain recursion."""
    pairs = []
    for element in nested:
        if isinstance(element, list):
            pairs += integers_with_depth(element, depth + 1)
        else:
            pairs.append((element, depth))
    return pairs


def deepest_element(nested, depth=1):
    """Depth of the deepest element of any kind, or 0 for an empty list."""
    best = 0
    for element in nested:
        best = max(best, depth)
        if isinstance(element, list):
            best = max(best, deepest_element(element, depth + 1))
    return best


def brute(nested, max_depth=None):
    """Two separate passes that apply the weight formula directly."""
    pairs = integers_with_depth(nested)
    if max_depth is None:
        max_depth = max((d for _, d in pairs), default=0)
    return sum(v * (max_depth - d + 1) for v, d in pairs)


def random_nested(rng, levels):
    result = []
    for _ in range(rng.randint(0, 4)):
        if levels > 1 and rng.random() < 0.5:
            result.append(random_nested(rng, levels - 1))
        else:
            result.append(rng.randint(-9, 9))
    return result


def chain(depth, value):
    """One integer inside `depth` lists."""
    nested = [value]
    for _ in range(depth - 1):
        nested = [nested]
    return nested


class InverseDepthSumTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(inverse_depth_sum([[1, 1], 2, [1, 1]]), 8)
        self.assertEqual(inverse_depth_sum([1, [4, [6]]]), 17)

    def test_flat_list_has_weight_one(self):
        self.assertEqual(inverse_depth_sum([3, -5, 4]), 2)
        self.assertEqual(inverse_depth_sum([7]), 7)

    def test_deepest_zero_counts(self):
        self.assertEqual(inverse_depth_sum([5, [0]]), 10)
        self.assertEqual(inverse_depth_sum([5, [[0]], [1]]), 17)

    def test_empty_lists_do_not_raise_the_depth(self):
        self.assertEqual(inverse_depth_sum([1, []]), 1)
        self.assertEqual(inverse_depth_sum([1, [[]]]), 1)
        self.assertEqual(inverse_depth_sum([[[[]]], 2, [3]]), 7)

    def test_no_integers(self):
        for nested in ([], [[]], [[], [[]]]):
            self.assertEqual(inverse_depth_sum(nested), 0)

    def test_negative_values(self):
        self.assertEqual(inverse_depth_sum([-1, [-4, [6]]]), -5)

    def test_elements_after_an_inner_list(self):
        self.assertEqual(inverse_depth_sum([[2, [3], 4], 5, [6]]), 42)

    def test_only_deep_integers(self):
        self.assertEqual(inverse_depth_sum([[[9]]]), 9)

    def test_shared_inner_list_counts_each_time(self):
        shared = [1, 2]
        self.assertEqual(inverse_depth_sum([shared, 10, shared]), 26)


class OtherListVariantTests(unittest.TestCase):
    def test_any_element_examples(self):
        self.assertEqual(inverse_depth_sum_any_element([1, [[]]]), 2)
        self.assertEqual(inverse_depth_sum_any_element([1, []]), 1)
        self.assertEqual(inverse_depth_sum_any_element([[1, 1], 2, [1, 1]]), 8)
        self.assertEqual(inverse_depth_sum_any_element([1, [4, [6]]]), 17)
        self.assertEqual(inverse_depth_sum_any_element([1, [2, [[[]]]]]), 10)

    def test_any_element_without_integers(self):
        self.assertEqual(inverse_depth_sum_any_element([]), 0)
        self.assertEqual(inverse_depth_sum_any_element([[], [[]]]), 0)

    def test_depth_sum(self):
        self.assertEqual(depth_sum([[1, 1], 2, [1, 1]]), 10)
        self.assertEqual(depth_sum([1, [4, [6]]]), 27)
        self.assertEqual(depth_sum([[], [[]]]), 0)


class SharedBehaviorTests(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(3000):
            nested = random_nested(rng, rng.randint(1, 6))
            pairs = integers_with_depth(nested)
            text = json.dumps(nested)
            with self.subTest(text=text):
                self.assertEqual(inverse_depth_sum(nested), brute(nested))
                self.assertEqual(inverse_depth_sum_text(text), brute(nested))
                self.assertEqual(
                    inverse_depth_sum_any_element(nested),
                    brute(nested, deepest_element(nested)),
                )
                self.assertEqual(depth_sum(nested), sum(v * d for v, d in pairs))

    def test_very_deep_input(self):
        depth = 50_000
        nested = [2, chain(depth - 1, 3)]
        self.assertEqual(inverse_depth_sum(nested), 2 * depth + 3)
        self.assertEqual(inverse_depth_sum_any_element(nested), 2 * depth + 3)
        self.assertEqual(depth_sum(nested), 2 + 3 * depth)

    def test_wide_input(self):
        nested = [10_000] * 100_000 + [[-10_000]]
        self.assertEqual(inverse_depth_sum(nested), 1_999_990_000)

    def test_input_is_not_changed(self):
        nested = [[1, []], 2, [[3], 4]]
        before = copy.deepcopy(nested)
        for function in LIST_FUNCTIONS:
            function(nested)
            self.assertEqual(nested, before)

    def test_bad_elements(self):
        for bad in (True, False, 1.0, "1", None, (1, 2), {3}):
            for nested in ([bad], [1, [2, bad]]):
                for function in LIST_FUNCTIONS:
                    with self.subTest(bad=bad, function=function.__name__):
                        with self.assertRaises(ValueError):
                            function(nested)

    def test_outer_value_must_be_a_list(self):
        for bad in (5, None, "[1]", (1, 2)):
            for function in LIST_FUNCTIONS:
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad)


class TextTests(unittest.TestCase):
    def test_examples(self):
        for text, expected in (
            ("[[1,1],2,[1,1]]", 8),
            ("[1,[4,[6]]]", 17),
            ("[3,-5,4]", 2),
            ("[5,[0]]", 10),
            ("[1,[[]]]", 1),
            ("[[],[[]]]", 0),
            ("[]", 0),
            ("[-0]", 0),
            ("[10,[-20]]", 0),
            ("[105]", 105),
        ):
            with self.subTest(text=text):
                self.assertEqual(inverse_depth_sum_text(text), expected)

    def test_blank_characters(self):
        self.assertEqual(inverse_depth_sum_text(" \n[ 1 ,\t[ 4,[6 ] ]\r]  "), 17)
        self.assertEqual(inverse_depth_sum_text("[ ]"), 0)

    def test_malformed_text(self):
        for text in (
            "", "  ", "5", "-5", "5,[1]", "5]", ",", "]", "[", "[1", "[[1]", "[1]]", "[1][2]",
            "[1],", "[1] 2", "[,]", "[,1]", "[1,]", "[1,,2]", "[1 2]", "[1[2]]",
            "[[1]2]", "[[1][2]]", "[-]", "[--1]", "[- 1]", "[+1]", "[01]",
            "[-01]", "[00]", "[1.5]", "[1e3]", "[1_0]", "[true]", "[null]",
            '["1"]', "[a]", "(1)", "[\u0661]", "[1\u0662]", "[1,\u00a02]",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    inverse_depth_sum_text(text)

    def test_not_a_string(self):
        for bad in (None, 5, [1], b"[1]"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    inverse_depth_sum_text(bad)

    def test_very_deep_text(self):
        depth = 100_000
        text = "[2," + "[" * (depth - 1) + "3" + "]" * depth
        self.assertEqual(inverse_depth_sum_text(text), 2 * depth + 3)


class AdversarialTests(unittest.TestCase):
    def test_deep_empty_chain_after_integers(self):
        depth = 5_000
        empty = []
        for _ in range(depth - 1):
            empty = [empty]
        nested = [empty, 7]
        self.assertEqual(inverse_depth_sum(nested), 7)
        self.assertEqual(depth_sum(nested), 7)
        self.assertEqual(inverse_depth_sum_any_element(nested), 7 * depth)

    def test_total_beyond_32_bits_at_the_size_limits(self):
        nested = [10_000] * 8_999 + [chain(999, 10_000)]
        expected = 10_000 * (8_999 * 1_000 + 1)
        self.assertGreater(expected, 2**31)
        self.assertEqual(inverse_depth_sum(nested), expected)
        self.assertEqual(inverse_depth_sum_text(json.dumps(nested)), expected)

    def test_every_short_text_against_the_json_parser(self):
        def only_ints_and_lists(value):
            if isinstance(value, list):
                return all(only_ints_and_lists(v) for v in value)
            return type(value) is int

        accepted = 0
        for length in range(7):
            for chars in itertools.product("[],-01 ", repeat=length):
                text = "".join(chars)
                try:
                    parsed = json.loads(text)
                except ValueError:
                    parsed = None
                if isinstance(parsed, list) and only_ints_and_lists(parsed):
                    accepted += 1
                    got = inverse_depth_sum_text(text)
                    self.assertEqual(got, brute(parsed), text)
                else:
                    with self.assertRaises(ValueError, msg=text):
                        inverse_depth_sum_text(text)
        self.assertGreater(accepted, 100)


if __name__ == "__main__":
    unittest.main()
