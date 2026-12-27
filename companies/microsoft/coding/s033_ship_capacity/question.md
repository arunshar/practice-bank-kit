# s033: Minimum ship capacity to deliver packages within D days

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: untagged | round: onsite coding, 60 minutes | reported month: Oct 2026 | mentions: 1 | difficulty: medium

**Source:** This comes from one reported Microsoft interview (Oct 2026). The source gives the task, two boundary checks and two follow-ups. It gives no function signature, no full worked example and no size limits. Its approach section and its follow-up answers were not available, so the answers here are my own.

## Problem

One ship carries a line of packages. The packages must leave in the order in which they are listed. The ship makes one trip per day, and the total weight on a trip may not exceed the ship's capacity.

You get the list of package weights and a number of days `D`.

**Base task:** Return the smallest capacity that lets the ship move every package within `D` days.

**Function to write:** `min_ship_capacity(weights, days) -> int`

## Examples

The source gives two boundary checks without numbers. The numbers in this table are mine.

| Check from the source | weights | days | Answer |
|---|---|---|---|
| With `D = 1`, the answer is the total weight. | `[5, 1, 4, 2, 7, 3]` | 1 | `22` |
| With `D = n`, the answer is the heaviest weight. | `[5, 1, 4, 2, 7, 3]` | 6 | `7` |

These examples are all mine.

| weights | days | Answer | Reason |
|---|---|---|---|
| `[5, 1, 4, 2, 7, 3]` | 3 | `10` | The trips are 5 + 1 + 4, then 2 + 7, then 3. Capacity 9 needs four days. |
| `[1, 1, 10]` | 3 | `10` | The last package weighs 10, although the average load per day is 4. |
| `[4, 4, 4, 4]` | 2 | `8` | Each trip is exactly full. |
| `[6]` | 5 | `6` | The ship does not have to use every day. |

## Constraints

- The interviewer said that the total weight fits in an `int`, so overflow can be ignored.
- The source gives no other limits. My working limits are up to 100000 packages and weights that are whole numbers of at least 1.

## Variants

The source shows no variants. These were added for practice.

1. **Loading plan:** Return the trips themselves at the smallest capacity, as a list of lists of weights. Every package leaves on the earliest day that this capacity allows. Write `shipping_plan(weights, days) -> list[list[int]]`. For `[5, 1, 4, 2, 7, 3]` and 3 days the plan is `[[5, 1, 4], [2, 7], [3]]`.
2. **Package limit per trip:** A trip may also carry at most `max_packages` packages. Return the smallest capacity, or `None` when no capacity is enough. Write `min_ship_capacity_with_limit(weights, days, max_packages) -> int | None`. For `[1, 1, 1, 9]`, 2 days and a limit of 2, the answer is `10`. A limit of 1 gives `None`.
3. **Any order:** The packages may leave in any order, and there are at most 12 of them. Write `min_ship_capacity_any_order(weights, days) -> int`. For `[5, 1, 4, 2, 7, 3]` and 3 days the answer is `8`.
4. **Fixed ship:** The capacity is given and the days are not. Return the fewest days that this ship needs, in list order. Write `days_needed(weights, capacity) -> int`. For `[5, 1, 4, 2, 7, 3]`, capacity 9 gives `4` and capacity 10 gives `3`.

## Follow-ups

The source reports the first two follow-ups. The others were added for practice.

1. Why must the answer lie between the heaviest weight and the total weight, with both ends included?
2. What is the complexity?
3. Why does a larger capacity never need more days?
4. Which statement stays true in every step of your method, and why does it end on the right value?
5. Can you give tighter bounds on the answer than those in question 1?
6. The weights are fixed and many values of `D` arrive. What do you precompute?
7. What changes if the ship makes several trips per day?
8. What changes if the total does not fit in a 32-bit integer?
9. How is this related to splitting an array into `k` parts so that the largest part sum is as small as possible?

## Assumptions

- **Function name:** The source gives no signature. The names here are mine.
- **Whole packages:** A package cannot be split across two trips.
- **Exact fit:** A trip whose load equals the capacity is allowed.
- **Repeated weights:** The source says that the packages have different weights. I read this as "weights can vary", so equal weights are allowed.
- **Unused days:** The ship may finish early. When `D` is larger than the number of packages, the answer is the heaviest weight.
- **Empty list:** No packages need no capacity, so the answer is 0. The plan is an empty list, and `days_needed` returns 0.
- **Invalid days:** `days` must be a whole number of at least 1, even for an empty list. Anything else raises `ValueError`.
- **Invalid weights:** Every weight must be a whole number of at least 1. Zero, negative numbers, floats, strings and booleans raise `ValueError`.
- **Invalid capacity:** `days_needed` raises `ValueError` when the capacity is not a whole number, is negative, or is below the heaviest package.
- **Invalid package limit:** `max_packages` must be a whole number of at least 1, or the function raises `ValueError`.
- **Any-order limit:** `min_ship_capacity_any_order` raises `ValueError` for more than 12 packages.
- **Input safety:** The functions do not change `weights`.
