# b006: Evaluate an integer expression, with and without parentheses

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, including an e-commerce team | **Level:** not stated | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** Aug 2026 | **Mentions:** 5 | **Difficulty:** hard

**Source:** a reported ByteDance interview (Aug 2026). This entry merges a question page, a listing card and one experience report. The listing card gave only a short summary. Only part of the experience report was available, and its hints and test cases were missing. The candidate wrote only that the task was integer arithmetic and that the follow-up asked how to handle parentheses. The detailed rules, the limits and the first two examples come from the practice version attached to that report.

## Problem

Write `calculate(s: str) -> int`. The string `s` holds one arithmetic expression, and the function returns its integer value.

- The expression contains non-negative integers, the operators `+`, `-`, `*` and `/`, round brackets and spaces. Numbers can have several digits, and brackets can be nested.
- A minus sign can also stand in front of an operand, as in `-(2+3)`.
- Brackets are worked out first. Multiplication and division come next, and addition and subtraction come last.
- Operators of equal rank are applied from left to right.
- Division drops the fraction and so rounds toward zero. For example, `-3 / 2` is `-1`.

The interviewer picks which form to ask, and the reports describe a form without brackets as well. Ask which form is wanted before you write code.

## Examples

The first two examples come from the source with their results.

| Input | Output |
|---|---|
| `"2*(3+4)-5/2"` | `12` |
| `" 6-4 / 2"` | `4` |

The next three inputs come from the source without results. The results here follow from the rules above.

| Input | Output | What it checks |
|---|---|---|
| `"(2+3)*(4-1)"` | `15` | brackets on both sides of `*` |
| `"3+5/2"` | `5` | rank and rounding |
| `"3+ -2"` | `1` | a sign right after an operator |

These examples are mine.

| Input | Output | What it checks |
|---|---|---|
| `"100/10/5"` | `2` | equal rank from left to right |
| `"-(2+3)*2"` | `-10` | a sign before a bracket |
| `"20/(2+3)*(1-3)"` | `-8` | a bracket after `/` and after `*` |

## Constraints

- The expression has at most $10^5$ characters.
- Every number in the input and the final answer fit in a signed 32-bit integer. The source makes no such promise about intermediate values.
- The input is a valid expression, and it never divides by zero.

These limits come from the experience report. The question page and the listing card state no limits.

## Variants

1. **No parentheses:** The expression has the four operators and no brackets. The function is `calculate_no_parentheses(s)`, and it raises `ValueError` when it meets a bracket. One candidate reported this as the main question of the interview.
2. **Parentheses:** The expression also has nested brackets. A unary minus can appear at the start or right after `(`.
3. **Full infix:** The expression mixes spaces, numbers of several digits and possibly nested brackets. The source reports this as the hardest form. The interviewer wants every edge case named before any code is written.

## Follow-ups

These follow-ups come from the source.

1. Add unary minus.
2. Add `^` as an exponent operator that is right-associative. The function is `calculate_with_power(s)`.
3. The code handles only the four operators. Explain how you would support brackets. The question page and the experience report both say that the interviewer wanted only a spoken answer here.

These follow-ups are mine.

4. How does the code report malformed text, such as `"1+"` or `"()"`?
5. What changes in a language with fixed-width integers?

## Assumptions

The source leaves several points open. This entry makes the following choices.

- **Rounding:** Division rounds toward zero in every variant. The question page tells the candidate to confirm this rule. An exact division has no fraction to drop, so `6/-3` is `-2`.
- **Signs:** A `+` or `-` where an operand is expected is a sign. It can follow any operator, and signs can repeat. So `2*-3` is `-6` and `2--3` is `5`.
- **Unary minus and `^`:** The exponent binds tighter than a minus on its left, as in Python. So `-2^2` is `-4` and `(-2)^2` is `4`.
- **Exponents:** An exponent of zero gives `1`, and `0^0` is `1`. A negative exponent raises `ValueError`, even for a base of `1`.
- **Size of powers:** A power raises `OverflowError` when the bit length of its base times the exponent is above 100,000. A base of `-1`, `0` or `1` is exempt. The limit keeps `9^9^9` from using all the memory. It covers each power alone and does not bound a product of powers.
- **Zero length:** Empty text, text with only spaces, and empty brackets `()` raise `ValueError`.
- **Touching operands:** Two operands need an operator between them. So `1 2`, `2(3)` and `(2)(3)` raise `ValueError`, and there is no implied multiplication.
- **Characters:** Only the ten ASCII digits, the operators, brackets and the space character are legal. A tab, a newline, a decimal point or a non-ASCII digit raises `ValueError`. Leading zeros are fine, so `007` is `7`.
- **Division by zero:** The input promises that it never happens. The code raises `ZeroDivisionError` if it does. Text that is both malformed and divides by zero raises whichever error the scan meets first.
