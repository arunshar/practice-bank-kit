# k019: Pair programming on classification with messy data

**Kind:** coding. **Topic:** ML coding from scratch. **Roles:** MLE. **Level:** not stated. **Round:** pair programming in a Jupyter notebook, 1 hour. **Reported month:** May 2026. **Mentions:** 1. **Difficulty:** not stated.

**Source:** a reported Coinbase interview (May 2026). Only a title and three keywords were available: messy data, feature selection and the simplest solution that works. The guide places this round after a one-hour machine learning round (simple coding and medium SQL) and a 45-minute hiring manager round. It also suggests a CodeSignal course on classification algorithms and metrics as a primer. The source shows no dataset, no columns, no metric and no function names. The signatures, rules, examples, variants and follow-ups below are a reconstruction for practice.

## Problem

You share a notebook with the interviewer for one hour. You get a table of raw rows and a column with a yes or no label. Clean the data, choose the features that matter, and build the simplest classifier that works. Then show how well it does on rows that it has not seen.

In this version each row is a dict from column name to raw cell. The table describes customers, and label 1 means a risky customer. Write these pieces.

**Step 1, cells and rows:**

```python
parse_number(cell) -> float | None
parse_label(cell) -> 0 | 1 | None
clean_rows(rows, label) -> clean rows
```

- `None` means missing. After trimming and lowercasing, these words are also missing: empty text, `na`, `n/a`, `nan`, `none`, `null`, `unknown`, `?` and `-`.
- `parse_number` reads forms such as `$1,200.50`, `-5`, `1e3` and `90%`, which is 0.9. Other text raises `ValueError`.
- `parse_label` reads `1`, `1.0`, `yes`, `y`, `true` and `t` as 1. It reads `0`, `0.0`, `no`, `n`, `false` and `f` as 0. Other text raises `ValueError`.
- `clean_rows` trims every cell, turns inner runs of spaces into one space, lowercases the text and replaces missing words with `None`. It turns the label into 0 or 1 and drops rows without a label. It keeps the first copy of rows that are equal after this step. Number cells stay as text for now.

**Step 2, a held-out set:**

```python
split_rows(rows, label, test_fraction=0.25, seed=0) -> (train, test)
```

Both parts must have nearly the same share of positives, and the same seed must give the same split.

**Step 3, columns and features:**

```python
screen_columns(rows, label, max_missing=0.6) -> {column: reason}
leakage_suspects(rows, label, cutoff=0.98) -> [column, ...]
FeatureBuilder(columns).fit(rows)
FeatureBuilder.transform(rows) -> matrix        # also .feature_names and .sources
```

- `screen_columns` returns the columns that cannot be used. The reason is `constant`, `mostly missing` or `identifier`, and the rules are checked in that order.
- `leakage_suspects` returns the columns that separate the two classes almost perfectly on their own.
- `FeatureBuilder` turns rows into numbers. `transform` must work on new rows with missing cells, bad cells and unseen categories. `sources` names the column behind each feature.

**Step 4, scores and the model:**

```python
rank_auc(labels, scores) -> float
score_report(labels, probabilities, threshold=0.5) -> dict
smallest_good_enough(scores, tolerance) -> size
MessyClassifier(label, exclude=(), tolerance=0.01, seed=0).fit(rows)
MessyClassifier.predict_proba(rows) -> probabilities
run_experiment(rows, label, exclude=(), test_fraction=0.25, seed=0) -> dict
```

- `rank_auc` is the chance that a random positive scores above a random negative. A tie counts as one half.
- `score_report` has the keys `accuracy`, `precision`, `recall`, `f1` and `auc`.
- `smallest_good_enough` gets a dict from model size to score. It returns the smallest size whose score is at most `tolerance` below the best score.
- `MessyClassifier` accepts raw rows. It uses the fewest features that score well. After `fit` it exposes `dropped` (column to reason), `features` (the chosen features, strongest first) and `cv_scores` (number of features to validation AUC).
- `run_experiment` cleans, splits, trains and scores once on the held-out rows. It returns the keys `model`, `scores` and `baseline`. The baseline gives every row the share of positives in the training rows.

## Examples

The source shows no example. All of these were written for this bank, and the data is synthetic.

**Example 1, cleaning:** The label column is `risky`.

| id | amount | country | risky |
|---|---|---|---|
| `a1` | `$1,200.50` | ` US` | `Yes` |
| `a2` | `n/a` | `us` | `no` |
| `a2` | `N/A` | `US ` | `No` |
| `a3` | `75` | (empty) | `0` |
| `a4` | `60` | `DE` | (empty) |
| `a5` | `90%` | `de` | `TRUE` |

The result has four rows. The third row repeats the second one, and the fifth row has no label.

| id | amount | country | risky |
|---|---|---|---|
| `a1` | `$1,200.50` | `us` | 1 |
| `a2` | `None` | `us` | 0 |
| `a3` | `75` | `None` | 0 |
| `a5` | `90%` | `de` | 1 |

**Example 2, numbers:** `parse_number("$1,200.50")` returns `1200.5`, `parse_number("90%")` returns `0.9`, `parse_number(" Unknown ")` returns `None`, and `parse_number("12,34")` raises `ValueError`.

**Example 3, scores:** The labels are `[1, 0, 1, 0, 0]` and the probabilities are `[0.9, 0.6, 0.5, 0.4, 0.1]`. The accuracy is 0.8, the precision is 2/3, the recall is 1, the F1 is 0.8 and the AUC is 5/6.

**Example 4, model size:** The scores are `{1: 0.5, 2: 0.75, 5: 1.0, 8: 0.875}`. The answer is 5 with tolerance 0, 2 with tolerance 0.25 and 1 with tolerance 0.5.

**Practice data:** `make_messy_rows(600, 0)` in `test_solution.py` creates a synthetic table with all of these defects. It has repeated rows, mixed label words, money signs, missing words, a few far-off values, a customer id, a constant column, a nearly empty column, a noise column and a column named `chargeback`. Ask your interviewer what each column means before you use it.

## Constraints

- The source states no limits. Assume a few thousand rows and a few dozen columns, so the data fits in memory.
- The source does not say which libraries are allowed. A notebook round most likely allows pandas and scikit-learn, so ask. This folder uses only the Python standard library.
- One hour is short. Aim for an honest first score within about 25 minutes, and improve it afterwards.

## Variants

The source reports no variants. These three were written for this bank.

1. **A precision floor:** Write `choose_threshold(labels, probabilities, min_precision)`. It returns the threshold with the highest recall among those with at least the required precision. It returns `None` when no threshold reaches the floor. With labels `[1, 1, 0, 1, 0]` and probabilities `[0.9, 0.8, 0.7, 0.6, 0.2]`, a floor of 0.75 gives 0.6 and a floor of 0.8 gives 0.8.
2. **A split by time:** Write `time_split(rows, time_column, test_fraction=0.25)`. The column holds days such as `2026-01-03`. Every training day must come before every test day.
3. **No model library:** Write `fit_weights(matrix, labels, penalty=1.0)`, which returns `(weights, intercept)`. With score `z = sum(w[j] * x[j]) + intercept` and probability `p = 1 / (1 + exp(-z))`, it minimizes the summed negative log-probability of the true labels plus `(penalty / 2) * sum(w[j] ** 2)`.

## Follow-ups

The source reports no follow-ups. These are the ones I would expect.

1. Why did you choose this model and not gradient-boosted trees?
2. Which steps may learn from the test rows, and how does leakage enter?
3. The positives are 1% of the rows. What changes?
4. How do you know that a missing cell is only a gap and not a signal?
5. Two features carry nearly the same information. What happens to your feature selection?
6. How sure are you that the model beats the baseline?
7. What would you do with one more day, and what would you watch in production?

## Assumptions

- **Cell text:** Any non-string cell is first turned into text with `str`. `True` is therefore a valid label and an invalid number.
- **Number format:** Only the ten ASCII digits count. Commas must separate groups of three digits. A sign comes before the dollar sign. A cell with both a dollar sign and a percent sign is invalid, and so are infinite values.
- **Repeated rows:** Rows are compared on every column, including the label. `$5` and `5` differ, because numbers are still text at that point. Rows with equal features and different labels both stay. An id column makes it safe to call an exact repeat an error.
- **Ragged rows:** A column that a row lacks is `None` in that row. Columns keep the order in which they first appear. A nonempty table without the label column raises `ValueError`, and an empty table returns an empty list.
- **Split sizes:** Each class sends `floor(count * test_fraction + 0.5)` rows to the test part, with at least 1 row in each part. Each class needs 2 rows. Both parts keep the input order. The fraction must lie strictly between 0 and 1.
- **Numeric column:** A column is numeric when at least 90% of its present training cells are numbers. In such a column, a cell that is not a number counts as missing. So does a number beyond $10^{100}$ in size, because its square could overflow.
- **Screening rules:** `constant` means one distinct value, and missing counts as a value. `mostly missing` means a missing share strictly above `max_missing`. `identifier` means a text column where strictly more than half of the present cells are distinct. A numeric id is not detected, so list it in `exclude`.
- **Numeric features:** A numeric column gives the feature `name` and the feature `name:missing`, which is 0 or 1. The fill value is the training median. Values are capped at 3 interquartile ranges beyond the quartiles, using linear interpolation between sorted values. The cap is skipped when the quartiles are equal. The result is then shifted and scaled with the training mean and population standard deviation, both taken after filling and capping.
- **Category features:** A category with at least 5 training rows gives the feature `name=value`, in sorted order. The features `name:other` and `name:missing` follow. An unseen category counts as `other`.
- **Constant features:** A feature with one value on all training rows is left out.
- **Size tolerance:** `smallest_good_enough` allows an extra $10^{-12}$ for rounding, so a gap of 0.4 to 0.3 fits a tolerance of 0.1.
- **Leakage cutoff:** A column is a suspect when the AUC of any of its features is at least `cutoff` or at most `1 - cutoff`. It is a prompt for a question, and a person decides. Columns that `screen_columns` rejects are not checked.
- **Exclude list:** Those columns appear in `dropped` with the reason `excluded`. An unknown name or the label itself raises `ValueError`.
- **Feature strength:** The strength of a feature is the distance of its AUC from 0.5 on the training rows. A tie keeps the column order.
- **Threshold tie:** A probability equal to the threshold counts as a positive guess. When two thresholds have equal recall, `choose_threshold` returns the higher one. Precision equal to the floor is accepted.
- **Empty guess:** Precision is 0 when no row is flagged.
- **Labels and classes:** The scoring, splitting and training functions raise `ValueError` for labels other than 0 and 1, and when one class is absent.
- **Time ties:** All rows of one day stay on the same side. The nominal test size is `floor(n * test_fraction + 0.5)` with a minimum of 1, and the first test day pulls in all of its rows. A missing or invalid day raises `ValueError`, and so does a split that leaves no training row.
- **Penalty:** It must be positive, and it does not apply to the intercept.
- **Scale of the matrix:** `fit_weights` expects features of ordinary size, such as the ones that `FeatureBuilder` returns. With values near $10^6$ or more and a tiny penalty, the penalty can vanish in rounding. The function then raises `ValueError`, because no unique step is left.
