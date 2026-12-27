"""Softmax and three relatives in NumPy (w063)."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

Array = NDArray[np.float64]


def _real_array(name: str, value: ArrayLike) -> Array:
    """Convert to float64. Reject non-real types, non-finite values and 0-d input."""
    a = np.asarray(value)
    if a.dtype.kind not in "iuf":
        raise ValueError(f"{name} must hold real numbers")
    a = a.astype(np.float64)
    if a.ndim == 0:
        raise ValueError(f"{name} must have at least one axis")
    if not np.isfinite(a).all():
        raise ValueError(f"{name} must hold finite numbers")
    return a


def _shifted(x: ArrayLike, axis: int) -> Array:
    """Validate, then subtract each slice's maximum so that the largest entry is 0."""
    a = _real_array("x", x)
    if isinstance(axis, bool) or not isinstance(axis, (int, np.integer)):
        raise ValueError("axis must be an integer")
    if not -a.ndim <= axis < a.ndim:
        raise ValueError("axis is outside the array")
    if a.shape[axis] == 0:
        raise ValueError("the chosen axis has length 0")
    # keepdims lets the maximum broadcast back against its own slice on any axis.
    # A gap wider than the float range becomes -inf, which gives the right weight, 0.
    with np.errstate(over="ignore"):
        return a - a.max(axis=axis, keepdims=True)


def softmax(x: ArrayLike, axis: int = -1) -> Array:
    """Return e^x divided by the sum of e^x along axis, in the shape of x.

    Raise ValueError for non-real or non-finite entries, input with no axes,
    a bad axis, or a chosen axis of length 0.
    """
    s = _shifted(x, axis)
    with np.errstate(under="ignore"):
        e = np.exp(s)  # every exponent is at most 0, so nothing overflows
        # The sum is at least 1 because the largest entry contributes e^0.
        return e / e.sum(axis=axis, keepdims=True)


def log_softmax(x: ArrayLike, axis: int = -1) -> Array:
    """Return the natural logarithm of each softmax weight along axis.

    The errors are those of softmax.
    """
    s = _shifted(x, axis)
    with np.errstate(under="ignore"):
        # No logarithm of a weight is taken, so a weight of 0 causes no harm.
        return s - np.log(np.exp(s).sum(axis=axis, keepdims=True))


def cross_entropy(logits: ArrayLike, labels: ArrayLike) -> tuple[float, Array]:
    """Return (mean loss, gradient of the mean loss for logits).

    logits has shape (n, c) with n and c at least 1. labels has shape (n,) and holds
    integers from 0 to c - 1. Raise ValueError otherwise.
    """
    z = _real_array("logits", logits)
    y = np.asarray(labels)
    if z.ndim != 2 or 0 in z.shape:
        raise ValueError("logits must have shape (n, c) with n and c at least 1")
    n, classes = z.shape
    if y.shape != (n,) or y.dtype.kind not in "iu":
        raise ValueError("labels must be n integers")
    # A negative index would silently count from the end of the row.
    if y.min() < 0 or y.max() >= classes:
        raise ValueError("labels must be from 0 to c - 1")
    log_p = log_softmax(z, axis=1)
    rows = np.arange(n)
    # Divide before adding, so that a few huge losses do not overflow the sum.
    loss = -float((log_p[rows, y] / n).sum())
    with np.errstate(under="ignore"):
        grad = np.exp(log_p)
        grad[rows, y] -= 1.0
        grad /= n
    return loss, grad


def softmax_backward(x: ArrayLike, upstream: ArrayLike, axis: int = -1) -> Array:
    """Return the gradient for x, given the gradient upstream for softmax(x, axis).

    upstream must be finite and have the shape of x. Other errors are those of softmax.
    """
    p = softmax(x, axis)
    g = _real_array("upstream", upstream)
    if g.shape != p.shape:
        raise ValueError("upstream must have the shape of x")
    # The Jacobian of one slice is diag(p) - p p^T. Multiply without building it.
    # g minus its weighted mean can reach twice the largest float, and 0 * inf is NaN.
    # Halving g first keeps the difference finite. The final product is in range.
    with np.errstate(under="ignore"):
        half = 0.5 * g
        return 2.0 * (p * (half - (p * half).sum(axis=axis, keepdims=True)))
