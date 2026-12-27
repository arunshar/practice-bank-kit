import random
import sys
import unittest
from itertools import combinations, product

from solution import (
    count_combinations,
    parse_input,
    solve,
    unique_combinations,
    unique_combinations_of_size,
    unique_combinations_plain,
)

SOURCE_NUMBERS = [-1, 0, 1, 2, -1, 3]
SOURCE_ANSWER = [
    [-1, -1, 0, 1, 2],
    [-1, -1, 0, 3],
    [-1, -1, 1, 2],
    [-1, -1, 3],
    [-1, 0, 2],
    [-1, 2],
    [0, 1],
    [1],
]


def brute_force(numbers, target, include_empty=False):
    """Try every subset of positions, drop repeats with a set, then sort."""
    ordered = sorted(numbers)
    seen = set()
    for size in range(0 if include_empty else 1, len(ordered) + 1):
        for chosen in combinations(ordered, size):
            if sum(chosen) == target:
                seen.add(chosen)
    return [list(chosen) for chosen in sorted(seen)]


def textbook_positive_only(numbers, target):
    """The usual all-positive code, with both early exits left in."""
    ordered = sorted(numbers)
    found = []

    def extend(start, remaining, path):
        if remaining == 0 and path:
            found.append(path)
            return
        for i in range(start, len(ordered)):
            if i > start and ordered[i] == ordered[i - 1]:
                continue
            if ordered[i] > remaining:
                break
            extend(i + 1, remaining - ordered[i], path + [ordered[i]])

    extend(0, target, [])
    return found


class BaseProblem(unittest.TestCase):
    # Both searches must give identical lists.
    def check(self, numbers, target, expected):
        for search in (unique_combinations, unique_combinations_plain):
            with self.subTest(search=search.__name__):
                self.assertEqual(search(numbers, target), expected)

    def test_source_example_full_list(self):
        self.check(SOURCE_NUMBERS, 1, SOURCE_ANSWER)
        self.assertEqual(brute_force(SOURCE_NUMBERS, 1), SOURCE_ANSWER)

    def test_negative_target_continues_after_a_hit(self):
        self.check([-3, -1, 0, 1], -3, [[-3], [-3, -1, 0, 1], [-3, -1, 1], [-3, 0]])

    def test_partial_sum_above_a_negative_target_can_recover(self):
        self.check([-2, -1], -3, [[-2, -1]])

    def test_target_zero_leaves_out_the_empty_combination(self):
        self.check([2, -2, 5], 0, [[-2, 2]])
        self.check([1, 2], 0, [])

    def test_repeated_zeros(self):
        self.check([0, 0, 0], 0, [[0], [0, 0], [0, 0, 0]])

    def test_equal_values_are_separate_elements(self):
        self.check([1, 1, 1], 2, [[1, 1]])
        self.check([1, 1, 1], 3, [[1, 1, 1]])
        self.check([1, 1, 1], 4, [])

    def test_order_is_numeric(self):
        self.check([10, 2, 9, 1, -10, 20], 11,
                   [[-10, 1, 20], [-10, 2, 9, 10], [1, 10], [2, 9]])

    def test_single_element_and_empty_input(self):
        self.check([5], 5, [[5]])
        self.check([5], -5, [])
        self.check([], 0, [])
        self.check([], 3, [])

    def test_last_element_is_used(self):
        self.check([-50, 50], 50, [[50]])
        self.check([-50, 50], 0, [[-50, 50]])

    def test_input_is_not_changed(self):
        numbers = [3, -1, 2]
        unique_combinations(numbers, 2)
        unique_combinations_plain(numbers, 2)
        self.assertEqual(numbers, [3, -1, 2])

    def test_results_are_independent_lists(self):
        first, second = unique_combinations([0, 0], 0)
        first.append(99)
        self.assertEqual(second, [0, 0])

    def test_include_empty(self):
        self.assertEqual(unique_combinations([2, -2], 0, include_empty=True), [[], [-2, 2]])
        self.assertEqual(unique_combinations([], 0, include_empty=True), [[]])
        self.assertEqual(unique_combinations([1], 1, include_empty=True), [[1]])

    def test_rejects_values_that_are_not_integers(self):
        for numbers, target in (([1.5], 1), (["1"], 1), ([True], 1), ([1], 1.0), ([1], None)):
            with self.subTest(numbers=numbers, target=target):
                for search in (unique_combinations, unique_combinations_plain):
                    with self.assertRaises(ValueError):
                        search(numbers, target)
                with self.assertRaises(ValueError):
                    count_combinations(numbers, target)

    def test_twenty_elements_with_few_answers_is_quick(self):
        self.assertEqual(unique_combinations(list(range(31, 51)), 81), [
            [31, 50], [32, 49], [33, 48], [34, 47], [35, 46],
            [36, 45], [37, 44], [38, 43], [39, 42], [40, 41],
        ])

    def test_two_hundred_zeros_stay_within_the_recursion_limit(self):
        self.assertEqual([len(c) for c in unique_combinations([0] * 200, 0)], list(range(1, 201)))

    def test_every_short_array(self):
        # Every array of up to 4 values from -2 to 2, with every target it could reach.
        for size in range(5):
            for numbers in product(range(-2, 3), repeat=size):
                for target in range(-2 * size - 1, 2 * size + 2):
                    self.assertEqual(
                        unique_combinations(numbers, target), brute_force(numbers, target),
                        (numbers, target))

    def test_search_enters_only_prefixes_of_answers(self):
        # A wrong lookahead index keeps the output right and only adds dead branches,
        # so this test counts the calls of the inner search.
        rng = random.Random(420)
        for _ in range(200):
            numbers = [rng.randint(-9, 9) for _ in range(rng.randint(1, 9))]
            target = rng.randint(-12, 12)
            calls = 0

            def count_calls(frame, event, _argument):
                nonlocal calls
                if event == "call" and frame.f_code.co_name == "extend":
                    calls += 1

            previous = sys.getprofile()
            sys.setprofile(count_calls)
            try:
                found = unique_combinations(numbers, target)
            finally:
                sys.setprofile(previous)
            prefixes = {tuple(c[:end]) for c in found for end in range(1, len(c) + 1)}
            self.assertEqual(calls, len(prefixes) + 1, (numbers, target))

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(2500):
            numbers = [rng.randint(-5, 5) for _ in range(rng.randint(1, 9))]
            target = rng.randint(-10, 10)
            with self.subTest(numbers=numbers, target=target):
                expected = brute_force(numbers, target)
                self.assertEqual(unique_combinations(numbers, target), expected)
                self.assertEqual(unique_combinations_plain(numbers, target), expected)
                self.assertEqual(count_combinations(numbers, target), len(expected))
                with_empty = brute_force(numbers, target, include_empty=True)
                self.assertEqual(
                    unique_combinations(numbers, target, include_empty=True), with_empty)
                self.assertEqual(
                    count_combinations(numbers, target, include_empty=True), len(with_empty))

    def test_random_over_the_full_value_range(self):
        rng = random.Random(7)
        for _ in range(150):
            numbers = [rng.randint(-50, 50) for _ in range(rng.randint(8, 12))]
            target = rng.randint(-200, 200)
            with self.subTest(numbers=numbers, target=target):
                self.assertEqual(
                    unique_combinations(numbers, target), brute_force(numbers, target))


class TextbookCuts(unittest.TestCase):
    """Backs the claim in solution.md about when the usual early exits are safe."""

    def test_safe_for_every_positive_target_tried(self):
        rng = random.Random(3)
        for _ in range(1500):
            numbers = [rng.randint(-5, 5) for _ in range(rng.randint(1, 9))]
            target = rng.randint(1, 10)
            self.assertEqual(
                textbook_positive_only(numbers, target), unique_combinations(numbers, target))

    def test_wrong_for_zero_and_negative_targets(self):
        self.assertEqual(textbook_positive_only([0, 0], 0), [[0]])
        self.assertEqual(unique_combinations([0, 0], 0), [[0], [0, 0]])
        self.assertEqual(textbook_positive_only([-2, -1], -3), [])
        self.assertEqual(unique_combinations([-2, -1], -3), [[-2, -1]])


class CountVariant(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_combinations(SOURCE_NUMBERS, 1), 8)
        self.assertEqual(count_combinations([0, 0, 0], 0), 3)
        self.assertEqual(count_combinations([0, 0, 0], 0, include_empty=True), 4)
        self.assertEqual(count_combinations([], 0), 0)
        self.assertEqual(count_combinations([1, 2], 9), 0)

    def test_twenty_distinct_values_match_the_listing(self):
        numbers = list(range(-10, 10))
        self.assertEqual(count_combinations(numbers, 0), len(unique_combinations(numbers, 0)))

    def test_long_input(self):
        # Choose a ones and a minus ones, for a from 1 to 1000.
        self.assertEqual(count_combinations([1] * 1000 + [-1] * 1000, 0), 1000)


class SizeVariant(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            unique_combinations_of_size(SOURCE_NUMBERS, 1, 3), [[-1, -1, 3], [-1, 0, 2]])
        self.assertEqual(unique_combinations_of_size(SOURCE_NUMBERS, 1, 1), [[1]])
        self.assertEqual(unique_combinations_of_size([-2, -1], -3, 2), [[-2, -1]])

    def test_size_zero_and_size_too_large(self):
        self.assertEqual(unique_combinations_of_size([1, -1], 0, 0), [[]])
        self.assertEqual(unique_combinations_of_size([1, -1], 1, 0), [])
        self.assertEqual(unique_combinations_of_size([1, -1], 0, 3), [])

    def test_rejects_a_bad_size(self):
        for size in (-1, 1.0, True, None):
            with self.subTest(size=size), self.assertRaises(ValueError):
                unique_combinations_of_size([1, 2], 3, size)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(1500):
            numbers = [rng.randint(-5, 5) for _ in range(rng.randint(1, 8))]
            target = rng.randint(-10, 10)
            size = rng.randint(0, len(numbers) + 1)
            expected = [c for c in brute_force(numbers, target, True) if len(c) == size]
            with self.subTest(numbers=numbers, target=target, size=size):
                self.assertEqual(
                    unique_combinations_of_size(numbers, target, size), expected)


class TextFormat(unittest.TestCase):
    def test_source_example_as_text(self):
        self.assertEqual(
            solve("6\n-1 0 1 2 -1 3\n1\n"),
            "-1 -1 0 1 2\n-1 -1 0 3\n-1 -1 1 2\n-1 -1 3\n-1 0 2\n-1 2\n0 1\n1")

    def test_no_answer_is_an_empty_string(self):
        self.assertEqual(solve("2\n1 2\n50\n"), "")
        self.assertEqual(solve("2\n1 2\n0\n"), "")

    def test_parse_accepts_the_exact_limits(self):
        self.assertEqual(parse_input("1 -50 -200"), ([-50], -200))
        self.assertEqual(parse_input("1 50 200"), ([50], 200))
        self.assertEqual(parse_input("20 " + "7 " * 20 + "+7"), ([7] * 20, 7))

    def test_parse_rejects_bad_input(self):
        bad = {
            "empty": "",
            "zero length": "0 5",
            "negative length": "-1 5",
            "too long": "21 " + "1 " * 21 + "1",
            "missing target": "2 1 2",
            "extra number": "2 1 2 3 4",
            "value too large": "1 51 1",
            "value too small": "1 -51 1",
            "target too large": "1 1 201",
            "target too small": "1 1 -201",
            "word": "1 x 1",
            "fraction": "1 1.5 1",
            "underscore": "1 1_0 1",
            "non-ASCII digit": "1 \u0663 1",
        }
        for name, text in bad.items():
            with self.subTest(name), self.assertRaises(ValueError):
                parse_input(text)


if __name__ == "__main__":
    unittest.main()
