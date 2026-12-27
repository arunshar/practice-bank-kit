# a116: All pairwise intersection points of line segments

- **Kind:** coding, with an object-oriented design part
- **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor)
- **Difficulty:** medium
- **Roles:** SWE
- **Level:** untagged
- **Round:** a 30 minute coding question, with no round name given
- **Reported month:** untagged
- **Mentions:** 1 related discussion, with a Single report badge
- **Source:** a reported Amazon interview (month untagged)

**What the source holds:** Only a two-sentence listing summary was available. It gives the task, asks for point and segment classes, and asks for a discussion of precision. The interface, the examples, the touching rules and the follow-ups below are mine.

## Problem

You receive a list of line segments in the plane. Each segment is described by its two endpoints. Return every point at which two of the segments intersect.

The question is also a small design exercise. Define a class for a point and a class for a segment, and decide which class owns each operation. Be ready to explain how your code deals with numeric precision.

**What to write here:**

| Name | Result |
|---|---|
| `Point(x, y)` | an immutable point with exact coordinates |
| `Segment(start, end)` | an immutable segment that includes both endpoints |
| `Segment.intersection(other)` | `None`, a `Point`, or a `Segment` when the two overlap along a stretch |
| `intersection_points(segments)` | the distinct single-point intersections, sorted by x and then y |
| `intersection_details(segments)` | `(i, j, shared)` for each pair of positions $i < j$ that meets |
| `intersection_points_sparse(segments)` | the same list as `intersection_points`, for the first follow-up |

## Examples

The source shows no examples. All four examples below are mine. A segment is written as `(x1, y1)-(x2, y2)`.

**Example 1, three crossings:**

- Input: `(0,0)-(4,4)`, `(0,4)-(4,0)`, `(3,0)-(3,5)`
- Output: `(2,2)`, `(3,1)`, `(3,3)`

**Example 2, a crossing that is not a whole number:**

- Input: `(0,0)-(3,1)`, `(0,1)-(1,0)`
- Output: `(3/4, 1/4)`

**Example 3, an overlap and a touch:**

- Input: `(0,0)-(4,0)`, `(2,0)-(6,0)`, `(6,0)-(6,3)`
- Output: `(6,0)`
- The first two segments share the stretch `(2,0)-(4,0)`. It is not a single point, so only `intersection_details` reports it.

**Example 4, three segments through one point:**

- Input: `(-1,0)-(1,0)`, `(0,-1)-(0,1)`, `(-1,-1)-(1,1)`
- Output: `(0,0)`, listed once

## Constraints

The source gives no limits. These are my choices for practice.

- The list holds 0 to about 1,000 segments for the base problem. The first follow-up raises the size.
- A coordinate is a finite `int`, `float` or `Fraction`.
- A segment may be horizontal, vertical or of zero length, and its endpoints may come in either order.
- The input list must not change.

## Variants

The source shows no variants. I added two forms of the output.

1. **Which pairs meet:** Return the two positions together with what they share. This is `intersection_details`.
2. **Overlaps:** Report a shared stretch as a segment. `Segment.intersection` returns it.

## Follow-ups

The source gives no follow-ups, but it does ask for a discussion of precision. The other questions are ones I expect.

1. There are 100,000 segments and only a few of them meet. How do you avoid looking at every pair?
2. How do you handle precision? When are floats good enough, and what can go wrong?
3. Why does each class own the methods that it has? How would you add circles or rays later?
4. Segments arrive one at a time, and each new one must report its intersections at once. What changes?
5. How would you test this code?

## Assumptions

- **Closed segments:** Both endpoints belong to the segment. A touch at an endpoint counts, both corner to corner and in a T shape.
- **Repeated points:** A point appears once in the output, even when many pairs meet there.
- **Overlap:** A pair that shares a stretch of positive length adds no point, because it shares infinitely many. Two identical segments of positive length follow this rule.
- **End-to-end touch:** Two segments on one line that share exactly one endpoint do add that point.
- **Overlap plus another pair:** A point is reported when at least one pair meets only there, even if a different pair overlaps across it.
- **Zero length:** A segment with equal endpoints is a single point. It meets any segment that contains it, and two identical ones meet at that point.
- **Precision:** Coordinates are converted to exact fractions, so there is no tolerance. A float keeps its exact binary value, which means that `0.1` is not exactly one tenth.
- **Order:** Output is sorted by x and then by y, so that tests are repeatable.
- **Invalid input:** `ValueError` is raised for NaN, infinity, a bool, a non-number, an endpoint that is not a `Point`, or a list item that is not a `Segment`.
