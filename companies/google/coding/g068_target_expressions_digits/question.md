# g068: Target expressions from ordered digits

**Metadata:** kind coding | topic backtracking and recursion | roles SWE (useful for Research Engineer coding rounds) | level not stated | round onsite coding | reported Aug 2026 (last asked Aug 2026) | mentions 1

**Source note:** This comes from a reported Google interview (Aug 2026). It is a single report, and the reporter tagged it medium difficulty with array, backtracking, DP and math labels.

## Problem

You get a short list of digits in a fixed order and an integer target. You may place either `+` or `*` between every pair of neighboring digits, and you may add parentheses anywhere. The digits must stay in their given order. Normal precedence applies, so `*` binds tighter than `+` unless parentheses say otherwise.

Return every expression built this way whose value equals the target.

The interviewer starts with exactly three digits. At that size you can list all operator choices and groupings by hand. The second part asks you to generalize to N digits, and it points toward memoization and dynamic programming without fixing the exact DP state.

## Examples

| Digits | Target | Expected output |
| --- | --- | --- |
| [2, 3, 4] | 14 | `2 * (3 + 4)` and `2 + 3 * 4` |

For reference, the six distinct three-digit shapes on [2, 3, 4] have these values: `2 + 3 + 4` is 9, `2 * 3 * 4` is 24, `2 + 3 * 4` is 14, `2 * 3 + 4` is 10, `(2 + 3) * 4` is 20, and `2 * (3 + 4)` is 14. Only two of them hit 14.

## Variants

1. **Three digits (warm-up):** Solve the problem for exactly three digits by direct enumeration.
2. **N digits (main version):** Solve it for any number of digits, with each digit used exactly once in order.
3. **Concatenation allowed:** Neighboring digits may join into one multi-digit number, such as `12 + 3` from [1, 2, 3]. This is a bank addition. The report did not mention concatenation.
4. **Skipping allowed:** Some digits may be left out, but the kept digits stay in order.
5. **Existence or count only:** Return only whether the target is reachable, or only how many distinct expressions reach it. This is also a bank addition.

## Follow-ups

1. Generalize from three digits to N digits. What is the DP state, and why is it correct?
2. Must every digit be used? How does the answer change if digits can be skipped?
3. Which parenthesizations count as distinct? For example, are `(2 + 3) + 4` and `2 + (3 + 4)` the same answer?
4. How do you handle duplicate expressions and duplicate values that appear from different split points?
5. What is the running time, given that the output itself can be exponential in N?

## Assumptions

**Assumptions:**

- Each input item is a single digit from 0 to 9. Inputs outside that range raise an error.
- In the base problem every digit is used exactly once, in the given order, and digits do not concatenate. Variants 3 and 4 lift those two rules separately.
- The operators are only `+` and `*`. There is no subtraction, division or unary minus, so every value is a non-negative integer.
- Two expressions are the same answer when they print the same after removing every redundant pair of parentheses. So `(2 + 3) + 4` and `2 + (3 + 4)` both become `2 + 3 + 4` and count once.
- Each answer is printed in that minimal-parentheses form with one space around each operator, such as `2 * (3 + 4)`.
- The output is a sorted list of strings, so the order is deterministic. Empty input returns an empty list.
- A single digit is a valid expression on its own, so [7] with target 7 returns `7`.
- In the concatenation variant a multi-digit operand may not start with 0, so `05` is never an operand.
