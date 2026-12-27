# s030: Longest run of ones after flipping at most K zeros

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE (SDE) | **Level:** not shown | **Round:** onsite round 3 (data structures and algorithms), question 1 of 3 | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (Oct 2026). The candidate confirmed that the problem matches LeetCode 1004. The source gives the task, the input format, the limits and one example.

**Round note:** The same round then asked for the time that an infection or fire needs to cover a tree, and for a message suppression task. The source advises finishing this problem in under 10 minutes and stating the time and space costs.

## Problem

You receive a list `nums` that holds only 0s and 1s, and an integer `k` that is at least 0.

One flip turns a single 0 into a 1. You may make at most `k` flips, anywhere in the list.

Return the length of the longest unbroken block of 1s that you can create.

Write `longest_ones(nums, k)`. The source also describes a text form of the task, in which the input is one JSON object with the keys `nums` and `k`, and the output is one integer. Write `solve_json(text)` for that form.

## Examples

This example comes from the source:

```text
{"nums": [1,1,1,0,0,0,1,1,1,1,0], "k": 2}  -> 6
```

These examples are mine:

```text
nums = [1, 0, 1, 1, 0, 1],  k = 0  -> 2
nums = [1, 0, 1, 1, 0, 1],  k = 1  -> 4
nums = [0, 0, 0],           k = 0  -> 0
nums = [0, 0, 0],           k = 2  -> 2
nums = [1, 1, 1],           k = 0  -> 3
nums = [1, 0, 1],           k = 3  -> 3
```

## Constraints

These limits come from the source:

- The list holds between 1 and 100,000 entries.
- Each entry is 0 or 1.
- `k` is between 0 and the length of the list.

## Variants

The source shows no variants. These four are mine, for practice.

1. **Report the block:** Write `longest_ones_block(nums, k)`. It returns `(start, end)` for the best block `nums[start:end]`, so `end` is not included. The source example gives `(4, 10)`.
2. **One forced deletion:** Write `longest_ones_after_deletion(nums)`. You must delete exactly one entry, and the list closes the gap. Return the longest block of 1s afterwards. `[1, 1, 0, 1]` gives 3 and `[1, 1, 1]` gives 2.
3. **Many limits:** Write `longest_ones_for_limits(nums, limits)`. The list stays fixed, and you return one answer for each value of `k` in `limits`, in the same order. `[1, 0, 1, 1, 0, 1]` with limits `[0, 1, 2]` gives `[2, 4, 6]`.
4. **Live feed:** Write the class `OnesTracker(k)`. `add(bit)` appends one entry and returns the best length over all entries so far. `best()` returns the same length without adding anything. With `k = 1`, adding 1, 0, 1, 0, 1, 1 returns 1, 2, 3, 3, 3, 4.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. The source asks you to test the edges. Which cases do you check first?
2. Could the left end of the block move by at most one step for each new entry? Is the answer still right?
3. Each zero has its own cost to flip, and you have a total budget. What changes?
4. The list is circular, so a block may wrap from the end to the start. What changes?
5. The list is split across many machines. How do you compute the answer?
6. The live feed never ends. How much memory do you need?

## Assumptions

- "At most" means that you may use fewer flips than allowed. When `k` is at least the number of zeros, the answer is the length of the list.
- The source keeps `k` at or below the length of the list. My code also accepts a larger `k`, and it gives the length of the list.
- The source never sends an empty list. My code returns 0 for it, and `longest_ones_after_deletion([])` also returns 0.
- Flips are only counted, and the input list does not change.
- When several blocks share the greatest length, `longest_ones_block` returns the one with the smallest start. When the greatest length is 0, it returns `(0, 0)`.
- The deletion is required even when every entry is 1. No flips are allowed in that variant.
- Every entry must be the integer 0 or 1. Any other value, including `True`, `1.0` and `"1"`, raises `ValueError`.
- `k` and every limit must be an integer of at least 0. A negative number, a `bool` or another type raises `ValueError`.
- `solve_json` raises `ValueError` when the text is not valid JSON, is not an object, or lacks one of the two keys. It also requires `nums` to be a JSON list. Extra keys are ignored.
- An `add` call that raises `ValueError` leaves the tracker unchanged.
- The code does not enforce the upper size limit.
