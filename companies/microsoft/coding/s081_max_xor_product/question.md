# s081: Maximum XOR product

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, full-time | **Level:** untagged | **Round:** online assessment, question 2 of 2 | **Reported month:** Jul 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Microsoft interview (Jul 2026). The full statement and one example were available. A trend table for the same period lists the question by title only. It came in the same assessment as s080, and the candidate said that this one took a long time.

## Problem

You receive three non-negative integers `a`, `b` and `n`. You may pick any integer `x` with $0 \le x < 2^n$.

Your score is the ordinary product of two numbers, `a XOR x` and `b XOR x`, where XOR is the bitwise exclusive or.

Find the largest score that any allowed `x` can reach, and return that score modulo 1,000,000,007.

The input is a single line that holds `a b n`. The output is the one number described above.

Function to write: `max_xor_product(a, b, n) -> int`

## Examples

**Example 1 (from the source):** The input is `12 5 4` and the output is `98`. The choice `x = 2` gives the factors 14 and 7, and $14 \cdot 7 = 98$.

The next four examples were written for this bank.

**Example 2:** The input is `8 1 2` and the output is `30`. The choice `x = 2` gives $10 \cdot 3 = 30$.

**Example 3:** The input is `6 7 0` and the output is `42`. Only `x = 0` is allowed.

**Example 4:** The input is `0 0 3` and the output is `49`. The choice `x = 7` gives $7 \cdot 7 = 49$.

**Example 5:** The input is `0 0 16` and the output is `294836197`. The largest score is $65535^2 = 4294836225$, and the output is its remainder.

## Constraints

- $0 \le a, b < 2^{50}$
- $0 \le n \le 50$
- The result is reduced modulo 1,000,000,007.

## Variants

The source shows no variant. These three were written for this bank as practice.

1. **Report the choice:** Write `smallest_best_x(a, b, n)`, which returns the smallest `x` that reaches the largest score. For `12 5 4` it returns 2.
2. **No loop:** Write `max_xor_product_no_loop(a, b, n)`, which returns the same value as the base function without a loop or recursion over the bits.
3. **Any upper bound:** Write `max_xor_product_up_to(a, b, limit)`, where the allowed range is $0 \le x \le limit$ and `limit` is any non-negative integer. For `a = 0`, `b = 4`, `limit = 2` it returns 12.

## Follow-ups

The source shows no follow-up. These are likely ones, written for this bank.

1. Why must the modulus wait until the best score is known?
2. How would you write this in C++ or Java without overflow?
3. How would you convince me that your choice of `x` is the best one?
4. How many values of `x` reach the largest score?
5. What changes if there are millions of queries?

## Assumptions

- **What is maximized:** The true product is maximized first, and the modulus applies to that maximum. The largest remainder over all `x` would be a different question.
- **Range of x:** The upper end $2^n$ is excluded, so `n = 0` allows only `x = 0`. In variant 3 the bound `limit` is included.
- **Ties:** Several values of `x` can reach the same score. The base function returns the score, so a tie does not matter there. Variant 1 returns the smallest such `x`.
- **Zero score:** A score of 0 is a valid answer, for example for `0 9 0`.
- **Bad input:** A negative number or a value that is not an integer raises `ValueError`. Python treats `True` as 1, and this bank refuses it as well.
- **Larger input:** Values above the stated limits are accepted, because Python integers have no fixed width. In `solve_line`, Python by default refuses to parse a number with more than 4,300 digits, and that also raises `ValueError`.
- **Input line:** `solve_line` accepts exactly three groups of the digits 0 to 9, separated by white space. Anything else raises `ValueError`.
