# p138: Product of all the other values at each position

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Apr 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (Apr 2026). The source gives the task, one follow-up, two examples and the limits. It names no function. The answer is reused from the linkedin bank (l053) and checked against the examples and limits of this page.

## Problem

You receive a list of integers `nums`. Build a new list `output` of the same length. The entry at position `i` is the product of every element of `nums` apart from the one at position `i`.

Every product in the answer fits in a 32-bit integer.

For practice, you write `product_except_self(nums)`, which returns the new list.

The source adds one follow-up, and a strong candidate answers it right away: reach $O(n)$ time for a list of length $n$ without any division.

## Examples

The first two examples come from the source. The others are mine.

| `nums` | Output |
|---|---|
| `[1,2,4,6]` | `[48,24,12,8]` |
| `[-1,0,1,2,3]` | `[0,-6,0,0,0]` |
| `[2,3,5]` | `[15,10,6]` |
| `[7,4]` | `[4,7]` |
| `[0,6,0]` | `[0,0,0]` |
| `[-1,-2,-3,-4]` | `[-24,-12,-8,-6]` |

In the second example, only the position of the zero gets a nonzero product, because every other product includes that zero.

## Constraints

From the source:

- The list has between 2 and 1000 elements.
- Each value is between -20 and 20.
- Every product in the answer fits in a 32-bit integer.

## Variants

The source lists no variants. These three are mine:

1. **Division is allowed:** Write `product_except_self_with_division(nums)`. It returns the same list as the base problem, and it may divide. It must handle zeros and give exact integers.
2. **Leave out a window:** Write `product_outside_windows(nums, width)`. For each window of `width` neighboring elements, from left to right, it returns the product of all elements outside that window. For example, `[2, 3, 5, 7]` with `width = 2` gives `[35, 14, 6]`.
3. **Grid with a modulus:** Write `grid_product_except_self(grid, modulus)`. Each cell of the result holds the product of all the other cells in the grid, reduced modulo `modulus`. The modulus does not have to be prime. For example, `[[1, 2], [3, 4]]` with `modulus = 5` gives `[[4, 2], [3, 1]]`.

## Follow-ups

The first one comes from the source. The others are mine.

1. Can you reach $O(n)$ time without division?
2. Can you use only $O(1)$ extra space, when the returned list does not count?
3. Suppose division is allowed. What goes wrong, and how do you handle zeros?
4. The code runs in C++ or Java with 32-bit integers. Every answer fits. Can your intermediate values still overflow?
5. Elements now change between queries. How do you support `update(i, value)` and `query(i)`?
6. The list is split across many machines or threads. How do you compute the result?
7. What if the operation is not multiplication? Consider maximum, greatest common divisor or matrix multiplication.

## Assumptions

- **Short lists:** A list with fewer than two elements raises `ValueError` in every list function. A grid must have at least two cells in total, and a smaller grid also raises `ValueError`.
- **Zeros and negative numbers:** Both are allowed anywhere.
- **Equal values:** Two equal elements at different positions are separate, so leaving out one of them keeps the other.
- **Value types:** Anything that is not an `int` raises `ValueError`, and so does a `bool`.
- **Size of values:** Python integers do not overflow, so the functions return exact products even beyond 32 bits. The code does not enforce the limits of the source on length, values or products.
- **Input safety:** The functions do not change the caller's list or grid.
- **Window width:** The argument `width` is an `int` from 1 to `len(nums)`, and any other value raises `ValueError`. The result has `len(nums) - width + 1` entries.
- **Window that covers the whole list:** No element is left, and the product of no elements is 1, so the result is `[1]`.
- **Grid shape:** Every row has the same length, which is at least 1. A ragged or empty grid raises `ValueError`.
- **Modulus:** The argument `modulus` is an `int` that is at least 1, and any other value raises `ValueError`. Each result lies from 0 to `modulus - 1`, also when the product is negative. With `modulus = 1`, every result is 0.
