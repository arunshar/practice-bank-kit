# m019: Compute x to the power n

- **Kind:** coding
- **Topic:** backtracking and recursion
- **Roles:** SWE, MLE
- **Level:** not stated
- **Round:** phone screen warm-up, with a listed length of 40 minutes
- **Reported month:** Apr 2026
- **Mentions:** 3
- **Difficulty:** easy
- **Source:** a reported Meta interview (Apr 2026). The source gives a one-line summary, short requirements and preparation notes. It has no full statement and no worked examples. The trend guide lists this question among those that declined, with no mention in the latest six months and three in the six months before.

## Problem

You receive a number `x` and a whole number `n`. The exponent `n` may be positive, zero or negative. Return `x` raised to the power `n` as a floating-point number.

Write `power(x, n)` yourself. Do not call the language's own power function or operator.

## Examples

The source names one edge case, which is `n` equal to the smallest 32-bit signed integer, -2147483648. It gives no expected value. I chose the inputs and results in both tables.

| `x` | `n` | Result | Reason |
|---|---|---|---|
| `3.0` | 4 | `81.0` | The product is 3 * 3 * 3 * 3. |
| `-1.5` | 3 | `-3.375` | An odd power keeps the negative sign. |
| `2.0` | -3 | `0.125` | The result is 1 / 8. |
| `-2.0` | -3 | `-0.125` | The result is 1 / -8. |
| `5.0` | 0 | `1.0` | A zero exponent gives 1. |
| `0.0` | 5 | `0.0` | Zero to a positive power is zero. |
| `0.0` | -1 | `ValueError` | The result would need a division by zero. |

These rows use the edge case from the source.

| `x` | `n` | Result | Reason |
|---|---|---|---|
| `1.0` | -2147483648 | `1.0` | Every power of 1 is 1. |
| `-1.0` | -2147483648 | `1.0` | The exponent is even. |
| `2.0` | -2147483648 | `0.0` | The true value is too small for a float. |

## Constraints

- The source requires $O(\log |n|)$ time.
- The source expects `n` to cover the full 32-bit signed range, including -2147483648.
- The source gives no range for `x`.

## Variants

1. **Modular power (from the source):** Return $x^n \bmod p$ for integers `x`, `n` and `p`. Write `power_mod(x, n, p)`. The result lies between 0 and `p - 1`. The source gives only the signature and the goal. The examples and the rule for negative `n` are mine.

   | `x` | `n` | `p` | Result |
   |---|---|---|---|
   | 2 | 10 | 1000 | 24 |
   | 3 | 13 | 7 | 3 |
   | -2 | 3 | 5 | 2 |
   | 5 | 0 | 1 | 0 |
   | 3 | -1 | 7 | 5 |
   | 2 | -1 | 4 | `ValueError` |

## Follow-ups

The first three come from the source:

1. Write both an iterative and a recursive version. The recursive one is `power_recursive(x, n)`, and it follows the same rules as `power`. The two results may differ in the last few digits because of rounding.
2. What goes wrong with `n = -2147483648` in a language with 32-bit integers, and how do you fix it?
3. How do you compute $x^n \bmod p$? This is the variant above.

The next three are mine:

4. How accurate is the floating-point result when `n` is large?
5. Does your method use the fewest possible multiplications?
6. Where else does the same idea apply?

## Assumptions

- **Built-in power:** The source does not say whether the language's own power function is allowed. I ban it, because it would skip the exercise.
- **Zero with a negative exponent:** The source does not state this case. I raise `ValueError`, and `-0.0` follows the same rule.
- **Zero to the power zero:** The result is `1.0`, as in most standard libraries.
- **Type of n:** `n` must be a plain integer. A float, a string or a boolean raises `ValueError`, even when the float is a whole number such as `2.0`.
- **Type of x:** `x` may be an integer or a float, and it is converted to a float first. Any other type raises `ValueError`. An integer too large for a float also raises `ValueError`.
- **Results outside the float range:** A result that is too large becomes `inf` or `-inf`. A result that is too small becomes zero. Neither case raises an error.
- **Special values of x:** Any `x`, including `nan`, gives `1.0` when `n` is 0. Otherwise `nan` gives `nan`.
- **Rounding:** Results are floats, so tests compare them with a tolerance that grows with `|n|`.
- **Depth of the recursive version:** It must handle 64-bit exponents. Larger ones are outside its contract.
- **Modulus:** `p` must be a positive integer, and `p = 1` gives 0 for every valid input. All three arguments of `power_mod` must be plain integers.
- **Negative exponent with a modulus:** $x^{-1}$ means the integer $y$ in the range 0 to `p - 1` with $xy \equiv 1 \pmod p$. When no such $y$ exists, the function raises `ValueError`.
