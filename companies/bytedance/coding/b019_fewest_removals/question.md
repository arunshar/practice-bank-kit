# b019: Fewest intervals to delete so that none overlap

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE (backend), USDS. **Level:** experienced hire, otherwise untagged. **Round:** phone screen and hiring-manager round. **Reported month:** Aug to Sep 2026. **Mentions:** 2. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (Aug to Sep 2026). Four pages feed this entry:

- The backend phone screen report gives the full statement and the limits, but its hints and test cases were not available.
- The full question page was available, but it gives no interface and no limits. It matches the task to LeetCode 435.
- The listing card gives only a one-line summary, and the trend row gives only a title and keywords.

The backend report was posted in Aug 2026, and its interview season is tagged Jan to Mar 2026. The same phone screen also had behavioral questions and a second coding task, which is b018. The hiring-manager round for USDS also contained behavioral questions.

## Problem

You receive `n` intervals. Each one is a pair `[start, end)` that includes `start` and excludes `end`.

Two intervals overlap when they share at least one point. An interval that ends exactly where another one starts does not overlap it.

Delete as few intervals as you can, so that no two of the intervals that remain overlap. Return the number of deleted intervals.

In the phone screen form, the first input line holds `n`, and each of the next `n` lines holds one `start end` pair. The program prints one integer.

## Examples

This example comes from the source:

| Input lines | Output | Reason |
|---|---|---|
| `4`, `1 2`, `2 3`, `3 4`, `1 3` | `1` | Deleting `1 3` leaves three intervals that only touch. |

I wrote these examples to cover the edge cases:

| Intervals | Output | Reason |
|---|---|---|
| `[[5,9]]` | `0` | A single interval has nothing to overlap. |
| `[[1,2],[1,2],[1,2]]` | `2` | Copies overlap each other, so only one can stay. |
| `[[1,100],[2,3],[4,5],[6,7]]` | `1` | Deleting the long interval frees the three short ones. |
| `[[1,4],[3,6],[5,8]]` | `1` | The middle interval overlaps both of its neighbors. |
| `[[-5,-3],[-3,0],[-4,-1]]` | `1` | Negative values follow the same rules. |

## Constraints

- `1 <= n <= 2 * 10^5`. This limit comes from the phone screen report.
- `-10^9 <= start < end <= 10^9`. This limit comes from the same report.
- The source does not promise any input order.

## Variants

1. **Longest total length (from the source, not confirmed):** The candidate's own short description asks for the greatest possible remaining length. Under this goal, you keep a set of intervals without overlaps whose lengths add up to the largest total. The number of deletions is only a tie-breaker.
2. **Fewest deletions, then largest coverage (from the title of the trend row):** The title mentions both goals but gives no rules. I read it as follows. Delete as few intervals as possible, and among those choices keep the largest total length.
3. **Touching counts as overlap (my addition):** Treat the intervals as closed, so `[1,2]` and `[2,3]` share the point 2 and cannot both stay.

## Follow-ups

The source shows no follow-up for this question. I wrote all of these for practice.

1. Return the positions of the intervals to delete, in addition to their number.
2. Prove that the greedy choice is correct.
3. The intervals already arrive sorted by start, one at a time. Can you answer with O(1) extra space?
4. You have `capacity` identical rooms, so up to `capacity` kept intervals may overlap at any moment. What is the fewest deletions now?
5. Why does sorting by start and keeping the first interval that fits fail? Why does taking the shortest interval first fail?

## Assumptions

1. **Goal:** The base question counts deletions. Total length matters only in variants 1 and 2. The reports disagree on this point, so ask about it first.
2. **Priority when both goals apply:** Variant 1 puts length first and deletions second. Variant 2 puts deletions first and length second.
3. **Touching rule:** Touching intervals do not overlap in the base question, in variants 1 and 2, and in every follow-up. Only variant 3 changes this rule. Both detailed pages use this rule, but neither one confirms that the interviewer stated it.
4. **Zero-length rule:** The limits require `start < end`, so `[3,3]` raises `ValueError` in every function. An interval with `start > end` also raises `ValueError`.
5. An interval without exactly two values raises `ValueError`.
6. Copies are separate intervals. Each deleted copy counts once.
7. An empty list returns 0. The reported limits start at one interval, so this is an extension.
8. The functions do not change their input.
9. When several smallest sets of deletions exist, any one of them is correct.
10. The text form accepts only ASCII digits with an optional leading minus sign. A wrong number of values raises `ValueError`. Extra spaces and blank lines are ignored.
11. The code does not enforce the upper limits on `n` and on the values.
12. In follow-up 3, an interval that starts before the previous one raises `ValueError`. In follow-up 4, a `capacity` below 1 raises `ValueError`.
