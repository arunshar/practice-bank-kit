# l053: Product of array except self

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, first coding question, after spoken questions on heap and stack memory, threads and processes, and semaphores and mutexes | **Reported month:** Sep 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). The candidate gave only a problem number, LeetCode 238. The report has no title, statement, example, limit or follow-up for it. The text below restates the standard problem from general knowledge, and the real interview may have changed it.

## Problem

You receive a list of integers `nums`. For each position, multiply together all the other elements of the list and leave out the element at that position.

Write `product_except_self(nums)`, which returns these products as a new list in position order. The new list has the same length as `nums`.

Your solution must not use division, and it must run in $O(n)$ time for a list of length $n$.

## Examples

The source gives no examples. All of these are mine:

```text
nums = [2, 3, 5]          -> [15, 10, 6]
nums = [7, 4]             -> [4, 7]
nums = [4, 0, -2, 3]      -> [0, -24, 0, 0]
nums = [0, 6, 0]          -> [0, 0, 0]
nums = [-1, -2, -3, -4]   -> [-24, -12, -8, -6]
```

In the third example, only the position of the zero gets a nonzero product, because every other product includes that zero.

## Constraints

The source gives no limits. These are the usual limits of the standard problem, as I remember them:

- `2 <= len(nums) <= 10^5`
- `-30 <= nums[i] <= 30`
- The products that the answer needs fit in a signed 32-bit integer.

## Variants

The source lists no variants. These three are mine:

1. **Division is allowed:** Write `product_except_self_with_division(nums)`. It returns the same list as the base problem, and it may divide. It must handle zeros and give exact integers.
2. **Leave out a window:** Write `product_outside_windows(nums, width)`. For each window of `width` neighboring elements, from left to right, it returns the product of all elements outside that window. For example, `[2, 3, 5, 7]` with `width = 2` gives `[35, 14, 6]`.
3. **Grid with a modulus:** Write `grid_product_except_self(grid, modulus)`. Each cell of the result holds the product of all the other cells in the grid, reduced modulo `modulus`. The modulus does not have to be prime. For example, `[[1, 2], [3, 4]]` with `modulus = 5` gives `[[4, 2], [3, 1]]`.

## Follow-ups

The source lists no follow-ups. The first one is part of the standard problem, and the others are mine:

1. Can you use only $O(1)$ extra space, when the returned list does not count?
2. Suppose division is allowed. What goes wrong, and how do you handle zeros?
3. The code runs in C++ or Java with fixed-width integers. Every answer fits. Can your intermediate values still overflow?
4. Elements now change between queries. How do you support `update(i, value)` and `query(i)`?
5. The list is split across many machines or threads. How do you compute the result?
6. What if the operation is not multiplication? Consider maximum, greatest common divisor or matrix multiplication.

## Assumptions

- **Short lists:** a list with fewer than two elements raises `ValueError` in every list function. A grid must have at least two cells in total, and a smaller grid also raises `ValueError`.
- **Zeros and negative numbers:** both are allowed anywhere.
- **Equal values:** two equal elements at different positions are separate, so leaving out one of them keeps the other.
- **Value types:** anything that is not an `int` raises `ValueError`, and so does a `bool`.
- **Size of values:** Python integers do not overflow, so the functions return exact products even beyond 32 bits.
- **Input safety:** the functions do not change the caller's list or grid.
- **Window width:** `width` is an `int` from 1 to `len(nums)`, and any other value raises `ValueError`. The result has `len(nums) - width + 1` entries.
- **Window that covers the whole list:** no element is left, and the product of no elements is 1, so the result is `[1]`.
- **Grid shape:** every row has the same length, which is at least 1. A ragged or empty grid raises `ValueError`.
- **Modulus:** `modulus` is an `int` that is at least 1, and any other value raises `ValueError`. Each result lies from 0 to `modulus - 1`, also when the product is negative. With `modulus = 1`, every result is 0.
