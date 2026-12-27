# u066 solution: Regression from scratch

**Clarifying questions:**

- Do you want linear or logistic regression? I start with linear regression and keep the training loop general, so logistic regression needs only two new lines.
- Do you want the direct formula, gradient descent, or both? I offer both and compare them in a test.
- May I use NumPy? This code uses plain Python lists. With NumPy the same steps become matrix products.
- Can features be duplicated or constant? I raise an error in the direct fit, and I offer a ridge penalty as the fix.
- How large are n and d, and do the rows arrive as a stream?

**Brute force:** Add a column of ones to `X`, build the normal equations and run Gauss-Jordan elimination. This costs $O(nd^2 + d^3)$ and gives the right answer in exact arithmetic. The test file does it with fractions, which are slow and have no rounding error. In floating point this version can fail when a feature has a large common offset, as the pitfalls show. A grid search over the weights is the naive alternative, and its cost grows exponentially with $d$.

**Optimal approach:** The base problem has two solvers.

*Direct fit.* The loss is $L(w, b) = \sum_i (y_i - x_i \cdot w - b)^2$. Setting the derivative for $b$ to zero gives $b = \bar y - \bar x \cdot w$. Put that back, and only centered data $X_c, y_c$ remains. Setting the derivative for $w$ to zero gives the normal equations:

$$X_c^\top X_c \, w = X_c^\top y_c$$

The key insight is geometric. At the best fit, the errors are at a right angle to every feature column. If a column still had some correlation with the errors, moving its weight would lower the loss.

1. Center every column and the targets.
2. Build the $d \times d$ matrix $X_c^\top X_c$ and the vector $X_c^\top y_c$.
3. Solve the system by elimination and back substitution.
4. Recover the intercept from the means.

*Gradient descent.* One loop serves both kinds of regression. Let $s_i = x_i \cdot w + b$ be the score of row $i$, and let $g_i$ be the derivative of the row's loss with respect to its score. The chain rule gives

$$\nabla_w = \frac{1}{n} \sum_i g_i x_i, \qquad \nabla_b = \frac{1}{n} \sum_i g_i.$$

For squared error, $g_i = 2(s_i - y_i)$. For the log loss, $g_i = \sigma(s_i) - y_i$. Nothing else changes, so `_descend` takes the row loss and its slope as arguments.

This is the version to write at the board first:

```python
def fit_gd(X, y, lr, steps):
    n, d = len(X), len(X[0])
    w, b = [0.0] * d, 0.0
    for _ in range(steps):
        err = [sum(p * q for p, q in zip(row, w)) + b - t for row, t in zip(X, y)]
        grad = [2 / n * sum(e * row[j] for e, row in zip(err, X)) for j in range(d)]
        w = [wj - lr * g for wj, g in zip(w, grad)]
        b -= lr * 2 / n * sum(err)
    return w, b
```

`solution.py` adds input checks, the loss history, the stopping rule and the divergence check. The direct fit also scales each feature to unit length before it solves, so that units do not decide whether the system looks singular.

**Why it is optimal:**

- **The direct fit is a global minimum:** Let $A$ be $X$ with a column of ones, and let $\theta$ satisfy $A^\top(y - A\theta) = 0$. For any change $\delta$ the cross term is zero, so $L(\theta + \delta) = L(\theta) + \lVert A\delta \rVert^2 \ge L(\theta)$. The minimum is unique exactly when the columns of $A$ are independent.
- **Gradient descent aims at the same point:** The loss is convex, so every point with zero gradient is a global minimum.
- **Every entry must be read:** At the optimum the errors sum to zero. Suppose that a solver skips target $y_i$. Changing $y_i$ by $\epsilon$ changes that sum for the old answer, so the old answer is no longer optimal. Suppose that it skips $x_{ij}$ where $w_j \ne 0$. Changing $x_{ij}$ changes the sum by $-w_j \epsilon$, which breaks optimality in the same way. So when every weight is nonzero, a correct solver must read all $nd$ entries. The $nd^2$ cost comes from the ordinary matrix product, and I do not claim that it is a lower bound.

**Complexity:**

- **Direct fit:** The time is $O(nd^2 + d^3)$. The centered copy takes $O(nd)$ memory and the system takes $O(d^2)$.
- **Gradient descent:** The time is $O(Tnd)$ for $T$ steps. The memory beyond the input is $O(n + d + T)$ for the core algorithm. The input checks also make one float copy of $X$.
- **Prediction:** The time is $O(nd)$.

**Variants:**

1. **Logistic regression:** For label 1 the row loss is $-\log \sigma(s) = \log(1 + e^{-s})$, and for label 0 it is $\log(1 + e^{s})$. Both have the form $\log(1 + e^t) = \max(t, 0) + \log(1 + e^{-|t|})$, and the exponent on the right is never positive, so it cannot overflow. A score of 1000 with label 0 therefore gives the loss 1000, while `log(1 - p)` would take the log of zero. The slope $\sigma(s) - y$ follows from differentiating these two forms. There is no closed form for the weights in general, so this model needs an iterative method.
2. **Ridge:** Add the penalty $\alpha$ to the diagonal of the centered matrix. Every eigenvalue rises by $\alpha$, so for $\alpha > 0$ the answer is unique in exact arithmetic. Because the data is centered, the intercept is not penalized. A penalty that is tiny next to a feature's sum of squares can still fail the near-tie check, and scaling the features first fixes that.
3. **Streaming rows:** The answer depends only on the row count, the means, the centered matrix and the centered products. When row $x$ arrives as row number $k$, let $g = x - \bar x_{old}$. The new mean is $\bar x_{old} + g/k$, and the matrix grows by $\frac{k-1}{k} \, g g^\top$. The products grow by $g \, (y - \bar y_{new})$. The cost is $O(d^2)$ per row, and the memory is $O(d^2)$ however many rows arrive.

**Follow-ups:**

1. **Learning rate:** The curvature of the mean squared error is $H = 2A^\top A/n$. Its largest eigenvalue $M$ is at most its trace, which is $2(1 + s)$. The loss is quadratic, so one step changes it by $-\eta \lVert g \rVert^2 + \frac{\eta^2}{2} g^\top H g \le -\eta(1 - \eta M/2)\lVert g \rVert^2$. With $\eta = 1/(2(1+s)) \le 1/M$, the loss falls by at least $\eta \lVert g \rVert^2 / 2$. So it never rises, up to rounding. The rate is cautious, and any rate below $2/M$ also works. The log loss has at most one eighth of this curvature when there is no penalty, so the same rate is safe there. In practice I would try a few rates a factor of 3 apart and read the loss curves.
2. **Which solver:** I use the direct formula when $d$ is small, because it needs one pass and no learning rate. I use gradient descent or mini-batches when a $d \times d$ matrix is too large, or when the loss has no closed form.
3. **Feature scaling:** The step size is limited by the direction with the largest curvature, so the flat directions learn slowly. I tried ten rows, where row `i` holds `i / 10` and `1000 * (7 * i % 10)`. The targets used weights 2 and 0.003 and intercept 1. The default rate diverged. The safe rate left the first weight near 0.00002 after 2,000 steps, and the true value was 2. After I standardized the features, the default rate met a gradient tolerance of 1e-10 in 158 steps. The test file repeats this run. I compute the mean and deviation on the training rows only, store them with the model, and apply them to new rows.
4. **Duplicated features:** The best weights are not unique, so the direct fit raises an error. I would drop one of the columns or add a ridge penalty. For near duplicates I would use a QR factorization, because forming $X^\top X$ squares the condition number. Gradient descent from zero still gives good predictions, but the individual weights should not be interpreted.
5. **Squared error for classes:** With a sigmoid, the slope becomes $2(p - y)p(1 - p)$. It is close to zero for a confident mistake, so the model learns slowly exactly where it is most wrong. That loss is also not convex in the weights. The log loss is the negative log-likelihood of a coin-flip model, and it avoids both problems.
6. **Separable classes:** Without a penalty there is no finite minimum. Scaling up a separating set of weights keeps lowering the loss, so the weights grow for as long as training runs. An L2 penalty gives a finite answer.
7. **Large or changing data:** Each machine can compute the count, the means and the centered sums for its own rows, and one machine merges them. For two groups, the merged matrix is the sum of both plus $\frac{n_1 n_2}{n_1 + n_2} g g^\top$, where $g$ is the gap between the two means. For data that changes over time, I would use a sliding window or multiply the old sums by a decay factor. Mini-batch gradient descent is the other choice, and it needs a decaying rate to settle.
8. **Extreme trips:** Squared error gives a trip with ten times the error one hundred times the loss. I would first check whether these trips are data errors. Then I would use the Huber loss, whose slope is clipped, so in `_descend` only the row loss and the row slope change. If the product needs a promise such as "90 percent of trips arrive by then", I would fit a quantile loss.
9. **Checking the code:** I compare the two solvers on random data. I recover known weights from targets without noise. I compare the gradient with central differences, and I check that the loss falls. I also check that the errors of the direct fit sum to zero and are at a right angle to each feature.

**Pitfalls:**

- Updating `w` first and then computing the gradient for `b` with the new `w` is a different algorithm.
- Testing a pivot with `== 0` misses nearly dependent columns, because rounding leaves a tiny pivot and huge weights.
- A constant column of 0.1 may not become exactly zero after centering, because the mean is rounded. The code subtracts the first row before it takes the mean.
- A large offset ruins the uncentered formula. For ten rows with the feature $10^8 + i$ and the target $3i + 2$, the textbook slope formula with raw sums gave about 3.22 in one run. The centered version gave 3.
- Dropping the factor 2, or using a sum where the loss is a mean, changes the meaning of the learning rate.
- `math.exp(1000)` raises `OverflowError` in Python, so the textbook sigmoid crashes for a score of -1000.
- `x ** 2` raises `OverflowError` for a huge float, while `x * x` returns infinity. The code uses the product and reports divergence with one clear error.

**How to say it in the interview:**

1. "First I want to confirm whether you mean linear or logistic regression, and whether NumPy is allowed. I will start with linear regression and squared error."
2. "The gradient is the average of the error times the input. I will write gradient descent first, with both updates computed from the old parameters. Each step costs O(nd)."
3. "Linear regression also has a direct solution. I center the data, solve a d by d system, and recover the intercept from the means. The cost is O(nd squared plus d cubed)."
4. "I test a perfect line, then a small case that I can check by hand, and then I check that both solvers agree. A duplicated column must raise an error."
5. "For logistic regression, only the row loss and its slope change. The slope is the probability minus the label, and I compute the loss from the score to avoid the log of zero."
6. "If the rows arrive as a stream, I keep the count, the means and the centered sums. The memory then depends on d and not on n."
