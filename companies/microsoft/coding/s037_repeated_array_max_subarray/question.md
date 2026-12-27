# s037: Maximum subarray sum, then over K concatenations

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** MLE | **Level:** not tagged | **Round:** onsite coding | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The question write-up was readable in full. It states the two tasks and gives a solution outline and preparation notes. It shows no signature, no example and no limits. The source rates the question as medium. The Part 1 answer is reused from the linkedin bank (l017), and Part 2 is new here.

## Problem

You receive a list of integers `nums`. A subarray is a block of neighboring entries, so it cannot skip an entry.

**Part 1:** Write `max_subarray_sum(nums)`. It returns the largest sum that any subarray of `nums` has.

**Part 2:** Now you also receive a positive integer `k`. Picture a long list made of `k` copies of `nums`, placed one after another. Write `max_repeated_subarray_sum(nums, k)`. It returns the largest sum that any subarray of the long list has.

The source calls Part 1 the warm-up and Part 2 the real question.

## Examples

The source shows no examples. These are all mine, and each block is nonempty.

```text
Part 1
nums = [-2, 1, -3, 4, -1, 2, 1, -5, 4]  -> 6     (the block [4, -1, 2, 1])
nums = [-3, -1, -2]                     -> -1

Part 2
nums = [1, 2],      k = 3  -> 9     (all of 1, 2, 1, 2, 1, 2)
nums = [3, -4, 2],  k = 1  -> 3     (the block [3])
nums = [3, -4, 2],  k = 2  -> 5     (the block [2, 3] across the join)
nums = [3, -4, 2],  k = 5  -> 8     (the block runs from the last entry of copy 1 to the first entry of copy 5)
nums = [3, -6, 2],  k = 5  -> 5     (the block [2, 3] across a join)
nums = [-3, -1, -2], k = 4 -> -1
```

## Constraints

The source gives no limits. It says that the size of `k` is not specified and should be asked. I plan for these limits:

- The list holds between 1 and $10^5$ integers, and each one is between $-10^4$ and $10^4$.
- `k` is between 1 and $10^9$, so the long list may be too large to store.

## Variants

The source describes the first two variants as the common public version of the problem. It does not say that the interviewer used them. The third variant is mine.

1. **The empty block counts:** `max_repeated_subarray_sum(nums, k, allow_empty=True)` may also choose no entries, which has sum 0. The answer is then at least 0.
2. **Large answers:** Implement `max_repeated_subarray_sum_mod(nums, k, modulus)`. The empty block counts, and the function returns the true largest sum modulo `modulus`. The default modulus is $10^9 + 7$.
3. **Input that can be read only once:** Implement `max_repeated_subarray_sum_stream(nums, k)`. It returns the same value as Part 2 with nonempty blocks. `nums` may now be an iterator, and you may not store its entries.

## Follow-ups

1. Part 2 is itself the follow-up in the source. The source also asks for the same check under both rules, with the empty block and without it.
2. How large can the answer get, and does it fit in a 64-bit integer? (mine)
3. How does Part 2 with `k = 2` differ from the circular version, where the last entry is next to the first? (mine)
4. How would you also return where the best block starts and ends? (mine)
5. What if the pieces are not all the same list, but a long sequence of pieces drawn from a few different lists? (mine)

## Assumptions

- The empty block does not count by default, so a list of negative numbers has a negative answer. The source leaves this open, and `allow_empty=True` covers the other rule.
- `k` is the total number of copies, so `k = 1` is the list itself. The phrase "joined to itself K times" could also mean `k + 1` copies, and the caller would then pass `k + 1`.
- `k` must be an `int` of at least 1. Zero, a negative number, a `bool` or a float raises `ValueError`.
- An empty list raises `ValueError` in every function, even when the empty block counts.
- Every entry must be an `int`. A `bool`, a float or a string raises `ValueError`.
- `modulus` must be an `int` of at least 1. The largest sum is chosen first, and only the final answer is reduced.
- Only the sum is returned, so ties between blocks do not matter. A block may touch or cross any number of joins.
- `max_repeated_subarray_sum` and `max_repeated_subarray_sum_mod` take a list or a tuple. `max_subarray_sum` and `max_repeated_subarray_sum_stream` take any iterable.
- The code does not enforce the size limits above, and it accepts larger integers.
