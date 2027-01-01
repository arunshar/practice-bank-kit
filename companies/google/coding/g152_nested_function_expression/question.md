# g152: Evaluate nested function-style arithmetic, then allow any number of arguments

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE, level early career in one report and not stated in the other, round onsite coding, 45 minutes, frequency low, last asked 10 Jun 2026, mentions 2, difficulty medium.

**Source:** a reported Google interview (May and Jun 2026). The source links two related discussions, one from each month, so the mention count is 2. The source says that one candidate was marked down for small syntax and index errors. Question g028 is the infix form of this task, such as `2 + 3 * 4`.

## Problem

You receive a string that holds an arithmetic expression in function-call form, such as `add(2, mul(3, pow(4, 5)))`. Write a function that returns its value.

The operators are addition, subtraction, multiplication, division and exponentiation. Each argument is an integer or another call, and the nesting can go to any depth.

- **Base problem:** `evaluate(expression) -> int`. Every operator takes exactly two arguments.
- **Follow-up:** `evaluate_variadic(expression) -> int`. An operator may take a list of arguments of any length, as in `add(1, 2, 3, mul(4, 5, 6))`.

This entry uses these names:

| Call | Value |
|---|---|
| `add(a, b)` | $a + b$ |
| `sub(a, b)` | $a - b$ |
| `mul(a, b)` | $a \cdot b$ |
| `div(a, b)` | the quotient of $a$ and $b$, without the fraction |
| `pow(a, b)` | $a^b$ |

The source shows the names `add`, `sub`, `mul` and `pow`. It describes division in words, so the name `div` is my choice.

## Examples

These examples come from the source.

| Input | Output |
|---|---|
| `"add(1, sub(1, 0))"` | `2` |
| `"add(2, mul(3, pow(4, 5)))"` | `3074` |

The source gives `"add(1, 2, 3, mul(4, 5, 6))"` as the follow-up input and states no output. The value is `126`.

These examples are mine.

| Function | Input | Output | What it checks |
|---|---|---|---|
| `evaluate` | `"sub(add(1, 2), 10)"` | `-7` | A nested first argument and the order of the arguments |
| `evaluate` | `"div(-7, 2)"` | `-3` | Division rounds toward zero |
| `evaluate` | `"  mul ( 0 ,5 ) "` | `0` | Spaces between tokens, and a zero argument |
| `evaluate` | `"42"` | `42` | A bare integer |
| `evaluate` | `"add(1, 2, 3)"` | `ValueError` | The base form takes exactly two arguments |
| `evaluate_variadic` | `"sub(10, 1, 2)"` | `7` | Left to right, so (10 - 1) - 2 |
| `evaluate_exact` | `"div(7, 2)"` | `Fraction(7, 2)` | The variant without rounding |

## Constraints

The source gives no limits on the length or on the numbers. It says only that the nesting can be arbitrarily deep. This entry uses the following limits.

- The length of the string is at most $10^6$.
- Every integer in the text and every partial result must fit in a signed 64-bit integer. A larger value raises `OverflowError`.
- The nesting depth is limited only by the length of the string.

## Variants

This variant is mine. The source asks you to settle what happens when a division is not exact.

1. **Exact values:** `evaluate_exact(expression) -> Fraction` follows the rules of `evaluate`, but `div` keeps the fraction, and `pow` accepts a negative exponent.

## Follow-ups

The source names the first two. The others are mine.

1. Support any number of arguments. This is `evaluate_variadic`.
2. How does division treat negative values and values that do not divide evenly?
3. What happens when the calls are nested 100,000 levels deep?
4. A caller sends `pow(10, pow(10, 10))`. What does your program do?
5. How would you add an operator such as `max`, or add variables?

## Assumptions

- **Spaces:** Spaces are legal between tokens and at both ends. A space inside a name or a number is malformed, and so is a tab or a newline.
- **Integers:** An integer is an optional minus sign followed directly by one or more ASCII digits. Leading zeros are legal. `+3`, `- 3`, `--3` and `1.5` are malformed.
- **Bare integer:** `"42"` is a legal expression.
- **Names:** Names are lowercase and exact. An unknown name is malformed.
- **Argument counts in the follow-up:** `add` and `mul` take one or more arguments. `sub` and `div` take two or more and work from left to right. `pow` still takes exactly two, because $2^{3^2}$ and $(2^3)^2$ differ and the source gives no rule.
- **Empty list:** `add()` is malformed in every version.
- **Division:** `evaluate` and `evaluate_variadic` round toward zero at each step. Division by zero raises `ZeroDivisionError`.
- **Powers:** `pow(0, 0)` is 1. A negative exponent raises `ValueError` in the integer versions, because the result is usually not an integer. In `evaluate_exact`, an exponent that is not an integer raises `ValueError`, and zero to a negative power raises `ZeroDivisionError`.
- **Exact limit:** In `evaluate_exact`, the numerator and the denominator of every partial result must fit in a signed 64-bit integer.
- **Bad input:** Malformed text raises `ValueError`. Text with two different problems raises the error that the scan meets first.
