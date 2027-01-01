# t015: Solution

**Clarifying questions:**

- Is there one feature or many? I start with one feature and an intercept, and then I extend it.
- Is the loss the mean or the sum of squared errors, and does it have a factor of one half? I use the plain mean. The choice changes the meaning of the learning rate.
- May I use NumPy? The logic is the same, so I can write either version.
- When should training stop? I take a step limit and an optional limit on the gradient.
- Can the inputs have a large offset or a large range? If so, I standardize them first.

**Brute force:** Try a grid of slopes and intercepts and keep the pair with the lowest loss. With $k$ values per parameter this costs $O(k^2 n)$, and the answer is only as fine as the grid. With $d$ features the cost grows to $O(k^{d+1} n d)$.

**Optimal approach:** Let $e_i = w x_i + b - y_i$ be the error of row $i$. The loss is $L(w, b) = \frac{1}{n} \sum_i e_i^2$. The chain rule gives

$$\frac{\partial L}{\partial w} = \frac{2}{n} \sum_i e_i x_i, \qquad \frac{\partial L}{\partial b} = \frac{2}{n} \sum_i e_i.$$

The key insight is that the gradient is an average of error times input. For the intercept, the input is 1. If the line is too high on average, the intercept goes down. If the error times $x$ is positive on average, the slope goes down.

1. Start at $w = b = 0$.
2. Compute all errors with the current line.
3. Compute both derivatives from those errors.
4. Move both parameters by the learning rate times their derivatives.
5. Record the loss, and stop when both derivatives are small or the steps run out.

This is the version to write first:

```python
def fit_line(xs, ys, lr=0.1, n_iter=1000):
    n, w, b = len(xs), 0.0, 0.0
    for _ in range(n_iter):
        errors = [w * x + b - y for x, y in zip(xs, ys)]
        dw = 2 / n * sum(e * x for e, x in zip(errors, xs))
        db = 2 / n * sum(errors)
        w, b = w - lr * dw, b - lr * db
    return w, b
```

`solution.py` adds input checks, the loss history, the stopping rule and the divergence check. This is the NumPy version for many features. I ran it with NumPy 2.4.6, and it agreed with `fit_linear` on random data to within 1e-9.

```python
def fit_linear_np(X, y, lr=0.1, n_iter=1000):
    X, y = np.asarray(X, float), np.asarray(y, float)
    if X.ndim != 2 or y.shape != (len(X),):
        raise ValueError("X must be (n, d) and y must be (n,)")
    w, b = np.zeros(X.shape[1]), 0.0
    for _ in range(n_iter):
        e = X @ w + b - y
        w, b = w - lr * 2 * (X.T @ e) / len(y), b - lr * 2 * e.mean()
    return w, b
```

**Why it is optimal:**

- **It aims at the global minimum:** The second derivatives form the matrix $H = 2 \begin{pmatrix} \overline{x^2} & \bar x \\ \bar x & 1 \end{pmatrix}$. For any vector $(p, q)$, the value $(p, q) H (p, q)^\top$ is $\frac{2}{n} \sum_i (p x_i + q)^2$, which is never negative. The loss is therefore convex, and every point with zero gradient is a global minimum. The minimum is unique when at least two inputs differ.
- **It gets there:** Along an eigenvector of $H$ with eigenvalue $\lambda$, one step multiplies the distance to the minimum by $1 - \eta \lambda$, where $\eta$ is the learning rate. This factor lies between -1 and 1 for every positive $\lambda$ when $\eta < 2 / \lambda_{\max}$. The distance then shrinks by a constant factor or better at each step.
- **Every target must be read:** After one step from zero, the intercept is $2 \eta \bar y$. Changing any single target changes that value, so an algorithm that skips a target gives a wrong answer for some input. The worst case therefore needs at least $n$ reads. The loop itself does not meet this bound for many steps, but Variant 4 does the work in $O(n + T)$.

**Complexity:** Let $T$ be the number of steps.

- **`fit_line`:** The time is $O(Tn)$. The memory is $O(n + T)$, for the errors and the loss history.
- **`fit_linear`:** The time is $O(Tnd)$. The core loop needs $O(n + d + T)$ memory, and the input checks also copy `X`.
- **`fit_line_from_chunks`:** The time is $O(n + T)$. The memory is constant beyond the current chunk.

**Variants:**

1. **Many features:** The formula is the same for every column: $\partial L / \partial w_j = \frac{2}{n} \sum_i e_i x_{ij}$. Compute all errors first, and then update all weights together.
2. **Early stopping:** Keep a copy of the best parameters, not only the best loss. Count the steps since the last improvement. Compare with the best loss so far and not with the previous one, so that several small gains can add up to more than `min_delta`. The time is $O(T(n + m))$ for $m$ validation rows.
3. **Standardized input:** With $z = (x - \bar x)/s$, the mean of $z$ is 0 and the mean of $z^2$ is 1, so $H$ is twice the identity matrix. Both directions now learn at the same speed, and any rate below 1 is stable. At $\eta = 0.5$ a single step lands on the answer, up to rounding. To return to the original units, use $w = w_z / s$ and $b = b_z - w \bar x$. The code subtracts the first value before it takes the mean, so equal inputs give a spread of exactly zero. It also divides by the largest centered value before it squares, because the square of 1e-200 is 0 in double precision and different inputs would then look equal.
4. **Data that is read once:** Expand the sums in the gradient. For example, $\sum e_i x_i = w \sum x_i^2 + b \sum x_i - \sum x_i y_i$. The rows enter only through $n$, $\sum x$, $\sum y$, $\sum x^2$ and $\sum xy$. One pass collects these five numbers, and every step then takes constant time. With a large offset in $x$, these raw sums lose digits, so I would keep centered sums as in the stream version of the uber question.

**Follow-ups:**

1. **Learning rate:** The limit is $2 / \lambda_{\max}$, and `critical_learning_rate` computes it from the closed form for a 2 by 2 matrix: $\lambda_{\max} = \overline{x^2} + 1 + \sqrt{(\overline{x^2} - 1)^2 + 4 \bar x^2}$.
   - A rate that is too small gives a loss that falls very slowly. A rate just under the limit gives parameters that jump from side to side while the loss still falls. A rate above the limit gives a loss that grows by a constant factor per step.
   - In practice I try rates a factor of 3 apart, plot the loss, and take the largest one that falls smoothly. For large models I would add a warm-up and a decay schedule.
   - The best fixed rate is $2 / (\lambda_{\min} + \lambda_{\max})$. The number of steps grows with the ratio $\lambda_{\max} / \lambda_{\min}$, and standardizing the inputs lowers that ratio.
2. **Early stopping:** I separate two rules. A gradient limit says that the optimizer has finished. A validation rule says that more training no longer helps on new data.
   - For a line with two parameters and many rows, overfitting is a small risk, so I would normally train to convergence. Early stopping matters more with many features and few rows. Stopping early from zero keeps the weights small, which acts much like an L2 penalty.
   - I return the best parameters and not the last ones. I choose the patience on noisy curves with care, and I keep a separate test set, because the validation set has now helped to choose the model.
   - For time-ordered data, the validation rows must come after the training rows.
3. **Convergence bugs:** I check in a fixed order.
   - First I compare the gradient with `numeric_gradient`. MSE is quadratic, so the central difference has no approximation error here, only rounding.
   - Then I train on a tiny data set with a known line, such as `[0, 1, 2]` and `[1, 3, 5]`.
   - Then I print the loss, both parameters and both derivatives for the first few steps.
   - The table shows what I measured on that data set with `lr = 0.1` and 1,000 steps. The correct code reaches slope 2 and intercept 1.

   | Bug | What I saw |
   |---|---|
   | The step adds the gradient | The loss grows until it overflows. |
   | The errors are computed once, before the loop | The loss first falls to 0.05, and later rises to about 2.6 million. |
   | The intercept is never updated | The run settles at slope 2.6, and the loss stays at 0.4. |
   | The gradient is a sum and not a mean | Three rows still work. The same rows repeated ten times diverge. |
   | The rate decays by 10 percent per step | The run freezes at slope 1.87 and intercept 1.16. |
   | In NumPy, `y` has shape `(n, 1)` and the predictions have shape `(n,)` | The errors become an n by n table. The result is slope 0 and intercept 3, the mean of `y`. |
   | The slope is updated before the intercept's derivative is computed | It still reaches 2 and 1, but the path is different, so it is not the stated algorithm. |

   - A stopping rule on the change in loss can also mislead. With `lr = 1e-6` and a limit of 1e-4, the run stopped at slope 0.09 with a loss of 10.5. The steps were small because the rate was small. A limit on the gradient does not have this problem.
   - Unscaled inputs look like a bug too. For the years 2000 to 2010, `lr = 0.1` diverged. Half of the critical rate was stable, but after 2,000 steps the slope was 0.008, while the true slope is 3. `fit_line_standardized` solves it in 200 steps.
5. **Direct formula:** For one feature, the slope is the covariance of $x$ and $y$ divided by the variance of $x$, and the intercept is $\bar y - w \bar x$. That costs $O(n)$ and needs no learning rate, so I would use it in real work. For $d$ features the normal equations cost $O(nd^2 + d^3)$. Gradient descent is the better choice when $d$ is very large, when the data arrives in batches, or when the loss has no closed form, as in logistic regression.
6. **Mini-batches:** Each step uses a random sample of $B$ rows, so it costs $O(Bd)$ and not $O(nd)$. The gradient is right on average, but it is noisy. With a constant rate the parameters keep moving around the minimum, so I lower the rate over time. I shuffle the rows in every epoch, and I judge progress on a smoothed loss.

**Pitfalls:**

- `zip` silently drops the extra rows when `xs` and `ys` have different lengths. Check the lengths first.
- Dropping the factor 2 or the division by n still finds the right line for a small enough rate, so a final check does not catch it. The one-step example does.
- A stopping rule that looks at the slope only can stop while the intercept is still moving.
- In Python, `x ** 2` raises `OverflowError` for a huge float, while `x * x` returns infinity. The code uses the product and reports divergence with one clear error.
- When all inputs are equal, the spread is zero, and dividing by it fails.
- The result of the standardized run must be converted back, or the scaling must be stored with the model.

**How to say it in the interview:**

1. "I will fit one feature and an intercept with the mean of the squared errors. Is NumPy fine, and do you want the loss history back?"
2. "The derivative for the slope is twice the mean of error times x. For the intercept it is twice the mean error. I compute both before I update either one."
3. "I write the loop now. Each step costs O(n), and I record the loss so that we can see the run."
4. "I test it on y = 2x + 1. After one step at 0.1 I expect slope 13/15 and intercept 0.6, and after many steps 2 and 1. I also check the gradient against finite differences."
5. "The rate must stay below 2 over the largest curvature. If the inputs are on a bad scale, I standardize them, and then one rate suits both parameters."
6. "I stop on a small gradient, or on validation loss with patience, and I return the best parameters. In production I would use the direct formula for a problem this small."
