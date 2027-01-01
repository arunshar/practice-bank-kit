# w072: Streaming points that pollute an axis until it is fully covered

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, infrastructure engineer (the source also names SRE) | **Level:** not stated | **Round:** phone screen, 45 minutes (one of the two linked reports describes an onsite) | **Reported:** Apr 2026 (last asked 1 Apr 2026) | **Mentions:** 2 (the source links two related reports and gives the frequency as low) | **Difficulty:** medium

**Source:** a reported Waymo interview (Apr 2026). The source gives the axis, the function signature, the rules and some notes. It shows no examples.

## Problem

An axis runs from 0 to 50 and holds real numbers. Points arrive one at a time. A point `p` pollutes the part of the axis from `p - 0.5` to `p + 0.5`. Pollution never goes away.

Write `ingest(point)`. It records one point and returns `True` when the whole axis is polluted after that point. Otherwise it returns `False`. Polluted parts may overlap, and the same point may arrive many times.

The source writes the signature as `bool ingest(double point)`. This bank puts the method in a class `PollutedAxis(length=50)`, so that the tests can use a short axis. The class also has three reading methods, which are mine.

- `is_covered()` returns whether the whole axis is polluted.
- `polluted_ranges()` returns the polluted pieces from left to right as `(start, end)` pairs. Pieces that touch appear as one pair.
- `polluted_length()` returns the total length of these pieces.

## Examples

All of these are mine. This table shows one object `PollutedAxis(3)` from the start.

| Call | Result | `polluted_ranges()` after the call | Reason |
|---|---|---|---|
| `ingest(0.5)` | `False` | `[(0, 1)]` | The first point pollutes one unit. |
| `ingest(2.25)` | `False` | `[(0, 1), (1.75, 2.75)]` | A gap stays between the pieces. |
| `ingest(0.5)` | `False` | `[(0, 1), (1.75, 2.75)]` | A repeat changes nothing. |
| `ingest(1.25)` | `False` | `[(0, 2.75)]` | The new part joins both pieces. |
| `ingest(7)` | `False` | `[(0, 2.75)]` | The point is too far from the axis. |
| `ingest(3.25)` | `True` | `[(0, 3)]` | The part from 2.75 to 3.75 touches the piece, and the axis ends at 3. |
| `ingest(1)` | `True` | `[(0, 3)]` | The axis stays polluted. |

On the axis from 0 to 50:

- The points 0.5, 1.5, ..., 49.5 return `True` at the 50th point and `False` before it.
- The points 0, 1, 2, ..., 50 return `True` at the 51st point.
- The points 0.1, 1.1, 2.1, ..., 50.1 return `True` at the 51st point.

## Constraints

The source gives the axis and the width of the pollution. It states no limit on the number of points. I chose the other limits.

- The axis is from 0 to 50 in the source. The class accepts any length above 0.
- A point is any finite real number, and it may lie outside the axis.
- The stream can hold millions of points.

## Variants

The source discusses variant 1 as an alternative. Variants 2 and 3 are my practice additions.

1. **Points on a fixed grid:** Every point is a multiple of `1 / steps_per_unit`. Write `GridPollutedAxis(steps_per_unit, length=50)` with `ingest(step)`, where the point is `step / steps_per_unit`. With `GridPollutedAxis(4, length=2)`, the steps 2, 7, 5 and 6 return `False`, `False`, `True` and `True`.
2. **Constant work per call:** The axis length is a whole number. Write `FastPollutedAxis(length=50)` with the same `ingest(point)` for real-valued points. The work in one call must not grow with the stream or with the axis, and the memory must not grow with the stream.
3. **Parts of any width:** Add `ingest_range(start, end)` to `PollutedAxis`. It pollutes the part from `start` to `end`. On an axis of length 10, the ranges `(0, 4)`, `(6, 12)`, `(4.5, 5)` and `(3, 6)` return `False`, `False`, `False` and `True`. The polluted length after the second range is 8.

## Follow-ups

The first three come from the notes in the source. The others are mine.

1. Why does an array of 51 flags fail here, and when is an array of flags acceptable?
2. How do you compare the ends of two parts when they are floating-point numbers?
3. What do you do with a point outside the axis, and what does a repeated point cost?
4. How much memory does your state need after a billion points?
5. Pollution now fades `T` seconds after it lands. How do you answer the same question?
6. Several threads call `ingest`, and the process may restart. What changes?

## Assumptions

- **Ends:** A part includes its two ends, and 0 and 50 belong to the axis. Two parts that only touch leave no gap.
- **Small gaps:** Floating-point rounding can leave a false gap of about `1e-16` between parts that should touch. A clean gap of at most `1e-9` counts as closed. A gap wider than `2e-9` stays open. The result for a gap between these sizes may differ from one class to another.
- **Outside points:** A part is clipped to the axis. A point such as 50.3 still pollutes from 49.8 to 50. A point such as 60 changes nothing. The source says that you may also reject such points, so ask.
- **After full coverage:** Every later call returns `True`.
- **Invalid input:** A point, a length or an end of a range must be a finite `int` or `float`. Any other value raises `ValueError`. So do a `bool`, an integer that is too large for a float, a length of 0 or less, and a range with `start` after `end`. In variants 1 and 2 the length must be an integer of at least 1. In variant 1 `steps_per_unit` must be an integer of at least 1, and a step must be an integer.
- **State after an error:** A call that raises leaves the object as it was.
