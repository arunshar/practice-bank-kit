# s034: Count non-decreasing arrays with required digit sums

**Metadata:** kind: coding | topic: dynamic programming on 1-D arrays and grids | roles: SWE | level: SDE II | round: online assessment, second of two questions, 90 minutes in total, AI hint available | reported month: Oct 2026 | mentions: 1 | difficulty: hard

**Source:** This comes from a reported Microsoft interview (Oct 2026). The source gives a full restated task, its limits and one example. It does not show the hidden tests. The first question of the same assessment was s035.

## Problem

You receive a list `required_sum` of `n` positive integers. You must fill an array of the same length with integers from 1 to 5000.

An array is valid when both of these rules hold.

- The digits of the element at index `i` add up to `required_sum[i]`, for every index.
- No element is smaller than the element before it. Equal neighbors are allowed.

**Base task:** Return how many different valid arrays exist, modulo `10**9 + 7`.

**Function to write:** `count_arrays(required_sum, max_value=5000) -> int`

## Examples

Example 1 comes from the source. The other examples were written for this bank.

| Example | required_sum | Answer | Reason |
|---|---|---|---|
| 1 (source) | `[1]` | `4` | The legal values are 1, 10, 100 and 1000. |
| 2 | `[1, 1]` | `10` | There are 4 pairs of equal values and 6 pairs of increasing values. |
| 3 | `[1, 2]` | `30` | The first values 1, 10, 100 and 1000 allow 10, 9, 7 and 4 second values. |
| 4 | `[31, 5]` | `1` | The only valid array is `[4999, 5000]`. |
| 5 | `[31, 1]` | `0` | The first value must be 4999, and no later value has digit sum 1. |

## Constraints

These limits come from the source.

- `1 <= n <= 5000`
- `1 <= required_sum[i] <= 31`
- Every array element is from 1 to 5000, with both ends included.

## Variants

The source shows no variants. These were added for practice.

1. **Strictly increasing:** Every element must be larger than the one before it. Write `count_strictly_increasing(required_sum, max_value=5000)`.
2. **Another value range:** Values run from `low` to `high`, both included. Write `count_arrays_in_range(required_sum, low, high)`.
3. **Return one array:** Return the lexicographically smallest valid array, or `None` when there is none. Write `smallest_array(required_sum, max_value=5000)`.

The code also has `count_arrays_basic`, which has the same contract as `count_arrays`. Use it for the first version that you would write under time pressure.

## Follow-ups

The source shows no follow-ups. These are likely ones, written for this bank.

1. How would you check the solution during the assessment when only one example is given?
2. What changes when `n` grows to 1,000,000?
3. What happens when the value limit grows from 5000 to `10**18`?
4. Can you give a direct formula when all required sums are equal?
5. The platform offers an AI hint. How would you use it?

## Assumptions

- **Ties:** Equal neighbors are valid in the base task. They are invalid in the strictly increasing variant.
- **Range ends:** The values 1 and `max_value` are both allowed. Zero is never allowed.
- **Different arrays:** Two arrays are different when they differ at one index or more.
- **Empty input:** The source requires `n >= 1`, so an empty list raises `ValueError`.
- **Bad entries:** A zero, a negative number, a boolean or a non-integer in `required_sum` raises `ValueError`. The same rule holds for `max_value`.
- **Sums that no value reaches:** A positive sum above the source limit, such as 32, is accepted. The count is then 0. This keeps the function useful for other value limits.
- **Range variant:** The function raises `ValueError` unless `1 <= low <= high`.
- **Result:** The count is reduced modulo `10**9 + 7`, so a returned 0 means that the true count is a multiple of the modulus.
