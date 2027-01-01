# j050: Neural network with two labels on tabular data

**Kind:** coding | **Topic:** ML coding from scratch | **Difficulty:** medium | **Roles:** MLE | **Level:** untagged | **Round:** phone screen, 45 minutes | **Reported:** Oct 2025 (last asked 7 Oct 2025) | **Mentions:** 1 (a single report)

**Source:** a reported Stripe interview (Oct 2025). The task, the rules of the round, the four steps, the metrics and the first four follow-ups come from the source. The source gives no dataset and no input or output examples, so the class and function names, the exact rules and all examples below are ours.

## Problem

**The reported round:** You get a table of data and train one neural network with two targets. Two things are graded. The code must work, and you must give clear reasons for what you do with the data and for the shape of the model.

- You have 45 minutes on your own computer, and you share your screen.
- You may use PyTorch, TensorFlow or a similar library, and you may read official documentation. AI helpers are not allowed.
- A target can be a number or a category. The worked example in the source has one target of each kind, which are a number and a yes/no label.

The round has four steps:

1. **Explore the data out loud:** Name the number of rows and columns, the columns with missing values, the type of each target, and the text columns.
2. **Prepare the data:** Handle missing values, remove columns that should not be used, turn text into numbers, and scale the numbers. Say why you make each choice.
3. **Build the model:** Use one or two hidden layers of 64 or 128 units. Set up the output and the loss for both targets.
4. **Check the results:** Split the rows into 80% for training and 20% for testing, and train for 50 to 100 epochs. Print the mean squared error (MSE) and $R^2$ for a number, and the accuracy and F1 for a category.

**The practice version:** You write the same path with the Python standard library only, so that you see what a library does for you. The rows describe merchants, one dictionary per row. Some cells are missing. Each row has a pair of targets, for example the next month's `volume` in dollars and whether the merchant will `churn`.

**Part 1, split the rows:** Write `split_rows(groups, test_fraction=0.2, seed=0) -> (train_indices, test_indices)`. Both lists are sorted, and together they hold each row once. `groups` holds one key per row, such as the yes/no label. Each key must keep about the same share on both sides. The exact counts are in Assumptions.

**Part 2, choose the numeric columns:** Write `select_numeric(rows, columns, max_correlation=0.95)`. It returns the columns to keep, in the given order.

- Drop a column when all of its known values are equal.
- Drop a column when the size of its correlation with an earlier kept column is greater than `max_correlation`.

**Part 3, clean and scale:** Write a class `TableEncoder(numeric, categorical)`, where both arguments are lists of column names.

- `fit(rows)` learns what it needs from the training rows and returns the encoder.
- `transform(rows)` returns one list of floats per row, and it uses only what `fit` learned.
- `feature_names` is the list of output column names, in order.

Numeric columns come first, in the given order, and then the categorical columns.

| input column | output columns |
|---|---|
| numeric `c` | `c` holds the scaled value, and `c_missing` holds 1.0 when the cell was missing and 0.0 otherwise |
| categorical `c` | `c=v` for each training value `v` in sorted order, then `c=<other>` for a missing or unseen value |

A missing number is filled with the median of the known training values. The filled column is then scaled with its training mean and its population standard deviation.

Also write a class `TargetScaler()` for the numeric target. `fit(values)` learns the mean and the population standard deviation of the training targets. `transform(values)` scales targets, and `restore(values)` turns scaled predictions back into the original unit.

**Part 4, build the network:** Write a class `TwoLabelNetwork(n_features, hidden, seed=0, targets=("number", "binary"))`. One hidden layer with ReLU units feeds both outputs. The output for a number is a linear function of the hidden values. The output for a yes/no label is a linear function followed by a sigmoid.

- `predict(features)` returns one pair per row, which holds the number and the probability of 1.
- `loss(features, labels)` returns the MSE of the number plus the binary cross-entropy of the yes/no label. Each part is averaged over the rows.
- `gradient(features, labels)` returns the derivative of that loss for every parameter, as one flat list.
- `parameters()` and `set_parameters(values)` read and replace the parameters, in the same flat order.

The flat order is the hidden weights (one hidden unit after another), the hidden biases, the weights and bias of output 1, and then the weights and bias of output 2.

**Part 5, train and evaluate:** Add `fit(features, labels, epochs, learning_rate=0.01, batch_size=32, seed=0)`. It updates the parameters and returns the loss on all given rows after each epoch. Then write the two score functions.

- `regression_scores(targets, predictions)` returns `(mse, r_squared)`.
- `classification_scores(labels, probabilities, threshold=0.5)` returns `(accuracy, f1)`. A probability above the threshold predicts 1.

## Examples

All examples are ours.

**Example 1 (Part 2):** `cents` is 100 times `amount` on the rows where both are known, and `region` has one known value.

```python
rows = [
    {"amount": 10, "cents": 1000, "tries": 1, "region": 7},
    {"amount": 25, "cents": 2500, "tries": 3, "region": 7},
    {"amount": 30, "cents": "",   "tries": 1, "region": 7},
    {"amount": 90, "cents": 9000, "tries": 2, "region": None},
]
select_numeric(rows, ["amount", "cents", "tries", "region"])   # ["amount", "tries"]
```

**Example 2 (Part 3):**

```python
rows = [
    {"amount": 10,   "country": "US"},
    {"amount": None, "country": "BR"},
    {"amount": "30", "country": "US"},
]
encoder = TableEncoder(["amount"], ["country"]).fit(rows)
encoder.feature_names
# ["amount", "amount_missing", "country=BR", "country=US", "country=<other>"]
encoder.transform(rows)
# [[-1.224745, 0, 0, 1, 0],
#  [ 0.0,      1, 1, 0, 0],
#  [ 1.224745, 0, 0, 1, 0]]
encoder.transform([{"amount": 40, "country": "FR"}])
# [[2.449490, 0, 0, 0, 1]]
```

**Example 3 (Part 3):**

```python
scaler = TargetScaler().fit([100, None, 300])   # mean 200, deviation 100
scaler.transform([100, None, 300, 500])         # [-1, None, 1, 3]
scaler.restore([-1, 0, 2.5])                    # [100, 200, 450]
```

**Example 4 (Part 4):** The network has 2 features and 2 hidden units.

```python
network = TwoLabelNetwork(2, 2)
network.set_parameters([1, 0,  0, 1,  0, 0,   1, 0, 0,   0.5, 1, -1])
features = [[2.0, -5.0]]
labels = [(3.0, 1)]
network.predict(features)            # [(2.0, 0.5)]
network.loss(features, labels)       # 1.693147, which is 1 + ln 2
network.gradient(features, labels)
# [-4.5, 11.25,  0, 0,  -2.25, 0,   -4, 0, -2,   -1, 0, -0.5]
```

**Example 5 (Part 5):**

```python
regression_scores([2, 4, 6, 8], [3, 4, 6, 7])                      # (0.5, 0.9)
classification_scores([1, 0, 1, 0, 0], [0.9, 0.8, 0.5, 0.1, 0.2])  # (0.6, 0.5)
```

## Constraints

- The source gives no sizes. Plan for a table that fits in memory, with tens of columns.
- This version must train a few hundred rows in seconds without any library.
- The same seed and the same input must give the same result.
- `predict` and `loss` must stay finite for very large outputs, such as 1000 or -1000.
- Bad input raises `ValueError`. Assumptions lists the cases.

## Variants

Variant 1 is a practice task that the source suggests. Variant 2 is the version that this bank used before the full statement was available. Variants 3 to 5 are ours too.

1. **Raw against scaled target:** Train the same network twice, once with the number in dollars and once with the output of `TargetScaler`. Compare the scores in dollars, and explain the difference.
2. **Two yes/no labels:** Pass `targets=("binary", "binary")`. The loss is now the sum of two cross-entropies. In Example 6 below, both labels share one hidden layer.
3. **Missing labels:** One of the two targets may be `None`, for example because a dispute has not had time to arrive. Such a row must still help the other target.
4. **Rare positives and unequal targets:** Add `loss_weights=(1.0, 1.0)` and `positive_weights=(1.0, 1.0)` to the constructor. The first scales the loss of each target. The second scales the loss of the positive rows of a yes/no label. Then write `average_precision(labels, scores)` to judge a label with few positives.
5. **A label with several classes:** A target may also be an integer $k \ge 2$. It is a label with classes $0$ to $k-1$, and its prediction is a list of $k$ probabilities that sum to 1.

**Example 6 (Variant 2):**

```python
network = TwoLabelNetwork(2, 2, targets=("binary", "binary"))
network.set_parameters([1, 0,  0, 1,  0, 0,   1, 0, 0,   0, 1, 0])
features = [[1.098612, -5.0]]        # the first value is ln 3
labels = [(1, 0)]
network.predict(features)            # [(0.75, 0.5)]
network.loss(features, labels)       # 0.980829
network.gradient(features, labels)
# [-0.274653, 1.25,  0, 0,  -0.25, 0,   -0.274653, 0, -0.25,   0.549306, 0, 0.5]
```

**Example 7 (Variant 4):**

```python
average_precision([1, 0, 1, 0], [0.9, 0.8, 0.7, 0.1])   # 0.833333
average_precision([1, 0], [0.5, 0.5])                   # 0.5
```

## Follow-ups

The first four come from the source, and the rest are ours.

1. How would you improve the settings of the model and of the training?
2. One of the two targets turns out to be far harder than the other. What do you try?
3. What changes when the table has 10 times more rows?
4. The model is in production. Which signals do you track, and what did you check before the launch?
5. Which parts of the data would you look at before you write the model, and what would each finding change?
6. When would you use one network for both targets, and when would you use two separate networks?
7. How do you choose the two loss weights?
8. How do you know that your gradient code is right?
9. The yes/no label is positive in about 1% of rows. What changes in training, in the metric and in the final decision?
10. Would you use a neural network for this table at all?
11. How do you stop the model from overfitting?
12. How would you handle a categorical column with 50,000 values?

## Assumptions

1. **Targets:** A number is a finite integer or float. A yes/no label is the integer 0 or 1, and a label with $k$ classes is an integer from 0 to $k-1$. `True` counts as 1 and `False` as 0 in a label, but a boolean is not a number. Any other value apart from `None` raises `ValueError`.
2. **Missing numbers in the table:** `None`, NaN, blank text and the words `na`, `n/a`, `nan`, `null` and `none` in any letter case are missing. Other text that is not a plain ASCII decimal number raises `ValueError`. An infinite value and a number that is too large for a float also raise it.
3. **Missing categories:** Only `None`, NaN and blank text are missing. The text `NA` stays a real value, because it is the country code of Namibia. Values are turned into text and trimmed, and letter case is kept.
4. **Size of numbers:** Nonzero numbers are expected to lie between about $10^{-150}$ and $10^{150}$ in size. Nothing is promised for values outside that range, because their squares overflow or vanish.
5. **Degenerate columns:** A numeric column with no known training value is filled with 0. A column with zero spread is divided by 1, so its training values become 0. `TargetScaler` treats a constant target in the same way, and it needs at least one known value.
6. **Absent columns:** A row that lacks a named column raises `ValueError`, because a typing mistake would otherwise look like missing data. Fitting or selecting on zero rows, or calling `transform` of the encoder before `fit`, also raises it. A `TargetScaler` that was never fitted leaves the numbers as they are.
7. **Column choice:** The correlation is Pearson's, over the rows where both cells are known. Fewer than 3 such rows, or a column that is constant on them, never cause a drop. A correlation that equals the limit keeps the column. A column with no known value is dropped. IDs, dates and leaking columns are your decision, and the function cannot see them.
8. **Split counts:** Take a group of $g$ rows with the same key. Its test count is $\lfloor g f + 0.5 \rfloor$ for the fraction $f$, so an exact half rounds up. The fraction is taken as it is written in decimal. A group of 2 or more rows keeps at least one row on each side. A group of 1 row goes to training. The fraction must lie strictly between 0 and 1.
9. **Split keys:** A key is `None`, an integer, text or a tuple of those. A float raises `ValueError`, because a numeric target would make a group out of almost every row.
10. **ReLU at zero:** The derivative at exactly 0 is 0.
11. **Averaging:** The loss of each target is the sum over its known rows divided by the number of its known rows. The squared error has no factor of one half. The positive weight changes the sum only, so the divisor stays the same. A target with no known row adds 0.
12. **Weights:** Loss weights must be finite and at least 0. Positive weights must be finite and above 0, and only a yes/no label accepts a value other than 1.0.
13. **Shapes:** `predict([])` returns an empty list. `loss`, `gradient` and `fit` need at least one row and equal lengths. Every feature row must have `n_features` finite values.
14. **Training method:** Any update rule is allowed. The tests ask for a training loss below 0.05 on four rows after 600 epochs at rate 0.02, so a very slow rule fails them. Zero epochs is legal and returns an empty list. A last batch may be smaller than `batch_size`.
15. **Scores:** $R^2$ is 1 minus the sum of squared errors over the sum of squared distances from the mean target. It needs at least two different targets, and it raises `ValueError` otherwise. F1 is 0 when there is no correct positive prediction. All score functions need equal lengths and at least one row.
16. **Average precision:** Rows with equal scores enter together as one step. The result is the sum over the steps of the gain in recall times the precision after that step. It needs at least one positive label, and it raises `ValueError` otherwise.
17. **Several classes, flat order:** Such an output stores its weights one class after another, and then its $k$ biases.
