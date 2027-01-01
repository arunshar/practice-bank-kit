# p010: Vectorized K-means in NumPy or PyTorch

**Metadata:** kind coding | topic ML coding from scratch | roles MLE | level untagged | round phone screen and onsite coding, 45 minutes | difficulty medium | reported month Mar 2026 | mentions 2 | reported frequency low

**Source:** This is a reported Apple interview (Mar 2026). The source gave a full problem page, but it showed no sample inputs.

## Problem

Write K-means clustering from scratch with array operations. You may use NumPy or PyTorch, but not a ready-made clustering class.

You receive a data array `X` of shape `(N, D)` and an integer `k`. Each row of `X` is one point with `D` features. Run Lloyd's iteration, which has two steps. First, give every point the label of its nearest centroid. Second, move every centroid to the mean of its points. Repeat until the result settles or an iteration limit is reached.

Return two arrays:

- the final centroids, with shape `(k, D)`
- the labels, with shape `(N,)`, where each label is a whole number from 0 to `k - 1`

The interviewer watches how you handle axes, added dimensions, kept dimensions and broadcasting. Python loops over points are not acceptable. The source also says that a loop over clusters is not acceptable, although its own NumPy code uses one in the update step.

The tests call these functions:

- `squared_distances(X, centroids)` returns the `(N, k)` array of squared Euclidean distances.
- `assign_labels(X, centroids)` returns the `N` labels.
- `cluster_means(X, labels, k)` returns the `(k, D)` means and the `k` member counts. A cluster with no members gets a row of NaN and a count of 0.
- `update_centroids(X, labels, centroids)` returns the new centroids after the empty-cluster rule in Assumptions is applied.
- `kmeans(X, k, *, max_iter=100, tol=1e-4, seed=0, init=None)` returns the centroids and the labels. `init` is an optional `(k, D)` array of starting centroids.
- `inertia(X, centroids, labels)` returns the sum of squared distances from each point to the centroid that its label names.

## Examples

The source showed no examples. All three examples below are mine, and the tests check each one.

**Example 1 (a good start):**

```
X    = [[0, 0], [0, 2], [10, 0], [10, 2]],  k = 2
init = [[0, 0], [10, 0]]
centroids = [[0, 1], [10, 1]]
labels    = [0, 0, 1, 1]
inertia   = 4
```

**Example 2 (the same points with a poor start):**

```
init = [[5, 0], [5, 2]]
centroids = [[5, 0], [5, 2]]
labels    = [0, 1, 0, 1]
inertia   = 100
```

Neither step can change this result, even though Example 1 shows a much better one.

**Example 3 (a cluster that starts empty):**

```
X    = [[0], [1], [10]],  k = 3
init = [[0], [100], [200]]
centroids = [[0], [10], [1]]
labels    = [0, 2, 1]
```

All three points first join cluster 0, so clusters 1 and 2 have no points. The empty-cluster rule in Assumptions then decides where they go.

## Constraints

The source gave no numeric limits. These limits are mine:

- $1 \le k \le N$ and $D \ge 1$.
- Every value of `X` is finite, and its square also fits in a float64.
- The distance step must not need an extra array of size $N \times k \times D$. One test measures peak memory for this.
- No Python loop may run over points. The tests cannot see your loops, so check this rule yourself.

## Variants

1. **PyTorch:** The interviewer may ask for the same function in PyTorch. The tests cover NumPy only.
2. **No loop over clusters:** Write the update step with no Python loop over the `k` clusters.

## Follow-ups

The source lists these five follow-ups. The function names in brackets are mine, and the tests cover them.

1. **Better starting centroids:** Implement k-means++. Pick the first center at random. Pick each later center with probability proportional to its squared distance from the nearest center already picked. (`kmeans_plus_plus_init(X, k, seed=0)`)
2. **Choosing k:** How would you pick `k`, and what is the weakness of each method? Consider the elbow plot, the silhouette score and the gap statistic. (`silhouette_score(X, labels)`)
3. **Convergence:** What does Lloyd's iteration guarantee, and what does it not guarantee? How do random restarts help? (`kmeans_restarts(X, k, n_init=10, *, max_iter=100, tol=1e-4, seed=0)`)
4. **Very large N:** How would you update the centroids from small random batches? (`mini_batch_kmeans(X, k, *, batch_size=256, n_steps=100, seed=0, init=None)`)
5. **Soft assignment:** Replace the hard label with a softmax over negative squared distances. How does this lead to EM and Gaussian mixtures? (`soft_assign(X, centroids, temperature=1.0)`)

## Assumptions

- **Framework:** The solution uses NumPy, because the source accepts it and shows NumPy code. All arithmetic is in float64, so integer input does not truncate the means.
- **Start:** With no `init`, the start is `k` different rows of `X` picked at random from `seed`. Different rows may hold equal values.
- **Distance:** The distance is squared Euclidean distance.
- **Tie rule:** A point at equal distance from several centroids joins the one with the lowest index. The rule applies to the computed floating-point distances, so rounding can break an exact tie.
- **Empty clusters:** First compute the means of the clusters that have points. Then rank the points by squared distance to their own new mean, largest first, with the lowest row first on a tie. This ranking also uses the computed floating-point distances, so rounding can break an exact tie. The empty cluster with the lowest index takes the first point, the next empty cluster takes the second point, and so on. Only points with a distance above rounding noise count. An empty cluster keeps its old centroid when no such point is left. The source reseeds from a random point and also accepts other policies.
- **Stopping:** One iteration is an update followed by a new assignment. The loop stops when no label changed, when the Frobenius norm of the centroid move is at most `tol`, or after `max_iter` iterations. The comparison with `tol` includes equality.
- **Returned labels:** The labels always belong to the returned centroids. After an early stop, the centroids may not yet be the exact means of those labels.
- **Bad input:** The functions raise ValueError in these cases:
  - `X` is empty, is not two-dimensional, or holds NaN or infinity.
  - `k` is not an integer, is below 1, or is above `N`. The one exception is `cluster_means`, which accepts a `k` above `N`, because a cluster may have no members there.
  - `max_iter` is below 1, or `tol` is negative or NaN.
  - `init` has the wrong shape.
  - A label is not an integer, is negative, or is not below `k`.
- **k-means++ with duplicates:** When every row already equals a chosen center, the next center is a random row that was not picked before.
- **Silhouette:** It uses plain Euclidean distance. A cluster with one point scores 0, and so does a point whose two averages are both 0. Fewer than two clusters raises ValueError. Label values may have gaps.
- **Restarts:** Each run starts from k-means++, and the earliest run wins a tie on inertia.
- **Mini-batch:** Each batch is drawn with replacement. Each centroid is the running average of all points it has absorbed, and its starting position carries no weight. A centroid that never receives a point stays where it started.
- **Soft assignment:** The weight of centroid $j$ is proportional to $\exp(-d_{ij} / \text{temperature})$, where $d_{ij}$ is the squared distance. The temperature must be positive and finite.
