"""w064: forward pass of a 2D convolution layer, with its variants.

Layout: x is (N, C, H, W), w is (F, C, HH, WW), b is (F,), the output is (N, F, H_out, W_out).
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def _is_int(value: object) -> bool:
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def conv_output_shape(height: int, width: int, filter_height: int, filter_width: int,
                      stride: int = 1, pad: int = 0) -> tuple[int, int]:
    """Return the output height and width as (H_out, W_out)."""
    sizes = (height, width, filter_height, filter_width)
    if not all(_is_int(v) and v >= 1 for v in sizes):
        raise ValueError("every size must be an integer of at least 1")
    if not (_is_int(stride) and stride >= 1):
        raise ValueError("stride must be an integer of at least 1")
    if not (_is_int(pad) and pad >= 0):
        raise ValueError("pad must be an integer of at least 0")
    out_h = 1 + (int(height) + 2 * int(pad) - int(filter_height)) // int(stride)
    out_w = 1 + (int(width) + 2 * int(pad) - int(filter_width)) // int(stride)
    if out_h < 1 or out_w < 1:
        raise ValueError("the filter does not fit inside the padded input")
    return out_h, out_w


def _as_float(array: object, name: str) -> np.ndarray:
    array = np.asarray(array)
    # Reject complex numbers, and also strings and objects, which astype would turn into numbers.
    if array.dtype.kind not in "biuf":
        raise ValueError(f"{name} must hold real numbers")
    # Widen early, so that small integer types cannot overflow in the products.
    return array.astype(np.float64)


def _prepare(x: object, w: object, stride: int, pad: int):
    """Check the arguments, pad x, and work out the output height and width."""
    x, w = _as_float(x, "x"), _as_float(w, "w")
    if x.ndim != 4 or w.ndim != 4:
        raise ValueError("x must be (N, C, H, W) and w must be (F, C, HH, WW)")
    if x.shape[1] != w.shape[1]:
        raise ValueError("x and w must have the same number of channels")
    if min(x.shape[1:]) < 1 or min(w.shape) < 1:
        raise ValueError("only the batch size may be 0")
    out_h, out_w = conv_output_shape(x.shape[2], x.shape[3], w.shape[2], w.shape[3], stride, pad)
    # A small NumPy integer such as np.int8 would overflow in the index arithmetic.
    stride, pad = int(stride), int(pad)
    padded = np.pad(x, ((0, 0), (0, 0), (pad, pad), (pad, pad)))  # batch and channels stay as they are
    return x, w, padded, out_h, out_w, stride, pad


def _as_bias(b: object, filters: int) -> np.ndarray:
    b = _as_float(b, "b")
    if b.shape != (filters,):
        raise ValueError("b must have shape (F,)")
    return b


def conv2d_forward(x: np.ndarray, w: np.ndarray, b: np.ndarray, stride: int = 1, pad: int = 0) -> np.ndarray:
    """Return the layer output with shape (N, F, H_out, W_out)."""
    x, w, padded, out_h, out_w, stride, pad = _prepare(x, w, stride, pad)
    b = _as_bias(b, w.shape[0])
    filter_h, filter_w = w.shape[2:]
    out = np.zeros((x.shape[0], w.shape[0], out_h, out_w))
    # One Python step per output position. NumPy handles all images and all filters inside the step.
    for row in range(out_h):
        for col in range(out_w):
            top, left = row * stride, col * stride
            patch = padded[:, :, top:top + filter_h, left:left + filter_w]  # (N, C, HH, WW)
            out[:, :, row, col] = np.einsum("ncij,fcij->nf", patch, w) + b
    return out


def conv2d_forward_fast(x: np.ndarray, w: np.ndarray, b: np.ndarray, stride: int = 1,
                        pad: int = 0) -> np.ndarray:
    """Variant 1: Return the same output as conv2d_forward, up to floating point rounding."""
    x, w, padded, _, _, stride, pad = _prepare(x, w, stride, pad)
    b = _as_bias(b, w.shape[0])
    # A read-only view of every patch: (N, C, H_out, W_out, HH, WW). The view itself copies no data.
    patches = sliding_window_view(padded, w.shape[2:], axis=(2, 3))[:, :, ::stride, ::stride]
    out = np.einsum("nchwij,fcij->nfhw", patches, w, optimize=True)
    return out + b[None, :, None, None]


def conv2d_cost(input_shape: tuple[int, int, int, int], filter_shape: tuple[int, int, int, int],
                stride: int = 1, pad: int = 0) -> tuple[int, int]:
    """Variant 2: Return (parameters, multiplications) as two integers."""
    if len(input_shape) != 4 or len(filter_shape) != 4:
        raise ValueError("both shapes must have four entries")
    if not (all(_is_int(v) for v in input_shape) and input_shape[0] >= 0):
        raise ValueError("input sizes must be integers, and N must be at least 0")
    n, channels, height, width = (int(v) for v in input_shape)
    if not all(_is_int(v) and v >= 1 for v in (channels, *filter_shape)):
        raise ValueError("every size other than N must be an integer of at least 1")
    filters, filter_channels, filter_h, filter_w = (int(v) for v in filter_shape)
    if channels != filter_channels:
        raise ValueError("the channel counts differ")
    out_h, out_w = conv_output_shape(height, width, filter_h, filter_w, stride, pad)
    weights = filters * channels * filter_h * filter_w
    return weights + filters, n * out_h * out_w * weights


def conv2d_backward(output_grad: np.ndarray, x: np.ndarray, w: np.ndarray, stride: int = 1,
                    pad: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Variant 3: Return (grad_x, grad_w, grad_b), shaped like x, w and the bias."""
    x, w, padded, out_h, out_w, stride, pad = _prepare(x, w, stride, pad)
    grad_out = _as_float(output_grad, "output_grad")
    if grad_out.shape != (x.shape[0], w.shape[0], out_h, out_w):
        raise ValueError("output_grad must have the shape of the layer output")
    filter_h, filter_w = w.shape[2:]
    grad_padded = np.zeros_like(padded)
    grad_w = np.zeros_like(w)
    for row in range(out_h):
        for col in range(out_w):
            top, left = row * stride, col * stride
            here = (slice(None), slice(None), slice(top, top + filter_h), slice(left, left + filter_w))
            scale = grad_out[:, :, row, col]  # (N, F)
            grad_w += np.einsum("nf,ncij->fcij", scale, padded[here])
            # += matters: patches overlap when stride is smaller than the filter.
            grad_padded[here] += np.einsum("nf,fcij->ncij", scale, w)
    # Drop the border, because the padding zeros are constants and take no gradient.
    grad_x = grad_padded[:, :, pad:pad + x.shape[2], pad:pad + x.shape[3]]
    return grad_x, grad_w, grad_out.sum(axis=(0, 2, 3))
