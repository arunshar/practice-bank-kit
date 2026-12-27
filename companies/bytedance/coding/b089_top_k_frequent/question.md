# b089: Top K frequent elements

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: not stated | level: not stated | round: not stated | reported month: not shown | mentions: 1 | difficulty: not stated

**Source:** a reported ByteDance interview (month not shown). Only the title of the question was available. The problem below is the standard form of that title, so the wording in the real interview may differ.

## Problem

You receive an array of integers `nums` and an integer `k`. Count how many times each distinct value occurs. Return the `k` distinct values with the highest counts.

You may return the values in any order. The standard form promises that the set of `k` values is unique. It also asks for a running time better than O(n log n), where `n` is the length of the array.

## Examples

The source shows no example. All five examples below were written for this bank.

| `nums` | `k` | Answer | Reason |
|---|---|---|---|
| `[4, 7, 4, 9, 7, 4]` | 2 | `[4, 7]` | 4 occurs three times, 7 occurs twice, and 9 occurs once. |
| `[8, -1, 5, -1, 5]` | 2 | `[-1, 5]` | Both values occur twice. The order `[5, -1]` is also correct. |
| `[3]` | 1 | `[3]` | The array has one value. |
| `[1, 2, 3]` | 3 | `[1, 2, 3]` | `k` equals the number of distinct values, so every value is returned. |
| `[6, 2, 6, 2, 1]` | 1 | `[6]` | 6 and 2 tie, so this input breaks the promise of a unique set. The bank returns 6 because it appears first. |

## Constraints

- The source gives no limit on the array length, on the values or on `k`.
- The standard form has `k` between 1 and the number of distinct values.
- The standard form asks for a running time better than O(n log n).

## Variants

The source shows no variant. These variants were added for practice:

1. **Bounded heap:** Solve the problem with a heap that never holds more than `k` items.
2. **Selection:** Solve the problem in expected O(n) time with quickselect, without a bucket array.
3. **Words with a tie rule:** The input holds words. Return them from the highest count to the lowest, and put tied words in dictionary order.
4. **Keep all ties:** Return every value whose count is at least the k-th highest count, even when that gives more than `k` values.
5. **Live updates and sliding window:** Values arrive and expire one at a time. Support an O(1) update and an O(k) query, and report the top `k` for every window of a fixed width.
6. **Limited memory:** There are too many distinct values to count. Find every value that occurs more than `n / parts` times with only `parts - 1` counters. Write `heavy_hitters(nums, parts)`. Also write the helper `misra_gries(stream, counters)`, which reads the stream once and returns a dictionary with at most `counters` estimated counts. An estimate is never above the true count, and it is too low by at most `n / (counters + 1)`. A missing value has the estimate 0.

## Follow-ups

The source shows no follow-up. These were added as likely next questions:

1. Why is sorting not good enough here, and what makes the faster answer possible?
2. When would you choose the heap, the buckets or quickselect?
3. What do you return when several values tie at the cutoff?
4. How would you solve this when the data is split across many machines?
5. How would you show the top `k` hashtags of the last hour on a live system?
6. What changes when the counters do not fit in memory?
7. What can go wrong with the hash table?

## Assumptions

1. **Meaning of the title:** The source shows only the title, so the standard form of the problem is used.
2. **Output order:** The base function returns the highest count first. Any order would be accepted under the standard form.
3. **Ties:** The source does not state a tie rule. In the base function, the value whose first occurrence is earlier in `nums` wins, both in the order and at the cutoff.
4. **Ties in the variants:** The heap version uses the same rule as the base function. Quickselect and the live tracker may return any correct set, in any order. The word version uses dictionary order.
5. **Dictionary order:** Words are compared by Unicode code point, so uppercase ASCII letters come before lowercase ones. A word comes before any longer word that starts with it.
6. **Valid `k`:** `k` must be an integer from 1 to the number of distinct values. Any other `k`, a boolean `k` and an empty array raise `ValueError`.
7. **Live tracker:** A stream starts empty, so a query with a large `k` returns all current values and does not raise an error. `k` must still be at least 1. Removing a value that is not present raises `ValueError`.
8. **Window width:** The width must be an integer from 1 to `len(nums)`. Only full windows are reported.
9. **Heavy hitters:** "More than `n / parts`" is strict, so a value with exactly `n / parts` occurrences is not returned. `parts` must be at least 2. An empty input returns an empty list.
10. **Input:** Values are integers, or strings in the word version. The input is never changed.
