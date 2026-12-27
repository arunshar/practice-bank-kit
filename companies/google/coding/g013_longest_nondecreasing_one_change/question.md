# g013: Longest non-decreasing subarray with one replacement

**Metadata:** kind coding, topic dynamic programming on 1-D arrays, roles SWE, level early-career L3 and new grad, round phone screen and onsite coding (45 minutes), reported Oct 2026, mentions 2.

## Problem

You receive an integer array `nums`. You may pick at most one position and overwrite its value with any integer you like. After that single edit, find the longest contiguous block of the array in which every element is less than or equal to the element after it. Return the length of that block.

The edit is optional, so an array that is already non-decreasing simply returns its full length. The edit also counts only once for the whole array, so you cannot fix two different dips.

## Examples

- `nums = [1, 0, 3, 4, 5, 2, 3]` returns `5`. Overwrite the `0` at index 1 with `1`, and the block `[1, 1, 3, 4, 5]` is non-decreasing with length 5.
- `nums = []` returns `0`.
- `nums = [7]` returns `1`.
- `nums = [5, 4]` returns `2`, because either element can be overwritten to fit the other.
- `nums = [1, 2, 3]` returns `3`, and no edit is needed.
- `nums = [1, 5, 2, 3]` returns `4`. Overwrite the `5` with any value from 1 to 2.
- `nums = [3, 1, 2, 0]` returns `3`. Overwrite the `3` with a value of at most 1 to get `[1, 1, 2]`.

## Variants

- **Strict, no edit:** Find the longest strictly increasing contiguous block with no edit allowed. Some rounds open with this warm-up.
- **Non-strict, no edit:** Find the longest non-decreasing contiguous block with no edit allowed.
- **Strict, one integer edit:** Keep the single edit, but the block must be strictly increasing and the new value must be an integer.
- **Strict, one real edit:** Same as the strict variant, but the new value may be any real number.

## Follow-ups

- Compare the time and space cost of the brute force, the left-run and right-run arrays, and a constant-space scan. The reports say a brute-force first pass was usually followed by a request to optimize.
- **Extra practice (not in the reports):** Return the start and end indices of a best block, not only its length.
- **Extra practice (not in the reports):** Generalize to at most `k` edits.

## Assumptions

- **Return value:** The function returns the length of the block. The bounds follow-up returns a half-open pair `(start, end)`.
- **Empty input:** An empty array returns 0.
- **Edit value:** The new value can be any integer of any size. This means an edit at the edge of a block can always extend that block by one.
- **Bridge rule:** An edit in the middle joins the run on its left to the run on its right only if one value can sit between both neighbors. For the non-decreasing case that needs `nums[i-1] <= nums[i+1]`.
- **Strict integer bridge:** The strict integer case needs room for an integer strictly between the neighbors, so it needs `nums[i+1] - nums[i-1] >= 2`.
- **At most one edit:** Using zero edits is allowed.
- **Input size:** Assume `n` up to about `10^5`, so the interviewer expects a linear solution.
