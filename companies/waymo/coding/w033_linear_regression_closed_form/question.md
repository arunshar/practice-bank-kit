# w033: Linear regression in closed form

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** phone screen and onsite ML coding, 60 minutes | **Reported month:** May 2026 | **Mentions:** 1 | **Source:** a reported Waymo interview (May 2026)

Only a short summary was available. The K-means page (w001) lists this task as another question of the same round, and it tells candidates to prepare the derivation and the reasons for centering and regularization. The page also says that the recruiter sends reading material before the round, and that all five tasks of the round deserve the same preparation. The signatures, the examples and the edge rules below are mine, and they follow the standard form of the problem.

## Problem

You have n rows with d numeric features each, and one numeric target per row. Fit a linear model from scratch in NumPy. The prediction for a row `x` is `x · weights + intercept`, and the fit must have the smallest possible sum of squared errors over the n rows.

Compute the answer directly from a formula that you derive at the board. Do not use an iterative optimizer, and do not call a library function that fits the regression for you.

Write these two functions:

```python
fit_linear_regression(X, y, fit_intercept=True) -> (weights, intercept)
predict(X, weights, intercept=0.0) -> predictions
```

- `X` has shape (n, d) and holds one row per sample. `y` has shape (n,).
- `weights` has shape (d,) and `intercept` is a float.
- When `fit_intercept` is False, the model has no intercept and the function returns 0.0 for it.
- When more than one answer has the smallest error, the function raises `ValueError`.
- `predict` returns an array of shape (n,).

## Examples

The source has no example. All of these examples are mine.

**Example 1:** `X = [[0], [1], [2]]`, `y = [1, 3, 5]`. The result is `weights = [2]` and `intercept = 1`. The line passes through every point.

**Example 2:** `X = [[1], [2], [3]]`, `y = [1, 2, 2]`. The result is `weights = [0.5]` and `intercept = 2/3`.

**Example 3:** This example uses the data of Example 2 with `fit_intercept=False`. The result is `weights = [11/14]` and `intercept = 0`.

**Example 4:** `X = [[0, 0], [1, 0], [0, 1], [1, 1]]`, `y = [1, 3, 0, 2]`. The result is `weights = [2, -1]` and `intercept = 1`.

**Example 5:** `X = [[1, 1], [2, 2], [3, 3]]`, `y = [2, 4, 6]`. The function raises `ValueError`, because `[2, 0]`, `[1, 1]` and `[0, 2]` all fit perfectly.

## Constraints

- The source states no limits on n or d. Assume that n can be in the millions and that d is at most a few thousand.
- The source asks for NumPy. The K-means page rules out scikit-learn and SciPy, and I assume that the same rule holds here.
- The tests compare numbers with a tolerance. They include columns with very different units and a column with a very large common offset.

## Variants

The source reports no variants. These four are mine.

1. **A penalty on large weights:** Write `fit_ridge(X, y, penalty, fit_intercept=True)`. It minimizes the sum of squared errors plus `penalty` times the sum of squared weights. The intercept is not penalized. The data of Example 1 with `penalty = 2` gives `weights = [1]` and `intercept = 2`.
2. **The same fit by a second route:** Write `fit_second_way(X, y, fit_intercept=True)` with the contract of `fit_linear_regression` and a different computation. The source says that interviewers in this round often ask for a second way to write an algorithm.
3. **An answer when many fits tie:** Write `fit_smallest_weights(X, y, fit_intercept=True)`. Among all fits with the smallest error, it returns the one with the smallest sum of squared weights. The data of Example 5 gives `weights = [1, 1]` and `intercept = 0`.
4. **Data that does not fit in memory:** Write `fit_in_batches(batches)`, where `batches` yields `(X, y)` pairs and can be read only once. It returns the fit with an intercept over all rows. The batches `([[0]], [1])` and `([[1], [2]], [3, 5])` give `weights = [2]` and `intercept = 1`.

## Follow-ups

The first three come from the preparation notes in the source. The rest are mine.

1. Derive the formula and show that it gives the minimum.
2. Why does centering matter?
3. Why does regularization matter?
4. Would you compute the matrix inverse in real code?
5. When would you choose gradient descent?
6. Should you scale the features as well as center them?
7. How do you choose the penalty?
8. What changes when some rows deserve more weight, or when a few targets are extreme outliers?

## Assumptions

- **Input:** `X` must be a non-empty two-dimensional array with at least one feature. `y` must have shape (n,), so a (n, 1) array is refused. NaN and infinity are refused. Each case raises `ValueError`.
- **Error scale:** The error is a sum over rows and not a mean. A penalty for the mean form must be multiplied by n before it is used here.
- **Intercept:** It is never penalized, and it does not count in the size of the weights.
- **Ties in the best fit:** A constant column ties with the intercept, so the fit raises `ValueError` when `fit_intercept` is True. The same column is allowed when `fit_intercept` is False.
- **Few rows:** A unique fit needs at least d + 1 rows with an intercept and at least d rows without one. Exactly that many rows is allowed.
- **Near ties:** "Unique" is judged in double precision after each feature is scaled to unit length. The fit is refused when the condition number of the scaled features is about 1e6 or more. This limit is my choice.
- **Smallest weights:** This variant uses a much looser limit near machine precision, so it still answers in cases that the base function refuses.
- **Penalty:** It must be finite and at least 0. A penalty of 0 gives the base problem, including its `ValueError`. In exact arithmetic a positive penalty always gives one answer. The code applies the near-tie limit after it adds the penalty. So dependent features still raise `ValueError` when the penalty is below about 1e-12 of their centered sum of squares.
- **Batches:** Every batch has at least one row and the same d. An iterable with no batch raises `ValueError`.
- **Value range:** Feature values are of ordinary size, roughly between 1e-100 and 1e100 when they are not zero, so that their squares fit in double precision.
- **Prediction:** `predict` refuses NaN and infinity in the weights and in the intercept.
- **Side effects:** No function changes its input arrays.
