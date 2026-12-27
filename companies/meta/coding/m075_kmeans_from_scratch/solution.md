# m075 solution: Implement k-means clustering without provided tests

**Clarifying questions:**

- Can I use NumPy, or should I write the loops?
- Is the distance squared Euclidean? The mean update depends on it.
- How should I pick the starting centers, and do you want a fixed seed?
- What should happen when a center loses all of its points?
- When should I stop: on unchanged centers, on a small move, or after a fixed number of iterations?
- Roughly how large are `n`, `k` and `d`?

The report says that no tests were given. Agreeing on these answers also gives you the first test cases.

**Brute force:** Try every way to label $n$ points with $k$ labels, use the mean of each group as its center, and keep the cheapest labeling. This finds the true optimum in $O(k^n \cdot nd)$ time. It is only useful for about ten points, but it is a good check for the real code, and the tests use it that way.

**Optimal approach:** The cost depends on two sets of unknowns, the labels and the centers. Solving for both together is hard, but each one is easy when the other is fixed.

1. Pick $k$ starting centers from the points.
2. Fix the centers. The best label for a point is its nearest center.
3. Fix the labels. The best center for a group is its mean.
4. Repeat steps 2 and 3 until no center moves.

The key insight is that both steps minimize the same cost, so the cost can never rise. This method is Lloyd's algorithm.

The mean is the best center because, for a group with mean $\mu$ and any point $c$,

$$\sum_i \lVert x_i - c \rVert^2 = \sum_i \lVert x_i - \mu \rVert^2 + m \lVert \mu - c \rVert^2,$$

where $m$ is the group size. The cross term is zero because the deviations from the mean add up to zero. The last term is smallest at $c = \mu$.

**Why it is optimal:** Each step is optimal for its half of the problem, by the argument above. The loop as a whole finds a clustering that neither step can improve, and that clustering can be worse than the global best. The rectangle in question.md proves this: one start ends at cost 4 and another ends at cost 36. Finding the global optimum is known to be NP-hard in general, even for $k = 2$ when the dimension is part of the input. I cite that result and do not prove it here. So the practical goal is a good local optimum from a good start, plus restarts.

**Complexity:** Let $T$ be the number of iterations.

| Part | Time | Extra space |
|---|---|---|
| Label all points | $O(nkd)$ | $O(n)$ |
| Recompute the centers | $O(nd + kd)$ | $O(nd + kd)$, because the code groups the rows |
| Repair of empty centers, when needed | $O(nd + n \log n)$ | $O(n)$ |
| Uniform start | $O(nd)$ with validation | $O(nd)$ for the copy |
| Spread start | $O(nkd)$ | $O(n)$ |
| Full run | $O(T(nkd + n \log n))$ | $O(nd + kd)$ |

The $n \log n$ term appears only in iterations with an empty center. Running sums per center would cut the update to $O(kd)$ extra space. I group the rows because `math.fsum` then gives an accurate mean.

**Variants:**

- **Spread start:** This is k-means++ seeding. A point far from all chosen centers has a high chance of being next, so separate groups usually get their own center. I keep `nearest[i]`, the squared distance to the closest chosen center, and update it once per new center. The expected cost of the seeding is known to be at most $8(\ln k + 2)$ times the optimum. That is a published result, and I do not prove it here.
- **Several runs:** Each run is independent, so I keep the lowest cost. More runs with the same seed cannot make the result worse, because the first runs are the same.

**Follow-ups:**

1. **Does it stop, and is the answer the best one?** It stops in exact arithmetic with tolerance 0. After an update, the cost is fixed by how the points are grouped. If any center moves in an iteration, then the cost strictly fell: either a group's center moved to its true mean, or a point at a positive distance got its own center. There are finitely many groupings and the cost never returns to an old value, so the loop ends. In floating point, rounding could break this argument, so the cap stays in the code. The answer is a local optimum only.
2. **Which tests come first?** I write them in this order.
   - I start with a hand-computed case with two clear groups, because it checks the whole loop.
   - Next I test the edges: `k = 1` gives the mean, `k = n` gives cost 0, and all-equal points must not crash.
   - Then I test the rules that I chose: a distance tie, an empty center and the stopping rule.
   - After that I check properties on random data. The cost never rises with more iterations, every label is the nearest center, and every center is the mean of its points.
   - Last, I compare tiny inputs with the brute force. One run must not beat it, and many restarts should reach it.
3. **How do you choose `k`?** The best cost never rises when `k` grows, so the lowest cost cannot choose `k`. I would plot the cost against `k` and look for the bend, compare silhouette scores, and check whether the groups are stable across seeds. When the clusters feed another task, I would choose `k` by the metric of that task.
4. **Array version:** Compute the $n \times k$ distance matrix with $\lVert x \rVert^2 + \lVert c \rVert^2 - 2x \cdot c$, take the argmin per row, and add the rows into their centers. The matrix needs $O(nk)$ memory, so I would process the points in blocks. The formula subtracts large numbers, so small distances lose accuracy and can become slightly negative. Clip at zero, or subtract the data mean first. The code is below.
5. **A billion points:** Each worker holds a shard. The driver sends out the centers, and each worker returns a sum vector and a count per center. Adding those up gives the exact new centers, so one iteration sends only $O(kd)$ numbers per worker. Seeding can run on a sample, or with a parallel version that draws many candidates per pass. Mini-batch updates use fewer distance computations, and they usually end at a slightly higher cost.
6. **Other distances:** The mean is the minimizer for squared Euclidean distance. With Manhattan distance the best center is the median of each coordinate, which gives k-medians. For cosine similarity, scale the points to unit length and scale each mean back to unit length, which gives spherical k-means. For an arbitrary distance, use k-medoids, where each center is one of the points. Changing only the labeling step breaks the proof that the cost falls.
7. **When is it the wrong model?** The method prefers compact groups of similar spread. It does badly on long or curved groups, on groups with very different sizes, and with strong outliers. Features on different scales also distort it, so standardize them first when that makes sense. A Gaussian mixture handles different shapes and gives soft labels, and a density method such as DBSCAN handles curved groups and noise.

I ran this NumPy version on the two-squares example, and it gave the centers and labels in question.md. It leaves an empty center in place and has no input checks.

```python
import numpy as np

def lloyd(points, centers, max_iterations=100):
    x = np.asarray(points, dtype=float)      # (n, d)
    c = np.array(centers, dtype=float)       # (k, d)

    def nearest(c):
        squared = (x * x).sum(1)[:, None] + (c * c).sum(1) - 2 * x @ c.T   # (n, k)
        return squared.argmin(axis=1)        # the first minimum wins a tie

    for _ in range(max_iterations):
        labels = nearest(c)
        sums = np.zeros_like(c)
        np.add.at(sums, labels, x)           # adds repeated labels correctly
        counts = np.bincount(labels, minlength=len(c))
        moved = np.where(counts[:, None] > 0, sums / np.maximum(counts, 1)[:, None], c)
        settled = np.array_equal(moved, c)
        c = moved
        if settled:
            break
    return c, nearest(c)
```

**Pitfalls:**

- A center with no points causes a division by zero. Decide the rule before you write the mean.
- Labels computed before the last update can disagree with the returned centers. I label once more at the end.
- Stopping on unchanged labels and stopping on unchanged centers can give iteration counts that differ. Pick one test and state it. I test the centers, which also works with a tolerance.
- `sums[labels] += x` in NumPy keeps only one row for each repeated label. Use `np.add.at` instead.
- The spread start uses squared distances as weights. Plain distances give a different distribution, and only a test of the frequencies shows it.
- Drawing starting centers with replacement can pick the same position twice.
- Three copies of 0.1 do not sum to exactly 0.3, so a simple mean of equal values can miss the value. The code returns equal values unchanged, and this keeps groups of duplicates stable.
- Comparing cluster numbers with expected labels fails when the numbering differs. Compare the grouping.

**How to say it in the interview:**

1. "I will minimize the sum of squared distances to the centers. Let me confirm the distance, the starting rule, the empty-center rule and the stopping rule."
2. "With centers fixed, the nearest center is best. With labels fixed, the mean is best. So I alternate the two steps, and the cost never rises."
3. "I will write three small functions for labeling, updating and cost, and then the loop. I can test each function alone."
4. "One iteration costs $O(nkd)$. The result is a local optimum, so I will add spread seeding and restarts."
5. "There are no tests, so I start with two clear groups by hand. Then I test ties, an empty center and `k = n`, and I check on random data that the cost never rises."
6. "The round also has an attention question, so I will finish a correct simple version first. Then I can talk about array code and scaling."
