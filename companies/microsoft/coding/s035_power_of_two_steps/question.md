# s035: Fewest power-of-two additions or subtractions to reach zero

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** SDE II | **Round:** online assessment, first of two questions, 90 minutes in total | **Reported month:** Oct 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The source gives a short summary and names the public problem LC 2571. It says that any changes made by Microsoft are not known. The statement below is the public base problem in new words. In the same assessment, s034 was the second question.

## Problem

You hold a positive integer `n`. In one operation you pick any power of two (1, 2, 4, 8 and so on) and either add it to your number or subtract it from your number. You may pick the same power again later.

Write `min_operations(n)`, which returns the smallest number of operations that turns `n` into exactly 0.

## Examples

The source shows no example. All examples here were written for this bank.

| `n` | Answer | One shortest sequence |
|---|---|---|
| 1 | 1 | 1 - 1 = 0 |
| 8 | 1 | 8 - 8 = 0 |
| 5 | 2 | 5 - 1 = 4, then 4 - 4 = 0 |
| 7 | 2 | 7 + 1 = 8, then 8 - 8 = 0 |
| 27 | 3 | 27 + 1 = 28, then 28 + 4 = 32, then 32 - 32 = 0 |
| 45 | 4 | 45 - 1 = 44, then 44 + 4 = 48, then 48 + 16 = 64, then 64 - 64 = 0 |

## Constraints

- The source says that `n` is positive and that the public version allows values up to $10^5$.
- The power of two that you pick has no upper limit.

## Variants

The source shows no variant. These three are practice variants written for this bank.

1. **Show the moves:** `operation_list(n)` returns one shortest sequence as signed amounts. For example, 7 gives `[1, -8]`.
2. **Any integer:** `min_operations_any(n)` accepts zero and negative numbers too, and the number may have thousands of bits.
3. **Many queries:** `min_operations_table(limit)` returns a list whose entry `i` is the answer for `i`, for every `i` from 0 to `limit`.

## Follow-ups

The source shows no follow-up. These are likely ones, written for this bank.

1. Can you prove that your choice at each step is safe?
2. What is the largest answer possible for a number with $b$ bits?
3. How does the answer change if you may only subtract?
4. What if adding costs `a` and subtracting costs `s`?
5. How would you test this when you do not trust your own reasoning?

## Assumptions

- **Powers:** The value 1 counts as a power of two, because $2^0 = 1$. Fractions such as 1/2 are not allowed.
- **Range of `n`:** `min_operations` and `operation_list` accept any integer from 1 upward, including values above $10^5$. They raise `ValueError` for zero, negative numbers, booleans and values that are not integers.
- **Zero:** `min_operations_any(0)` returns 0, because no move is needed. It raises `ValueError` only for booleans and values that are not integers.
- **Values on the way:** The number may pass through any integer, including a negative one.
- **Ties:** Several shortest sequences can exist. For example, 3 can go through 4 or through 2. `operation_list` may return any shortest sequence, and the tests check validity and length only.
- **Table:** `min_operations_table(0)` returns `[0]`. A negative, boolean or non-integer `limit` raises `ValueError`.
