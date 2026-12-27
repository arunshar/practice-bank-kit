# g028: Calculator with parentheses

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE new grad | level new grad | round 4 of a four-round phone loop, each round with a behavioral part and a coding part | reported Apr 2026 to Jun 2026 | mentions 1

**Source note:** This is a reported Google interview (Sep 2026, describing a loop from Apr to Jun 2026). The candidate described the question as quite challenging. The same loop also asked g031, a modified island count (see g002) and g035.

## Problem

You receive a string that holds an arithmetic expression. The expression can contain non-negative integer literals, the binary operators `+`, `-`, `*` and `/`, the round brackets `(` and `)`, and spaces. Write a function that returns the value of the expression as an integer.

The usual precedence rules apply. Multiplication and division bind tighter than addition and subtraction, and operators of equal precedence group from left to right. A bracketed group is evaluated first and then acts like a single number.

The report gave only the one-line prompt, so the interviewer most likely expected the candidate to ask about the details. The **Assumptions:** list below fixes each detail with a stated choice.

You may not call a built-in expression evaluator such as Python's `eval`.

## Examples

| Input | Output | Note |
|---|---|---|
| `"1 + 1"` | `2` | Simple addition. |
| `" 2-1 + 2 "` | `3` | Leading, trailing and inner spaces are ignored. |
| `"(1+(4+5+2)-3)+(6+8)"` | `23` | Nested brackets with only `+` and `-`. |
| `"2*(5+5*2)/3+(6/2+8)"` | `21` | Precedence inside and outside brackets. |
| `"(2+6*3+5-(3*14/7+2)*5)+3"` | `-12` | A negative final result. |
| `"6-4/2"` | `4` | Division binds tighter than subtraction. |
| `"-(2+3)"` | `-5` | Unary minus before a bracket. |
| `"2*-3"` | `-6` | Unary minus after an operator. |
| `"7/-2"` | `-3` | Division truncates toward zero. |
| `"0"` | `0` | A single literal. |

## Variants

1. **Add and subtract only:** The expression holds `+`, `-`, brackets and unary minus, with no `*` or `/`.
2. **No brackets:** The expression holds all four operators and no brackets.
3. **Full calculator:** The expression holds all four operators and brackets. This is the base problem above.
4. **Exponent operator:** Add `^` for powers. It binds tighter than `*` and `/`, and it groups from right to left, so `2^3^2` equals `2^9`.
5. **Variables:** The expression can contain names such as `x` or `rate`, and a dictionary maps each name to a value.
6. **Exact arithmetic:** Division returns an exact rational result instead of truncating, and the input may contain decimal literals such as `1.5`.

## Follow-ups

1. What is the time and space complexity, and can you do better than linear time?
2. How would you report an invalid expression, such as unbalanced brackets, two operators in a row or a trailing operator?
3. What happens when the brackets are nested 100,000 levels deep?
4. How would you handle division by zero?
5. How would you extend the code to new operators without rewriting the parser?
6. How would you evaluate the same expression many times with different variable values?

## Assumptions

**Assumptions:**

1. The operators are `+`, `-`, `*` and `/`, plus round brackets. Other characters make the input invalid and raise `ValueError`.
2. Literals are non-negative integers with no sign and no decimal point. A minus sign in front of a number or a bracket is a unary minus. A unary plus is also allowed.
3. Spaces can appear anywhere between tokens, and they are ignored.
4. Arithmetic uses Python integers, so there is no overflow. Division truncates toward zero, which matches C, Java and the common version of this question.
5. Division by zero raises `ZeroDivisionError`.
6. An empty or all-space string is invalid and raises `ValueError`. A well-formed input is the normal case, and the base function still checks bracket balance and operator placement.
7. The input length $n$ can reach about $10^5$ characters, and bracket depth can be close to $n$, so the base solution must not rely on recursion.
