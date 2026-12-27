# b065: Longest increasing subsequence, two solutions

**Metadata:** kind coding | topic dynamic programming on sequences, knapsack and intervals | role SWE | level summer intern | tech screen, first round, after a resume deep dive with a measurement and signal-privacy team | reported month Nov 2026 | mentions 1 | difficulty medium

**Source:** This is a reported ByteDance interview (Nov 2026). The report named the problem as LeetCode 300, unchanged, and asked for the length of the longest strictly increasing subsequence. It gave no examples and no limits. The approach, solution and follow-up sections of the source were not available, so their content is not known.

## Problem

You receive a list of integers `nums`. You may delete any of the values, or none, and the values that stay keep their original order. The kept values do not have to be neighbors in the list.

Find the largest number of values that you can keep so that each kept value is strictly larger than the kept value before it. Return that number.

The report says that one solution was not enough. Be ready to write two different solutions with different running times.

## Examples

The source showed no example. All of these examples were written for this bank.

| `nums` | Answer | One longest choice |
|---|---|---|
| `[4, 1, 6, 2, 3, 8, 5]` | 4 | `[1, 2, 3, 8]` |
| `[1, 9, 2, 8, 3, 7]` | 4 | `[1, 2, 3, 7]` |
| `[3, 5, 6, 2, 1]` | 3 | `[3, 5, 6]` |
| `[-3, -1, -2, 0]` | 3 | `[-3, -1, 0]` |
| `[9, 7, 4]` | 1 | `[9]` |
| `[5, 5, 5]` | 1 | `[5]` |
| `[3, 5, 5, 6, 2, 2, 1]` | 3 | `[3, 5, 6]` |
| `[]` | 0 | `[]` |

## Constraints

The report gave no limits. The length limit is from the standard form, and the rest was chosen for this bank.

- The length of `nums` is from 1 to 2500 in the standard form. The bank tests also use an empty list and much longer lists.
- Each value is an integer of any sign, and values may repeat.
- One solution should run in $O(n \log n)$ time, where $n$ is the length of `nums`.

## Variants

The source listed no variant. These six are common changes to the problem and were added for this bank.

1. **Return the values:** Return one longest strictly increasing subsequence, and keep the $O(n \log n)$ time.
2. **Allow equal neighbors:** Each kept value must be at least as large as the one before it.
3. **Length at each position:** For every index, return the length of the longest strictly increasing subsequence that ends exactly there.
4. **Count the longest ones:** Return how many different sets of positions give a longest strictly increasing subsequence.
5. **Largest sum:** Return the largest sum of a strictly increasing subsequence. It may be shorter than the longest one.
6. **Reach a target length:** The values arrive as a stream, and `k` is given. Return whether the stream has a strictly increasing subsequence of length `k`, use $O(k)$ memory, and stop reading as early as possible.

## Follow-ups

The first two follow-ups come from the interview report. The candidate had already given an $O(n \log n)$ answer.

1. Give an $O(n^2)$ approach as well.
2. Rewrite the solution as dynamic programming.

An interviewer could reasonably ask these questions too. They were written for this bank.

3. Does the data that your fast solution keeps always form a longest increasing subsequence itself?
4. Which property of that data makes each step of the fast solution both quick and correct?
5. When would you prefer the $O(n^2)$ solution?
6. What changes if the values come from a small range $1$ to $U$?
7. How would you test the two solutions?

The source also gave preparation advice. Follow-up 3 matches one of its points, and these two cover the rest.

8. Dry run both solutions by hand on `[3, 5, 5, 6, 2, 2, 1]`, which has repeated values. The list was chosen for this bank.
9. Write one solution, and then switch to the other in under five minutes.

## Assumptions

- **Return value:** The source asks for the length, so the base problem returns the length. Variant 1 returns the values.
- **Ties:** The base problem is strict, as the source states, so two equal values are never kept together. Only variant 2 allows equal values.
- **Empty list:** The length is 0, the returned subsequence is `[]`, and variant 3 returns `[]`.
- **Several longest answers:** Variant 1 may return any of them. The tests check that the result is valid and has the right length.
- **Meaning of different in variant 4:** Two choices differ when their positions differ, even if the values look the same. `[5, 5, 5]` therefore gives 3. The empty list gives 1, because the only choice is to keep nothing.
- **Negative values in variant 5:** You may keep nothing, and that has sum 0. The result is therefore never below 0.
- **Target length in variant 6:** `k = 0` returns `True` without reading any value. A negative `k` raises `ValueError`.
- **Order of the two solutions:** The report describes the fast answer first and the $O(n^2)$ version second. The solution file covers both, and either order works in practice.
- **Input list:** No function changes the caller's list.
- **Value type:** The values are integers, so any two of them can be compared. A floating-point NaN has no place in the order and is not supported.
