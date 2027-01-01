# u066 solution: Regression from scratch

**Clarifying questions:**

- Do you want the normal equations, gradient descent, or both? The reported form asks for the direct fit first and then for logistic regression with mini-batches.
- May I use NumPy? The source says yes. It forbids `sklearn`, `torch.nn` and other helpers.
- Should `loss` include a penalty? I return the plain loss and keep the penalty in the training objective.
- Can features be duplicated or constant? I raise an error in the direct fit, and I offer a penalty as the fix.
- How large are n and d, and do the rows arrive as a stream?

**Derivation for the whiteboard:** The source says that this part counts as much as the code. Practice it until it takes about 3 minutes.

*One rule for both models.* Let $s_i = x_i \cdot w + b$ be the score of row $i$, and let $g_i$ be the derivative of the row's loss with respect to its score. The score changes by $x_{ij}$ when $w_j$ changes by 1, and it changes by 1 when $b$ changes by 1. The chain rule gives

$$\nabla_w = \frac{1}{n} \sum_i g_i x_i = \frac{1}{n} X^\top g, \qquad \nabla_b = \frac{1}{n} \sum_i g_i.$$

*Linear regression.* The loss is $\frac{1}{n}\sum_i (s_i - y_i)^2$, so $g_i = 2(s_i - y_i)$. With $\text{error} = Xw + b - y$, the gradients are $\frac{2}{n} X^\top \text{error}$ and $\frac{2}{n}\sum \text{error}$. Some interviewers write the loss as $\frac12 \lVert Xw - y \rVert^2$. Its gradient is $X^\top(Xw - y)$, because the factor $\frac12$ cancels the 2 and there is no mean.

*Logistic regression.* The model is $p = \sigma(s) = 1/(1 + e^{-s})$, and the row loss is $-y \log p - (1 - y)\log(1 - p)$.

1. The derivative of the sigmoid is $\frac{dp}{ds} = p(1 - p)$.
2. The derivative of the row loss with respect to $p$ is $-\frac{y}{p} + \frac{1 - y}{1 - p} = \frac{p - y}{p(1 - p)}$.
3. Multiply the two. The factor $p(1 - p)$ cancels, and $g = p - y$ remains.

The gradients are therefore $\frac{1}{n} X^\top (p - y)$ and $\frac{1}{n}\sum (p - y)$.

*Normal equations.* Setting $\nabla_b = 0$ gives $b = \bar y - \bar x \cdot w$. Put that back, and only the centered data $X_c, y_c$ remains. Setting $\nabla_w = 0$ then gives

$$X_c^\top X_c \, w = X_c^\top y_c.$$

At the best fit, the errors are at a right angle to every feature column. If a column still had some correlation with the errors, moving its weight would lower the loss.

**Brute force:** Write each sum as a Python loop over rows and features. One epoch costs $O(nd)$, the same as the NumPy version, but each step is far slower. The test file holds this version as its reference. For the direct fit, the plain method adds a column of ones and runs Gauss-Jordan elimination in $O(nd^2 + d^3)$. The test file does it with fractions, which have no rounding error.

**Optimal approach:** Both classes follow the same five steps: set `w` and `b` to zero, compute the scores, compute the loss, compute the gradient, and update. This is the version to write first:

```python
import numpy as np

class LinearRegressionGD:
    def __init__(self, lr=0.01, epochs=1000):
        self.lr, self.epochs = lr, epochs

    def fit(self, X, y):
        n, d = X.shape
        self.w, self.b = np.zeros(d), 0.0
        for _ in range(self.epochs):
            error = X @ self.w + self.b - y                # (n,)
            grad_w = (2 / n) * X.T @ error                 # (d, n) @ (n,) -> (d,)
            grad_b = (2 / n) * error.sum()
            self.w -= self.lr * grad_w                     # both gradients are from the old w and b
            self.b -= self.lr * grad_b

    def predict(self, X):
        return X @ self.w + self.b

    def loss(self, X, y):
        return float(np.mean((self.predict(X) - y) ** 2))
```

For logistic regression, three lines change. The error becomes `sigmoid(X @ w + b) - y`, the factor becomes `1 / n`, and the loss becomes the log loss. `solution.py` keeps one training loop, `_train`, and passes the row loss and its slope as arguments.

**Mini-batches:** Shuffle the row numbers in each epoch and cut them into groups of `batch_size`. Each group makes one update with the mean gradient over its own rows. An epoch then makes $\lceil n / B \rceil$ updates for the cost of one full pass. The gradient of a batch is a noisy estimate of the full gradient. With a fixed learning rate, the parameters therefore keep moving around the best point.

**Numerical safety:** The interviewer listens for two steps.

- **Sigmoid:** `np.exp(-z)` overflows when `z` is below about -709. I clip `z` to the range from -500 to 500 first.
- **Log loss:** $\sigma(37)$ already rounds to exactly 1.0 in double precision, and then $1 - p = 0$. I clip `p` to the range from 1e-12 to 1 - 1e-12 before the logarithm.

The clip of `p` limits the loss of one row to about 27.6, so a very wrong score of 1000 and one of 50 look equally bad. The gradient in the code uses the unclipped `p`, so training is not affected. An exact alternative computes the loss from the score as $\max(t, 0) + \log(1 + e^{-|t|})$, where $t = -s$ for label 1 and $t = s$ for label 0. The practice form uses this, and it returns 1000 for a wrong score of 1000.

**Direct fit in the code:** `fit_normal_equations` centers the columns, checks that they are independent, and calls `np.linalg.solve` on the $d \times d$ system. It recovers `b` from the means.

**Why it is optimal:**

- **The direct fit is a global minimum:** Let $A$ be $X$ with a column of ones, and let $\theta$ satisfy $A^\top(y - A\theta) = 0$. For any change $\delta$ the cross term is zero, so the sum of squared errors obeys $L(\theta + \delta) = L(\theta) + \lVert A\delta \rVert^2 \ge L(\theta)$. The minimum is unique exactly when the columns of $A$ are independent.
- **Gradient descent aims at the same point:** Both losses are convex in $w$ and $b$, so every point with zero gradient is a global minimum. The tests confirm that `LinearRegressionGD` and `fit_normal_equations` agree, with and without a penalty.
- **The input must be read:** At the best linear fit the errors sum to zero. Changing one target $y_i$ changes that sum, so the old answer is no longer best. A solver that skips a target is therefore wrong for some input. The $nd^2$ cost comes from the ordinary matrix product, and I do not claim that it is a lower bound.

**Complexity:** Let $E$ be the number of epochs that run.

| Part | Time | Extra memory |
|---|---|---|
| `fit` of both classes, any batch size | $O(End)$ | $O(nd)$ for the input checks and a batch copy, plus $O(E)$ for `history` |
| `predict`, `predict_proba`, `loss` | $O(nd)$ | $O(nd)$ for the input checks |
| `fit_normal_equations` | $O(nd^2 + d^3)$ | $O(nd + d^2)$ |
| Practice form: `fit_linear`, `fit_ridge` | $O(nd^2 + d^3)$ | $O(nd + d^2)$ |
| Practice form: `fit_linear_gd`, `fit_logistic` with $T$ steps | $O(Tnd)$ | $O(nd + T)$ |
| Practice form: `fit_linear_stream` | $O(nd^2 + d^3)$ | $O(d^2)$ |

The objective after each epoch costs one more pass over the data, so it doubles the work at most. I would drop it when only a fixed number of epochs is wanted.

**Variants:**

1. **Practice form without NumPy:** The mathematics is the same. `_descend` uses lists and sums, and `_solve` runs elimination and back substitution. Every feature is scaled to unit length before the solve, so that units do not decide whether the system looks singular. The log loss is computed from the score, without clipping.
2. **Ridge:** Add the penalty $\alpha$ to the diagonal of the centered matrix. Every eigenvalue rises by $\alpha$, so for $\alpha > 0$ the answer is unique in exact arithmetic. Because the data is centered, the intercept is not penalized. A penalty that is tiny next to a feature's sum of squares can still fail the near-tie check, and scaling the features first fixes that.
3. **Streaming rows:** The answer depends only on the row count, the means, the centered matrix and the centered products. When row $x$ arrives as row number $k$, let $g = x - \bar x_{old}$. The new mean is $\bar x_{old} + g/k$, and the matrix grows by $\frac{k-1}{k} \, g g^\top$. The products grow by $g \, (y - \bar y_{new})$. The cost is $O(d^2)$ per row, and the memory is $O(d^2)$ however many rows arrive.

**Follow-ups:**

1. **L2 penalty:** I add $\frac{\lambda}{2}\lVert w \rVert^2$ to the mean loss, so the gradient for $w$ gets the extra term $\lambda w$. The gradient for $b$ does not change, because a penalty on the intercept would pull every prediction toward zero. The direct fit gets $\frac{n\lambda}{2}$ on the diagonal, since its equation is the zero-gradient condition of the mean loss, multiplied by $\frac n2$. If the loss uses $\lambda \lVert w \rVert^2$ without the half, the gradient term is $2\lambda w$, so I say which form I use.
2. **Linear in the log-odds:** The odds of label 1 are $p/(1-p)$. From $p = 1/(1 + e^{-s})$ we get $p/(1-p) = e^{s}$, so $\log\frac{p}{1-p} = x \cdot w + b$. The log-odds are a linear function of the features. If feature $j$ grows by 1 and the others stay fixed, the log-odds grow by $w_j$ and the odds are multiplied by $e^{w_j}$. The boundary $p = 0.5$ is the flat surface $x \cdot w + b = 0$. The probability itself is not linear in $x$.
3. **Stop rule on the loss:** After each epoch I compare the objective with its last value, and I stop when the change is at most `tol`. On Example 1 with `tol=1e-10`, training stopped after 3,146 epochs, and $w$ was 1.99983. So a small change of the loss does not mean that the parameters are exact, because a small learning rate also makes small changes. With mini-batches the loss can rise and fall, so I would use the loss on a validation set and require several epochs without improvement. A limit on the number of epochs stays as a safety net.
4. **Learning rate:** The curvature of the mean squared error is $H = 2A^\top A/n$. Its largest eigenvalue $M$ is at most its trace, which is $2(1 + s)$. The loss is quadratic, so one step changes it by $-\eta \lVert g \rVert^2 + \frac{\eta^2}{2} g^\top H g \le -\eta(1 - \eta M/2)\lVert g \rVert^2$. With $\eta = 1/(2(1+s)) \le 1/M$, the loss falls by at least $\eta \lVert g \rVert^2 / 2$. So it never rises, up to rounding. The rate is cautious, and any rate below $2/M$ also works. The log loss has at most one eighth of this curvature when there is no penalty, so the same rate is safe there. In practice I would try a few rates a factor of 3 apart and read the loss curves.
5. **Which solver:** I use the direct formula when $d$ is small, because it needs one pass and no learning rate. I use gradient descent or mini-batches when a $d \times d$ matrix is too large, or when the loss has no closed form.
6. **Feature scaling:** The step size is limited by the direction with the largest curvature, so the flat directions learn slowly. I tried ten rows, where row `i` holds `i / 10` and `1000 * (7 * i % 10)`. The targets used weights 2 and 0.003 and intercept 1. A rate of 0.1 diverged. The safe rate left the first weight near 0.00002 after 2,000 steps, and the true value was 2. After I standardized the features, the rate 0.1 met a gradient tolerance of 1e-10 in 158 steps. The test file repeats this run. I compute the mean and deviation on the training rows only, store them with the model, and apply them to new rows.
7. **Duplicated features:** The best weights are not unique, so the direct fit raises an error. I would drop one of the columns or add a ridge penalty. For near duplicates I would use a QR factorization, because forming $X^\top X$ squares the condition number. Gradient descent from zero still gives good predictions, but the individual weights should not be interpreted.
8. **Squared error for classes:** With a sigmoid, the slope becomes $2(p - y)p(1 - p)$. It is close to zero for a confident mistake, so the model learns slowly exactly where it is most wrong. That loss is also not convex in the weights. The log loss is the negative log-likelihood of a coin-flip model, and it avoids both problems.
9. **Separable classes:** Without a penalty there is no finite minimum. Scaling up a separating set of weights keeps lowering the loss, so the weights grow for as long as training runs. An L2 penalty gives a finite answer.
10. **Large or changing data:** Each machine can compute the count, the means and the centered sums for its own rows, and one machine merges them. For two groups, the merged matrix is the sum of both plus $\frac{n_1 n_2}{n_1 + n_2} g g^\top$, where $g$ is the gap between the two means. For data that changes over time, I would use a sliding window or multiply the old sums by a decay factor. Mini-batch gradient descent is the other choice, and it needs a decaying rate to settle.
11. **Extreme trips:** Squared error gives a trip with ten times the error one hundred times the loss. I would first check whether these trips are data errors. Then I would use the Huber loss, whose slope is clipped, so only the row loss and the row slope change in the training loop. If the product needs a promise such as "90 percent of trips arrive by then", I would fit a quantile loss.
12. **Checking the code:** I compare the two solvers on random data. I recover known weights from targets without noise. I compare the gradient with central differences, and I check that the loss falls. I also check that the errors of the direct fit sum to zero and are at a right angle to each feature.

**Pitfalls:**

- A `y` of shape `(n, 1)` turns `X @ w + b - y` into an `(n, n)` matrix, and a mean over it gives a wrong loss without any error. The code refuses that shape.
- Updating `w` first and then computing the gradient for `b` with the new `w` is a different algorithm.
- Dividing the gradient of a short last batch by `batch_size` makes that update too small.
- Training on batches in a fixed order is risky when the rows are sorted by label. Shuffle in each epoch.
- Dropping the factor 2, or using a sum where the loss is a mean, changes the meaning of the learning rate.
- Testing a pivot with `== 0` misses nearly dependent columns, because rounding leaves a tiny pivot and huge weights.
- A constant column of 0.1 may not become exactly zero after centering, because the mean is rounded. The code subtracts the first row before it takes the mean.
- A large offset ruins the uncentered formula. For ten rows with the feature $10^8 + i$ and the target $3i + 2$, the textbook slope formula with raw sums gave about 3.22 on my machine. The centered version gave 3.
- In plain Python, `math.exp(1000)` raises `OverflowError`, so the textbook sigmoid crashes for a score of -1000. NumPy only warns and returns infinity.

**How to say it in the interview:**

1. "I will derive one gradient for both models. The gradient is the average of the row slope times the input. The slope is twice the error for squared loss, and the probability minus the label for log loss."
2. "I start with zeros, and each epoch computes scores, errors, gradients and updates. X is n by d and the error has length n, so X transpose times the error has length d."
3. "For logistic regression I clip the input of the sigmoid and I clip the probability before the logarithm."
4. "I check the line y = 2x with three points. The weight must approach 2 and the intercept 0. Then I compare gradient descent with the normal equations."
5. "Mini-batches shuffle the rows in each epoch and make more updates for the same cost. The path is noisier."
6. "Each epoch costs O(nd). The direct fit costs O(nd squared plus d cubed), so I prefer it when d is small."
7. "For a penalty I add lambda times w to the gradient and leave the intercept alone. For a stop rule I watch the change of the loss, and I keep a limit on the epochs."
