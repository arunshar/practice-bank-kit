# m073: Solution

Only a title and three keywords were available, so the statement, the examples, the variants and the follow-ups are mine. Agree on the model and the loss with the interviewer before you write code.

**Clarifying questions:**

- Which model and loss do you want? I assume a linear model with a bias and mean squared error.
- Does the loss have a factor of one half? It changes the gradient by a factor of 2, so it also changes what a learning rate means.
- Does "stochastic" mean one row per step or a mini-batch? I support both through `batch_size`.
- Should I shuffle each epoch, and should I keep a short last batch? I assume yes to both.
- Do you want plain Python or NumPy?

**Brute force:** Estimate each derivative numerically. Move one parameter up and down by a small $h$, compute the loss twice, and divide the difference by $2h$. This needs $2(d+1)$ loss computations per batch, so one epoch over $n$ rows costs $O(n d^2)$ time. It is too slow for training, but it is a good independent check, and the tests use it.

**Optimal approach:** Derive the gradient by hand, and share one number across all features of a row.

For a batch $B$ with prediction $\hat y_i = w \cdot x_i + b$, the loss is $\frac{1}{|B|} \sum_{i \in B} (\hat y_i - y_i)^2$. The chain rule gives:

$$\frac{\partial L}{\partial w_j} = \frac{2}{|B|} \sum_{i \in B} (\hat y_i - y_i)\, x_{ij}, \qquad \frac{\partial L}{\partial b} = \frac{2}{|B|} \sum_{i \in B} (\hat y_i - y_i)$$

The key insight is that the factor $2(\hat y_i - y_i)$ is the same for every weight. The code computes it once per row and multiplies it by each feature, so a row costs $O(d)$. The loop has these steps:

1. Start all parameters at zero. This is safe here because the loss is convex. A network with hidden layers needs random starting weights to make its units differ.
2. At the start of each epoch, shuffle a list of row indices. The rows and targets stay in place, so each row keeps its own target.
3. Take the next `batch_size` indices, and average the gradient over the actual number of rows in that batch.
4. Subtract the learning rate times the gradient from every parameter.
5. After the epoch, compute the loss on all rows and store it.

**Why it is optimal:** The result of one exact epoch can depend on every feature value. If a method skipped one value, an input that differs only there could need a different answer. One epoch therefore needs $\Omega(nd)$ time, and the code uses $O(nd)$. This bound covers a single epoch. It does not show that $E$ epochs need $E$ times the work. Full-batch training on squared loss can first build $X^T X$ in $O(nd^2)$ time and then run each epoch in $O(d^2)$ time.

**Complexity:** Training takes $O(E \cdot n \cdot d)$ time for $E$ epochs. The per-epoch loss adds one more pass, which does not change the bound. The parameters and velocities need $O(d)$ space, the index list needs $O(n)$, and the loss history needs $O(E)$. The code also makes an $O(nd)$ validated copy of the data, which you can drop in an interview.

**Variants:**

- **Momentum:** Keep a velocity $v \leftarrow \mu v + g$ and update $w \leftarrow w - \eta v$. A steady gradient grows the step toward $\eta g / (1 - \mu)$, so a high momentum often needs a smaller learning rate. Setting $\mu = 0$ gives plain SGD.
- **L2 penalty:** Add $2 \lambda w_j$ to the derivative of each weight. The bias has no penalty, because shrinking it would pull all predictions toward zero. With plain SGD this equals multiplying the weights by $1 - 2 \eta \lambda$ before the data step, which is weight decay.
- **Binary labels:** Let $z$ be the model score and $p = 1 / (1 + e^{-z})$. The derivative of the log loss with respect to $z$ is $p - y$, so the loop stays the same and only the per-row slope changes. Compute the loss as $\max(z, 0) - yz + \log(1 + e^{-|z|})$, which avoids overflow and the log of zero.

**Follow-ups:**

1. **How do you check the gradient?** Compare it with central differences on a small random input. For squared loss the central difference is exact apart from rounding, because the loss is quadratic in the parameters. I would also train on a few rows that a line fits exactly, and check that the loss goes to zero.
2. **How do you choose the learning rate?** Try values on a log scale and keep the largest one that lowers the loss steadily. For full-batch descent on a quadratic loss, the steps are stable when $\eta < 2 / \lambda_{\max}$, where $\lambda_{\max}$ is the largest eigenvalue of the Hessian. Above that limit the error grows in that direction. Scaling the features to similar ranges allows a larger rate and speeds up training.
3. **How does the batch size matter?** If rows are sampled independently, the variance of the batch gradient falls as $1/|B|$. A larger batch gives a smoother step and uses vector hardware better, but it gives fewer updates per epoch. A common starting rule raises the learning rate with the batch size and adds a warm-up, and it needs checking by experiment.
4. **Why shuffle in every epoch?** Sorted data gives batches that do not represent the whole set, for example batches with one class only. The updates then pull the model back and forth. A fresh order each epoch also avoids repeating the same order bias. Truly sequential data may need blocks that keep the time order.
5. **Why does the loss stop early?** With a constant rate, noisy data keeps the gradient of a small batch away from zero even at the minimum. The parameters then move around the minimum in a region whose size grows with the rate. Lower the rate over time, enlarge the batch, or average the recent parameters. When a linear model fits the data exactly, every row gradient is zero at the solution, so this noise vanishes.
6. **How does Adam differ?** Adam keeps a running mean of the gradient and a running mean of its square for each parameter. It corrects both for their zero start and divides the first by the square root of the second. Each parameter gets its own step size, which helps with sparse or badly scaled gradients. It stores two extra values per parameter, while momentum stores one. With Adam an L2 term in the gradient is no longer the same as weight decay, and AdamW applies the decay separately.
7. **How do you train on many machines?** Split the data, let each worker compute the gradient of its own batch, and average the gradients with all-reduce before each update. With equal local batches this matches one large batch. Weight the average by row count when the batches differ in size. Shuffle the shards, and shuffle again inside a buffer on each worker.

**Pitfalls:**

- The sign must be a minus. Adding the gradient raises the loss.
- Update all parameters from the same gradient. Changing the weights first and then predicting again for the bias gives a different algorithm.
- Divide a short last batch by its own size. Dividing by `batch_size` makes its step too small.
- Shuffling rows without their targets breaks the pairs. Shuffling the caller's list changes their data.
- Creating the random generator inside the epoch loop reuses the same random draws in every epoch.
- Use `error * error` in Python. A huge float with `** 2` raises `OverflowError`, while the product gives `inf`, which the divergence check catches.

**How to say it in the interview:**

1. "I will fit a linear model with a bias on mean squared error, using mini-batches. Is that the version you want?"
2. "The gradient is the average of two times the error times the input. The error is shared by all features, so each row costs time proportional to the number of features."
3. "Each epoch shuffles the indices, walks through the batches, averages over the real batch size, and steps against the gradient."
4. "Let me trace two rows, $x = 1, 2$ with $y = 2, 4$, at a rate of 0.1 and one row per step. The first step gives $w = 0.4$ and $b = 0.4$. The second gives $w = 1.52$ and $b = 0.96$."
5. "I would test the gradient with central differences, and then check that training recovers a known line."
6. "The natural extensions are momentum, an L2 penalty and logistic loss. Logistic loss only changes the slope for each row."
