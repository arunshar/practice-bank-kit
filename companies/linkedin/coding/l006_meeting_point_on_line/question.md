# l006: Meeting point on a line with the smallest total distance

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** MLE, SWE, RS. **Level:** Staff in one report, otherwise untagged. **Round:** phone screen and onsite coding, listed as 55 minutes. **Reported month:** Feb 2026 (last asked 17 Feb 2026). **Mentions:** 4 related discussions from Nov 2025 and Feb 2026, rated medium in frequency. **Difficulty:** medium.

**Source:** a reported LinkedIn interview (Feb 2026). The source gives the task, one example, the graded signals and three follow-ups. The Assumptions section lists every choice that was added here.

## Problem

Several people stand on a number line, and you know the position of each one. Everyone walks to one shared meeting point $p$. Person $i$ walks $|x_i - p|$, so the group walks $\sum_i |x_i - p|$ in total.

Find a point that makes this total as small as possible, and return the point with its total. Then prove that no other point does better. The source asks for the coordinate only. Its example also works out the total, so this entry returns both.

**What is graded:** The source names three signals. The first is how quickly you name the right point. The second is a clear proof, which matters more than the code. The third is a clean implementation that is faster than sorting, because interviewers often ask for linear time.

Write these functions:

- `total_distance(positions, point)` returns the sum of $|x_i - p|$ for a given point.
- `best_meeting_point(positions)` returns the pair `(point, total)`.
- `optimal_interval(positions)` returns the pair `(lowest, highest)`, the smallest and the largest real points that reach the minimum total.

## Examples

The first row comes from the source, which says that the points 2 and 3 both give the minimum and that the total is 1000. The other rows were written for this bank.

| positions | best_meeting_point | optimal_interval |
|---|---|---|
| `[1, 2, 3, 1000]` | `(2, 1000)` | `(2, 3)` |
| `[1, 2, 9]` | `(2, 8)` | `(2, 2)` |
| `[10, 1, 4, 7]` | `(4, 12)` | `(4, 7)` |
| `[5]` | `(5, 0)` | `(5, 5)` |
| `[3, 3, 3, 100]` | `(3, 97)` | `(3, 3)` |
| `[-5, 0, -1]` | `(-1, 5)` | `(-1, -1)` |

For `[10, 1, 4, 7]`, every real point from 4 to 7 gives the total 12, and the function returns the smallest of them.

## Constraints

The source states no limits. This bank uses the following ones.

- The list is nonempty and unsorted, and positions may repeat or be negative.
- Positions are Python integers of any size, and answers must be exact.
- The base problem should handle 200,000 positions in about a second.
- The router problem and the k-point variants should handle a few hundred positions.

## Variants

1. **K routers, squared distance (from the source):** There are $N$ houses at integer positions on a line. Place $K$ routers, and every router must stand on an integer position. Each house uses the nearest router and pays the squared distance to it. Minimize the total. Write `place_k_routers_squared(houses, k)`, which returns `(total, routers)`. Interviewers mainly grade whether you see how the problem changes, and a partial solution earns credit.
2. **One point, squared distance (practice variant from this bank):** Minimize $\sum_i (x_i - p)^2$ over all real $p$. Write `best_squared_point(positions)`, which returns `(point, total)` as exact fractions.
3. **k points anywhere, squared distance (practice variant from this bank):** This is variant 1 without the integer rule, so the chosen points may be any real numbers. Write `place_k_points_squared(positions, k)`, which returns `(total, points)`.
4. **k points, absolute distance (practice variant from this bank):** Each person goes to the nearest chosen point and pays the plain distance. Write `place_k_points_absolute(positions, k)`.

Examples written for this bank:

- `place_k_routers_squared([1, 2, 9, 12], 2)` gives `(6, [1, 10])`. Without the integer rule the same houses cost 5, with points at 3/2 and 21/2.
- `best_squared_point([1, 2, 9])` gives `(4, 38)`, and `best_squared_point([0, 1])` gives `(1/2, 1/2)`.
- `place_k_points_squared([1, 2, 9, 11], 2)` gives `(5/2, [3/2, 10])`.
- `place_k_points_absolute([1, 4, 8, 10, 20], 3)` gives total 5, and `[4, 8, 20]` is one valid list of points.

## Follow-ups

1. **Proof (from the source):** Prove that your point is optimal, and describe every optimal point. Practice until the spoken proof takes less than 60 seconds.
2. **The average (from the source):** Why is the average of the positions the wrong answer here?
3. **Linear time (from the source):** Can you avoid a full sort? Aim to write this part in less than 8 minutes, and handle repeated values well.
4. **Squared distance with K routers (from the source):** Solve variant 1, and explain why it is harder than the base problem.
5. **Two dimensions (from the source):** What changes in the plane when people walk along the grid, so that the distance is $|dx| + |dy|$? What changes when they walk in a straight line? Write `best_grid_point(points)` and `best_straight_line_point(points)`, which both return `((x, y), total)`.
6. **Stream (from the source):** Positions arrive one by one. After any arrival, report the best meeting point and its total. Write the class `MeetingPointTracker` with the methods `add(position)` and `best()`.
7. **Weights (added):** What changes when position $x_i$ holds $w_i$ people?
8. **Very large data (added):** What would you do when the positions sit on many machines, or when a stream is too long to store?

Examples for follow-up 5, written for this bank: `best_grid_point([(0, 0), (2, 5), (7, 1)])` gives `((2, 1), 12)`. For the square with corners `(0, 0)`, `(2, 0)`, `(2, 2)` and `(0, 2)`, `best_straight_line_point` gives a point within rounding error of `(1, 1)`, with a total of $4\sqrt{2}$.

## Assumptions

- **Which points are allowed:** The source does not say whether the answer must be one of the given positions. Any real point is allowed in the base problem. The routers in variant 1 must stand on integers, because the source says so.
- **Ties:** When several points reach the minimum, `best_meeting_point` and `best()` return the smallest one.
- **"Every other point":** The distance from a given position to itself is 0, so including it changes nothing.
- **Number of chosen points:** "K routers" and "k points" mean at most k different points. The returned list is ascending and has no repeats. It may be shorter than k, for example when k is larger than the number of different positions. Extra points never raise the total, so the minimum is the same as for exactly k points.
- **Ties in the router and k-point variants:** Any optimal list of points is accepted. A person halfway between two chosen points pays the same for either one. When two integers are equally good for one group of houses, this entry uses the smaller one.
- **The plane:** Each point is a pair of integers, and two people may share a place. When several points tie, `best_grid_point` returns the one with the smallest x and then the smallest y. `best_straight_line_point` works with floats and returns a point whose total is close to the minimum. Its optional argument `rounds` limits the number of repeated steps and must be an integer of at least 1.
- **Zero length:** Repeated positions count once per person. If all positions are equal, the total is 0 and the interval is a single point.
- **Invalid input:** An empty list, a value that is not an integer (a Boolean counts as invalid), a point in the plane that is not a pair, a k below 1, or a call to `best()` before any arrival raises `ValueError`. `total_distance` also accepts a `Fraction` as the point.
- **Side effects:** The functions do not change the input list.
- **Stream:** Positions are only added and never removed.
