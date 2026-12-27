# w064 solution: 2D convolution forward pass in NumPy

**Clarifying questions:**

- What are the layouts of the input and the filters? I assume `(N, C, H, W)` and `(F, C, HH, WW)`.
- Is the filter flipped? I assume it is not, as in deep learning libraries.
- Are stride and padding one integer each? Is the padding zero?
- What should happen when the stride does not divide evenly, or when the filter does not fit?
- Do you want clear loops first, or a vectorized version at once? Is the backward pass in scope?

**Brute force:** Loop over images, filters, output rows and output columns. At each position, multiply the patch of shape `(C, HH, WW)` by the filter, sum it and add the bias. The cost is $O(N F H_o W_o C H_f W_f)$ multiplications, where $H_o, W_o$ are the output sizes and $H_f, W_f$ are the filter sizes. It runs $N F H_o W_o$ Python steps. `conv2d_forward` keeps only the two position loops and lets NumPy handle images and filters.

**Optimal approach:** The key insight is that all filters and images use the same patch positions. Pad `x` once. Then `sliding_window_view` gives a view of all patches with shape `(N, C, H', W', HH, WW)`. Slicing it with `[::stride, ::stride]` keeps the wanted positions. One `einsum` with `"nchwij,fcij->nfhw"` multiplies and sums over channel, filter row and filter column. No Python loop over positions is left. It can add the products in a different order, so results on non-integer data may differ from the loops in the last digits.

The output size is

$$H_o = 1 + \left\lfloor \frac{H + 2p - H_f}{s} \right\rfloor, \qquad W_o = 1 + \left\lfloor \frac{W + 2p - W_f}{s} \right\rfloor.$$

Position $k$ starts at $ks$ in the padded image and needs $ks + H_f \le H + 2p$. Counting the values of $k \ge 0$ that satisfy this gives the formula.

**Why it is optimal:** The vectorized version does the same multiplications as the loops. It removes the Python overhead, so it improves the constant factor only. The direct sum is the usual choice for small filters. It is not the best possible method for every size. An FFT method can do less work when the filter is large, so I do not claim a lower bound.

**Complexity:**

- **Time:** $O(N F H_o W_o C H_f W_f)$ for both versions, plus the padding copy of the input.
- **Memory:** Both make `float64` copies of the arguments, and both need the padded input and the output. The patch view adds no data. `einsum` with `optimize=True` may copy the patches to use a matrix multiply, and that copy has up to $N H_o W_o C H_f W_f$ values.

**Variants:**

1. **Speed:** `conv2d_forward_fast` uses the patch view and one `einsum`.
2. **Cost:** The layer has $F C H_f W_f + F$ parameters. One pass uses $N H_o W_o F C H_f W_f$ multiplications. A 7 by 7 layer with 3 input channels and 64 filters has 9472 parameters.
3. **Backward pass:** Let $g$ be the output gradient. For each position, add $\sum_n g_{nfhw} \cdot \text{patch}_n$ to the gradient of filter $f$. Add $\sum_f g_{nfhw} \cdot w_f$ to the matching patch of the padded input gradient. Then crop the border. The bias gradient is the sum of $g$ over images and positions.

**Follow-ups:**

1. **Mathematical convolution:** It flips the filter on both spatial axes first. The layer computes cross-correlation. The filter is learned, so a network can learn either orientation.
2. **Uneven stride:** The floor drops the last partial step. Some rows or columns at the bottom or right of the padded image then never affect the output, and their gradient from this layer is zero.
3. **One matrix multiply (im2col):** Write each patch as a column of length $C H_f W_f$. This gives a matrix of size $C H_f W_f \times H_o W_o$ per image. Multiply it from the left by the weights reshaped to $F \times C H_f W_f$. With a small stride, the column matrix repeats each inner input value about $H_f W_f / s^2$ times, which costs memory.
4. **Same padding:** With stride 1 and an odd filter size $k$, use $p = (k - 1) / 2$. An even size needs unequal padding on the two sides, which this signature cannot express.
5. **Dilation and groups:** Dilation $d$ makes the filter cover $d(k - 1) + 1$ cells, so that value replaces $k$ in the size formula. With $G$ groups, each filter sees $C / G$ channels, so weights and multiplications drop by a factor of $G$. $G$ must divide both $C$ and $F$. A depthwise layer has $G = C$, and a 1 by 1 layer often follows it to mix channels.
6. **Check the backward pass:** Pick a random output gradient $g$ and use the loss $\sum g \cdot \text{out}$. Change one entry of `x`, `w` or `b` and compare the change in loss with the analytic gradient. The loss is linear in each one alone, so integer data gives exact equality in the tests here. A network with nonlinear layers needs central differences and a tolerance.
7. **Other algorithms:** An FFT method replaces the dependence on filter area with a logarithm of the transform size, so it helps for large filters. Winograd methods save multiplications for small filters such as 3 by 3. Libraries also reorder the loops to fit the cache and use SIMD or GPU kernels.

**Pitfalls:**

- Padding the batch or channel axes by mistake.
- Forgetting the `+ 1` in the size formula, or rounding up.
- Using the output index as the input index and forgetting to multiply by the stride.
- Keeping the channel axis in the result, when the sum must run over channels too.
- Adding a bias of shape `(F,)` to a 4D output without reshaping it, which lines the bias up with the last axis and not the filter axis.
- Writing into the view from `sliding_window_view`, which is read-only by default.
- Using `=` in the backward pass where overlapping patches need `+=`.
- Keeping a small integer type, which overflows in the products.
- Passing a small NumPy integer as `stride` or `pad`, which can overflow in the index arithmetic. Convert both with `int` first.

**How to say it in the interview:**

1. "I will fix the layouts, say that the filter is not flipped, and confirm zero padding and one stride."
2. "I will write the output size formula and check it on a 7 by 7 input with a 3 by 3 filter, stride 2 and padding 1, which gives 4."
3. "I will pad only the two spatial axes, then loop over output positions and let NumPy handle images and filters."
4. "I will test by hand on a 3 by 3 input with an asymmetric filter, so that a flip would show."
5. "The work is the batch size times filters, output positions and filter volume."
6. "To remove the loops, I will take a view of all patches and contract it with the filters in one call, and I will mention the memory cost of copying patches."
