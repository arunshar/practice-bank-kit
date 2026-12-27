# m009: Evaluate an arithmetic expression string

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE, MLE, Infra Eng | level E6 (one phone screen) | rounds phone screen and onsite coding | reported Jun 2026 and Sep 2026 | mentions 4

**Source:** a reported Meta interview (Jun 2026 and Sep 2026). Two of the four mentions have a full question card. The other two are a short summary and a short guide. Neither card gave hints or test cases.

## Problem

You receive a string `expression` that holds an arithmetic expression. It contains non-negative integers, spaces and the operators `+`, `-`, `*` and `/`. It has no parentheses.

Write `calculate(expression)` and return the integer value of the expression.

- `*` and `/` bind tighter than `+` and `-`.
- Operators of equal precedence run from left to right.
- Each division drops the fraction, so it truncates toward zero.
- A number can have several digits, and spaces can appear around numbers and operators.

The base form promises a valid expression. One reported phone screen warned that the input may be invalid, so agree on that behavior before you write code. This bank raises `ValueError` for invalid input.

## Examples

These examples come from the source:

| expression | result |
|---|---|
| `"3+2*2"` | `7` |
| `" 3/2 "` | `1` |
| `" 3/2"` | `1` |
| `" 3+5 / 2"` | `5` |
| `"10/2+1*3+5"` | `13` |

The source states 13 for the last row under real division. Truncating division gives the same value, because 10/2 is whole.

These examples are mine:

| expression | result |
|---|---|
| `"1-2-3"` | `-4` |
| `"100/10/5"` | `2` |
| `"7/2*2"` | `6` |
| `"1-7/2"` | `-2` |
| `"0-2147483647-1"` | `-2147483648` |

## Constraints

- `1 <= len(expression) <= 100000`
- Each integer lies in `[0, 2^31 - 1]`.
- A signed 32-bit integer can hold every partial value and the final answer of the base form.

## Variants

1. **Strict line with real division (Jun 2026, machine learning phone screen):** Write `evaluate_line(line)`, which returns the text to print. Division is real division. A whole result prints as an integer, and any other result prints as a decimal. Print `Invalid` for another character, a misplaced operator, a division by zero or an empty expression. Unary signs are not supported. The source gives `10/2+1*3+5` with output `13`, and it lists `1++2`, `*1+2`, `1+` and `-1+2` as invalid. The candidate only recalled the sample shape and the warning about invalid input. The detailed rules come from the question card built around that report.
2. **Parentheses:** Write `calculate_with_parentheses(expression)`. The source gives `"(1+(4+5+2)-3)+(6+8)"` with result `23`. The guide also mentions unary minus inside parentheses, so this version accepts unary minus. My examples are `"(-3)"` with result `-3` and `"-(2+3)"` with result `-5`.
3. **Exponent:** Write `calculate_with_power(expression)`, which adds `^`. The source names this operator and gives no example. My examples are `"2^3^2"` with result `512` and `"-2^2"` with result `-4`.
4. **Changed precedence or evaluation order:** The guide says that Meta versions can change these rules, and it does not state the new rules. The third follow-up covers this case.

The E6 candidate compared the September question to LeetCode 224, which has parentheses. The question card for the same report matches LeetCode 227, which has none. The reports do not settle which form was asked, so practice both.

## Follow-ups

1. Support `^` with its own precedence.
2. Support a double minus, so that `--5` is `5` and `1--2` is `3`. The source names `--` and the values are mine.
3. Support custom operator definitions. Write `evaluate_with_operators(expression, operators)`, where a table maps each symbol to its precedence, its function and its grouping direction.
4. Explain how your code respects precedence. In the June 2026 report the interviewer interrupted a recursive solution to ask about this.

## Assumptions

1. **Division:** The reports conflict. `calculate` and the integer variants truncate toward zero after each division. Only `evaluate_line` uses real division.
2. **Invalid input:** The integer functions raise `ValueError`. `evaluate_line` returns the text `Invalid`.
3. **Division by zero:** It is invalid even when a later factor is zero, as in `5/0*0`.
4. **Empty input:** An empty string or a string of spaces is invalid.
5. **Spaces:** Only the plain space character is ignored. A tab or a newline is invalid, so a script must remove the line ending first. A space inside a number, as in `1 2`, is invalid.
6. **Digits:** Only the ten ASCII digits count. Leading zeros are allowed, so `007` is 7.
7. **Unary signs:** The base form and `evaluate_line` reject them. The other functions accept unary minus wherever a number can start, and it can repeat. Unary plus is invalid everywhere.
8. **Implicit products:** `2(3)`, `(1)(2)` and `()` are invalid.
9. **Decimal output:** The source only says "decimal". This bank rounds to 12 places after the point, sends an exact tie to the even digit, and drops trailing zeros. A value that rounds to a whole number prints as an integer, and the text is never `-0`.
10. **Exact values:** `evaluate_line` computes with exact fractions and rounds once at the end.
11. **Exponent rules:** `^` groups from the right and binds tighter than unary minus. A negative exponent is invalid, and `0^0` is 1.
12. **Large powers:** When the base has absolute value 2 or more, a power is invalid if exponent times the bit length of the base exceeds 100000. A product of exactly 100000 is allowed.
13. **Custom tables:** A symbol is one character that is not a digit, a parenthesis or whitespace. Precedence starts at 1, and a higher value binds tighter. Operators that share a precedence must share a grouping direction, or the table is invalid. Unary minus works only when `-` is in the table, and it has precedence 3. Only operators above 3 run before it.
14. **Size:** Integers above the stated range are still evaluated exactly, but the time bounds assume the stated range.
