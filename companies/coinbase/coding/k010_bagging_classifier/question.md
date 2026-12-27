# k010: Bagging classifier from scratch

**Kind:** coding. **Topic:** ML coding from scratch. **Roles:** MLE. **Level:** not stated. **Round:** ML coding. **Reported month:** May 2026. **Mentions:** 2. **Difficulty:** not stated.

**Source:** a reported Coinbase interview (May 2026). Only a title and three keywords were available: resampling, fit and predict. The title says that the task is a classifier. The two reports that mention it also mention k-means from scratch (k011), a neural network forward pass and multiple-choice questions on machine learning. The guide advises practice of bagging, k-means and a decision tree (k016), each from scratch. The statement below is the standard form of bagging. The signature, limits, examples, variants and follow-ups are a reconstruction for practice.

## Problem

Bagging is short for bootstrap aggregating. It trains many copies of one simple model on slightly different data, and then it combines their answers.

You receive a training set with `n` rows. Each row has `d` numeric features and one class label. You also receive the number of models `B`. Write a classifier with two methods.

**`fit(rows, labels)`:** Repeat these two steps `B` times.

1. Draw a bootstrap sample. This means that you pick `n` row numbers from `0` to `n - 1` at random with replacement, so a row can appear several times or not at all.
2. Train a new base learner on the picked rows and their labels.

**`predict(rows)`:** For each query row, ask all `B` learners for a label and return the most common one.

You may use the random generator of the standard library. You may not use a machine learning library. The base learner is a small decision tree that you also write. If the interviewer hands you a base learner, only the sampling and the voting are left.

**Base learner:** Each inner node of the tree tests one feature with `x[feature] <= threshold`, and true goes left. The tree picks the test with the lowest weighted Gini impurity. A leaf returns its most common label. A tree with one test is called a stump.

## Examples

The source shows no example. All of these were written for this bank. They fix the drawn row numbers, so you can check them by hand. The base learner is a stump (`max_depth = 1`), and `B = 3`.

The training rows are `[1], [2], [3], [4]`, and their labels are `0, 0, 1, 1`.

| Learner | Drawn row numbers | Values | Labels | Learned rule |
|---|---|---|---|---|
| A | `0, 0, 1, 2` | `1, 1, 2, 3` | `0, 0, 0, 1` | `x <= 2.5` gives 0, else 1 |
| B | `0, 2, 3, 3` | `1, 3, 4, 4` | `0, 1, 1, 1` | `x <= 2.0` gives 0, else 1 |
| C | `0, 1, 1, 0` | `1, 2, 2, 1` | `0, 0, 0, 0` | The sample has one class, so the answer is 0 |

**Example 1, prediction:**

| Query | Votes of A, B, C | Output |
|---|---|---|
| `[1]` | `0, 0, 0` | `0` |
| `[2.2]` | `0, 1, 0` | `0` |
| `[4]` | `1, 1, 0` | `1` |

**Example 2, vote rule:**

| Votes | Output | Reason |
|---|---|---|
| `1, 0, 1` | `1` | Label 1 has two votes. |
| `1, 0` | `0` | The smallest label wins a tie. |
| `b, a, b, a` | `a` | Labels can be strings, and the same tie rule holds. |

## Constraints

The source gives no limits. These are practice limits.

- `1 <= n <= 1000`, `1 <= d <= 20` and `1 <= B <= 100`.
- Each feature is a finite number. Each regression target is a finite number of absolute value at most `10^6`.
- Labels are integers or strings. They can be negative, and they do not need to be `0` to `K - 1`.
- The same seed must give the same model.

## Variants

The source shows no variant. All of these were added for practice:

1. **Regression:** The targets are numbers, a leaf returns the mean of its targets, the tree minimizes the squared error, and the ensemble returns the mean of the `B` answers. With the targets `10, 12, 20, 22` and the same three samples, the query `[1]` gives `92/9` (about 10.22), and `[4]` gives `160/9` (about 17.78).
2. **Soft voting:** Each tree returns the class shares in its leaf. Average the shares and return the label with the largest mean share. In the first example, the query `[4]` gives shares of `1/3` for label 0 and `2/3` for label 1.
3. **Out-of-bag estimate:** Predict each training row with only the learners that never saw it, and return the error of these predictions. The first example gives `None, 0, 0, 0`, because every learner saw row 0. Two of the three remaining answers are wrong, so the error is `2/3`.
4. **Random forest:** At every node, the tree may look at only `max_features` randomly picked features.
5. **Sample size and pasting:** The sample size `m` can differ from `n`. In pasting, the rows are drawn without replacement.
6. **Supplied base learner:** The caller passes a function that builds an untrained learner with `fit` and `predict_one`.
7. **Resampling as its own function:** Write `resample(rows, labels, size, rng)`. It returns a list of rows and a list of labels, drawn with replacement, and each label still belongs to its row. The keywords of the source suggest a skeleton with the three parts resample, fit and predict.

## Follow-ups

The source shows no follow-up. All of these were added for practice:

1. Why does bagging help, and which base learners gain the most?
2. What share of the rows does one bootstrap sample contain?
3. How does bagging differ from a random forest and from boosting?
4. How do you choose `B`? Can a larger `B` cause overfitting?
5. When would you use the out-of-bag error in place of cross-validation, and when does it mislead?
6. How would you train in parallel and still get the same model every time?
7. What changes when one class is rare?
8. The data arrives as a stream or does not fit in memory. How do you draw bootstrap samples?

## Assumptions

1. The base task is classification with a hard majority vote. The title in the source asks for a classifier, so regression is a variant.
2. The base learner is a decision tree with an optional depth limit. The source does not name one, and it does not say whether the interviewer supplies one. Variant 6 covers a supplied learner.
3. **Vote tie rule:** The smallest label wins, both between learners and inside a leaf. Integers compare by value, and strings compare in Python's string order. Labels that cannot be sorted together raise `ValueError`.
4. **Threshold rule:** A threshold is the midpoint between two neighboring distinct values. A value equal to the threshold goes left. If rounding pushes the midpoint onto the higher value, the lower value is the threshold. Features are stored as floats, so two integers above $2^{53}$ can become equal and then cannot be separated.
5. **Split tie rule:** The lowest feature number wins, and then the lowest threshold wins. This rule is exact for class labels and for integer targets. With float targets the scores are rounded, so rounding can decide a tie that is exact on paper.
6. **Stopping rule:** A node becomes a leaf when all its targets are equal, when it reaches the depth limit, or when all its rows have the same features. A split that does not lower the impurity is still allowed. Depth 0 gives a single leaf.
7. **Random source:** One seed creates one separate generator for each learner. The global random state of Python is not touched. A model with more learners starts with the same learners as a smaller one.
8. **Index rule:** The caller may pass the drawn row numbers. Each one must be an integer from `0` to `n - 1`. A negative number raises `ValueError`, because Python would otherwise read from the end of the list. An empty sample also raises `ValueError`.
9. If the caller passes the row numbers, they replace the random draw, and the sample size and replacement settings are not used.
10. A sample may miss a class completely. The learner then never votes for that class.
11. Empty training data, rows without features, rows of different widths, NaN and infinite values raise `ValueError`. A boolean or a string is not accepted as a feature.
12. `B`, the sample size and `max_features` must be integers of at least 1. `max_features` cannot be larger than `d`. A sample drawn without replacement cannot be larger than `n`.
13. Predicting an empty list of queries returns an empty list. Predicting before `fit` raises `RuntimeError`.
14. An out-of-bag prediction is `None` for a row that every learner saw, and such a row does not count in the error. If no row is out of bag, asking for the error raises `ValueError`.
15. In the random forest variant, only features that still vary inside the node count toward `max_features`.
16. **Names that the tests read:** A trained ensemble keeps its learners in `learners` and the drawn row numbers in `samples`. A `DecisionTree` keeps its nodes in the lists `feature`, `threshold`, `left` and `right`. Node 0 is the root, and `feature[i]` is `None` when node `i` is a leaf.
17. **Supplied learner:** `make_learner` receives the random generator of that learner. Passing it together with `max_depth` or `max_features` raises `ValueError`.
18. `predict_proba` returns one dictionary per query, with an entry for every training label.
19. The source does not state the sample size, the seed or the allowed libraries. The default sample size is `n`, the default seed is 0, and only the standard library is used.
20. `resample` does not change its inputs. Empty data, lists of different lengths and a size below 1 raise `ValueError`.
