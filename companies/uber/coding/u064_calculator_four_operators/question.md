# u064: Evaluate an expression with four operators

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer | **Level:** L5a | **Round:** onsite, exact round not stated | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Uber interview (Jun 2026). The candidate's own report gives only a nickname, which appears to stand for LeetCode 227, but this is not confirmed. The page adds the statement, one length limit and one example. The source gave no hint and no test cases. The page titles the problem Basic Calculator II, which is the name of LeetCode 227. The answer is adapted from entry a132 of the Amazon bank.

## Problem

You get a string that holds an arithmetic expression in ordinary notation, such as `3 + 2 * 2`. Write `calculate(expression)`, which returns its integer value.

- The expression has non-negative integers, the operators `+`, `-`, `*` and `/`, and spaces. It has no parentheses and no minus signs in front of a number.
- `*` and `/` are applied before `+` and `-`. Operators of equal strength are applied from left to right.
- Each division gives an integer and drops the fractional part, so it rounds toward zero. The rounding happens at that division, before the next operator is applied.
- Spaces may appear anywhere except inside a number.

The reported form reads the expression from one line of input and prints one integer. Here, the function takes the string and returns the integer.

The source promises that the expression is valid. As an addition of mine, raise `ValueError` for an invalid expression and `ZeroDivisionError` for a division by zero.

## Examples

Only the first example comes from the source. The others are mine, and so are all the reasons.

| Expression | Result | Reason |
|---|---|---|
| `3+2*2` | `7` | The multiplication comes first. |
| ` 3/2 ` | `1` | The exact value is 1.5, and the fraction is dropped. |
| ` 3+5 / 2 ` | `5` | This is `3 + 2`. |
| `10-2-3` | `5` | Equal operators run from the left. |
| `7/2*2` | `6` | The division rounds to 3 before the multiplication. |
| `1-7/2` | `-2` | This is `1 - 3`. |
| `1-2*9/4` | `-3` | This is `1 - 4`. |
| `42` | `42` | A single number is a valid expression. |
| `1+` | `ValueError` | The last operator has no right side. |
| `1 2` | `ValueError` | Two numbers have no operator between them. |
| `4/0` | `ZeroDivisionError` | The divisor is zero. |

## Constraints

The first two limits come from the source, and the last two are mine.

- The expression has 1 to 300,000 characters.
- Every intermediate value and the final value fit in a signed 32-bit integer.
- The result must still be exact if a value does grow past that range.
- Do not call `eval` or any other expression parser from a library.

## Variants

The source shows no variants. I added these four. Entry u009 in this bank is a separate reported Uber question about nested expressions.

1. **Parentheses and signs:** Write `calculate_with_parentheses(expression)`. It also accepts `(`, `)` and signs in front of a value. For example, `2*(3-5)` is -4, `-(1+2)` is -3 and `2*-3` is -6. The nesting can be 100,000 levels deep.
2. **Input in pieces:** Write `calculate_stream(chunks)`. The expression arrives as an iterable of strings, and a number can be cut between two pieces. For example, `["1", "2+", "3"]` is 15.
3. **Exact division:** Write `calculate_exact(expression)`, which returns a `Fraction` and never rounds. For example, `1/3*3` is exactly 1.
4. **Operators from the caller:** Write `calculate_with_operators(expression, operators)`. The caller supplies a table from a one-character symbol to an `Operator`. An `Operator` holds a precedence, a two-argument function and a flag for grouping from the right. With `^` as a power operator that groups from the right, `2^3^2` is 512.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect.

1. How much extra memory does your solution use, and can you lower it?
2. The input promises that every value fits in a signed 32-bit integer. What changes if you must detect an overflow yourself?
3. What would break if division rounded down instead of toward zero?
4. How would you report errors so that a user can fix the expression?
5. The same expression has variables and must run on millions of rows. What would you do?
6. Why not call `eval`?
7. How would you test this function?

## Assumptions

- **Invalid input:** The source promises a valid expression. I chose to check it anyway and raise `ValueError`.
- **Line input:** A program that reads the line must remove the line ending before it calls the function.
- **Spaces:** Only the space character is allowed between tokens. A tab or a newline raises `ValueError`. A space inside a number splits it, so `1 2` is invalid.
- **Numbers:** Only the ten ASCII digits count as digits. Leading zeros are allowed, so `007` is 7. A decimal point is invalid. A number may have any count of digits, but a number with hundreds of thousands of digits may take ten seconds or more. The 32-bit promise rules out such input.
- **Signs:** `calculate`, `calculate_stream`, `calculate_exact` and `calculate_with_operators` reject a sign in front of a number, so `-3` and `2*-3` raise `ValueError` there.
- **Signs with parentheses:** `calculate_with_parentheses` accepts any run of `+` and `-` wherever a value is expected. Signs apply to the value directly after them, before `*` and `/`. So `--3` is 3 and `2--3` is 5.
- **Parentheses:** `()` is invalid. There is no implied multiplication, so `2(3)` and `(2)(3)` are invalid.
- **Empty input:** An empty expression, or one with only spaces, raises `ValueError`.
- **Zero divisor:** The source does not mention division by zero, and I read it as excluded by the promise of a valid expression. The code raises `ZeroDivisionError` anyway. `0/0` raises it too. `0/5` is 0.
- **Two problems at once:** An expression such as `4/0+` is invalid and also divides by zero. Either exception is acceptable, and the tests do not check this case.
- **Wrong types:** An expression that is not a string raises `ValueError`. So does a piece of a stream that is not a string. An empty piece is allowed.
- **Integer size:** Values are Python integers and do not overflow. The code does not check the 32-bit promise, so a larger value is returned exactly.
- **Operator table:** A symbol is exactly one character, and it is not a space or an ASCII digit. A precedence is an integer, and a larger one is applied first. Operators with equal precedence must group from the same side. A table that breaks these rules raises `ValueError`, even if the expression does not use the bad entry. The four basic operators exist there only if the caller supplies them, and that function has no parentheses.
