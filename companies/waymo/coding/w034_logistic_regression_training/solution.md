# w034 solution: Logistic regression trained with gradient descent

**Clarifying questions:**

- Are the labels 0 and 1, or -1 and 1? I use 0 and 1 and refuse anything else, because the gradient formula depends on it.
- Is the loss a mean or a sum over rows? I use the mean, so the learning rate does not change with n.
- Do you want regularization? I include an optional L2 penalty on `w` and leave the intercept out of it.
- When should training stop? I use a step limit and an optional test on the largest gradient entry.
- Full data or mini-batches? I start with full data, because it is deterministic and easy to check.

**Brute force:** Loop over every row and every feature in Python to build the score, the loss and the gradient. One step costs $O(nd)$, and the interpreter runs every operation. The answer is correct for moderate scores, but it is slow, and the textbook formula $\log(p)$ fails when $p$ rounds to 0. The test file holds this version as its reference.

**Optimal approach:** Write the two passes as matrix products and compute the loss from the scores.

1. **Forward:** The scores are $z = Xw + b$, and the probabilities are $p = \sigma(z)$.
2. **Loss:** For label 1 the loss of a row is $-\log \sigma(z) = \log(1 + e^{-z})$. For label 0 it is $\log(1 + e^{z})$. Let the margin $m$ be $z$ for label 1 and $-z$ for label 0. Then both cases are $\log(1 + e^{-m})$, which is `np.logaddexp(0, -m)`.
3. **Gradient:** The derivative of a row's loss with respect to its score is $p - y$. To see this for label 1, differentiate $\log(1 + e^{-z})$ and get $-e^{-z}/(1 + e^{-z}) = p - 1$. Label 0 gives $p$ in the same way. The chain rule then gives $\nabla_w = X^\top (p - y)/n + \lambda w$ and $\nabla_b = \mathrm{mean}(p - y)$.
4. **Step:** Set $w \leftarrow w - \eta \nabla_w$ and $b \leftarrow b - \eta \nabla_b$, using the old parameters for both gradients.

The key insight is that the sigmoid and the log cancel, so the gradient is only the prediction error times the input. The loss should use the same cancellation. A score of 1000 with label 0 has loss 1000, but `log(1 - p)` would compute the log of zero. The sigmoid itself uses $e^{-|z|}$, which lies in $[0, 1]$ and cannot overflow.

**Why it is optimal:** Two separate claims support the method.

- **The answer is the right one:** The Hessian is $A^\top S A / n$ plus $\lambda$ on the entries for $w$. Here $A$ is $X$ with a column of ones, and $S$ is diagonal with entries $p_i(1 - p_i) > 0$. This matrix is positive semidefinite, so the loss is convex and every point with zero gradient is a global minimum. If $\lambda > 0$ and both classes appear, the loss grows in every direction and is strictly convex, so there is exactly one minimum.
- **A step cannot skip data:** Suppose that an algorithm returns the exact full gradient at $w = 0, b = 0$ without reading entry $x_{ij}$. The residual of row $i$ there is $\pm 1/2$. Changing $x_{ij}$ by $\delta$ changes the gradient entry $j$ by $\pm\delta/(2n)$, so the algorithm would be wrong on one of the two inputs. An exact dense gradient therefore needs $\Omega(nd)$ reads, and this code does $O(nd)$ work.

The second claim is about one exact step. It does not say that full-data gradient descent has the lowest total cost. Mini-batches use inexact gradients, and Newton's method uses fewer and more expensive steps.

**Complexity:** Let $T$ be the number of steps.

- **Time:** Training costs $O(Tnd)$. Each step does one product with $X$ and one with $X^\top$. The loss reuses the scores of the forward pass, so it adds only $O(n + d)$.
- **Memory:** The training steps need $O(n + d)$ working memory beyond the input, plus $O(T)$ for the loss history. The input check also builds a temporary boolean array with the same shape as `X`, so the peak extra memory is $O(nd + T)$.
- **Steps needed:** Let $L$ be the largest curvature and use $\eta = 1/L$. If a minimum $\theta^*$ exists, a standard result for convex functions bounds the loss gap after $T$ steps by $L \lVert \theta^* \rVert^2 / (2T)$ from a zero start. A positive $\lambda$ usually makes the convergence much faster near the minimum.

**Variants:**

1. **Mini-batches:** `fit_minibatch` draws a new permutation for each pass and slices it. One pass costs $O(nd)$ for all of its steps, plus $O(nd)$ for the full loss that the tests ask for. In production I would log a running batch loss and skip that extra pass. The batch gradient is noisy, so with a constant rate the parameters keep moving around the minimum. A decaying rate removes that. The last short batch divides by its own size.
2. **Softmax:** The score matrix $Z = XW + b$ has shape (n, K). The gradient has the same form as before, because the derivative with respect to $Z$ is $P - Y$, where $Y$ is the one-hot label matrix. The code subtracts 1 at `P[rows, y]` and never builds $Y$. It subtracts the row maximum before `exp`, so the largest exponent is 0. Each step costs $O(ndK)$.
   - Adding the same vector to every column of $W$ changes no probability, so without a penalty the parameters are not unique.
   - With two classes, the score gap $W_{:,1} - W_{:,0}$ follows binary logistic regression with twice the learning rate and half the penalty. The tests use this as an independent check.

**Follow-ups:**

1. **Learning rate:** Each $p(1 - p)$ is at most $1/4$. The curvature in any direction is therefore at most $L = m/4 + \lambda$, where $m$ is the largest eigenvalue of $A^\top A / n$. For such a function, a step of size $\eta$ satisfies $f(\theta - \eta g) \le f(\theta) - \eta(1 - \eta L/2)\lVert g \rVert^2$. With $\eta = 1/L$ the loss falls by at least $\lVert g \rVert^2 / (2L)$, so it never rises in exact arithmetic. This rate is cautious. In practice I would try a few rates a factor of 3 apart and read the loss curves, or use a line search. The softmax curvature per score is at most $1/2$, so $1/(m/2 + \lambda)$ is safe there.
2. **Separable classes:** Without a penalty there is no finite minimum. Scaling a separating $w$ up keeps lowering the loss toward 0, so the weights keep growing and the probabilities move toward 0 and 1. The accuracy looks perfect while the confidence is not justified. An L2 penalty gives a finite solution, and early stopping also limits the growth. The tests show the growth without a penalty and a fixed value with one.
3. **Squared error:** The gradient of $(p - y)^2$ with respect to the score is $2(p - y)p(1 - p)$. The extra factor is close to 0 for a confident mistake. At score -10 with label 1, the log loss gives a gradient near -1, and squared error gives about $-0.00009$. The squared-error objective is also not convex in $w$. The log loss is the negative log-likelihood of a Bernoulli model, which is the principled reason to use it.
4. **Second-order methods:** Newton's method solves with the Hessian. One step costs $O(nd^2 + d^3)$, and it often needs only a handful of steps. I would use it for small d. It needs a penalty or damping when the classes are separable. L-BFGS is a good default for medium problems that fit in memory. Mini-batch methods suit data that is very large or streamed.
5. **Scaling:** Yes, it matters. If one feature is in meters and another in millimeters, the curvature differs greatly by direction. The safe rate is set by the largest direction, so the smallest one learns slowly. Standardize with the mean and deviation of the training set only, and store them with the model. Scaling also makes one L2 strength fair across features.
6. **Rare positives:** First I would change the metric to precision and recall, or to the area under the precision-recall curve. Accuracy is 99 percent for a model that always predicts 0. Then I would choose the threshold from the cost of each error. If I reweight the positives by a factor $c$, the modeled odds rise by about $c$, so the probabilities are no longer calibrated. For a well-specified model, subtracting $\log c$ from `b` corrects that. Without reweighting, the unpenalized intercept makes the mean predicted probability equal the base rate at the minimum, because $\nabla_b = 0$.
7. **L1:** The penalty $\lambda \lVert w \rVert_1$ has no derivative at 0. Take the plain gradient step on the data loss, then shrink each weight toward 0 by $\eta\lambda$ and clip it at 0. In code this is `np.sign(w) * np.maximum(np.abs(w) - lr * lam, 0)`. This proximal step produces exact zeros, so it selects features.

**Pitfalls:**

- A label array of shape (n, 1) minus a probability array of shape (n,) broadcasts to (n, n) and raises no error. The code checks the shape first.
- `np.log(p)` with a clipped `p` hides the overflow problem and returns a wrong loss for large scores. It also has a gradient that does not match the training step.
- Updating `w` and then computing the gradient for `b` with the new `w` is a different algorithm.
- Dividing the last short batch by `batch_size` makes its step too small.
- A penalty on the intercept pulls the predictions toward 0.5.
- A convergence test that looks only at `w` can stop while `b` is still far from its best value.
- With `l2 = 0`, do not compute `l2 * (w @ w)` anyway. If the sum of squares overflows, the product is 0 times infinity, which is NaN.
- With `l2 > 0`, a rate above $2/\lambda$ makes the weights oscillate with growing size. The code raises FloatingPointError when the loss overflows.

**How to say it in the interview:**

1. "I will use labels 0 and 1, the mean log loss and an optional L2 penalty on the weights only. Let me write the shapes first: X is n by d, w is d, and the scores are n."
2. "The loss for a row is log of one plus e to the minus margin. I will compute it from the score with `logaddexp`, so a large score cannot give the log of zero."
3. "The derivative with respect to the score is p minus y. So the weight gradient is X transpose times the error over n, and the intercept gradient is the mean error."
4. "The training loop does one forward pass, records the loss, and updates both parameters from the old values. Each step costs O(nd)."
5. "I will test it with a two-row case by hand. At zero every probability is 0.5 and the loss is log 2. Then I will compare the gradient with central differences and check that the loss falls."
6. "The problem is convex, so any flat point is a global minimum. If the classes are separable, I add a penalty, because the weights would otherwise keep growing. For large data I would switch to mini-batches."
