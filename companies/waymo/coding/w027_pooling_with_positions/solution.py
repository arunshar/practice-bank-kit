"""Max pooling with positions: reference solutions.

Rows and columns are 0-based. Every position is a (row, column) pair in the
original input, before any padding.

These rules hold for every pooling function in this module:
- kernel, stride and padding are each one integer for both axes, or a
  (row, column) pair. A stride of None means "the same as the kernel".
- Padded cells never win and never appear as a position.
- With keep_partial=False, a window that runs past the padded input is dropped.
  With keep_partial=True, one more window per axis is kept when padded cells
  are still uncovered and that window starts before the end of the real input.
- Equal maxima go to the smallest row, and then to the smallest column.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

Number = int | float
Position = tuple[int, int]
Values = list[list[Number]]
Positions = list[list[Position]]
Size = int | tuple[int, int]

CHANNEL_FIRST = "CHW"  # Indexed as tensor[channel][row][column].
CHANNEL_LAST = "HWC"  # Indexed as tensor[row][column][channel].


# ---------------------------------------------------------------- contract


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _pair(value: Size, name: str, minimum: int) -> tuple[int, int]:
    """Expand one integer to both axes and check the lower limit."""
    pair = (value, value) if _is_int(value) else value
    if (
        not isinstance(pair, tuple)
        or len(pair) != 2
        or not all(_is_int(item) and item >= minimum for item in pair)
    ):
        raise ValueError(f"{name} must be one or two integers >= {minimum}, got {value!r}")
    return pair


def _axis_bounds(
    size: int, kernel: int, stride: int, padding: int, keep_partial: bool
) -> list[tuple[int, int]]:
    """Return the half-open range of real indices for each window on one axis."""
    if 2 * padding > kernel:
        raise ValueError("padding must be at most half of the kernel")
    slack = size + 2 * padding - kernel  # Room to move after the first window.
    if slack < 0 and not keep_partial:
        raise ValueError("the kernel is larger than the padded input")
    if keep_partial:
        count = (max(slack, 0) + stride - 1) // stride + 1
        # The extra window must start before the end of the real input.
        if (count - 1) * stride - padding >= size:
            count -= 1
    else:
        count = slack // stride + 1
    bounds = []
    for index in range(count):
        start = index * stride - padding
        # Clipping to the real input is the whole treatment of padding.
        bounds.append((max(start, 0), min(start + kernel, size)))
    return bounds


def _all_bounds(
    shape: tuple[int, int],
    kernel: Size,
    stride: Size | None,
    padding: Size,
    keep_partial: bool,
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Check the settings and return the window ranges for rows and columns."""
    height, width = _pair(shape, "input shape", 1)
    kernel_h, kernel_w = _pair(kernel, "kernel", 1)
    stride_h, stride_w = (
        (kernel_h, kernel_w) if stride is None else _pair(stride, "stride", 1)
    )
    pad_h, pad_w = _pair(padding, "padding", 0)
    return (
        _axis_bounds(height, kernel_h, stride_h, pad_h, keep_partial),
        _axis_bounds(width, kernel_w, stride_w, pad_w, keep_partial),
    )


def _matrix_shape(matrix: Sequence[Sequence[Number]]) -> tuple[int, int]:
    """Return (height, width), or raise ValueError for an unusable matrix."""
    if len(matrix) == 0 or len(matrix[0]) == 0:
        raise ValueError("the matrix must have at least one row and one column")
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        if any(value != value for value in row):  # Only NaN differs from itself.
            raise ValueError("NaN has no place in an ordering")
    return len(matrix), width


def pool_output_shape(
    input_shape: tuple[int, int],
    kernel: Size,
    stride: Size | None = None,
    padding: Size = 0,
    keep_partial: bool = False,
) -> tuple[int, int]:
    """Return (rows, columns) of the pooled output for a (height, width) input.

    Raise ValueError if a size or setting is invalid, if padding is more than
    half of the kernel on an axis, or if keep_partial is False and the kernel
    does not fit in the padded input.
    """
    rows, columns = _all_bounds(input_shape, kernel, stride, padding, keep_partial)
    return len(rows), len(columns)


# ---------------------------------------------------------------- pooling


def max_pool(
    matrix: Sequence[Sequence[Number]],
    kernel: Size,
    stride: Size | None = None,
    padding: Size = 0,
    keep_partial: bool = False,
) -> Values:
    """Return the matrix of window maxima.

    Raise ValueError for an empty or ragged matrix, for NaN, and for the
    settings that pool_output_shape rejects. Do not change the input.
    """
    return max_pool_with_positions(matrix, kernel, stride, padding, keep_partial)[0]


def max_pool_with_positions(
    matrix: Sequence[Sequence[Number]],
    kernel: Size,
    stride: Size | None = None,
    padding: Size = 0,
    keep_partial: bool = False,
) -> tuple[Values, Positions]:
    """Return (values, positions), two matrices of the same shape.

    positions[i][j] is the (row, column) in the input that holds values[i][j].
    Raise ValueError in the same cases as max_pool. Do not change the input.
    """
    row_bounds, column_bounds = _all_bounds(
        _matrix_shape(matrix), kernel, stride, padding, keep_partial
    )
    values: Values = []
    positions: Positions = []
    for top, bottom in row_bounds:
        value_row: list[Number] = []
        position_row: list[Position] = []
        for left, right in column_bounds:
            # Start from a real cell, so no sentinel value is needed.
            best = matrix[top][left]
            where = (top, left)
            for r in range(top, bottom):
                for c in range(left, right):
                    # The strict comparison keeps the first of equal maxima.
                    if matrix[r][c] > best:
                        best = matrix[r][c]
                        where = (r, c)
            value_row.append(best)
            position_row.append(where)
        values.append(value_row)
        positions.append(position_row)
    return values, positions


def _first_argmax_per_window(
    line: Sequence[Number], bounds: list[tuple[int, int]]
) -> list[int]:
    """Return the first index of the maximum for each window over one line.

    Both ends of the windows must never move left.
    """
    candidates: deque[int] = deque()  # Indices rise and their values never rise.
    added = 0
    result = []
    for low, high in bounds:
        while added < high:
            # A strictly larger newcomer outlives and beats the smaller ones.
            # An equal newcomer stays behind, because the earlier index wins.
            while candidates and line[candidates[-1]] < line[added]:
                candidates.pop()
            candidates.append(added)
            added += 1
        while candidates[0] < low:
            candidates.popleft()
        result.append(candidates[0])
    return result


def max_pool_large_kernel(
    matrix: Sequence[Sequence[Number]],
    kernel: Size,
    stride: Size | None = None,
    padding: Size = 0,
    keep_partial: bool = False,
) -> tuple[Values, Positions]:
    """Return exactly what max_pool_with_positions returns.

    This version must stay fast when the kernel is large and windows overlap.
    """
    row_bounds, column_bounds = _all_bounds(
        _matrix_shape(matrix), kernel, stride, padding, keep_partial
    )
    # Pass 1: for each input row, the winning column of each column window.
    winners = [_first_argmax_per_window(row, column_bounds) for row in matrix]
    values: Values = [[0] * len(column_bounds) for _ in row_bounds]
    positions: Positions = [[(0, 0)] * len(column_bounds) for _ in row_bounds]
    # Pass 2: for each column window, the winning row among those row winners.
    for j in range(len(column_bounds)):
        line = [matrix[r][winners[r][j]] for r in range(len(matrix))]
        for i, r in enumerate(_first_argmax_per_window(line, row_bounds)):
            values[i][j] = line[r]
            positions[i][j] = (r, winners[r][j])
    return values, positions


# ---------------------------------------------------------------- layouts


def _tensor_shape(tensor: Sequence[Sequence[Sequence[object]]]) -> tuple[int, int, int]:
    """Return the three sizes, or raise ValueError if empty or ragged."""
    if len(tensor) == 0 or len(tensor[0]) == 0 or len(tensor[0][0]) == 0:
        raise ValueError("every axis of the tensor needs at least one element")
    first, second, third = len(tensor), len(tensor[0]), len(tensor[0][0])
    for plane in tensor:
        if len(plane) != second or any(len(line) != third for line in plane):
            raise ValueError("the tensor must not be ragged")
    return first, second, third


def channel_first_to_last(tensor: Sequence[Sequence[Sequence]]) -> list[list[list]]:
    """Return a copy of a CHW tensor in HWC layout.

    Raise ValueError if the tensor is empty or ragged.
    """
    channels, height, width = _tensor_shape(tensor)
    return [
        [[tensor[k][r][c] for k in range(channels)] for c in range(width)]
        for r in range(height)
    ]


def channel_last_to_first(tensor: Sequence[Sequence[Sequence]]) -> list[list[list]]:
    """Return a copy of an HWC tensor in CHW layout.

    Raise ValueError if the tensor is empty or ragged.
    """
    height, width, channels = _tensor_shape(tensor)
    return [
        [[tensor[r][c][k] for c in range(width)] for r in range(height)]
        for k in range(channels)
    ]


def max_pool_tensor(
    tensor: Sequence[Sequence[Sequence[Number]]],
    kernel: Size,
    stride: Size | None = None,
    padding: Size = 0,
    keep_partial: bool = False,
    layout: str = CHANNEL_FIRST,
) -> tuple[list[list[list[Number]]], list[list[list[Position]]]]:
    """Pool each channel on its own and return (values, positions).

    Both results use the layout of the input. A position is the (row, column)
    inside its own channel. Raise ValueError if layout is not CHANNEL_FIRST or
    CHANNEL_LAST, if the tensor is empty or ragged, and in the cases of max_pool.
    """
    if layout not in (CHANNEL_FIRST, CHANNEL_LAST):
        raise ValueError(f"unknown layout: {layout!r}")
    if layout == CHANNEL_LAST:
        tensor = channel_last_to_first(tensor)
    else:
        _tensor_shape(tensor)  # Only the check is needed here.
    pooled = [
        max_pool_with_positions(plane, kernel, stride, padding, keep_partial)
        for plane in tensor
    ]
    values = [plane_values for plane_values, _ in pooled]
    positions = [plane_positions for _, plane_positions in pooled]
    if layout == CHANNEL_LAST:
        return channel_first_to_last(values), channel_first_to_last(positions)
    return values, positions


# ---------------------------------------------------------------- gradient


def pool_gradient(
    output_gradient: Sequence[Sequence[Number]],
    positions: Sequence[Sequence[Position]],
    input_shape: tuple[int, int],
) -> Values:
    """Return the gradient of the loss with respect to the pooling input.

    output_gradient[i][j] is the gradient for pooled cell (i, j), and
    positions[i][j] is the input cell that supplied its value. The result has
    shape input_shape. Raise ValueError if input_shape is invalid, if the two
    matrices differ in shape, or if a position lies outside input_shape.
    """
    height, width = _pair(input_shape, "input shape", 1)
    if len(output_gradient) != len(positions):
        raise ValueError("the gradient and the positions must have the same shape")
    result: Values = [[0] * width for _ in range(height)]
    for gradient_row, position_row in zip(output_gradient, positions):
        if len(gradient_row) != len(position_row):
            raise ValueError("the gradient and the positions must have the same shape")
        for gradient, (r, c) in zip(gradient_row, position_row):
            # A negative index would silently write to the far end of a list.
            if not (_is_int(r) and _is_int(c) and 0 <= r < height and 0 <= c < width):
                raise ValueError(f"position {(r, c)!r} is outside the input")
            # Overlapping windows can share a winner, so add and do not assign.
            result[r][c] += gradient
    return result
