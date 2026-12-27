# l027: Pow(x, n) with negative exponents

**Kind:** coding. **Topic:** backtracking and recursion. **Roles:** SWE. **Level:** untagged. **Round:** onsite coding. **Reported month:** Aug 2026. **Mentions:** 1 report, with 1 related discussion. **Difficulty:** medium.

**Source:** a reported LinkedIn interview (Aug 2026). A full question page was available. It gives requirements and notes, but no examples and no numeric limits. It says that the problem matches LeetCode 50.

## Problem

You get a number $x$ and an integer $n$, and $n$ may be positive, zero or negative. Compute $x^n$ without calling a built-in power function.

Begin with the simple version that multiplies one factor at a time, which takes $O(|n|)$ time. Then improve it to $O(\log |n|)$ time. Write the fast version twice, once with recursion and once with a loop.

Write these functions:

- `power_baseline(x, n)` is the simple version.
- `power_recursive(x, n)` is the fast version with recursion.
- `power_iterative(x, n)` is the fast version with a loop.

All three return a float. Zero as the base and zero as the exponent need care, and so does the most negative integer that a fixed-width type can hold.

## Examples

The source shows no examples. All of these were written for this bank.

| x | n | result |
|---|---|---|
| 2.0 | 10 | 1024.0 |
| 2.0 | -2 | 0.25 |
| -2.0 | 3 | -8.0 |
| -2.0 | -3 | -0.125 |
| 7.5 | 0 | 1.0 |
| 0.0 | 5 | 0.0 |
| 0.0 | 0 | 1.0 |
| 0.0 | -1 | `ValueError` |
| -1.0 | -2147483648 | 1.0 |

## Constraints

The source gives only the target of $O(\log |n|)$ time. This bank adds the following limits.

- $x$ is a finite floating-point number.
- The fast versions must handle every signed 64-bit exponent, from $-2^{63}$ to $2^{63} - 1$.
- The baseline is only run with small exponents.

## Variants

1. **Recursive and iterative forms (from the source):** Write both, and compare how easy they are to read with how much call stack they use.
2. **Fixed-width exponent (this function form was added in this bank):** Pretend that Python integers are signed 32-bit integers with no wider type available. Write `negate_int32(value)`, which returns what a two's complement machine stores after negating `value`. Then write `power_int32(x, n)`, which returns the correct power for every 32-bit exponent while every integer it computes stays inside the 32-bit range.

Examples written for this bank:

- `negate_int32(5)` gives `-5`, and `negate_int32(-2147483648)` gives `-2147483648`.
- `power_int32(-1.0, -2147483648)` gives `1.0`, and `power_int32(2.0, 2147483648)` raises `ValueError`.

## Follow-ups

1. **Minimum integer (from the source):** What goes wrong when $n$ is the smallest signed integer, and how do you fix it?
2. **Costs (from the source):** State the time and extra space of both fast forms without looking at the code. Which one would you ship?
3. **Reasoning (from the source):** What stays true after every step of the loop, and how does that prove the result?
4. **Boundary walk (from the source):** Before you say that you are done, trace a zero exponent, a negative exponent, a zero base and the minimum integer.
5. **Rounding and range (added):** For a negative exponent, does it matter whether you take the reciprocal at the start or at the end?
6. **Modular power (added):** How would you compute $x^n \bmod m$ for integers?

## Assumptions

- **Zero base, negative exponent:** The value is undefined, and the source asks the candidate to clarify or reject it. All functions raise `ValueError`. The base `-0.0` counts as zero here.
- **Zero to the power zero:** The result is 1.0. This is the usual convention in programming languages, and the source asks for conventional behavior.
- **Zero exponent:** Every finite base gives exactly 1.0.
- **Result type:** The result is a float, even when $x$ is an integer.
- **Rounding:** Results are floating-point values, so a small rounding error is allowed. The tests compare against exact fractions with a stated error limit.
- **Too large or too small:** A result above the float range becomes infinity with the correct sign. A result too close to zero becomes 0.0 or a subnormal float. No error is raised in either case.
- **Smallest results:** A result that a float can hold must not be lost on the way. For example, `2.0` to the power `-1074` must give `5e-324` and not `0.0`.
- **Invalid input:** An exponent that is not an integer raises `ValueError`, and a Boolean counts as invalid. A base that is not an `int` or a `float`, or is not finite, also raises `ValueError`.
- **Range ends:** Both $-2^{31}$ and $2^{31} - 1$ are valid for the 32-bit functions. One step beyond either end raises `ValueError`.
- **Exponents beyond 64 bits:** They are outside the scope of this entry.
