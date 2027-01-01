# Solution: End-to-end tabular modeling (ML integration)

The source names the steps, the two points that interviewers press on, and the evaluation topics, but it shows no answers. The answers below are mine.

**Clarifying questions:**

- What does one row represent, and which column or pair of columns should be unique?
- What decision will the score drive, and what does each kind of error cost?
- When is each column known? A value that is filled in after the outcome cannot be used.
- Will the model score later payments, new merchants, or both? The answer decides the split.
- How rare is the positive class, and how complete are the labels?
- May I use `pandas` and scikit-learn, and may I open their documentation?

**Brute force:** To find one split, try every halfway threshold of every column and count both sides from the start each time. With $n$ rows and $m$ columns this costs $O(m n^2)$ per node. ROC AUC by comparing every positive with every negative costs $O(PN)$ for $P$ positives and $N$ negatives. The tests use both as checks.

**Optimal approach:**

1. **Check the file while loading it:** Fail with a line number on a broken line, because a silent repair hides a data problem.
2. **Check the key before splitting:** Count the rows per key with a dictionary from key to count. For a pair of columns, the dictionary key is the tuple of both values, and nothing else changes. Remove exact repeats, because a copy on both sides of the split lets the model see a test answer. Conflicting rows for one key need a decision from a person.
3. **Split before learning anything:** Use 60% for training, 20% for validation and 20% for test, with the same positive rate in each part.
4. **Fit the preprocessing on training rows only:** Store the median, the fences and the category list, and then apply them unchanged to every other row.
5. **Train the forest:** Each tree sees a random resample of the rows, and each split looks at a random subset of the columns. The average of many different trees varies less than one tree.
6. **Choose the threshold on validation, then report once on test:** The test rows stay untouched until every choice is fixed.
7. **Check the calibration:** Compare the mean score with the share of positives in bins of the score. If they differ and somebody needs probabilities, fit Platt scaling or isotonic regression on validation rows.

**The two points that interviewers press on:** Prepare a short answer for each.

- **Duplicates on one key or two:** First I ask what one row means, because that decides the key. A table of payments should be unique on `payment_id`. A table of daily merchant totals should be unique on the pair of merchant and day, and each of the two columns repeats on its own. After that I separate exact repeats, which I drop, from rows that share a key and disagree, which I report. A join on a key with duplicates also multiplies rows, so I check the key before every join.
- **One-hot columns and missing categories:** I give a missing category its own column. The fact that a value is missing can carry a signal, and filling in the most common category would hide it. An unknown category at scoring time gives zeros in the whole block, so the width never changes and nothing fails. The list of categories comes from the training rows only.

The key insight for training is that sorting a column puts all of its possible splits in one sequence. Moving the cut one row to the right changes the left positive count by that row's label, so each new impurity takes $O(1)$. With left counts $L_1, L_0$ and right counts $R_1, R_0$, the weighted Gini impurity is

$$\frac{2}{n}\left(\frac{L_1 L_0}{|L|} + \frac{R_1 R_0}{|R|}\right).$$

The code compares two candidates by cross-multiplying whole numbers, so rounding never decides a tie.

The same sorting idea serves the ranking metrics. One pass from the highest score down gives the true and false positive counts at every threshold, and tied scores must be taken together.

**Why it is optimal:** Two thresholds between the same pair of neighboring distinct values send the training rows the same way. The sweep visits one threshold in every such gap, so it finds the best single split for the columns that it sees. This argument covers one split. The whole tree is greedy, and it can miss a better tree. For `choose_threshold`, the set of flagged rows changes only at a distinct score, so the distinct scores plus infinity cover every possible outcome.

`fit_isotonic` joins neighboring groups of rows while the earlier group has the higher share of positives. This is the pool adjacent violators method, and it gives the lowest squared error of any nondecreasing function. The tests compare it with the closed form. `fit_platt` minimizes a convex function of two numbers with Newton steps, so a point with zero slope is the minimum.

**Complexity:** Let $n$ be the training rows, $m$ the features, $k$ the columns tried per split, $T$ the trees and $D$ the depth.

| step | time |
|---|---|
| load, count keys, remove duplicates, encode | $O(nm)$ expected, when few rows share a key |
| medians and fences | $O(n \log n)$ per numeric column |
| best split of a node with $s$ rows | $O(k s \log s)$ |
| forest with $q$ nodes per tree | $O(T D k n \log n + T q m)$ when the first $k$ columns hold a valid split |
| predict one row | $O(TD)$ |
| confusion counts at one threshold | $O(n)$ |
| ROC AUC, average precision, threshold, isotonic fit | $O(n \log n)$ |
| reliability table with $B$ bins | $O(n \log (B + 1) + B \log (B + 1))$ |
| Platt fit | $O(n)$ per evaluation of the loss, with at most 100 Newton steps |

The term $T q m$ pays for a random column order in every node. If every sampled column is constant in a node, the code tries the remaining columns, so the worst case replaces $k$ with $m$. The feature matrix takes $O(nm)$ space. Presorting each column once, or binning values into histograms as boosting libraries do, removes most of the repeated sorting.

**A real run:** The test helper `make_payments(2000, seed=4)` makes a synthetic table. I ran `run_pipeline` on it with `seed=1`, and these are test-set numbers.

| measure | value |
|---|---|
| exact repeats removed | 34 |
| test rows, positives | 400, 22 |
| base rate | 0.055 |
| threshold from validation (costs 1 and 10) | 0.116 |
| confusion | tp 11, fp 35, fn 11, tn 343 |
| accuracy | 0.885 |
| precision, recall, f1 | 0.239, 0.500, 0.324 |
| ROC AUC, 95% interval | 0.813, 0.719 to 0.900 |
| average precision, 95% interval | 0.382, 0.221 to 0.604 |

These numbers hold the main lesson of the round. A rule that flags nothing has accuracy 0.945, which beats the model's 0.885. Its cost is $22 \times 10 = 220$, and the model's cost is $35 + 11 \times 10 = 145$. The interval for average precision is wide because the test set has only 22 positives. The data is synthetic, so the numbers say nothing about real fraud.

**Variants:**

1. **Time order:** `split_by_time` sorts the times and cuts at the start of the latest block. Rows at the cut time all go to test, so no moment is on both sides. ISO dates sort correctly as text. In production, also leave a gap as long as the label delay, because recent chargebacks have not arrived yet.
2. **Groups:** `split_by_group` moves whole merchants. If a merchant sits on both sides, the model can learn the merchant and look better than it will on a new one.
3. **Explain and qualify:** `column_importance` shuffles one raw column at a time, so the one-hot columns of one field move together. In the run above, the average drops were 0.254 for amount, 0.202 for account age, 0.040 for card type and -0.012 for country. The generator gives country no effect, so a value near zero is right. The estimate is noisy with 22 positives and five shuffles. When I listed country before card type, the shuffles changed, and card type fell to -0.012 although it has a real effect. More repeats and more test rows make the ranking steadier. Two related columns can hide each other's importance. `metric_interval` resamples the test rows, so it measures sampling noise in the test set. It does not measure noise from training or later drift.

**Follow-ups:**

1. **Precision and recall:** Precision is the share of flagged payments that are fraud, $TP/(TP+FP)$. Recall is the share of fraud that we flag, $TP/(TP+FN)$. A lower threshold flags more rows, so recall can only rise or stay the same. Precision usually falls, but it can move either way. A false alarm blocks a good customer, and low precision counts that harm. A missed fraud costs the payment, and low recall counts that harm. I report both at the threshold that we would use, because one number alone can be made perfect. Flagging everything gives recall 1. The f1 score weighs both equally, and that is rarely the real cost.
2. **AUC:** ROC AUC is the chance that a random fraud scores above a random good payment, where a tie counts one half. It needs no threshold, and it measures order only. It does not change when every score goes through the same strictly increasing function, so it says nothing about calibration. It can look good on rare classes while most alarms are false. In the run above, ROC AUC is 0.813 and precision at the chosen threshold is 0.239.
3. **Calibration:** Scores are calibrated when, among all rows with a score near 0.3, about 30% are positive. I check this with a reliability curve, which plots the share of positives against the mean score in each bin. The calibration error averages the gap, and the Brier score is the mean squared error of the probabilities. If the curve is off, I have two standard repairs. Platt scaling fits a logistic curve with two numbers, so it works with few positives, but it assumes an S-shaped relation between score and probability. Isotonic regression fits any nondecreasing step function, so it is more flexible and needs more data. I fit the repair on rows that the model did not train on, and I check it on other rows. Calibration matters when the score is used as a probability, as in expected loss. If only the order matters, I leave the scores alone.

   I measured this on the same test rows. The raw lines use the scores as the forest gives them, and both repairs were fitted on the validation rows. The balanced run keeps the 66 training positives, adds 66 negatives that `random.Random(0).sample` draws, and trains with `seed=1`.

   | training rows | scores | calibration error | Brier | ROC AUC | average precision |
   |---|---|---|---|---|---|
   | all 1,200 | raw | 0.012 | 0.043 | 0.813 | 0.382 |
   | all 1,200 | Platt | 0.015 | 0.045 | 0.813 | 0.382 |
   | all 1,200 | isotonic | 0.028 | 0.047 | 0.793 | 0.304 |
   | 66 of each class | raw | 0.324 | 0.181 | 0.779 | 0.262 |
   | 66 of each class | Platt | 0.030 | 0.049 | 0.779 | 0.262 |
   | 66 of each class | isotonic | 0.041 | 0.052 | 0.774 | 0.208 |

   The forest on all rows was already close to calibrated, and both repairs made it slightly worse. The validation set has only 22 positives, so the repairs mostly learned noise. Balancing the classes inflated the scores, and there both repairs helped a lot. Isotonic regression gives many rows the same value, and these ties lowered average precision. Always predicting the base rate has a Brier score of 0.052, so that is the number to beat.
4. **Why accuracy is poor here:** With 5.5% positives, flagging nothing is 94.5% accurate and catches no fraud. I report precision and recall instead, next to the base rate.
5. **Average precision or ROC AUC:** The false positive rate divides by the large negative class, so many false alarms barely move the ROC curve. Precision divides by the flagged rows, so it shows them. A random ranking has ROC AUC near 0.5 and average precision near the base rate, so I always print the base rate. Average precision changes with the base rate, so I do not compare it across datasets with different rates.
6. **The threshold:** I ask for the cost of a false alarm and of a missed fraud, and I minimize total cost on validation. If the scores were calibrated probabilities, the best rule would flag at $p \ge c_{FP}/(c_{FP}+c_{FN})$, which is about 0.091 for costs 1 and 10. The validation sweep chose 0.116. If the team has a review limit, I pick the threshold that fills it and report precision at that volume. If losses depend on the amount, I give each row its own cost.
7. **Leakage:** Medians, fences, category lists, feature choice and the threshold must not see test rows. Duplicate rows and shared merchants can cross the split. A column such as a refund flag can be filled in after the outcome. Fitting inside each fold prevents the first group, and careful splitting and column review prevent the others.
8. **A result that is too good:** I check the importance table for one dominant column, and I ask when that column is written. I train on that column alone. I look for shared keys or near copies across the split, and I repeat the run with a time split. I also shuffle the training labels, and the score should then fall to the base rate.
9. **Outliers:** I first ask whether the value is an error or a rare event. In fraud data, a huge amount is often the signal, so I do not delete the row. A fence that maps 900 and 90 to the same value erases a difference, and a tree handles large values well because it uses only order. I would compare runs with `clip_factor=None`. Limiting matters more for linear models and distance-based models.
10. **Many categories:** One-hot encoding would create thousands of sparse columns. I would group rare values, use a count, or use a smoothed target average that is computed out of fold. A target average that includes the row's own label leaks the answer.
11. **Rare class:** I start without reweighting, because threshold choice already handles unequal costs. Weights can help the trees spend splits on the rare class, but they distort the scores as probabilities. If I resample, I do it only inside the training rows, and the test set keeps the real rate. When I keep a share $\beta$ of the negatives, the odds grow by the factor $1/\beta$, so I correct each score with $\beta p / (\beta p + 1 - p)$. In the balanced run above, this correction alone brought the calibration error from 0.324 to 0.019.
12. **The library version:** The code is below.
13. **Next steps:** With one more hour, I would use cross-validation, compare against logistic regression and boosted trees, and read the worst errors. With one more month, I would build point-in-time features, such as payments per card in the last hour. I would then run the model in shadow mode, watch its calibration over time and watch for drift.

I ran this version on the same synthetic table with pandas 3.0.2 and scikit-learn 1.8.0:

```python
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder

# The default settings would read the country code "NA" as missing.
df = pd.read_csv("payments.csv", keep_default_na=False, na_values=["", "N/A", "NaN", "null"])
print(df.shape, df.dtypes, df.isna().mean(), df.describe(), sep="\n")

df = df.drop_duplicates()
assert not df["payment_id"].duplicated().any(), "a key has conflicting rows"

numeric, categorical = ["amount", "account_age_days"], ["country", "card_type"]
X, y = df[numeric + categorical], df["fraud"]
X_rest, X_test, y_rest, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=1)
X_train, X_val, y_train, y_val = train_test_split(
    X_rest, y_rest, test_size=0.25, stratify=y_rest, random_state=2)

features = ColumnTransformer([
    ("num", SimpleImputer(strategy="median", add_indicator=True), numeric),
    ("cat", make_pipeline(SimpleImputer(strategy="constant", fill_value="missing"),
                          OneHotEncoder(handle_unknown="ignore")), categorical),
])
model = Pipeline([("features", features),
                  ("forest", RandomForestClassifier(300, min_samples_leaf=3, random_state=0))])
model.fit(X_train, y_train)  # fits the medians and categories on training rows only

val_scores = model.predict_proba(X_val)[:, 1]
costs = {t: ((val_scores >= t) & (y_val == 0)).sum() + 10 * ((val_scores < t) & (y_val == 1)).sum()
         for t in np.unique(val_scores)}
threshold = min(costs, key=costs.get)

scores = model.predict_proba(X_test)[:, 1]
print(confusion_matrix(y_test, scores >= threshold))
print("average precision", average_precision_score(y_test, scores), "base rate", y_test.mean())
print("ROC AUC", roc_auc_score(y_test, scores))
```

It printed average precision 0.373 and ROC AUC 0.846 on its own random split, so it is close to the hand-written version. The two splits hold different rows, so the numbers do not rank the two models. I also passed the hand-written model's labels and scores to `roc_auc_score` and `average_precision_score`, and both matched my functions. This version leaves outliers alone. Its missing words match exact letter case, while the hand-written loader ignores case. It also leaves out two choices of the hand-written code, which are the "flag nothing" candidate and the highest-threshold tie rule.

**The pandas calls to know by heart:** These lines answer the two points above. I ran them with pandas 2.3.3 on the same synthetic table, except for the last line. That line uses scikit-learn, which was not installed in that environment.

```python
df.info()
print(df.isna().sum())
print(df.describe())

# Repeated keys, for one column and then for two columns together.
print(df.duplicated(subset=["payment_id"]).sum())
pair = ["merchant_id", "created"]
print(df[df.duplicated(subset=pair, keep=False)].sort_values(pair))
sizes = df.groupby(pair, dropna=False).size()
print(sizes[sizes > 1])

# A quick look at one-hot columns with a column for missing cells.
pd.get_dummies(df["card_type"], prefix="card_type", dummy_na=True)

# For a model, fill in an explicit category and let the encoder ignore unknown ones.
cards = df[["card_type"]].fillna("missing")
encoder = OneHotEncoder(handle_unknown="ignore").fit(cards.loc[X_train.index])
```

`duplicated` marks the second and later copies by default, and `keep=False` marks every copy. By default, `groupby` drops the rows whose key has a missing part, while `duplicated` keeps them, so the two checks can disagree without `dropna=False`. On the synthetic table, 188 pairs of merchant and country repeat, and the default `groupby` shows only 160 of them.

**Pitfalls:**

- Fitting the imputer or the encoder on the whole table before splitting leaks test information.
- Tuning the threshold on test rows makes the reported cost too low.
- `pandas` reads `NA` as missing by default, so Namibia disappears from a country column.
- Python's `float` accepts `1_000` and `inf`, so check the format before converting.
- A column that is mostly zero has an interquartile range of zero. Naive fences would then turn every other value into zero.
- Calling a one-hot encoder, or `get_dummies`, separately on train and test gives columns that do not line up.
- Checking each column of a pair alone says nothing about the pair. Both columns can repeat while every pair is unique.
- Fitting a calibrator on the training rows learns a curve that does not hold for new rows, because the forest has already seen those labels. In the run above, the calibration error of the forest is 0.036 on its own training rows and 0.012 on test rows.
- Spending the time on tuning. The round scores the data checks and the explanation.
- Tied scores must move together in both ranking metrics, or the result depends on row order.
- `50 * 0.29` is slightly below 14.5 in floating point, so a plain half-up rounding gives 14. The code reads the fraction as an exact decimal.
- The halfway point between two neighboring floats can round up to the larger one. The code then uses the smaller value as the threshold.
- A recursive tree builder can hit Python's recursion limit of 1000, so the code uses an explicit stack.

**How to say it in the interview:**

1. "I will first ask what one row is, what the prediction is for, and what each error costs."
2. "I will check shape, types, missing rates, the key, and the positive rate. The positive rate tells me that accuracy will mislead us."
3. "I will remove exact repeats and then split before I learn any statistic. If the model scores the future, I would split by time."
4. "I will fit medians, fences and categories on training rows, keep a flag for missing cells, and train a plain random forest as a first model."
5. "I will choose the threshold from costs on validation. Then I will report precision, recall and average precision on test, next to the base rate and with an interval."
6. "If somebody will read the score as a probability, I check a reliability curve first, and I calibrate on validation rows only when the curve is off."
7. "Finally, I will check column importance for leakage and tell you what I would improve with more time."
