# v002: Camera motion intervals

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Verkada interview (Sep 2026).

## Problem

A camera reports how much motion it sees. You receive its readings as a list of `(timestamp, intensity)` pairs, sorted by timestamp. You also receive a threshold between 0 and 1.

**Part 1:** Return one `[start, end]` pair for every run of consecutive readings whose intensity is at or above the threshold. `start` is the timestamp of the first reading in the run, and `end` is the timestamp of the last one. Both ends belong to the interval. A run ends at its last qualifying reading, so the reading that fails is not part of it.

**Part 2:** You now receive one list of readings for each of several cameras. Return the intervals during which every camera meets the threshold at the same time.

The tests use these names:

- `motion_intervals(readings, threshold, strict=False)` is Part 1.
- `overlap_of_intervals(first, second)` returns the time shared by two sorted lists of closed intervals.
- `common_motion_intervals(streams, threshold, strict=False)` is Part 2, where `streams` holds one list of readings per camera.
- `common_motion_intervals_many_cameras(streams, threshold, strict=False)` returns the same answer and belongs to follow-up 1.
- `MotionTracker(threshold, strict=False)` belongs to follow-up 2. It has `add(timestamp, intensity)` and `finish()`. Each returns a `[start, end]` pair when a run is complete, and `None` otherwise.

Every interval is returned as a two-item list, and every list of intervals is in increasing order of time.

## Examples

**Example 1 (from the source):**

```text
readings  = [[1,0.4],[5,0.2],[11,0.9],[15,0.9],[17,0.8],[25,0.5],[27,0.8],[36,0.9]]
threshold = 0.8
output    = [[11,17],[27,36]]
```

**Example 2 (mine, one qualifying reading):**

```text
readings  = [[1,0.1],[4,0.9],[6,0.2]]
threshold = 0.8
output    = [[4,4]]
```

**Example 3 (mine, three cameras):**

```text
camera A  = [[1,0.9],[10,0.9]]
camera B  = [[4,0.9],[12,0.9]]
camera C  = [[10,0.9],[11,0.9]]
threshold = 0.5
output    = [[10,10]]
```

## Constraints

- Each camera's readings are sorted by timestamp.
- The threshold is between 0 and 1.
- The source gives no size limits.

## Variants

1. **Equal counts (main form, from the source):** A reading equal to the threshold qualifies.
2. **Strictly above (less common form, from the source):** Only a reading above the threshold qualifies. This is `strict=True`. On Example 1 with threshold 0.8 the answer becomes `[[11,15],[36,36]]`. I worked out that answer myself. Ask which rule applies before you write code.

## Follow-ups

1. **Many cameras (from the source):** Where are the bottlenecks when the number of cameras becomes large?
2. **Live readings (mine):** Readings arrive one at a time. When can you report an interval?
3. **Missing readings (mine):** A camera can go silent for a long time. How would you avoid treating that silence as motion?
4. **Some cameras (mine):** How would you report the time when at least `m` of the `k` cameras qualify?

## Assumptions

1. **Comparison:** A reading equal to the threshold qualifies unless `strict=True`. The comparison is exact, with no tolerance.
2. **Time between readings:** A run is continuous from its start to its end. The source does not state a sampling rule, so this is a practice assumption.
3. **Gaps in time:** A long gap between two readings does not end a run. Only a failing reading ends it.
4. **One qualifying reading:** It gives the zero-length interval `[t, t]`. This follows from inclusive ends, but the source shows no example of it.
5. **Touching cameras:** The ends are inclusive, so two cameras whose intervals share only the time `t` give `[t, t]`.
6. **Different timestamps:** Cameras need not report at the same times. A camera counts as qualifying anywhere inside one of its own intervals.
7. **Shape of several cameras:** The input is a list of reading lists. This is a practice assumption.
8. **Zero cameras:** The answer is an empty list. The source does not say, so this is my choice.
9. **One camera:** Part 2 gives the same answer as Part 1. A camera with no qualifying reading makes the whole answer empty.
10. **Order:** Timestamps strictly increase within one camera. A repeated or earlier timestamp raises `ValueError`.
11. **Bad values:** Timestamps, intensities and the threshold must be finite numbers, and booleans are rejected. The threshold must lie in [0, 1]. The source gives no range for intensity, so the code does not limit it. Every camera is checked, even when the answer is already empty.
12. **Interval lists:** `overlap_of_intervals` expects each list to have `start <= end` and each start later than the previous end. It raises `ValueError` otherwise.
