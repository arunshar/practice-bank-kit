# u066: Regression from scratch

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Difficulty:** medium
- **Roles:** MLE and research scientist
- **Level:** not given
- **Round:** onsite ML coding or phone screen, 60 minutes
- **Reported month:** last asked in Apr 2026
- **Mentions:** at least 1. The frequency label of the whole "ML coding from scratch" round is "medium", and the page links four reports of that round (Aug 2025 to Apr 2026). A trend guide counts 3 mentions of that round in the six months before May 2026 and 0 from May to Oct 2026.
- **Source:** a reported Uber interview (Apr 2026). Parts of the answer are adapted from two answered questions in the Waymo bank (w033 and w034).

The interviewer picks one of four tasks for this round. This entry holds the regression task. Entry u067 holds the Markov text generator, u114 holds the choice of shuttle pickup points, and u144 holds multi-head self-attention.

## Problem

Write linear regression and logistic regression from scratch in Python with NumPy. Derive each gradient on the whiteboard before you code. The source says that the derivation counts as much as the code, and that candidates failed with correct code because they could not justify the gradient.

`X` is a NumPy array of shape `(n, d)`, and `y` has shape `(n,)`. A model has weights `w` of shape `(d,)` and one intercept `b`.

**Part 1, direct fit:** Fit linear regression with the normal equations. The source names no function for this part, so this bank uses `fit_normal_equations(X, y)`. It returns `(w, b)` with the smallest mean squared error.

**Part 2, linear regression with gradient descent:**

```python
class LinearRegressionGD:
    def __init__(self, lr: float = 0.01, epochs: int = 1000): ...
    def fit(self, X, y) -> None: ...
    def predict(self, X) -> np.ndarray: ...
    def loss(self, X, y) -> float: ...            # mean squared error
```

**Part 3, logistic regression with mini-batch gradient descent:** The labels are 0 or 1.

```python
class LogisticRegressionGD:
    @staticmethod
    def sigmoid(z): ...
    def fit(self, X, y) -> None: ...
    def predict_proba(self, X) -> np.ndarray: ...
    def loss(self, X, y) -> float: ...            # mean log loss
    def predict(self, X, threshold: float = 0.5) -> np.ndarray: ...
```

Both classes start with every parameter at zero. Your code must stay finite for very large scores, and it must never take the logarithm of zero.

The source shows only the parameters above. This bank adds four optional ones to both constructors, because Part 3 and the follow-ups need them:

| Parameter | Default | Meaning |
|---|---|---|
| `batch_size` | `None` | the number of rows for one update, or all rows for `None` |
| `l2` | `0.0` | adds `(l2 / 2)` times the sum of squared weights to the training objective |
| `tol` | `None` | stops the training early (follow-up 3) |
| `seed` | `0` | fixes the order in which mini-batches take the rows |

After `fit`, the attributes `w` and `b` hold the model. The list `history` holds the training objective before the first epoch and after each epoch.

## Examples

**Example 1 (from the source):** `X = [[1.0], [2.0], [3.0]]` and `y = [2.0, 4.0, 6.0]`. After enough epochs, `LinearRegressionGD` gives `w` near 2 and `b` near 0.

These examples are mine.

**Example 2:** The data of Example 1 with `epochs = 1` gives `w = [0.56 / 3]` and `b = 0.08`. The loss before training is 56/3. With the default 1000 epochs, `w` is about 1.971 and `b` is about 0.066. With 5000 epochs, both are within 0.00001 of the exact answer.

**Example 3:** `LogisticRegressionGD(lr=1, epochs=1)` on `X = [[0], [2]]`, `y = [0, 1]` gives `w = [0.5]` and `b = 0`. The loss goes from about 0.693147 to 0.503204. The probabilities are then 0.5 and about 0.731, so `predict` returns `[1, 1]`.

**Example 4:** `fit_normal_equations([[1], [2], [3]], [1, 2, 2])` returns `w = [0.5]` and `b = 2/3`.

## Constraints

- NumPy is allowed. The interviewer forbids `sklearn`, `torch.nn` and every helper that does the mathematics for you.
- About 10 of the 60 minutes go to your background and to ML knowledge questions, so about 40 minutes remain for code. A clean approximate solution is better than an unfinished perfect one.
- The source states no limits on n and d. Assume that n can be large and that d is at most a few hundred.

## Variants

1. **Practice form without NumPy (this bank's own):** The bank first rebuilt this question from a short mention, and that version stays here as extra practice. It uses lists, the standard library and plain functions. The mean is used for gradient descent, and the sum of squared errors is used for the direct fit.

   ```python
   fit_linear(X, y) -> (weights, intercept)                                  # direct formula
   fit_linear_gd(X, y, lr=0.1, n_iter=1000, tol=0.0) -> (weights, intercept, losses)
   predict(X, weights, intercept) -> predictions
   sigmoid(z) -> probability                                                 # one number
   logistic_loss(X, y, weights, intercept, l2=0.0) -> loss                   # no clipping
   fit_logistic(X, y, lr=0.1, n_iter=1000, l2=0.0, tol=0.0) -> (weights, intercept, losses)
   predict_proba(X, weights, intercept) -> probabilities
   predict_label(X, weights, intercept, threshold=0.5) -> labels
   ```

   | Call | Result |
   |---|---|
   | `fit_linear([[0], [1], [2]], [1, 3, 5])` | `[2]` and `1` |
   | `fit_linear([[0, 0], [1, 0], [0, 1], [1, 1]], [1, 3, 0, 2])` | `[2, -1]` and `1` |
   | `fit_linear([[1, 1], [2, 2], [3, 3]], [2, 4, 6])` | `ValueError`, because `[2, 0]`, `[1, 1]` and `[0, 2]` all fit perfectly |
   | `fit_linear_gd([[0], [1], [2]], [1, 3, 5], lr=0.1, n_iter=1)` | `[13/15]`, `0.6` and the losses 35/3 and 433/135 |
   | `predict([[3], [10]], [2], 1)` | `[7, 21]` |
   | `logistic_loss([[1000], [-1000]], [1, 0], [1], 0)` | 0 |
   | `logistic_loss([[1000], [-1000]], [0, 1], [1], 0)` | 1000 |

2. **A penalty on large weights (mine, practice form):** Write `fit_ridge(X, y, penalty)`. It minimizes the sum of squared errors plus `penalty` times the sum of squared weights. `X = [[0], [1], [2]]`, `y = [1, 3, 5]` with `penalty = 2` gives `weights = [1]` and `intercept = 2`.
3. **Streaming rows (mine, practice form):** Write `fit_linear_stream(pairs)`, where `pairs` yields `(row, target)` and can be read only once. It returns the result of `fit_linear` over all rows, and it may not store the rows. The trend guide says that some 45-minute Uber onsite coding rounds add new requirements such as streaming input or larger data.

## Follow-ups

The first three come from the source.

1. Add an L2 penalty to both models.
2. Explain why logistic regression is a linear model on the scale of the log-odds.
3. Replace the fixed number of epochs with a stop rule that watches the change of the loss. Use `tol`: training stops after an epoch that changed the objective by at most `tol`.

The next ones are mine.

4. How do you choose the learning rate? Write `safe_learning_rate(X)`, which returns `1 / (2 * (1 + s))`. Here `s` is the mean over the rows of the sum of squared entries. Explain why full-batch linear training with this rate never raises the loss. For `X = [[1], [-1]]` the result is 0.25.
5. When do you use the direct formula, and when do you use gradient descent?
6. Why does feature scaling matter?
7. What do you do when features are duplicated or nearly duplicated?
8. Why not train a classifier with squared error?
9. What happens to logistic regression when a line separates the two classes perfectly?
10. How do you train when the data does not fit on one machine, or when it changes over time?
11. You use this model to predict trip times, and a few trips are extreme. What do you change?
12. How do you check that the implementation is correct?

## Assumptions

**Reported form:**

- **Loss and penalty:** `loss` returns the plain mean loss without the penalty. The training objective and `history` include the penalty. The intercept is never penalized.
- **Extreme scores:** `sigmoid` accepts every finite score, returns a value from 0 to 1, and causes no overflow warning. In `loss`, a probability below 1e-12 for the true label counts as 1e-12, so one row adds at most about 27.6.
- **Epoch and batch:** One epoch uses every row once. Mini-batches take the rows in a new random order in each epoch. The last batch can be smaller, and its gradient is the mean over its own rows. A batch size above n means all rows.
- **Stop rule:** A change exactly equal to `tol` stops the training. With `tol = None`, every epoch runs.
- **Direct fit:** `fit_normal_equations` also takes an optional `l2` with the same meaning as above. It raises `ValueError` when `l2` is 0 and more than one answer is best. To test this, it centers the columns, scales them to unit length, and refuses the fit when a column has no spread or when the smallest singular value is at most 1e-5.
- **Threshold tie:** A probability exactly equal to the threshold gives label 1. The threshold must lie in 0 to 1.
- **Bad input:** Empty data, wrong shapes, NaN, infinity, a label other than 0 or 1, and a parameter outside its range raise `ValueError`. A `y` of shape `(n, 1)` is refused. Data that NumPy can convert to floats is accepted.
- **Order of calls:** `predict`, `predict_proba` and `loss` raise `RuntimeError` before the first successful `fit`.
- **Divergence:** `fit` raises `FloatingPointError` when the objective or a parameter is not finite after an epoch. The model then keeps its earlier parameters.

**Practice form:**

- **Numbers:** Entries are ints or floats. A bool, a string, NaN, infinity and an integer too large for a float raise `ValueError`.
- **Shapes:** Empty data, a row with no features, rows of different lengths, and a `y` whose length is not n raise `ValueError`. A target written as `[1]` is refused.
- **Intercept:** Every model has one, and it is never penalized.
- **Ties in the best fit:** `fit_linear`, `fit_ridge` and `fit_linear_stream` raise `ValueError`. A constant column ties with the intercept, so it raises too. A unique fit needs at least d + 1 rows, and exactly that many is allowed.
- **Near ties:** Each feature is centered, and I take the share of its sum of squares that the earlier features do not explain. The fit is refused when that share is at most 1e-10. The limit is my choice. The penalty is added before the check.
- **Gradient descent with ties:** `fit_linear_gd` does not check for ties. It returns the point that it reaches from zero.
- **Error scale:** A penalty of `p` in `fit_ridge` matches a penalty of `p / n` times the sum of squared weights on the mean.
- **Stopping rule:** `losses` holds the loss at the start and after every step taken. Here `tol` looks at the gradient. Training stops before a step when every entry of the gradient, including the one for the intercept, has absolute value at most `tol`. With `tol = 0`, only an exactly zero gradient stops it.
- **Zero steps:** `n_iter = 0` returns zero parameters and one loss.
- **Settings:** `lr` must be positive. `l2`, `penalty` and `tol` must be at least 0. `n_iter` must be an int of at least 0. Other values raise `ValueError`.
- **Divergence:** Training raises `FloatingPointError` when the loss or a parameter stops being finite.
- **Labels:** They must equal 0 or 1, and 0.0 and 1.0 are accepted. Labels of -1 and 1 raise `ValueError`. Data with one class only is allowed.
- **Value range:** Nonzero feature values lie roughly between 1e-100 and 1e100 in size, so that their squares fit in double precision.
- **Side effects:** No function changes its inputs.
