# e010: solution

**Clarifying questions:**

- Which metric counts, and what does a false positive cost compared with a false negative?
- How many rows and features are there, and what share of the labels is 1?
- Are rows independent? Rows from the same user, or rows over time, need a different split.
- Is there a separate hidden test set, or do I make my own?
- May I use only scikit-learn, or also a boosting library?
- Do you want the best number, or a clear process with a modest gain?

**Brute force:** Fit one model on all rows, score it on the same rows, and try settings until the number rises. This rewards memorizing. A one-nearest-neighbor model scores 100% on its own training rows when no two rows are equal, and that says nothing about new rows. For the two metric functions, the slow versions compare every positive with every negative, or rescore all rows for every cut. Both take $O(n^2)$ time.

**Optimal approach:** The key insight is that every choice uses up the data that it looked at. A score is an honest estimate only when its rows played no part in any choice.

1. Lock away a stratified test part. Stratified means that both parts keep the same class mix.
2. Fit a simple baseline, which is logistic regression on scaled features. Its score is the first number.
3. Look at why it fails. On the ring data, class 1 lies inside a circle, and a straight line cannot separate that.
4. Compare a short list of candidates with 5-fold cross-validation on the training part. Each fold is scored by a model that never saw it. All candidates share the same folds, so the comparison is paired.
5. Tune the threshold of the winner on those held-out probabilities.
6. Refit the winner on the whole training part, and score the test part once.

The candidates here are logistic regression, the same with balanced class weights, logistic regression with squares and products of the features, and nearest neighbors. Scaling happens inside each model, so a fold's mean and spread come only from its own training rows.

*ROC AUC in one sort:* Sort by score. Walk upward and count the negatives below each positive. A tied negative counts one half. *Best threshold in one sort:* Sort downward and lower the cut one distinct score at a time. The counts of true and predicted positives change by simple additions, so each cut costs constant extra work.

**Measured results:** These numbers come from running `solution.py` on `ring_data()`, which has 90 positives in 300 rows. The split leaves 76 test rows.

| Metric | Baseline, CV | Winner | Winner, CV | Threshold | Baseline, test | Final, test |
|---|---|---|---|---|---|---|
| F1 | 0.000 | `quadratic_l2_0.01` | 0.857 | 0.49999 | 0.000 | 0.870 |
| Accuracy | 0.701 | `quadratic_l2_0.01` | 0.919 | 0.49999 | 0.697 | 0.921 |
| ROC AUC | 0.546 | `neighbors_5` | 0.915 | 0.5 | 0.441 | 0.884 |

The tuned cut landed almost exactly on 0.5 here, so the whole gain came from the model. The baseline has an F1 of zero because it predicts class 0 for every test row. Its accuracy still looks fair at 0.697, which shows why accuracy misleads here. Over the 20 data seeds 0 to 19, the final test F1 ranged from 0.68 to 0.96. The number on one small test part is noisy.

**Why it is optimal:** There is no proof that a chosen model is the best one, and I would say so. Two smaller claims do hold.

- *The estimate is honest:* The test rows are not used by any fit or choice. If rows are independent and come from the same source, test accuracy is an unbiased estimate of the accuracy of that fixed final model. F1 and ROC AUC are ratios, so they carry a small bias on small samples.
- *The threshold search is complete:* The predictions change only when the cut passes a score. One cut per gap, one at the lowest score and one above all scores therefore cover every possible set of predictions. The search must read all $n$ scores, so it needs at least linear time, and sorting adds only a $\log n$ factor.

**Complexity:** Let $n$ be the rows, $d$ the features, $p$ the expanded features, $k$ the folds and $m$ the candidates.

- Splits take $O(n)$ time apart from the final sort of the index lists, which is $O(n \log n)$.
- `roc_auc` and `best_threshold` take $O(n \log n)$ time and $O(n)$ memory.
- One Newton step costs $O(np^2 + p^3)$, with $p = O(d)$ for the linear model and $p = O(d^2)$ for the quadratic one. The code allows at most 50 steps.
- The simple nearest-neighbor model costs $O(n(d + \log n))$ per predicted row.
- The experiment makes $mk + 2$ fits.

**The scikit-learn version:** This is what I would type in the real round. I have not run it here, because scikit-learn is not installed in this environment. `TunedThresholdClassifierCV` needs version 1.5 or later.

```python
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import (GridSearchCV, StratifiedKFold,
                                     TunedThresholdClassifierCV, cross_val_score,
                                     train_test_split)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=0)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)

floor = DummyClassifier(strategy="most_frequent")
pipe = Pipeline([
    ("scale", StandardScaler()),
    ("expand", PolynomialFeatures(degree=1, include_bias=False)),
    ("model", LogisticRegression(max_iter=2000)),
])
print("floor CV F1", cross_val_score(floor, X_train, y_train, scoring="f1", cv=cv).mean())
print("baseline CV F1", cross_val_score(pipe, X_train, y_train, scoring="f1", cv=cv).mean())
baseline = pipe.fit(X_train, y_train)

linear = GridSearchCV(pipe, {
    "expand__degree": [1, 2],
    "model__C": [0.01, 0.1, 1, 10, 100],
    "model__class_weight": [None, "balanced"],
}, scoring="f1", cv=cv, n_jobs=-1).fit(X_train, y_train)

boosted = GridSearchCV(HistGradientBoostingClassifier(random_state=0), {
    "learning_rate": [0.03, 0.1],
    "max_leaf_nodes": [7, 15, 31],
    "min_samples_leaf": [5, 20],
}, scoring="f1", cv=cv, n_jobs=-1).fit(X_train, y_train)

winner = max((linear, boosted), key=lambda s: s.best_score_)
final = TunedThresholdClassifierCV(
    winner.best_estimator_, scoring="f1", cv=cv).fit(X_train, y_train)
print(winner.best_params_, winner.best_score_, final.best_threshold_)
print("baseline test F1", f1_score(y_test, baseline.predict(X_test)))
print("final test F1", f1_score(y_test, final.predict(X_test)))
print(classification_report(y_test, final.predict(X_test)))
```

Two details differ from my code. scikit-learn's `C` is the inverse of the penalty strength. With unit weights, my `l2` matches `C = 1 / (n * l2)`. Its `predict_proba` also returns two columns, and column 1 is the probability of label 1.

**Variants:** The source lists none. For accuracy or F1, the `metric` argument also drives the threshold search. For ROC AUC the threshold plays no part, so the report keeps 0.5.

**Follow-ups:**

1. **Why this metric:** With 2% positives, a model that finds nobody has 98% accuracy. I would report precision and recall at the working cut, and average precision as the summary over all cuts. ROC AUC can look high while precision is poor, because the many negatives keep the false positive rate small. If the two errors have known costs, I would report the expected cost.
2. **First improvement:** I compare the training score with the cross-validation score. If both are low, the model is too simple, so I add features or a more flexible model. If training is high and validation is low, it overfits, so I add regularization or data. Then I read the wrong rows, because a bad label or a missing feature often shows there.
3. **Is it real:** A gain of 0.02 on 75 rows is weak evidence. If the metric is accuracy, 0.02 is between one and two rows. At an accuracy of 0.87, the standard error is about $\sqrt{0.87 \cdot 0.13 / 75} \approx 0.039$. I would resample the test rows with replacement, compute the difference between both models on each resample, and look at the interval. Repeated cross-validation on the training part gives a second check.
4. **Leakage:** The common cases are scaling or filling missing values before the split, selecting features on all rows, copies of a row on both sides, one user on both sides, and features recorded after the outcome. Oversampling before the split also puts copies on both sides. A pipeline inside the cross-validation fixes the first two. A grouped or time-based split fixes the user and time cases. Choosing models by test score is also leakage.
5. **Cut-off:** The threshold trades precision for recall with the same ranking of rows. If the ranking is good and the cut is bad, I move the cut. If ROC AUC or average precision is low, the ranking is bad, and I need better features or a better model.
6. **Rare positives:** Class weights and resampling both make positives count more, and both distort the predicted probabilities. For a well-calibrated model, moving the threshold often gets a similar effect and keeps the probabilities meaningful. I try the threshold first, and then weights. I resample only inside the training folds.
7. **Messy columns:** I put `SimpleImputer` and `OneHotEncoder(handle_unknown="ignore")` in a `ColumnTransformer` inside the pipeline, and I add a flag for missing values. `HistGradientBoostingClassifier` accepts missing numeric values directly.
8. **Bigger search:** I use random search on a log scale, because it tries more distinct values of the settings that matter than a grid of the same size. Successive halving drops weak settings early on small samples. I would also keep the list short, because the best of many noisy scores is biased upward. Nested cross-validation measures that effect.
9. **After launch:** I check that the live features are computed the same way as in training. Then I compare the feature distributions and the positive rate with the training data. Late labels can also lower the live metric for a while. A shadow run before launch catches most feature mismatches.

**Pitfalls:**

- Reporting the best cross-validation score as the final result. It was used to choose, so it tends to be too high.
- Tuning the threshold on training-fit probabilities. An overfit model gives extreme values there, and the cut does not transfer.
- Forgetting `stratify=y`. A small test part can then hold very few positives.
- Passing hard labels to `roc_auc_score`. It needs scores.
- Treating a tuned cut as a guaranteed gain. The tuned cut is at least as good as 0.5 on the pooled held-out training rows, but it can be worse on the test part.
- Spending 40 minutes on the model and leaving no time to explain the result.

**How to say it in the interview:**

1. "Before I code, which metric matters, and how balanced are the classes?" I print the shape, the missing values and the class counts.
2. "I will lock away a stratified test part now, and I will use it once at the end."
3. "This is a majority-class floor and a scaled logistic regression. This number is my baseline."
4. "The training and validation scores are both low, so the model is too simple. I will try squared features and boosted trees with the same folds."
5. "The winner is chosen by cross-validation. Now I tune the cut on held-out predictions, because the metric is F1."
6. "Here is the single test score next to the baseline. The test part is small, so I would report an interval, and my next step would be the rows it still gets wrong."
