# g127: Emit and remove K streamed points that lie close together

**Metadata:** kind coding | topic two pointers and sliding window | roles SWE | level L4 | round onsite coding (45 minutes) | reported Jun 2026 (last asked 2026-06-23) | mentions 1 | difficulty medium

**Source note:** This is a reported Google interview (Jun 2026). The page labels the frequency as a single report, and it tags the statement as ambiguous. Part of the test is to ask for the exact distance rule.

## Problem

Points on a line arrive one at a time, without an end. Each point is a floating-point position. You are also given a distance `d`.

Keep every point that has arrived and has not been given out yet. These are the active points. As soon as three active points are close together, output those three points and remove them from the active points. Three points are close together when every two of them are at most `d` apart.

Write a class `ClosePointStream(distance, group_size=3, tolerance=0.0)` with these methods.

- `add(x)` takes the next point. It returns the group that became complete, as a list in increasing order, or `None`.
- `active()` returns the active points in increasing order.

The source gives the task in words. The names and the class are the bank's own.

## Examples

The source shows no worked example. All of these are mine.

| # | `d` | points in order of arrival | result of each `add` | active points at the end |
|---|---|---|---|---|
| 1 | 1.0 | 1.0, 5.0, 2.0, 1.5 | `None`, `None`, `None`, `[1.0, 1.5, 2.0]` | `[5.0]` |
| 2 | 1.0 | 1.0, 3.0, 2.0 | `None`, `None`, `None` | `[1.0, 2.0, 3.0]` |
| 3 | 2.0 | 0.0, 1.0, 3.0, 4.0, 2.0 | four times `None`, then `[0.0, 1.0, 2.0]` | `[3.0, 4.0]` |
| 4 | 0.0 | 5.0, 5.0, 5.1, 5.0 | three times `None`, then `[5.0, 5.0, 5.0]` | `[5.1]` |

In example 2, both other points are within 1.0 of the point 2.0, but 1.0 and 3.0 are 2.0 apart. In example 3, the last point completes more than one group, and the rule under Assumptions picks one.

## Constraints

- The source states no limits. For practice, assume up to $10^5$ points, and assume that many of them stay active.
- Testing all groups of three after each arrival is too slow.

## Variants

1. **K points (from the source):** A group now needs `K` points, with the same rule for every pair. Use the parameter `group_size`.
2. **Groups as an iterator (mine):** Write `emitted_groups(points, distance, group_size=3)`. It takes any iterable of points and gives the groups in order. It must not read further than it needs for the next group.

## Follow-ups

Follow-ups 1 and 2 come from the source. The others are mine.

1. How do you compare floating-point numbers here, and when would you allow a small tolerance?
2. What do you do when several groups qualify at the same time?
3. Millions of points stay active. Can the cost of one arrival stop depending on that number? Write `LargeClosePointStream` with the same methods and the same results.
4. Old points should expire, for example after ten minutes. What changes?
5. The points now lie in a plane. What becomes harder?

## Assumptions

- **Distance rule:** The source gives two wordings, which are "every pair is within `d`" and "all points fit in an interval of length `d`". On a line they mean the same thing, which is that the largest point minus the smallest is at most `d`. A difference of exactly `d` counts.
- **Several groups:** The bank picks the group whose sorted list comes first, so the group that starts at the smallest point wins. The source suggests the same choice.
- **One group per arrival:** One new point can complete at most one group, because the group is removed at once. So `add` never has to return two groups.
- **Equal points:** Each arrival counts as its own point, so equal positions can fill a group.
- **Float rule:** A group qualifies when the computed value `last - first` is at most `distance + tolerance`. The default tolerance is 0.
- **Numbers:** A point is a finite float, or an int that is converted to a float. A NaN, an infinity, a boolean or any other type raises `ValueError` and changes nothing.
- **Settings:** `distance` and `tolerance` must be finite and at least 0, and so must their sum. `group_size` must be an int of at least 1. Anything else raises `ValueError`. `emitted_groups` checks its settings when the first group is requested. With a group size of 1, every point comes straight back.
- **Limits:** The code does not enforce the practice limits.
