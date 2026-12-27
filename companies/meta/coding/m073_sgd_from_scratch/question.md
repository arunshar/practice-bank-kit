# m073: Simplified stochastic gradient descent by hand

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Roles:** MLE
- **Level:** not stated
- **Round:** ML coding
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Difficulty:** medium (my estimate, because the source gives none)
- **Source:** a reported Meta interview (Sep 2026). Only a title and three keywords (SGD, optimization, MLE) were available. An MLE loop report from the same month also names simplified SGD by hand as an example of the ML coding round. The source names no model, no loss, no signature and no examples. The full statement below is my standard form of the task.

## Problem

Write a small training loop that uses stochastic gradient descent (SGD). Do not use a machine learning library or automatic differentiation.

The model is linear. For a row with features $x_1, \dots, x_d$ it predicts $w_1 x_1 + \dots + w_d x_d + b$. The loss on a set of rows is the mean of the squared differences between prediction and target.

Write three functions:

1. `mean_squared_error(rows, targets, weights, bias)` returns the loss on the given rows.
2. `mse_gradient(rows, targets, weights, bias)` returns a pair. The first item lists the derivative of that loss for each weight, and the second item is the derivative for the bias.
3. `train_linear(rows, targets, learning_rate, epochs, batch_size, shuffle=True, seed=0)` trains the model and returns `FitResult(weights, bias, losses)`.

Training follows these rules:

- All weights and the bias start at zero.
- One epoch uses every row exactly once, in consecutive groups of `batch_size` rows. The last group may be smaller.
- After each group, every parameter moves by `learning_rate` times the derivative of that group's loss, in the direction that lowers the loss. All parameters move together.
- With `shuffle=True`, each epoch visits the rows in a fresh random order. With `shuffle=False`, each epoch uses the input order.
- `losses` holds one number per epoch. It is the loss on all rows, measured after that epoch ends.

## Examples

The source shows no examples. All of these are mine, and I worked them by hand. Every row uses `learning_rate=0.1`, `epochs=1` and `shuffle=False`.

| `rows` | `targets` | `batch_size` | `weights` | `bias` | `losses` |
|---|---|---|---|---|---|
| `[[1], [2]]` | `[2, 4]` | 1 | `[1.52]` | 0.96 | `[0.1152]` |
| `[[1], [2]]` | `[2, 4]` | 2 | `[1.0]` | 0.6 | `[1.06]` |
| `[[1], [2], [3]]` | `[2, 4, 6]` | 2 | `[2.44]` | 1.08 | `[3.970667]` (rounded) |

For `rows=[[1], [2]]`, `targets=[2, 4]`, zero weights and zero bias, the loss is 10 and the gradient is `([-10.0], -6.0)`.

## Constraints

- The source gives no limits.
- My target is time proportional to the number of values in `rows` for each epoch.
- Use only the Python standard library. The source does not say whether NumPy is allowed.
- Results are floats, so compare them with a small tolerance.

## Variants

The source lists no variants. These three are mine.

1. **Momentum:** `train_linear` also takes `momentum=0.0`. Each parameter keeps a velocity that starts at zero. At each step the velocity becomes `momentum * velocity + derivative`, and the parameter moves by `learning_rate * velocity`. The velocity carries over between epochs. The first example with `momentum=0.9` gives weights `[1.88]` and bias `1.32`.
2. **L2 penalty:** `train_linear` also takes `l2=0.0`. The training objective of each group gains `l2` times the sum of squared weights. The bias has no penalty, and `losses` leaves the penalty out. The second example with `l2=0.5` and `epochs=2` gives weights `[1.22]`, bias `0.78` and losses `[1.06, 0.3042]`.
3. **Binary labels:** `train_logistic` takes the same arguments as `train_linear`, but the targets are labels 0 or 1. The model output is the log-odds of label 1, and the loss is the mean negative log-likelihood. For `rows=[[1], [-1]]`, `labels=[1, 0]`, `learning_rate=1`, `epochs=1` and `batch_size=2`, the result is weights `[0.5]`, bias `0.0` and losses `[0.474077]` (rounded).

## Follow-ups

The source lists no follow-ups. These are mine.

1. How do you check that your gradient is right?
2. How do you choose the learning rate, and what happens when it is too large?
3. How does the batch size change training?
4. Why shuffle the rows, and why in every epoch?
5. Why does the loss stop falling before it reaches the minimum, and what do you do about it?
6. How does Adam differ from SGD with momentum?
7. How would you train on data that does not fit on one machine?

## Assumptions

- **Model and loss:** The source names neither. I chose a linear model with a bias and mean squared error, with no factor of one half.
- **Short last group:** It is kept, and its loss is averaged over its own size.
- **Large batch size:** A `batch_size` above the number of rows means one group with all rows.
- **Zero epochs:** The result is all zeros with an empty `losses` list.
- **Random order:** The same seed gives the same result. The exact order for a given seed is not specified. `seed` must be a plain integer.
- **Input data:** `rows` needs at least one row and one feature, and every row has the same length. `targets` has one value per row. Anything else raises `ValueError`.
- **Numbers:** Every data value and parameter must be a finite integer or float. Booleans, strings, `nan` and infinities raise `ValueError`.
- **Settings:** `learning_rate` is above 0. `epochs` is an integer of at least 0, and `batch_size` is an integer of at least 1. `momentum` is at least 0 and below 1. `l2` is at least 0. Other values raise `ValueError`.
- **Labels:** `train_logistic` accepts only 0 and 1. A label of -1 raises `ValueError`.
- **Divergence:** Training raises `ValueError` when the loss or a parameter is not finite at the end of an epoch.
- **Caller data:** The functions never change their inputs.
