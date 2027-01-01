# t015: Linear regression trained with hand-written gradient descent

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** untagged | **Round:** not shown, 60 minutes | **Reported month:** not shown | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** Low

**Source:** a reported Databricks interview (month not shown). Only a short summary was available. It names the task, the loss and four follow-up topics, and one of its tags is NumPy. It gives no signature, no example and no limits. The full statement below is my standard form of the task. Parts of the answer are adapted from the regression question in the uber bank (u066).

## Problem

You have n rows. Each row has one input number `x` and one target number `y`. Fit a straight line that predicts the target:

prediction = `slope * x + intercept`

Train the line with gradient descent that you write by hand. Do not call a regression routine or an automatic differentiation library. The loss is the mean squared error (MSE), which is the mean over all rows of (prediction - target) squared.

```python
def mse(xs, ys, slope, intercept) -> float: ...
def mse_gradient(xs, ys, slope, intercept) -> tuple[float, float]: ...
def fit_line(xs, ys, lr=0.1, n_iter=1000, tol=0.0) -> tuple[float, float, list[float]]: ...
```

- `mse` returns the loss of a given line.
- `mse_gradient` returns the derivative of that loss for the slope, and then the derivative for the intercept.
- `fit_line` returns `(slope, intercept, losses)`. Both parameters start at zero. Each step uses all rows and moves each parameter by `lr` times its derivative, in the direction that lowers the loss. Both parameters move together.
- `losses` holds the loss at the start and the loss after every step taken.
- Training stops after `n_iter` steps. It stops earlier once both derivatives have absolute value at most `tol`.

## Examples

The source has no example. All of these are mine. Results are floats, so compare them with a small tolerance.

| `xs` | `ys` | `lr` | `n_iter` | `slope` | `intercept` | `losses` |
|---|---|---|---|---|---|---|
| `[0, 1, 2]` | `[1, 3, 5]` | 0.1 | 1 | 13/15 | 0.6 | `[35/3, 433/135]` |
| `[0, 1, 2]` | `[1, 3, 5]` | 0.1 | 1000 | 2 | 1 | 1001 values that fall to about 0 |
| `[1, 2, 3]` | `[1, 2, 2]` | 0.1 | 5000 | 0.5 | 2/3 | the last value is 1/18 |
| `[1, -1]` | `[1, -1]` | 0.5 | 1 | 1 | 0 | `[1, 0]` |
| `[1, -1]` | `[1, -1]` | 1 | 4 | 0 | 0 | `[1, 1, 1, 1, 1]` |
| `[1, -1]` | `[1, -1]` | 1.5 | 3 | 9 | 0 | `[1, 4, 16, 64]` |

For the first data set at slope 0 and intercept 0, the loss is 35/3 and `mse_gradient` returns `(-26/3, -6)`.

## Constraints

- The source states no limits. Assume that n can be large.
- The code in this folder uses only the Python standard library. The source has a NumPy tag, so ask whether NumPy is allowed or expected.
- The tests compare numbers with a tolerance.

## Variants

The source reports no variants. These four are mine.

1. **Many features:** Each row is a list of d numbers, and the model has one weight per feature. Write `fit_linear(X, y, lr=0.1, n_iter=1000, tol=0.0)`, which returns `(weights, intercept, losses)`. For `X = [[0, 0], [1, 0], [0, 1], [1, 1]]` and `y = [1, 3, 0, 2]`, one step with `lr = 0.5` gives weights `[1.25, 0.5]` and intercept 1.5. A long run gives `[2, -1]` and 1.
2. **Early stopping on validation data:** Write `fit_line_early_stopping(train_xs, train_ys, val_xs, val_ys, lr=0.1, max_iter=1000, patience=10, min_delta=0.0)`.
   - A step improves when its validation loss is below the best one so far by more than `min_delta`.
   - Training ends after `patience` steps in a row without an improvement, or after `max_iter` steps.
   - The result has the fields `slope`, `intercept`, `best_step` and `val_losses`. The parameters are those of the last step that improved.
   - With training data `[1]`, `[1]`, validation data `[1]`, `[0.5]`, `lr = 0.125` and `patience = 2`, the result is `(0.25, 0.25, 1, [0.25, 0, 0.0625, 0.140625])`.
3. **Inputs on a bad scale:** Write `fit_line_standardized(xs, ys, lr=0.1, n_iter=1000, tol=0.0)`. It trains on `z = (x - mean) / standard deviation` and returns a slope and an intercept for the original `x`. For `xs = 2000, ..., 2010` and `ys = 2, 5, ..., 32`, a run of 200 steps gives slope 3 and intercept -5998.
4. **Data that is read once:** Write `fit_line_from_chunks(chunks, lr=0.1, n_iter=1000)`. Each chunk is a pair `(xs, ys)`. The chunks can be read only once and may not be stored. Return the slope and intercept that `fit_line` gives for all rows together. The chunks `([0, 1], [1, 3])` and `([2], [5])` with `n_iter = 1` give 13/15 and 0.6.

## Follow-ups

The source names the first four topics and nothing more about them. The wording, the functions and the last two questions are mine.

1. **Learning rate:** How do you choose it? What do you see when it is too small or too large? Write `critical_learning_rate(xs)`, which returns the rate that separates stable training from unstable training. It is 1 for `[1, -1]` and `3 / (4 + sqrt(10))`, about 0.419, for `[0, 1, 2]`.
2. **Early stopping:** When do you stop training? Does early stopping help a model with only two parameters?
3. **Convergence bugs:** The loss rises, stays flat, or settles at a wrong value. How do you find the bug? Write `numeric_gradient(xs, ys, slope, intercept, step=1e-3)`, which estimates the gradient from loss values only.
4. **Projects and ML design (discussion only):** Tell me about a model that you trained and how you knew that it had converged. How would you turn this loop into a training service for very large data?
5. Linear regression has a direct formula. Why use gradient descent at all?
6. What changes with mini-batches?

## Assumptions

The source leaves all of these points open. Each line states the choice that the tests use.

- **Model:** There is one feature and an intercept in the base problem.
- **Loss scale:** The loss is the mean of the squared errors, with no factor of one half. The derivatives therefore carry a factor of 2, and `lr` does not depend on n.
- **Start:** Every parameter starts at zero.
- **Stopping rule:** The derivatives are checked before each step, and a tie with `tol` stops the run. With `tol = 0`, only two exactly zero derivatives stop it.
- **Zero steps:** `n_iter = 0` returns zero parameters and one loss.
- **Equal inputs:** When all `xs` are equal, many lines are best. `fit_line` returns the line that it reaches from zero. `fit_line_standardized` sets every `z` to 0, so its slope is 0.
- **Divergence:** A loss or a parameter that is not finite raises `FloatingPointError`. A run that grows but ends before that point returns normally. With very large numbers, `fit_line_from_chunks` may return finite parameters where `fit_line` raises, or raise where `fit_line` returns.
- **Validation ties:** A step with an equal validation loss, or with a gain of exactly `min_delta`, is not an improvement. Step 0 is the start, and it counts as the first best step. A zero gradient does not end this variant early.
- **Standard deviation:** It divides by n. The targets are not scaled, so `losses` is in the units of the original targets.
- **Critical rate:** The run may or may not settle when `lr` equals the critical rate exactly.
- **Chunks:** A chunk may be empty, but there must be at least one row in total.
- **Numbers:** Entries are ints or floats. A bool, a string, NaN, infinity and an integer too large for a float raise `ValueError`.
- **Shapes:** Empty data and lengths that do not match raise `ValueError`.
- **Settings:** `lr` and `step` must be positive. `tol` and `min_delta` must be at least 0. `n_iter` and `max_iter` must be ints of at least 0, and `patience` must be an int of at least 1. Other values raise `ValueError`.
- **Side effects:** No function changes its inputs.
