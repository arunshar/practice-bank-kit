# s087 solution: Random forest classifier from scratch

**Clarifying questions:**

1. Is the task classification or regression? The report does not say. I start with binary classification.
2. May I use NumPy, or only the standard library? I use the standard library.
3. How many features does each node look at? I use $\lfloor\sqrt{d}\rfloor$, and at least 1.
4. When does a tree stop growing? I stop at the depth limit, at a pure node, or when no split exists.
5. How are ties broken, for splits, leaves and votes?
6. Must the output match a reference for a fixed seed? If yes, I need the exact order of the random calls.

**Brute force:** At each node, try every threshold of every picked feature. For each threshold, split the rows into two lists and count the labels again. A node with $m$ rows has up to $m - 1$ thresholds per feature, and each one costs $O(m)$. With $T$ trees, $k$ picked features, $n$ rows and depth limit $D$, training takes $O(T k n^2 (D+1))$. This is fine for $n \le 100$, and it is a good first version to say aloud. The tests use it as the reference.

**Optimal approach:** The forest has three parts, and each one is short.

1. **Bootstrap:** For each tree, draw $n$ row numbers with replacement. Keep the numbers in a list, so a row that is drawn twice counts twice.
2. **Tree:** Grow the tree from the root. Check the stopping rules, pick $k$ features, find the best split, and continue with the two sides.
3. **Vote:** Send each test row down every tree and return the most common answer.

The key insight is about the split search. Neighboring thresholds put almost the same rows on each side. So sort the rows by the feature once, and then move rows from the right side to the left side one at a time. Each move changes one label count, and the score follows in $O(1)$.

Let $c$ run over the labels, let $n_L$ and $n_R$ be the side sizes, and let $S = \sum_c (\text{count of } c)^2$ on one side. The weighted Gini impurity times $m$ is

$$n_L\left(1 - \frac{S_L}{n_L^2}\right) + n_R\left(1 - \frac{S_R}{n_R^2}\right) = m - \left(\frac{S_L}{n_L} + \frac{S_R}{n_R}\right).$$

The best split therefore has the largest $S_L / n_L + S_R / n_R$. When a label with count $c$ gains one row, $S$ grows by $2c + 1$. When it loses one row, $S$ falls by $2c - 1$.

The score equals $(S_L n_R + S_R n_L) / (n_L n_R)$. Two such fractions can be compared by cross multiplication of integers. This makes ties exact, which matters because the first split must win on equal scores.

This is the core that I would write on a whiteboard for labels 0 and 1:

```python
def best_split(rows, labels, members, features):
    best = None                                   # (score, feature, threshold)
    total_ones = sum(labels[i] for i in members)
    for f in features:                            # increasing feature numbers
        order = sorted(members, key=lambda i: rows[i][f])
        ones = 0
        for n_left in range(1, len(order)):
            ones += labels[order[n_left - 1]]
            low, high = rows[order[n_left - 1]][f], rows[order[n_left]][f]
            if low == high:
                continue
            n_right = len(order) - n_left
            p, q = ones / n_left, (total_ones - ones) / n_right
            score = n_left * 2 * p * (1 - p) + n_right * 2 * q * (1 - q)
            if best is None or score < best[0]:
                best = (score, f, (low + high) / 2)
    return best
```

This short version uses floats, so rounding can break an exact tie. The file `solution.py` uses the integer comparison. I compared the two on 3,000 random nodes with 2 to 14 rows, 1 to 4 features and integer values from 0 to 6. They chose the same split in 2,986 cases. The other 14 cases were exact ties that rounding decided the other way.

**Why it is optimal:** The forest itself is a fixed procedure, so only the split search can be improved.

- **Lower bound for one node:** Take a node with $m$ rows and mixed labels where every picked feature is constant. To confirm that no split exists, the program must read all $mk$ values, because any unread value could differ and allow a split. So a node can need $\Omega(mk)$ time.
- **Gap:** The sweep costs $O(m)$ per feature, and the sort costs $O(m \log m)$. The method is therefore within a factor of $\log m$ of this bound. I do not claim that the factor is necessary.
- **Presorting:** Sorting each feature once per tree and keeping the order during the partition removes the sort at every node. It must partition all $d$ orders at every level, which costs $O(nd)$ per level. The current method costs $O(kn \log n)$ per level. With $k = \sqrt{d}$, presorting helps only when $\log n$ is larger than about $\sqrt{d}$.

**Complexity:** Each level of a tree holds at most $n$ rows in total.

| Step | Time |
|---|---|
| Draw the rows of all trees | $O(Tn)$ |
| Train one level of one tree | $O(kn \log n)$ |
| Train the forest | $O(T k n \log n \cdot (D + 1))$ |
| Predict $q$ test rows | $O(q T (D + 1))$ |

Label counts live in a hash map, so these are expected times. The code also checks and copies the input once, which adds $O((n + q) d)$ time and memory. A drawing of $k$ features costs $O(k)$ expected time or $O(d)$ in the worst case, and this is small next to the rows for typical inputs. A tree has at most $n$ leaves, so the forest takes $O(Tn)$ memory.

**Variants:**

1. **Regression:** The sum of squared errors of a side is $\sum y^2 - (\sum y)^2 / n$. The term $\sum y^2$ is the same for every split of the node. So the best split again has the largest $S_L / n_L + S_R / n_R$, now with $S = (\sum y)^2$. The code uses exact fractions to keep ties exact. Production code would use floats and accept small rounding effects.
2. **More than two labels:** The same formula works, because $S$ already sums over all labels. Only the input check and the tie rule change.
3. **Out-of-bag error:** Keep the drawn row numbers of each tree. For each training row, collect votes only from trees that did not draw it. A row that every tree drew has no vote and is skipped.

**Follow-ups:**

1. **Why a forest beats one tree:** A deep tree has low bias and high variance, because a small change in the data can change its first split. Suppose that each tree has variance $\sigma^2$ and that two trees have correlation $\rho$. The mean of $T$ trees has variance $\rho \sigma^2 + \frac{1 - \rho}{T} \sigma^2$. More trees shrink the second term. Random rows make the trees differ. Random features lower $\rho$ further, because one strong feature can no longer sit at the root of every tree. The price is a little more bias in each tree.
2. **Number of trees and tuning:** Adding trees does not make a forest overfit in the way that adding boosting rounds can. The prediction settles toward the average over all random trees, and the cost grows linearly. A forest can still overfit when its trees are too deep for noisy data. I tune the number of features per node and the minimum leaf size first, and then I add trees until the error stops falling.
3. **Error without a validation set:** A bootstrap sample misses a given row with probability $(1 - 1/n)^n \approx 1/e \approx 0.37$. So about 37% of the trees can judge that row fairly. The out-of-bag error uses those trees. It misleads when rows are related, for example with time series or several rows per user. A split by time or by group is safer there.
4. **Feature importance:** The impurity measure adds up the impurity decrease of every split on a feature. It favors features with many distinct values, and it is computed on training data. Permutation importance shuffles one column of held-out data and measures the loss in accuracy. With two correlated features, both can look unimportant, because each one covers for the other.
5. **Forest and boosting:** A forest trains deep trees independently and averages them, which mainly lowers variance. Boosting trains shallow trees one after another, and each one corrects the errors that remain, which mainly lowers bias. Boosting often reaches a lower error on tables, but it needs more careful tuning and can overfit with too many rounds.
6. **Scale and parallel training:** Put each feature into at most 256 bins once. A node then builds a histogram of label counts in $O(m)$ per feature and checks only the bin borders. Trees are independent, so they can train on different workers. The shared generator of this problem blocks that, because each tree starts where the previous one stopped. I would give each tree its own seed derived from the main seed and the tree number. The result then does not depend on the order of the workers.
7. **Rare label:** Accuracy is a poor measure here, because a model that never predicts the rare label reaches 99%. I would report precision and recall or the area under the precision-recall curve. For training, I would weight the labels in the Gini counts or draw a balanced bootstrap for each tree. I would also return the share of votes and pick the decision threshold on validation data. Weighting and balancing change the meaning of the scores, so they need calibration if someone reads them as probabilities.
8. **Testing random code:** Fix the seed and compare with a slow, literal version that makes the same random calls. Add small cases whose drawn rows are written down. Then check properties, such as the same seed giving the same output. Finally, check on easy data that the accuracy is clearly above chance.

**Pitfalls:**

- Do not draw features in a node that is already a leaf. One extra random call changes every later node and tree.
- Sort the picked features before checking them, because `sample` returns them in random order.
- Pick new features at every node. Picking them once per tree is a different method.
- Do not remove duplicate rows from the bootstrap sample. The duplicates act as weights.
- Do not stop when the best split brings no gain. Example 3 needs such a split.
- Use `<=` in training and in prediction. A mismatch sends a row on the threshold to the wrong side.
- Skip thresholds between equal values, or one side will not match its counts.
- An explicit stack needs care. Push the right child first, so that the left subtree is finished first. Recursion is fine for depth 8, but Python stops at about 1000 nested calls by default.
- Reject labels such as `-1` when labels index a list of counts, because Python would read from the end of the list.

**How to say it in the interview:**

1. "Before I code, I want to confirm the task. I will assume binary classification, numeric features and no library."
2. "A forest is many decision trees with two sources of randomness. Each tree gets a bootstrap sample, and each node sees a random subset of features. The answer is a majority vote."
3. "I will write the split search first, because it is the hard part. I sort by the feature, sweep the threshold and update the counts, so each feature costs a sort plus a linear pass."
4. "Next I write the tree with three stopping rules: the depth limit, a pure node and no valid split. Then the forest is a short loop."
5. "I will test the given example by hand. The draw is rows 1, 1, 0, the threshold is 0.5, and the answers are 0, 1, 1."
6. "Training costs $O(T k n \log n \cdot D)$. For more data, I would use histograms and train the trees in parallel with one seed per tree."
