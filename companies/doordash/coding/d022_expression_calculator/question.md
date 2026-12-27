# d022: Calculator without parentheses

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE | level untagged | round phone screen (Code Craft), 60 minutes, tagged medium | reported month untagged | mentions 1, a single report

**Source:** a reported DoorDash interview (month untagged). Only a short summary was available. It gives the four operators, integer operands, no parentheses and the usual precedence. The function names, examples, limits, variants and follow-ups are mine, and they follow the standard form of this problem.

## Problem

You receive an arithmetic expression as a string. It holds whole numbers joined by add, subtract, multiply and divide. There are no parentheses.

Multiply and divide are done before add and subtract. Operators of the same rank are done from left to right. Division between whole numbers drops the fraction, so `7/2` is `3`.

Write `calculate(expression)`, which returns the value as an integer.

The summary prints the operators as `+`, `−`, `×` and `÷`. Accept those signs, and also accept the keyboard forms `-`, `*` and `/`.

## Examples

The source shows no examples. All of these are mine.

| `expression` | Result | Reason |
|---|---|---|
| `"3+2*2"` | `7` | The product is done first. |
| `"3 + 2 × 2"` | `7` | The printed sign means the same thing, and spaces are ignored. |
| `"14-3/2"` | `13` | `3/2` drops its fraction and gives `1`. |
| `"8/3*3"` | `6` | `8/3` is done first and gives `2`. |
| `"2-3-4"` | `-5` | Subtraction runs from left to right. |
| `"0-7/2"` | `-3` | The division comes first and gives `3`. |
| `"42"` | `42` | One number is a full expression. |
| `"5/0"` | `ZeroDivisionError` | There is no value to return. |
| `"3+"` | `ValueError` | The last operator has no right side. |

## Constraints

The source gives no limits. These are my working limits.

- The string has at most 1,000,000 characters.
- Each number has at most 100 digits.
- Input can be malformed, and the function must report it.

## Variants

The source shows no variants. These three are mine.

1. **Exact division:** Write `calculate_exact(expression)`. It accepts the same strings and keeps fractions, and it returns a `fractions.Fraction`.
   - `"7/2"` gives `Fraction(7, 2)`.
   - `"1/3*3"` gives `Fraction(1, 1)`.
2. **Signed numbers:** Write `calculate_signed(expression)`. Each number may have one `+` or `-` of its own in front of it. Division drops the fraction, so the result moves toward zero.
   - `"-7/2"` gives `-3`.
   - `"3--2"` gives `5`.
   - `"2*-3"` gives `-6`.
3. **Parentheses:** Write `calculate_with_parentheses(expression)`. Numbers have no sign of their own here, and a group in parentheses can stand wherever a number can. Groups can be nested 100,000 levels deep.
   - `"2*(3+4)"` gives `14`.
   - `"(1-8)/2"` gives `-3`.
   - `"((5))"` gives `5`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. How much memory does your solution need besides the input? Can it be constant?
2. What should division do when one side is negative? Does the choice matter in the base problem?
3. The expression arrives in chunks, and a number can be cut in two. What changes?
4. How would you add a power operator that groups from right to left?
5. The same expression has variables and must be evaluated for millions of rows. What would you do?
6. Why not call Python's `eval`?
7. What would change in a language with 64-bit integers?

## Assumptions

1. **Division rule:** Integer division drops the fraction, so it rounds toward zero. The source does not state a rule. This one matches the standard form of the problem.
2. **Operator characters:** `-` and `−` (U+2212) mean subtract, `*` and `×` (U+00D7) mean multiply, and `/` and `÷` (U+00F7) mean divide. They can be mixed.
3. **Digits:** Only the ten ASCII digits count as digits. Leading zeros are fine, so `"007"` is `7`. Decimal points are an error.
4. **Spaces:** The ordinary space is ignored between numbers, operators and parentheses. It ends a number, so `"1 2"` is an error. Tabs and other blank characters are errors.
5. **Signs:** The base problem and variants 1 and 3 have no signed numbers, so `"-3"` and `"2*-3"` are errors there. In variant 2, a number has at most one sign, so `"3--2"` is fine and `"3---2"` is an error. Spaces may follow a sign.
6. **Malformed input:** An empty or blank string, a missing number, a missing operator, unbalanced or empty parentheses, or an unknown character raises `ValueError`. Two groups side by side, as in `"(1)(2)"`, do not mean multiply and raise `ValueError`.
7. **Division by zero:** It raises `ZeroDivisionError`. This includes a right side that becomes zero, such as `"1/(2-2)"`. When a string is malformed and also divides by zero, either error is acceptable.
8. **Zero result:** `"0-1/2"` gives `0`, because `1/2` is `0`. There is no negative zero.
