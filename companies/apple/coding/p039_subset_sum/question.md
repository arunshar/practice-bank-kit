# p039: Subset sum: decide, then list every subset

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Difficulty:** medium | **Reported:** Jul 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Jul 2026). The page gives short requirements for both parts. It shows no examples and no input limits.

## Problem

You receive an array `arr` of non-negative integers and an integer `target`. The round has two parts, and the second part starts once the first one works.

**Part 1:** Write `has_subset_sum(arr, target)`. It returns `True` when some subset of the array adds up to exactly `target`, and `False` otherwise. Each array element may be used at most once.

**Part 2:** Write `all_subsets_with_sum(arr, target)`. It returns every subset of the array whose elements add up to `target`. Printing the subsets is also accepted in the interview.

You must state the time and the space cost of each part. For Part 2, that includes the space used by the recursion.

## Examples

The source shows no examples. All of these are mine.

| `arr` | `target` | Part 1 | Part 2, in any order |
|---|---|---|---|
| [5, 1, 8, 3, 2] | 10 | True | [5, 3, 2], [8, 2] |
| [4, 6, 10] | 9 | False | no subsets |
| [2, 2, 3] | 5 | True | [2, 3], [2, 3] |
| [0, 7] | 7 | True | [7], [0, 7] |
| [3, 1] | 0 | True | [] (the empty subset) |
| [] | 4 | False | no subsets |

In the third row, the two answers use different copies of the value 2.

## Constraints

- Every array element is a non-negative integer.
- Part 1 must run in O(n * target) time and use O(target) extra space, where n is the array length.
- Part 2 is expected to run in O(2^n) time.
- The source gives no size limits. For practice, I suggest n * target up to about 10^7 in Part 1 and n up to about 20 in Part 2.

## Variants

The source names a required technique for each part. The names are in solution.md, so that this page does not spoil the drill.

The source has only the two parts above. The variants below are mine, and each one is a natural next question.

- **Variant 1, distinct by value:** `distinct_subsets_with_sum(arr, target)` lists each combination of values once. For [2, 2, 3] and target 5, it returns only [2, 3].
- **Variant 2, one witness:** `find_one_subset(arr, target)` returns one valid subset, or `None` when there is none. It must keep the cost limits of Part 1.
- **Variant 3, count only:** `count_subsets_with_sum(arr, target)` returns how many subsets Part 2 would list, without listing them. It must keep the time limit of Part 1.
- **Variant 4, long array with few answers:** `iter_subsets_with_sum(arr, target)` yields the same subsets as Part 2, one at a time. It must stay fast when the array is long but the number of answers is small. One case is 1,500 ones with target 1,500.
- **Variant 5, any integers:** `has_subset_sum_any_integers(arr, target)` answers Part 1 when values may be negative or very large. The array has at most about 40 elements.

## Follow-ups

Follow-ups 1 and 2 come from the source. The others are mine.

1. After the yes or no version works, can you list every subset that reaches the target?
2. What are the time and the space of each part? How much space does the recursion use?
3. Is O(n * target) polynomial in the size of the input?
4. Is O(2^n) the full cost of Part 2 when you also count writing the answers?
5. What changes when equal values should count as the same choice?
6. How would you return one valid subset without using more memory than Part 1?
7. What would you do when the target is huge, or when values can be negative?
8. What changes in Part 1 if each element can be used any number of times?

## Assumptions

- **Equal values:** The source does not say whether equal values at different positions make different subsets. In Part 2 they do, so the same list of values can appear more than once. Variant 1 covers the other reading.
- **Empty subset:** The empty subset is valid and has sum 0. Target 0 is therefore reachable for every array, including an empty one.
- **Zeros:** A zero is an ordinary element. It can be added to any answer, so each zero doubles the number of answers in Part 2.
- **Negative target:** The result is `False`, no subsets, a count of 0 or `None`, because non-negative values cannot reach it. Variant 5 treats a negative target as an ordinary target.
- **Bad input:** An element or a target that is not an integer raises `ValueError`. A boolean is not accepted as an integer. A negative element raises `ValueError` everywhere except in Variant 5.
- **When errors appear:** `iter_subsets_with_sum` checks its input at the call, before the first subset is requested.
- **Order:** The subsets may come in any order. Inside a subset, values keep their array order. Variant 1 lists the values of each subset in non-decreasing order.
- **Input array:** The functions do not change `arr`.
