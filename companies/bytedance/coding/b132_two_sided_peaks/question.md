# b132: Indices whose neighbors fall away on both sides

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** MLE, Research Scientist. **Level:** intern. **Round:** online assessment, question 8 of 10 (the whole set has 70 minutes). **Reported month:** Jan 2026. **Mentions:** 1. **Difficulty:** tagged hard for the whole set. **Frequency:** a single report.

**Source:** a reported ByteDance interview (Jan 2026). Only a short summary of the question was available. It calls the task a local maximum on a one-dimensional stream. It had no examples, no limits, no signature and no follow-up.

## Problem

You receive a list of numbers `raw_data` (the report calls it `rawData`) and a window size `local_area` (`localArea`). Look at an index `i`. On its left, take up to `local_area` neighbors. On its right, take up to `local_area` neighbors. The index qualifies when the values on each side strictly decrease as you move away from `i`.

A side may hold fewer than `local_area` neighbors because the list ends. You then use the neighbors that exist.

Return every qualifying index in increasing order. Write `find_two_sided_peaks(raw_data, local_area)`.

## Examples

The source gives no examples. I wrote all of these.

| `raw_data` | `local_area` | Output | Reason |
|---|---|---|---|
| `[1, 3, 5, 4, 2, 6, 1]` | 2 | `[2]` | Around 5 the values fall through 3, 1 on the left and 4, 2 on the right. Index 5 fails because its left side goes from 2 up to 4 as you move away. |
| `[1, 3, 5, 4, 2, 6, 1]` | 1 | `[2, 5]` | Only the nearest neighbor on each side matters. |
| `[9, 8, 7]` | 2 | `[0]` | Index 0 has no left neighbor. |
| `[1, 2, 3]` | 5 | `[2]` | Index 2 has two neighbors on the left and none on the right. |
| `[4, 4, 4]` | 1 | `[]` | An equal value is not a decrease. |
| `[4, 4, 4]` | 0 | `[0, 1, 2]` | No neighbor is examined. |
| `[]` | 3 | `[]` | There is no index. |

## Constraints

The source gives no limits. These are my choices:

- `0 <= len(raw_data) <= 100000`.
- The values are integers. They may be negative and may repeat.
- `local_area >= 0`, and it may be larger than the list. A negative value raises `ValueError`.

## Variants

The source shows no variant. I added all of these:

1. **The center is not compared:** Read the sentence another way. The neighbors on a side must strictly decrease among themselves, and the nearest neighbor is not compared with `raw_data[i]`. Write `find_without_center(raw_data, local_area)`.
2. **Flat steps allowed:** A value may stay equal or decrease as you move away from `i`. Write `find_allowing_ties(raw_data, local_area)`.
3. **Every window size at once:** For each index, return the largest window size at which it qualifies in the base problem. Return `None` for an index that qualifies at every size. Write `largest_window_per_index(raw_data)`.

## Follow-ups

The source shows no follow-up. I added all of these:

1. Can the running time stay the same when `local_area` grows?
2. The values arrive one at a time. Report each qualifying index as early as you can. Write a class `StreamingPeaks(local_area)`. Its method `push(value)` returns a list of the indices that are now known to qualify. Its method `close()` ends the stream and returns the rest.
3. How much memory does your streaming answer need?
4. One value changes, and you must keep the answer current. What do you recompute?
5. How would you split the work over several machines?

## Assumptions

1. **Chain starts at the center:** The nearest neighbor must be strictly smaller than `raw_data[i]`, and each farther neighbor must be strictly smaller than the one before it. The report's wording does not settle this. Variant 1 covers the other reading.
2. **Ties:** An equal value fails the test, except in variant 2.
3. **Empty side:** A side with no neighbors passes.
4. **Window edge:** The neighbor at distance exactly `local_area` is examined. The neighbor at distance `local_area + 1` is not.
5. **Output:** The result lists 0-based indices in increasing order.
6. **Input:** No function changes its input.
7. **Stream rule:** An index is reported by the first call after which no later value can change its result. `close()` settles every index that is still open. Calling `push` after `close`, or calling `close` twice, raises `ValueError`.
