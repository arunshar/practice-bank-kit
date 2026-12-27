# i033: K-nearest neighbors by hand

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** PhD MLE intern | **Level:** Intern | **Round:** online assessment on CodeSignal, 75 minutes in this sitting | **Reported month:** Jun and Oct 2026 for the assessment as a whole (last asked 28 Oct 2026) | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Pinterest interview (Oct 2026). Only a one-line summary was available. It says that candidates write k-nearest neighbors by hand. The source gives no signature, no examples, no limits, no distance measure and no tie rule. I chose all of those details, and I wrote this entry from scratch.

**Sitting:** The PhD MLE intern sitting had six multiple-choice questions, one fill-in-the-blank question, one easy coding problem (i027), and two ML implementations. This task was one of the two. The other was a decision tree with bagging. The source advises practicing this task in about 10 minutes.

**Assessment rules (from the source):** The questions change between sittings, and time is short, so get each task working before you polish one. One person moved on without a full solution to every task. The webcam stays on. Books and a second monitor are not allowed, but paper notes are.

## Problem

You receive labeled training points and some unlabeled query points. Every point is a list of $d$ numbers. Predict a label for each query from the training points that lie closest to it. Do not call a machine learning library.

Write `knn_predict(train_points, train_labels, queries, k, metric="euclidean")`. For each query, do the following:

1. Measure the distance from the query to every training point. The default is the Euclidean distance, $\sqrt{\sum_j (a_j - b_j)^2}$.
2. Take the $k$ training points with the smallest distances. When two distances are equal, the point with the smaller training index ranks first.
3. Return the label that appears most often among those $k$ points. When several labels share the top count, return the one among them that owns the nearest point.

Return a list with one label per query, in query order. Labels can be any values that work as dictionary keys. Raise `ValueError` for invalid input.

## Examples

The source gives no examples. All of these are mine.

```text
train_points = [(1,1), (2,1), (1,2), (6,5), (7,6), (6,7)]
train_labels = ["A", "A", "A", "B", "B", "B"]
queries = [(2,2), (6,6)], k = 3          -> ["A", "B"]
```

| `train_points` | `train_labels` | `queries` | `k` | Result | Reason |
|---|---|---|---|---|---|
| `[(0,), (3,), (4,)]` | `["x", "y", "y"]` | `[(1,)]` | 1 | `["x"]` | The closest point is 0. |
| `[(0,), (3,), (4,)]` | `["x", "y", "y"]` | `[(1,)]` | 3 | `["y"]` | Label y wins by two votes to one. |
| `[(0,), (2,)]` | `["x", "y"]` | `[(1,)]` | 1 | `["x"]` | The distances are equal, so index 0 ranks first. |
| `[(0,), (4,)]` | `["x", "y"]` | `[(1,), (3,)]` | 2 | `["x", "y"]` | The vote is one to one, so the nearer label wins. |
| `[(1,), (2,), (3,), (4,), (5,)]` | `["c", "b", "a", "a", "b"]` | `[(0,)]` | 5 | `["b"]` | Labels a and b tie, and b has the nearer point. |
| `[(5,)]` | `["x"]` | `[]` | 1 | `[]` | There are no queries. |
| `[(5,)]` | `["x"]` | `[(5,)]` | 2 | `ValueError` | There are fewer than $k$ training points. |

## Constraints

- The source states no limits. I assume $n \le 10^4$ training points, $d \le 100$ features and up to 100 queries for the hand-written form.
- $1 \le k \le n$ and $d \ge 1$.
- All coordinates are finite numbers.
- The source says that the NumPy rule differs between sittings and problems. The main form here uses plain Python.

## Variants

The source lists no variants of this task. These are mine, and they cover the other ways in which the real prompt could be worded.

1. **Class form:** Write `KNNClassifier(k, metric="euclidean")` with `fit(points, labels)` and `predict(queries)`. `fit` copies the data and returns the object. Calling `predict` before `fit` raises `RuntimeError`.
2. **Other distances:** Support `metric="manhattan"`, which is $\sum_j |a_j - b_j|$, and `metric="cosine"`, which is $1 - \frac{a \cdot b}{\lVert a \rVert \lVert b \rVert}$.
3. **Weighted vote:** Write `knn_predict_weighted(...)` with the same arguments. Each neighbor votes with weight $1 / \text{distance}$, and the largest total wins.
4. **Class shares:** Write `knn_class_shares(...)`, which returns one dictionary per query. It maps every training label to its fraction of the $k$ neighbors.
5. **Regression:** Write `knn_regress(train_points, train_targets, queries, k, metric)`, which returns the mean target of the $k$ nearest points.
6. **Feature scaling:** Write `standardize(train_points, queries)`. It subtracts the training mean from each feature and divides by the training population standard deviation. It returns both rescaled lists.
7. **Choose k:** Write `choose_k(points, labels, candidates, metric)`. Label each point from all the other points, and return the candidate that gets the most points right.

My examples for the variants:

| Call | Result |
|---|---|
| `knn_predict([(3,3), (0,5)], ["a","b"], [(0,0)], 1, "euclidean")` | `["a"]` |
| `knn_predict([(3,3), (0,5)], ["a","b"], [(0,0)], 1, "manhattan")` | `["b"]` |
| `knn_predict([(10,0), (1,1)], ["a","b"], [(1,0)], 1, "cosine")` | `["a"]` |
| `knn_predict_weighted([(0,), (3,), (4,)], ["x","y","y"], [(1,)], 3)` | `["x"]` |
| `knn_class_shares([(0,), (3,), (4,)], ["x","y","y"], [(1,)], 3)` | `[{"x": 1/3, "y": 2/3}]` |
| `knn_regress([(0,), (1,), (10,)], [2, 4, 100], [(0.4,)], 2)` | `[3.0]` |
| `standardize([(0,100), (2,300)], [(1,200)])` | `([(-1,-1), (1,1)], [(0,0)])` |
| `choose_k([(0,), (1,), (2,), (3,), (4,)], ["a","a","b","a","a"], [1, 3])` | `3` |

## Follow-ups

The source lists none. These are mine.

1. What do training and prediction cost, and where is the memory spent?
2. How does $k$ change bias and variance, and how do you choose it?
3. Why does feature scaling matter here?
4. What goes wrong when there are many features?
5. How do you serve this over hundreds of millions of points?
6. What do you do when one class is much more common than the others?
7. How does the code change when NumPy is allowed?

## Assumptions

- **Task type:** The source does not say whether the task is classification or regression. I chose classification, because the page carries a classification tag. Regression is Variant 5.
- **Distance:** The source names no measure. I chose the Euclidean distance as the default.
- **Tie at the cutoff:** Equal distances rank by smaller training index, so the result does not depend on chance.
- **Tie in the vote:** The tied label that owns the nearest of the $k$ points wins. A label with fewer votes never wins, even when it owns the nearest point.
- **Zero distance:** A query that equals a training point is legal, and that point counts as a neighbor. In the weighted vote, if any of the $k$ neighbors is at distance zero, only those neighbors vote, with equal weight.
- **Tied weights:** Weighted totals are compared as floating-point sums. Equal totals go to the label with the nearest point.
- **Duplicate training points:** Each copy counts as its own neighbor.
- **Cosine:** A zero vector has no direction, so it raises `ValueError` when a distance to it is needed. The distance is rounded to 12 decimals, so that parallel vectors tie at zero.
- **Invalid input:** `ValueError` covers empty training data, a length mismatch, points with zero features or unequal lengths, a coordinate or target that is not finite, an unknown metric, and a $k$ that is not an integer from 1 to $n$. `True` is not accepted as a value of $k$.
- **Large k:** I raise an error when $k > n$. Using all $n$ points without a warning would hide a mistake.
- **Labels:** Negative numbers, zero, `None` and tuples are all valid labels. They are never used as list positions.
- **Coordinate size:** Squared differences are assumed to fit in a float, so they neither overflow nor shrink to zero. Integer inputs are compared exactly under the Euclidean and Manhattan distances.
- **Constant feature:** `standardize` only shifts a feature that has one value in the training data, because its deviation is zero.
- **Choosing k:** Each candidate must be an integer from 1 to $n - 1$, because the point being labeled is left out. Equal scores go to the smallest candidate.
