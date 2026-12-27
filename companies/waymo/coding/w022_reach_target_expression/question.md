# w022: Expression from three numbers that hits a target

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported month:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** This is a reported Waymo interview (Jul 2026). The source gave a short summary with requirements and preparation notes. It gave no examples and no numeric limits.

## Problem

You receive three numbers and a target value. You may write `+`, `-` and `*` between the numbers, and you may add parentheses wherever they form a valid expression.

Return one expression whose value is the target. If no expression reaches the target, report that clearly.

The source does not say whether the numbers must stay in the given order. Ask about this before you code. This entry uses the given order for the base problem and treats free order as a variant.

**Signature:** `find_expression(numbers, target)` returns a string, or `None` when no expression works.

## Examples

The source shows no examples. All of the examples below were written for this bank. Where several expressions work, any one of them is accepted.

| Numbers | Target | Order rule | One valid answer |
|---|---|---|---|
| `[1, 2, 3]` | `9` | given order | `(1 + 2) * 3` |
| `[1, 2, 3]` | `7` | given order | `1 + (2 * 3)` |
| `[1, 3, 2]` | `-4` | given order | `(1 - 3) * 2` |
| `[2, 2, 2]` | `8` | given order | `2 * (2 + 2)` |
| `[1, 2, 3]` | `100` | given order | `None` |
| `[2, 3, 10]` | `4` | given order | `None` |
| `[2, 3, 10]` | `4` | any order | `10 - (3 * 2)` |
| `[2, 5, 5, 2]` | `-9` | given order | `(2 - 5) * (5 - 2)` |
| `[2, 2, 2, 2]` | `100` | any order | `None` |

## Constraints

The source gives no limits. This bank uses the following rules.

- The base problem has exactly three integers. The function also accepts any count of one or more.
- The numbers and the target may be negative, zero or repeated.
- The numbers may be large, and the comparison with the target is exact.

## Variants

1. **Fixed order:** The numbers appear in the expression in the order given. This is `find_expression`.
2. **Free order:** The numbers may appear in any order. This is `find_expression_any_order`.

The source describes both rules and does not say which one the interviewer used.

## Follow-ups

1. How do you generalize from three numbers to $n$ numbers?
2. What is the complexity for $n$ numbers, and how do you avoid repeating equivalent work?
3. What changes if the numbers are not integers?

The first two follow-ups come from the source. The third one turns a clarifying point from the source into a question.

## Assumptions

- **Use of numbers:** Every number is used exactly once. A target that needs only some of the numbers returns `None`.
- **Order:** The base problem keeps the given order. The free-order variant is a separate function.
- **Duplicates:** Equal values at different positions are separate numbers, so `[2, 2, 2]` uses `2` three times.
- **Number type:** All inputs are integers. A float, a boolean, a string or an empty list raises `ValueError`.
- **Very long numbers:** Each number has at most 4300 digits, because Python refuses by default to print a longer integer.
- **Equality:** The value must match the target exactly. There is no tolerance.
- **Operators:** The three operators take two operands each. A minus sign cannot be placed in front of a number or a group, so `[5]` with target `-5` returns `None`.
- **Digits:** Numbers cannot be joined, so `2` and `5` never become `25`.
- **Ties:** Any correct expression is accepted when several exist.
- **Text format:** A negative input is written in parentheses, as in `2 - (-3)`. Extra parentheses are allowed.
- **One number:** The answer is that number when it equals the target, and `None` otherwise.
