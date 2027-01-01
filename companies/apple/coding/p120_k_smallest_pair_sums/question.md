# p120: K pairs with the smallest sums from two sorted arrays

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Jan 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Jan 2026). The question page gives a full statement with two examples and the limits. It shows no variant and no follow-up.

## Problem

You get two integer arrays, `nums1` and `nums2`. Each one is sorted so that its values never decrease. You also get an integer `k`.

A pair `(u, v)` takes one element `u` from `nums1` and one element `v` from `nums2`. Write `k_smallest_pairs(nums1, nums2, k)`, which returns the `k` pairs with the smallest sums `u + v`.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine.

| Example | `nums1` | `nums2` | `k` | Result |
|---|---|---|---|---|
| 1 | [1, 7, 11] | [2, 4, 6] | 3 | [[1, 2], [1, 4], [1, 6]] |
| 2 | [1, 1, 2] | [1, 2, 3] | 2 | [[1, 1], [1, 1]] |
| 3 | [-5, -1, 3] | [-4, 2] | 4 | [[-5, -4], [-1, -4], [-5, 2], [3, -4]] |
| 4 | [1, 2] | [1, 2] | 2 | [[1, 1], [1, 2]] |
| 5 | [1, 2] | [5, 9] | 10 | [[1, 5], [2, 5], [1, 9], [2, 9]] |

- In example 2, the two equal values in `nums1` are different elements, so each one forms its own pair.
- In example 4, the pairs `[1, 2]` and `[2, 1]` tie at the sum 3. My tie rule below picks the one with the smaller first value.
- In example 5, there are only 4 pairs, so the result holds all of them.

## Constraints

These come from the source.

- `1 <= nums1.length, nums2.length <= 10^5`.
- `-10^9 <= nums1[i], nums2[i] <= 10^9`.
- In each array, no value is smaller than the one before it.
- `1 <= k <= 10^4`.

## Variants

The source shows none. These three are my own practice extensions.

1. **No fixed k:** Write `pairs_by_sum(nums1, nums2)`. It yields the pairs one at a time in the same order, and the caller may stop whenever it wants. The work must depend on the number of pairs taken and not on the array lengths.
2. **Only the kth sum:** Write `kth_smallest_sum(nums1, nums2, k)`. It returns one number, the sum at position `k` counted from 1. Here `k` may be as large as the number of pairs, which is up to $10^{10}$, so you cannot list the pairs.
   - Example: for [1, 7, 11], [2, 4, 6] and `k = 4`, the answer is 9.
3. **More arrays:** Write `k_smallest_sums(arrays, k)`. Each sum takes one element from every array. It returns the `k` smallest sums in ascending order.
   - Example: for [1, 3], [2, 4], [0, 5] and `k = 4`, the answer is [3, 5, 5, 7].

## Follow-ups

The source shows none. These are my own practice questions.

1. Can you solve it without a special data structure, now that `k` is at most $10^4$?
2. What changes when `k` is close to the number of all pairs?
3. Can you do better when the `k` pairs may come back in any order?
4. The caller wants index pairs, or only pairs with different values. What changes?
5. What changes when you want the smallest products, and values can be negative?
6. What could go wrong with the numbers in Java or C++?

## Assumptions

- **Order of the result:** Smaller sums come first. The source does not state an order, but both of its examples are in this order.
- **Ties:** When sums are equal, the pair with the smaller `u` comes first. The source does not state a rule, and an interviewer may accept any choice.
- **Repeated values:** Every pair of positions counts once, so equal pairs can repeat.
- **k above the number of pairs:** The function returns all pairs.
- **Empty array:** The source rules it out. The code returns an empty list for it in `k_smallest_pairs`, `pairs_by_sum` and `k_smallest_sums`.
- **Bad k:** A `k` that is not an integer of at least 1 raises `ValueError`. A boolean is not accepted. `kth_smallest_sum` also raises it when `k` is larger than the number of pairs, so an empty array raises it for every `k`.
- **No arrays in variant 3:** An empty list of arrays raises `ValueError`.
- **Sorted input:** The caller guarantees it. The code does not check it, because a check would read both arrays in full.
- **Limits that the code does not check:** It accepts a larger `k`, longer arrays and larger values.
