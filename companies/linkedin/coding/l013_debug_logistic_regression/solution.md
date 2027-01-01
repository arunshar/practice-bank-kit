# l013 solution: debug a logistic regression implementation

**Clarifying questions:**

- Is the objective the mean over samples or the sum? I use the mean, so the gradient carries $1/m$.
- Are the labels 0 and 1, or -1 and 1? The formulas below hold for 0 and 1 only.
- Does the model have a bias, and is there any regularization? I start with weights only and no penalty.
- What does the caller pass to `sigmoid_derivative`, the logit $z$ or the activation $h$? The answer decides which formula is right.
- May I change the function names and add a small test? A test shows that each repair works.

**The defects:**

| Place | Wrong code | Repair |
|---|---|---|
| `compute_gradient` | `X.T @ h / m` never uses the labels | `X.T @ (h - y) / m` |
| `sigmoid_derivative(z)` | `z * (1 - z)` treats a logit as an activation | `sigmoid(z) * (1 - sigmoid(z))` |
| `compute_cost` | only $-y\log h$ is present, so negative samples cost nothing | add $-(1 - y)\log(1 - h)$ and clip $h$ |
| `sigmoid` | `np.exp(-z)` overflows for a large negative $z$ | choose the formula by the sign of $z$ |

The first three come from the source. The last one is this bank's reading of its overflow requirement.

Two facts help you find the first defect without algebra. Every entry of $h$ is positive, so with positive features the wrong gradient is positive for any labels. Training then lowers every weight forever. The gradient must also change when a label changes, and the wrong one does not.

**Brute force:** Estimate each gradient component from loss values, as $(L(w + \epsilon e_j) - L(w - \epsilon e_j)) / 2\epsilon$. Each loss costs $O(md)$, and there are $2d$ of them, so one gradient costs $O(md^2)$ time. This is too slow for training with $d = 100$, but it is an excellent check of the fast formula. `numerical_gradient` implements it.

**Optimal approach:** The key insight is that the sigmoid slope cancels against the derivative of the cross-entropy, and only the prediction error $h - y$ remains.

Write the shapes first: $X$ is $(m, d)$, $w$ is $(d,)$, and $z$, $h$ and $y$ are $(m,)$. The loss is

$$L = -\frac{1}{m}\sum_{i=1}^{m}\left[y_i \log h_i + (1 - y_i)\log(1 - h_i)\right], \quad h = \sigma(z), \quad z = Xw + b.$$

For one sample with loss $\ell_i$, the chain rule has three factors:

1. The loss with respect to the probability is $\frac{\partial \ell_i}{\partial h_i} = -\frac{y_i}{h_i} + \frac{1 - y_i}{1 - h_i} = \frac{h_i - y_i}{h_i(1 - h_i)}$.
2. The probability with respect to the logit is $\frac{\partial h_i}{\partial z_i} = h_i(1 - h_i)$.
3. The logit with respect to the weights is $\frac{\partial z_i}{\partial w} = x_i$.

The product of the first two is $\frac{\partial \ell_i}{\partial z_i} = h_i - y_i$. The weight gradient of one sample is therefore $(h_i - y_i)\,x_i$. The mean over all samples is

$$\boxed{\nabla_w L = \frac{1}{m} X^\top (h - y)}$$

The shapes agree, because $(d, m)$ times $(m,)$ gives $(d,)$. The code computes $z$, then $h$, then the residual $h - y$, and then one matrix product.

**Why it is optimal:** The method reads each entry of $X$ a constant number of times, and no correct exact method can skip an entry. Suppose that a method never reads $x_{ij}$. If $w_j \ne 0$, changing $x_{ij}$ changes $z_i$, and the loss is strictly monotone in $z_i$, so the loss changes. If $w_j = 0$, then $z$ stays the same, but component $j$ of the gradient contains the term $(h_i - y_i)x_{ij}/m$. In exact arithmetic $h_i$ lies strictly between 0 and 1, so $h_i - y_i \ne 0$ and that component changes. The method would return the same answer for two inputs with different answers. This proves an $\Omega(md)$ lower bound for returning the unclipped loss and the gradient.

**Complexity:** One loss or one gradient takes $O(md)$ time. The formulas alone need only $O(m + d)$ extra space. This code uses $O(md)$ extra space, because its check for NaN and infinity builds a temporary mask with one byte per entry of $X$. Training for $T$ steps takes $O(Tmd)$ time and keeps a list of $T + 1$ costs. The program version also stores the parsed $m \times d$ matrix. The code first converts the inputs to float64, which makes one copy of $X$ when it has another type.

**Variants:**

- **Bias term:** Since $\partial z_i / \partial b = 1$, the bias gradient is the mean residual, $\frac{1}{m}\sum_i (h_i - y_i)$. This equals the gradient for the weight of an added column of ones, and a test checks it.
- **Helper that receives the activation:** `sigmoid_derivative_from_activation(h)` returns $h(1 - h)$ and does not apply the sigmoid again. It rejects values outside $[0, 1]$, which catches many calls that pass a logit by mistake. It cannot catch a logit that happens to lie in $[0, 1]$, so the parameter name still matters.
- **Loss on logits:** Put $h = \sigma(z)$ into the loss of one sample. It becomes $\log(1 + e^z) - yz$, and the code uses the equal form $\max(z, 0) - yz + \log(1 + e^{-|z|})$. The exponent is at most 0, so this form does not overflow and needs no clipping.

**Follow-ups:**

1. **Derivation:** Use the three factors above, and finish at $\frac{1}{m}X^\top(h - y)$. The reported candidate derived the gradient but ran out of time before simplifying it. The interviewer gave the missing final form as feedback, and the candidate did not pass this question. State the final form early and then prove it. As practice, the source suggests doing the whole derivation in 15 minutes with the shape written next to every term.
2. **Gradient check:** Compare `compute_gradient` with the central difference on three rows and require agreement within $10^{-5}$ in each component. Use the loss on logits for this check. The clipped loss is flat for saturated samples, so its numerical slope is 0 there although the true gradient is not.
3. **Role of the derivative helper:** The final gradient does not call it, because the factor $h(1 - h)$ cancels. The helper is needed when the loss does not match the sigmoid. With the mean of $\frac{1}{2}(h - y)^2$, the gradient is $\frac{1}{m}X^\top\left((h - y) \odot h \odot (1 - h)\right)$, and it becomes very small for a confident wrong prediction. The helper is also needed for hidden sigmoid layers.
4. **Clipping:** The limits exist only to keep $\log 0$ out of the loss. The gradient has no logarithm, so it uses the raw $h$. Clipping there would change the residual by at most $10^{-15}$, so it does little harm, but it mixes two separate concerns.
5. **Regularization:** Add $\lambda w$ to the weight gradient and add the penalty to the loss. Leave the bias out of the penalty, because it only sets the base rate. The penalty also gives a finite optimum when the classes can be separated perfectly. Without it the weights keep growing in that case.
6. **Scale:** The gradient is a sum over rows, so workers can compute $X_k^\top(h_k - y_k)$ on their own rows, and a reducer adds the parts and divides by $m$. Minibatch gradient descent uses an unbiased estimate from a random subset of rows. For sparse features, a sparse matrix product makes the cost proportional to the number of nonzero entries.

**Pitfalls:**

- Do not spend too long on the derivative helper. The reports name it as the usual place where time is lost, and the final gradient matters more.
- Check the shape of `y`. If `h` is $(m,)$ and `y` is $(m, 1)$, then `h - y` silently becomes an $(m, m)$ matrix.
- Do not use `np.where` with both sigmoid formulas inside it. NumPy evaluates both arguments, so the overflow warning remains.
- Know that clipping hides large errors. At $z = 1000$ and $y = 0$ the true loss is 1000, but the clipped loss is about 34.54.
- Expect a small asymmetry in the clipped loss. In float64, $1 - (1 - 10^{-15})$ is about $9.992 \times 10^{-16}$, so a fully wrong negative costs 34.539576 and a fully wrong positive costs 34.538776.
- Do not judge the repair by accuracy alone. A wrong loss does not change the trained weights, because `fit` uses only the gradient.
- Use a small learning rate or scale the features. The loss is convex, but a step that is too large can still raise it.

**How to say it in the interview:**

1. "I will write the shapes and the loss first, so that I can compare each function with the mathematics."
2. "The gradient never uses `y`. That cannot be right, because changing the labels must change the direction of training."
3. "The loss has only the positive term, so a negative sample costs nothing. I will add the second term and clip before the log."
4. "This helper receives $z$, so it must apply the sigmoid first. The short formula $h(1 - h)$ is for a caller that already has $h$."
5. "The slope $h(1 - h)$ cancels with the loss derivative. That leaves $h - y$ per sample, and the closed form is $X^\top(h - y)/m$."
6. "I will confirm it with finite differences on three rows. I will also run one case with very large logits to test for overflow."
