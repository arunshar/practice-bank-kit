# i030: Bootstrap sampling and vote aggregation for bagged trees

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** ML intern and PhD MLE intern | **Level:** Intern | **Round:** online assessment on CodeSignal, 70 to 75 minutes for the whole sitting | **Reported month:** Jun and Oct 2026 | **Mentions:** 1 | **Difficulty:** Medium

**Source:** a reported Pinterest interview (Oct 2026). The source gives only a short summary of this task. It shows no function names, no tree code and no examples. The interface below is my reconstruction.

## Problem

You are given a working decision tree class. It has `fit(rows, labels)` and `predict(rows)`, and `predict` returns one label per row. Turn it into a bagged classifier. You write the resampling step and the step that merges the predictions of all the trees. In some sittings NumPy is switched off, and only the Python `random` module is available.

Write these pieces.

1. `bootstrap_positions(row_count, rng)` returns `row_count` positions, each drawn uniformly and independently from 0 to `row_count - 1`. Positions may repeat.
2. `bootstrap_sample(rows, labels, rng)` returns one resampled pair `(sample_rows, sample_labels)` of the same size as the input. Every row keeps its own label.
3. `aggregate_votes(votes)` returns the most common label in one list of votes.
4. `aggregate_predictions(tree_predictions)` receives one prediction list per tree and returns one winning label per row.
5. `BaggedTrees(make_tree, tree_count, seed)` puts the pieces together. `make_tree(t)` builds the untrained tree number `t`. `fit(rows, labels)` trains every tree on its own resample, and `predict(rows)` returns the winning labels.

## Examples

The source shows no examples. All of these are mine.

| Call | Answer | Reason |
|---|---|---|
| `aggregate_votes([1, 0, 1])` | 1 | Label 1 has two of the three votes. |
| `aggregate_votes([2, 1, 1, 2])` | 1 | The labels tie, and the smaller one wins. |
| `aggregate_votes(["pin", "ad", "pin"])` | "pin" | Text labels work too. |
| `aggregate_predictions([[0, 1, 2], [0, 2, 1], [1, 2, 0]])` | [0, 2, 0] | The rows receive votes (0, 0, 1), (1, 2, 2) and (2, 1, 0). |

One valid result of `bootstrap_sample([[5], [6], [7]], ["a", "b", "c"], rng)` is `([[7], [5], [7]], ["c", "a", "c"])`. Row 7 appears twice, row 6 is missing, and the labels moved with their rows. Other results are valid too, because the draw is random.

## Constraints

The source gives no size limits. These targets are mine.

- The training set has 1 to 10,000 rows, and there are 1 to 500 trees.
- The base problem uses only the Python standard library.
- The same seed and the same data must give the same model when the tree itself is deterministic.
- The input lists must not change.

## Variants

1. **The tree is your job too (from the source):** The PhD MLE intern sitting asked for a decision tree with bagging, next to a nearest-neighbor task (i033). The report does not say how much tree code was given there. Write `gini_impurity(labels)`, `information_gain(parent, left, right)` in bits, and `DecisionTree(max_depth, max_features, seed)` with `fit`, `predict` and `depth`. The split rules are listed under Assumptions.
2. **NumPy is allowed (from the source):** The rule differs between sittings and between problems. Write the same two steps on arrays.
3. **Trees that predict numbers (mine):** Write `aggregate_means(tree_predictions)`, which returns the mean prediction per row. For `[[1.0, 4.0], [2.0, 8.0]]` it returns `[1.5, 6.0]`.

## Follow-ups

The first three come from the review topics and the multiple-choice topics of the same assessment. The others are mine.

1. Why does bagging reduce overfitting?
2. What are the advantages and disadvantages of ensembles? Cover interpretability and training cost.
3. How do Gini impurity and information gain differ?
4. How can you estimate the test accuracy without a separate validation set? Write `out_of_bag_predictions()` and `out_of_bag_accuracy()`.
5. How does a random forest differ from bagged trees? Write `random_forest(tree_count, max_features, max_depth, seed)`.
6. How does bagging differ from boosting?
7. How would you train the trees in parallel and still get the same model for the same seed?
8. What would you change when one class is very rare?

## Assumptions

1. **Tree interface:** The source does not show the provided tree. I assume `fit` and `predict` as described above, and a new tree comes from `make_tree(t)` with `t` from 0 to `tree_count - 1`.
2. **Sample size:** Each resample has exactly as many rows as the training set.
3. **Vote tie:** The smallest of the tied labels wins. Numbers compare by value, and text compares by Python string order. The source states no rule.
4. **Winner:** The label with the most votes wins, even when it has less than half of the votes.
5. **Labels:** All labels are integers or all labels are strings. Negative integers are valid labels. Booleans, floats, `None` and mixed types raise `ValueError`.
6. **Seed:** `fit` starts a private generator from the seed, so a second `fit` on the same data repeats the first. The global random state does not change. The source states no rule.
7. **Bad input:** Empty training data, lengths that differ, no trees, or trees that disagree on the number of rows raise `ValueError`. Calling `predict` before `fit` raises `RuntimeError`.
8. **Empty query:** `predict([])` on a trained model returns `[]`.
9. **Out-of-bag answers:** Only the trees that did not train on a row vote for it. The answer is `None` when no such tree exists. The accuracy skips those rows, and it is `None` when no row has an answer.
10. **Tree split rule:** Rows with a feature value at or below the threshold go left. The threshold is a value that occurs in the node. Both sides must be non-empty.
11. **Best split:** The split with the lowest weighted Gini impurity wins. A tie goes to the lowest feature index and then to the lowest threshold. A split is allowed even when it brings no gain.
12. **When a node stops:** A node becomes a leaf when its labels are all equal, when it reaches `max_depth`, or when all its rows are identical. A leaf predicts by the vote rule above. A `max_depth` of 0 gives a single leaf.
13. **Tree features:** Feature values are finite integers or floats, and every row has the same number of features. Other input raises `ValueError`.
14. **Feature limit:** `max_features` features are drawn at each split. If all of them are constant in that node, the tree tries the other features one at a time.
