# a106: Longest consecutive sequence with gap at most k

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 60 minutes | **Reported:** May 2026 | **Mentions:** 1 (a single report) | **Difficulty:** medium

**Source:** a reported Amazon interview (May 2026). A full question page was available. It describes a change to LeetCode 128. It gives the task and the input names, but no worked examples and no input limits.

## Problem

You get an unsorted list of integers `nums` and an integer `k`.

In the classic problem, two values are consecutive when they differ by exactly 1. Here the rule is looser. Two values `a` and `b` are consecutive when $|a - b| \le k$.

Pick some of the distinct values in `nums` and arrange them in a row, so that every pair of neighbors in the row is consecutive under this rule. The positions of the values in `nums` do not matter. Return the largest number of values that such a row can hold.

Write `longest_sequence(nums, k)`, which returns that number.

## Examples

The source showed no worked examples, so all of these are mine. The source does note that `k = 1` gives the original LeetCode 128 problem, and the first row below checks that case.

| `nums` | `k` | Result | Reason |
|---|---|---|---|
| `[100, 4, 200, 1, 3, 2]` | `1` | `4` | The row is `1, 2, 3, 4`. |
| `[10, 4, 20, 1, 3, 12]` | `2` | `3` | The row `1, 3, 4` works. The value `10` is 6 away from `4`. |
| `[8, 2, 9, 3, 10, 40]` | `1` | `3` | The row `8, 9, 10` works. |
| `[5, 5, 5, 7]` | `2` | `2` | The row is `5, 7`, because a repeated value counts once. |
| `[-3, 0, 3]` | `3` | `3` | A difference of exactly `k` is allowed. |
| `[-3, 0, 3]` | `2` | `1` | No two values are close enough. |
| `[]` | `4` | `0` | There are no values. |

## Constraints

The source says that `k` is a positive integer. It gives no other limit, but it advises thinking about a list of $10^5$ values. The ranges below are my choices.

- `nums` holds 0 to $10^5$ integers, and each one is between $-10^9$ and $10^9$.
- $0 \le k \le 10^9$. I also accept $k = 0$, which is wider than the source. A negative `k` raises `ValueError`.
- The function must not change `nums`.

## Variants

The source raises the first one as an open point about repeated values. I added the other two as likely changes.

1. **Repeated values count:** `longest_sequence_with_repeats(nums, k)` counts every copy of a value. For `[5, 5, 5, 7]` and `k = 2` the result is `4`.
2. **Return the row:** `longest_sequence_values(nums, k)` returns the chosen values in increasing order. For `[10, 4, 20, 1, 3, 12]` and `k = 2` the result is `[1, 3, 4]`.
3. **Keep the input order:** `longest_ordered_subsequence(nums, k)` picks elements by position and keeps them in their original order. Neighbors in the pick must differ by at most `k`. For `[5, 1, 3]` and `k = 2` the result is `2`, while the base problem gives `3`.

## Follow-ups

The first four come from the preparation advice in the source. It does not say that the interviewer asked them. I added the rest.

1. Explain in about one minute why your method returns the right number.
2. How does your method behave when the list holds $10^5$ values?
3. A common solution to LeetCode 128 starts counting only at a value `v` when `v - 1` is absent. Can that test be reused here without change?
4. What should your function return when `k = 1`, and how does that help you check it?
5. Can you solve the base problem in expected linear time for any `k`? Write it as `longest_sequence_faster(nums, k)`.
6. The list is fixed, but many values of `k` arrive together. Write `longest_for_each_k(nums, ks)`.
7. Values arrive one at a time, and you must report the current answer after each one. Write a class `SequenceTracker(k)` with `add(value)`.
8. What changes if the stream can also delete values?
9. What if the list does not fit in the memory of one machine?
10. What if the values are floating-point numbers?

## Assumptions

- **Order:** The base problem ignores positions, as LeetCode 128 does. Variant 3 covers the other reading.
- **Repeats:** A repeated value counts once in the base problem, as in LeetCode 128. The source says to count distinct elements, but it also says that the report did not settle this point. Ask about it.
- **Touching rule:** A difference of exactly `k` is allowed, because the source says "at most".
- **Zero gap:** The source says that `k` is positive. I accept zero as an extra case. With `k = 0`, no two distinct values are consecutive. The base result is then 1 for any non-empty list. In variant 1 it is the count of the most frequent value.
- **Empty input:** The result is `0`, or `[]` for variant 2.
- **Bad input:** A negative `k` raises `ValueError` everywhere, including in `ks` and in `SequenceTracker`, even when the list is empty.
- **Ties:** Variant 2 returns the longest row with the smallest first value. The row always takes every value that it can.
- **Interface:** The source names the inputs `nums` and `k` but gives no function name, so all function names are mine.
