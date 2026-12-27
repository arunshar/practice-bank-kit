import ast
import random
import unittest

from solution import find_expression, find_expression_any_order


def read_expression(text):
    """Return (value, leaves from left to right). Reject anything but + - *."""

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value, [node.value]
        if (
            isinstance(node, ast.UnaryOp)
            and isinstance(node.op, ast.USub)
            and isinstance(node.operand, ast.Constant)
        ):
            return -node.operand.value, [-node.operand.value]
        if isinstance(node, ast.BinOp):
            x, left = walk(node.left)
            y, right = walk(node.right)
            if isinstance(node.op, ast.Add):
                return x + y, left + right
            if isinstance(node.op, ast.Sub):
                return x - y, left + right
            if isinstance(node.op, ast.Mult):
                return x * y, left + right
        raise AssertionError(f"unexpected syntax in {text!r}")

    return walk(ast.parse(text, mode="eval").body)


def brute_values(numbers, any_order):
    """Every value from repeatedly replacing two entries by one result."""
    if len(numbers) == 1:
        return {numbers[0]}
    values = set()
    n = len(numbers)
    for i in range(n):
        for j in range(n):
            if i == j or (not any_order and j != i + 1):
                continue
            x, y = numbers[i], numbers[j]
            for result in (x + y, x - y, x * y):
                rest = list(numbers)
                rest[i] = result
                del rest[j]
                values |= brute_values(rest, any_order)
    return values


class Base(unittest.TestCase):
    def check_fixed(self, numbers, target):
        text = find_expression(numbers, target)
        self.assertIsInstance(text, str, (numbers, target))
        self.assertEqual(read_expression(text), (target, list(numbers)))

    def check_any(self, numbers, target):
        text = find_expression_any_order(numbers, target)
        self.assertIsInstance(text, str, (numbers, target))
        value, leaves = read_expression(text)
        self.assertEqual(value, target)
        self.assertEqual(sorted(leaves), sorted(numbers))


class FixedOrderTests(Base):
    def test_examples(self):
        self.check_fixed([1, 2, 3], 9)
        self.check_fixed([1, 2, 3], 7)
        self.check_fixed([1, 3, 2], -4)
        self.check_fixed([2, 2, 2], 8)
        self.assertIsNone(find_expression([1, 2, 3], 100))
        self.assertIsNone(find_expression([2, 3, 10], 4))

    def test_right_grouping_of_subtraction(self):
        self.check_fixed([10, 4, 3], 9)
        self.check_fixed([10, 4, 3], 3)

    def test_zero_cases(self):
        self.check_fixed([0, 7, 9], 0)
        self.check_fixed([7, 9, 0], 0)
        self.check_fixed([5, 5, 8], 0)
        self.check_fixed([8, 5, 5], 0)
        self.assertIsNone(find_expression([0, 0, 0], 1))

    def test_negative_inputs_and_exact_division(self):
        self.check_fixed([-3, -4, 5], 60)
        self.check_fixed([-2, 3, 4], -14)
        self.check_fixed([5, -3, -2], 10)
        # -7 // 2 rounds, so a rounded quotient must not be taken as a match.
        self.assertIsNone(find_expression([2, -4], -7))

    def test_one_and_two_numbers(self):
        self.assertEqual(read_expression(find_expression([5], 5)), (5, [5]))
        self.assertIsNone(find_expression([5], -5))
        self.check_fixed([-5], -5)
        self.check_fixed([2, 5], -3)
        self.assertIsNone(find_expression([2, 5], 3))
        self.assertIsNone(find_expression([2, 5], 25))

    def test_negative_inputs_are_parenthesized(self):
        self.assertEqual(find_expression([-3], -3), "(-3)")
        self.assertEqual(find_expression([-1], -1), "(-1)")
        self.assertIn("(-3)", find_expression([2, -3, 4], 2 + 3 + 4))
        self.assertIn("(-3)", find_expression_any_order([2, -3], 5))

    def test_every_number_must_be_used(self):
        self.assertIsNone(find_expression([6, 100, 100], 6 + 100))
        self.assertIsNone(find_expression([1, 2, 50], 3))

    def test_large_integers_stay_exact(self):
        big = 10**20
        self.check_fixed([big, big, 1], big * big + 1)
        self.assertIsNone(find_expression([big, big, 1], big * big + 2))

    def test_many_zeros(self):
        text = find_expression([0] * 60, 0)
        self.assertEqual(text.count("0"), 60)
        self.assertIsNone(find_expression([0] * 60, 1))

    def test_zero_in_the_middle(self):
        self.check_fixed([4, 0, 9], 4)
        self.check_fixed([4, 0, 9], -5)
        self.check_fixed([4, 0, 9], 36)  # (4 - 0) * 9
        self.assertIsNone(find_expression([4, 0, 9], 1))

    def test_negative_target_and_negative_factors(self):
        self.check_fixed([-2, -3, -4], -24)
        self.check_fixed([-2, -3, -4], 14)  # -2 * (-3 + -4)
        self.check_fixed([-2, -3, -4], -2)  # -2 * (-3 - -4)
        self.assertIsNone(find_expression([-2, -3, -4], 24))

    def test_four_numbers_with_duplicates_and_negative_parts(self):
        # (2 - 5) * (5 - 2) passes through a negative value on the left side.
        self.check_fixed([2, 5, 5, 2], -9)
        self.assertIsNone(find_expression([2, 2, 2, 2], 100))
        self.assertIsNone(find_expression_any_order([2, 2, 2, 2], 100))

    def test_negative_divisor_in_the_last_step(self):
        self.check_fixed([-3, 2], -6)
        self.check_fixed([7, -2], -14)
        self.check_fixed([-1, -9], 9)
        # 9 // -2 is -5, and -2 * -5 is 10, so a rounded quotient must not match.
        self.assertIsNone(find_expression([-2, -5], 9))

    def test_longest_allowed_number(self):
        big = 10**4300 - 1
        self.check_fixed([big, 1, 1], big)
        self.check_fixed([-big, 1], -big + 1)

    def test_invalid_input(self):
        for numbers, target in (
            ([], 0),
            ([1, 2.0, 3], 6),
            ([1, 2, 3], 6.0),
            ([1, True, 3], 4),
            ([1, "2", 3], 6),
        ):
            with self.assertRaises(ValueError):
                find_expression(numbers, target)

    def test_input_is_not_changed(self):
        numbers = [3, 1, 2]
        find_expression(numbers, 9)
        find_expression_any_order(numbers, 9)
        self.assertEqual(numbers, [3, 1, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(150):
            numbers = [rng.randint(-6, 6) for _ in range(rng.randint(1, 5))]
            reachable = brute_values(numbers, any_order=False)
            sample = rng.sample(sorted(reachable), min(12, len(reachable)))
            for target in sample + list(range(-12, 13)):
                if target in reachable:
                    self.check_fixed(numbers, target)
                else:
                    self.assertIsNone(find_expression(numbers, target))


class AnyOrderTests(Base):
    def test_examples(self):
        self.check_any([2, 3, 10], 4)
        self.check_any([1, 2, 3], 9)
        self.assertIsNone(find_expression_any_order([1, 2, 3], 100))

    def test_both_subtraction_orders(self):
        self.check_any([2, 5], 3)
        self.check_any([2, 5], -3)

    def test_duplicates_are_separate_numbers(self):
        self.check_any([2, 2, 2], 8)
        self.check_any([4, 1, 4, 1], 9)
        self.check_any([3, 3, 8, 8], 0)
        self.assertIsNone(find_expression_any_order([5, 5], 5))

    def test_target_needs_a_split_two_and_two(self):
        # (1 + 6) * (2 + 9) mixes positions on both sides of the last step.
        self.check_any([1, 2, 6, 9], 77)
        self.check_any([0, 0, 0, 5], -5)

    def test_one_number(self):
        self.check_any([-5], -5)
        self.assertIsNone(find_expression_any_order([5], -5))

    def test_invalid_input(self):
        for numbers, target in (([], 0), ([1, 0.5], 1), ([1, 2], None), ([False], 0)):
            with self.assertRaises(ValueError):
                find_expression_any_order(numbers, target)

    def test_random_against_brute_force(self):
        rng = random.Random(220)
        for size, rounds in ((1, 5), (2, 20), (3, 40), (4, 12)):
            for _ in range(rounds):
                numbers = [rng.randint(-5, 6) for _ in range(size)]
                reachable = brute_values(numbers, any_order=True)
                sample = rng.sample(sorted(reachable), min(12, len(reachable)))
                for target in sample + list(range(-12, 13)):
                    if target in reachable:
                        self.check_any(numbers, target)
                    else:
                        self.assertIsNone(find_expression_any_order(numbers, target))


if __name__ == "__main__":
    unittest.main()
