# u126: Fewest power-of-two steps to bring a number to zero

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: untagged | round: online assessment, 90 minutes | reported month: Apr 2026 (last asked 1 Apr 2026), with related reports from Jan and Feb 2026 | mentions: 2 | difficulty: medium | listed frequency: low

**Source:** a reported Uber interview (Apr 2026). The source says that the task equals the public problem LC 2571. The answer starts from an entry in another bank on the same public problem.

## Problem

You get a positive integer `n`. In one operation you choose any integer `i >= 0`, and you either add `2^i` to the number or subtract `2^i` from it. You may use the same `i` again later.

Return the smallest number of operations that turns the number into exactly 0.

The value can be larger than a 32-bit integer, so the assessment passes `n` as a base-10 string.

```python
def min_operations(n: str) -> int: ...
```

## Examples

The first three rows come from the source, together with the answers for 1, 2 and 3. The other rows are mine.

| `n` | Answer | One shortest sequence |
|---|---|---|
| `"39"` | 3 | 39 + 1 = 40, then 40 - 8 = 32, then 32 - 32 = 0 |
| `"5"` | 2 | 5 - 1 = 4, then 4 - 4 = 0 |
| `"21"` | 3 | 21 - 1 = 20, then 20 - 4 = 16, then 16 - 16 = 0 |
| `"1"` | 1 | 1 - 1 = 0 |
| `"2"` | 1 | 2 - 2 = 0 |
| `"3"` | 2 | 3 + 1 = 4, then 4 - 4 = 0 |
| `"27"` | 3 | 27 + 1 = 28, then 28 + 4 = 32, then 32 - 32 = 0 |
| `"45"` | 4 | 45 - 1 = 44, then 44 + 4 = 48, then 48 + 16 = 64, then 64 - 64 = 0 |

For 39, the source also points out that you cannot go to 32 directly. That would need a step of 7, and 7 is not a power of two.

## Constraints

- `1 <= n < 2^60` (from the source)
- `n` is a base-10 string (from the source).

## Variants

The source shows no variant. It only says that a different problem, in which every halving is counted too, needs an exception for 3. Variant 4 is that problem in my words. The first three are practice variants of mine. All four take ordinary integers.

1. **Show the moves:** `operation_list(n)` returns one shortest sequence as signed amounts. For example, 7 gives `[1, -8]`.
2. **Any integer:** `min_operations_any(n)` accepts zero and negative numbers too, and the number may have thousands of bits.
3. **Many queries:** `min_operations_table(limit)` returns a list whose entry `i` is the answer for `i`, for every `i` from 0 to `limit`.
4. **Halving costs a step:** In one step an even number is replaced by its half, and an odd number goes up or down by 1. `steps_to_one(n)` returns the fewest steps from `n` to 1. For example, 3 gives 2, 7 gives 4 and 8 gives 3.

## Follow-ups

The source shows no follow-up from an interviewer. It advises you to work out 7, 11, 15 and 31 by hand, and the answers are 2, 3, 2 and 2. The questions below are mine.

1. Can you prove that your choice at each step is safe?
2. What is the largest answer possible for a number with $b$ bits, and for the limit above?
3. How does the answer change if you may only subtract?
4. What if adding costs `a` and subtracting costs `s`?
5. How would you test this when you do not trust your own reasoning?
6. Which integer type would you use in Java or C++?

## Assumptions

- **Powers:** The value 1 counts as a power of two, because $2^0 = 1$. Fractions such as 1/2 are not allowed.
- **Valid text:** `min_operations` accepts only the ASCII digits 0 to 9. A sign, a space, a decimal point, an underscore, an empty string, a value of 0 and an argument that is not a string raise `ValueError`. Leading zeros are allowed, so `"0021"` means 21.
- **Upper limit:** The code does not enforce `n < 2^60`. With its default settings, Python raises `ValueError` for a string of more than 4300 digits.
- **Integer functions:** `operation_list` and `steps_to_one` accept any integer from 1 upward. They raise `ValueError` for anything else, and booleans count as invalid.
- **Zero:** `min_operations_any(0)` returns 0, because no move is needed. It raises `ValueError` only for booleans and values that are not integers.
- **Values on the way:** The number may pass through any integer, including a negative one.
- **Ties:** Several shortest sequences can exist. For example, 3 can go through 4 or through 2. `operation_list` may return any shortest sequence, and the tests check validity and length only.
- **Table:** `min_operations_table(0)` returns `[0]`. A negative, boolean or non-integer `limit` raises `ValueError`.
