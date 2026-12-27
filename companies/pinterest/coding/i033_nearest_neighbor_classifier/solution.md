# i033 solution: K-nearest neighbors by hand

**Clarifying questions:**

- Is the target a class label or a number? I assume a class label.
- Which distance should I use? I assume Euclidean.
- What happens when two points tie for the last neighbor place, or when two labels tie in the vote? I use the smaller training index, and then the tied label with the nearest point.
- Can $k$ exceed the number of training points? I raise an error.
- Is NumPy allowed for this problem? The rule differs between sittings, so I read the instructions first.
- Are the features already on the same scale? If not, I standardize them with training statistics.

**Brute force:** For each query, compute all $n$ distances, sort them, keep the first $k$ and count labels. This takes $O(nd + n \log n)$ time per query and $O(n)$ extra space. It is correct and short, so it is a good first submission in a timed assessment.

**Optimal approach:** The key insight is that we never need the full order of the points. We only need the $k$ smallest distances. A heap that holds the best $k$ pairs seen so far is enough, because a new point matters only when it beats the worst pair in the heap. `heapq.nsmallest(k, pairs)` does this.

1. Compute the squared distance from the query to each training point. The square root is increasing, so leaving it out does not change the order.
2. Feed the pairs `(squared distance, training index)` to `heapq.nsmallest`. Python compares tuples by distance first and index second, which is the stated tie rule.
3. Count the labels of the $k$ neighbors, and find the top count.
4. Walk the neighbors from nearest to farthest, and return the first label that has the top count. This settles vote ties.

Training only stores the data, so all the work happens at prediction time.

**Why it is optimal:** Any correct method that receives raw points with no earlier processing must read all the training coordinates in the worst case. Here is the argument for one query and $k = 1$. Put the query at the origin, and give every training point the coordinates $(1, 1, \dots, 1)$. Point 0 has label A, and all the others have label B. Every distance ties, so index 0 wins and the answer is A. Suppose that a method skips one coordinate of some point $i > 0$. Changing that coordinate to 0 makes point $i$ strictly nearest, so the answer becomes B. The method cannot see the change, so it is wrong on one of the two inputs. It must therefore read at least $(n-1)d$ numbers, which gives an $\Omega(nd)$ bound.

The heap version costs $O(nd + n \log k)$. It matches the bound when $\log k = O(d)$. Quickselect removes the $\log k$ factor and gives $O(nd + n)$ expected time per query, plus $O(k \log k)$ to order the neighbors for the vote tie rule. I keep the heap, because it is shorter and computing the distances usually dominates.

**Complexity:** Let $q$ be the number of queries. Prediction takes $O(q(nd + n \log k))$ time in the worst case. It uses $O(k)$ working space per query beyond the output. Input checks add $O((n + q)d)$ time.

**Variants:**

1. **Class form:** `fit` validates and copies the data, and `predict` calls the same function. The copy protects the model when the caller later edits the training list.
2. **Other distances:** Only the distance function changes. Cosine distance ignores vector length, so it suits embeddings. I divide by the norms, and I round to 12 decimals because floating-point error can separate parallel vectors that should tie.
3. **Weighted vote:** Here the real distance is needed, so the Euclidean case takes the square root for the $k$ neighbors. A zero distance would divide by zero, so exact matches vote alone.
4. **Class shares:** Divide each label count by $k$. With $k = 3$ the only possible values are 0, 1/3, 2/3 and 1, so these are coarse probability estimates.
5. **Regression:** Replace the vote with the mean target. The prediction stays between the smallest and largest training target, so this method does not extrapolate.
6. **Feature scaling:** Compute the mean and the deviation from the training data only, and apply them to both sets. Using query statistics would leak information from the test data.
7. **Choose k:** This is leave-one-out validation. One ranked list per point serves every candidate, because each candidate uses a prefix of that list. The cost is $O(n^2 d + n^2 \log K + n \sum k)$, where $K$ is the largest candidate and the sum runs over the distinct candidates.

**Follow-ups:**

1. **Costs and memory:** Training is $O(nd)$, because it copies and checks the data. Prediction is $O(nd + n \log k)$ per query. The model must keep all $nd$ training numbers in memory. This is the reverse of a linear model, which trains slowly and predicts in $O(d)$.
2. **Bias, variance and k:** A small $k$ follows single points, so it has low bias and high variance. A large $k$ averages over a wide area, so it has high bias and low variance. At $k = n$ the unweighted vote returns the most common training label (or, on a tie, the tied label nearest to the query). I choose $k$ by cross-validation on the metric that matters. An odd $k$ avoids tied votes with two classes, but it does not prevent ties with three or more.
3. **Scaling:** The distance adds up squared differences over features, so a feature with a large range dominates. For example, income in dollars would hide age in years. Standardizing puts the features on a comparable scale. The test file has a case where scaling changes the prediction.
4. **Many features:** In high dimensions, under common assumptions such as independent features, the nearest and farthest points end up at similar distances. The neighbors then carry little information. I would remove weak features, reduce the dimension with PCA, or use a learned embedding in which distance has meaning.
5. **Very large data:** A k-d tree can skip whole regions in low dimensions, but its worst case is still a full scan, and it loses its advantage as $d$ grows. For embeddings I would use an approximate index such as HNSW or an inverted file with product quantization. I would split the index across machines, ask each shard for its top $k$, and merge the lists. The merge is exact when each shard is exact, because every global neighbor is in the top $k$ of its own shard. I would measure recall@$k$ against exact search on a sample, and tune the index for the latency target.
6. **Class imbalance:** The common class fills the neighborhood by its numbers alone. I would weight votes by inverse class frequency or by distance, or resample the training data. I would report per-class recall or the area under the precision-recall curve, because accuracy hides the problem.
7. **NumPy version:** Broadcasting replaces the two inner loops. I ran this code against `solution.py` on 300 random integer cases, and the results matched.

```python
import numpy as np

def knn_predict_numpy(train_x, train_y, queries, k):
    x = np.asarray(train_x, dtype=float)              # (n, d)
    q = np.asarray(queries, dtype=float)              # (m, d)
    diff = q[:, None, :] - x[None, :, :]              # (m, n, d)
    dist = (diff ** 2).sum(axis=2)                    # (m, n)
    order = np.argsort(dist, axis=1, kind="stable")[:, :k]  # ties: smaller index
    result = []
    for row in order:
        near = [train_y[i] for i in row]
        top = max(near.count(label) for label in near)
        result.append(next(label for label in near if near.count(label) == top))
    return result
```

The `diff` array needs $O(mnd)$ memory, so I would process the queries in batches. The identity $\lVert q - x \rVert^2 = \lVert q \rVert^2 - 2\, q \cdot x + \lVert x \rVert^2$ avoids that array, but rounding can make a result slightly negative or break an exact tie. `np.argpartition` is faster than a full sort, but it does not promise any order among ties.

**Pitfalls:**

- `Counter(labels).most_common(1)` breaks ties by first insertion in Python 3.7 and later. It matches my rule only when the labels go in from nearest to farthest. The explicit walk makes the rule visible.
- Sorting `(distance, label)` pairs breaks distance ties by label. It also fails when labels cannot be compared, so I pair the distance with the index.
- Using the squared distance is safe for ranking. It gives wrong weights in the weighted vote.
- When you score a point that is in the training set, leave it out. Otherwise $k = 1$ looks perfect whenever no two points are identical.
- Scaling must use training statistics only.
- `zip` silently cuts the longer point, so a dimension mismatch needs its own check.
- Labels are values and never positions. A label of $-1$ used as an index into a list of counts would update the last entry.

**How to say it in the interview:**

1. "KNN has no real training step. I store the data, and I do the work when a query arrives."
2. "I will confirm three rules first: the distance, the tie rules, and what happens when $k$ is larger than the data."
3. "For each query I compute squared Euclidean distances. I skip the square root because it does not change the order."
4. "I keep the $k$ smallest pairs of distance and index with a heap. This costs $O(nd + n \log k)$ per query, and the index settles ties."
5. "I count the labels, and a tied vote goes to the label with the nearest point. I will test one normal case, one distance tie and one vote tie."
6. "In practice I would standardize the features, pick $k$ by cross-validation, and move to an approximate index when the data gets large."
