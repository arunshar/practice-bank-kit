# w063: solution

**Clarifying questions:**
- What shapes can the input have, and along which axis do the weights sum to 1?
- Can the scores contain infinity or NaN, for example from a mask?
- Should the result keep the input's number type, or is 64-bit fine?
- Do you also want the log weights, a loss or a backward pass?

**Brute force:** Compute `e = np.exp(x)` and return `e / e.sum(axis=axis, keepdims=True)`. It takes $O(N)$ time and $O(N)$ memory for $N$ entries, so speed is not the problem. In 64-bit floats, `np.exp` overflows to infinity for arguments above about 709.78. The division then gives `inf / inf`, which is NaN. For arguments below about -745 it returns 0, so a slice of very negative scores gives `0 / 0`.

**Optimal approach:** Subtract the maximum of each slice before taking the exponential. The result does not change, because the same factor cancels:

$$\frac{e^{x_i - m}}{\sum_j e^{x_j - m}} = \frac{e^{x_i}e^{-m}}{e^{-m}\sum_j e^{x_j}} = \frac{e^{x_i}}{\sum_j e^{x_j}}$$

With $m = \max_j x_j$, every exponent is at most 0, so no term exceeds 1. One term equals 1, so the sum is between 1 and the slice length. The division is therefore safe. A term that underflows to 0 is far smaller than the sum, so the lost weight is negligible.

Use `keepdims=True` for both the maximum and the sum. It keeps a length of 1 on the chosen axis, so broadcasting lines up for any axis.

**Why it is optimal:** Each output depends on the sum over its whole slice, and changing any one score changes that sum. Every entry must therefore be read, and $N$ outputs must be written. That gives a lower bound of $\Omega(N)$ time, which the method meets.

**Complexity:** $O(N)$ time and $O(N)$ extra memory. The code makes a few passes and a few temporary arrays of size $N$.

**Variants:**
- **Log of the weights:** $\log p_i = (x_i - m) - \log\sum_j e^{x_j - m}$. The sum is at least 1, so the logarithm is safe. The code never forms a small weight and then passes it to `log`.
- **Loss from raw scores:** The loss is $-\frac{1}{n}\sum_r \log p_{r,y_r}$. Its gradient for the scores is $(p - \text{onehot}(y))/n$. The code checks the labels first, because a label of -1 would silently pick the last class.
- **Backward pass:** For one slice, $\partial p_i / \partial x_j = p_i(\delta_{ij} - p_j)$. For an upstream gradient $g$ this gives $p_i\,(g_i - \sum_j p_j g_j)$. It costs $O(K)$ for a slice of length $K$, while the full Jacobian costs $O(K^2)$.

**Follow-ups:**
1. **Why the direct formula fails:** The exponential leaves the float range long before the scores do. The fix multiplies the top and bottom by the same $e^{-m}$, so it is exact in real arithmetic.
2. **Why not `np.log(softmax(x))`:** A very small weight is stored as 0, and its logarithm is negative infinity. The true value can be an ordinary number such as -1000.
3. **Axis for (batch, classes):** `axis=-1` normalizes each row, which is one example. `axis=0` would mix different examples, and that is usually a bug. It raises no error, so check that the rows sum to 1.
4. **Temperature:** Return the softmax of $x/T$ with $T > 0$. A large $T$ flattens the weights and a small $T$ concentrates them on the maximum. A tiny $T$ can make $x/T$ overflow, so compute $(x - m)/T$.
5. **Mask:** Set hidden scores to negative infinity before the maximum, and allow that value in the input check. A row that is fully hidden then needs its own rule, because its maximum is negative infinity. Returning all zeros is one common rule.
6. **Lower precision:** The exponential overflows near 88.7 in `float32` and near 11.1 in `float16`. The same shift works. Computing the sum in a higher precision limits rounding.
7. **Derivative:** The Jacobian is $\text{diag}(p) - pp^\top$. Backpropagation needs only its product with a vector, which the backward pass computes without building the matrix.

A finer point can come up for the log weights. When one score dominates, its true log weight is a tiny negative number, and the plain formula can round it to 0. You can keep it by computing `log1p` of the sum of the other terms. The code here does not do that.

**Pitfalls:**
- Taking one maximum over the whole array still avoids overflow. A row far below that maximum then gets all zeros and divides by 0.
- Leaving out `keepdims=True` breaks broadcasting, or silently lines up the wrong axis on a square array.
- Subtracting in an unsigned or small integer type wraps around. Convert to float first.
- An epsilon in the denominator is not needed here, and it makes the weights sum to less than 1.
- Passing softmax output into a loss that expects raw scores applies softmax twice.

**How to say it in the interview:**
1. State the input shape, the axis and what to do with non-finite values.
2. Write the direct formula and say where it overflows.
3. Explain that a common shift cancels, and choose the maximum of each slice.
4. Code it with `keepdims=True`, then say why the sum is at least 1.
5. Test equal large scores, very negative scores and a 2-D input on both axes.
6. Offer the log form for losses, and give the gradient if asked.

**Notes on the source:** The source gives only the title, so there is no source example to check. The record's two examples are correct and appear in the tests.
