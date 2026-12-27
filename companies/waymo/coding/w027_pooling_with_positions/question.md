# w027: Max pooling that returns positions

**Metadata:** kind: coding | topic: ML coding from scratch | roles: SWE, MLE | level: not stated | round: phone screen | reported month: Jul 2026 | mentions: 1 | difficulty: medium

**Source:** This is a reported Waymo interview (Jul 2026). The source gives only a short list of requirements and practice notes. It has no examples, no limits and no function signature, so this page fills in the exact contract.

## Problem

Max pooling shrinks a grid of numbers. A window of fixed size moves over the grid in fixed steps, and each stop of the window produces one output cell. That cell holds the largest number inside the window.

**Base task:** Given a matrix, return the matrix of window maxima. The interviewer leaves five points open and expects you to settle them before you write code:

- the window shape
- the stride, which is the step between neighboring windows
- the padding around the input
- the memory layout when the input is a tensor with channels
- the rule for a window that holds its maximum more than once

**Second task:** Also return where each maximum came from, as a (row, column) pair in the original input.

**Functions to write:**

- `pool_output_shape(input_shape, kernel, stride=None, padding=0, keep_partial=False) -> (rows, columns)`
- `max_pool(matrix, kernel, stride=None, padding=0, keep_partial=False) -> values`
- `max_pool_with_positions(matrix, kernel, stride=None, padding=0, keep_partial=False) -> (values, positions)`

`kernel`, `stride` and `padding` are each one integer for both axes, or a (row, column) pair. A stride of `None` means that the stride equals the kernel. The Assumptions section gives the exact rules.

## Examples

The source shows no examples. All six examples below were written for this bank. Indices are 0-based.

Examples 1 and 2 use this matrix `A`:

```
1 3 2 4
5 6 1 2
7 2 9 9
0 8 9 3
```

**Example 1, separate windows:** `A` with kernel 2 and the default stride.

- values: `[[6, 4], [8, 9]]`
- positions: `[[(1, 1), (0, 3)], [(3, 1), (2, 2)]]`

The last window holds 9 three times, and the position is the first one in reading order.

**Example 2, overlapping windows:** `A` with kernel 2 and stride 1.

- values: `[[6, 6, 4], [7, 9, 9], [8, 9, 9]]`
- positions: `[[(1, 1), (1, 1), (0, 3)], [(2, 0), (2, 2), (2, 2)], [(3, 1), (2, 2), (2, 2)]]`

**Example 3, partial windows and negative values:** `[[-5, -2, -7], [-3, -4, -1], [-9, -8, -6]]` with kernel 2.

| `keep_partial` | values | positions |
|---|---|---|
| `False` | `[[-2]]` | `[[(0, 1)]]` |
| `True` | `[[-2, -1], [-8, -6]]` | `[[(0, 1), (1, 2)], [(2, 1), (2, 2)]]` |

**Example 4, padding:** `[[-1, -2], [-3, -4]]` with kernel 2, stride 2 and padding 1.

- values: `[[-1, -2], [-3, -4]]`
- positions: `[[(0, 0), (0, 1)], [(1, 0), (1, 1)]]`

Each window covers one real cell and three padded cells. The real cell wins, although it is negative.

**Example 5, two channels:** The channels are `[[1, 2], [3, 4]]` and `[[8, 7], [6, 5]]`, with kernel 2.

| Layout | input | values | positions |
|---|---|---|---|
| `"CHW"` | `[[[1, 2], [3, 4]], [[8, 7], [6, 5]]]` | `[[[4]], [[8]]]` | `[[[(1, 1)]], [[(0, 0)]]]` |
| `"HWC"` | `[[[1, 8], [2, 7]], [[3, 6], [4, 5]]]` | `[[[4, 8]]]` | `[[[(1, 1), (0, 0)]]]` |

**Example 6, gradient:** `[[1, 5, 2]]` with kernel `(1, 2)` and stride 1 gives values `[[5, 5]]` and positions `[[(0, 1), (0, 1)]]`. If the output gradient is `[[10, 20]]`, then the input gradient is `[[0, 30, 0]]`.

## Constraints

The source gives no limits. This bank uses the following working limits.

- The matrix has at least one row and one column, and all rows have the same length.
- Values are integers or floats. They can be negative, and they can be negative infinity.
- The kernel and the stride are at least 1 on each axis.
- The padding is at least 0 and at most half of the kernel on each axis.
- Variant 4 must handle a 200 by 200 matrix with a 100 by 100 kernel and stride 1 in less than two seconds.

## Variants

The first three variants come from the source notes. The other two were written for this bank.

1. **Overlapping windows:** The stride can be smaller than the kernel, equal to it, or larger. The same functions must handle all three cases.
2. **Partial windows:** Let the caller choose whether a window that runs past the boundary is dropped or kept.
3. **Channels:** Pool each channel on its own, for channel-first and channel-last tensors. Write `max_pool_tensor(tensor, kernel, stride=None, padding=0, keep_partial=False, layout="CHW") -> (values, positions)`. Also write `channel_first_to_last(tensor)` and `channel_last_to_first(tensor)`.
4. **Large kernel:** The kernel is large and the stride is small. Return the same result much faster. Write `max_pool_large_kernel` with the arguments of `max_pool_with_positions`.
5. **Gradient:** Use the positions for the backward step of training. Write `pool_gradient(output_gradient, positions, input_shape) -> input_gradient`.

## Follow-ups

The first follow-up comes from the source. The others are likely ones, written for this bank.

1. Return the coordinate of each maximum together with its value.
2. How do you make sure that a value and its position never disagree?
3. What changes if padding is filled with zeros?
4. How would you store positions as single integers, and what must the reader of those integers know?
5. How do you treat a batch of images, or a third spatial axis?
6. How would you make this fast in C++ or on a GPU?
7. What does the gradient do when two cells tie?
8. What do you do with NaN?

## Assumptions

1. **Input:** The base input is one matrix, given as a list of rows. An empty or ragged matrix raises `ValueError`.
2. **Window shape:** The window is a rectangle of `kernel` rows by columns, with no gaps between its cells.
3. **Settings:** A setting that is not an integer or a tuple of two integers raises `ValueError`, and so does a value below its limit. `True` and `False` do not count as integers.
4. **Padding:** The first window starts at index `-padding`. Padded cells never win and never appear as a position. Padding above half of the kernel raises `ValueError`, so every window holds at least one real cell.
5. **Boundary, partial windows dropped:** A window that ends exactly at the end of the padded input is a full window and stays. If not even one window fits, the function raises `ValueError`.
6. **Boundary, partial windows kept:** Each axis gets at most one extra window. It is added only if some padded or real cell is still uncovered after the last full window, and only if it starts before the end of the real input. A window that would start exactly at the end is not added. A kernel that is larger than the padded input gives one window.
7. **Stride larger than the kernel:** The cells between windows are skipped and affect nothing.
8. **Ties:** The smallest row wins, and then the smallest column. This is the first maximum in reading order.
9. **Positions:** A position is a (row, column) pair in the unpadded input. For a tensor it refers to the cell inside its own channel, and it does not contain the channel number.
10. **Layouts:** The outputs use the layout of the input. An unknown layout name raises `ValueError`.
11. **NaN:** A NaN in the matrix raises `ValueError`, because NaN cannot be ordered.
12. **Gradient:** If several windows share a winning cell, their gradients add up. A position outside the input raises `ValueError`, and this includes negative indices.
13. **Side effects:** No function changes its input.
