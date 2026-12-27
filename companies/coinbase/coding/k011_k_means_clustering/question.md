# k011: K-means clustering from scratch

**Metadata:** kind coding, topic ML coding from scratch, roles MLE, level untagged, round ML coding, reported May 2026, difficulty untagged, mentions 2.

**Source:** a reported Coinbase interview (May 2026). Only one line of a trend guide was available. It gives the title, a count of 2, and the note that a distance function is provided and the candidate writes the rest. The guide also lists k-means from scratch as practice for the MLE track. It gives no signature, limits or example. The problem below is the standard form of k-means, and every other detail in it was chosen for this bank.

## Problem

You receive `n` points in `d` dimensions, a number `k`, and a ready-made function `distance`. Split the points into `k` clusters with the standard k-means procedure. The interviewer has written the distance function, and you write everything else. Do not use a library that already has k-means.

The provided function has this form:

```python
def distance(a, b):
    """Return the Euclidean distance between two points. The result is not squared."""
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
```

Your code receives it as an argument and calls it as `distance(point, center)`. Do not write a second distance formula of your own.

1. Start with `k` centers.
2. Label each point with the index of its nearest center, as measured by `distance`. On an exact tie, use the lower center index.
3. Move each center to the mean of its points. A center with no points stays where it is.
4. Label all points again. Stop if no label changed, or if you have done `max_steps` rounds. Otherwise go back to rule 3.

One round, or step, is one pass through rules 3 and 4. The first labeling in rule 2 does not count as a step.

Write these functions:

- `kmeans(points, k, distance, initial_centers=None, max_steps=100, seed=0)` runs the whole procedure. When `initial_centers` is missing, choose `k` different positions of the input at random with the seed.
- `assign_points(points, centers, distance)` returns the list of labels.
- `update_centers(points, labels, centers)` returns the list of new centers, and each center is a tuple.
- `clustering_cost(points, labels, centers, distance)` returns the sum of `distance(point, its own center)` squared.

`kmeans` returns a `KMeansResult` with the fields `centers`, `labels`, `cost`, `steps` and `converged`, in that order. The labels always belong to the returned centers. `converged` is true only when the last round changed no label.

Coordinates can be integers, floats or `Fraction` values. Do not convert them to float yourself, so that the means of fractions stay exact. Do not change the inputs. Raise `ValueError` for invalid input.

## Examples

The source shows no example. All of these were written for this bank.

| Example | Points | Initial centers | Final centers | Labels | Cost | Steps |
|---|---|---|---|---|---|---|
| 1 | `(0,0) (0,2) (10,0) (10,2)` | `(0,0) (10,0)` | `(0,1) (10,1)` | `0 0 1 1` | 4 | 1 |
| 2 | `(0,0) (0,2) (10,0) (10,2)` | `(0,0) (0,2)` | `(5,0) (5,2)` | `0 1 0 1` | 100 | 1 |
| 3 | `1 2 4 7 11` | `1 2` | `7/3 9` | `0 0 0 1 1` | 38/3 | 3 |
| 4 | `0 2 4` | `0 4` | `1 4` | `0 0 1` | 2 | 1 |
| 5 | `0 1 10` | `0 100` | `11/3 100` | `0 0 0` | 182/3 | 1 |

- Examples 1 and 2 use the same points. Only the start differs, and example 2 stops at a much worse answer.
- Example 3 goes through the centers `1 6`, then `1.5 22/3`, then `7/3 9`.
- Example 4 has a tie. The point 2 is equally far from both centers, so it gets label 0.
- Example 5 has an empty cluster. Center 1 has no points, so it stays at 100.

All five examples use the Euclidean function above.

## Constraints

The source gives no limits. These were chosen for this bank.

- $1 \le k \le n$
- $d \ge 1$, and every point and center has the same $d$
- Every coordinate is finite, with absolute value at most $10^6$
- $n \cdot k \cdot d \cdot$ `max_steps` is at most about $10^7$ for pure Python
- Only the Python standard library is available

## Variants

The source reports no variant. These five were added for practice.

1. **Empty cluster moves to the farthest point:** Add the option `empty="farthest"` to `kmeans`. The default is `empty="keep"`. After each update, rank the points by the distance to their own new center, with the largest first and the lower point index first on a tie. Give the first empty cluster the first point in this ranking, the second empty cluster the second point, and so on. An empty center stays where it is when its point has distance 0. Write the move as `reseed_empty(points, labels, centers, distance)`, which returns the new centers. A distance that is above 0 only because the mean was rounded still counts, so repeated float points can switch centers until `max_steps`. With this rule, example 5 ends with centers `0.5 10`, labels `0 0 1`, cost 0.5 and 2 steps.
2. **Better starting centers:** Write `kmeans_plus_plus(points, k, distance, seed=0)`, which returns `k` starting centers. Choose the first point uniformly at random. Choose each later point with probability proportional to its squared distance to the nearest center chosen so far. If every such distance is 0, choose any position that is not used yet.
3. **Restarts:** Write `kmeans_restarts(points, k, distance, restarts=10, max_steps=100, seed=0)`. It runs k-means from several k-means++ starts and returns the result with the lowest cost. The earliest run wins a tie.
4. **Mini-batch updates:** Write `mini_batch_step(batch, centers, counts, distance)`, which returns the new centers and the new counts. Label the whole batch with the old centers first. Then take the points in order, add 1 to the count of the point's center, and move that center toward the point by the fraction 1 / count. Also write `mini_batch_kmeans(points, k, distance, batch_size, steps, initial_centers=None, seed=0)`, which returns the centers and the labels of all points. Its counts start at 0. A missing start comes from k-means++. Each step samples `min(batch_size, n)` different positions.
5. **The provided distance is not Euclidean:** Write `kmedoids(points, k, distance, initial_medoids=None, max_steps=100, seed=0)`. Every center must now be one of the input points, and it is given by its position in the input. Label each point with its nearest medoid, and use the lower cluster index on a tie. Then give each cluster the member with the smallest sum of distances to all members. The current medoid stays on a tie, and otherwise the lowest position wins. Repeat until no medoid changes or `max_steps` rounds have run. Return a `KMedoidsResult` with the fields `medoids`, `labels` and `cost`. This cost is the sum of plain distances. For the points `0 1 2 10 12 50`, the Manhattan distance and the start `[0, 1]`, the answer is medoids `[1, 4]`, labels `0 0 0 1 1 1` and cost 42.

## Follow-ups

The source reports no follow-up. These were added for practice.

1. Why does the procedure stop? Can it loop forever?
2. Does it find the best clustering? What do you do about that?
3. How do you choose `k`?
4. On which data does k-means give poor clusters, and what would you use there?
5. How do you make it fast when NumPy is allowed?
6. The data has a billion points on many machines. What changes?
7. The provided function is changed to Manhattan or cosine distance. Is your code still correct?
8. How would you test this code when the start is random?
9. How many times do you call the provided function, and what if each call is slow?

## Assumptions

1. **Open details:** The report says only that a distance function is provided. It does not state its signature, the initialization, the stopping rule or the rule for an empty cluster. This entry uses the usual form of each one, as written above.
2. **Libraries:** The report does not say whether NumPy was available. I use only the standard library, and the solution also has a NumPy sketch.
3. **Provided function:** It takes two points and returns the plain Euclidean distance. The point is the first argument and the center is the second one. The function arrives as a parameter, so a test can pass a different one. The code squares its result where a squared distance is needed.
4. **Bad distance:** `ValueError` is raised when `distance` is not callable. It is also raised when a result is not an int, float or `Fraction`, is negative, is NaN or is infinite.
5. **Start:** The caller can pass the centers, which makes the result fully determined. The default start picks positions, so two centers can be equal when the input repeats a point.
6. **Tie rule:** A tie means equal returned values, and the lower index wins. Float rounding can break a tie that is exact on paper. With `Fraction` inputs and the function above, tied points have equal exact sums, so they stay tied.
7. **Empty cluster:** The base rule keeps the old center. The result can then have fewer than `k` used labels.
8. **Repeated points:** They are separate points, and each one counts in the mean.
9. **Step limit:** `max_steps=0` is allowed. It returns the starting centers with their labels, and `converged` is false.
10. **Invalid input:** `ValueError` covers an empty point list, points with no coordinates or unequal lengths, and values that are not finite numbers. It also covers a `k` outside 1 to `n`, a wrong number of centers, bad options, and negative counts. Booleans are not accepted as numbers.
11. **Labels:** `update_centers`, `clustering_cost` and `reseed_empty` accept only integer labels from 0 to `k - 1`, with one label per point. A label of -1 raises `ValueError`.
12. **Medoids:** `initial_medoids` must hold `k` different positions from 0 to `n - 1`. A cluster with no points keeps its medoid.
