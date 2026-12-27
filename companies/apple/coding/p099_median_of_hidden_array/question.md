# p099: Median of a hidden array through counting queries

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** hard | **Reported:** Feb 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). The question page gives a full statement, three examples and constraints. It shows no variant and no follow-up.

## Problem

An array `nums` holds $n$ integers, and values may repeat. You want its median, but you may not read the array. You can only ask three questions about it.

- `countLess(x)` returns how many elements are strictly smaller than `x`.
- `countGreater(x)` returns how many elements are strictly larger than `x`.
- `total()` returns $n$.

The argument `x` can be any integer. It does not have to appear in the array.

The median here is the $k$-th smallest element, where $k = (n + 1) // 2$ and positions start at 1. For odd $n$ this is the middle element. For even $n$ it is the lower of the two middle elements. The answer is therefore always a value that appears in the array.

Your solution should make $O(\log M)$ query calls, where $M$ is the size of the value range.

The automatic grader passes `nums` straight to your function. You must still treat it as hidden. Do not index it or sort it. Write the three query helpers inside your function and use only those.

Write two Python functions.

- `find_median(nums) -> int` matches the grader.
- `find_median_with_oracle(oracle) -> int` receives an object with the methods `total()`, `count_less(x)` and `count_greater(x)`, which are the Python names of the three queries.

## Examples

All three examples come from the source.

| Input `nums` | $k$ | Output |
|---|---|---|
| `[3, 1, 5]` | 2 | `3` |
| `[7, 2, 9, 4, 6]` | 3 | `6` |
| `[5, 5, 5, 1, 9]` | 3 | `5` |

## Constraints

- $1 \le n \le 10^5$.
- $-10^9 \le$ `nums[i]` $\le 10^9$.
- The median is an element of `nums`.

## Variants

The source shows none. All four variants below are my own practice additions.

1. **Any rank:** Write `find_kth_smallest(oracle, k, low, high)`. It returns the $k$-th smallest element, with `k` from 1 to $n$. Every element should lie in `[low, high]`, and the two bounds default to the limits in Constraints.
2. **Unknown value range:** Write `find_median_unbounded(oracle)`. The elements can be any integers, and you are given no bounds.
3. **Average of the two middle values:** Write `find_average_median(oracle)`. It returns a float. For even $n$ it is the mean of the two middle elements, and for odd $n$ it is the middle element.
4. **Array split across machines:** Write `find_median_across_shards(shards)`. Each item in the list is an oracle for one part of the array. A part may be empty. Return the lower median of all parts together.

## Follow-ups

The source shows none. These are my own.

1. How many query calls does your solution make for the limits above?
2. Can any method make fewer calls in the worst case?
3. What changes if you only have `countLess` and `total`?
4. What changes if the elements are real numbers?
5. What can go wrong with the midpoint and the range in Java or C++?

## Assumptions

- **Rank:** $k = (n + 1) // 2$, counted from 1. This follows the source. For `[1, 2]` the answer is `1`.
- **Ties:** Equal values each take their own position in sorted order. For `[5, 5, 5, 1, 9]` positions 2, 3 and 4 all hold `5`.
- **Strict counts:** Both count queries exclude elements equal to `x`.
- **Range limits:** Both limits $-10^9$ and $10^9$ are included. The base functions assume every element lies inside them and do not check it. The source states this as a constraint.
- **Empty array:** The source requires $n \ge 1$. My code raises `ValueError` when `total()` is 0.
- **Bad arguments:** `find_kth_smallest` raises `ValueError` when `k` is outside 1 to $n$, or when `low > high`. It also raises `ValueError` when the counts show that the answer is outside `[low, high]`.
- **Oracle answers:** The queries are exact, and the array does not change during a search.
- **Call budget:** One call of `count_less` or `count_greater` counts as one call. A search over several parts sends one call to each part.
