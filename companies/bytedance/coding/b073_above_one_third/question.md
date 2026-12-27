# b073: Values above one third in a sorted array

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** tech screen, 60 minutes | **Reported month:** Jun 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (Jun 2026). It is a single report. The source states the task, four examples, one follow-up and some preparation notes. The points it leaves open are settled in the Assumptions section.

## Problem

You receive a list `nums` of `n` integers in ascending order, and values may repeat. Call a value frequent when its number of occurrences is strictly larger than `n / 3`. Return all the frequent values, each one once.

Write `above_one_third(nums) -> list[int]`.

## Examples

These four examples come from the source:

| nums | result |
|---|---|
| `[1,2,3]` | `[]` |
| `[1,1,2,3,4]` | `[1]` |
| `[1,1,2,4,4]` | `[1,4]` |
| `[1,2,3,4,5,6,7]` | `[]` |

These examples are mine, and they show the edge cases:

| nums | result | what it covers |
|---|---|---|
| `[1,1,2,2,3,3]` | `[]` | each count is exactly `n / 3`, which is not enough |
| `[1,2,2]` | `[2]` | the smallest legal size with a repeat |
| `[7,7,7,7]` | `[7]` | one value fills the list and is reported once |
| `[1,2,3,4,4]` | `[4]` | the frequent value sits at the right end |
| `[0,1,1,1,2,3,4]` | `[1]` | the frequent value touches neither end |

## Constraints

- `n` is at least 3.
- `nums` is sorted in ascending order. The source says only that it is sorted, and all its examples are ascending.
- The source gives no upper limit on `n` or on the values.
- A linear scan is a correct first answer. The follow-up asks for less than $O(n)$ time.

## Variants

The source shows no variant. These five are mine, for extra practice. Variant 4 builds on a preparation note in the source.

1. **General fraction:** Write `more_than_fraction(nums, k) -> list[int]`. It returns every value of the sorted list that occurs strictly more than `n / k` times.
   Example: `[1,1,2,3,3,4,5]` with `k = 4` gives `[1,3]`, because a count must be above 1.75.
2. **Ties count:** Write `at_least_fraction(nums, k) -> list[int]`. It returns every value of the sorted list that occurs at least `n / k` times.
   Example: `[1,1,2,2,3,3]` with `k = 3` gives `[1,2,3]`.
3. **Unsorted input:** Write `above_one_third_unsorted(nums) -> list[int]`. The list has no order, and the extra memory must stay $O(1)$.
   Example: `[4,1,2,1,4]` gives `[1,4]`.
4. **Count one value:** Write `occurrences(nums, value) -> int`. It returns how many times `value` appears in the sorted list, in less than $O(n)$ time. Do not use a library helper.
   Example: `[1,1,2,4,4]` with `value = 4` gives `2`, and `value = 3` gives `0`.
5. **Answers with counts:** Write `above_one_third_with_counts(nums) -> list[tuple[int, int]]`. It returns a `(value, count)` pair for each frequent value of the sorted list, in less than $O(n)$ time.
   Example: `[1,1,2,4,4]` gives `[(1,2), (4,2)]`.

## Follow-ups

1. **From the source:** Use the sorted order to run in less than $O(n)$ time.
2. **From the source:** Explain why at most two values can be frequent.
3. **From the source:** Which inputs would you test? The source names a list with two answers and a list with no answer. It also names a case that depends on your method, and the solution file covers it.
4. **Mine:** Is your time bound the best possible?
5. **Mine:** How would you also return the count of each frequent value?

## Assumptions

1. **Output order:** The result is in ascending order. The source does not state an order, but its two-value example is ascending.
2. **Tie rule:** The comparison is strict and uses the exact fraction. A count of exactly `n / 3` does not qualify in the base problem. For integers, "more than `n / 3`" means "at least `n // 3 + 1`".
3. **No duplicates in the output:** A frequent value appears once in the result.
4. **Short lists:** The source promises at least 3 elements. My code also accepts shorter lists and applies the same definition, so `[]` gives `[]` and `[5]` gives `[5]`.
5. **Unsorted input to a sorted function:** The code trusts the caller and does not check the order, because a check needs $O(n)$ reads. The result is undefined when the promise is broken.
6. **Value of `k`:** `k` must be an integer that is at least 1. Any other value raises `ValueError`, and this includes booleans. With `k = 1` the strict version gives `[]`, because no value occurs more than `n` times.
7. **Mutation:** No function changes its input.
8. **Missing value:** `occurrences` returns 0 for a value that is not in the list, and also for an empty list.
9. **Meaning of "less than $O(n)$":** It refers to the number of elements read, and each read costs constant time.
