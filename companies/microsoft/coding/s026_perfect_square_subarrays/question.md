# s026: Count subarrays whose product has an odd number of divisors

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: new grad (from the stage name, with no separate level tag) | round: Core AI new grad online assessment, question 1 | reported month: not given | mentions: 1 | difficulty: medium

**Source:** This comes from one reported Microsoft interview. Only a short listing summary was available. It gives the task, the limits, the return type and the function name `countSpecialSubarrays(arr)`. It shows no example, no variant and no follow-up. A separate problem list gives the same task a title about special subarrays with a perfect square product.

## Problem

You get an array `arr` of positive integers. A subarray is a nonempty block of consecutive elements.

A subarray is **special** when the product of its elements has an odd number of positive divisors. The source adds that this is the same as saying that the product is a perfect square.

**Base task:** Return how many subarrays are special. Two subarrays at different positions count separately, even when they hold the same values.

**Function to write:** `count_special_subarrays(arr) -> int`

## Examples

The source shows no examples. All of these were written for this bank.

| Example | arr | Answer | Reason |
|---|---|---|---|
| 1 | `[2, 2]` | `1` | Only the whole array works, because its product is 4. |
| 2 | `[1, 4, 9]` | `6` | Every subarray has a perfect square product. |
| 3 | `[2, 8, 3, 12]` | `3` | `[2, 8]` gives 16, `[3, 12]` gives 36 and the whole array gives 576. |
| 4 | `[2, 3, 6]` | `1` | Only the whole array works, because its product is 36. |
| 5 | `[7]` | `0` | The number 7 has two divisors. |
| 6 | `[6, 6, 6, 6]` | `4` | Three subarrays of length 2 work, and so does the whole array. |

## Constraints

The source gives these limits.

- `n`, the length of `arr`, is at most 200000.
- `1 <= arr[i] <= 200`
- The result is a `long`, which means a 64-bit integer.

## Variants

The source shows no variants. These were added for practice.

1. **Longest special subarray:** Return the length of the longest special subarray, or 0 when there is none. Write `longest_special_subarray(arr) -> int`. For `[7, 2, 8, 3, 12]` the answer is `4`.
2. **Perfect powers:** Count the subarrays whose product is a perfect `power`-th power, which means $x^{power}$ for some positive integer $x$. The base task has `power = 2`. Write `count_power_subarrays(arr, power) -> int`. For `[2, 4, 2, 3, 9]` and `power = 3` the answer is `4`.
3. **Larger values:** Solve the base task when values go up to 1000000. Write `count_special_subarrays_large(arr) -> int`. For `[999983, 4, 999983]` the answer is `2`.

## Follow-ups

The source reports no follow-up questions. These were added for practice.

1. Prove that a positive integer has an odd number of divisors exactly when it is a perfect square.
2. Why not multiply the values and test each product?
3. Why does the function return a 64-bit integer?
4. How do you count the subarrays whose product has an even number of divisors?
5. What changes if `arr` may contain zeros or negative numbers?
6. The array is fixed and many queries `(l, r)` arrive. How do you say whether `arr[l..r]` is special? How do you count the special subarrays inside `arr[l..r]`?
7. The values arrive one at a time and you must report the count after each one. What do you keep?

## Assumptions

- **Function name:** The source uses `countSpecialSubarrays(arr)`. This bank uses the Python style name.
- **Empty array:** The source does not give a smallest `n`. An empty array returns 0, because it has no nonempty subarray.
- **Value 1:** The number 1 has one divisor and is a perfect square, so the subarray `[1]` is special.
- **Invalid values:** A value outside the stated range, or one that is not an integer, raises `ValueError`. `True` and `False` are rejected too. The base task, variant 1 and variant 2 accept values from 1 to 200, and variant 3 accepts 1 to 1000000.
- **Power:** `power` must be an integer of at least 1, or the function raises `ValueError`. With `power = 1` every subarray counts.
- **Length limit:** The functions do not reject an array longer than 200000.
- **Input safety:** The functions do not change `arr`.
