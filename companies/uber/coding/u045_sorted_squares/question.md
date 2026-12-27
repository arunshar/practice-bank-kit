# u045: Squares of a sorted array, then the k smallest

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE, MLE, Senior MLE and SDE II, level mid to senior (difficulty easy), round phone screen and onsite coding (60 min), reported Sep 2026 (last asked 29 Sep 2026), mentions 1.

**Source:** a reported Uber interview (Sep 2026). The base problem and the "k smallest" follow-up were both given in full, with their limits and examples. The k-th smallest and constant-space requests were visible only as short notes. The source treats the base problem as the same as LeetCode 977, Squares of a Sorted Array.

## Problem

You receive an integer array `nums` that is already in non-decreasing order. It may contain negative numbers. Return a new array that holds the square of every element, also in non-decreasing order.

The solution must run in linear time. Squaring everything and then sorting is not accepted.

Write this function:

- `sorted_squares(nums)` returns a new list of `n` squares, where `n` is the length of `nums`.

## Examples

These examples come from the source:

| nums | result |
|---|---|
| `[-4, -1, 0, 3, 10]` | `[0, 1, 9, 16, 100]` |
| `[-7, -3, 2, 3, 11]` | `[4, 9, 9, 49, 121]` |

These examples were written for this bank:

| nums | result |
|---|---|
| `[-5, -3, -2]` | `[4, 9, 25]` |
| `[1, 2, 6]` | `[1, 4, 36]` |
| `[-2, -2, 2]` | `[4, 4, 4]` |
| `[0]` | `[0]` |

## Constraints

- The source gives `1 <= n <= 10^4` for the base problem.
- The source gives `-10^4 <= nums[i] <= 10^4`.
- The source requires linear time, and a new array of `n` values is allowed.

## Variants

1. **The k smallest squares (source, SDE II onsite):** Return only the `k` smallest squares, in non-decreasing order. The interviewer asked for binary search, and sorting all the squares is not allowed. The limits are `1 <= n <= 10^5`, `1 <= k <= n` and `-10^4 <= nums[i] <= 10^4`. Write `k_smallest_squares(nums, k)`.
   - The source example is `nums = [-7, -3, 2, 3, 11]` with `k = 3`, and the result is `[4, 9, 9]`.
   - The source also states a console format. The first input line holds `n k`, the second line holds the array, and the output is one line of squares separated by spaces.
2. **The k-th smallest square (source, Senior MLE phone screen):** Return one number, the `k`-th smallest square, where `k` counts from 1. Write `kth_smallest_square(nums, k)`. The source gives no example. In this bank, `nums = [-7, -3, 2, 3, 11]` with `k = 4` gives `49`.
3. **Constant extra space (source, some Senior MLE phone screens):** Solve the base problem with only a constant amount of memory besides the input and the output buffer. Write `write_sorted_squares(nums, out)`, which fills a buffer `out` that the caller supplies and returns nothing. The source gives no example. In this bank, `nums = [-2, 1]` leaves `out` equal to `[1, 4]`.

## Follow-ups

The first follow-up comes from the notes in the source. The others were added in this bank.

1. **Stopping early:** Can you get the `k` smallest squares by running your base solution and stopping after `k` values?
2. **Faster selection:** Can you find the `k`-th smallest square without listing the `k - 1` smaller ones?
3. **No output buffer:** What would you do if you had to overwrite `nums` itself?
4. **Overflow:** What changes in a language with 32-bit integers?
5. **Another function:** What if the function is a general quadratic in place of the square?

## Assumptions

- **Order:** The input is non-decreasing, so equal neighbors are allowed. The output is non-decreasing too.
- **Repeats and ties:** Every element produces one square. The elements `-3` and `3` therefore give `9` twice. Equal squares are equal integers, so their relative order cannot be seen.
- **Zero:** Zero is neither negative nor positive, and its square is `0`.
- **Empty input:** The source starts at `n = 1`. This bank also accepts an empty array in the base problem and in variant 3, and the result is empty.
- **Range of k:** The source states `1 <= k <= n`. Any other `k` raises `ValueError`, so every `k` is invalid for an empty array.
- **Counting:** `k = 1` means the smallest square. Repeated squares are counted separately.
- **Invalid values:** An element or a `k` that is not an integer raises `ValueError`, and a Boolean counts as invalid. The code does not enforce the size limits of the source.
- **Order check:** `sorted_squares` and `write_sorted_squares` raise `ValueError` when `nums` is not in order. The two functions that take `k` trust the order, because a full check would read every element. They check the type of each element that they read.
- **Output buffer:** `out` must have the same length as `nums`, and it must be a different object. Otherwise the function raises `ValueError`. A call that raises an error leaves `out` unchanged. The meaning of "constant extra space" follows the source, so the output buffer is not counted.
- **Side effects:** No function changes `nums`.
- **Console format:** The functions take and return Python values. The solution file shows a short wrapper for the console format.
