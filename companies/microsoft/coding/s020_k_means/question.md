# s020: K-means clustering from scratch

**Metadata:** kind coding | topic ML coding from scratch | roles MLE and RS | level Applied Scientist 2 | round hiring manager phone screen (opening question), 45 minutes | difficulty medium | reported month untagged | mentions 2 | reported frequency low

**Source:** a reported Microsoft interview (month not shown). Only a short summary was available. It says that you write K-means by hand in NumPy, PyTorch or plain Python, that this phone screen often opens with it, and that a talk about time complexity sometimes follows. A trend note adds that the question did not come back between May and October 2026. The summary gives no signature, example, limit, start, stopping rule or empty-cluster rule. Every such detail below is my choice.

## Problem

Write K-means clustering from scratch. You may use NumPy, PyTorch or plain Python, but not a ready-made clustering class.

You receive a data array `X` of shape `(N, D)` and an integer `k`. Each row of `X` is one point with `D` features. Start from `k` centroids and repeat two steps. First, give every point the label of its nearest centroid. Second, move every centroid to the mean of its points. Stop when the result settles or an iteration limit is reached.

Return two values:

- the final centroids, with shape `(k, D)`
- the labels, with shape `(N,)`, where each label is a whole number from 0 to `k - 1`

The tests call these functions:

- `kmeans(X, k, *, max_iter=100, tol=1e-4, seed=0, init=None)` returns the centroids and the labels as NumPy arrays. `init` is an optional `(k, D)` array of starting centroids.
- `squared_distances(X, centroids)` returns the `(N, k)` array of squared Euclidean distances.
- `assign_labels(X, centroids)` returns the `N` labels.
- `cluster_means(X, labels, k)` returns the `(k, D)` means and the `k` member counts. A cluster with no members gets a row of NaN and a count of 0.
- `update_centroids(X, labels, centroids)` returns the new centroids after the empty-cluster rule in Assumptions is applied.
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

**Example 3 (two clusters that start empty):**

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
- Every value of `X` is finite, and every squared distance fits in a float64.
- In the NumPy version, the distance step must not need an extra array of size $N \times k \times D$. One test measures peak memory for this.
- In the NumPy version, no Python loop may run over points. The tests cannot see your loops, so check this rule yourself.

## Variants

The source names the three tools. It does not describe any other variant.

1. **Plain Python:** Write `kmeans_plain(points, k, *, max_iter=100, tol=1e-4, seed=0, init=None)` without NumPy. It returns a list of `k` centroids, each a list of floats, and a list of `N` integer labels. It follows the same rules as `kmeans`.
2. **PyTorch:** Write the same function on tensors. The tests do not cover this version.
3. **No loop over clusters (mine):** Write the NumPy update step with no Python loop over the `k` clusters.

## Follow-ups

The source reports only the first follow-up. I added the others for practice, and the tests cover the functions named in brackets.

1. **Time complexity (from the source):** What do one iteration and the whole run cost in time and memory? How many iterations can there be, and how would you lower the cost?
2. **Better starting centroids:** Implement k-means++. Pick the first center at random. Pick each later center with probability proportional to its squared distance from the nearest center already picked. (`kmeans_plus_plus_init(X, k, seed=0)`)
3. **Choosing k:** How would you pick `k`, and what is the weakness of each method? (`silhouette_score(X, labels)`)
4. **Convergence:** What does this procedure guarantee, and what does it not guarantee? How do random restarts help? (`kmeans_restarts(X, k, n_init=10, *, max_iter=100, tol=1e-4, seed=0)`)
5. **Very large N:** How would you update the centroids from small random batches? (`mini_batch_kmeans(X, k, *, batch_size=256, n_steps=100, seed=0, init=None)`)
6. **Soft assignment:** Replace the hard label with a softmax over negative squared distances. How does this relate to Gaussian mixtures? (`soft_assign(X, centroids, temperature=1.0)`)

## Assumptions

- **Tools:** The main solution uses NumPy in float64, so integer input does not truncate the means. The plain-Python version uses only the standard library.
- **Start:** With no `init`, the start is `k` different rows of `X` picked at random from `seed`. Different rows may hold equal values. NumPy and plain Python use different generators, so the same seed can give them different starts.
- **Distance:** The distance is squared Euclidean distance.
- **Tie rule:** A point at equal distance from several centroids joins the one with the lowest index. The rule applies to the computed floating-point distances, so rounding can break an exact tie.
- **Empty clusters:** First compute the means of the clusters that have points. Then rank the points by squared distance to their own new mean, largest first, with the lowest row first on a tie. This tie also uses the computed distances. The empty cluster with the lowest index takes the first point, the next empty cluster takes the second point, and so on. Only points with a distance above rounding noise count. An empty cluster keeps its old centroid when no such point is left.
- **Stopping:** One iteration is an update followed by a new assignment. The loop stops when no label changed, when the total centroid move is at most `tol`, or after `max_iter` iterations. The total move is the square root of the sum of all squared coordinate changes. A move equal to `tol` stops the loop.
- **Returned labels:** The labels belong to the returned centroids. After an early stop, the centroids may not yet be the exact means of those labels.
- **Bad input:** The functions raise ValueError in these cases:
  - `X` is empty, is not two-dimensional, or holds NaN or infinity.
  - `k` is outside 1 to `N` or is not an integer.
  - `max_iter` is below 1, or `tol` is negative or NaN.
  - `init` has the wrong shape.
  - A label is not an integer, is negative, or is not below `k`.
- **k-means++ with duplicates:** When every row already equals a chosen center, the next center is a random row that was not picked before.
- **Silhouette:** It uses plain Euclidean distance. A cluster with one point scores 0, and so does a point whose two averages are both 0. Fewer than two clusters raises ValueError. Label values may have gaps.
- **Restarts:** Each run starts from k-means++, and the earliest run wins a tie on inertia.
- **Mini-batch:** Each batch is drawn with replacement. Each centroid is the running average of all points it has absorbed, and its starting position carries no weight. A centroid that never receives a point stays where it started.
- **Soft assignment:** The weight of centroid $j$ is proportional to $\exp(-d_{ij} / \text{temperature})$, where $d_{ij}$ is the squared distance. The temperature must be positive and finite.
