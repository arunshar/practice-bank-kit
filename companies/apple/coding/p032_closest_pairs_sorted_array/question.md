# p032: K closest value pairs in a sorted array

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** ICT4 | **Round:** virtual onsite, coding, fourth onsite round | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Apple interview (Aug 2026). The source holds the full question and the matching interview report. The candidate's own account is short: the array, the distance, the goal and one example. The order rules, the limit on `k` and the text format come from an expanded version of the problem that the source added to the report.

## Problem

You are given a list `nums` whose numbers never decrease from left to right, and an integer `k`.

Choose two different positions `i < j`. They form a pair with the distance `|nums[i] - nums[j]|`. Every choice of two positions counts as its own pair, and one position may belong to many pairs.

Return the `k` pairs with the smallest distances. Report each pair by its values, as `(nums[i], nums[j])`, in this order:

1. The smaller distance comes first.
2. For equal distances, the smaller `i` comes first.
3. If `i` is also equal, the smaller `j` comes first.

Write `k_closest_pairs(nums, k)`, and state its time and space cost.

The expanded version also gives a text format. The first line holds `n k`, and the second line holds the `n` numbers. The output has one pair per line, written as `left right`. Write `solve_text(text)` for this format.

## Examples

**Example 1 (from the source):**

```text
nums   = [1, 2, 4, 7, 11, 16], k = 2
answer = [(1, 2), (2, 4)]
```

The distances are 1 and 2. In the text format, the input is `6 2` and then `1 2 4 7 11 16`. The output is `1 2` and then `2 4`.

**Example 2 (written for this bank):**

```text
nums   = [1, 2, 4, 7, 11, 16], k = 5
answer = [(1, 2), (2, 4), (1, 4), (4, 7), (7, 11)]
```

The distances are 1, 2, 3, 3 and 4. The pair `(1, 4)` comes before `(4, 7)` because its left position is smaller.

**Example 3 (written for this bank):**

```text
nums   = [5, 5, 5], k = 2
answer = [(5, 5), (5, 5)]
```

These are the position pairs `(0, 1)` and `(0, 2)`. Equal values at different positions make different pairs.

## Constraints

- `nums` is sorted in non-decreasing order.
- `0 <= k <= n * (n - 1) / 2` in the expanded version, where `n` is the length of `nums`. The source states only the upper limit.
- The source gives no limits on `n` or on the size of the numbers.

## Variants

Variants 1 and 2 come from the source, which names them as other readings of the prompt. The source gives no examples for them, so the examples here were written for this bank. Variant 3 was also written for this bank.

1. **Neighbors only:** Only pairs of neighboring positions `(i, i + 1)` are allowed. Write `k_closest_adjacent_pairs(nums, k)` with the same order rules. For `[1, 2, 4, 7, 11, 16]` and `k = 3`, the answer is `[(1, 2), (2, 4), (4, 7)]`.
2. **No shared position:** Two returned pairs must not use the same position. The source says that you must first agree on the goal, because two goals are reasonable.
   - **Smallest total:** Choose `k` pairs whose distances have the smallest possible sum. Write `disjoint_pairs_min_total(nums, k)`. For `[0, 3, 5, 8]` and `k = 2`, the answer is `[(0, 3), (5, 8)]`, with a total of 6.
   - **Closest first:** Take the closest pair, remove its two positions, and repeat until you have `k` pairs. Write `disjoint_pairs_closest_first(nums, k)`. For the same input, the answer is `[(3, 5), (0, 8)]`, with a total of 10.
3. **Only the k-th distance:** `k` is huge, the numbers are integers, and the caller wants one number: the distance of the `k`-th pair in the order above. Write `kth_smallest_distance(nums, k)`. For `[1, 2, 4, 7, 11, 16]` and `k = 5`, the answer is 4.

## Follow-ups

The source shows no follow-up question. It does ask for the time and space cost. The follow-ups below were written for this bank.

1. What are the time and space costs, and what would you do when `k` is close to the number of pairs?
2. `n` is very large and `k` is small. Can you use less extra memory?
3. The caller does not know `k` in advance and wants to ask for one more pair at a time. What changes?
4. The input is not sorted. What changes?
5. Each pair of values should appear only once in the answer, even when values repeat. What changes?
6. How would you test this function?

## Assumptions

- **Reuse:** One position may appear in several pairs in the base problem. The source calls this the common reading, and the expanded version states it.
- **Duplicates:** Equal values are allowed. Pairs are counted by position, so the same value pair can appear more than once. A distance of 0 is valid.
- **Tie rule:** Equal distances are ordered by smaller `i` and then by smaller `j`. The expanded version states this. The neighbors-only and closest-first versions use the same rule.
- **Too few pairs:** The expanded version rules out a `k` above the number of pairs. This bank returns every allowed pair in that case, for all functions that return a list. With no shared positions, at most `n // 2` pairs exist.
- **Small inputs:** `k = 0`, an empty list and a list with one number all give an empty list.
- **Bad k:** A negative `k`, or a `k` that is not an integer, raises `ValueError`. `True` and `False` are not accepted as integers.
- **Bad numbers:** A list that is not sorted raises `ValueError`. So does a NaN or an infinite value, because its distances are not well defined.
- **Smallest total:** Pairs are returned from left to right. If several choices have the same smallest total, any one of them is accepted.
- **K-th distance:** `k` counts from 1. A `k` below 1 or above the number of pairs raises `ValueError`, because no such pair exists. A value that is not an integer also raises `ValueError`.
- **Text format:** The numbers are integers in ASCII digits with an optional sign. Any whitespace may separate them. A wrong count or a bad token raises `ValueError`. The output has no newline at the end, and it is empty when there are no pairs.
- **Very large floats:** A distance or a total that is too large for a float counts as infinity, so several of them tie. The input must not mix floats with integers that are too large for a float.
- **Input safety:** The functions do not change the caller's list.
