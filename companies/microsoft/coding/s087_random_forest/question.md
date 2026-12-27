# s087: Random forest classifier from scratch

**Metadata:** kind coding | topic ML coding from scratch | roles Software Engineer, full-time | level untagged | round untagged (a commenter took it to be a phone screen, which is not confirmed) | difficulty untagged | reported month Oct 2026 | mentions 1

**Source:** a reported Microsoft interview (Oct 2026). The candidate reported only one line, which says that they had to write a random forest by hand. The source then added a practice version with exact rules, and it says that those rules are not confirmed interview requirements. The Problem, Constraints and Example 1 below follow that practice version. The same candidate also got the Corporation class question.

## Problem

Write a random forest classifier without any machine learning model library. The function `random_forest_predict(data)` trains the forest and returns one predicted label for each test row.

`data` is a dictionary with these fields:

| Field | Meaning |
|---|---|
| `X` | `n` training rows, each with `d` numeric features |
| `y` | `n` labels, each 0 or 1 |
| `X_test` | the rows to predict, each with `d` features |
| `n_estimators` | the number of trees |
| `max_depth` | the depth limit of each tree, where the root has depth 0 |
| `seed` | the seed of the random generator |

**Tree rules:**

1. Each tree trains on `n` rows drawn from the training set with replacement. A row that is drawn twice counts twice.
2. A node is a leaf when it is at depth `max_depth`, when all its labels agree, or when no split exists.
3. Every other node picks `max(1, floor(sqrt(d)))` different features at random and uses the best split among them.
4. For one feature, the candidate thresholds are the midpoints between neighboring distinct values in that node. A row goes left when `x <= threshold`.
5. The best split has the lowest weighted Gini impurity, `(n_left * gini_left + n_right * gini_right) / n_node`. If a share `p` of the labels is 1, the Gini impurity is `2p(1 - p)`.
6. A leaf answers its most common label. The forest answers the most common label among its trees. The answer is 0 on a tie in both places.

**Random rules, so that every correct program gives the same output:**

1. Create one generator with `random.Random(seed)` and share it among all trees. Train the trees one after another.
2. Each tree first draws all its row numbers with `n` calls to `randrange(n)`.
3. A node that is not a leaf by depth or by equal labels calls `sample(range(d), k)` once, where `k` is the number of features to pick. A node that is a leaf for one of those two reasons makes no random call.
4. Check the picked features in increasing order, and check the thresholds of a feature in increasing order. The first split wins when scores are equal.
5. Build the whole left subtree before the right subtree.

**Text version:** `run_json(text)` receives the same object as JSON text and returns the predicted labels as a JSON array. When the file runs as a script, it reads standard input and prints the array.

## Examples

Example 1 comes from the source. I wrote Examples 2 to 7 and added the drawn row numbers, so that you can check them by hand.

**Example 1 (from the source):**

```
input:  {"X":[[0],[1],[2]],"y":[0,1,1],"X_test":[[0],[1],[3]],"n_estimators":1,"max_depth":2,"seed":0}
output: [0,1,1]
```

The tree draws rows `1, 1, 0`. Its only threshold is 0.5.

**Example 2 (equal scores):**

```
input:  {"X":[[0],[1],[2]],"y":[0,1,0],"X_test":[[0.5],[1],[2]],"n_estimators":1,"max_depth":1,"seed":6}
output: [0,0,0]
```

The tree draws rows `2, 0, 1`. The thresholds 0.5 and 1.5 have the same score, so 0.5 wins. The right leaf then holds one label of each kind and answers 0.

**Example 3 (a split that does not lower the impurity):**

```
input:  {"X":[[0,0],[0,1],[1,0],[1,1]],"y":[0,1,1,0],"X_test":[[0,0],[0,1],[1,0],[1,1]],"n_estimators":1,"max_depth":2,"seed":4}
output: [0,1,1,0]
```

The tree draws rows `1, 2, 0, 3`. The first split leaves the impurity at 0.5, and the second level separates the labels. With `max_depth` 1, the output is `[0,0,0,0]`.

**Example 4 (a tie between trees):**

```
input:  {"X":[[0],[1]],"y":[0,1],"X_test":[[0],[1]],"n_estimators":2,"max_depth":1,"seed":1}
output: [0,0]
```

The first tree draws rows `0, 0` and answers 0 everywhere. The second tree draws rows `1, 0` and splits at 0.5. The row `[1]` gets one vote for each label.

**Example 5 (Variant 1, regression):**

```
input:  {"X":[[0],[1],[2]],"y":[10,20,40],"X_test":[[0],[1],[3]],"n_estimators":2,"max_depth":2,"seed":0}
output: [15.0, 20.0, 30.0]
```

The trees draw rows `1, 1, 0` and `2, 1, 1`.

**Example 6 (Variant 3, out-of-bag error):**

```
input:  {"X":[[0],[1],[2]],"y":[0,1,1],"n_estimators":3,"max_depth":2,"seed":0}
output: 0.5
```

The trees draw rows `1, 1, 0`, then `2, 1, 1`, then `1, 1, 1`. Row 0 gets the votes `1, 1`, which is wrong. Row 2 gets the votes `1, 1`, which is right. Every tree drew row 1, so it is skipped.

**Example 7 (Variant 2, more than two labels):**

```
input:  {"X":[[0],[1],[2],[3]],"y":[7,7,-1,3],"X_test":[[0],[2],[3]],"n_estimators":5,"max_depth":2,"seed":1}
output: [7,-1,3]
```

## Constraints

The source added these limits for practice:

- `1 <= n <= 100` and `1 <= d <= 10`
- `1 <= n_estimators <= 25`
- `0 <= max_depth <= 8`
- `0 <= len(X_test) <= 100`
- Every row has `d` features. Each feature is a finite number from `-10^6` to `10^6`.

## Variants

The source names no variant. It only notes that the original report does not say whether the task was classification or regression. I added these three:

1. **Regression:** `random_forest_regress(data)` accepts any finite numbers in `y`. A leaf answers the mean of its targets, and the forest answers the mean of its trees. The best split has the lowest weighted variance. Each node picks `max(1, d // 3)` features. All other rules stay the same.
2. **More than two labels:** `random_forest_predict_multiclass(data)` accepts any integers as labels. The smallest label wins every tie. The Gini impurity becomes `1 - sum(p_c^2)` over the labels `c`.
3. **Out-of-bag error:** `out_of_bag_error(data)` checks each training row with only the trees that never drew it. It returns the share of wrong answers, or `None` when no row can be checked.

## Follow-ups

The source shows no follow-up. I added all of these for practice:

1. Why does a forest beat a single tree? What do the random rows and the random features each add?
2. Can more trees cause overfitting? Which settings would you tune first?
3. How can you estimate the test error without a validation set?
4. How would you measure feature importance, and when does the measure mislead?
5. How does a random forest differ from gradient boosting?
6. How would you train on millions of rows, and how would you train trees in parallel with a fixed seed?
7. One label covers only 1% of the rows. What do you change?
8. How do you test a program that uses random numbers?

## Assumptions

1. **Task:** The base task is binary classification, as in the source. In an interview, ask this first.
2. **No split exists:** This means that every picked feature is constant in the node. The node then becomes a leaf, even when a feature that was not picked could split it. The random call for the features has already happened.
3. **Split without gain:** A split that leaves the impurity unchanged is still made, because the stopping rules do not mention a minimum gain.
4. **Equal scores:** Two scores are equal when they are equal as exact fractions. Rounding errors do not decide a tie.
5. **Threshold rule:** A value equal to the threshold goes left. When the midpoint of two neighboring floats rounds up to the higher value, the lower value is the threshold.
6. **Tie rule:** A tie inside a leaf and a tie between trees both give the smallest label, which is 0 in the base task.
7. **Limits:** The practice limits are not enforced. Larger inputs and depths are allowed and take longer.
8. **Bad input:** These cases raise `ValueError`:
   - A field is missing, or the JSON text is not valid or is nested too deeply.
   - `X` is empty, a row has no features, or two rows have different lengths.
   - `X` and `y` have different lengths.
   - A feature is NaN, infinite, a boolean or a string.
   - A label is not an integer, or it is not 0 or 1 in the base task. The label `-1` is also rejected there.
   - `n_estimators` is below 1, `max_depth` is below 0, or one of these or `seed` is not an integer.
9. **Empty `X_test`:** The answer is an empty list.
10. **Side effects:** The input is not changed, and the global generator of the `random` module is not touched.
11. **Regression features:** The number `max(1, d // 3)` is my choice. It is a common default for regression forests.
12. **Regression output:** The tree works with exact fractions, and the final mean is converted to a float.
