# w001: K-means from scratch in NumPy

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** phone screen and onsite ML coding, 60 minutes | **Difficulty:** medium | **Reported month:** May 2026 | **Mentions:** 3 (a floor for the source's "Medium" band, because no count was given, while the Q4 2026 trend guide counts 1 from May to Oct 2026) | **Source:** a reported Waymo interview (May 2026)

The source gave the requirements, the function signature and coaching notes. It gave no worked example and no numeric limits.

## Problem

You have n points with d features each, and you must split them into k groups. Write K-means clustering by hand. NumPy is the only library you may use, so scikit-learn and SciPy are not allowed.

Write this function:

```python
kmeans(X, k, n_iter, seed=None) -> (centroids, labels)
```

- `X` has shape (n, d) and holds one point per row.
- `centroids` has shape (k, d) and `labels` has shape (n,). `labels[i]` is the index of the centroid that point i belongs to.
- The starting centroids are k rows of `X` chosen at random.
- One round assigns every point to its nearest centroid and then recomputes every centroid as the mean of its points.
- The function stops after `n_iter` rounds, or earlier when the result has converged. You choose the convergence test and defend it. The interviewer scored that choice as a separate item.
- Both steps of a round must be vectorized with NumPy broadcasting. A Python `for` loop over points or over clusters costs marks.

The tests also call the two steps on their own:

```python
assign_labels(X, centroids) -> labels
update_centroids(X, labels, k) -> centroids
```

## Examples

The source has no numeric example. All three examples below are mine.

**Example 1:** `X = [[0], [2], [10], [12]]`, `k = 2`, `n_iter = 10`. Every seed ends with the centroids 1 and 11, in either order. The points 0 and 2 share one label, and the points 10 and 12 share the other.

**Example 2:** `X = [[5, 5], [5, 5], [5, 5]]`, `k = 2`, `n_iter = 10`. Both centroids are `[5, 5]` and the labels are `[0, 0, 0]`.

**Example 3:** `X = [[1, 2], [3, 4], [5, 7]]`, `k = 3`, `n_iter = 5`. Each point is its own cluster. The labels are some order of 0, 1 and 2, and `centroids[labels]` equals `X`.

## Constraints

- The source states no limits on n, d or k.
- The source suggests a practice target below 25 minutes.
- The tests check results. They do not detect Python loops, so check your own code for loops over points or clusters.

## Variants

1. **A given start and a movement threshold:** Write `kmeans_from(X, start, n_iter, eps=0.0)`. The run begins at the (k, d) array `start`. It also stops after a round whose total centroid movement (the Frobenius norm of new minus old) is below `eps`. The source names this stopping rule. The given start is my addition, because it makes the run repeatable.
   - My example: `X = [[0], [2], [10], [12]]` with `start = [[0], [2]]` gives centroids `[[0], [8]]` and labels `[0, 0, 1, 1]` after one round. It ends at `[[1], [11]]` with the same labels.
2. **The same algorithm written a second way:** Write `kmeans_second_way(X, start, n_iter, eps=0.0)` with the same contract and different array operations. The source says that interviewers often ask for this, and it names `einsum` as one tool.
3. **Other tasks in the same round:** The round can instead ask for logistic regression with gradient descent (w034), closed-form linear regression (w033), or attention and a small transformer block (w035). The recruiter sends material ahead of time. The source advises preparing all five topics equally well.

## Follow-ups

1. Replace the random start with k-means++. Write `kmeans_plus_plus_start(X, k, seed=None)`, which returns the (k, d) start, and `kmeans_plus_plus(X, k, n_iter, seed=None)`, which returns `(centroids, labels)`.
2. Write scaled dot-product attention with a mask and several heads. The source suggests a target below 20 minutes. Practice it in w035.
3. Derive closed-form linear regression, and explain why centering and regularization matter. Practice it in w033.

## Assumptions

The source leaves these points open. Each line states the choice that the tests use.

- **Ties:** A point at equal distance from two centroids takes the lower index. The rule applies to the computed float64 distances.
- **Final labels:** The returned labels are the nearest-centroid labels for the returned centroids, for every `n_iter`.
- **Zero rounds:** `n_iter = 0` returns the starting centroids and the labels for them.
- **Convergence:** `kmeans` stops when a round changes no label. The `eps` test is strict, so movement exactly equal to `eps` does not stop the run, and `eps = 0` turns the test off.
- **Empty clusters:** The source suggests moving an empty cluster to the farthest point. Distance is measured to the nearest mean of a non-empty cluster. The lowest empty index takes the farthest point, the next one takes the second farthest, and so on. The lower row index wins a tie.
- **Range of k:** `k` runs from 1 to n. A larger `k` raises ValueError. `assign_labels` alone accepts more centroids than points.
- **Starting rows:** The k rows are different rows, and two of them may still hold equal values.
- **k-means++:** The first pick is uniform. Each later pick has probability proportional to the squared distance to the nearest earlier pick. When every such distance is zero, any row may be picked.
- **Randomness:** The same seed gives the same result on the same NumPy version. The global NumPy random state does not change.
- **Bad input:** ValueError is raised for an empty or non-2-D `X`, NaN or infinity, a `k` or `n_iter` that is not an integer (a bool is refused), a negative `n_iter`, a negative or NaN `eps`, a wrong column count, and labels that are not a flat list or array with one integer from 0 to k - 1 for each row of `X`. A float label such as 1.0 is refused too.
- **Size of values:** Every value is small enough that squared distances fit in float64. Values near 1e155 or above overflow, and differences near 1e-163 or below square to zero. The code does not rescale such data.
- **Input safety:** The functions do not change `X` or `start`, and the results share no memory with them.
