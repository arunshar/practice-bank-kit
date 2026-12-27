# u009: Evaluate nested add and sub expressions

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** senior | **Round:** phone screen, 60 minutes | **Reported month:** May and Jun 2026 (last asked 8 Jun 2026) | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Uber interview (Jun 2026). The source gave the question in full. A trend guide also lists the question with two reports, one from May 2026 and one from Jun 2026.

## Problem

You receive one string that holds an expression in function-call form. Write `evaluate(expression: str) -> int`, which returns its integer value.

- `add(a, b)` stands for $a + b$.
- `sub(a, b)` stands for $a - b$.
- Each argument is an integer or another `add` or `sub` expression. The nesting can go to any depth.

The interviewer usually says the task out loud, gives two or three examples and does not define the format. You are expected to ask about the format and to write the parser yourself. The Assumptions section fixes each open point for this entry.

## Examples

These examples come from the source.

| Input | Output |
|---|---|
| `"add(1, 2)"` | `3` |
| `"sub(3, 1)"` | `2` |
| `"add(1, sub(3, 1))"` | `3` |
| `"add(add(1, 1), 2)"` | `4` |
| `"sub(add(2, 3), sub(4, 1))"` | `2` |

These examples are mine.

| Input | Output | What it checks |
|---|---|---|
| `"sub(1, 3)"` | `-2` | the order of the arguments |
| `"sub(-3, -10)"` | `7` | negative integers |
| `"  add ( 1 , sub( 3 ,1 ) )  "` | `3` | spaces between tokens |
| `"42"` | `42` | a bare integer |

## Constraints

The source gives no limits for the function-call form. This entry uses the limits that the source gives for the infix variant.

- The length of the string is from $1$ to $3 \cdot 10^5$.
- Every number and every partial result fits in a signed 32-bit integer.
- The nesting depth is limited only by the length of the string.

## Variants

1. **Infix form (LeetCode 224):** Write `calculate(s: str) -> int` for ordinary arithmetic text with digits, `+`, `-`, round brackets and spaces. There is no multiplication or division.
   - You may not call `eval` or any other built-in expression evaluator.
   - A minus sign can stand before an operand, so `"-1"` and `"-(2 + 3)"` are legal.
   - A plus sign is only a binary operator, so `"+1"` and `"+(2 + 3)"` are not legal.
   - Two operators never stand next to each other.
   - The input is valid, its length is from $1$ to $3 \cdot 10^5$, and every number and partial result fits in a signed 32-bit integer.
   - The source gives three results: `"1 + 1"` is `2`, `" 2-1 + 2 "` is `3`, and `"(1+(4+5+2)-3)+(6+8)"` is `23`.

## Follow-ups

These follow-ups come from the source.

1. Add input validation to the function-call form. It must catch brackets that do not match, unknown operators and arguments that are not integers. State first whether bad input returns null or raises an error. The function for the null form is `evaluate_or_none(expression)`.
2. Extend the infix form with `*` and `/`, first without brackets (LeetCode 227) and then with them (LeetCode 772). The function is `calculate_four_operators(s)`. Ask which form the interviewer wants before you add precedence rules. Question u064 is the form without brackets.

These follow-ups are mine.

3. What happens when the calls are nested 100,000 levels deep?
4. How would you add a new operator such as `mul`, or one that takes a different number of arguments?
5. What changes if the text arrives as a stream and does not fit in memory?

## Assumptions

The source leaves several points open. This entry makes the following choices.

- **Spaces:** Spaces are legal between any two tokens and at both ends. A space inside a name or inside a number is not legal. The page advises collecting digits across whitespace, which could mean that `"1 2"` is 12. This entry reads it as two numbers with no operator, so it is malformed. A tab or a newline is malformed too.
- **Integers:** An integer is an optional minus sign followed directly by one or more ASCII digits. So `-3` is legal, while `- 3`, `--3` and `+3` are malformed in the function-call form. Leading zeros are fine, so `007` is `7`.
- **Bare integer:** A string such as `"42"` is a legal expression and returns `42`.
- **Zero length:** An empty string, a string of only spaces, and an empty argument as in `add(1,)` are malformed.
- **Names:** Names are lowercase and exact. `ADD` and `mul` are unknown operators. A minus sign before a call, as in `-add(1, 2)`, is malformed.
- **Arguments:** Each operator takes exactly two arguments.
- **Trailing text:** Nothing except spaces may follow the complete expression.
- **Bad input:** `evaluate`, `calculate` and `calculate_four_operators` raise `ValueError`. `evaluate_or_none` returns `None`.
- **Infix minus sign:** A leading minus is legal only at the start of the text or right after `(`, and spaces may follow it. So `1-(-2)` is legal, while `1--2`, `2*-3` and `--1` are malformed.
- **Touching operands:** `2(3)` and `(2)(3)` are malformed, because there is no implied multiplication.
- **Division:** Division drops the fraction and rounds toward zero. The source does not state a rule here, so confirm it. Division by zero raises `ZeroDivisionError`. Text that is malformed and also divides by zero raises whichever error the scan meets first.
