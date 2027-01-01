# j049: End-to-end tabular modeling (ML integration)

**Metadata:** kind coding | topic classical ML and the bias-variance trade-off | roles MLE | level untagged | round phone screen, integration style | reported Nov 2026 (last asked 6 Nov 2026) | mentions 1, which the source labels as a single report | difficulty medium

**Source:** a reported Stripe interview (Nov 2026). The source gives the steps, the two points that interviewers press on, and the three evaluation topics. It gives no dataset and no example. The dataset, target, signatures, examples and rules below are mine.

**Round context:** The report describes helpful interviewers. They offered hints and typed some routine code themselves, so that the candidate could test sooner. Your score rests on the data checks and on how well you defend the evaluation, so leave the model untuned. Practice the whole run under a 45-minute timer. Also rehearse a talk of two minutes that covers precision against recall, ROC AUC and calibration.

## Problem

You get an unfamiliar table of the kind used in public modeling contests, and you take it all the way to a model that you can defend. The reported round names these steps:

1. Explore the data and check for missing values.
2. Look for duplicate rows, first under one key column and then under a key that is made of two columns.
3. Decide how to fill in missing values.
4. Handle outliers.
5. Encode categorical columns as one-hot columns, and decide what happens to a missing category.
6. Train a simple classifier. The report says that a random forest will do, because the grade does not depend on the model.
7. Answer a run of questions about the evaluation. The topics are precision, recall, AUC and the calibration of probabilities.

Interviewers press most on steps 2 and 5. The source tags the round with `pandas`. This drill uses only the standard library, so you write each step yourself and see what it does. In this drill, each row is a card payment, and the target `fraud` is 1 for a payment that turned out to be fraud.

Write these names. They are mine:

```python
class Schema(NamedTuple):      # key, numeric, categorical, target, carried
class DuplicateReport(NamedTuple):   # repeated_rows, conflicting_keys
class Split(NamedTuple):       # column, threshold, impurity
class Confusion(NamedTuple):   # tp, fp, fn, tn
class ReliabilityBin(NamedTuple):    # low, high, count, mean_score, positive_share

# Steps 1 to 4: look at the table and clean it
def load_table(text, schema, missing_tokens=("", "n/a", "nan", "null")): ...   # list of dicts
def duplicate_keys(rows, key): ...                            # dict from key to row count
def remove_duplicates(rows, key, on_conflict="raise"): ...    # (rows, DuplicateReport)
#   In both functions, key is one column name or a sequence of names.
def quantile(values, fraction): ...
def outlier_fences(values, factor=1.5): ...                   # (low, high)
def profile_table(rows, schema): ...                          # Profile
def split_rows(rows, target, test_fraction, seed): ...        # (train, test)

# Steps 3 to 5: turn rows into numbers
def fit_preprocessor(rows, schema, clip_factor=1.5): ...      # Preprocessor
#   Preprocessor.feature_names() and Preprocessor.transform(rows)

# Step 6: train
def best_split(features, labels, columns, min_leaf=1): ...    # Split or None
def train_forest(features, labels, tree_count=30, max_depth=6, min_leaf=3,
                 columns_per_split=None, resample=True, seed=0): ...   # Forest with predict(features)

# Step 7: evaluate
def confusion_at(labels, scores, threshold): ...              # Confusion
def summarize(confusion): ...                                 # accuracy, precision, recall, f1
def roc_auc(labels, scores): ...
def average_precision(labels, scores): ...
def choose_threshold(labels, scores, false_positive_cost, false_negative_cost): ...  # (threshold, cost)
def reliability_table(labels, scores, bin_count=10): ...      # list of ReliabilityBin
def calibration_error(labels, scores, bin_count=10): ...
def brier_score(labels, scores): ...
def fit_platt(labels, scores): ...                            # function from scores to probabilities
def fit_isotonic(labels, scores): ...                         # function from scores to probabilities

# Everything together
def run_pipeline(text, schema, false_positive_cost=1.0, false_negative_cost=10.0,
                 on_conflict="raise", seed=0): ...            # Report
```

## Examples

The source shows no examples. All of the examples below are mine.

**Input table:**

```text
payment_id,merchant_id,created,amount,account_age_days,country,card_type,fraud
p1,m1,2026-01-01,10,400,US,credit,0
p2,m1,2026-01-02,12,,US,debit,0
p2,m1,2026-01-02,12,,US,debit,0
p3,m2,2026-01-03,11,30,IE,credit,0
p4,m2,2026-01-04,900,2,US,,1
p5,m3,2026-01-05,13,365,IN,debit,0
p6,m3,2026-01-06,14,90,IE,credit,0
```

```python
Schema(key="payment_id", numeric=("amount", "account_age_days"),
       categorical=("country", "card_type"), target="fraud",
       carried=("merchant_id", "created"))
```

**Duplicates on one key:** `duplicate_keys(rows, "payment_id")` gives `{("p2",): 2}`. One row is an exact repeat. Six rows remain, and the report is `DuplicateReport(repeated_rows=1, conflicting_keys=())`.

**Duplicates on a pair of keys:** On the six rows, `duplicate_keys(rows, ["merchant_id", "country"])` gives `{("m1", "US"): 2}`. The pair `["merchant_id", "created"]` gives `{}`, although every merchant stands in two rows.

**Profile of the six rows:** The positive rate is 1/6.

| column | missing | min | lower quartile | median | upper quartile | max | outliers |
|---|---|---|---|---|---|---|---|
| amount | 0 | 10 | 11.25 | 12.5 | 13.75 | 900 | 1 |
| account_age_days | 1 | 2 | 30 | 90 | 365 | 400 | 0 |

**Features fitted on the six rows:** The fences of `amount` are 7.5 and 17.5.

| feature | p2 | p4 |
|---|---|---|
| amount | 12 | 17.5 |
| amount:missing | 0 | 0 |
| account_age_days | 90 | 2 |
| account_age_days:missing | 1 | 0 |
| country=IE | 0 | 0 |
| country=IN | 0 | 0 |
| country=US | 1 | 1 |
| country:missing | 0 | 0 |
| card_type=credit | 0 | 0 |
| card_type=debit | 1 | 0 |
| card_type:missing | 0 | 1 |

**One split:** The feature values 1, 2, 8 and 9 with labels 0, 0, 1 and 1 give `Split(column=0, threshold=5.0, impurity=0.0)`.

**Metrics:** Take labels `[0, 0, 1, 1, 0, 1]` and scores `[0.1, 0.4, 0.35, 0.8, 0.4, 0.4]`.

| call | result |
|---|---|
| `confusion_at(labels, scores, 0.4)` | tp 2, fp 2, fn 1, tn 1 |
| precision, recall, f1 at 0.4 | 1/2, 2/3, 4/7 |
| `roc_auc` | 2/3 |
| `average_precision` | 0.7 |
| `choose_threshold` with costs 1 and 5 | threshold 0.35, cost 2 |

**Calibration:** Take the same labels and scores.

| call | result |
|---|---|
| `reliability_table(labels, scores, 2)` | from 0 to 0.5: 5 rows, mean score 0.33, positive share 0.4. From 0.5 to 1: 1 row, 0.8, 1.0 |
| `calibration_error(labels, scores, 2)` | 0.55 / 6, about 0.092 |
| `brier_score(labels, scores)` | 1.1525 / 6, about 0.192 |
| `fit_isotonic(labels, scores)` on 0.1, 0.35, 0.4, 0.6, 0.8 | 0, 0.5, 0.5, 0.5, 1 |
| `fit_platt(labels, scores)` on 0.1, 0.4, 0.8 | 0.26, 0.50, 0.80 after rounding |

## Constraints

The source gives no limits, so these are mine.

- The table has up to a few thousand rows and about a dozen columns, and a full run should take a few seconds.
- The target is binary and may be rare, for example about 5% positive.
- Every random step takes a seed, and the same seed gives the same result.
- Input rows are never changed in place.
- Use the standard library only.

## Variants

The source shows no variants. These three are mine, and `solution.py` codes each one.

1. **Time order:** The model will score future payments. Write `split_by_time(rows, time_column, test_fraction)`, which returns `(train, test)` with every training time before every test time.
2. **Groups:** The model will score merchants that it has never seen. Write `split_by_group(rows, group_column, test_fraction, seed)`, which returns `(train, test)` with no shared group.
3. **Explain and qualify the result:** Write `column_importance(score_rows, rows, columns, target, repeats=5, seed=0)`, which measures how much average precision falls when one raw column is shuffled. Write `metric_interval(labels, scores, metric, level=0.95, repeats=500, seed=0)`, which returns a range for a metric.

## Follow-ups

The source names the topics of the first three, but it gives no answers. The other questions are mine.

1. **Precision and recall:** What does each one measure, and how do you trade one for the other?
2. **AUC:** What does it mean, and when does it mislead?
3. **Calibration:** Are the scores true probabilities? How do you check that, and how do you repair them?
4. Why is accuracy a poor headline metric here?
5. When do you prefer average precision to ROC AUC?
6. How do you pick the decision threshold?
7. Which steps can leak information from the test rows, and how do you prevent it?
8. The metric looks too good. What do you check?
9. Should outliers be removed, limited or kept?
10. How do you treat a categorical column with thousands of values?
11. Would you reweight or resample the rare class?
12. How would you write the same thing with `pandas` and scikit-learn?
13. What would you do next with one more hour, and with one more month?

## Assumptions

1. **Missing cells:** A cell is missing when its stripped text equals a missing token, ignoring case. The text `NA` is a normal value, because it is the country code of Namibia.
2. **Numbers:** A numeric cell uses ASCII digits with an optional sign, decimal point and exponent. Currency signs, thousands separators, underscores, infinity and overflow raise `ValueError` with the line number.
3. **Structure:** A line of the wrong width, a blank key, a repeated header name and a target other than 0 or 1 raise `ValueError`. Lines that are empty or hold only spaces are skipped, and file columns outside the schema are ignored.
4. **Text:** Cells are stripped and keep their case, so `us` and `US` are two categories until you decide to merge them.
5. **Duplicates:** An exact repeat keeps the first copy. A key with different contents raises by default, because a person should decide which row is right. The options `"drop"` and `"first"` record other decisions.
6. **Keys with several columns:** A key may be one column name or a sequence of names. `duplicate_keys` returns every key as a tuple. In a `DuplicateReport`, a key of one name is its plain value, and a key from a sequence is a tuple. A missing cell inside a key counts as a value of its own, so two rows with the same missing part share a key. An empty sequence or a repeated name raises `ValueError`.
7. **Repeats inside a conflict:** `repeated_rows` counts every row that equals an earlier row, even when its key also has a conflict.
8. **Quantiles:** They interpolate linearly between sorted neighbors.
9. **Outliers:** The fences sit 1.5 interquartile ranges outside the quartiles. A value on a fence is inside. When the interquartile range is zero, the column has no fences.
10. **Order of cleaning:** The median comes from the observed values before any limiting. Each numeric column also gets a flag column for missing cells.
11. **Empty numeric column:** Fitting raises `ValueError` when a numeric column has no value.
12. **Missing and unknown categories:** A missing category sets its own `c:missing` column. A category that was not seen at fitting time gives zeros in its whole block.
13. **Class split:** The test count of each class rounds half up, using the fraction as it is written in decimal, and each class keeps at least one row on each side. Outputs keep the input order.
14. **Time split:** All rows at the cut time go to test, so test may be larger than the fraction asks.
15. **Group split:** Whole groups go to test until it holds at least the asked fraction of rows. One group stays in train even when test is still short.
16. **Tree splits:** A value equal to the threshold goes left. Ties go to the lowest column and then to the lowest threshold. A split with no gain is still allowed, and an impure node is split while the limits permit it.
17. **Decision rule:** A row is flagged when its score is at least the threshold.
18. **Zero denominators:** Precision, recall and f1 are 0.0 when their denominator is zero. ROC AUC and average precision raise `ValueError` when one class is absent.
19. **Threshold ties:** Equal costs go to the highest threshold. Infinity is a candidate and flags nothing.
20. **Pipeline:** The split is 60% training, 20% validation and 20% test within each class. The threshold uses validation rows, and every reported metric uses test rows.
21. **Calibration input:** The calibration functions need scores from 0 to 1 and raise `ValueError` for anything else. The fitted functions check their input in the same way.
22. **Reliability bins:** They have equal width, and empty bins are left out. A score on an inner edge belongs to the upper bin, and a score of 1 belongs to the last bin. The calibration error weighs each bin by its number of rows.
23. **Platt scaling:** The function is $1 / (1 + e^{-(a s + b)})$ for a score $s$. The fit minimizes the log loss against the target $(P+1)/(P+2)$ for each of the $P$ positives and $1/(N+2)$ for each of the $N$ negatives. It needs both classes.
24. **Isotonic regression:** It gives the nondecreasing function with the lowest squared error on the given rows. A new score takes the value of the nearest fitted score at or below it, and a score below all of them takes the lowest value.
