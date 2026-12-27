# a113: Cheapest range additions to reach a non-decreasing array

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, 40 minutes | **Reported:** Mar 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Mar 2026). It is a single report. The source gave the operation, the goal, one worked example, two test inputs, one follow-up and a few related problems. The wording here is our own. Each section below says which other material was added for this bank.

## Problem

You are given an array of integers. In one operation you choose a contiguous block of positions, with both ends included, and a positive integer `x`. The operation adds `x` to every element in the block, and it costs `x` no matter how long the block is.

You may perform any number of operations. Return the smallest total cost that leaves the array non-decreasing, which means that no element is smaller than the one before it.

```python
def min_total_addition(values: Sequence[int]) -> int: ...
```

## Examples

The source showed this example:

| values | Answer |
|---|---|
| `[3, 1, 2, 1]` | 3 |

The source suggested these two inputs as tests and gave no outputs. The answers are ours.

| values | Answer |
|---|---|
| `[1, 2, 3, 2, 1]` | 2 |
| `[5, 4, 3, 2, 1]` | 4 |

The examples below were written for this bank. All answers were checked against an exhaustive search.

| values | Answer | What a cheapest plan can reach |
|---|---|---|
| `[3, 1, 2]` | 2 | One operation adds 2 to positions 1 to 2 and gives `[3, 3, 4]`. |
| `[5, 3, 4, 1]` | 5 | The array can end as `[5, 5, 5, 5]`, and the `x` values add up to 5. |
| `[1, 2, 2, 7]` | 0 | The array is already non-decreasing. |
| `[4, 3, 2, 1]` | 3 | The array can end as `[4, 4, 4, 4]`. |
| `[-1, -4]` | 3 | The array can end as `[-1, -1]`. |
| `[]` and `[9]` | 0 | There is no pair of neighbors to fix. |

## Constraints

- The source gives no limits. Assume up to about $10^5$ elements, with values up to about $10^9$ in size.
- Values can be negative, zero or repeated.
- Positions are counted from 0.

## Variants

Variants 1 to 6 were added for this bank. Variants 7 and 8 come from the preparation notes of the source, and their exact rules are ours.

1. **Return the operations:** Write `addition_plan(values)`. It returns operations as `(left, right, x)` tuples. They must reach the smallest total cost, and among such plans they must use as few operations as possible.
2. **Count the operations:** Write `fewest_operations(values)`. The cost is now the number of operations, and the size of `x` is free.
3. **Lowest final array:** Write `lowest_final_plan(values)`. The plan must still have the smallest total cost, and every final element must also be as small as any non-decreasing result allows.
4. **Strictly increasing:** Write `min_total_addition_strict(values)`. Each element must end up larger than the one before it.
5. **Pay per element:** Write `min_total_lift(values)`. An operation now costs `x` times the length of its block.
6. **Live updates:** Write a class `AdditionCostTracker(values)`. Its method `add(left, right, delta)` changes the stored array, where `delta` can be any integer. Its method `cost()` returns the answer to the base problem for the current array.
7. **Mirror problem:** Write `min_total_subtraction(values)`. An operation now subtracts a positive `x` from a block. The array must end non-increasing, which means that no element is larger than the one before it. Return the smallest total of `x`.
8. **Build a target:** Write `min_total_to_build(target)`. You start from an array of zeros with the same length as `target`. Using the same additions, you must reach `target` exactly. Return the smallest total of `x`. For `[1, 2, 3, 2, 1]` the answer is 3, and for `[5, 4, 3, 2, 1]` it is 5.

## Follow-ups

Follow-ups 1 to 5 were added for this bank. Follow-up 6 comes from the source.

1. Suppose that `x` may also be negative and that an operation costs $|x|$. Does the answer change?
2. The array arrives as a stream and does not fit in memory. Can you still answer?
3. The array is split across many machines. How do you combine the partial results?
4. What can overflow in Java or C++?
5. How does the problem change if you must reach one exact target array?
6. Every operation must now use the same fixed value of `x`, which is given to you. What is the smallest total? Write `min_total_addition_fixed_step(values, step)`. For `[3, 1, 2, 1]` with `step = 3` the answer is 6.

## Assumptions

1. **Positive `x`:** Every operation uses an integer `x` of at least 1. Doing nothing is allowed and costs 0.
2. **Cost:** The cost is the sum of the `x` values. The title of the report speaks of a minimum number of operations, but its summary asks for the minimum sum of `x`. This entry follows the summary, and variant 2 covers the other reading.
3. **Equal neighbors:** Equal neighbors are fine in the base problem. They are a violation only in variant 4.
4. **Blocks:** A block includes both ends, so a block of one position has `left == right`. An empty block does not exist.
5. **Short arrays:** An empty array and an array of one element cost 0, and their plans are empty lists.
6. **Several valid plans:** Any plan that meets the stated conditions is accepted, in any order.
7. **Input safety:** Functions do not change the input array, and the tracker keeps its own copy.
8. **Bad input:** A value, position or `delta` that is not an integer raises `ValueError`, and `True` and `False` count as bad values. A position outside the array, a negative position or `left > right` also raises `ValueError`. A `delta` of 0 is allowed and changes nothing.
9. **Fixed `x`:** `step` is an integer of at least 1, and every operation adds exactly `step`. The function returns the sum of the `x` values, which is `step` times the number of operations. A `step` that is not a positive integer raises `ValueError`.
10. **Target values:** In variant 8 every target value must be at least 0, because additions cannot go below zero. A negative value raises `ValueError`. An empty target costs 0.
