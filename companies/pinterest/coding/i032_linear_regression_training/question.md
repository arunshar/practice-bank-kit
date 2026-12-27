# i032: Linear regression training loop

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** ML intern | **Level:** Intern | **Round:** online assessment on CodeSignal, 70 to 75 minutes | **Reported:** Jun and Oct 2026 for the assessment as a whole | **Mentions:** 1 | **Difficulty:** medium for the assessment as a whole

**Source:** a reported Pinterest interview (Oct 2026). Only a short summary was available. It says that a training loop is given, that you fill in the gradient computation and the parameter update, and that the formulas are given. The source shows no code, no signature, no formula text and no examples. The function names, the exact formulas and all other details below are my choices. Parts of the answer are adapted from the Meta bank (m073).

**Sitting:** This task appeared in a 70-minute sitting with ten problems. Seven were multiple choice. The other two coding problems were a local maximum in an array and Gaussian Naive Bayes. The source suggests practicing this task until it takes about 10 minutes.

**Assessment rules (from the source):** The questions change between sittings, and time is short, so get each task working before you polish one. One person moved on without a full solution to every task. The webcam stays on. Books and a second monitor are not allowed, but paper notes are.

## Problem

You have n rows with d numeric features each, and one numeric target per row. A linear model predicts a target from a row. The model, its loss and its derivatives are given:

$$\hat y_i = \sum_{j=1}^{d} w_j x_{ij} + b, \qquad L = \frac{1}{n} \sum_{i=1}^{n} (\hat y_i - y_i)^2$$

$$\frac{\partial L}{\partial w_j} = \frac{2}{n} \sum_{i=1}^{n} (\hat y_i - y_i)\, x_{ij}, \qquad \frac{\partial L}{\partial b} = \frac{2}{n} \sum_{i=1}^{n} (\hat y_i - y_i)$$

$$w_j \leftarrow w_j - \eta \frac{\partial L}{\partial w_j}, \qquad b \leftarrow b - \eta \frac{\partial L}{\partial b}$$

Here $\eta$ is the learning rate. The training loop is also given, with two missing steps:

```python
weights, bias, losses = [0.0] * d, 0.0, []
for _ in range(epochs):
    losses.append(mean_squared_error(rows, targets, weights, bias))
    # TODO 1: compute the derivatives
    # TODO 2: update the parameters
```

Write the two missing steps as functions, and then write the whole loop around them:

1. `mean_squared_error(rows, targets, weights, bias)` returns the loss $L$.
2. `compute_gradients(rows, targets, weights, bias)` returns `(weight_grads, bias_grad)`. The first item is a list with one derivative per weight.
3. `update_parameters(weights, bias, weight_grads, bias_grad, learning_rate)` returns `(new_weights, new_bias)` after one step.
4. `train_linear(rows, targets, learning_rate, epochs)` returns `FitResult(weights, bias, losses)`. Every parameter starts at zero. `losses[k]` is the loss before the update of epoch k, as in the loop above.

## Examples

The source shows no examples. All of these are mine, and I worked them by hand.

**Example 1:** For `rows = [[1], [2]]`, `targets = [2, 4]`, `weights = [0]` and `bias = 0`, the loss is 10 and the derivatives are `([-10], -6)`.

**Example 2:** `update_parameters([0], 0, [-10], -6, 0.1)` returns `([1.0], 0.6)`.

**Example 3:** `train_linear([[1], [2]], [2, 4], 0.1, 1)` returns weights `[1.0]`, bias `0.6` and losses `[10]`.

**Example 4:** The same call with 2 epochs returns weights `[1.32]`, bias `0.78` and losses `[10, 1.06]`.

**Example 5:** For `rows = [[1, 0], [0, 2]]`, `targets = [1, 2]`, zero weights and zero bias, the loss is 2.5 and the derivatives are `([-1, -4], -3)`.

## Constraints

- The source gives no limits.
- Use no ML library and no automatic differentiation.
- The source says that some sittings disable NumPy for the ML tasks and others permit it. It does not say which rule applied to this task. The code here uses only the Python standard library.
- Results are floats, so compare them with a small tolerance.

## Variants

The source lists no variant of this task. These four are mine. The first one covers the main open point, which is the scale of the loss.

1. **Another loss scale:** `compute_gradients` and `train_linear` also take `loss_factor=1.0`. The loss becomes `loss_factor` times the mean squared error, so 0.5 gives the common $\frac{1}{2n}$ form. The derivatives and `losses` both follow this scale. Example 3 with `loss_factor=0.5` returns weights `[0.5]`, bias `0.3` and losses `[5]`.
2. **No bias term:** `train_linear` also takes `fit_bias=True`. With `False`, the bias stays at 0. Example 4 with `fit_bias=False` returns weights `[1.5]`, bias `0` and losses `[10, 2.5]`.
3. **Penalty on large weights:** `train_linear` also takes `l2=0.0`. The training objective gains `l2` times the sum of squared weights. The bias has no penalty, `loss_factor` does not scale the penalty, and `losses` leaves the penalty out. Example 4 with `l2=0.5` returns weights `[1.22]`, bias `0.78` and losses `[10, 1.06]`.
4. **Small groups of rows:** Write `train_linear_batches(rows, targets, learning_rate, epochs, batch_size, shuffle=True, seed=0)`. Each epoch splits the rows into consecutive groups of `batch_size` and makes one update per group. The last group can be shorter. With `shuffle=True`, each epoch uses a fresh random order. `losses[k]` is the loss on all rows before the first update of epoch k. Example 3 with `batch_size=1` and `shuffle=False` returns weights `[1.52]`, bias `0.96` and losses `[10]`.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How do you check that your derivatives are right?
2. The loss grows at every epoch. What is wrong, and how do you choose the learning rate?
3. The given formula uses 1/n, 2/n or 1/(2n). What changes in the result?
4. How would you write the two missing steps with NumPy?
5. Linear regression has a direct formula. Why train it in a loop?
6. Why does feature scaling matter here?
7. When would you use small groups of rows?

## Assumptions

- **Formulas:** The source says that they are given but does not show them. I chose the mean squared error with no factor of one half. In a real sitting, copy the scale from the page.
- **Bias:** The source does not mention one. I include it, and Variant 2 removes it.
- **Loss history:** Each loss is measured before the update, so the loss of the final parameters is not in the list.
- **Zero epochs:** The result is all zeros with an empty `losses` list.
- **Step rule:** All parameters move by derivatives taken at the same old values.
- **Input data:** `rows` needs at least one row and one feature, and every row has the same length. `targets` has one value per row, and there is one weight and one weight derivative per feature. Anything else raises `ValueError`.
- **Numbers:** Every data value, parameter and derivative must be a finite integer or float. Booleans, strings, `nan` and infinities raise `ValueError`.
- **Settings:** `learning_rate` and `loss_factor` are above 0, and `l2` is at least 0. `epochs` is an integer of at least 0, and `batch_size` is an integer of at least 1. `seed` is an integer. Other values raise `ValueError`.
- **Large batch size:** A `batch_size` above n means one group with all rows.
- **Short last group:** Its derivatives are averaged over its own size.
- **Random order:** The same seed gives the same result. The exact order for a seed is not specified.
- **Divergence:** The two training functions raise `ValueError` when a recorded loss, or a parameter at the end of an epoch, is not finite.
- **Very large results:** `mean_squared_error`, `compute_gradients` and `update_parameters` check their inputs only. Finite inputs near the float limit can still give `inf` or `nan`.
- **Caller data:** No function changes its inputs. `update_parameters` returns a new list.
