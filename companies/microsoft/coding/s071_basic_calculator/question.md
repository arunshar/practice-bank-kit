# s071: Evaluate an expression with four operators and parentheses (Basic Calculator III)

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer, full time | **Level:** L5 | **Round:** technical screen | **Reported month:** Sep 2026, about an interview between Apr and Jun 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Microsoft interview (Sep 2026). The full problem statement, four examples and the constraints were available. The round opened with the candidate's current work and one resume project, and then moved to this problem. The candidate described a friendly interviewer who talked through the problem and helped at the hard points, and the candidate passed. The answer builds on the matching one in the Google bank.

## Problem

Write `calculate(s)`, which receives an arithmetic expression as a string and returns its value as an integer.

The string can hold these parts:

- non-negative whole numbers of one or more digits
- the operators `+`, `-`, `*` and `/`, each placed between two operands
- round brackets, which can be nested
- spaces, in any number

Multiplication and division are done before addition and subtraction. Operators of the same rank are applied from left to right. A bracketed part is worked out by itself, and its value then acts like a single number. Division keeps only the whole part of the quotient, so it rounds toward zero for negative results as well.

Do not call a built-in evaluator such as Python's `eval`.

## Examples

These four examples come from the source.

| Input | Output |
|---|---|
| `"1 + 1"` | `2` |
| `"6-4/2"` | `4` |
| `"2*(5+5*2)/3+(6/2+8)"` | `21` |
| `"(2+6* 3+5- (3*14/7+2)*5)+3"` | `-12` |

These examples were written for this bank.

| Input | Output | Note |
|---|---|---|
| `"14/3*2"` | `8` | Equal rank goes left to right, so $14/3 = 4$ comes first. |
| `"(1-8)/2"` | `-3` | The exact quotient is $-3.5$, and rounding toward zero gives $-3$. |
| `"10-(3-2)"` | `9` | The bracket changes the grouping. |
| `" 42 "` | `42` | A single number is an expression. |

## Constraints

- The length of `s` is from 1 to $10^4$.
- `s` holds only digits, spaces, `+`, `-`, `*`, `/`, `(` and `)`.
- `s` is a valid expression.
- The final value and every value on the way to it fit in a signed 32-bit integer.

## Variants

The source shows no variants. This one was written for this bank, because it is a natural next question.

1. **Signs in front of an operand:** `calculate(s, allow_unary=True)` also accepts `-` and `+` in front of a number or a bracket, as in `-(2+3)`, `2*-3` and `--3`. The sign belongs to the operand right after it, so `-7/2` means $(-7)/2$, which is $-3$.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. What happens when the brackets are nested thousands of levels deep?
2. How would you report an invalid expression?
3. How would you add a new operator, such as a power operator?
4. What would you watch for with 32-bit integers in C++ or C#?
5. How would you evaluate one expression many times with different variable values?
6. How would you test this function?

## Assumptions

1. The source promises valid input. The function still checks it and raises `ValueError` for an empty or all-space string, an unknown character, unbalanced brackets, empty brackets, a missing operand, or two operands with no operator between them.
2. By default, a sign in front of an operand is invalid, because the source allows only operators between two operands. It raises `ValueError` unless `allow_unary=True`.
3. The space is the only blank character. A tab or a line break raises `ValueError`.
4. A space ends a number, so `"1 2"` is two operands in a row and is invalid.
5. Only the ten ASCII digits count as digits. Leading zeros are allowed, so `"007"` is 7.
6. Multiplication is written with `*` every time, so `"2(3)"` and `"(1)(2)"` are invalid.
7. Division by zero raises `ZeroDivisionError`. The source does not mention it.
8. An exact quotient stays as it is, and a quotient between $-1$ and $1$ becomes 0.
9. The function does not enforce the length limit or the 32-bit limit. Python integers simply grow.
10. Brackets can be nested about as deep as the length allows, so a string of $10^4$ characters can hold almost 5,000 levels.
