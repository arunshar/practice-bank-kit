# k016: Decision tree from scratch, solution

**Clarifying questions:**

1. Which purity measure do you want? The source names information gain, so I start with entropy and pass the measure as a parameter.
2. Are the features numeric, categorical or mixed? I start with numeric features and two-way tests.
3. When should the tree stop? I stop at pure nodes and add a depth limit. I also ask about a minimum leaf size.
4. How are ties broken? I take the lowest feature, then the lowest threshold, and the smallest label in a leaf. The result is then the same on every run.
5. May I use NumPy? The source does not say. This version uses the standard library only.

**Brute force:** Try every feature and every threshold, and count the labels on both sides from the start each time. A node with $m$ rows has up to $d(m-1)$ thresholds, and each one costs $O(m)$. One node therefore costs $O(dm^2)$. The randomized tests use this method as the reference.

**Optimal approach:** The key insight is that neighboring thresholds differ by only a few rows.

1. A threshold matters only through the rows that it sends left. All thresholds between two neighboring distinct values give the same split, so one midpoint per gap is enough.
2. Sort the rows by one feature. Move them from the right side to the left side one at a time, and update the label counts in $O(1)$ per row.
3. When the next value differs from the current one, compute the gain from the counts. This costs $O(K)$ for $K$ labels. When the next value is equal, no threshold can separate the two rows, so skip this position.
4. Keep the split with the largest gain over all features. Send the rows left and right, and continue with each child.

The code works with $m$ times the entropy, because this form needs only integer counts and one logarithm for each count:

$$m H = m \log_2 m - \sum_k c_k \log_2 c_k.$$

The gain of a split is $(mH - m_L H_L - m_R H_R)/m$.

The code also avoids repeated sorting. It sorts the row numbers once per feature at the root. A child filters each sorted list, and a filtered sorted list is still sorted.

This short version fits into an interview. It sorts again in every node and uses recursion, so say both limits aloud:

```python
import math
from collections import Counter

def cost(counts, total):
    return total * math.log2(total) - math.fsum(c * math.log2(c) for c in counts.values() if c)

def best_split(rows, labels):
    total, everything = len(rows), Counter(labels)
    before, best = cost(everything, total), None
    for feature in range(len(rows[0])):
        order = sorted(range(total), key=lambda i: rows[i][feature])
        left, right = Counter(), Counter(everything)
        for n_left, (i, j) in enumerate(zip(order, order[1:]), start=1):
            left[labels[i]] += 1
            right[labels[i]] -= 1
            low, high = rows[i][feature], rows[j][feature]
            if low == high:
                continue
            gain = (before - cost(left, n_left) - cost(right, total - n_left)) / total
            if best is None or gain > best[0] + 1e-12:
                best = (gain, feature, (low + high) / 2)
    return best

def build(rows, labels, max_depth):
    counts = Counter(labels)
    label = min(counts, key=lambda k: (-counts[k], k))
    split = best_split(rows, labels) if len(counts) > 1 and max_depth > 0 else None
    if split is None:
        return label
    _, feature, threshold = split
    left = [i for i, row in enumerate(rows) if row[feature] <= threshold]
    right = [i for i, row in enumerate(rows) if row[feature] > threshold]
    children = [build([rows[i] for i in side], [labels[i] for i in side], max_depth - 1)
                for side in (left, right)]
    return (feature, threshold, *children)

def predict_one(tree, row):
    while isinstance(tree, tuple):
        feature, threshold, left, right = tree
        tree = left if row[feature] <= threshold else right
    return tree
```

**Why it is optimal:**

- **The split is exact:** Every threshold produces the same groups as one of the tested midpoints, or it leaves one side empty. The scan therefore misses no split, up to the stated tolerance of $10^{-12}$.
- **One split needs all the input:** Take a node with at least two rows where every feature is constant, so the answer is `None`. Changing any single entry makes a split possible. A correct method must therefore read all $dm$ entries, which gives a lower bound of $\Omega(dm)$. For a fixed $K$, the scan of a presorted node reaches this bound. The sort at the root adds a factor of $\log n$ once.
- **The tree is greedy:** Each node gets its best split, but the whole tree need not be the smallest one. Follow-up 3 covers this point.

**Complexity:** Let $D$ be the depth of the tree and $L$ the number of leaves. Hash map times are expected times.

| Step | Time | Memory |
|---|---|---|
| Sort each feature once | $O(dn \log n)$ | $O(dn)$ |
| Scan and filter all nodes on one level | $O(dnK)$ | $O(dn)$ |
| Train the full tree | $O(dn \log n + dnKD)$ | $O(dn + LK)$ |
| Predict one row | $O(d + D)$ | $O(d)$ |

The factor $K$ applies only at positions where the value changes. $D$ is close to $\log_2 n$ for a balanced tree with small leaves, and it can reach $n - 1$. The $O(d)$ part of a prediction is the input check. One run with $n = 1000$, $d = 20$ and random labels trained in about 0.3 seconds on a laptop.

**Variants:**

1. **Gini impurity:** Only the cost changes. It becomes $m - \sum_k c_k^2 / m$. In the example with seven values, entropy cuts off one pure row at 1.5, and Gini cuts at 2.5.
2. **Limits on the size:** `max_depth`, `min_samples_split` and `min_gain` are checks on a whole node. `min_samples_leaf` belongs inside the scan, because it can move the threshold. A check after the scan would reject the node even when another threshold is allowed.
3. **Class probabilities:** Each leaf keeps its label counts, and the shares follow from them. A small leaf gives extreme shares such as 0 and 1, so these numbers need smoothing or calibration before a business uses them.
4. **Categorical features:** After sorting, equal categories stand next to each other. Each block is one candidate for the left side, and the counters start again after each block. An unseen category fails every equality test, so it goes right.
5. **Feature importance:** Add the gain times the node size for each split, group by feature, and scale the sum to 1.
6. **Pruning with held-out rows:** Work from the leaves to the root. Compare the errors of the node as a leaf with the errors of its pruned subtree, and keep the leaf on a tie. The errors of the two children add up, so the best choice for a node follows from the best choices for its children. By induction, the result has the fewest held-out errors of all prunings, and it is the smallest such tree. The tests check this against a list of all prunings.

**Follow-ups:**

1. **Entropy or Gini:** The two curves have a similar shape, so the trees are often similar. Gini needs no logarithm and allows exact integer comparisons. I would treat the choice as a parameter and let validation decide. The depth and the leaf size usually matter more.
2. **Overfitting:** An unlimited tree fits the training rows perfectly when no equal rows conflict, so its training accuracy says little. I limit the depth and the leaf size, or I grow the tree and prune it. I choose these settings by cross-validation. The rows used for pruning cannot also give the final test score. A `min_gain` limit has a known weakness: it stops at once on Example 3, although the next split would solve the problem.
3. **Best possible tree:** The method is greedy, so it can miss a better tree. In a large data set shaped like Example 3, both useful features have a gain of 0 at the root. A noise feature with any positive gain is then picked first, and the tree can need many extra nodes. Finding a smallest optimal tree is NP-hard in general (Hyafil and Rivest, 1976). In practice, ensembles reduce the problem.
4. **Missing values:** Let each split learn a default side. Compute the gain with the missing rows on the left, then on the right, and store the better side. This doubles the scan and needs no imputation. Another choice is to fill in the median and add an "is missing" feature. Both must be fitted on the training data only.
5. **Many distinct values:** A feature such as a user id can split the rows into many tiny pure groups, so its gain looks large but does not generalize. Two-way tests reduce the effect, but such a feature still gets more chances to win. The gain ratio divides the gain by the entropy of the split sizes. I would also drop id columns and require a minimum leaf size.
6. **Rare class:** Accuracy hides the problem, because a model that never says "fraud" scores well. I would weight each row by class and replace the counts with sums of weights. I would then choose the probability threshold from the costs of the two errors, and report precision, recall and the precision-recall curve. Weights change the leaf shares, so the probabilities need calibration.
7. **100 million rows:** Exact sorting is slow and needs a lot of memory. I would place each feature into about 255 bins and count the labels per bin. A node then builds its histograms in $O(dm)$ and scans only the bins. One child's histogram equals the parent's minus the sibling's, so only the smaller child is counted. Workers can count their own rows, and the counts are added.
8. **Forest or boosting:** One tree is easy to read, but a small change in the data can change it a lot. A random forest averages many deep trees and lowers the variance. Boosting adds shallow trees that correct earlier errors, and it often gives better accuracy on tables at the price of more tuning. I keep one tree when a person must read the rule.
9. **Scaling and range:** Scaling is not needed. An increasing transformation keeps the order of the values, so the training rows are grouped in the same way. The midpoints can move, so a new row between two training values may change sides. For a query far outside the training range, moving further out changes nothing, so the tree cannot extrapolate.
10. **Importances:** They come from the training data, they favor features with many distinct values, and correlated features share or hide credit. Permutation importance on held-out rows is a better check, although correlated features affect it too. Neither one shows a cause.

**Pitfalls:**

- A cut between two equal values describes a split that no threshold can make.
- The mean of the two child entropies must be weighted by the child sizes.
- A count of 0 must be skipped, because `math.log2(0)` raises an error.
- Stopping at a gain of 0 breaks Example 3.
- Plain `>` on entropy gains lets rounding errors decide ties. The randomized tests fail when the tolerance is removed.
- The midpoint of two neighboring floats can round up to the higher value. The right child is then empty, and the split does nothing. The code falls back to the lower value.
- Labels are dictionary keys here. A list indexed by label would silently accept the label `-1`.
- A recursive version can pass Python's default limit of 1000 calls. Alternating labels on 1300 sorted values give a tree of depth 1299 with either measure, so the code uses its own stack.

**How to say it in the interview:**

1. "I will write four parts: impurity, the best split, the tree builder and predict. I use entropy, numeric features and tests of the form x at most t."
2. "The direct method recounts the labels for every threshold, which is quadratic in the node size. I sort by the feature and move one row at a time to the left, so the counts update in constant time."
3. "I only test a cut where the value changes. I use the midpoint as the threshold, and equal goes left in both training and prediction."
4. "A node stops when it is pure, when no split exists or when it reaches the depth limit. The leaf returns the most common label, and the smallest label wins a tie."
5. "I check it on a small table, then on XOR, where the first split has no gain, and then on equal rows with different labels."
6. "Training costs d n log n for the sort plus d n K per level. To control overfitting I would tune the depth and leaf size, or prune with held-out rows. For better accuracy I would move to a forest or to boosting."
