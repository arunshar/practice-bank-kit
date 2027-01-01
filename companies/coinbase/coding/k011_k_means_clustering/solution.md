# k011: Solution

**Clarifying questions:**

- Do you give me the starting centers, or do I choose them? I accept both, and I choose random input points by default.
- What does the provided function compute, and does it return the distance or its square? I assume plain Euclidean distance. The mean step is right for that case, and I square the value where I need the cost.
- Does the function take one pair of points, or does it accept whole arrays? I assume one pair.
- When do I stop? I stop when no label changes or when a step limit is reached.
- What should happen to a cluster with no points? I keep its old center unless you prefer to move it.
- Which center wins a tie? I use the lower index, so the result is repeatable.
- Can I use NumPy? I write plain Python here and can vectorize it later.

**Brute force:** The goal behind k-means is to choose labels that minimize the cost, which is the sum of squared distances from each point to the mean of its cluster. Trying every labeling finds the true minimum. There are $k^n$ labelings and each costs $O(nd)$, so the total is $O(k^n \cdot nd)$ time and $O(n + kd)$ space. This works only for about ten points. The tests use it as a check on tiny inputs.

**Optimal approach:** Lloyd's algorithm repeats two simple steps.

1. **Assign:** Give each point the label of its nearest center.
2. **Update:** Move each center to the mean of its points.

The key insight is that each step solves one half of the problem exactly while the other half is fixed. With fixed centers, the nearest center is the cheapest label for each point. With fixed labels, the mean is the cheapest center for each cluster. So neither step can raise the cost.

The mean fact has a short proof. Let a cluster have $m$ points $x_i$ with mean $\mu$. For any center $c$,

$$\sum_i \lVert x_i - c \rVert^2 = \sum_i \lVert x_i - \mu \rVert^2 + m \lVert c - \mu \rVert^2,$$

because the cross term $2(\mu - c) \cdot \sum_i (x_i - \mu)$ is zero. The last term is smallest at $c = \mu$.

The provided function is used only in the assign step and in the cost. The update step needs only sums and counts. The assign step compares distances, and squaring keeps the order of non-negative numbers. So the nearest center is the same whether the function returns the distance or its square. The cost does depend on this choice, because the mean minimizes the sum of squared distances.

**Why it is optimal:** Each half step is optimal, as shown above. The final answer is a point where neither half step helps, and it is not guaranteed to be the best clustering. Example 2 shows this: the run stops at cost 100, while example 1 reaches cost 4 on the same points. It is a known result, which I do not prove here, that finding the global minimum is NP-hard in general, even for $k = 2$ when $d$ can grow. That is why this heuristic is the expected answer. For the time per round, any method must read the $nd$ input numbers. The direct assign step computes all $nk$ distances. Methods that use the triangle inequality can skip many of them.

**Complexity:** Let $T$ be the number of rounds.

| Part | Time | Extra space |
|---|---|---|
| One assign step | $O(nkd)$ | $O(n)$ |
| One update step | $O(nd + kd)$ | $O(kd)$ |
| Whole run | $O(Tnkd)$ | $O(n + kd)$ |
| k-means++ start | $O(nkd)$ | $O(n + kd)$ |
| Farthest rule, when a cluster is empty | adds $O(nd + n \log n)$ per round | $O(n)$ |
| One k-medoids round | $O(nkd + n^2 d)$ | $O(n + k)$ |
| $R$ restarts | $O(RTnkd)$ | $O(n + kd)$ |
| One mini-batch step with $b$ points | $O(bkd)$ | $O(b + kd)$ |

In one local run, a single round with 10,000 points, 10 centers and 8 dimensions took about 0.19 s with the provided function written in plain Python. It took about 0.06 s with `math.dist`.

The table counts one call of the provided function as $O(d)$.

**Variants:**

1. **Empty cluster moves to the farthest point:** An empty center has no points, so moving it does not change the current cost. The chosen point has a positive distance to its own center. In the next assign step it has a center at distance 0, so the cost falls. In exact arithmetic, when the run converges with this rule, a cluster is empty only if the data has fewer than $k$ different values. A sort is simple here, and a heap would also work because only a few points are needed.
2. **Better starting centers:** k-means++ spreads the start out. I keep one array with the squared distance from each point to its nearest chosen center. After each choice I take the minimum with the distance to the new center, so I never recompute old distances. To draw a point, I pick a random number between 0 and the total weight, and I walk through the running sum. On the points of example 1, a uniform start picks a bad pair with probability $1/3$. With k-means++ the probability is $4/(4 + 100 + 104) = 1/52$. A known result bounds the expected cost of the start by $8(\ln k + 2)$ times the minimum.
3. **Restarts:** Runs from different starts can stop at different costs. I keep the cheapest one. Costs are comparable only for the same data and the same $k$.
4. **Mini-batch updates:** Moving a center by $1/\text{count}$ toward each point keeps it equal to the running mean of the points it has received. A full batch with zero counts therefore gives exactly one Lloyd update for the non-empty clusters. The tests check this with fractions. Each step is cheap, but the final cost is usually a little higher than with full passes, and there is no exact stopping test.
5. **The provided distance is not Euclidean:** The mean can now be the wrong center, and for some data a mean does not exist at all. K-medoids only calls `distance` on pairs of input points, so the method works with any such function. My code still accepts only rows of finite numbers. For data such as words, I pass rows like `(0,)` and `(1,)`, and `distance` uses these numbers to look up the words. With fixed labels, the best member is chosen by trying all of them. The current medoid stays on a tie, so each change strictly lowers the cost. In exact arithmetic the run therefore stops. The price is about $n^2$ calls per round in the worst case, because trying every member of a cluster of size $m$ takes $m^2$ calls. The answer is still only a local one. One test has a start that stops at cost 15, while another start reaches cost 3.

**Follow-ups:**

1. **Why it stops:** Write $W(L)$ for the cost of the labels $L$ with the best centers for them. One round gives $W(L_{new}) \le W(L_{old})$. Suppose a round changes some labels and the cost stays equal. Then each changed point moved between two centers at equal distance, and the tie rule moved it to a lower index. So the sum of all labels fell. The pair (cost, sum of labels) therefore gets strictly smaller in dictionary order whenever a label changes. No labeling can come back, and there are at most $k^n$ of them, so the run ends. An empty center adds nothing to the cost, so both empty-cluster rules fit this proof. The proof assumes exact arithmetic. Float rounding can break it. With three points at 0.1, `k = 2` and the farthest rule, the float mean is 0.10000000000000002. The empty center then moves to 0.1, all labels switch, and this repeats without end. `Fraction` values converge at once. So I keep `max_steps` as a guard. Known worst cases need exponentially many rounds, although common data usually needs few.
2. **Best clustering:** No, it finds a fixed point that depends on the start. I use k-means++ with several restarts and keep the lowest cost. In one dimension an exact answer is practical: some best clustering uses contiguous blocks of the sorted points, so dynamic programming with prefix sums takes $O(kn^2)$ time.
3. **Choosing k:** The minimum cost never rises when $k$ grows, and it reaches 0 at $k = n$. The lowest cost therefore cannot choose $k$. I plot cost against $k$ and look for the point where the gain gets small. I also compare silhouette scores, which measure how much closer a point is to its own cluster than to the next one. I check that the clusters stay similar across random subsamples. If the clusters feed a later task, I choose the $k$ that works best on that task's validation data.
5. **NumPy version:** I replace the loops with array operations. It cannot use a function that takes one pair, so it computes squared Euclidean distances itself. I compared this sketch with `kmeans` on 300 random float inputs, and the labels and centers agreed.

   ```python
   import numpy as np

   def kmeans_np(x, centers, max_steps=100):
       x = np.asarray(x, dtype=float)
       centers = np.array(centers, dtype=float)
       k = len(centers)

       def assign(c):
           gaps = x[:, None, :] - c[None, :, :]           # shape (n, k, d)
           return (gaps ** 2).sum(axis=2).argmin(axis=1)  # the first minimum wins a tie

       labels = assign(centers)
       for _ in range(max_steps):
           sums = np.zeros_like(centers)
           np.add.at(sums, labels, x)
           counts = np.bincount(labels, minlength=k)
           used = counts > 0
           centers[used] = sums[used] / counts[used, None]  # empty clusters keep their center
           new_labels = assign(centers)
           if np.array_equal(new_labels, labels):
               break
           labels = new_labels
       return centers, labels
   ```

   The array `gaps` needs $O(nkd)$ memory. For large inputs I process the points in blocks. Another option is $\lVert x \rVert^2 - 2x \cdot c + \lVert c \rVert^2$, which needs only an $n \times k$ matrix. That form can lose precision and give small negative values, so I clip it at 0.
6. **Many machines:** Each round needs only $k$ sums, $k$ counts and one count of changed labels.
   - I send the centers to all workers. Each worker labels its own points and returns its partial sums and counts. A reducer adds them and divides.
   - The traffic is $O(kd)$ per worker and round, and it does not depend on $n$.
   - I average the sums and never the partial means, because workers can hold different numbers of points.
   - k-means++ needs $k$ passes over the data. The k-means|| method samples many candidates in a few passes and then clusters the candidates.
   - Mini-batches reduce the work further when a small loss in cost is acceptable.
7. **A different provided function:** The code still runs, but it is no longer correct, because the update step must match the distance.
   - Take the points 0, 0 and 10 in one cluster with Manhattan distance. The center 0 has total distance 10, and the mean $10/3$ has total distance $40/3$. So the mean step made the result worse.
   - For Manhattan distance the best center is the median in each coordinate, which gives k-medians.
   - For cosine distance I scale the points to length 1, and I scale each mean back to length 1. This is spherical k-means, and it needs a rule for zero vectors and for a mean of zero.
   - For an arbitrary function I use k-medoids, which is variant 5.
   - Keeping the mean with another distance can raise the cost, so the proof that the run stops no longer holds. `max_steps` still ends the loop.
8. **Testing with randomness:** I separate the random start from the fixed procedure. With given centers I compare against hand examples and a slow second version in exact fractions. For any start I check facts that must hold:
   - the cost never rises from one round to the next
   - every used center is the mean of its points at convergence
   - every point has its nearest center
   - the cost is never below the brute-force minimum on tiny inputs

   For k-means++ I check the frequency of each pair of centers against the exact probability. I also pass a fake distance function that records its arguments.
9. **Cost of the provided function:** Each assign step makes $nk$ calls, so a run with $T$ rounds makes $(T + 1)nk$ calls plus $n$ for the final cost. A Python call per pair is slow. I would ask for a version that takes arrays, or I would ask to replace it with the NumPy form in follow-up 5. If the function obeys the triangle inequality, I can skip calls. When $\text{dist}(c, c') \ge 2 \, \text{dist}(x, c)$, the center $c'$ cannot be nearer to $x$ than $c$. This needs the plain distance, because squared distance does not obey the triangle inequality. Caching helps k-medoids, because its pairs repeat, but it does not help k-means, because the centers move.

**Pitfalls:**

- **Squared or not:** If the function already returns a square, the labels stay right, but the cost and the k-means++ weights become fourth powers. Example 2 would then report 2500 where 100 is correct.
- **Trusting the function blindly:** A NaN loses every comparison, so a point would get a wrong label without any error. The code checks each returned value.
- **Empty cluster:** Dividing by a count of 0 crashes in pure Python and gives NaN in NumPy. State your rule before you code it.
- **Mixed state:** Compute all labels with the old centers, and then move all centers. Do not move a center while you are still labeling.
- **Labels that do not match the centers:** If the loop ends right after an update, the labels belong to the old centers. The code labels again inside each round, so they match at every exit.
- **Stopping on exact center equality:** Comparing float centers with `==` is fragile. Comparing integer labels is simple. A tolerance on the center movement is another common choice.
- **Float ties:** The point 0.2 is equally far from 0.1 and 0.3 on paper. In floats, `0.3 - 0.2` is slightly smaller than `0.2 - 0.1`, so the point gets label 1. With `Fraction` values it gets label 0.
- **Negative labels:** A label of -1 would silently add a point to the last cluster. The code raises `ValueError`.
- **Weights in k-means++:** The weight is the squared distance to the nearest chosen center. Using the plain distance, or the distance to the last center only, gives a different method.
- **Shared rows:** `[[0] * d] * k` creates one row that is shared `k` times. Use a list comprehension.

**How to say it in the interview:**

1. "I will confirm the details first: your function returns plain Euclidean distance for one pair, random input points as the start, the lower index on a tie, and an empty cluster keeps its center."
2. "The algorithm repeats two steps. I give each point its nearest center, and then I move each center to the mean of its points."
3. "Each step cannot raise the cost, because the nearest center is best for fixed centers and the mean is best for fixed labels. So the run settles, and I add a step limit for safety."
4. "I will write three small functions: assign, update and the main loop. Only assign calls your distance function. Each round makes $nk$ calls, so it costs $O(nkd)$."
5. "I will trace four corners of a rectangle. A good start gives cost 4, and a bad start stops at cost 100. So the result is only a local answer, and I would use k-means++ with a few restarts."
6. "I would test a tie, an empty cluster, repeated points, `k` equal to `n`, and the fact that the cost never rises."
