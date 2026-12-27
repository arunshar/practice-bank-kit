# p100: Solution

**Clarifying questions:**

1. Should I flip the kernel (true convolution), or use it as written (cross-correlation, as most ML libraries do)?
2. Is the image grayscale `(H, W)` or does it have channels `(H, W, C)`?
3. What happens at the border: zero, reflect, replicate, or a smaller output?
4. Is the stride always 1, and are the kernel sides always odd?
5. Is the input `uint8`, and should the output be clipped back to that type?

**Brute force:** Pad the image once. For each output pixel, cut out the `kH x kW` region, multiply it by the kernel and sum (`filter2d_loops`). Time is $O(H W k_H k_W)$ and extra memory is $O(HW)$. The arithmetic inside one region is fast, but Python runs the outer loop $HW$ times.

**Optimal approach:** Swap the loops. A kernel has few cells and an image has many pixels, so loop over the kernel cells. Kernel cell $(a, b)$ contributes `kernel[a, b] * padded[a : a + H, b : b + W]` to the whole output at once. Each slice is a view, so nothing is copied before the multiplication. The output is

$$\text{out}[i, j] = \sum_{a=0}^{k_H - 1} \sum_{b=0}^{k_W - 1} K[a, b] \; P[i + a, \; j + b]$$

where $P$ is the padded image. With stride $s$, the slice takes every $s$-th row and column, so skipped pixels cost nothing.

**Why it is optimal:** It is a good choice for small dense kernels, and it is not asymptotically optimal. It does the same multiplications as the direct method, but it runs them in $k_H k_W$ array operations and needs only $O(HW)$ extra memory. I have not proved a lower bound for the problem. The Fourier method below does fewer operations when the kernel is large, so the direct method is beatable there.

The source's vectorized version is shorter:

```python
patches = sliding_window_view(padded, (kh, kw))      # (H, W, kH, kW), a view
out = (patches * kernel).sum(axis=(-2, -1))          # builds H*W*kH*kW products
```

The view itself copies nothing, but the product is a new array of size $H W k_H k_W$. For a 1024 x 1024 float64 image and a 5 x 5 kernel, that is about 210 MB.

**Complexity:**

| Method | Time | Extra memory |
|---|---|---|
| Loop over pixels | $O(HWk_Hk_W)$ | $O(HW)$ |
| Loop over kernel cells (`filter2d`) | $O(HWk_Hk_W)$ | $O(HW)$ |
| Window view and multiply, or `patch_matrix` | $O(HWk_Hk_W)$ | $O(HWk_Hk_W)$ |
| Two 1-D passes (`filter_outer`) | $O(HW(k_H + k_W))$ | $O(HW)$ |
| FFT (`filter2d_large`) | $O(N \log N)$ | $O(N)$ |

Here $N$ is the number of cells in the transform, which is a bit larger than the image plus the kernel. The padded image also takes $O((H + k_H)(W + k_W))$ memory, which matters only when the kernel is large compared with the image.

**Variants:**

- **True convolution:** Flip the kernel on both axes with `kernel[::-1, ::-1]` and reuse `filter2d`. The two results agree when the kernel is unchanged by a 180 degree turn, as the box and Gaussian kernels are.
- **Channels:** Run the same kernel on each channel and stack the results on the last axis.
- **8-bit images:** Cast to float, filter, clip to 0 to 255, round and cast back. Arithmetic on `uint8` wraps around modulo 256.
- **Sobel:** Compute $g_x$ and $g_y$ with `filter2d` and return `np.hypot(gx, gy)`. Do not clip $g_x$ or $g_y$, because a negative value marks an edge in the other direction.
- **Two vectors:** A kernel $K = c \, r^T$ can be applied as a `1 x kW` pass with $r$ and then a `kH x 1` pass with $c$. This works with all four padding rules here, because each rule pads rows and columns independently.

**Follow-ups:**

1. **How do you vectorize it?** Loop over kernel cells and add shifted copies of the padded image, as `filter2d` does. The other answer is `sliding_window_view`, which is shorter and uses more memory. Say which one you chose and why.
2. **How does im2col work?** Write each patch as one row of a matrix with shape `(out_H * out_W, kH * kW)`. Multiply that matrix by the flattened kernel and reshape the result. With `C_in` input channels and `C_out` kernels, the rows have length `C_in * kH * kW`, and the weights form a matrix with `C_out` columns. The whole layer is then one large matrix multiplication (GEMM), which tuned libraries and GPUs run very fast. The price is memory, because most image values are copied about $k_H k_W$ times at stride 1.
3. **How does separability help?** A kernel is separable when it is one column vector times one row vector, which means its rank is 1. Each pixel then needs $k_H + k_W$ multiplications instead of $k_H k_W$. The ratio is 25/10 = 2.5 for a 5 x 5 kernel and 225/30 = 7.5 for a 15 x 15 kernel. These are multiplication counts, so measured speedups can differ. To test a given kernel, take its SVD and check that only one singular value is clearly above zero. The box, Gaussian and Sobel kernels are separable. The sharpen kernel is not.
4. **When does FFT help?** A convolution becomes an element-wise product after a Fourier transform. Its cost barely depends on the kernel size, so it wins for large kernels. Pad to at least the full linear convolution size, or the result wraps around. Flip the kernel first when you want cross-correlation. The results carry rounding error, so compare them with a tolerance.
5. **What if the kernel is a large box?** A running sum, or a summed-area table, gives each output in constant time for any box size. I did not implement it here.

**Pitfalls:**

- Forgetting to say whether the kernel is flipped. A symmetric kernel hides this bug, so test with an off-center kernel.
- Keeping zero padding for a blur without saying that it darkens the border. Reflect or replicate padding avoids this.
- Using the kernel height for the width padding. Test with a `1 x 5` kernel.
- Filtering `uint8` data directly, or casting back without clipping.
- Truncating instead of rounding on the way back to `uint8`.
- Letting `"valid"` padding return an empty array when the kernel is larger than the image.
- Passing a negative stride to a slice, which silently reverses the array.
- Using an FFT size that is too small.

**Notes on the source page:**

- It calls `[1, 2, 1] / 4` and the matching 3 x 3 kernel a Gaussian with sigma about 1. The variance of `[1, 2, 1] / 4` is 0.5, so its standard deviation is about 0.71.
- Its final example clips every data type to 0 to 255, which is right only for 8-bit style images.
- It gives $O(HW)$ memory for the two-pass method, but its code calls the window-view version, which builds $HWk$ products in each pass. `filter_outer` here does stay at $O(HW)$.
- It says the window-view version is typically 50 to 100 times faster than the loops. I have not verified that figure, so do not quote it.

**How to say it in the interview:**

1. "Filtering is a weighted sum of each neighborhood. I will use the kernel as written, with zero padding and the same output size, unless you want otherwise."
2. "I will write the direct double loop first, so we have a correct version to compare against. It costs $O(HWk_Hk_W)$."
3. "The slow part is the Python loop over pixels. The kernel is small, so I will loop over its cells and add shifted slices of the image."
4. "I will test an off-center kernel, a `1 x 3` kernel and a `uint8` input."
5. "For channels I run each one separately, and for true convolution I flip the kernel."
6. "To go faster, I would use two 1-D passes for a separable kernel, im2col with a matrix multiply on a GPU, or an FFT for a large kernel."
