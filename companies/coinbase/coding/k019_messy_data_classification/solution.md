# k019: Pair programming on classification with messy data, solution

The source gives only a title and three keywords, so this is my answer to the reconstructed version in `question.md`. All data here is synthetic.

**Clarifying questions:**

1. What decision will the model support, and which error costs more? This picks the metric before I look at any score.
2. When is the prediction made, and which columns are known at that moment? A column that is filled in later has to go.
3. What does one row stand for? If one customer has several rows, all of them must stay on one side of the split.
4. Are the rows ordered in time? If they are, I prefer a split by time (Variant 2).
5. May I use pandas and scikit-learn? I expect a yes in a notebook round, and the plain Python version shows what those calls do.
6. What do blanks, `unknown` and values such as 999999999 mean to the team that made the data?

**Brute force:** One could try every subset of $d$ features and cross-validate each one. That trains $F \cdot 2^d$ models for $F$ folds, which is over 5,000 models for 10 features and 5 folds. It also picks the best of very many noisy scores, so the winning score is too optimistic. A second naive route is to one-hot encode everything, fit a large model and report its accuracy. That route is fast, but it hides leaks and says nothing about which columns matter.

**Optimal approach:** Get an honest score early with a small model, and add complexity only when validation shows a gain.

1. **Look first:** Print the shape, the label counts, the missing share, the distinct count and a few raw cells for each column. State the majority-class accuracy.
2. **Clean without learning:** Parse the label, trim text, map missing words to `None` and drop exact repeats. These rules use no statistics, so they may run before the split. Repeats must go before the split, or a copy of a training row can land in the test set.
3. **Split once:** Hold out 25% of the rows with the same class mix. Do not look at them again until the end.
4. **Screen columns:** Drop constants, nearly empty columns and ids. Flag a column that separates the classes almost alone, and ask when it is filled in. In the practice data, `chargeback` is such a column, because it is filled in only after the outcome is known.
5. **Learn the preparation on training rows only:** The medians, caps, means, scales and category lists come from the training rows. Missing cells also get their own 0 or 1 feature.
6. **Fit logistic regression:** It is quick to train, it outputs probabilities, and its weights are easy to explain.
7. **Select features:** Rank them by single-feature AUC. For sizes 1, 2, 3, 5, 8 and so on, cross-validate a model on the top features. Keep the smallest size within 0.01 of the best AUC.
8. **Score once on the held-out rows:** Report it next to the baseline.

The key insight is that everything that learns from data belongs inside the fold. Ranking features on all rows and then cross-validating lets the validation rows influence the choice. `test_pure_noise_scores_near_chance` checks this with 40 random columns, where an honest score should stay near 0.5. The best score over all sizes averaged 0.57 over four such tables. It is a little high, because it is a maximum of several noisy scores.

One step stays outside the folds. `screen_columns` runs once on all training rows, but it never compares a column with the label.

With `make_messy_rows(600, 0)` and `chargeback` excluded, my run kept 5 features. The held-out AUC was 0.837 against 0.5 for the baseline, and the accuracy was 0.820 against 0.667. With `make_messy_rows(600, 1)` it kept only `failed_logins` and `account_age`, with an AUC of 0.842. With `chargeback` left in, the AUC was 1.0, which is the sign of a leak.

**Why it is optimal:** No proof says that this model is the best one for an unknown dataset, and I would say so. Three parts can be argued exactly.

- **Training:** The penalized log loss is strictly convex in the weights, and it is strictly convex in the intercept too. With both classes present and a positive penalty it has exactly one minimum. The tests check on random data that small moves in any single parameter raise the loss.
- **AUC:** The sorted version counts the same pairs as the direct definition. Each positive wins against all negatives with a lower score, and it wins half against the negatives in its tie group.
- **Size rule:** The rule returns the smallest listed size within the tolerance by definition. It does not search all subsets, so a pair of features that helps only together can be missed.

**Complexity:** Let $n$ be the rows, $d$ the encoded features, $F$ the folds, $k$ the size of a model and $T$ the training steps.

- Cleaning costs $O(nc)$ for $c$ raw columns, with short cells.
- Transforming rows costs $O(nd)$ time and space for short cells. Fitting the builder also sorts each numeric column, which adds $O(n \log n)$ time for each such column.
- Ranking costs $O(d\,n \log n)$, because each feature needs one sort.
- One training run costs $O(T(nk^2 + k^3))$. $T$ is usually below 10, and the code caps it at 100.
- Cross-validation repeats the encoding and the ranking $F$ times, and it runs one training per fold and size.
- `choose_threshold` costs $O(n \log n)$.

**Variants:**

1. **A precision floor:** Sort the rows by probability from high to low and count the hits. After each group of equal probabilities, check the precision. Keep a threshold only when it has strictly more hits, so ties in recall go to the higher threshold. Choose the threshold on validation predictions and never on the test rows.
2. **A split by time:** Sort the days and take the day at the nominal cut. That whole day goes to the test part, so no day appears on both sides.
3. **No model library:** `fit_weights` uses Newton's method. Each step solves a small linear system built from the gradient and the second derivatives, and it halves the step when the loss does not fall. Gradient descent is shorter to type and is a fine answer too, but it needs a learning rate. The step also needs features of similar size, which the scaling in `FeatureBuilder` provides. The penalty keeps the weights finite when the classes separate perfectly. It also gives equal weights to identical columns.

**The notebook version:** I would type this in the round if the libraries are allowed. This block was not run for this bank, because scikit-learn was not installed where it was written. It is close to the tested code, but it has no caps, no missing-value flags for text columns beyond a `missing` category, and a simple grid for the size.

```python
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MISSING = ["", "na", "n/a", "nan", "none", "null", "unknown", "?", "-"]
LABELS = {"1": 1, "yes": 1, "true": 1, "0": 0, "no": 0, "false": 0}

text = raw.astype("string").apply(lambda s: s.str.strip().str.lower())
text = text.mask(text.isin(MISSING))
unread = text["risky"].notna() & text["risky"].map(LABELS).isna()
assert not unread.any(), text.loc[unread, "risky"].unique()
text["risky"] = text["risky"].map(LABELS)
df = text.dropna(subset=["risky"]).drop_duplicates()

y = df["risky"].astype(int)
X = df.drop(columns=["risky", "customer_id", "currency", "referral", "chargeback"])
numeric = ["failed_logins", "account_age", "amount", "noise"]
X[numeric] = X[numeric].apply(
    lambda s: pd.to_numeric(s.str.replace(r"[$,]", "", regex=True), errors="coerce").astype(float))
X["country"] = X["country"].astype(object).where(X["country"].notna(), "missing")

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
prepare = ColumnTransformer([
    ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), numeric),
    ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=5), ["country"]),
])
pipe = make_pipeline(prepare, SelectKBest(f_classif), LogisticRegression(max_iter=1000))
search = GridSearchCV(pipe, {"selectkbest__k": [1, 2, 3, 5, 8]}, scoring="roc_auc", cv=5)
search.fit(X_train, y_train)
print(pd.DataFrame(search.cv_results_)[["param_selectkbest__k", "mean_test_score", "std_test_score"]])

dummy = DummyClassifier(strategy="prior").fit(X_train, y_train)
print("baseline accuracy", dummy.score(X_test, y_test))
print("model AUC", roc_auc_score(y_test, search.predict_proba(X_test)[:, 1]))
print(classification_report(y_test, search.predict(X_test)))
```

The pipeline is the important part. `GridSearchCV` refits the imputer, the scaler, the encoder and the selector inside every fold. It keeps the size with the best mean score, so I would read the table and pick a smaller size by hand when the scores are close.

**Follow-ups:**

1. **Why not gradient-boosted trees?** They are my next model. They handle thresholds, interactions and unscaled columns well. I start with logistic regression because it gives a trusted number in minutes and exposes leaks. I switch when trees win by more than the spread between folds, and when that gain is worth the harder explanation.
2. **Which steps may learn from the test rows?** None of them may. Leakage enters in four common ways. A column is filled in after the outcome, a repeated row sits on both sides, a statistic or a feature ranking uses all rows, or future rows help to predict past rows. A score that looks too good is my first reason to search for one.
3. **What changes when 1% of the rows are positive?** Accuracy stops being useful, because always answering 0 gets 99%. I would report precision and recall at a chosen threshold, and the area under the precision-recall curve. I keep the class mix in every split and check how many positives each fold holds. Class weights are an option, but they shift the probabilities, so I would recalibrate them before using them as risk. Moving the threshold is often enough.
4. **Is a missing cell a signal?** I compare the label rate of rows with and without the cell. The `name:missing` feature lets the model use the difference. The meaning still matters, because a gap caused by a broken logger can vanish next month. Dropping a nearly empty column can also lose a real signal, so I check that rate before I drop it.
5. **What about two similar features?** Ranking them one at a time puts both near the top, so the second one uses a place and adds little. The penalty shares the weight between them, so neither weight can be read alone. Forward selection fixes this, because each step adds the feature that helps the current set most. An L1 penalty is another option. It tends to keep one of the two, and the choice can change between samples.
6. **Does it really beat the baseline?** The held-out set has only about 150 rows in the practice data. I would resample the test rows with replacement 1,000 times and report the middle 95% of the AUC. I also show the scores of all folds. If the interval of the gain includes zero, I say that the gain is not established.
7. **What comes after one more day?** I would read the worst errors, check the probabilities against observed rates, test a split by time and try boosted trees. In production I would watch the missing share, the unseen-category share, the feature distributions and the flag rate. Labels arrive late, so I would score the model again once they are in. The same fitted preparation code must run in training and in serving.

**Pitfalls:**

- Comparing `hits` with `floor * flagged`. In floating point, 0.28 times 25 is slightly above 7, so a precision of exactly 0.28 would be rejected. The code divides instead.
- Filling or scaling with statistics from all rows before the split.
- Dropping every row that has a gap. This can remove most of the table and can change the class mix.
- Turning an unreadable label into 0 without a warning. The code raises an error for it.
- Fitting on lowercase categories and predicting on raw ones. `transform` tidies the cells again for this reason.
- Trusting mean and standard deviation when one cell holds 999999999. One such cell squeezes all other values together, and the cap prevents that.
- Checking many settings on the test set. After the second look it is a validation set.
- Reporting accuracy without the baseline.
- Spending 40 minutes on cleaning and having no score to discuss.
- Trusting the `identifier` rule on tiny tables. With four rows, a normal country column can have mostly distinct values.

**How to say it in the interview:**

1. "Before I write code, I want to know what decision this supports, when we predict, and which mistake is worse."
2. "I will look at the label balance, the gaps, the distinct counts and a few raw cells. Always guessing the larger class gives this accuracy, so that is the number to beat."
3. "I clean with fixed rules first, remove exact repeats, and then hold out a test set. Everything that learns from data goes in a pipeline that sees training rows only."
4. "This column predicts the label almost perfectly. When is it filled in? If it comes after the outcome, I will drop it."
5. "I start with logistic regression on a few strong features. The cross-validation scores are flat after this size, so I keep the smaller model."
6. "Here is the held-out score next to the baseline, here are the errors I would read next, and here is what would make me move to boosted trees."
