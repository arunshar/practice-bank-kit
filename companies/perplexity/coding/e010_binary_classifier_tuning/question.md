# e010: Train and improve a binary classifier

**Kind:** coding (topic classical ML and the bias-variance trade-off). **Roles:** MLE (AI Engineer). **Level:** not stated. **Round:** phone screen, 60 minutes. **Reported month:** not shown. **Difficulty:** untagged. **Mentions:** 1. **Source:** a reported Perplexity interview (month not shown).

Only a short summary was available. It gives the task, the tools, the length and the topic tags. It gives no data set, no metric, no signature and no example. The functions below are my standard form of the task, so that the work can be tested.

## Problem

**What was reported:** You get a small toy data set. Train a binary classifier on it with Python and scikit-learn, and report an evaluation metric. Then raise that first number by picking a better model or by tuning.

**The form used in this bank:** `X` is a list of rows of numbers, and `y` is a list of labels `0` or `1`. Label 1 is the positive class. The tests use the standard library only, but you may solve it with scikit-learn if it is installed.

Part 1 divides the data. Both classes must be spread evenly.

```python
stratified_split(y, test_fraction=0.25, seed=0) -> (train_indices, test_indices)
stratified_folds(y, k=5, seed=0) -> list of k index lists
```

Part 2 measures a model.

```python
binary_metrics(y_true, y_pred) -> {"accuracy", "precision", "recall", "f1"}
roc_auc(y_true, scores) -> float
score(y_true, probabilities, metric="f1", threshold=0.5) -> float
best_threshold(y_true, scores, metric="f1") -> (threshold, value)
```

- `roc_auc` is the share of (positive, negative) pairs in which the positive has the higher score. A tied pair counts as one half.
- `best_threshold` returns the cut with the highest accuracy or F1, and that highest value.

Part 3 trains and improves.

```python
default_candidates() -> dict from a name to a function that builds an untrained model
cross_validate(make_model, X, y, metric="f1", k=5, seed=0) -> (mean_score, held_out_probabilities)
run_experiment(X, y, candidates=None, metric="f1", test_fraction=0.25, k=5, seed=0) -> ExperimentReport
```

- A model has `fit(X, y)`, which returns the model, and `predict_proba(X)`, which returns one probability of label 1 per row.
- The first entry of `default_candidates()` is your simple baseline. You choose the models.
- `ExperimentReport` has the fields `metric`, `train_indices`, `test_indices`, `cv_scores`, `best_name`, `threshold`, `baseline_test` and `final_test`.
- The final number must be one that you would defend as an estimate for new data.

## Examples

The source has no example. All of these are mine.

**Example 1:** `y` has 8 labels `0` and then 4 labels `1`, and `test_fraction = 0.25`. The test part has 2 rows of class 0 and 1 row of class 1. The training part has the other 9 rows.

**Example 2:** `binary_metrics([1, 1, 1, 0, 0], [1, 1, 0, 1, 0])` gives accuracy 0.6. Precision, recall and F1 are all 2/3.

**Example 3:** For `y = [0, 0, 1, 1]` and scores `[0.1, 0.4, 0.35, 0.8]`, `roc_auc` returns 0.75. `best_threshold` with F1 returns a cut of 0.225 and a value of 0.8.

**Example 4:** The toy data set has 300 points, uniform in the square from -2 to 2. The label is 1 when `a*a + b*b < 1.5`, and then each label flips with probability 0.05. The function `ring_data` in the tests builds it. Your final F1 on the test part must be above 0.8, and it must beat your baseline by more than 0.2.

**Example 5:** The function `line_data` builds two classes on the two sides of a straight line, with a gap between them. Your baseline alone must reach a test accuracy of at least 0.95.

## Constraints

- The round lasts 60 minutes. Agree on the metric in the first five.
- There are at most a few hundred rows and a few features here. The whole test file should finish in under 10 seconds.
- Features are finite numbers. Missing values and text columns are a follow-up.
- Multiplying one column by a nonzero constant, in training and in prediction, must leave the predictions of every default candidate unchanged to about six decimals. The one exception is a model that has to break an exact tie between training rows, because rounding can change which row wins.
- The same inputs and the same seed give the same report.

## Variants

The source lists no variants. The `metric` argument covers the main open point, because the metric could be accuracy, F1 or ROC AUC.

## Follow-ups

The source lists no follow-ups. These are likely ones that I wrote.

1. **Why this metric:** The positive class is 2% of the rows. Which metric do you report, and why?
2. **First improvement:** The baseline score is low. How do you decide what to try next?
3. **Is it real:** Your score rose from 0.86 to 0.88 on 75 test rows. Do you believe it?
4. **Leakage:** Where can information from the test part slip into training?
5. **Cut-off:** When do you move the threshold, and when do you change the model?
6. **Rare positives:** Compare class weights, resampling and a moved threshold.
7. **Messy columns:** Some columns have missing values or text. What changes?
8. **Bigger search:** You have 20 settings to tune and a small budget. How do you search?
9. **After launch:** The live metric is lower than the test metric. What do you check?

## Assumptions

- **Data:** The data set is not described, so I use numeric features and the two small synthetic sets above.
- **Metric:** It is not named, so I use F1 of class 1 by default. Accuracy and ROC AUC are also supported.
- **Libraries:** scikit-learn is the reported tool. Other libraries are not stated, so ask.
- **Labels:** Only the integers `0` and `1` are valid. Negative labels, `True`, `1.0` and `2` raise `ValueError`.
- **Bad input:** Empty data, unequal lengths, rows of different widths and non-finite numbers raise `ValueError`.
- **Split sizes:** The test part takes `test_fraction` of each class, and an exact half rounds up. Each class keeps at least one row on each side, so a class with fewer than two rows raises `ValueError`. `test_fraction` must be strictly between 0 and 1.
- **Folds:** Every row is in exactly one fold. Fold sizes differ by at most one, and so do the counts of class 1. `k` below 2, or a class with fewer than `k` rows, raises `ValueError`.
- **Index order:** Every returned index list is increasing.
- **Zero denominators:** Precision, recall and F1 are 0 when their denominator is 0. ROC AUC raises `ValueError` when a class is absent.
- **Threshold rule:** A score equal to the threshold counts as label 1.
- **Possible cuts:** They are the lowest score, the midpoint between each two neighboring distinct scores, and infinity, which predicts no positives. When no float lies between two neighbors, the higher score is the cut.
- **Threshold ties:** The cut closest to 0.5 wins, and then the lower cut. `best_threshold` rejects `roc_auc`, because that metric has no threshold.
- **Cross-validation score:** `mean_score` is the plain mean of the fold scores at threshold 0.5. Position `i` of the second result is the probability of row `i` from the model that did not train on it.
- **Model choice:** `best_name` has the highest cross-validation score, and a tie keeps the earlier candidate.
- **Report:** `threshold` is tuned for accuracy and F1 on held-out training probabilities, and it stays 0.5 for ROC AUC. `baseline_test` uses the first candidate at 0.5. `final_test` uses the winner at `threshold`. Only these two scores touch the test part.
