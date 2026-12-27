# g005: Range duplicate check with constant-time queries

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE and MLE, level L4, round onsite coding (45 minutes), reported Sep 2026 (reports from Aug to Oct 2026), mentions 3.

**Source:** a reported Google interview (Sep 2026). In one L4 onsite this was the second question of a round that opened with weighted job scheduling.

## Problem

You are given an integer array `a` of length $n$. A query names a range `[l, r]`, and you must report whether every value inside that range appears only once. The question escalates through three stages, and the interviewer states the complexity target for each stage out loud.

**Stage 1:** Answer one query. A hash set over the range is enough here.

**Stage 2:** Use a sliding window to find duplicates. The report gave no details for this stage. This bank reads it as the classic window check, which asks whether any two equal values sit at most `k` positions apart, and it also covers answering the range check by walking a window across the array.

**Stage 3:** Answer many queries on the same array. The workload has many reads and few writes. Preprocessing must take $O(n)$ time and $O(n)$ space, and each query must take $O(1)$ time.

**Update variant:** One version of the round lets the array change between queries. A single position is assigned a new value, and the update should cost at most linear time.

## Examples

The reports gave no examples. The following examples are made up for this bank and use 0-indexed, inclusive ranges.

| Array | Query `[l, r]` | Distinct? | Reason |
|---|---|---|---|
| `[1, 2, 3, 1, 4]` | `[0, 2]` | true | The values 1, 2, 3 are all different. |
| `[1, 2, 3, 1, 4]` | `[0, 3]` | false | The value 1 appears at index 0 and index 3. |
| `[1, 2, 3, 1, 4]` | `[1, 4]` | true | The values 2, 3, 1, 4 are all different. |
| `[5, 5]` | `[0, 1]` | false | The value 5 repeats. |
| `[7]` | `[0, 0]` | true | A single element is always distinct. |

Window example: in `[1, 2, 3, 1]`, the two 1s are 3 apart, so `k = 3` reports a duplicate and `k = 2` does not.

Update example: start with `[1, 2, 3, 1, 4]`. After `a[3] = 5`, the query `[0, 4]` becomes true. After `a[4] = 2`, the query `[0, 4]` becomes false and `[2, 4]` stays true.

## Follow-ups

1. Ask whether the array can change between queries and whether the ranges are inclusive.
2. State the cost of updating one element. Explain which `prev` entries change and why the update stays linear.
3. (Natural extension) Make both queries and updates logarithmic.

## Assumptions

- Indices are 0-based and both ends of a range are inclusive, with `0 <= l <= r < n`.
- Values are hashable integers of any size, including negatives and very large numbers.
- An empty range never occurs. A range of length one is always distinct.
- The array is static for Stage 3. The update variant assigns `a[i] = v` and keeps the length fixed.
- The linear-cost update target means $O(n)$ per update, because the report did not show the exact bound. The logarithmic version is offered as a stronger answer.
- In the window variant, "at most `k` apart" means two indices `i < j` with `a[i] == a[j]` and `j - i <= k`.
