# w034: Logistic regression trained with gradient descent

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** phone screen and onsite ML coding, 60 minutes | **Reported month:** May 2026 | **Mentions:** 1 | **Source:** a reported Waymo interview (May 2026)

Only a one-line mention was available. The K-means page (w001) names this task as another question of the same ML coding round. The page also says that the recruiter sends reading material before the round, and that all five tasks of the round deserve the same preparation. The signatures, the examples, the variants and the follow-ups below are mine, and they follow the standard form of the task.

## Problem

You have n rows with d numeric features each, and every row has a label of 0 or 1. Write logistic regression from scratch and train it with gradient descent. NumPy is the only library you may use.

The model gives each row x the score `x · w + b`. It turns the score s into the probability `1 / (1 + exp(-s))` that the label is 1. The loss is the average over the rows of the negative log-probability of the true label. An optional penalty adds `(l2 / 2)` times the sum of the squares of `w`. The penalty does not touch `b`.

Write these functions:

```python
sigmoid(z) -> probabilities
logistic_loss(X, y, w, b, l2=0.0) -> loss
logistic_gradient(X, y, w, b, l2=0.0) -> (dw, db)
fit_logistic(X, y, lr=0.1, n_iter=1000, l2=0.0, tol=0.0) -> (w, b, losses)
predict_proba(X, w, b) -> probabilities
predict_label(X, w, b, threshold=0.5) -> labels
```

- `X` has shape (n, d), `y` has shape (n,), and `w` has shape (d,). `b` is one number.
- Training starts with `w` and `b` at zero. Each step uses every row and moves the parameters by `lr` times the gradient.
- `losses` holds the loss at the start and the loss after every step taken.
- Training stops after `n_iter` steps. It stops earlier once every entry of the gradient, including the one for `b`, has absolute value at most `tol`.
- The loss and the probabilities must stay correct when a score is very large or very small.
- Do not write a Python loop over rows or features.

## Examples

The source has no example. All of these examples are mine.

**Example 1:** `X = [[0], [2]]`, `y = [0, 1]`, `lr = 1`, `n_iter = 1`. The result is `w = [0.5]` and `b = 0`. The losses are about 0.693147 and 0.503204.

**Example 2:** `X = [[0], [0], [0], [0]]`, `y = [1, 0, 0, 0]`, `lr = 1`, `n_iter = 1000`. The feature carries no information, so `w = [0]`. The intercept reaches about -1.098612, and every predicted probability is 0.25.

**Example 3:** `X = [[1000], [-1000]]`, `w = [1]`, `b = 0`. The loss is 0 for `y = [1, 0]` and exactly 1000 for `y = [0, 1]`. No overflow may occur.

## Constraints

- The source states no limits on n or d.
- The round lasts 60 minutes, and it can hold other ML coding tasks.
- The source penalizes loops over samples in the K-means task of this round. I apply the same rule here. The tests check results and do not detect loops, so check your own code.

## Variants

The source reports no variants. These two are mine.

1. **Mini-batches:** Write `fit_minibatch(X, y, lr, n_epochs, batch_size, l2=0.0, seed=None) -> (w, b, losses)`. Each pass visits the rows in a new random order and takes one step per batch. `losses` holds the full-data loss at the start and after every pass.
   - My example: five equal rows with equal labels and `batch_size = 2` give three steps per pass.
2. **More than two classes:** Write `fit_softmax(X, y, n_classes, lr=0.1, n_iter=1000, l2=0.0) -> (W, b, losses)` and `predict_class(X, W, b) -> classes`. `W` has shape (d, n_classes), `b` has shape (n_classes,), and the labels are the integers 0 to n_classes - 1. The class probabilities are proportional to `exp(X @ W + b)`.
   - My example: `X = [[0]]`, `y = [2]`, `n_classes = 3`, `lr = 1`, `n_iter = 1` gives a zero `W` and `b = [-1/3, -1/3, 2/3]`.

## Follow-ups

The source reports no follow-ups. An interviewer is likely to ask these, and the list is mine.

1. How do you choose the learning rate? Write `safe_learning_rate(X, l2=0.0)`, which returns `1 / (m / 4 + l2)`. Here `m` is the largest eigenvalue of `A^T A / n`, and `A` is `X` with an extra column of ones. Explain why full-data training with this rate never raises the loss. For `X = [[1], [-1]]` the result is 4, and with `l2 = 0.75` it is 1.
2. What happens when a line or plane separates the two classes perfectly?
3. Why not train the same model with squared error on the probabilities?
4. When would you use a second-order method in place of gradient descent?
5. Does feature scaling matter?
6. The positive class is 1 percent of the rows. What do you change?
7. How would L1 regularization change the training step?

## Assumptions

The source leaves all of these points open. Each line states the choice that the tests use.

- **Labels:** Binary labels must equal 0 or 1, and 0.0 and 1.0 are accepted. Labels of -1 and 1 raise ValueError. Class labels for `fit_softmax` must have an integer type and lie in 0 to n_classes - 1.
- **Averaging:** The data loss is a mean over rows, so `lr` does not depend on n. The penalty is not divided by n.
- **Intercept:** `b` is never penalized.
- **Stopping rule:** The gradient is checked before each step, and a largest entry exactly equal to `tol` stops the run. With `tol = 0` only an exactly zero gradient stops it.
- **Zero steps:** `n_iter = 0` returns zero parameters and one loss.
- **Threshold tie:** A probability exactly equal to the threshold gives label 1. The rule applies to the computed float64 value.
- **Class tie:** `predict_class` takes the lower index.
- **One class only:** A `y` with a single value is allowed.
- **Batches:** The last batch of a pass may be short, and its gradient is the mean over its own rows. A batch size above n means one batch per pass.
- **Randomness:** The same seed gives the same result on the same NumPy version.
- **Divergence:** Training raises FloatingPointError when the loss stops being finite. Huge weights alone are not an error when `l2` is 0.
- **Bad input:** ValueError is raised for an empty or wrongly shaped array, a `y` of shape (n, 1), NaN or infinity, `lr` that is not positive and finite, a negative `l2` or `tol`, a count that is not an integer (a bool is refused), a threshold outside 0 to 1, and fewer than two classes.
- **Input safety:** The functions do not change their inputs.
