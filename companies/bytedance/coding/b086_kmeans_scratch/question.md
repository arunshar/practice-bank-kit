# b086: K-means from scratch

**Metadata:** kind coding, topic ML coding from scratch, roles MLE and RS, level intern, round online assessment (question 10 of 10 in 70 minutes), reported month Jan 2026, difficulty hard (rated for the whole assessment), mentions 1.

**Source:** a reported ByteDance interview (Jan 2026). It is a single report about a CodeSignal assessment for an MLE or research scientist intern. The report gives the inputs, the output and the update rules of this question. The other questions were multiple-choice items on classical models, a forward pass by hand, a local-maximum array problem and bagging (b087). The source also advises writing this one from a blank file in 10 minutes or less.

## Problem

**Reported form:** You receive data points, an integer `k`, `k` initial centroids and a number of iterations. Return one cluster label per point, using the standard k-means loop. A point goes to the center with the smallest squared distance. Each center then moves to the mean of its points. Run every requested iteration, and do not stop early. Do not use a library that already has k-means.

The report gives no signature and no rule for ties or empty clusters. I chose these:

- Write `kmeans_fixed_iterations(points, k, initial_centers, iterations)`, which returns the list of labels.
- Label all points with the starting centers first. In each iteration, move the centers and then label all points again. The returned labels therefore belong to the final centers.
- On an exact tie, a point takes the lower center index.
- A center with no points stays where it is.

**Longer practice version (mine):** After the reported form, write these functions. A step is one iteration as described above.

- `kmeans(points, k, initial_centers=None, max_steps=100, seed=0)` runs until a step changes no label, or until `max_steps` steps have run. When `initial_centers` is missing, choose `k` different positions of the input at random with the seed.
- `assign_points(points, centers)` returns the list of labels.
- `update_centers(points, labels, centers)` returns the list of new centers, and each center is a tuple.
- `clustering_cost(points, labels, centers)` returns the sum of squared distances from each point to its own center.

`kmeans` returns a `KMeansResult` with the fields `centers`, `labels`, `cost`, `steps` and `converged`, in that order. The labels always belong to the returned centers. `converged` is true only when the last step changed no label.

Coordinates can be integers, floats or `Fraction` values. Do not convert them to float yourself, so that fractions stay exact. Do not change the inputs. Raise `ValueError` for invalid input.

## Examples

The source shows no example. All of these are mine.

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

These calls use the reported form on the points and the start of example 3. They are also mine.

| `iterations` | Labels |
|---|---|
| 0 | `0 1 1 1 1` |
| 1 | `0 0 1 1 1` |
| 2 | `0 0 0 1 1` |
| 10 | `0 0 0 1 1` |

## Constraints

The source gives no limits. These are my choices.

- `iterations` is an integer that is at least 0.
- $1 \le k \le n$
- $d \ge 1$, and every point and center has the same $d$
- Every coordinate is finite, with absolute value at most $10^6$
- $n \cdot k \cdot d$ times the number of steps is at most about $10^7$ for pure Python
- Only the Python standard library is available

## Variants

The source reports no variant beyond the reported form above. I added these four for practice.

1. **Empty cluster moves to the farthest point:** Add the option `empty="farthest"` to `kmeans` and `update_centers`. The default is `empty="keep"`. First compute the means of the non-empty clusters. Then rank the points by the squared distance to their own new center, with the largest first and the lower point index first on a tie. Give the first empty cluster the first point in this ranking, the second empty cluster the second point, and so on. An empty center stays where it is when its point has distance 0. With this rule, example 5 ends with centers `0.5 10`, labels `0 0 1`, cost 0.5 and 2 steps.
2. **Better starting centers:** Write `kmeans_plus_plus(points, k, seed=0)`, which returns `k` starting centers. Choose the first point uniformly at random. Choose each later point with probability proportional to its squared distance to the nearest center chosen so far. If every such distance is 0, choose any position that is not used yet.
3. **Restarts:** Write `kmeans_restarts(points, k, restarts=10, max_steps=100, seed=0)`. It runs k-means from several k-means++ starts and returns the result with the lowest cost.
4. **Mini-batch updates:** Write `mini_batch_step(batch, centers, counts)`, which returns the new centers and the new counts. Label the whole batch with the old centers first. Then take the points in order, add 1 to the count of the point's center, and move that center toward the point by the fraction 1 / count. Also write `mini_batch_kmeans(points, k, batch_size, steps, initial_centers=None, seed=0)`, which returns the centers and the labels of all points. When `initial_centers` is missing, it draws them with `kmeans_plus_plus`. Its counts start at 0. Each step samples `min(batch_size, n)` different positions.

## Follow-ups

The source reports no follow-up. I added these for practice.

1. Why does the procedure stop? Can it loop forever?
2. Does it find the best clustering? What do you do about that?
3. How do you choose `k`?
4. On which data does k-means give poor clusters, and what would you use there?
5. How do you make it fast when NumPy is allowed?
6. The data has a billion points on many machines. What changes?
7. Can you replace the Euclidean distance with Manhattan or cosine distance?
8. How would you test this code when the start is random?
9. The task says to run every iteration. Would stopping early change the returned labels?

## Assumptions

1. **Reported rules:** The report states the inputs, the labels as output, squared distance, the mean update and a fixed number of iterations. Every other rule here is my choice.
2. **Meaning of one iteration:** The report does not say which labels to return after the last update. I label the points once more, so the labels match the final centers. Another reading returns the labels from before the last update. For example 3 with `iterations=1`, that reading gives `0 1 1 1 1`, while mine gives `0 0 1 1 1`. Ask the interviewer.
3. **Zero iterations:** `iterations=0` returns the labels for the starting centers. In `kmeans`, `max_steps=0` does the same and `converged` is false.
4. **Libraries:** The report does not say whether NumPy was available. I use only the standard library, and the solution also has a NumPy sketch.
5. **Start:** The reported form always receives the centers. In `kmeans` they are optional. The default start picks positions, so two centers can be equal when the input repeats a point.
6. **Tie rule:** A tie means equal computed distances, and the lower index wins. Float rounding can break a tie that is exact on paper. Use `Fraction` inputs when this matters.
7. **Empty cluster:** The base rule keeps the old center. The result can then have fewer than `k` used labels.
8. **Repeated points:** They are separate points, and each one counts in the mean.
9. **Invalid input:** `ValueError` covers an empty point list, points with no coordinates or unequal lengths, and values that are not finite numbers. It also covers a `k` outside 1 to `n`, a wrong number of centers, bad options, and negative counts. Booleans are not accepted as numbers.
10. **Labels:** `update_centers` and `clustering_cost` accept only integer labels from 0 to `k - 1`, with one label per point. A label of -1 raises `ValueError`.
