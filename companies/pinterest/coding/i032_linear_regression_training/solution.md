# i032: Solution

Only a short summary was available, so the exact formulas, the examples, the variants and the follow-ups are mine. The task itself comes from the source: fill in the gradient and the update of a given loop. In the real sitting, copy the scale of the loss from the page.

**Clarifying questions:** Nobody answers questions in an online assessment, so look for these facts in the instructions.

- What is the scale of the loss? The forms $\frac{1}{n}$ and $\frac{1}{2n}$ give gradients that differ by a factor of 2.
- Is there a separate bias, or does the data already hold a column of ones?
- Is NumPy available for this task? The rule differs between sittings and problems.
- Is the loss recorded before or after the update? The given loop decides this.
- What does the function return, and is the result rounded?

**Brute force:** Estimate each derivative numerically. Move one parameter up and down by a small $h$, compute the loss twice, and divide the difference by $2h$. This takes $2(d+1)$ loss computations of $O(nd)$ each, so one epoch costs $O(nd^2)$ time. It is slow for training, but it is a good independent check. The tests use it with exact fractions.

**Optimal approach:** Translate the two given formulas directly, and compute each row's error once.

The key insight is that the error $e_i = \hat y_i - y_i$ appears in the derivative of every parameter. The code computes $e_i$ once per row, adds $e_i x_{ij}$ to the running sum of each weight, and adds $e_i$ to the running sum of the bias. One row then costs $O(d)$. The two missing steps are:

```python
# TODO 1: the derivatives
weight_sums, bias_sum = [0.0] * d, 0.0
for row, target in zip(rows, targets):
    error = sum(w * x for w, x in zip(weights, row)) + bias - target
    for j in range(d):
        weight_sums[j] += error * row[j]
    bias_sum += error
weight_grads = [2 / n * s for s in weight_sums]
bias_grad = 2 / n * bias_sum

# TODO 2: the update
weights = [w - learning_rate * g for w, g in zip(weights, weight_grads)]
bias = bias - learning_rate * bias_grad
```

`solution.py` adds input checks and the variants around these lines. You can skip the checks in the assessment unless the page asks for them.

**Why it is optimal:** Consider one gradient at zero weights and zero bias, with every target nonzero. The derivative for weight $j$ is $-\frac{2}{n} \sum_i y_i x_{ij}$. A change in any single $x_{ij}$ changes this value, so an exact method must read all $nd$ features. One gradient therefore needs $\Omega(nd)$ time in the worst case, and the code uses $O(nd)$. This bound covers one epoch. It does not show that $E$ epochs need $E$ times the work. When $E$ is large and $d$ is small, you can build $X^T X$ and $X^T y$ once in $O(nd^2)$ time, and then each update costs $O(d^2)$.

**Complexity:** Training takes $O(E \cdot n \cdot d)$ time for $E$ epochs. The model and the running sums need $O(d)$ space, and the loss history needs $O(E)$. The code also makes an $O(nd)$ checked copy of the data, and the assessment version does not need it.

**Variants:**

- **Another loss scale:** The factor $c$ multiplies the loss, so it also multiplies every derivative. With $c = \frac{1}{2}$ the 2 cancels, and the gradient becomes $\frac{1}{n} \sum_i e_i x_{ij}$.
- **No bias term:** Set the bias derivative to zero, or leave out the bias lines. The fitted line then has to pass through the origin.
- **Penalty on large weights:** Add $2 \lambda w_j$ to the derivative of each weight. The bias has no penalty, because a penalty would pull all predictions toward zero.
- **Small groups of rows:** Run the same two steps on each group, and average over the real size of the group. Shuffle a list of row indices once per epoch, so that each row keeps its own target. An epoch still costs $O(nd)$, but it makes $\lceil n / B \rceil$ updates for batch size $B$.

**Follow-ups:**

1. **How do you check the derivatives?** I compare them with central differences on a small random input. For a squared loss, the central difference is exact apart from rounding, because the loss is quadratic in each parameter. I also train on points that lie on a known line and check that the model recovers it.
2. **What if the loss grows?** I first check the sign of the update, because a plus sign climbs the loss. If the sign is right, the learning rate is probably too large. On this quadratic loss, the full-batch loop converges for any rate below $2 / \lambda_{\max}$, where $\lambda_{\max}$ is the largest eigenvalue of the matrix of second derivatives. In practice I try rates such as 0.1, 0.03 and 0.01, and I keep the largest one that lowers the loss steadily.
3. **What does the scale of the loss change?** The best model stays the same, because a positive factor does not move the minimum. The path changes, because the factor acts like a change of the learning rate. A $\frac{1}{2n}$ loss with rate $2\eta$ makes the same updates as a $\frac{1}{n}$ loss with rate $\eta$. An automatic grader compares numbers after a fixed number of epochs, so the wrong factor fails the task.
4. **How do you write it with NumPy?** I use one matrix product for the predictions and one for the weight derivatives. I ran this version against `solution.py` on random data, and the results agreed. The bank tests do not include it, because they use only the standard library.

   ```python
   import numpy as np

   def train_numpy(X, y, learning_rate, epochs):
       X = np.asarray(X, dtype=float)              # shape (n, d)
       y = np.asarray(y, dtype=float).reshape(-1)  # shape (n,)
       n, d = X.shape
       w, b, losses = np.zeros(d), 0.0, []
       for _ in range(epochs):
           error = X @ w + b - y                   # shape (n,)
           losses.append(float(np.mean(error ** 2)))
           grad_w = 2 / n * (X.T @ error)          # shape (d,)
           grad_b = 2 / n * error.sum()
           w -= learning_rate * grad_w
           b -= learning_rate * grad_b
       return w, float(b), losses
   ```

5. **Why not use the direct formula?** The normal equations $X^T X w = X^T y$ give the answer without a learning rate, and they suit a small $d$. Building and solving them costs $O(nd^2 + d^3)$ time and $O(d^2)$ memory, which is expensive for many features. The loop uses $O(d)$ extra memory, it can read the data in pieces, and it also works for losses that have no direct formula.
6. **Why does feature scaling matter?** One learning rate serves all weights. A feature with large values makes the loss steep in its direction and forces a small rate, and the other weights then learn slowly. Standardizing each feature with the training mean and standard deviation makes the steepness similar. The same mean and deviation must be used at prediction time.
7. **When would you use small groups?** I use them when the data is large, because the model improves many times during one pass. The price is a noisier step. With a constant rate on noisy data, the parameters keep moving around the minimum, so I lower the rate over time.

**Pitfalls:**

- Use a minus sign in the update.
- Compute all derivatives before you change any parameter. If you change the weights first and then predict again for the bias, you run a different algorithm.
- Define the error as prediction minus target. The reversed order flips the sign of the gradient.
- Reset the running sums to zero in every epoch.
- Divide by the number of rows $n$. A division by $d$ gives the same result when $n = d$, so a square test case hides this bug.
- In NumPy, targets of shape `(n, 1)` minus predictions of shape `(n,)` silently give an `(n, n)` matrix. Flatten the targets first.
- Put $\frac{1}{n}$ in only one place. It is easy to divide once in the row loop and again at the end.
- Get this task working before you polish it, because the other tasks share the same clock.

**How to say it in the interview:** The report describes an online assessment, so use this as your own checklist, or say it aloud in a live round.

1. "I will read the given formulas first and note the scale of the loss and whether there is a bias."
2. "Each row has one error, which is prediction minus target. Every derivative uses that same error."
3. "The weight derivative is $\frac{2}{n}$ times the sum of error times feature. The bias derivative is $\frac{2}{n}$ times the sum of errors."
4. "I compute all derivatives first, and then I subtract the learning rate times the derivative from each parameter."
5. "I trace two rows, $x = 1, 2$ with $y = 2, 4$, at a rate of 0.1. The errors are $-2$ and $-4$, so the derivatives are $-10$ and $-6$. The first step gives $w = 1$ and $b = 0.6$, and the loss falls from 10 to 1.06."
6. "Each epoch costs $O(nd)$. If the loss grows, I check the sign and then lower the rate."
