# l043: Longest run of ones with a constraint

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** Senior | **Round:** onsite coding, data structures and arrays | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Oct 2026). The post is dated October 2026, and it tags the interview itself as April to June 2026. Only a short summary was available. It asks for the longest run of 1s (or 3s) in a binary or integer array under some extra constraint, and it does not say what the constraint was. The trends report lists the same question with only a title and one keyword. The constraint used below is my assumption, and every example, limit, variant and follow-up is mine.

## Problem

You receive a list of integers `nums` and an integer `target`, which is 1 by default. The report mentions both 1s and 3s, so the target is a parameter here. A block is a group of neighboring entries.

**Part 1, the plain run:** Write `longest_run(nums, target)`. It returns the length of the longest block in which every entry equals `target`.

**Part 2, the constrained run:** You may now change at most `max_changes` entries of the list to `target`. Write `longest_run_with_changes(nums, target, max_changes)`. It returns the greatest length of a block that can be made all `target` this way. The function only reports the length, and it does not change the list.

## Examples

The source shows no examples. All of these are mine:

```text
Part 1
nums = [1, 1, 0, 1, 1, 1],     target = 1                   -> 3
nums = [3, 3, 1, 3, 0, 3, 3],  target = 3                   -> 2
nums = [0, 0, 0],              target = 1                   -> 0

Part 2
nums = [1, 0, 1, 1, 0, 1],     target = 1, max_changes = 1  -> 4
nums = [3, 3, 1, 3, 0, 3, 3],  target = 3, max_changes = 1  -> 4
nums = [3, 3, 1, 3, 0, 3, 3],  target = 3, max_changes = 2  -> 7
nums = [0, 0, 0],              target = 1, max_changes = 2  -> 2
nums = [],                     target = 1, max_changes = 5  -> 0
```

## Constraints

The source shows no limits. I choose these:

- The list holds between 0 and $2 \times 10^5$ integers.
- Each entry and the target are between $-10^9$ and $10^9$.
- `max_changes` is at least 0, and it may be larger than the length of the list.
- Your method should be fast enough for the longest list with any `max_changes`.

## Variants

The source shows no variants. These four are mine.

1. **Report the block:** Implement `longest_run_block(nums, target, max_changes)`. It returns `(start, end)` for the best block `nums[start:end]`, so `end` is not included. For `[3, 3, 1, 3, 0, 3, 3]`, target 3 and one change, the answer is `(0, 4)`.
2. **One deletion:** Implement `longest_run_after_deletion(nums, target)`. You must delete exactly one entry, and the list closes the gap. Return the longest plain run of `target` afterwards. For target 1, `[1, 1, 0, 1]` gives 3 and `[1, 1, 1]` gives 2.
3. **Free choice of value:** Implement `longest_equal_run(nums, max_changes)`. No target is given, and the block may be made all 1s, all 3s, or all of any other single value. For `[1, 1, 3, 3, 3, 1]` the answers for 0, 1 and 2 changes are 3, 4 and 5.
4. **Live feed:** Implement the class `RunTracker(target, max_changes)`. `add(value)` appends one number and returns the best length over all numbers so far. `best()` returns the same length without adding anything. With target 1 and one change, adding 1, 0, 1, 0, 1, 1 returns 1, 2, 3, 3, 3, 4.

## Follow-ups

All of these are mine.

1. Each entry has its own cost to change, and you have a total budget. What changes?
2. The list is fixed, and many queries arrive with different values of `max_changes`. How do you answer them quickly?
3. The list is circular, so a block may wrap from the end to the start. What changes?
4. The list is split across many machines. How do you compute the answer?
5. The live feed never ends. How much memory does the tracker need?
6. How would you test this without running code, as in a round where execution is off?

## Assumptions

- **The missing constraint:** At most `max_changes` entries may be changed to `target`. In the interview, ask for the real rule before you write code.
- **1s or 3s:** A run holds one value only. A block that mixes 1s and 3s is not a run, and the target says which value counts. Variant 3 covers the other reading, where either value may win.
- "At most" means that you may use fewer changes than allowed. When `max_changes` is at least the length of the list, the answer is the length of the list.
- With `max_changes = 0`, Part 2 gives the same answer as Part 1.
- An empty list gives 0. A list without the target gives 0 when no change is allowed.
- When several blocks share the greatest length, `longest_run_block` returns the one with the smallest start. When the greatest length is 0, it returns `(0, 0)`.
- In the deletion variant, the deletion is required even when every entry is the target. An empty list has nothing to delete, and I return 0 for it.
- `longest_equal_run` may choose any integer, but a value that is absent from the block never does better than one that is present.
- Every entry and the target must be an `int`. A `bool`, a float, a string or `None` raises `ValueError`.
- `max_changes` must be an `int` of at least 0, and anything else raises `ValueError`.
- An `add` call that raises `ValueError` leaves the tracker unchanged.
- The functions accept any iterable, including one that can be read only once, and they do not change the input.
- The code does not enforce the size limits.
