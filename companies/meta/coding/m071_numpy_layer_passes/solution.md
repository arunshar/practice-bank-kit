# m071 solution: Forward and backward pass of a layer in NumPy

The source gives only a title and three keywords. The dense layer, the interface and the examples are my choices.

**Clarifying questions:**

- Which layer do you want? I assume a dense layer, and I offer an activation layer next.
- Are the examples rows or columns? I use rows, so the weights have shape $(d, m)$.
- Does the loss average over the batch? I assume that it does, so the layer itself never divides by $n$.
- Should `backward` return the gradients or add them to stored ones? I return new arrays.
- Can the input have a time axis? The code accepts any number of leading axes.

**Brute force:** There are two slow versions.

- Three nested Python loops over rows, inputs and outputs apply the chain rule entry by entry. They take $O(ndm)$ time, which is the same count as the array code, but each step runs in the interpreter. The tests use this version as a reference.
- Finite differences estimate each gradient entry from two forward passes. There are $P = nd + dm + m$ entries, so the cost is $O(P \cdot ndm)$. This is useful as a check and too slow for training.

**Optimal approach:** The forward pass is $Y = XW + b$. The backward pass receives $G = \partial L / \partial Y$ and returns three arrays.

$$\frac{\partial L}{\partial X} = G W^T, \qquad \frac{\partial L}{\partial W} = X^T G, \qquad \frac{\partial L}{\partial b} = \sum_{r} G_{r,:}$$

The key insight is that you never need the full Jacobian of $Y$. Start from one entry, $Y_{rj} = \sum_i X_{ri} W_{ij} + b_j$, and collect every path from a variable to the loss.

1. The entry $W_{ij}$ affects column $j$ of $Y$ in every row, with slope $X_{ri}$. So its gradient is $\sum_r X_{ri} G_{rj}$, which is entry $(i, j)$ of $X^T G$.
2. The entry $X_{ri}$ affects every column of row $r$, with slope $W_{ij}$. So its gradient is $\sum_j G_{rj} W_{ij}$, which is entry $(r, i)$ of $G W^T$.
3. The entry $b_j$ is added to every row of column $j$ with slope 1. So its gradient is $\sum_r G_{rj}$.

The bias rule is a general one. When the forward pass broadcasts an array, the backward pass sums over the broadcast axes.

The shapes give a quick check. The gradient for $W$ must have shape $(d, m)$. The arrays have shapes $(n, d)$ and $(n, m)$, so $X^T G$ fits. A matching shape does not prove the formula, so the finite difference check is still needed.

**Why it is optimal:** Reading the inputs and writing the results takes $\Omega(nd + nm + dm)$ time, because every entry of $X$ and $G$ can change the answer and $dm$ weight gradients must be written. The code does two matrix products, which cost $O(ndm)$ with the usual method. I do not claim that $O(ndm)$ is a lower bound, because faster matrix multiplication methods exist in theory. The practical point is that all gradients together cost about two forward passes. Finite differences need $2P$ forward passes.

**Complexity:** Here $n$ is the number of rows, counted over all leading axes.

| Function | Time | Extra memory |
|---|---|---|
| `DenseLayer.forward` | $O(ndm)$ | $O(nd)$ for the saved input and $O(nm)$ for the output |
| `DenseLayer.backward` | $O(ndm)$ | $O(nd + dm)$ for the results |
| `ReluLayer`, both passes | $O(s)$ for $s$ entries | $O(s)$ |
| `softmax_cross_entropy` with $c$ classes | $O(nc)$ | $O(nc)$ |
| `numerical_gradient` | $2p$ calls for $p$ entries, plus $O(p^2)$ for the copies | $O(p)$ |
| `dense_gradient_error` | $O((nd + dm + m) \cdot ndm)$ from the calls, plus the copies | $O(nd + dm + nm)$ |

`numerical_gradient` copies the point for each entry. This is safe when the function edits its argument. Changing one entry in place and restoring it removes the $O(p^2)$ term.

**Variants:**

1. **Activation layer:** ReLU passes the gradient where the input was positive and blocks it elsewhere. The function has no derivative at 0, so I use the common choice of 0. Only a boolean mask has to be saved.
2. **Classification loss:** With $p = \text{softmax}(z)$, the gradient of the mean loss is $(p - \text{onehot}(y)) / n$. I subtract the row maximum before the exponential. This cancels in the ratio, so it changes no probability, and it keeps `exp` from overflowing. I also validate the labels, because NumPy reads a label of -1 as the last class without any error.
3. **Sequence input:** Every position shares `W` and `b`, so every leading axis acts as a batch axis. I flatten those axes before computing the parameter gradients. The input gradient $G W^T$ already works on the last axis.

**Follow-ups:**

1. **Chaining and training:** Run the layers forward in order and compute the loss gradient. Then run `backward` in reverse order and pass each input gradient to the layer before. Update the parameters only after the whole backward pass, with $W \leftarrow W - \eta \, \partial L / \partial W$. The last test trains a two-layer network on XOR this way and reaches a loss below 0.02. Learning one small batch is a good first test of any new layer.
2. **Finite difference step:** The two-sided formula has a truncation error of about $h^2$, and rounding adds an error of about $\epsilon / h$. For 64-bit floats the best $h$ is near $\epsilon^{1/3}$, which is about $6 \times 10^{-6}$ for values near 1. On $e^x$ at 1, I measured errors of $4.5 \times 10^{-5}$ for $h = 10^{-2}$, $5.9 \times 10^{-11}$ for $10^{-5}$ and $1.0 \times 10^{-5}$ for $10^{-11}$. I accept a relative error below about $10^{-6}$ in 64-bit floats. For 32-bit floats I would run the check in 64-bit instead.
3. **Memory:** The layer must keep $X$ until `backward`, because the weight gradient needs it. A deep network therefore stores the inputs of all its layers. Activation checkpointing keeps only some of them and computes the rest again, which trades time for memory. At inference time nothing has to be saved. This code copies `X` for safety, while a framework usually keeps a reference and detects later changes.
4. **Shared layer:** Each use needs its own saved input, and the weight gradient is the sum over the uses. This class saves only the last input, so I would return the saved input from `forward` as a separate cache object. Then `backward` takes that object as an argument.
5. **Other layers:** A convolution can be written as a dense layer on image patches. The backward pass then adds overlapping patch gradients back into the image. For layer normalization, the mean and the variance also depend on the input, so the backward pass must include those two extra paths. The same finite difference check works for both.

**Pitfalls:**

- Averaging over the batch in the layer and again in the loss makes the gradients too small by a factor of $n$.
- A gradient of shape `(m,)` or `(1, m)` can broadcast without an error and give wrong values. The code compares the exact shapes.
- Returning `G` itself as the bias gradient forgets the sum over the rows.
- Updating `W` before computing $G W^T$ gives a wrong input gradient.
- Integer weights fail or round on an in-place update, so the constructor converts them to floats.
- The finite difference check is unreliable for ReLU when an input is within $h$ of 0, because the two samples fall on different sides.
- Python's `max(0.0, nan)` returns 0.0, so a check that tracks the worst error with `max` would accept a NaN gradient. The code returns infinity in that case.
- Checking with an all-ones $G$ can hide errors that a random $G$ shows. For example, it cannot show that two output columns were swapped in $G$.

**How to say it in the interview:**

1. "I will assume a dense layer with rows as examples, so $Y = XW + b$. Is that the layer you have in mind?"
2. "The backward pass receives the loss gradient for $Y$ and returns gradients for $X$, $W$ and $b$. I will write one entry of $Y$ and follow each path to the loss."
3. "That gives $G W^T$, $X^T G$ and the column sums of $G$. The shapes agree with $X$, $W$ and $b$."
4. "The forward pass saves $X$, because the weight gradient needs it. The loss does the averaging, so the layer does not divide by $n$."
5. "I will check this with two-sided finite differences on the scalar $\sum G \odot Y$, whose gradient for $Y$ is exactly $G$."
6. "Both passes cost $O(ndm)$. Next I can add ReLU and a softmax loss, and then train on one small batch to see the loss fall."
