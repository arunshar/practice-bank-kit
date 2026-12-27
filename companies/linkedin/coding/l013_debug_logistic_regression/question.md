# l013: Debug a logistic regression implementation

**Kind:** coding. **Topic:** ML coding from scratch. **Roles:** MLE. **Level:** Senior in one report, otherwise untagged. **Round:** phone screen. The debugging part takes 30 minutes, and a 20-minute ML design discussion follows it. **Difficulty:** hard. **Reported month:** Aug and Oct 2026. **Mentions:** 2.

**Source:** a reported LinkedIn interview (Aug and Oct 2026). The candidate chose not to share the interview code and gave only a summary of its defects. The source shows no example, and its hint and test case panels were closed. The practice code below is this bank's reconstruction from that summary.

## Problem

You receive a small NumPy program that trains a binary logistic regression with full-batch gradient descent. It runs without a syntax error, but it contains mathematical and coding defects. Inspect it, name each defect, and repair it.

The data has $m$ samples and $d$ features:

- `X` has shape $(m, d)$, and `y` has shape $(m,)$ with labels 0 or 1.
- `w` has shape $(d,)$, and the optional bias `b` is one number. The model predicts $h = \sigma(Xw + b)$, where $\sigma(z) = 1/(1 + e^{-z})$.
- The training objective is the mean binary cross-entropy over the $m$ samples, with natural logarithms and no regularization.

Practice code (reconstructed for this bank):

```python
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def sigmoid_derivative(z):
    """Slope of the sigmoid at the pre-activation z."""
    return z * (1 - z)

def compute_cost(X, y, w):
    m = len(y)
    h = sigmoid(X @ w)
    return -np.sum(y * np.log(h)) / m

def compute_gradient(X, y, w):
    m = len(y)
    h = sigmoid(X @ w)
    return X.T @ h / m

def fit(X, y, learning_rate, steps):
    w = np.zeros(X.shape[1])
    for _ in range(steps):
        w = w - learning_rate * compute_gradient(X, y, w)
    return w
```

Your tasks are these:

1. Repair `sigmoid`, `sigmoid_derivative`, `compute_cost`, `compute_gradient` and `fit`. A separate monitoring script calls `sigmoid_derivative` with the pre-activation $z$.
2. Derive $\nabla_w L$ by hand, and simplify it to one closed matrix expression. The reports say that this expression decides the round.
3. Write `solve(text)`, the program version from the source. The first line holds `m d`. The next $m$ lines hold $d$ feature values each. The next line holds $m$ labels, and the last line holds $d$ weights. This version has no bias. Return the loss on the first line and the gradient values, separated by spaces, on the second line. Print every number with 6 decimals.

## Examples

All three examples were made for this bank, because the source shows none.

**Example 1:** The input is

```text
3 2
1 2
3 4
5 6
0 1 1
0 0
```

and the correct output is

```text
0.693147
-1.166667 -1.333333
```

For the same input, the practice code gives a loss of 0.462098 and a gradient of `1.500000 2.000000`.

**Example 2:** The input is

```text
2 1
100
100
1 0
-100
```

and the correct output is

```text
17.269388
-50.000000
```

The practice code prints an overflow warning here. It returns `nan` for the loss and zero for the gradient.

**Example 3:** `sigmoid_derivative([0, 2, -2])` must return about `[0.25, 0.104994, 0.104994]`. The practice code returns `[0, -2, -6]`.

## Constraints

- The program version in the source has $1 \le m \le 10^5$ and $1 \le d \le 100$.
- Feature values and weights have an absolute value of at most 100, so $|z|$ can reach $10^6$.
- Limit each probability to $[10^{-15}, 1 - 10^{-15}]$ before you take a logarithm.
- The sigmoid must not overflow.
- One write-up notes that its program version is not confirmed as the exact interview task, because the code was not shared.

## Variants

1. **Bias term:** One write-up uses $z = Xw + b$, and the other uses weights only. Implement `compute_gradient_with_bias`, which returns the gradients for `w` and `b`. All model functions accept `b`, with a default of 0.
2. **Derivative helper that receives the activation:** Implement `sigmoid_derivative_from_activation(h)` for a caller that already has $h = \sigma(z)$.
3. **Loss on logits:** Implement `binary_cross_entropy_from_logits(z, y)`, which needs no probability limits. The source names it as an alternative to clipping.

## Follow-ups

1. **Derivation (from the source):** Derive $dL/dw$ and give the final simplified form.
2. **Gradient check (from the source's practice advice):** Verify each component of the gradient on a three-row dataset by finite differences, within $10^{-5}$. Implement `numerical_gradient`.
3. **Role of the derivative helper (added for this bank):** Does the final gradient call `sigmoid_derivative` at all? When would a gradient need it?
4. **Clipping (added for this bank):** The gradient here must use the unclipped probabilities. Why, and how much would clipping change it?
5. **Regularization (added for this bank):** What changes with an L2 penalty $\frac{\lambda}{2}\lVert w \rVert^2$?
6. **Scale (added for this bank):** What do you change when the data does not fit in memory?

## Assumptions

- **Practice code:** Three of its defects come from the source. This bank added a fourth, which follows from the source's overflow requirement. `solution.md` names all four.
- **Library:** This entry needs NumPy, because the reported code uses NumPy matrix products. Install it with `pip install numpy` before you run the tests.
- **Labels:** Every label is exactly 0 or 1. Any other value, such as -1, 2 or 0.5, raises `ValueError`. In the program text, only the tokens `0` and `1` are accepted.
- **Shapes:** `y` has shape $(m,)$. A label column of shape $(m, 1)$ raises `ValueError`, as does any other size mismatch or an empty dataset.
- **Numbers:** NaN, infinity and a $z$ too large for a float raise `ValueError`.
- **Zero logit:** $\sigma(0)$ is exactly 0.5.
- **Clipping:** Clip $h$ first and then compute $1 - h$ from the clipped value, in float64. Clip only for the loss. The gradient uses the unclipped $h$.
- **Helper contracts:** `sigmoid_derivative` takes $z$. `sigmoid_derivative_from_activation` takes $h$ and raises `ValueError` outside $[0, 1]$.
- **Training:** `fit(X, y, learning_rate, steps, use_bias=True)` starts from zero parameters and returns the weights, the bias and the list of costs. The list holds the cost before the first step and after each step. With `use_bias=False` the bias stays 0.
- **Other names:** The tests also call `predict_probabilities(X, w, b)`, `binary_cross_entropy(h, y)` and the constant `PROBABILITY_FLOOR`, which is $10^{-15}$.
- **Program text:** Blank lines are ignored, and every other line must have the stated length. Malformed text raises `ValueError`. A value that rounds to zero is printed as `0.000000`, without a minus sign.
- **Size limits:** The code does not reject inputs above the source's limits.
