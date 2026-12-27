# g045: Longest increasing subarray, then one replacement (LC 674 / LC 3738)

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles not stated (useful for SWE and Research Engineer loops), level not stated, round coding round, reported Aug to Oct 2026 (a reported Google interview, Oct 2026), mentions 1.

## Problem

The trends report names one coding round after two problem numbers and tags it with "array" and "subarray". No full statement for this round was available, so the statement below rebuilds the round from the two problem numbers and from the related entry g013.

**Part 1 (LC 674 style):** You get an integer array `nums`. A subarray is a run of consecutive positions. Return the length of the longest subarray whose values are strictly increasing, so that `nums[i] < nums[i+1]` holds for every adjacent pair inside it.

**Part 2 (LC 3738 style):** Now you may replace at most one element of `nums` with any integer you like. After that replacement, return the length of the longest subarray that is non-decreasing, so that `nums[i] <= nums[i+1]` holds for every adjacent pair inside it.

## Examples

Part 1 examples:

- `nums = [1, 3, 5, 4, 7]` gives `3`, because `[1, 3, 5]` is the longest strictly increasing run.
- `nums = [2, 2, 2, 2, 2]` gives `1`, because equal neighbors break a strict run.
- `nums = [1, 0, 3, 4, 5, 2, 3]` gives `4`, from `[0, 3, 4, 5]`.

Part 2 examples:

- `nums = [1, 0, 3, 4, 5, 2, 3]` gives `5`. Replace the `0` with `1` to get `[1, 1, 3, 4, 5]`. This example comes from the related entry g013.
- `nums = [1, 2, 3, 1, 2]` gives `4`. Replace the second `1` with `3` to get `[1, 2, 3, 3]`.
- `nums = [2, 2, 2, 2, 2]` gives `5`, because the whole array is already non-decreasing.
- `nums = [1, 3, 5, 4, 7]` gives `5`. Replace `4` with `5` or `6`.

## Variants

- **Non-decreasing with no change:** Part 1 with `<=` in place of `<`.
- **Strict with one integer replacement:** The run must be strictly increasing after one integer replacement. A replaced value between two neighbors `a` and `b` needs `a < x < b`, so the bridge works only when `b - a >= 2`. For example, `[1, 2, 3, 3, 4, 5]` gives `4`.
- **Strict with one real-valued replacement:** The same as above, but the new value may be any real number, so `a < b` is enough for a bridge. For example, `[1, 2, 3, 3, 4, 5]` gives `6` with `3.5`.
- **Return the location:** Return the start and end indices of the longest run, and break ties by taking the first run.

## Follow-ups

- Explain the brute force first, then give the linear solution and compare the complexity of the approaches.
- Solve Part 2 in $O(1)$ extra space.
- Generalize Part 2 to at most `k` replacements.
- Handle `nums` as a stream that you can read only once.

## Assumptions

- **Problem identity:** The record does not say what LC 3738 asks. This entry treats it as "longest non-decreasing subarray after replacing at most one element", which matches the one-replacement follow-up described in g013. Ask the interviewer to confirm strict versus non-strict before coding.
- **Empty input:** An empty array returns `0`.
- **Value range:** Values are any integers, and the replacement may be any integer with no bounds. So a replaced element at either end of a run can always extend that run by one.
- **At most one:** Using zero replacements is allowed, so the Part 2 answer is never smaller than the Part 1 non-decreasing answer.
- **Short arrays:** Any array of length 1 or 2 returns its own length in Part 2, because one change can always fix a single pair.
- **Output:** The base functions return a length. Only the location variant returns indices.
- **Size:** `n` can reach about `10^5`, so the interviewer expects an $O(n)$ answer.
