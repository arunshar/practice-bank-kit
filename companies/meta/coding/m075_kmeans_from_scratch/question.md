# m075: Implement k-means clustering without provided tests

**Metadata:** kind coding | topic ML coding from scratch | difficulty medium (my estimate, because the question is untagged and the report only calls the whole loop moderate) | roles Research Scientist | level L6 (not shown in the reports that were checked) | round onsite coding | reported Sep 2026 | mentions 1

**Source:** a reported Meta interview (Sep 2026). Only a short summary was available. It says that the candidate implemented k-means, that no test cases were given, and that the same round also asked for a multi-head attention forward pass (see m026). A trend table also lists the task once, with an MSL tag and the note that no test cases are given. It gives no signature, no input format, no examples and no limits. Every other detail below is my choice.

## Problem

You receive `n` points with `d` numeric coordinates each, and an integer `k`. Split the points into `k` groups. Each group has a center, and the cost of a clustering is the sum of squared Euclidean distances from each point to its center. Write k-means from scratch, without a clustering library.

Start from `k` centers. In each iteration, label every point with its nearest center, and then recompute every center from its points. Stop when the centers settle or when an iteration cap is reached. The interviewer gives you no tests, so you must also write your own and explain why they are enough.

Write these functions:

- `assign_points(points, centers)` returns the index of the nearest center for each point.
- `update_centers(points, labels, centers)` returns the new centers. A center with points becomes their mean.
- `clustering_cost(points, centers, labels)` returns the cost.
- `kmeans_from_centers(points, centers, max_iterations=100, tolerance=0.0)` runs the loop from given centers.
- `choose_centers(points, k, seed=0, method="uniform")` picks the starting centers. The `"uniform"` method gives every ordered choice of `k` different positions the same chance.
- `kmeans(points, k, seed=0, method="uniform", restarts=1, max_iterations=100, tolerance=0.0)` puts the pieces together.

The last function and `kmeans_from_centers` return a `KMeansResult` with the fields `centers`, `labels`, `cost`, `iterations` and `converged`.

**Rule for a center with no points:** Handle such centers in increasing index order. Each one takes over the point that is farthest from its current labeled center, and that point leaves its old group before any mean is computed. Skip a point that is the only member of its group, and skip a point at distance zero. If no point qualifies, the center stays where it is.

## Examples

The source shows no examples. All of these are mine.

| Call | Result | Reason |
|---|---|---|
| `assign_points([(0,), (4,), (5,), (9,)], [(1,), (9,)])` | `[0, 0, 0, 1]` | Point 5 is at distance 4 from both centers, so the lower index wins. |
| `update_centers([(0, 0), (2, 4), (9, 9)], [0, 0, 1], [(1, 1), (8, 8)])` | `[(1.0, 2.0), (9.0, 9.0)]` | Each center becomes the mean of its points. |
| `update_centers([(0,), (1,), (10,)], [0, 0, 0], [(0,), (50,)])` | `[(0.5,), (10.0,)]` | Center 1 has no points, so it takes point 10. |
| `clustering_cost([(0, 0), (3, 4), (9, 9)], [(0, 0), (9, 8)], [0, 0, 1])` | `26.0` | The terms are 0, 25 and 1. |

Two full runs show how much the start matters:

| Points | Starting centers | Final centers | Labels | Cost |
|---|---|---|---|---|
| `(0,0) (0,2) (2,0) (2,2) (10,10) (10,12) (12,10) (12,12)` | `(0,0) (12,12)` | `(1,1) (11,11)` | `0 0 0 0 1 1 1 1` | 16 |
| `(0,0) (0,2) (6,0) (6,2)` | `(0,1) (6,1)` | the same | `0 0 1 1` | 4 |
| `(0,0) (0,2) (6,0) (6,2)` | `(3,0) (3,2)` | the same | `0 1 0 1` | 36 |

The first run uses 2 iterations. The second iteration moves no center, and that stops the loop.

## Constraints

- The source gives no limits. My working size is up to $10^4$ points, 10 dimensions and 20 centers in plain Python.
- $1 \le k \le n$ and $d \ge 1$, and all points share one dimension.
- Coordinates are finite real numbers with absolute value at most $10^{150}$, so squared distances stay finite.
- Invalid input raises `ValueError`. That includes a label below 0 or at least `k`.

## Variants

The source reports none. I added these two for practice, and both are part of `kmeans`.

1. **Spread start:** With `method="spread"`, the first center is a uniform random point. Each later center is a point drawn with probability proportional to its squared distance from the closest center chosen so far. If every point already coincides with a chosen center, draw uniformly from the unused positions.
2. **Several runs:** With `restarts=r`, make `r` independent runs and keep the one with the lowest cost.

## Follow-ups

The source reports none. These are my guesses at what an interviewer would ask.

1. How do you know that the loop stops, and does it find the best clustering?
2. You have no tests. Which tests do you write first, and why?
3. How do you choose `k`?
4. How would you write this with array operations, and what limits its memory?
5. The data has a billion points on many machines. What changes?
6. Can you use a different distance, such as Manhattan or cosine?
7. When is k-means the wrong model?

## Assumptions

- **Distance tie:** A point at equal distance from several centers takes the lowest center index.
- **Farthest-point tie:** When two points are equally far, the lower point index is taken first.
- **Stopping rule:** The loop stops when no center moved farther than `tolerance` in Euclidean distance. A move equal to `tolerance` counts as settled. The default of 0 needs an iteration in which nothing moves.
- **Iteration count:** `iterations` counts recomputations of the centers, and it includes the last one that moved nothing.
- **Cap reached:** The function returns the current state with `converged=False`. It does not raise an error.
- **Consistency:** The returned labels and cost are computed from the returned centers, even after an early stop.
- **Duplicate points:** They are allowed and count separately. With fewer distinct points than `k`, some returned centers can have no points.
- **Randomness:** The same arguments give the same result. One generator seeded with `seed` serves all runs in order, so the first run starts from `choose_centers(points, k, seed, method)`.
- **Equal cost:** The earliest run wins.
- **Cluster numbers:** The numbering has no meaning, so two results can match after renumbering.
- **Types:** Booleans are not accepted as numbers, labels or counts. Results use floats.
- **Libraries:** I use the standard library only. Ask whether NumPy is expected.
