# w064: 2D convolution forward pass in NumPy

**Metadata:** kind: coding | topic: ML coding from scratch | roles: not stated (likely MLE) | level: not stated | round: not stated | reported month: not stated | mentions: 1 | difficulty: not stated

**Source:** This is a question title reported for Waymo. Only the title was available. No month or interview report is attached. The task text, the signatures, the limits, the examples, the variants and the follow-ups were all written for this bank in the standard form of the problem.

## Problem

Write the forward pass of a 2D convolution layer in NumPy, without a deep learning library.

The input `x` has shape `(N, C, H, W)`: a batch of `N` images, each with `C` channels of height `H` and width `W`. The filters `w` have shape `(F, C, HH, WW)`, and the bias `b` has shape `(F,)`, one number per filter.

Each filter moves over each image in steps of `stride` cells, down and across. The image has a border of `pad` zeros on all four sides. At each stop, the output is the sum of the products of the filter and the cells under it, over all channels, plus the bias of that filter. As in deep learning libraries, the filter is not flipped.

The result has shape `(N, F, H_out, W_out)`, where

```
H_out = 1 + (H + 2 * pad - HH) // stride
W_out = 1 + (W + 2 * pad - WW) // stride
```

**Functions to write:**

- `conv_output_shape(height, width, filter_height, filter_width, stride=1, pad=0) -> (H_out, W_out)`
- `conv2d_forward(x, w, b, stride=1, pad=0) -> out`

## Examples

The source shows no examples. All four were written for this bank.

**Example 1, all ones:** A 3 by 3 input of ones, one 2 by 2 filter of ones, bias 0, stride 1, no padding.

- output: `[[4, 4], [4, 4]]`

**Example 2, direction of the filter:**

- input (one channel): `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]`
- filter: `[[1, 2], [3, 4]]`, bias 0
- output: `[[37, 47], [67, 77]]`

**Example 3, padding, stride and bias:**

- input (one channel): `[[1, 2], [3, 4]]`
- filter: a 3 by 3 grid of ones, bias 0.5, stride 2, padding 1
- output: `[[10.5]]`

**Example 4, two channels and two filters:**

- input, one image with two channels: `[[[1, 2], [3, 4]], [[10, 20], [30, 40]]]`
- filter 0 (size 1 by 1): channel weights `1` and `0`, bias 0
- filter 1 (size 1 by 1): channel weights `-1` and `1`, bias 100
- output, two channels: `[[[1, 2], [3, 4]], [[109, 118], [127, 136]]]`

## Constraints

The source gives no limits. This bank uses the following working limits.

- `C`, `H`, `W`, `F`, `HH` and `WW` are at least 1. `N` can be 0.
- `stride` is an integer of at least 1, and `pad` is an integer of at least 0.
- The filter fits inside the padded image on both axes.
- The values are real numbers. The output type is `float64`.

## Variants

All three variants were written for this bank.

1. **Speed:** Write `conv2d_forward_fast` with the same arguments and results. It must not run Python code once per output position. A 900 by 900 image with a 3 by 3 filter must finish in less than 0.8 seconds.
2. **Cost:** Write `conv2d_cost(input_shape, filter_shape, stride=1, pad=0) -> (parameters, multiplications)`. Count the weights and biases of the layer. Count the multiplications of one forward pass over the whole batch.
3. **Backward pass:** Write `conv2d_backward(output_grad, x, w, stride=1, pad=0) -> (grad_x, grad_w, grad_b)`. `output_grad` is the gradient of a scalar loss with respect to the output.

## Follow-ups

All follow-ups were written for this bank.

1. How does this operation differ from convolution in mathematics?
2. What happens to the last rows and columns when the stride does not divide evenly?
3. How would you turn the whole layer into one matrix multiplication, and what does that cost in memory?
4. Which padding keeps the height and width unchanged?
5. How do dilation, groups and depthwise filters change the shapes and the cost?
6. How do you check the backward pass?
7. When is a different algorithm faster than the direct sum?

## Assumptions

1. **Layout:** The layout is `(N, C, H, W)` for images and `(F, C, HH, WW)` for filters.
2. **No flip:** The filter is applied as stored.
3. **Settings:** `stride` and `pad` are single integers that apply to both axes. NumPy integer types such as `np.int8` count as integers. `True`, `False` and floats raise `ValueError`.
4. **Padding:** The border is zero on all four sides. `pad` may be as large as or larger than the filter, and then some outputs equal the bias.
5. **Edges:** A stop that ends exactly on the last padded cell is kept. A stop that would cross it is dropped, so some cells can stay unused.
6. **No fit:** If the filter is larger than the padded image on either axis, the function raises `ValueError`.
7. **Bad shapes:** Arrays with the wrong number of axes, unequal channel counts, a bias that is not `(F,)`, a size of 0 other than `N`, or arrays of complex numbers, strings or objects raise `ValueError`.
8. **NaN and infinity:** They are not rejected. They follow normal floating point rules.
9. **Side effects:** No function changes its inputs.
10. **Cost count:** Parameters are `F * C * HH * WW + F`. Multiplications include those with padding zeros, and additions are not counted.
