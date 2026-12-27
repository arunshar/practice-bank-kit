# s144: Minimum cost to process tasks when some have priority and groups can be halved

**Metadata:** kind coding | topic backtracking and recursion | roles new graduate software engineer | level new grad | round online assessment | reported month Nov 2026 | mentions 1

**Source:** a reported Microsoft interview (Nov 2026).

## Problem

A processor has `n` tasks numbered 1 to `n`. At the start they form one contiguous group. `k` of them are priority tasks, and `priorityTasks` lists their positions.

You may treat any group as follows.

- **No priority task in the group:** You may process the whole group for a flat cost of `normalTime`, whatever its length.
- **At least one priority task:** You may process the group directly for `priorityTime * count * length`. `count` is the number of priority tasks in the group, and `length` is the number of all tasks in it.
- **Splitting:** You may cut a group of more than one task into two equal halves at no cost. You then handle each half on its own.

Return the smallest total cost to process all `n` tasks.

**Input:** Line 1 holds `n k normalTime priorityTime`. Line 2 holds the `k` positions, and it may be empty.

**Output:** one integer, the minimum total cost.

In code, write `min_processing_cost(n, priority_tasks, normal_time, priority_time) -> int`. Also write `solve(text) -> str`, which takes the whole input text and returns the output line without a newline.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

**Example 1:**

```text
input:
4 1 3 2
3
output:
7
```

Processing [1,4] directly costs 8. Cutting it gives [1,2], which costs 3, and [3,4], which costs 4 directly. Cutting [3,4] again would cost 5. The total is 7.

**Example 2 (no priority task):** `n = 8`, `priorityTasks = []`, `normalTime = 5`, `priorityTime = 9` gives `5`.

**Example 3 (all priority):** `n = 4`, `priorityTasks = [1, 2, 3, 4]`, `normalTime = 1`, `priorityTime = 5` gives `20`.

**Example 4:** `n = 8`, `priorityTasks = [1]`, `normalTime = 3`, `priorityTime = 2` gives `10`.

## Constraints

The source says the real limits are unknown. Every line below is an assumption.

- `1 <= n <= 10^9`, and `n` is a power of two.
- `0 <= k <= 10^5`, and `k <= n`.
- The positions are distinct integers from 1 to `n`, in any order.
- `normalTime` and `priorityTime` are integers that are zero or larger.
- Invalid arguments raise `ValueError`.

## Variants

The source shows no variant.

## Follow-ups

The source shows no follow-up. Both of these are my own practice additions.

1. **Any length:** `n` is any positive integer, and a cut gives the first half the extra task when the length is odd. Write `min_cost_any_length(n, priority_tasks, normal_time, priority_time) -> int`.
2. **Show the plan:** For a power of two or any other length (cut as above), return the groups that are processed, as `(first, last)` pairs from left to right. When keeping a group whole costs the same as cutting it, keep it whole. Write `processing_groups(n, priority_tasks, normal_time, priority_time) -> list[tuple[int, int]]`.

## Assumptions

- **Power of two:** The source says this detail is not fully remembered. The two base functions reject any other `n`.
- **Limits:** The limits on `n` and `k` are the source's practice assumptions. The signs of the two times are my choice.
- **Positions:** The list may be unsorted. A repeated position, a position below 1 or a position above `n` raises `ValueError`.
- **Group with no priority task:** Its flat cost is charged once for each processed group, even when `normalTime` is 0.
- **Single priority task:** A group of length 1 with a priority task costs `priorityTime`, even when `normalTime` is smaller.
- **Ties:** A tie between keeping and cutting does not change the cost. The plan keeps the group whole.
- **Input text:** Numbers use the ASCII digits 0 to 9 and are separated by white space. When `k = 0`, line 2 may be empty or missing. A wrong count of numbers or extra non-blank lines raise `ValueError`.
- **Large answers:** The answer may exceed 32 bits.
