# l035: Count subarrays whose first and last elements are the maximum

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not tagged | **Round:** not tagged, listed as 55 minutes | **Reported month:** not tagged | **Mentions:** 1

**Source:** a reported LinkedIn interview (month not given). Only a short summary was available, and its last line was cut off. The summary gives the task and a target running time. It shows no examples, no limits, no variants and no follow-ups, so every one of those below is mine.

## Problem

You receive a list of integers `nums`. A subarray is a block of neighboring entries, and it holds at least one entry.

Call a subarray good when its first entry and its last entry are both equal to the largest value inside it. The largest value may also appear in the middle of the block.

Write `count_max_bounded(nums)`. It returns the number of good subarrays. Two blocks at different positions count separately, even when they hold the same values.

## Examples

All of these examples are mine:

```text
nums = [2, 1, 2]       -> 4     (three single entries, and the whole list)
nums = [2, 3, 2]       -> 3     (the whole list fails, because 3 is larger than its ends)
nums = [5, 5, 5]       -> 6     (every block is good)
nums = [3, 1, 3, 2, 3] -> 8     (five single entries, and three blocks that start and end at a 3)
nums = [4, 2, 2, 4, 2] -> 7     (five single entries, [2, 2], and [4, 2, 2, 4])
nums = [-1, -3, -1]    -> 4
nums = []              -> 0
```

## Constraints

The source shows no limits. I choose these:

- The list holds between 0 and $10^5$ integers.
- Each integer is between $-10^9$ and $10^9$.
- The source sets the target at $O(n)$ time for a list of $n$ entries.

## Variants

The source shows no variants. These three are mine.

1. **Minimum length:** Implement `count_max_bounded_min_length(nums, min_length)`. It counts only the good subarrays that hold at least `min_length` entries. For `[3, 1, 3, 2, 3]` and `min_length = 3` the answer is 3, and for `min_length = 4` it is 1.
2. **Longest block:** Implement `longest_max_bounded(nums)`. It returns `(start, end)`, the first and last index of a longest good subarray. For `[4, 2, 2, 4, 2]` the answer is `(0, 3)`.
3. **Live feed:** Implement the class `MaxBoundedCounter`. The numbers arrive one at a time. `add(value)` appends a number and returns the count of good subarrays among all numbers so far. `total()` returns the same count without adding anything. Adding 2, 1, 2 returns 1, 2, 4.

## Follow-ups

All of these are mine.

1. Count the subarrays whose first and last entries are both the minimum.
2. Can the answer overflow a 32-bit integer?
3. The first and last entries must be equal, and every entry strictly between them must be smaller. What changes?
4. The list is split across many machines. How do you compute the answer?
5. The live feed never ends. How much memory does the counter need?
6. How would you test this without a judge?

## Assumptions

- A single entry is a good subarray, because it is its own first entry, last entry and maximum.
- Ties are allowed. An interior entry that equals the ends does not spoil the block, and only a strictly larger entry does.
- An empty list has no subarrays, so both counting functions return 0 and a new `MaxBoundedCounter` has a total of 0.
- `longest_max_bounded` raises `ValueError` for an empty list, because there is no block to return. When several blocks share the greatest length, it returns the one with the smallest start.
- Indices start at 0, and `end` is included in the block.
- Every entry must be an `int`. A `bool`, a float, a string or `None` raises `ValueError`.
- `min_length` must be an `int` of at least 1, and anything else raises `ValueError`. A `min_length` above the list length gives 0.
- An `add` call that raises `ValueError` leaves the counter unchanged.
- The functions accept any iterable, including one that can be read only once, and they do not change the input.
- The code does not enforce the size limits, and it accepts longer lists and larger integers.
