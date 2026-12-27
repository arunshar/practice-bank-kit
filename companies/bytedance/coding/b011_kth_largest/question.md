# b011: K-th largest value without a heap

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: MLE (TikTok Ads and Search) | level: PhD candidates | round: phone screen, first round | reported month: Oct 2026 | mentions: 1 | difficulty: medium

**Source:** a reported ByteDance interview (Oct 2026). Only a short summary of the question was available. The follow-up text was not available.

## Problem

You receive an array of integers `nums` and an integer `k`. Return the value that would stand in position `k` if the array were ordered from largest to smallest, where position 1 is the maximum.

You may not use a heap or a priority queue. The source matches this problem to LeetCode 215. The function name in this bank is `find_kth_largest(nums, k)`.

## Examples

The source shows no example. All four examples below were written for this bank.

| `nums` | `k` | Answer | Reason |
|---|---|---|---|
| `[7, 2, 9, 4, 1]` | 2 | 7 | The order from the large side is 9, 7, 4, 2, 1. |
| `[5, 8, 8, 3]` | 2 | 8 | Each copy of 8 takes its own position. With `k = 3` the answer is 5. |
| `[-4, -1, -7]` | 3 | -7 | With `k` equal to the length, the answer is the minimum. |
| `[6]` | 1 | 6 | The array has one item. |

## Constraints

- Heaps are not allowed. This is the only rule that the source states.
- The source gives no limit on the array length or on the values.
- The source does not settle the target running time. It tells the candidate to ask early whether the goal is expected or worst-case linear time.

## Variants

The source shows no variant. These variants were added for practice:

1. **Worst-case linear time:** Return the same value with a guaranteed O(n) running time. The tests call two versions, `find_kth_largest_linear(nums, k)` and `find_kth_largest_introselect(nums, k)`.
2. **Top k values:** Return the `k` largest values in any order, with `top_k_largest(nums, k)`.
3. **Distinct values:** Return the k-th largest value when repeated values count once, with `kth_largest_distinct(nums, k)`.
4. **Small value range:** All integers lie in a narrow range, so use that fact. The function is `kth_largest_counting(nums, k, max_range=10000000)`, and it raises `ValueError` when `max - min + 1` is above `max_range`.
5. **Read-only array:** You may not change the array, and you have only O(1) extra memory. The function is `kth_largest_read_only(nums, k)`.
6. **Stream:** The values arrive one at a time and `n` is too large to store. Heaps are still not allowed. The function is `kth_largest_stream(stream, k)`.

## Follow-ups

The first follow-up comes from the source. The second one comes from the source's advice to be ready to discuss the pivot. The others were added as likely next questions.

1. Can you improve this solution? The interviewer says that a quicksort-style answer is not optimal.
2. How do you choose the pivot, and what input makes your choice slow?
3. What happens when many values are equal?
4. When would you pick a heap if it were allowed?
5. How would you solve this when the array is split across many machines?

## Round notes

- **Shared round:** The same first round also held a detailed discussion of a paper and a hand-written multi-head attention. The source warns that this code must therefore be fast and free of bugs.
- **Tests to run:** The source suggests arrays with many equal values, `k = 1` and `k = n`.

## Assumptions

1. **Running-time target:** The source does not say whether the target is expected or worst-case O(n). The base answer has expected O(n) time, and a second version has worst-case O(n) time.
2. **Ties:** Equal values count separately, so a value that appears twice fills two positions. Variant 3 uses the other rule.
3. **Changing the input:** The source does not say whether the array may be changed. The main function works on a copy, and `find_kth_largest_in_place(nums, k)` reorders the input. After that call, the first `k` items are `k` largest values, and `nums[k - 1]` is the answer.
4. **Valid rank:** `k` must be an integer from 1 to `len(nums)`. Any other `k`, a boolean `k`, and an empty array raise `ValueError`.
5. **Too few distinct values:** Variant 3 raises `ValueError` when the array has fewer than `k` distinct values. The stream variant does the same when fewer than `k` values arrive.
6. **Value type:** Values are integers. Variants 4 and 5 need integers, and the other versions need only a consistent order. Floating-point NaN has no consistent order, so it is out of scope.
7. **Sorting:** The source bans only heaps. A full sort is allowed as a first answer, and it is not the goal.
