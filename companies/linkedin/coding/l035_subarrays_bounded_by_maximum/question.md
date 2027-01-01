# l035: Count subarrays whose first and last elements are the maximum

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding, listed as 55 minutes | **Reported month:** Nov 2025 (last asked 13 Nov 2025) | **Mentions:** 1, marked as a single report | **Difficulty:** medium

**Source:** a reported LinkedIn interview (Nov 2025). The source gives the function signature, the rule, one example, the target running time and the way the round went. The variants and most follow-ups below are mine.

## Problem

You receive a list of integers `arr`. A subarray is a block of neighboring entries, and it holds at least one entry.

Call a subarray good when its first entry and its last entry are both equal to the largest value inside it. The largest value may also appear in the middle of the block.

Write `count_first_last_max_subarrays(arr)`. It returns the number of good subarrays. Two blocks at different positions count separately, even when they hold the same values.

**What is graded:** The source says that this round was graded harshly. The interviewer doubted the candidate's method without giving a proof, and the candidate had to defend it aloud. State why your method is right before you write the code.

## Examples

The first example comes from the source. The others are mine.

```text
arr = [3, 1, 1, 3]    -> 6     (four single entries, [1, 1], and the whole list)
arr = [2, 1, 2]       -> 4     (three single entries, and the whole list)
arr = [2, 3, 2]       -> 3     (the whole list fails, because 3 is larger than its ends)
arr = [5, 5, 5]       -> 6     (every block is good)
arr = [3, 1, 3, 2, 3] -> 8     (five single entries, and three blocks that start and end at a 3)
arr = [4, 2, 2, 4, 2] -> 7     (five single entries, [2, 2], and [4, 2, 2, 4])
arr = [-1, -3, -1]    -> 4
arr = []              -> 0
```

## Constraints

- The interviewer first accepts a small list and later raises the length $n$ to $10^5$. This comes from the source, and it rules out a solution that checks every block.
- The source sets the target at $O(n)$ time.
- I choose the other limits. The list may be empty, and each integer is between $-10^9$ and $10^9$.

## Variants

The source shows no variants. These three are practice variants from this bank.

1. **Minimum length:** Implement `count_max_bounded_min_length(nums, min_length)`. It counts only the good subarrays that hold at least `min_length` entries. For `[3, 1, 3, 2, 3]` and `min_length = 3` the answer is 3, and for `min_length = 4` it is 1.
2. **Longest block:** Implement `longest_max_bounded(nums)`. It returns `(start, end)`, the first and last index of a longest good subarray. For `[4, 2, 2, 4, 2]` the answer is `(0, 3)`.
3. **Live feed:** Implement the class `MaxBoundedCounter`. The numbers arrive one at a time. `add(value)` appends a number and returns the count of good subarrays among all numbers so far. `total()` returns the same count without adding anything. Adding 2, 1, 2 returns 1, 2, 4.

## Follow-ups

1. **Defend it (from the source):** The interviewer says that your method is wrong and gives no example. How do you prove that it is right?
2. **Larger input (from the source):** Your first solution checks every pair of ends, and the interviewer raises the length to 100,000. What do you change?
3. **Same family (from the source):** Which well-known problems have the same structure, and how do their solutions relate to yours?
4. **Minimum (mine):** Count the subarrays whose first and last entries are both the minimum.
5. **Overflow (mine):** Can the answer overflow a 32-bit integer?
6. **Smaller inside (mine):** The first and last entries must be equal, and every entry strictly between them must be smaller. What changes?
7. **Many machines (mine):** The list is split across many machines. How do you compute the answer?
8. **Endless feed (mine):** The live feed never ends. How much memory does the counter need?
9. **Testing (mine):** How would you test this without a judge?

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
