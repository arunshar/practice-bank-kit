# k016: Decision tree from scratch

**Kind:** coding. **Topic:** ML coding from scratch. **Roles:** MLE. **Level:** not stated. **Round:** ML coding. **Reported month:** May 2026. **Mentions:** 1. **Difficulty:** not stated.

**Source:** a reported Coinbase interview (May 2026). Only a title and three keywords were available: purity, information gain and predict. The same guide also tells MLE candidates to practice this task. The report behind this entry is also listed for a bagging classifier (k010), k-means (k011), the longest run of one character (k018), a neural network forward pass (k026) and multiple-choice questions on machine learning (k027). The source does not say whether all of them came in one round. The statement below is the standard form of the problem. The signatures, limits, examples, variants and follow-ups are a reconstruction for practice.

## Problem

You receive a training set with `n` rows. Each row has `d` numeric features and one class label. Write a decision tree classifier without a machine learning library.

Each inner node of the tree tests one feature with `row[feature] <= threshold`. A row that passes the test goes left, and any other row goes right. Each leaf gives one label.

**Purity:** A group of labels is pure when all its labels are equal. Let $p_k$ be the share of label $k$ in the group. The entropy of the group is $-\sum_k p_k \log_2 p_k$. It is 0 for a pure group, and it grows when the labels are mixed.

**Information gain:** The gain of a split is the entropy of the node minus the weighted mean entropy of its two children. The weight of a child is its share of the rows in the node.

Write these parts:

- `impurity(labels, criterion="entropy")` returns the entropy of a list of labels.
- `information_gain(groups, criterion="entropy")` returns the gain of splitting all the labels into the given groups.
- `best_split(rows, labels, criterion="entropy", min_samples_leaf=1, categorical=())` returns the split with the largest gain, or `None` when no split is allowed.
- `DecisionTreeClassifier(...)` has `fit(rows, labels)`, which returns the classifier itself, and `predict(rows)`, which returns one label per row.

The tree grows from the root. At each node it takes the split with the largest gain, and then it treats each child in the same way. It stops at a node when the node is pure, when no split is allowed, or when a limit is reached.

**Names that the tests read:**

- A `Split` has the fields `feature`, `value` (the threshold), `gain` and `categorical`.
- The trained classifier keeps its top node in `root`. Every node has the attributes `split`, `left`, `right` and `label`. A leaf has `split` set to `None`.
- `depth()` returns the largest number of tests on a path from the root to a leaf, and `leaf_count()` returns the number of leaves.

The extra parameters belong to the variants, so you can ignore them at first.

## Examples

The source shows no example. All of these were written for this bank.

**Example 1, purity and gain:**

| Labels | Entropy |
|---|---|
| `0, 0, 0, 0` | 0 |
| `0, 0, 1, 1` | 1 |
| `0, 0, 0, 1` | about 0.8113 |
| `a, b, c, d` | 2 |

Splitting `0, 0, 1, 1` into `[0, 0]` and `[1, 1]` has a gain of 1. Splitting it into `[0]` and `[0, 1, 1]` has a gain of about 0.3113.

**Example 2, a full tree:** Each row holds an amount and an account age in days.

| Amount | Age | Label |
|---|---|---|
| 10 | 30 | ok |
| 20 | 5 | ok |
| 80 | 40 | ok |
| 90 | 3 | review |
| 70 | 2 | review |
| 15 | 1 | ok |

`best_split` returns feature 0 with the threshold 45 and a gain of about 0.4591. Feature 1 with the threshold 4 has the same gain, and the lower feature number wins. The full tree is:

```text
amount <= 45 ?
  yes: ok
  no:  age <= 21.5 ?
         yes: review
         no:  ok
```

| Query | Output |
|---|---|
| `[45, 1]` | ok |
| `[45.5, 21.5]` | review |
| `[45.5, 22]` | ok |
| `[500, 0]` | review |

**Example 3, a split with no gain:** The rows are `[0, 0], [0, 1], [1, 0], [1, 1]`, and the labels are `0, 1, 1, 0`. Every first split has a gain of 0. The tree still splits, reaches depth 2 and predicts all four rows correctly.

**Example 4, rows that conflict:** The rows are `[1], [1], [1], [1], [2]`, and the labels are `1, 0, 0, 1, 1`. The left leaf holds two rows of each label, so the smaller label wins. `predict([[1], [2]])` returns `[0, 1]`.

## Constraints

The source gives no limits. These are practice limits.

- `1 <= n <= 1000` and `1 <= d <= 20`.
- Each numeric feature is a finite number.
- Labels are integers or strings. They can be negative, and they do not need to be `0` to `K - 1`.
- The tree can be about `n` levels deep.

## Variants

The source shows no variant. All of these were added for practice:

1. **Gini impurity:** With `criterion="gini"`, the impurity of a group is $1 - \sum_k p_k^2$, and the gain uses it in place of the entropy. The labels `0, 0, 1, 1` have a Gini impurity of 0.5, and `0, 0, 0, 1` have 0.375. The two measures can pick different splits. For the values `1` to `7` with the labels `0, 1, 0, 0, 0, 1, 0`, entropy picks the threshold 1.5 and Gini picks 2.5.
2. **Limits on the size:** The constructor accepts `max_depth`, `min_samples_split`, `min_samples_leaf` and `min_gain`. A node with fewer than `min_samples_split` rows is a leaf. A split is allowed only when each child gets at least `min_samples_leaf` rows. A node is a leaf when its best gain is below `min_gain`.
3. **Class probabilities:** `predict_proba(rows)` returns one dictionary per row. It maps every training label to its share of the training rows in the leaf. In Example 4, the query `[1]` gives `{0: 0.5, 1: 0.5}`.
4. **Categorical features:** `categorical` lists the column numbers that hold categories, such as `"btc"`. The test for such a column is `row[feature] == value`, and equal goes left. With the rows `["btc", 5], ["eth", 5], ["sol", 5], ["btc", 9]` and the labels `1, 0, 1, 1`, one test for `"eth"` is enough. A category that training never showed goes right.
5. **Feature importance:** `feature_importances()` returns one share per feature. A split adds its gain times the number of rows in its node to its feature, and the shares are scaled to sum to 1. Example 2 gives 0.5 for each feature.
6. **Pruning with held-out rows:** `prune(rows, labels)` changes the trained tree and returns the classifier. An inner node becomes a leaf when its own label makes no more errors on the held-out rows that reach it than its pruned subtree makes. Train on the values `1` to `5` with the labels `0, 0, 1, 0, 1`, and the tree has the thresholds 2.5, 3.5 and 4.5. Prune with the values `1, 3, 4, 5` and the labels `0, 1, 1, 1`, and only the threshold 2.5 is left.

A regression tree is part of k010.

## Follow-ups

The source shows no follow-up. All of these were added for practice:

1. When do entropy and Gini impurity lead to different trees, and which one would you pick?
2. How do you stop the tree from overfitting?
3. Does this method find the best possible tree?
4. How would you handle missing values?
5. Why does information gain favor a feature with many distinct values, and what can you do about it?
6. What changes when one class is rare, as with fraud?
7. How would you train on 100 million rows?
8. When would you use a random forest or gradient boosting in place of one tree?
9. Do the features need scaling? What happens to a query outside the training range?
10. How far can you trust the feature importances?

## Assumptions

1. The default measure is entropy, because the source names information gain. The word purity does not decide between entropy and Gini, so Gini is a variant.
2. The features are numeric, and each test has two outcomes. The source does not state the feature types.
3. **Threshold rule:** A threshold is the midpoint between two neighboring distinct values in the node. A value equal to the threshold goes left. If rounding pushes the midpoint onto the higher value, the lower value is the threshold. Numeric features are stored as floats, so two integers that round to the same float count as equal.
4. **Split tie rule:** The lowest feature number wins, and then the lowest value wins. Two gains that differ by at most $10^{-12}$ count as a tie, because entropy is a rounded number.
5. **Leaf tie rule:** The smallest label wins. Integers compare by value, and strings compare in Python's string order. Labels that cannot be sorted together raise `ValueError`.
6. A split with a gain of 0 is allowed by default, as in Example 3. A split whose gain equals `min_gain` is also allowed.
7. The default tree has no size limit. It then predicts every training row correctly, unless two equal rows have different labels.
8. Depth 0 means a single leaf. `max_depth` must be at least 0, `min_samples_split` at least 2, `min_samples_leaf` at least 1 and `min_gain` at least 0. Other values raise `ValueError`.
9. Empty training data, rows without features, rows of different widths, NaN and infinite values raise `ValueError`. A numeric feature cannot be a boolean, a string or `None`.
10. A categorical column number must be between 0 and `d - 1`. A negative number raises `ValueError`, because Python would otherwise read from the end of the row. The categories of one column must be sortable together, and a category cannot be `None` or NaN.
11. An empty list has no impurity, so `impurity([])` raises `ValueError`. `information_gain` accepts an empty group but needs at least one label in total.
12. Predicting an empty list returns an empty list. Every method except `fit` raises `RuntimeError` when it is called before `fit`.
13. `fit` does not change its inputs, and a second call starts again.
14. Pruning needs at least one held-out row. A held-out label that training never showed is allowed, and it counts as an error. A subtree that no held-out row reaches becomes a leaf.
15. Feature importances describe the current tree, so pruning changes them. They are all 0 when the tree has no gain.
16. The source does not state the allowed libraries. Only the standard library is used.
