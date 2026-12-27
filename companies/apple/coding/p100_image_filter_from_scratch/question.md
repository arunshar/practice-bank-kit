# p100: Apply a filter to an image without library convolution

**Metadata:** kind coding | topic ML coding from scratch | roles MLE | level not stated | round ML coding, onsite round 3 (the stage field says phone screen) | difficulty medium | reported month Dec 2025 | mentions 1

**Source:** This is a reported Apple interview (Dec 2025). The round was 20 minutes of project and ML fundamentals, then 20 minutes of coding in a shared editor. The source gave a full problem page.

## Problem

Write an image filter yourself, in NumPy. Do not call a ready-made convolution or filtering routine such as `scipy.signal.convolve2d` or `cv2.filter2D`.

A filter takes an image and a small array of weights called the kernel. Each output pixel is a weighted sum. Center the kernel on the pixel, multiply each kernel weight by the image value under it, and add the products. Use the kernel as written, without flipping it.

The base signature is `filter2d(image, kernel, *, padding="zero", stride=1)`:

- `image` is an `(H, W)` array of real numbers.
- `kernel` is a `(kH, kW)` array of real numbers, and both sides are odd.
- With the default arguments, the pixels outside the image count as zero, and the output has shape `(H, W)`.
- The output is a float64 array.

First write `filter2d_loops`, a direct version with the same signature. Then make `filter2d` the version you would ship. The two must return the same values, up to floating-point rounding.

The `padding` and `stride` arguments are:

| `padding` | Values outside the image, shown for the row `[1 2 3 4]` with two extra cells on each side |
|---|---|
| `"zero"` | `0 0 [1 2 3 4] 0 0` |
| `"reflect"` | `3 2 [1 2 3 4] 3 2` |
| `"replicate"` | `1 1 [1 2 3 4] 4 4` |
| `"valid"` | No outside values. The output keeps only positions where the whole kernel fits. |

With `stride = s`, the output keeps every `s`-th row and column of the stride 1 result, starting with the first one.

The interviewer also expects you to know a few standard kernels. The module holds them as constants: `BOX_3`, `GAUSSIAN_3`, `GAUSSIAN_1D`, `SOBEL_X`, `SOBEL_Y` and `SHARPEN`.

## Examples

**Kernels from the source** (data, kept as facts):

```text
BOX_3       = a 3 x 3 array of ones, divided by 9
GAUSSIAN_3  = [[1, 2, 1], [2, 4, 2], [1, 2, 1]] / 16
GAUSSIAN_1D = [1, 2, 1] / 4
SOBEL_X     = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
SOBEL_Y     = the transpose of SOBEL_X
SHARPEN     = [[0, -1, 0], [-1, 5, -1], [0, -1, 0]]
```

**Size example from the source:** a 1024 x 1024 image with a 5 x 5 kernel needs about 26 million multiplications.

The source showed no sample inputs with outputs. All examples below are mine, and the tests check them.

**Example 1 (box blur with zero padding):**

```text
image  = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
output = filter2d(image, BOX_3)
       = [[12, 21, 16], [27, 45, 33], [24, 39, 28]] / 9
```

**Example 2 (the kernel is not flipped):**

```text
kernel = [[0, 0, 0], [0, 0, 1], [0, 0, 0]]
filter2d(image, kernel) = [[2, 3, 0], [5, 6, 0], [8, 9, 0]]
```

**Example 3 (borders):**

```text
image  = [[1, 2, 3]],  kernel = [[1, 0, 0]]
zero      -> [[0, 1, 2]]
replicate -> [[1, 1, 2]]
reflect   -> [[2, 1, 2]]
valid     -> [[1]]
```

**Example 4 (stride):** `filter2d(image, [[1]], stride=2)` returns `[[1, 3], [7, 9]]` for the 3 x 3 image above.

## Constraints

The source gave no limits. These limits are mine:

- $H, W, k_H, k_W \ge 1$, and $k_H$ and $k_W$ are odd.
- All values are finite real numbers.
- `stride` is a positive integer.
- With `"valid"` padding, the kernel must fit inside the image.
- The inputs must not be changed.

## Variants

1. **True convolution:** `convolve2d(image, kernel, *, padding="zero", stride=1)` flips the kernel in both directions before it applies it.
2. **Color and 8-bit images:** `apply_filter(image, kernel, *, padding="zero")` accepts shape `(H, W)` or `(H, W, C)`. It filters each channel with the same kernel. A `uint8` image gives a `uint8` result in the range 0 to 255. Any other image gives float64 values.
3. **A named filter:** `sobel_magnitude(image, *, padding="zero")` returns $\sqrt{g_x^2 + g_y^2}$, where $g_x$ and $g_y$ are the results of `SOBEL_X` and `SOBEL_Y` on a grayscale image.
4. **A kernel built from two vectors:** `filter_outer(image, column_weights, row_weights, *, padding="zero")` returns the result for the kernel whose cell `(a, b)` is `column_weights[a] * row_weights[b]`. Both vectors have odd length. It must be cheaper than building that kernel when both vectors are long.

## Follow-ups

1. **Speed in NumPy:** Your direct version takes one Python step for each pixel. How do you remove those steps?
2. **im2col:** How do deep learning libraries turn this operation into one matrix multiplication? Write `patch_matrix(image, kernel_shape, *, padding="zero", stride=1)`. It returns an array with one row for each output pixel, in row-major order. The row holds the `kH * kW` image values under the kernel, also in row-major order.
3. **Faster methods:** How can a kernel built from two vectors, or a Fourier transform, lower the cost? Write `filter2d_large(image, kernel, *, padding="zero")`, which returns the same values as `filter2d`, up to floating-point rounding, and stays fast for a large kernel.

## Assumptions

- **Flip rule:** `filter2d` does not flip the kernel (cross-correlation). `convolve2d` does. The source suggests asking the interviewer which one is wanted.
- **Padding default:** The default is zero padding with an output of the same size, as the source suggests.
- **Reflect rule:** `"reflect"` does not repeat the edge value, which matches `np.pad(mode="reflect")`. It keeps reflecting back and forth when the border is wider than the image. A side of length 1 repeats its only value.
- **Stride:** This is my definition. The source names stride but writes no code for it.
- **Kernel sides:** Even sides raise ValueError, because an even kernel has no center cell.
- **Bad input:** ValueError is raised for empty arrays, wrong dimensions, non-real or non-finite values, an unknown padding name, a stride that is not a positive integer, and a `"valid"` kernel that does not fit.
- **8-bit output:** Values are clipped to 0 to 255 and then rounded, with halves rounded up. The source clips and then truncates, which can turn 99.999999 into 99.
- **Float images:** `apply_filter` does not clip them. The source clips every type to 0 to 255, which would destroy negative values.
- **Edge strength:** `sobel_magnitude` stays in float64 and is not clipped.
- **NumPy:** The solution uses NumPy, because the source writes NumPy code. This departs from the bank's standard library rule, so the environment that runs these tests needs NumPy (`pip install numpy`).
- **Round label:** The page summary says onsite round 3, and its stage field says phone screen. I follow the summary, and the conflict is not resolved.
