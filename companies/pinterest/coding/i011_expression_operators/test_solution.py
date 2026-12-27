"""Tests for i011. Run with: practicebank test i011 --target solution"""

import random
import re
import unittest
from itertools import product

from solution import (
    can_reach_left_to_right,
    left_to_right_expressions,
    precedence_expressions,
    precedence_list_expressions,
)


# ---------- independent evaluators and brute force ----------

def fold(operands, operators):
    """Evaluate strictly left to right."""
    value = operands[0]
    for op, x in zip(operators, operands[1:]):
        value = value + x if op == "+" else value - x if op == "-" else value * x
    return value


def with_precedence(operands, operators):
    """Evaluate by multiplying out each term first, then summing the terms."""
    terms = [operands[0]]
    for op, x in zip(operators, operands[1:]):
        if op == "*":
            terms[-1] *= x
        else:
            terms.append(x if op == "+" else -x)
    return sum(terms)


def brute_string(num, target, evaluate):
    """Try all 4^(n-1) fillings of the gaps between digits."""
    out = []
    if not num:
        return out
    for gaps in product(["", "+", "-", "*"], repeat=len(num) - 1):
        text = num[0] + "".join(g + d for g, d in zip(gaps, num[1:]))
        operands = re.split(r"[+*-]", text)
        if any(len(t) > 1 and t[0] == "0" for t in operands):
            continue
        if evaluate([int(t) for t in operands], re.findall(r"[+*-]", text)) == target:
            out.append(text)
    return sorted(out)


def brute_list(numbers, target, evaluate):
    out = []
    if not numbers:
        return out
    texts = [str(x) if x >= 0 else "(%d)" % x for x in numbers]
    for ops in product("+*", repeat=len(numbers) - 1):
        if evaluate(numbers, ops) == target:
            out.append(texts[0] + "".join(o + t for o, t in zip(ops, texts[1:])))
    return sorted(out)


# Every filling of "123": text -> (left-to-right value, precedence value).
TABLE_123 = {
    "123": (123, 123),
    "12+3": (15, 15), "12-3": (9, 9), "12*3": (36, 36),
    "1+23": (24, 24), "1-23": (-22, -22), "1*23": (23, 23),
    "1+2+3": (6, 6), "1+2-3": (0, 0), "1+2*3": (9, 7),
    "1-2+3": (2, 2), "1-2-3": (-4, -4), "1-2*3": (-3, -5),
    "1*2+3": (5, 5), "1*2-3": (-1, -1), "1*2*3": (6, 6),
}


class DigitString(unittest.TestCase):
    def check(self, func, num, target, expected):
        self.assertEqual(sorted(func(num, target)), sorted(expected))

    def test_source_example(self):
        self.check(left_to_right_expressions, "123", 6, ["1+2+3", "1*2*3"])
        self.assertNotIn("1*2+3", left_to_right_expressions("123", 6))
        self.assertIn("1*2+3", left_to_right_expressions("123", 5))

    def test_source_rule_example(self):
        self.assertIn("2+3*2", left_to_right_expressions("232", 10))
        self.assertNotIn("2+3*2", precedence_expressions("232", 10))

    def test_every_filling_of_123_under_both_rules(self):
        for target in range(-30, 130):
            self.check(left_to_right_expressions, "123", target,
                       [t for t, v in TABLE_123.items() if v[0] == target])
            self.check(precedence_expressions, "123", target,
                       [t for t, v in TABLE_123.items() if v[1] == target])

    def test_rules_differ(self):
        self.check(precedence_expressions, "232", 8, ["2+3*2", "2*3+2"])
        self.check(left_to_right_expressions, "232", 8, ["2*3+2"])

    def test_leading_zero(self):
        self.check(left_to_right_expressions, "105", 5,
                   ["1*0+5", "1+0*5", "1-0*5", "10-5"])
        self.check(precedence_expressions, "105", 5, ["1*0+5", "10-5"])
        for func in (left_to_right_expressions, precedence_expressions):
            self.check(func, "05", 5, ["0+5"])
            self.check(func, "00", 0, ["0+0", "0-0", "0*0"])

    def test_product_after_minus(self):
        # 1-2*3*4 is 1-24, so the sign must stay with the whole product.
        self.assertIn("1-2*3*4", precedence_expressions("1234", -23))
        self.assertIn("1-2*3*4", left_to_right_expressions("1234", -12))

    def test_single_digit_empty_and_unreachable(self):
        for func in (left_to_right_expressions, precedence_expressions):
            self.check(func, "7", 7, ["7"])
            self.check(func, "7", -7, [])  # no unary minus
            self.check(func, "0", 0, ["0"])
            self.check(func, "", 0, [])
            self.check(func, "12", 100, [])

    def test_value_may_pass_the_target_and_return(self):
        self.assertIn("9*9*0", left_to_right_expressions("990", 0))
        self.assertIn("9*9-9", precedence_expressions("999", 72))

    def test_large_operand_is_exact(self):
        self.assertIn("3456237490", precedence_expressions("3456237490", 3456237490))

    def test_all_zeros_give_every_operator_choice(self):
        for func in (left_to_right_expressions, precedence_expressions):
            for n in range(1, 7):
                found = func("0" * n, 0)
                self.assertEqual(len(found), 3 ** (n - 1))
                self.assertEqual(len(set(found)), len(found))

    def test_negative_target(self):
        self.check(left_to_right_expressions, "123", -3, ["1-2*3"])
        self.check(precedence_expressions, "123", -5, ["1-2*3"])

    def test_bad_input(self):
        for func in (left_to_right_expressions, precedence_expressions):
            for num in ("1a", "-1", "1 2", "1\u00b2", "\u0663", 12, None):
                with self.assertRaises(ValueError):
                    func(num, 1)
            for target in (1.0, "1", None, True):
                with self.assertRaises(ValueError):
                    func("1", target)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(250):
            num = "".join(rng.choice("0012345679") for _ in range(rng.randint(1, 6)))
            target = rng.randint(-15, 30)
            for func, rule in ((left_to_right_expressions, fold),
                               (precedence_expressions, with_precedence)):
                with self.subTest(num=num, target=target, func=func.__name__):
                    self.assertEqual(sorted(func(num, target)),
                                     brute_string(num, target, rule))


class NumberList(unittest.TestCase):
    def test_rules_differ(self):
        self.assertTrue(can_reach_left_to_right([2, 3, 2], 10))
        self.assertEqual(precedence_list_expressions([2, 3, 2], 10), [])
        self.assertEqual(sorted(precedence_list_expressions([2, 3, 2], 8)),
                         ["2*3+2", "2+3*2"])
        self.assertTrue(can_reach_left_to_right([1, 2, 3], 9))
        self.assertFalse(can_reach_left_to_right([1, 2, 3], 7))
        self.assertEqual(precedence_list_expressions([1, 2, 3], 7), ["1+2*3"])

    def test_no_subtraction_and_no_joining(self):
        self.assertFalse(can_reach_left_to_right([5, 3], 2))
        self.assertFalse(can_reach_left_to_right([1, 2], 12))
        self.assertEqual(precedence_list_expressions([5, 3], 2), [])
        self.assertEqual(precedence_list_expressions([1, 2], 12), [])

    def test_single_number_and_empty(self):
        self.assertTrue(can_reach_left_to_right([7], 7))
        self.assertFalse(can_reach_left_to_right([7], 8))
        self.assertFalse(can_reach_left_to_right([], 0))
        self.assertEqual(precedence_list_expressions([7], 7), ["7"])
        self.assertEqual(precedence_list_expressions([-7], -7), ["(-7)"])
        self.assertEqual(precedence_list_expressions([7], 8), [])
        self.assertEqual(precedence_list_expressions([], 0), [])

    def test_zeros(self):
        self.assertTrue(can_reach_left_to_right([7, 5, 0], 0))
        self.assertTrue(can_reach_left_to_right([7, 0, 5], 5))
        self.assertTrue(can_reach_left_to_right([7, 0, 5], 12))
        self.assertFalse(can_reach_left_to_right([7, 0], 3))
        self.assertEqual(precedence_list_expressions([7, 5, 0], 0), ["7*5*0"])
        self.assertEqual(sorted(precedence_list_expressions([0, 0], 0)), ["0*0", "0+0"])

    def test_negative_numbers(self):
        self.assertTrue(can_reach_left_to_right([10, 10, -5], 15))
        self.assertTrue(can_reach_left_to_right([2, -3], -6))
        self.assertFalse(can_reach_left_to_right([2, -3], 6))
        self.assertEqual(precedence_list_expressions([2, -3], -6), ["2*(-3)"])
        self.assertEqual(precedence_list_expressions([-2, 3], 1), ["(-2)+3"])

    def test_multi_digit_numbers_stay_whole(self):
        self.assertEqual(precedence_list_expressions([12, 10], 120), ["12*10"])

    def test_exact_division_with_negative_numbers(self):
        # Working backward, -7 divided by 2 and 7 divided by -2 are not whole.
        self.assertFalse(can_reach_left_to_right([-3, 2], -7))
        self.assertFalse(can_reach_left_to_right([-4, -2], 7))
        self.assertTrue(can_reach_left_to_right([-4, -2], 8))
        self.assertTrue(can_reach_left_to_right([3, -1, 0, -5], -5))

    def test_equal_numbers_in_a_tuple(self):
        self.assertEqual(sorted(precedence_list_expressions((2, 2, 2), 6)),
                         ["2*2+2", "2+2*2", "2+2+2"])
        self.assertTrue(can_reach_left_to_right((2, 2, 2), 8))

    def test_long_list(self):
        ones = [1] * 1500
        self.assertTrue(can_reach_left_to_right(ones, 1500))
        self.assertTrue(can_reach_left_to_right(ones, 1))
        self.assertFalse(can_reach_left_to_right(ones, 1501))
        self.assertFalse(can_reach_left_to_right(ones, 0))

    def test_input_is_not_changed(self):
        numbers = [3, 0, -2]
        can_reach_left_to_right(numbers, 1)
        precedence_list_expressions(numbers, 1)
        self.assertEqual(numbers, [3, 0, -2])

    def test_bad_input(self):
        for func in (can_reach_left_to_right, precedence_list_expressions):
            for numbers in ([1.5], [1, "2"], [True, 2], [None]):
                with self.assertRaises(ValueError):
                    func(numbers, 1)
            for target in (1.0, "1", None, True):
                with self.assertRaises(ValueError):
                    func([1], target)

    def test_random_against_brute_force(self):
        rng = random.Random(282)
        for _ in range(1500):
            numbers = [rng.randint(-4, 6) for _ in range(rng.randint(1, 7))]
            # Half of the targets come from a real filling, so both answers occur.
            ops = [rng.choice("+*") for _ in numbers[1:]]
            target = rng.choice([rng.randint(-20, 40), fold(numbers, ops)])
            with self.subTest(numbers=numbers, target=target):
                self.assertEqual(can_reach_left_to_right(numbers, target),
                                 bool(brute_list(numbers, target, fold)))
                self.assertEqual(sorted(precedence_list_expressions(numbers, target)),
                                 brute_list(numbers, target, with_precedence))


if __name__ == "__main__":
    unittest.main()
