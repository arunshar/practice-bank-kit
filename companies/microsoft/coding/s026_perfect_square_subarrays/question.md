# s026: Count subarrays whose product has an odd number of divisors

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: new grad (from the name of the assessment, with no separate level tag) | round: Core AI new grad online assessment, question 1 | reported month: Nov 2026 | mentions: 1 (the page is labeled as a single report) | difficulty: medium

**Source:** a reported Microsoft interview (Nov 2026). The page gives the full statement: the signature, the limits, the return type and two examples. It lists no variants and no follow-ups, so those parts are mine. A separate problem list carries the same task under another title.

## Problem

You get an array `arr` of positive integers. A subarray is a nonempty block of consecutive elements.

Multiply the elements of a subarray and count the positive divisors of the result. The subarray is **special** when that count is odd.

**Base task:** Return how many subarrays are special. Two subarrays at different positions count separately, even when they hold the same values.

**Function to write:** `countSpecialSubarrays(arr)`, which returns an integer. The source uses this name and says that the result is a `long`.

## Examples

The first two examples come from the source. The others were written for this bank.

| Example | arr | Answer | Reason |
|---|---|---|---|
| 1 (source) | `[4, 3, 12]` | `3` | The special subarrays are `[4]`, `[3, 12]` and the whole array. Their products are 4, 36 and 144, with 3, 9 and 15 divisors. |
| 2 (source) | `[9, 9, 9]` | `6` | All six subarrays work. Their products are 9, 81 and 729, with 3, 5 and 7 divisors. |
| 3 | `[2, 2]` | `1` | Only the whole array works, because 4 has 3 divisors. |
| 4 | `[1, 4, 9]` | `6` | Every subarray works. The products are 1, 4, 9 and 36, with 1, 3, 3 and 9 divisors. |
| 5 | `[2, 8, 3, 12]` | `3` | `[2, 8]` gives 16 with 5 divisors, `[3, 12]` gives 36 with 9 divisors, and the whole array gives 576 with 21 divisors. |
| 6 | `[2, 3, 6]` | `1` | Only the whole array works, because its product 36 has 9 divisors. |
| 7 | `[7]` | `0` | The number 7 has two divisors. |
| 8 | `[6, 6, 6, 6]` | `4` | Three subarrays of length 2 work, and so does the whole array. |

## Constraints

The source gives these limits.

- `1 <= n <= 200000`, where `n` is the length of `arr`.
- `1 <= arr[i] <= 200`
- The result is a `long`, which means a 64-bit integer.

## Variants

The source shows no variants. These were added for practice. Solve the base task before you read them, because one of them hints at its method.

1. **Longest special subarray:** Return the length of the longest special subarray, or 0 when there is none. Write `longest_special_subarray(arr) -> int`. For `[7, 2, 8, 3, 12]` the answer is `4`.
2. **Perfect powers:** Count the subarrays whose product is a perfect `power`-th power, which means $x^{power}$ for some positive integer $x$. Write `count_power_subarrays(arr, power) -> int`. For `[2, 4, 2, 3, 9]` and `power = 3` the answer is `4`.
3. **Larger values:** Solve the base task when values go up to 1000000. Write `count_special_subarrays_large(arr) -> int`. For `[999983, 4, 999983]` the answer is `2`.

## Follow-ups

The source reports no follow-up questions. These were added for practice.

1. Which positive integers have an odd number of divisors? Prove your answer.
2. Why not multiply the values and test each product?
3. Why does the function return a 64-bit integer?
4. How do you count the subarrays whose product has an even number of divisors?
5. What changes if `arr` may contain zeros or negative numbers?
6. The array is fixed and many queries `(l, r)` arrive. How do you say whether `arr[l..r]` is special? How do you count the special subarrays inside `arr[l..r]`?
7. The values arrive one at a time and you must report the count after each one. What do you keep?

## Assumptions

- **Function names:** `countSpecialSubarrays` is the name from the source. The variants use Python style names, and those are mine.
- **Empty array:** The source starts at `n = 1`, so this case does not occur there. The functions here return 0, because an empty array has no nonempty subarray.
- **Value 1:** The number 1 has one divisor, so the subarray `[1]` is special. A 1 does not change a product, but a block with the 1 and the same block without it are two different subarrays.
- **Invalid values:** A value outside the stated range, or one that is not an integer, raises `ValueError`. `True` and `False` are rejected too. The base task, variant 1 and variant 2 accept values from 1 to 200, and variant 3 accepts 1 to 1000000.
- **Power:** `power` must be an integer of at least 1, or the function raises `ValueError`. With `power = 1` every subarray counts.
- **Length limit:** The functions do not reject an array longer than 200000.
- **Input safety:** The functions do not change `arr`.
