# u103: Timeline of how many couriers are active

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** Mar 2026 (last asked 2026-03-23) | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Uber interview (Mar 2026). Part of the answer adapts follow-up 4 of [u002](../u002_meeting_room_scheduler/question.md) in this bank.

## Problem

You receive a list `couriers`. Entry `i` is a pair `[start, end]`, which is the time that courier `i` works. The courier is active from `start` up to, but not including, `end`. The pairs come in any order, and they may overlap.

Describe how many couriers are active over time. Return a list of segments `[segment_start, segment_end, active_count]` in time order, under these rules:

- Exactly `active_count` couriers work during the whole segment.
- The next segment starts only at a moment when this count becomes a different number.
- A stretch of time with no active courier does not appear in the result.
- Several couriers may start or stop at the same moment. Apply all changes of that moment together before you move to the next segment.

```python
def active_couriers_timeline(couriers) -> list[list[int]]: ...
```

The source shows no function name, so this name is mine.

## Examples

The first three rows come from the source. The other rows are mine.

| `couriers` | Result | Reason |
|---|---|---|
| `[[1,5],[3,7]]` | `[[1,3,1],[3,5,2],[5,7,1]]` | Both couriers work from 3 to 5. |
| `[[1,3],[3,5],[3,6]]` | `[[1,3,1],[3,5,2],[5,6,1]]` | At time 3 the first courier is gone, and two new ones are active. |
| `[[1,3],[3,5]]` | `[[1,5,1]]` | One courier replaces another at 3, so the count stays at 1. |
| `[[1,2],[5,6]]` | `[[1,2,1],[5,6,1]]` | Nobody works from 2 to 5, so that gap is left out. |
| `[[0,4],[0,4]]` | `[[0,4,2]]` | Both changes at time 0 are applied together. |
| `[[2,9],[4,6]]` | `[[2,4,1],[4,6,2],[6,9,1]]` | The second pair lies inside the first one. |

## Constraints

- `1 <= len(couriers) <= 10^5`
- Each entry holds exactly two integers.
- `0 <= start < end <= 10^9`

## Variants

The source lists no variants. All of these are mine.

1. **Vehicle capacity:** Each entry is `[start, end, capacity]`, where `capacity` is an integer of at least 1. Report the total active capacity in place of the count. Write `capacity_timeline(shifts)`. For `[[1,3,2],[3,5,1],[3,5,1]]` the result is `[[1,5,2]]`.
2. **Who is active:** Report the couriers themselves. Each item is `(segment_start, segment_end, ids)`, where `ids` is the sorted list of positions in the input. A new segment begins when the group changes, even if its size stays the same. Write `active_groups_timeline(couriers)`. For `[[1,3],[3,5]]` the result is `[(1, 3, [0]), (3, 5, [1])]`.
3. **Too many shifts for memory:** The shifts come from an iterator in order of `start`, and the whole list does not fit in memory. Produce the segments one at a time. Write `timeline_from_ordered_shifts(shifts)`, which returns an iterator.
4. **Many lookups:** Build `CourierTimeline(couriers)` once, and then answer `count_at(time)` many times.

## Follow-ups

The source lists no follow-ups. These are mine.

1. What changes if a courier still works at the moment `end`?
2. All times are minutes of one day. Can you avoid the `log n` factor?
3. The shifts are stored on many machines. How do you build one timeline?
4. One courier may have several overlapping shifts and must count once. What changes?
5. New shifts arrive while people read the timeline. What do you store?
6. How do you find the busiest time?

## Assumptions

- **Touching shifts:** A courier that stops at time `t` is not active at `t`. A courier that starts at `t` is active at `t`. The source states this.
- **Joined segments:** Two segments that touch never have the same count, because the source allows a new segment only when the count changes.
- **Empty input:** An empty list gives an empty result. The source's limits start at one courier.
- **Result type:** Each segment is a list of three integers.
- **Bad input:** An entry of the wrong size, a time that is not an integer, a negative start, or a start that is not before its end raises `ValueError`. A boolean is not accepted as an integer. The code does not enforce the upper limits.
- **Same pair twice:** Two equal pairs are two couriers.
- **Order in variant 3:** A shift that starts before an earlier one raises `ValueError`. The iterator raises each error when it reaches the bad shift, so correct segments may come out first.
- **Lookups:** `count_at` returns 0 when nobody is active. `time` may be any integer, and anything else raises `ValueError`.
- **Input safety:** No function changes its input.
