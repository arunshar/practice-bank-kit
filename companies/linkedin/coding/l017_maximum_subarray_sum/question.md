# l017: Maximum subarray sum

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE, Infra Eng | **Level:** Senior, infrastructure | **Round:** phone screen, one of two coding problems | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Oct 2026). The candidate gave only two LeetCode numbers, 53 and 152. The full statement, the example and the limits below come from the source's own write-up of LeetCode 53, so the interviewer's exact wording is not known. The candidate lists the product problem first, and the source's question page lists the sum problem first. The source tags the pair as medium.

## Problem

You receive a list of integers `nums` that holds at least one number. A subarray is a block of neighboring entries, so it cannot skip an entry. It must hold at least one entry.

Write `max_subarray_sum(nums)`. It returns the largest sum that any subarray of `nums` has. Only the sum is needed.

## Examples

This example comes from the source:

```text
nums = [-2, 1, -3, 4, -1, 2, 1, -5, 4] -> 6      (the block [4, -1, 2, 1])
```

These examples are mine:

```text
nums = [-3, -1, -2] -> -1      (the block must hold at least one number)
nums = [5]          -> 5
nums = [1, 2, 3]    -> 6       (the block may be the whole list)
```

## Constraints

The source gives these limits:

- The list holds between 1 and $10^5$ integers.
- Each integer is between $-10^4$ and $10^4$.

## Variants

The source shows no variants of this problem. These three are mine.

1. **Return the block too:** Implement `max_subarray_range(nums)`. It returns `(best_sum, start, end)`, where `start` and `end` are the first and last index of a best block. For `[0, 3, -3, 3]` the answer is `(3, 0, 1)` under the tie rule in Assumptions.
2. **Circular list:** Implement `max_circular_subarray_sum(nums)`. The last entry is now a neighbor of the first entry, so a block may run past the end and continue at the front. A block may use each entry at most once. For `[5, -3, 5]` the answer is 10.
3. **Updates and range questions:** Implement the class `RangeBestSum`. `RangeBestSum(nums)` prepares the object. `set(index, value)` replaces one number. `best(start, end)` returns the largest subarray sum inside positions `start` to `end`, with both ends included. Many calls of both kinds arrive in any order, so each call should be much faster than a scan of the list.

## Follow-ups

1. Solve the product version, LeetCode 152: return the largest product of a nonempty subarray. (This one is from the source, and it is the other problem of the same phone screen. The bank holds it as l018.) The source's examples are `[2, 3, -2, 4] -> 6` and `[-2, 0, -1] -> 0`. The source also suggests testing `[-2, 3, -4]`, and I computed its answer as 24.
2. Explain in two sentences why the sum solution does not carry over to products unchanged. (This one is from the source, as preparation advice.)
3. What changes when the empty block is allowed? (mine)
4. What happens when the numbers arrive as an endless stream? (mine)
5. The list is split across many machines. How do you compute the answer? (mine)
6. Can the sum overflow a 32-bit integer? (mine)

## Assumptions

- The empty block is not allowed, so a list of negative numbers has a negative answer.
- An empty list is outside the limits, so every function and the class raise `ValueError` for it.
- Every entry must be an `int`. A `bool`, a float or a string raises `ValueError`.
- The code does not enforce the size limits, and it accepts larger lists and larger integers.
- The source wraps the input in a JSON object. I choose a plain Python list and leave the parsing out.
- In my version, the first three functions accept any iterable, and `max_subarray_sum` and `max_circular_subarray_sum` must work when the input can be read only once.
- Indices start at 0, and both ends of a range are included. A block of one entry has `start == end`.
- When several blocks share the best sum, `max_subarray_range` returns the one with the smallest `start`. If there is still a tie, it returns the one with the smallest `end`. Zeros count as entries, so a leading zero belongs to the block and a trailing zero does not.
- In the circular variant, the block may cover the whole list once, but it never covers an entry twice.
- In `RangeBestSum`, an index that is negative, too large or not an `int` raises `ValueError`. So does a range with `start > end`.
- `RangeBestSum` copies the numbers, so later edits to the caller's list have no effect. A rejected call to `set` changes nothing.
