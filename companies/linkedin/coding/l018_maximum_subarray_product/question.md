# l018: Maximum product subarray

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE, Infra Eng | **Level:** Senior, infrastructure | **Round:** phone screen, one of two coding problems in the same call | **Reported month:** Oct 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported LinkedIn interview (Oct 2026). The candidate named the problem only by its number, LeetCode 152. The statement, examples and limits come from write-ups that the source added to that report.

## Problem

You receive a list of integers `nums` with at least one element. A subarray is a run of one or more neighboring elements, taken in their original order.

Multiply the elements of each subarray together. Write `max_product(nums)` so that it returns the largest product that any subarray reaches.

## Examples

These two examples come from the source:

```text
nums = [2, 3, -2, 4]  -> 6   (the subarray [2, 3])
nums = [-2, 0, -1]    -> 0
```

The source also suggests testing `[-2, 3, -4]`, but it does not print the answer. I worked out the answer 24, which uses the whole list.

These examples are mine:

```text
nums = [-5]                 -> -5   (a subarray cannot be empty)
nums = [-1, -2, -3]         -> 6    (the subarray [-2, -3])
nums = [2, -5, -2, -4, 3]   -> 24   (the subarray [-2, -4, 3])
nums = [0, 2]               -> 2
```

## Constraints

- `1 <= len(nums) <= 2 * 10^4`
- `-10 <= nums[i] <= 10`
- The product of every subarray fits in a signed 32-bit integer.

## Variants

The source shows no variants. This one is mine, for practice:

1. **Report the subarray:** write `max_product_range(nums)`, which returns `(product, start, end)`. Both positions count from 0, and `end` is included. When several subarrays reach the largest product, return the one with the smallest `start`, and then the one with the smallest `end`.

## Follow-ups

The source lists no interviewer follow-ups. It does advise preparing a short explanation, which is the first item here in my words. The other items are mine.

1. In two sentences, explain why a correct solution to the maximum sum problem, l017 (maximum_subarray_sum), fails when you only replace addition with multiplication.
2. Can an intermediate value overflow a 32-bit integer in your solution?
3. What changes if the promise about 32-bit products is removed?
4. What if the numbers arrive as a stream, and the caller wants the best product so far after each one?
5. What if the values are floating-point numbers?

## Assumptions

- **Empty input:** the source promises at least one element. Both functions raise `ValueError` for an empty list.
- **Single element:** a subarray of length one is allowed, so a list with one negative number returns that negative number.
- **Zero:** a subarray that contains a zero has product 0, and it competes like any other subarray.
- **Ties:** `max_product` returns only the value, so ties do not matter there. `max_product_range` uses the smallest `start`, and then the smallest `end`. For `[-2, 0, -1]` it returns `(0, 0, 1)`.
- **Input format:** one write-up wraps the list in a JSON object with the key `nums`. The functions here take the list itself.
- **Limits:** the code does not check the type of the elements, the value range or the 32-bit promise. It returns exact answers for integers outside the limits.
- **Mutation:** the input list is not changed.
- **Order of the pair:** the candidate listed the product problem before the sum problem, and one write-up shows them the other way round. Prepare for either order.
