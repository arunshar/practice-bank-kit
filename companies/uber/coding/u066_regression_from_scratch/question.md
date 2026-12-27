# u066: Regression from scratch

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Difficulty:** not tagged
- **Roles:** MLE and Applied Scientist
- **Level:** not given
- **Round:** onsite ML coding, length not given
- **Reported month:** not given. The trend guide was published in Nov 2026.
- **Mentions:** at least 1. The guide counts 3 mentions of the whole "ML coding from scratch" round in the six months before May 2026 and 0 from May to Oct 2026. It names this task as one example of that round.
- **Source:** a reported Uber interview (month not given). Parts of the answer are adapted from two answered questions in the Waymo bank (w033 and w034).

Only a short mention was available. The guide names the task in a few words, and it gives no statement, no signature and no example. It does not say whether linear or logistic regression was asked. The statement below is my standard form of the task, and it covers both.

## Problem

You have n rows with d numeric features each, and one numeric target per row. Fit a linear model without any ML library. The prediction for a row `x` is the sum of `x[j] * weights[j]` over the features, plus `intercept`.

Fit the model in two ways, and then use it on new rows:

```python
fit_linear(X, y) -> (weights, intercept)
fit_linear_gd(X, y, lr=0.1, n_iter=1000, tol=0.0) -> (weights, intercept, losses)
predict(X, weights, intercept) -> predictions
```

- `X` is a list of n rows, and each row is a list of d numbers. `y` is a list of n numbers.
- `fit_linear` returns the model with the smallest sum of squared errors. It uses a direct formula, with no iterative training. It raises `ValueError` when more than one model is best.
- `fit_linear_gd` trains the same model with gradient descent. The loss is the mean squared error over all rows. Training starts with every parameter at zero, and each step moves the parameters by `lr` times the gradient.
- `losses` holds the loss at the start and the loss after every step taken.
- Training stops after `n_iter` steps. It stops earlier once every entry of the gradient, including the one for the intercept, has absolute value at most `tol`.

## Examples

The source has no example. All of these examples are mine.

**Example 1:** `X = [[0], [1], [2]]`, `y = [1, 3, 5]`. `fit_linear` returns `weights = [2]` and `intercept = 1`.

**Example 2:** `X = [[1], [2], [3]]`, `y = [1, 2, 2]`. `fit_linear` returns `weights = [0.5]` and `intercept = 2/3`.

**Example 3:** `X = [[0, 0], [1, 0], [0, 1], [1, 1]]`, `y = [1, 3, 0, 2]`. `fit_linear` returns `weights = [2, -1]` and `intercept = 1`.

**Example 4:** `X = [[1, 1], [2, 2], [3, 3]]`, `y = [2, 4, 6]`. `fit_linear` raises `ValueError`, because the weights `[2, 0]`, `[1, 1]` and `[0, 2]` all fit perfectly.

**Example 5:** The data of Example 1 with `lr = 0.1` and `n_iter = 1`. `fit_linear_gd` returns `weights = [13/15]` and `intercept = 0.6`. The losses are 35/3 and 433/135.

**Example 6:** `predict([[3], [10]], [2], 1)` returns `[7, 21]`.

## Constraints

- The source states no limits. Assume that n can be large and that d is small, from one to a few hundred.
- Use no ML library and no regression routine. The code in this folder uses only the Python standard library.
- The tests compare numbers with a tolerance. They include columns with very different units and a column with a very large common offset.

## Variants

The source reports no variants. These three are mine.

1. **Logistic regression:** Every label is 0 or 1. The model turns the score s into the probability `1 / (1 + exp(-s))` that the label is 1. The loss is the mean negative log-probability of the true label, plus `(l2 / 2)` times the sum of squared weights. The loss must stay correct for very large and very small scores. Write these functions:

   ```python
   sigmoid(z) -> probability
   logistic_loss(X, y, weights, intercept, l2=0.0) -> loss
   fit_logistic(X, y, lr=0.1, n_iter=1000, l2=0.0, tol=0.0) -> (weights, intercept, losses)
   predict_proba(X, weights, intercept) -> probabilities
   predict_label(X, weights, intercept, threshold=0.5) -> labels
   ```

   - `X = [[0], [2]]`, `y = [0, 1]`, `lr = 1`, `n_iter = 1` gives `weights = [0.5]` and `intercept = 0`. The losses are about 0.693147 and 0.503204.
   - `X = [[1000], [-1000]]`, `weights = [1]`, `intercept = 0` has loss 0 for `y = [1, 0]` and loss 1000 for `y = [0, 1]`.
2. **A penalty on large weights:** Write `fit_ridge(X, y, penalty)`. It minimizes the sum of squared errors plus `penalty` times the sum of squared weights. The data of Example 1 with `penalty = 2` gives `weights = [1]` and `intercept = 2`.
3. **Streaming rows:** Write `fit_linear_stream(pairs)`, where `pairs` yields `(row, target)` and can be read only once. It returns the result of `fit_linear` over all rows, and it may not store the rows. The guide says that some 45-minute Uber onsite coding rounds add new requirements such as streaming input or larger data.

## Follow-ups

The source reports no follow-ups. An interviewer is likely to ask these, and the list is mine.

1. How do you choose the learning rate? Write `safe_learning_rate(X)`, which returns `1 / (2 * (1 + s))`. Here `s` is the mean over the rows of the sum of squared entries. Explain why `fit_linear_gd` with this rate never raises the loss. For `X = [[1], [-1]]` the result is 0.25.
2. When do you use the direct formula, and when do you use gradient descent?
3. Why does feature scaling matter?
4. What do you do when features are duplicated or nearly duplicated?
5. Why not train a classifier with squared error?
6. What happens to logistic regression when a line separates the two classes perfectly?
7. How do you train when the data does not fit on one machine, or when it changes over time?
8. You use this model to predict trip times, and a few trips are extreme. What do you change?
9. How do you check that the implementation is correct?

## Assumptions

The source leaves all of these points open. Each line states the choice that the tests use.

- **Which regression:** Linear regression is the base problem, and logistic regression is Variant 1.
- **Numbers:** Entries are ints or floats. A bool, a string, NaN, infinity and an integer too large for a float raise `ValueError`.
- **Shapes:** Empty data, a row with no features, rows of different lengths, and a `y` whose length is not n raise `ValueError`. A target written as `[1]` is refused.
- **Intercept:** Every model has one, and it is never penalized.
- **Ties in the best fit:** `fit_linear`, `fit_ridge` and `fit_linear_stream` raise `ValueError`. A constant column ties with the intercept, so it raises too. A unique fit needs at least d + 1 rows, and exactly that many is allowed.
- **Near ties:** Each feature is centered, and I take the share of its sum of squares that the earlier features do not explain. The fit is refused when that share is at most 1e-10. The limit is my choice. The penalty is added before the check.
- **Gradient descent with ties:** `fit_linear_gd` does not check for ties. It returns the point that it reaches from zero.
- **Error scale:** The direct fit and the ridge penalty use the sum of squared errors. Gradient descent uses the mean, so `lr` does not depend on n. A penalty of `p` in `fit_ridge` matches a penalty of `p / n` times the sum of squared weights on the mean.
- **Stopping rule:** The gradient is checked before each step, and a largest entry exactly equal to `tol` stops the run. With `tol = 0`, only an exactly zero gradient stops it.
- **Zero steps:** `n_iter = 0` returns zero parameters and one loss.
- **Settings:** `lr` must be positive. `l2`, `penalty` and `tol` must be at least 0. `n_iter` must be an int of at least 0. Other values raise `ValueError`.
- **Divergence:** Training raises `FloatingPointError` when the loss or a parameter stops being finite.
- **Labels:** They must equal 0 or 1, and 0.0 and 1.0 are accepted. Labels of -1 and 1 raise `ValueError`. Data with one class only is allowed.
- **Threshold tie:** A probability exactly equal to the threshold gives label 1. The threshold must lie in 0 to 1.
- **Value range:** Nonzero feature values lie roughly between 1e-100 and 1e100 in size, so that their squares fit in double precision.
- **Side effects:** No function changes its inputs.
