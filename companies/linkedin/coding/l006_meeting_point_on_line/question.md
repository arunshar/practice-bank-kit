# l006: Meeting point on a line with the smallest total distance

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** MLE, SWE, RS. **Level:** untagged. **Round:** untagged, listed as 55 minutes. **Reported month:** untagged, and not seen in the Q4 window. **Mentions:** 4 related discussions.

**Source:** a reported LinkedIn interview (month untagged). Only a two-line summary was available, and its end was cut off. The details below follow the standard form of the problem, and the Assumptions section lists every choice that was added.

## Problem

Several people stand on a number line, and you know the position of each one. Everyone walks to one shared meeting point $p$. Person $i$ walks $|x_i - p|$, so the group walks $\sum_i |x_i - p|$ in total.

Find a point that makes this total as small as possible, and return the point with its total. Then prove that no other point does better. The source says that the interviewer cares more about the proof than about the code.

Write these functions:

- `total_distance(positions, point)` returns the sum of $|x_i - p|$ for a given point.
- `best_meeting_point(positions)` returns the pair `(point, total)`.
- `optimal_interval(positions)` returns the pair `(lowest, highest)`, the smallest and the largest real points that reach the minimum total.

## Examples

The source shows no examples. All of these were written for this bank.

| positions | best_meeting_point | optimal_interval |
|---|---|---|
| `[1, 2, 9]` | `(2, 8)` | `(2, 2)` |
| `[10, 1, 4, 7]` | `(4, 12)` | `(4, 7)` |
| `[5]` | `(5, 0)` | `(5, 5)` |
| `[3, 3, 3, 100]` | `(3, 97)` | `(3, 3)` |
| `[-5, 0, -1]` | `(-1, 5)` | `(-1, -1)` |

In the second example, every real point from 4 to 7 gives the total 12, and the function returns the smallest of them.

## Constraints

The source states no limits. This bank uses the following ones.

- The list is nonempty and unsorted, and positions may repeat or be negative.
- Positions are Python integers of any size, and answers must be exact.
- The base problem should handle 200,000 positions in about a second.
- The k-point variants should handle a few hundred positions.

## Variants

1. **One point, squared distance (added in this bank as a step toward variant 2):** Minimize $\sum_i (x_i - p)^2$ over all real $p$. Write `best_squared_point(positions)`, which returns `(point, total)` as exact fractions.
2. **k points, squared distance (from the source):** Choose k points on the line. Each person goes to the nearest chosen point and pays the squared distance. Minimize the total. Write `place_k_points_squared(positions, k)`, which returns `(total, points)`. The source gives this in one phrase of the summary, and a separate problem title about mailboxes with squared distance describes the same task.
3. **k points, absolute distance (added in this bank):** The task is the same, but each person pays the plain distance. Write `place_k_points_absolute(positions, k)`.

Examples written for this bank:

- `best_squared_point([1, 2, 9])` gives `(4, 38)`, and `best_squared_point([0, 1])` gives `(1/2, 1/2)`.
- `place_k_points_squared([1, 2, 9, 11], 2)` gives `(5/2, [3/2, 10])`.
- `place_k_points_absolute([1, 4, 8, 10, 20], 3)` gives total 5, and `[4, 8, 20]` is one valid list of points.

## Follow-ups

1. **Proof (from the source):** Prove that your point is optimal, and describe every optimal point.
2. **Squared distance with k chosen positions (from the source):** Solve variant 2, and explain why it is harder than the base problem.
3. **Stream (from the source, where the text is cut off):** Positions arrive one by one. After any arrival, report the best meeting point and its total. Write the class `MeetingPointTracker` with the methods `add(position)` and `best()`.
4. **Faster (added):** Can you lower the running time of your first solution?
5. **Weights (added):** What changes when position $x_i$ holds $w_i$ people?
6. **Two dimensions (added):** What changes on a grid with Manhattan distance, and what changes with straight-line distance in the plane?
7. **Very large data (added):** What would you do when the positions sit on many machines, or when a stream is too long to store?

## Assumptions

- **Which points are allowed:** The source does not say whether the answer must be one of the given positions. Any real point is allowed here.
- **Ties:** When several points reach the minimum, `best_meeting_point` and `best()` return the smallest one.
- **"Every other point":** The distance from a given position to itself is 0, so including it changes nothing.
- **"L2 distance":** On a line, straight-line distance equals absolute distance. The phrase is therefore read as squared distance, which also matches the mailbox title.
- **Number of chosen points:** "k points" means at most k different points. The returned list is ascending and has no repeats. It may be shorter than k, for example when k is larger than the number of different positions. Extra points never raise the total, so the minimum is the same as for exactly k points.
- **Ties in the k-point variants:** Any optimal list of points is accepted. A person halfway between two chosen points pays the same for either one.
- **Zero length:** Repeated positions count once per person. If all positions are equal, the total is 0 and the interval is a single point.
- **Invalid input:** An empty list, a value that is not an integer (a Boolean counts as invalid), a k below 1, or a call to `best()` before any arrival raises `ValueError`. `total_distance` also accepts a `Fraction` as the point.
- **Side effects:** The functions do not change the input list.
- **Stream:** Positions are only added and never removed.
