# i011: Insert operators between numbers to hit a target

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** MLE and SWE | **Level:** not stated | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** Sep 2026 | **Mentions:** 3 | **Difficulty:** medium

**Source:** This is a reported Pinterest interview (Sep 2026). The source gave the rules, one worked example and preparation notes. It gave no numeric limits. The question belongs to the LC 282 family.

## Problem

You receive a string `num` made of digits and an integer `target`. In each gap between two neighboring digits you may write `+`, `-` or `*`. You may also leave the gap empty, and then the digits on both sides belong to the same operand. The digits keep their order, and every digit is used.

Return every expression whose value equals `target`.

The interviewer may use either of two evaluation rules, so ask which one applies before you code.

- **Left to right:** Operators apply in the order in which they appear, with no precedence. Under this rule `2+3*2` means `(2+3)*2`, which is 10. This is the simplified Pinterest form and the base problem here.
- **Normal precedence:** Multiplication happens before addition and subtraction. Under this rule `2+3*2` is 8. This is Variant 1.

**Signature:** `left_to_right_expressions(num, target)` returns a list of strings in any order.

## Examples

The first two rows come from the source. The other rows were written for this bank.

| `num` | `target` | Rule | Result |
|---|---|---|---|
| `"123"` | `6` | left to right | `["1+2+3", "1*2*3"]` |
| `"123"` | `6` | left to right | `"1*2+3"` is not in the result, because its value is 5 |
| `"232"` | `8` | left to right | `["2*3+2"]` |
| `"232"` | `8` | normal precedence | `["2+3*2", "2*3+2"]` |
| `"105"` | `5` | left to right | `["1*0+5", "1+0*5", "1-0*5", "10-5"]` |
| `"105"` | `5` | normal precedence | `["1*0+5", "10-5"]` |
| `"00"` | `0` | either rule | `["0+0", "0-0", "0*0"]` |
| `"7"` | `-7` | either rule | `[]` |

## Constraints

- An operand with two or more digits may not start with `0`. This rule comes from the source.
- The source states no bound on the length of `num` or on the size of `target`. Ask for both.
- The size of the output can grow exponentially with the length of `num`.

## Variants

1. **Normal precedence on a digit string:** The input and the placement rules stay the same, but `*` binds tighter than `+` and `-`. The function is `precedence_expressions(num, target)`.
2. **Number list, yes or no (onsite form):** The input is a list of numbers in a fixed order and a target. Only `+` and `*` may go between the numbers. There is no subtraction, and numbers do not join. Return whether strict left-to-right evaluation can reach the target. The function is `can_reach_left_to_right(numbers, target)`.
3. **Number list, all expressions (follow-up to Variant 2):** Leave the first function as it is. Write a second function with the same parameters that uses normal precedence and returns every matching expression. The function is `precedence_list_expressions(numbers, target)`.

These examples for the list form were written for this bank.

| `numbers` | `target` | Variant 2 | Variant 3 |
|---|---|---|---|
| `[2, 3, 2]` | `10` | `True` | `[]` |
| `[2, 3, 2]` | `8` | `True` | `["2+3*2", "2*3+2"]` |
| `[1, 2, 3]` | `7` | `False` | `["1+2*3"]` |
| `[7, 5, 0]` | `0` | `True` | `["7*5*0"]` |
| `[2, -3]` | `-6` | `True` | `["2*(-3)"]` |
| `[5, 3]` | `2` | `False` | `[]` |

## Follow-ups

The first follow-up comes from the source. The second and third turn notes from the source into questions. The last two were added for this bank.

1. What are the time and space costs of each version?
2. Can you stop a branch as soon as its running value passes the target?
3. What does the normal-precedence version have to remember that the left-to-right version does not?
4. How would you answer the yes or no question for a list with a thousand small numbers?
5. What changes in a language with fixed-width integers?

## Assumptions

- **Joining digits:** Digits may join under both evaluation rules. The source's notes count joining as one of the four choices at each gap, and they also ask for the zero check in the left-to-right version.
- **Zero:** The operand `0` is legal alone. Operands such as `05` and `00` are not.
- **No unary minus:** An expression starts with an operand, so `"7"` with target `-7` gives an empty list.
- **Empty input:** An empty string gives an empty list. An empty number list gives `False` in Variant 2 and an empty list in Variant 3.
- **Single operand:** One digit or one number is a complete expression, and it matches when it equals the target.
- **Order and duplicates:** The result may be in any order. Each expression appears once.
- **Text format:** Expressions contain no spaces. In Variant 3 a negative number is written in parentheses, as in `2*(-3)`.
- **Negative numbers:** The list form accepts negative numbers and zero. The source leaves this open.
- **Repeated numbers:** Equal numbers at different positions are separate, and all of them are used.
- **Bad input:** A character outside the ten ASCII digits raises `ValueError`. A target or a list item that is not an integer also raises it, and a boolean counts as bad input.
- **Number size:** Arithmetic is exact at every size. Python refuses by default to print an integer with more than 4300 digits, so Variant 3 does not support such list items.
