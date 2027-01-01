# w001 solution: K-means from scratch in NumPy

**Clarifying questions:**

- Should the function stop only when no label changes, or should it also accept a movement threshold? I use the label test by default and offer the threshold as an option.
- What should happen to a cluster that loses all its points? I move it to the point farthest from the other centroids.
- Which centroid wins when two are equally near? I take the lower index, because `argmin` does that.
- Can k be larger than n? I raise ValueError, because the start needs k different rows.
- How large are n, k and d? The answer decides whether an (n, k, d) temporary array fits in memory.

**Brute force:** Loop over every point, every centroid and every feature in Python, then loop over the clusters to average them. One round takes $O(nkd)$ steps, and the interpreter runs each step. The answer is correct, but the source says that these loops cost marks. The test file holds this version as its reference. A true brute force for the best clustering would try all $k^n$ labelings, which works only for tiny inputs.

**Optimal approach:** Keep the same two steps and let NumPy run the loops in compiled code.

1. **Assign:** `X[:, None, :] - C[None, :, :]` has shape (n, k, d). Broadcasting stretches the axes of length 1. Square it, sum over the last axis, and take `argmin(axis=1)`. The square root is not needed, because it does not change which value is smallest.
2. **Update:** `np.add.at(sums, labels, X)` adds each row to the sum of its cluster. `np.bincount(labels, minlength=k)` counts the members. Divide only the rows whose count is positive.
3. **Empty clusters:** Measure each point against the real means only. Give the empty clusters the farthest points.
4. **Stop:** Assign again after the update. Stop when no label changed.

The key insight is that the new centroids depend only on the labels. If a round leaves the labels unchanged, the next update gives the same centroids, so every later round repeats the same state. The label test is therefore exact and needs no tuned constant. Assigning after the update also makes the returned labels match the returned centroids, even when `n_iter` ends the run.

**Why it is optimal:** Each step is the best possible move for the cost $J = \sum_i \lVert x_i - c_{l_i} \rVert^2$ while the other part is held fixed.

- With fixed centroids, each point adds its own term to $J$. The nearest centroid makes each term as small as it can be.
- With fixed labels, a cluster of $m$ points with mean $\mu$ satisfies $\sum \lVert x - c \rVert^2 = \sum \lVert x - \mu \rVert^2 + m \lVert \mu - c \rVert^2$. The last term is zero only at $c = \mu$, so the mean is the unique best centroid.
- Moving an empty cluster changes no term of $J$, because no point uses it.

So $J$ never rises in exact arithmetic. The run also ends. Suppose that the labels returned to an earlier state. Then $J$ stayed constant over that cycle, so each label change was between two equally near centroids. The tie rule sends each such change to a lower index, so the sum of the labels strictly fell, and it could not return. There are finitely many labelings, so the labels stop changing. Rounding can break this argument in floating point, and `n_iter` still bounds the run.

The result is a local optimum of these two moves. It is not guaranteed to be the global one. Take the rectangle (0,0), (0,1), (4,0), (4,1) and start at the first two corners. The run stays at the centroids (2,0) and (2,1) with cost 16, but the left and right split has cost 1. The tests check both numbers. Finding the global optimum is NP-hard in general. That is a published result, and I cite it here without proving it.

**Complexity:** Let $T$ be the number of rounds that run.

- **Time:** Both ways do $T + 1$ assignments at $O(nkd)$ each, and they do $T$ updates. One update costs $O(nd + kd)$ in the direct way. It costs $O(nkd)$ in the second way, because the one-hot matrix has a column for every cluster. The total is $O((T + 1)nkd)$ for both ways. A round with empty clusters adds one more distance pass and an $O(n \log n)$ sort.
- **Memory:** The direct way holds two (n, k, d) arrays of float64 values at its peak, one for the differences and one for their squares. For $n = 10^6$, $k = 100$ and $d = 10$ each one is 8 GB, so the peak is at least 16 GB. The second way holds a few (n, k) arrays, which are 0.8 GB each for the same input, and one shifted copy of `X` with shape (n, d).

I do not claim that $nkd$ work per round is a lower bound. Methods based on the triangle inequality, such as Elkan's and Hamerly's, keep distance bounds and skip many distance computations.

**Variants:**

1. **Given start and movement threshold:** `kmeans_from` runs the same loop from a start that the caller gives. It also stops when $\lVert C_t - C_{t-1} \rVert_F < \varepsilon$. The threshold saves late rounds that barely move anything. Its weakness is that $\varepsilon$ has the units of the data, so a good value for meters is wrong for kilometers. A common fix sets $\varepsilon$ to a small constant times the standard deviation of the data. Comparing the squared movement with a small constant times the variance also works, because both sides then have squared units.
2. **Second way:** `kmeans_second_way` uses $\lVert x - c \rVert^2 = \lVert x \rVert^2 - 2\,x \cdot c + \lVert c \rVert^2$. The three terms come from `einsum("nd,nd->n")`, `einsum("nd,kd->nk")` and `einsum("kd,kd->k")`. For the update, a one-hot matrix $M$ of shape (n, k) gives the sums as `einsum("nk,nd->kd", M, X)`, and its column sums are the counts. On my machine, with n = 50,000, k = 64 and d = 16, one distance pass took about 19 ms this way and about 81 ms the direct way in the last check. An earlier run gave 42 ms and 245 ms, so only the rough factor of 4 to 6 is worth quoting.
   - The source presents this expansion as the numerically stable choice. I would say that it is the faster and smaller choice, and that it is less accurate. The subtraction cancels leading digits. For the points $10^8$ and $10^8 + 1$ in one dimension, the plain expansion returns 0.0 in float64, and the true squared distance is 1.
   - The code first subtracts the first row of `X` from everything, which removes a large shared offset such as map coordinates. It then clips with `np.maximum(d2, 0)`, because rounding can leave a small negative value that breaks a later `sqrt`.
   - The source suggests computing $\lVert x \rVert^2$ once outside the loop. That saves $O(nd)$ per round, which is small next to $O(nkd)$. My code recomputes it to keep both ways behind one interface.
3. **Other tasks in the round:** See w033, w034 and w035.

**Follow-ups:**

1. **k-means++:** Pick the first centroid uniformly. Then pick each next row with probability $D(x)^2 / \sum D^2$, where $D(x)$ is the distance to the nearest earlier pick. Keep a running minimum, so each pick costs $O(nd)$ and the whole start costs $O(nkd)$. The loop over k stays, because each pick depends on the earlier ones, and I would say so aloud. A row that equals an earlier pick has weight zero, so duplicates do not waste a centroid while other locations remain. Published theory bounds the expected cost by $8(\ln k + 2)$ times the optimum. It is still random, so I would also run several seeds and keep the lowest cost.
2. **Attention with a mask and several heads:** Compute $\mathrm{softmax}(QK^\top / \sqrt{d_k})V$. If the entries of a query and a key are independent with mean 0 and variance 1, their dot product has variance $d_k$, so the division keeps the scores at unit scale. Set masked scores to $-\infty$ before the softmax. Subtract the row maximum before `exp` to avoid overflow. Reshape (b, n, d) to (b, h, n, d/h), run attention on each head, then join the heads and apply the output projection. A row whose entries are all masked gives NaN, so it needs a stated rule. The full code is in w035.
3. **Closed-form regression:** Setting the gradient of $\lVert Xw - y \rVert^2$ to zero gives $X^\top X w = X^\top y$. Centering `X` and `y` removes the intercept from the system, so a penalty does not shrink the intercept. It also often improves conditioning. Ridge solves $(X^\top X + \lambda I) w = X^\top y$. For $\lambda > 0$ that matrix is invertible, because $v^\top (X^\top X + \lambda I) v \ge \lambda \lVert v \rVert^2 > 0$ for every nonzero $v$. Use `np.linalg.solve` or `lstsq` and avoid an explicit inverse. The full code is in w033.

**Pitfalls:**

- `sums[labels] += X` keeps only one row for each repeated label. Use `np.add.at`.
- `np.bincount(labels)` without `minlength=k` is too short when the last clusters are empty.
- Dividing by a zero count gives NaN. `argmin` returns the position of a NaN, so one NaN centroid then takes every point.
- An empty cluster has no position in the update step. If its row stays at zero, it acts like a centroid at the origin when you look for the farthest point.
- Labels computed before the last update do not match the returned centroids.
- `X - C` without the extra axes raises a shape error in most cases. It can give a wrong result silently, for example when n equals k.
- Sampling the start with replacement can pick the same row twice.
- A negative label indexes from the end of an array. `update_centroids` checks the range first.
- The default `argsort` is not stable, so equally far points can come back in any order once the input is long. Ask for `kind="stable"` when the lower row must win.
- An absolute `eps` stops too early on data with a small scale.

**How to say it in the interview:**

1. "I will alternate two steps, assign and update, until no label changes or the round limit is reached. Let me confirm ties, empty clusters and k larger than n."
2. Write the shapes as comments before any code: X is (n, d), C is (k, d), the difference is (n, k, d) and the distances are (n, k).
3. "For the update I scatter rows with `np.add.at` and count with `bincount`. An empty cluster moves to the farthest point, so I never divide by zero."
4. "I stop when the labels repeat, because the centroids depend only on the labels. A movement threshold also works, but it depends on the scale of the data."
5. Test by hand on 0, 2, 10, 12 with the start 0 and 2. The first round gives 0 and 8, and the second gives 1 and 11.
6. "One round costs n times k times d. If memory is tight, I use the expanded square or process the points in chunks. The result is a local optimum, so I would add k-means++ and a few restarts."
