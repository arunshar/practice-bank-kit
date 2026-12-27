# j050: Neural network with two labels on tabular data

**Kind:** coding | **Topic:** ML coding from scratch | **Difficulty:** untagged | **Roles:** MLE | **Level:** untagged | **Round:** coding, 45 minutes | **Reported:** month untagged | **Mentions:** 1 (a single report)

**Source:** a reported Stripe interview (month untagged). Only a short summary was available. It says that the candidate builds one neural network that predicts two labels together from a table, and that the interviewer grades the working code and the explanation of the data analysis and the modeling choices. The visible tags are PyTorch, classification, feature engineering and data cleaning. Three more tags are hidden.

**What is rebuilt:** The table, the label types, the class and function names, every rule and every example below are ours. The real round probably lets you use PyTorch. This version uses only the Python standard library, so that you write each step yourself. `solution.md` also holds a PyTorch version.

## Problem

You receive a table of merchants, one dictionary per row. Some columns are numeric and some are categorical, and some cells are missing. Each row has two yes/no labels, for example `is_fraud` and `has_dispute`. Build the full path from raw rows to a trained network, and explain each choice as you go.

**Part 1, clean the table:** Write a class `TableEncoder(numeric, categorical)`, where both arguments are lists of column names.

- `fit(rows)` learns what it needs from the training rows and returns the encoder.
- `transform(rows)` returns one list of floats per row, and it uses only what `fit` learned.
- `feature_names` is the list of output column names, in order.

Numeric columns come first, in the given order, and then the categorical columns.

| input column | output columns |
|---|---|
| numeric `c` | `c` holds the scaled value, and `c_missing` holds 1.0 when the cell was missing and 0.0 otherwise |
| categorical `c` | `c=v` for each training value `v` in sorted order, then `c=<other>` for a missing or unseen value |

A missing number is filled with the median of the known training values. The filled column is then scaled with its training mean and its population standard deviation.

**Part 2, split the rows:** Write `split_rows(labels, valid_fraction, seed) -> (train_indices, valid_indices)`. Both lists are sorted, and together they hold each row once. Each combination of the two labels must keep about the same share on both sides. The exact counts are in Assumptions.

**Part 3, build the network:** Write a class `TwoLabelNetwork(n_features, hidden, seed=0)`. One hidden layer with ReLU units feeds both outputs. Each output is a linear function of the hidden values, followed by a sigmoid.

- `predict(features)` returns one pair of probabilities per row.
- `loss(features, labels)` returns the cross-entropy of label 1, averaged over the rows, plus the same value for label 2.
- `gradient(features, labels)` returns the derivative of that loss for every parameter, as one flat list.
- `parameters()` and `set_parameters(values)` read and replace the parameters, in the same flat order.

The flat order is the hidden weights (one hidden unit after another), the hidden biases, the weights and bias of output 1, and then the weights and bias of output 2.

**Part 4, train and evaluate:** Add `fit(features, labels, epochs, learning_rate=0.01, batch_size=32, seed=0)`. It updates the parameters and returns the loss on all given rows after each epoch. Then write `average_precision(labels, scores)` to judge each label on the validation rows.

## Examples

All examples are ours.

**Example 1 (Part 1):**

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

**Example 2 (Part 3):** The network has 2 features and 2 hidden units.

```python
network.set_parameters([1, 0,  0, 1,  0, 0,   1, 0, 0,   0, 1, 0])
features = [[1.098612, -5.0]]        # the first value is ln 3
labels = [(1, 0)]
network.predict(features)            # [(0.75, 0.5)]
network.loss(features, labels)       # 0.980829
network.gradient(features, labels)
# [-0.274653, 1.25,  0, 0,  -0.25, 0,   -0.274653, 0, -0.25,   0.549306, 0, 0.5]
```

**Example 3 (Part 4):**

```python
average_precision([1, 0, 1, 0], [0.9, 0.8, 0.7, 0.1])   # 0.833333
average_precision([1, 0], [0.5, 0.5])                   # 0.5
```

## Constraints

- The source gives no sizes. Plan for a table that fits in memory, with tens of columns.
- This version must train a few hundred rows in seconds without any library.
- The same seed and the same input must give the same result.
- `predict` and `loss` must stay finite for very large outputs, such as 1000 or -1000.
- Bad input raises `ValueError`. Assumptions lists the cases.

## Variants

1. **Missing labels:** One of the two labels may be `None`, for example because a dispute has not had time to arrive. Such a row must still help the other label.
2. **Rare positives and unequal labels:** Add `loss_weights=(1.0, 1.0)` and `positive_weights=(1.0, 1.0)` to the constructor. The first scales each label's loss. The second scales the loss of the positive rows of a label.
3. **A label with several classes:** Add `head_sizes=(1, 1)` to the constructor. Size 1 is a yes/no label. Size $k \ge 2$ is a label with classes $0$ to $k-1$, and its prediction is a list of $k$ probabilities that sum to 1.

These variants are ours. The source shows none.

## Follow-ups

These follow-ups are ours. The source shows none, but it says that the explanation is graded.

1. Which parts of the data would you look at before you write the model, and what would each finding change?
2. Why use one network for both labels, and when would you use two separate models?
3. How do you choose the two loss weights?
4. How do you know that your gradient code is right?
5. Fraud is about 1% of rows. What changes in training, in the metric and in the final decision?
6. Would you use a neural network for this table at all?
7. How do you stop the model from overfitting?
8. How would you handle a categorical column with 50,000 values?
9. What would you check before this model scores live payments?

## Assumptions

1. **Labels:** Both labels are yes/no in the base problem, stored as the integers 0 and 1. A negative label, a label above the range, or a value that is not an integer raises `ValueError`.
2. **Missing numbers:** `None`, NaN, blank text and the words `na`, `n/a`, `nan`, `null` and `none` in any letter case are missing. Other text that is not a plain ASCII decimal number raises `ValueError`. An infinite value and a number that is too large for a float also raise it.
3. **Missing categories:** Only `None`, NaN and blank text are missing. The text `NA` stays a real value, because it is the country code of Namibia. Values are turned into text and trimmed, and letter case is kept.
4. **Degenerate columns:** A numeric column with no known training value is filled with 0. A column with zero spread is divided by 1, so its training values become 0.
5. **Absent columns:** A row that lacks a named column raises `ValueError`, because a typing mistake would otherwise look like missing data. Fitting on zero rows, or calling `transform` before `fit`, also raises it.
6. **Split counts:** Take a group of $g$ rows with the same label pair. Its validation count is $\lfloor g f + 0.5 \rfloor$ for the fraction $f$, so an exact half rounds up. The fraction is taken as it is written in decimal. A group of 2 or more rows keeps at least one row on each side. A group of 1 row goes to training. The value `None` counts as its own label value. A negative or non-integer label raises `ValueError`. The fraction must lie strictly between 0 and 1.
7. **ReLU at zero:** The derivative at exactly 0 is 0.
8. **Averaging:** Each label's loss is the sum over its known rows divided by the number of its known rows. The positive weight changes the sum only, so the divisor stays the same. A label with no known row adds 0.
9. **Weights:** Loss weights must be finite and at least 0. Positive weights must be finite and above 0, and a label with several classes accepts only 1.0.
10. **Shapes:** `predict([])` returns an empty list. `loss`, `gradient` and `fit` need at least one row and equal lengths. Every feature row must have `n_features` finite values.
11. **Training method:** Any update rule is allowed. The tests ask for a training loss below 0.05 on four rows after 600 epochs at rate 0.02, so a very slow rule fails them. Zero epochs is legal and returns an empty list. A last batch may be smaller than `batch_size`.
12. **Average precision:** Rows with equal scores enter together as one step. The result is the sum over the steps of the gain in recall times the precision after that step. It needs at least one positive label, and it raises `ValueError` otherwise.
13. **Several classes, flat order:** Such an output stores its weights one class after another, and then its $k$ biases.
