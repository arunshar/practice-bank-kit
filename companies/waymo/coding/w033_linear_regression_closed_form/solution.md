# w033 solution: Linear regression in closed form

The source prints the formula $w = (X^\top X)^{-1} X^\top y$. The question file leaves it out so that you practice the derivation.

**Clarifying questions:**

- Does the model have an intercept, and is it penalized if we add a penalty? I assume yes and no.
- Can features be duplicated or constant, and can there be more features than rows? I raise an error in the base version, and I offer ridge or the smallest weights as the fix.
- How large are n and d? The method builds a d by d matrix, so d decides whether it is practical.
- May I call `np.linalg.solve`, or do you want the elimination by hand? I assume that `solve` is allowed and that `lstsq` would skip the point of the question.
- Is `y` a vector of shape (n,)? I check this, because a (n, 1) array broadcasts silently.

**Brute force:** Append a column of ones to `X`, form the normal equations and run Gauss-Jordan elimination in plain Python. It costs $O(nd^2 + d^3)$ interpreted steps. The test file does this with exact fractions, so it is slow and has no rounding error. Gradient descent is the other simple baseline. It costs $O(nd)$ per step, and the number of steps grows with the condition number of $X^\top X$.

**Optimal approach:** The loss is $L(w) = \lVert y - Xw \rVert^2$. Its gradient is $-2X^\top(y - Xw)$. Setting the gradient to zero gives the normal equations:

$$X^\top X \, w = X^\top y$$

The key insight is geometric. At the best fit, the error vector is at a right angle to every feature column. If a column still had some correlation with the error, moving its weight would lower the loss.

The intercept needs no extra column. For any fixed $w$, the best intercept is $b = \bar y - \bar x \cdot w$. Put that back into the loss and only centered data remains. So the steps are to center `X` and `y`, solve the d by d system, and recover $b$ from the means.

This is the version to write at the board first:

```python
def fit(X, y, penalty=0.0):
    x_mean, y_mean = X.mean(axis=0), y.mean()
    Xc, yc = X - x_mean, y - y_mean
    gram = Xc.T @ Xc + penalty * np.eye(X.shape[1])
    w = np.linalg.solve(gram, Xc.T @ yc)
    return w, y_mean - x_mean @ w
```

`solution.py` adds three protections. It checks shapes and values. It scales each feature to unit length before solving, so units do not affect the singularity test. It also refuses a matrix whose smallest eigenvalue is too close to zero, because `np.linalg.solve` raises an error only when a pivot is exactly zero.

**Why it is optimal:** Let $w$ satisfy the normal equations and let $\delta$ be any change. The cross term is $-2\delta^\top X^\top(y - Xw) = 0$, so

$$L(w + \delta) = L(w) + \lVert X\delta \rVert^2 \ge L(w).$$

So $w$ is a global minimum. It is the only one exactly when $X\delta = 0$ forces $\delta = 0$, which means that the columns are independent. On running time, any correct method must read all $nd$ entries, because changing one entry can change the answer. The $nd^2$ cost is the cost of the ordinary matrix product, and I do not claim that it is a lower bound.

**Complexity:** Forming the Gram matrix takes $O(nd^2)$ time, and the eigenvalue check and the solve take $O(d^3)$. The centered copy takes $O(nd)$ memory and the system takes $O(d^2)$. Prediction takes $O(nd)$.

**Variants:**

1. **Ridge:** Add $\alpha I$ to the Gram matrix of the centered data. The new system is $(X_c^\top X_c + \alpha I) w = X_c^\top y_c$. Every eigenvalue rises by $\alpha$, so for $\alpha > 0$ the matrix is positive definite and the answer is unique. The cost does not change. In double precision, a penalty that is tiny next to the feature's sum of squares does not help. Two equal columns with values up to 9 million and a penalty of 1 are still refused by the code. The cure is to scale the features first, or to use $V \, \mathrm{diag}\!\left(\frac{s}{s^2 + \alpha}\right) U^\top y_c$ from the singular value decomposition.
2. **Second route:** Use the QR factorization $X_c = QR$. The normal equations become $Rw = Q^\top y_c$. The cost is still $O(nd^2)$ with a larger constant. The gain is accuracy, because the condition number of $X^\top X$ is the square of the condition number of $X$. NumPy has no triangular solver, so the code calls the general one.
3. **Smallest weights:** Use the singular value decomposition $X_c = U S V^\top$ and return $V S^{+} U^\top y_c$, where $S^{+}$ inverts only the singular values that are not close to zero. The dropped directions do not change any prediction on the training rows, so giving them weight would only make $w$ longer. Ridge approaches this answer as $\alpha \to 0$.
4. **Batches:** Keep the row count, the two means, the centered Gram matrix and the centered cross products. The merge of two groups adds their sums plus $\frac{n_1 n_2}{n_1 + n_2} \, g g^\top$, where $g$ is the gap between the two means. Memory is $O(d^2)$ plus one batch. The same merge combines partial results from many machines.

**Follow-ups:**

1. **Derivation:** The steps above give it. The Hessian is $2X^\top X$, and $v^\top X^\top X v = \lVert Xv \rVert^2 \ge 0$, so the loss is convex. The completed square is the stronger argument because it needs no calculus.
2. **Centering:**
   - In exact arithmetic, centering does not change the slopes of a plain fit that has an intercept. It lets us solve for the slopes first and then read the intercept from the means.
   - It helps the numbers. A single feature with the years 2000 to 2024 plus a ones column has a condition number of about 561,000. After centering it is about 7.2. The Gram matrix squares both numbers.
   - With ridge, centering keeps the penalty away from the intercept. If we penalized the intercept, adding 1000 to every target would change the slopes.
   - If the model has no intercept, do not center. That would fit a different model.
3. **Regularization:**
   - It fixes a singular system, which happens with duplicated features or with fewer rows than features.
   - It reduces variance. Along an eigenvector of $X_c^\top X_c$ with eigenvalue $\lambda$, ridge multiplies the plain solution by $\lambda / (\lambda + \alpha)$. Directions with little data shrink the most, and those are the directions where noise is amplified.
   - The price is bias, so the training error does not go down. The test error can go down.
   - Ridge is also the most likely answer under Gaussian noise with variance $\sigma^2$ and a Gaussian prior on the weights with variance $\tau^2$, where $\alpha = \sigma^2 / \tau^2$.
4. **Explicit inverse:** I would not compute it. `solve` needs fewer operations and usually loses fewer digits. For ill-conditioned data I would use QR or the singular value decomposition. An inverse is useful when I need the matrix itself, for example $\sigma^2 (X^\top X)^{-1}$ for the standard errors of the weights.
5. **Gradient descent:** I would choose it when d is so large that a d by d matrix does not fit or $d^3$ is too slow. It also suits streams that change over time and losses with no closed form, such as logistic loss. For large n and small d, the batch version needs one pass and no learning rate, so it is usually the better choice.
6. **Scaling features:** Scaling does not change the predictions of a plain fit, because the weights rescale to match. It changes ridge, because the penalty treats a weight per metre and a weight per kilometre differently. I would standardize before ridge with statistics from the training rows only, and I would convert the weights back afterwards. `fit_ridge` applies the penalty to the weights in the given units.
7. **Choosing the penalty:** I would use cross-validation over a logarithmic grid. One singular value decomposition per fold gives the answer for every penalty cheaply. For driving data I would split by drive or by location, because neighboring frames are nearly copies and a random split leaks.
8. **Weights and outliers:** For row weights $r_i$, solve $X^\top R X w = X^\top R y$ with weighted means for the centering. This equals scaling each centered row by $\sqrt{r_i}$. For outliers, squared error gives extreme rows too much pull. I would use the Huber loss, which can be solved by repeating the weighted fit with updated weights.

**Pitfalls:**

- A target of shape (n, 1) minus predictions of shape (n,) gives an (n, n) array and no error message. The code checks the shape first.
- A `LinAlgError` does not catch every singular matrix. Rounding can leave a tiny pivot, and `solve` then returns huge weights with no warning.
- A constant column that holds 0.1 may not become exactly zero after centering, because the mean is rounded. The code subtracts the first row before it takes the mean, so the column becomes exactly zero.
- Large offsets destroy the uncentered formula. I fitted $y = 3i + 2$ for ten rows with the feature $10^8 + i$. The inverse formula with a ones column gave a slope of about 3.18 on my machine, and the centered version gave 3.
- Adding $\alpha$ to the diagonal entry of a ones column penalizes the intercept by mistake.
- The penalty for a mean squared error differs from the penalty for a summed squared error by a factor of n.

**How to say it in the interview:**

1. "I will minimize the sum of squared errors with an intercept. First I want to confirm the shapes, and what to do when the features are dependent."
2. "The gradient is zero when the error is at a right angle to every column. That gives $X^\top X w = X^\top y$, and completing the square shows that this is the global minimum."
3. "I center both sides, so the intercept drops out of the system. I recover it from the means at the end."
4. "I call `solve` and I do not form the inverse. The cost is $O(nd^2 + d^3)$, and memory beyond the data copy is $O(d^2)$."
5. "I test a perfect line first, then a small noisy case that I can check by hand, then a duplicated column that must raise an error."
6. "If the matrix is close to singular, I add a ridge penalty on the centered data, or I switch to QR or the singular value decomposition. If the data is too large for memory, I add up the same statistics batch by batch."
