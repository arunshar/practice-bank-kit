# s020 solution: K-means clustering from scratch

**Clarifying questions:**

- How should I pick the starting centroids? I default to random rows of `X` and offer k-means++.
- What is the stopping rule? I stop when no label changes or when the centroids move at most `tol`, and I add an iteration cap.
- Is the distance squared Euclidean? Cosine distance leads to spherical K-means. L1 distance leads to k-medians, where the center is a per-feature median.
- What should happen to an empty cluster? The choices are a random point, the farthest point, a split of the largest cluster, or the old centroid.
- Do you prefer NumPy, PyTorch or plain Python? The report allows all three. I default to NumPy.
- How large are $N$, $D$ and $k$? The answer decides whether the simple broadcast version is good enough.

**Brute force:** Three nested loops visit every point, every centroid and every feature. One iteration takes $O(NKD)$ time and $O(N + KD)$ extra memory. The operation count is fine, but each step runs in the Python interpreter, so the code is very slow. The first vectorized version removes the loops:

```python
diff = X[:, None, :] - centroids[None, :, :]   # (N, 1, D) - (1, K, D) -> (N, K, D)
dists = (diff ** 2).sum(axis=-1)               # (N, K)
```

This version is correct and easy to explain, but it stores an $N \times K \times D$ array.

**Optimal approach:** The key insight is that both steps are array operations that need no large intermediate.

1. **Assign:** Expand the square as $\|x - c\|^2 = \|x\|^2 - 2x \cdot c + \|c\|^2$. The first term has shape `(N, 1)` because of `keepdims=True`. The last term has shape `(K,)`. The middle term is one matrix product of shape `(N, K)`. The three terms broadcast to `(N, K)`, and `argmin(axis=1)` gives the labels.
2. **Protect the digits:** The expansion subtracts large, nearly equal numbers when the data sits far from the origin. A shift of the origin does not change any distance, so the code first subtracts the per-feature median of about a thousand rows. The mean or the first centroid would also work on ordinary data, but one extreme outlier could drag them far away. The code then clips tiny negative results to 0. Small gaps inside a group that lies very far from most of the data can still get lost, and the direct broadcast form is safer in that case.
3. **Update:** Give each pair of cluster and feature its own bin, and add all $ND$ values with one `np.bincount` call. Divide by the counts with shape `(K, 1)`.
4. **Handle empty clusters:** Detect a count of 0 and move that centroid to the point farthest from its own new mean.
5. **Stop:** Compare the new labels with the old ones, and compare the centroid move with `tol`.

A one-hot matrix gives a shorter update that is also worth knowing:

```python
onehot = np.zeros((n, k))
onehot[np.arange(n), labels] = 1.0             # (N, K)
counts = onehot.sum(axis=0)                    # (K,)
means = (onehot.T @ X) / np.maximum(counts, 1)[:, None]   # (K, D)
empty = counts == 0                            # these rows are zero vectors and need a new position
```

It is short, but the dense product costs $O(NKD)$ time and $O(NK)$ memory. The `bincount` form costs $O(ND)$.

**Why it is optimal:** Each step gives the best answer to its own subproblem.

- With fixed centroids, the points are independent, so the nearest centroid gives each point its smallest cost.
- With fixed labels, take one cluster $S$ with mean $\mu$. For any center $c$, $\sum_{x \in S} \|x - c\|^2 = \sum_{x \in S} \|x - \mu\|^2 + |S| \, \|\mu - c\|^2$. The cross term vanishes because the deviations from the mean sum to 0. So $c = \mu$ is the unique best center.

The update must read all $ND$ values, because a change in any one value changes a mean. So $\Omega(ND)$ is a lower bound for the update, and `bincount` meets it. I do not claim that $O(NKD)$ is a lower bound for the assignment. The methods of Elkan and Hamerly use the triangle inequality to skip many distance computations. The full problem of finding the best clustering is NP-hard in general, so Lloyd's iteration is a heuristic for it.

**Complexity:** Let $T$ be the number of iterations.

- The assignment takes $O(NKD)$ time and $O(NK + ND)$ memory. The $ND$ part is the shifted copy of `X`. The median looks at fewer than 1,001 rows, so it adds $O(D)$ time for a fixed sample size.
- The update takes $O(ND + KD)$ time and memory. An iteration with an empty cluster adds an $O(N \log N)$ sort.
- The total time is $O(TNKD)$ when no sort dominates. The cap `max_iter` bounds $T$ in the code. Follow-up 1 discusses how large $T$ can get without a cap.
- The plain-Python version takes the same $O(NKD)$ time per iteration, with a much larger constant. It needs only $O(N + KD)$ working memory beyond its $O(ND)$ copy of the input, because it never stores the distance table.

**Variants:**

1. **Plain Python:** `kmeans_plain` in `solution.py` follows the same rules with loops. Its assignment keeps the best centroid seen so far with a strict `<`, so the lowest index wins a tie. It collects the points of each cluster in a list and averages each column. This version is a good choice when the interviewer wants to see the logic and does not care about speed.

2. **PyTorch:** The shapes are the same and only the names change. PyTorch is not installed on this machine, so I did not run this code.

```python
import torch

def kmeans_torch(X, k, max_iter=100, tol=1e-4, seed=0):
    X = X if X.is_floating_point() else X.float()
    n = X.shape[0]
    gen = torch.Generator().manual_seed(seed)                        # CPU generator
    centroids = X[torch.randperm(n, generator=gen)[:k].to(X.device)].clone()

    def assign(c):
        diff = X.unsqueeze(1) - c.unsqueeze(0)                       # (N, 1, D) - (1, K, D)
        return (diff ** 2).sum(dim=-1).argmin(dim=1)                 # (N,)

    labels = assign(centroids)
    for _ in range(max_iter):
        sums = torch.zeros_like(centroids).index_add_(0, labels, X)  # (K, D)
        counts = torch.bincount(labels, minlength=k)                 # (K,)
        new = sums / counts.clamp(min=1).unsqueeze(1)                # (K, D) / (K, 1)
        empty = counts == 0
        if empty.any():
            gap = ((X - new[labels]) ** 2).sum(dim=1)                # (N,)
            new[empty] = X[gap.topk(int(empty.sum())).indices]
        shift = torch.linalg.norm(new - centroids)
        centroids = new
        new_labels = assign(centroids)
        same = torch.equal(new_labels, labels)
        labels = new_labels
        if same or shift <= tol:
            break
    return centroids, labels
```

   NumPy says `axis` and `keepdims`, and PyTorch says `dim` and `keepdim`. `torch.cdist(X, centroids)` replaces the manual distance, unless the interviewer wants broadcasting by hand. It returns the distance itself, not its square, and the argmin is the same. PyTorch does not promise which index `argmin` returns on a tie. This sketch also leaves out input checks and the rounding-noise rule for empty clusters. It uses the plain broadcast, so it stores an $N \times K \times D$ tensor. For large inputs, replace that line with the expanded square or `torch.cdist`.

3. **No loop over clusters:** Both the `bincount` form and the one-hot form satisfy this rule. A loop with `X[labels == j].mean(axis=0)` is also correct and takes $O(NK + ND)$ time. It is fine when `k` is small, but it needs a guard for an empty cluster.

**Follow-ups:**

1. **Time complexity:** This is the follow-up that the report names.
   - **One iteration:** The assignment compares $N$ points with $K$ centroids over $D$ features, so it costs $O(NKD)$. The update touches each value once, so it costs $O(ND + KD)$. The assignment dominates.
   - **Whole run:** The cost is $O(TNKD)$ for $T$ iterations. In practice $T$ is usually small, and most of the gain comes early. The worst case is very different. Published constructions need a number of iterations that is exponential in $N$, even in two dimensions. This is why the code has a cap.
   - **Memory:** The distance table takes $O(NK)$. The naive broadcast takes $O(NKD)$. Processing the points in chunks of $B$ rows lowers the table to $O(BK)$ and leaves the time unchanged.
   - **Speed in practice:** The matrix product runs in an optimized library, so it is much faster than Python loops with the same operation count.
   - **Lower cost:** Triangle-inequality bounds skip many distances and give the same answer up to rounding. Mini-batches and a random projection to fewer features trade some accuracy for speed. Sharding splits the sums and counts over machines.

2. **Better starting centroids:** k-means++ picks each new center with probability proportional to the squared distance $D(x)^2$ from the nearest chosen center. Its expected inertia is at most $8(\ln k + 2)$ times the best possible value, even before Lloyd's iteration runs. The code keeps one running array of nearest distances, so the whole start costs $O(NKD)$ time and $O(ND)$ memory. The loop over the `k` picks stays, because each pick depends on the earlier ones. A plain "take the farthest point" rule would favor outliers, and random sampling reduces that risk.
3. **Choosing k:** Inertia alone cannot choose `k`, because the best possible inertia never rises when `k` grows.
   - **Elbow:** Plot inertia against `k` and look for the bend. The bend is often unclear, and two people may pick different values.
   - **Silhouette:** Compare the mean distance $a$ to a point's own cluster with the mean distance $b$ to the nearest other cluster, as $(b - a) / \max(a, b)$. It costs $O(N^2 D)$ time here, so sample the points when $N$ is large. It favors compact, round clusters, and it cannot score $k = 1$.
   - **Gap statistic:** Compare $\log$ inertia with its average on random reference data that has no clusters. It can report $k = 1$. It needs many extra runs, and the answer depends on the reference distribution.
   - If the clusters feed another task, I choose `k` by the metric of that task.
4. **Convergence:** Neither step can raise the inertia, by the argument above. A move of an empty centroid cannot raise it either, because no point uses that centroid yet. A finite data set has a finite number of labelings, so in exact arithmetic with a fixed tie rule the loop cannot fall forever and it stops. With `tol=0` and enough iterations, the result is a partition that neither step can improve, which people usually call a local minimum. It need not be the global minimum, as Example 2 shows with 100 against 4. Restarts run several starts and keep the lowest inertia. They raise the chance of a good result, but they do not guarantee the best one.
5. **Very large N:** Mini-batch K-means assigns only a small batch at each step. Each centroid keeps a count of the points it has absorbed and moves by the fraction (batch count) / (total count). This equals a running average, so later batches move it less. One step costs $O(BKD)$ time for batch size $B$. The result usually has slightly higher inertia than full Lloyd. The final labels still need one pass over the data, which can run in chunks. If exact Lloyd is required, each worker can compute sums and counts for its own shard, and one reduce step adds them.
6. **Soft assignment:** Use weights $r_{ij} \propto \exp(-d_{ij} / \tau)$ in place of the argmin, and update each centroid as the weighted mean. Subtract the row maximum before `exp`, or every weight can underflow to 0. This is EM for a Gaussian mixture with equal mixing weights and one shared spherical covariance $\sigma^2 I$, where $\tau = 2\sigma^2$. The hard assignment returns as $\tau \to 0$. A full mixture model also learns the mixing weights and the covariances, so it can fit clusters that are stretched or have different sizes. Its new risk is a covariance that shrinks to zero around one point, so add a small value to the diagonal.

**Pitfalls:**

- Integer input can truncate the means. For example, `np.empty_like(centroids)` copies the integer type of `X`, so a stored mean of 0.5 becomes 0. Convert to float first.
- Many short versions return labels from before the last centroid update. They can disagree with the returned centroids after an early stop. I assign once more after each update.
- Clamping the count to 1 avoids division by zero, but it leaves the empty centroid at the zero vector. You still have to detect it and move it.
- A missing `keepdims=True` turns `(N, 1)` into `(N,)`. The sum then fails, or it broadcasts along the wrong axis without an error when $N = K$.
- `argmin(axis=0)` gives the nearest point for each centroid, which is the wrong question.
- `tol` is an absolute length. A value of `1e-4` is too coarse for data on a scale of `1e-6`, so scale it by the data variance or use `tol=0`.
- Features with large units dominate the distance, so standardize them when the units differ.
- A negative label silently indexes from the end of an array, so check labels before you use them.

**How to say it in the interview:**

1. "I will use NumPy unless you prefer plain Python. My defaults are a random-row start, squared Euclidean distance, and a stop when no label changes."
2. "I write the shapes first. `X` is N by D, the centroids are K by D, and the distances are N by K."
3. "I start with the broadcast version to show the shapes. Then I expand the square, so I avoid the N by K by D array."
4. "The update sums the points of each cluster with a one-hot product or a bincount, and it divides by the counts. I handle a count of zero explicitly."
5. "I test on four points of a rectangle. One start gives inertia 4 and another gives 100, which shows why the start matters."
6. "One iteration costs N times K times D, and the distance table needs N times K memory. The number of iterations is usually small, but I cap it because the worst case is huge."
