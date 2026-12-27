"""p100: Apply a filter to an image without library convolution.

An image is (H, W), or (H, W, C) for `apply_filter`. A kernel is (kH, kW) with odd sides.
Unless a name says otherwise, the kernel is used as written (cross-correlation).
No library convolution or filtering routine is called.
"""
from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

# The standard kernels from the source page.
BOX_3 = np.ones((3, 3)) / 9.0
GAUSSIAN_3 = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], dtype=np.float64) / 16.0
GAUSSIAN_1D = np.array([1, 2, 1], dtype=np.float64) / 4.0
SOBEL_X = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
SOBEL_Y = SOBEL_X.T
SHARPEN = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float64)

# Padding name to np.pad mode. "valid" adds no padding, so it has no entry.
_PAD_MODES = {"zero": "constant", "reflect": "reflect", "replicate": "edge"}


# ---------------------------------------------------------------- validation

def _as_real(array, name: str, ndim: int) -> np.ndarray:
    """Return a non-empty, finite float64 array with `ndim` axes."""
    raw = np.asarray(array)
    if raw.dtype.kind not in "iuf":
        raise ValueError(f"{name} must hold real numbers")
    if raw.ndim != ndim or raw.size == 0:
        raise ValueError(f"{name} must be a non-empty array with {ndim} dimensions")
    out = raw.astype(np.float64)  # uint8 arithmetic would wrap around
    if not np.isfinite(out).all():
        raise ValueError(f"{name} must not hold NaN or infinity")
    return out


def _as_kernel(kernel) -> np.ndarray:
    k = _as_real(kernel, "kernel", 2)
    if k.shape[0] % 2 == 0 or k.shape[1] % 2 == 0:
        raise ValueError("both kernel sides must be odd")
    return k


def _check_int(value, name: str) -> int:
    """Return a positive integer. A negative stride would silently reverse a slice."""
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def _pad(image: np.ndarray, kh: int, kw: int, padding: str) -> np.ndarray:
    """Return the image with the border that a (kh, kw) kernel needs."""
    if padding == "valid":
        if kh > image.shape[0] or kw > image.shape[1]:
            raise ValueError("with valid padding the kernel must fit inside the image")
        return image
    if padding not in _PAD_MODES:
        raise ValueError("padding must be 'zero', 'reflect', 'replicate' or 'valid'")
    width = ((kh // 2, kh // 2), (kw // 2, kw // 2))
    return np.pad(image, width, mode=_PAD_MODES[padding])


# ------------------------------------------------------------- base problem

def filter2d_loops(image, kernel, *, padding: str = "zero", stride: int = 1) -> np.ndarray:
    """Return the same values as filter2d."""
    # Baseline: one Python step per output pixel.
    img, k = _as_real(image, "image", 2), _as_kernel(kernel)
    s = _check_int(stride, "stride")
    kh, kw = k.shape
    padded = _pad(img, kh, kw, padding)
    out_h = (padded.shape[0] - kh) // s + 1
    out_w = (padded.shape[1] - kw) // s + 1
    out = np.empty((out_h, out_w))
    for i in range(out_h):
        for j in range(out_w):
            top, left = i * s, j * s
            out[i, j] = (padded[top:top + kh, left:left + kw] * k).sum()
    return out


def filter2d(image, kernel, *, padding: str = "zero", stride: int = 1) -> np.ndarray:
    """Return the filtered (H, W) image as float64, using the kernel as written."""
    img, k = _as_real(image, "image", 2), _as_kernel(kernel)
    s = _check_int(stride, "stride")
    kh, kw = k.shape
    padded = _pad(img, kh, kw, padding)
    span_h = padded.shape[0] - kh + 1  # number of window tops at stride 1
    span_w = padded.shape[1] - kw + 1
    out = np.zeros(((span_h - 1) // s + 1, (span_w - 1) // s + 1))
    # Loop over the few kernel cells, not the many pixels. Kernel cell (a, b) multiplies
    # the copy of the padded image that starts at (a, b). The slices are views.
    for a in range(kh):
        for b in range(kw):
            out += k[a, b] * padded[a:a + span_h:s, b:b + span_w:s]
    return out


# ----------------------------------------------------------------- variants

def convolve2d(image, kernel, *, padding: str = "zero", stride: int = 1) -> np.ndarray:
    """Variant 1: Return the true convolution of the image with the kernel."""
    k = _as_kernel(kernel)
    return filter2d(image, k[::-1, ::-1], padding=padding, stride=stride)


def apply_filter(image, kernel, *, padding: str = "zero") -> np.ndarray:
    """Variant 2: Return the filtered (H, W) or (H, W, C) image, as uint8 when the input is uint8."""
    raw = np.asarray(image)
    if raw.ndim == 2:
        out = filter2d(raw, kernel, padding=padding)
    elif raw.ndim == 3 and raw.shape[2] > 0:
        channels = [filter2d(raw[..., c], kernel, padding=padding) for c in range(raw.shape[2])]
        out = np.stack(channels, axis=-1)
    else:
        raise ValueError("image must have shape (H, W) or (H, W, C)")
    if raw.dtype == np.uint8:
        # Clip first, then round halves up. A plain astype would cut 99.999... down to 99.
        return np.floor(np.clip(out, 0, 255) + 0.5).astype(np.uint8)
    return out


def sobel_magnitude(image, *, padding: str = "zero") -> np.ndarray:
    """Variant 3: Return the (H, W) edge strength built from SOBEL_X and SOBEL_Y."""
    gx = filter2d(image, SOBEL_X, padding=padding)
    gy = filter2d(image, SOBEL_Y, padding=padding)
    return np.hypot(gx, gy)


def filter_outer(image, column_weights, row_weights, *, padding: str = "zero") -> np.ndarray:
    """Variant 4: Return the result for the kernel whose cell (a, b) is column_weights[a] * row_weights[b]."""
    column = _as_real(column_weights, "column_weights", 1)
    row = _as_real(row_weights, "row_weights", 1)
    if column.size % 2 == 0 or row.size % 2 == 0:
        raise ValueError("both weight vectors must have odd length")
    # A (1, kW) pass followed by a (kH, 1) pass: kH + kW multiplies per pixel.
    across = filter2d(image, row[np.newaxis, :], padding=padding)
    return filter2d(across, column[:, np.newaxis], padding=padding)


# --------------------------------------------------------------- follow-ups

def patch_matrix(image, kernel_shape, *, padding: str = "zero", stride: int = 1) -> np.ndarray:
    """Follow-up 2: Return one row per output pixel, holding the kH * kW image values under the kernel."""
    img = _as_real(image, "image", 2)
    s = _check_int(stride, "stride")
    kh, kw = (_check_int(side, "a kernel side") for side in kernel_shape)
    if kh % 2 == 0 or kw % 2 == 0:
        raise ValueError("both kernel sides must be odd")
    patches = sliding_window_view(_pad(img, kh, kw, padding), (kh, kw))[::s, ::s]
    return patches.reshape(-1, kh * kw).copy()  # copy: the result must not alias the input


def filter2d_large(image, kernel, *, padding: str = "zero") -> np.ndarray:
    """Follow-up 3: Return the same values as filter2d, for a kernel that may be large."""
    img, k = _as_real(image, "image", 2), _as_kernel(kernel)
    kh, kw = k.shape
    padded = _pad(img, kh, kw, padding)
    ph, pw = padded.shape
    size = (ph + kh - 1, pw + kw - 1)  # long enough that nothing wraps around
    # A product of spectra is a convolution, so flip the kernel to get cross-correlation.
    spectrum = np.fft.rfft2(padded, size) * np.fft.rfft2(k[::-1, ::-1], size)
    full = np.fft.irfft2(spectrum, size)
    return full[kh - 1:ph, kw - 1:pw].copy()
