"""m071: forward and backward pass of a layer in NumPy."""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np


class DenseLayer:
    """A fully connected layer that computes Y = X W + b.

    weights has shape (d, m) and bias has shape (m,), with d and m at least 1.
    The layer keeps float64 copies in the attributes weights and bias.
    Raise ValueError for any other shape.
    """

    def __init__(self, weights: np.ndarray, bias: np.ndarray) -> None:
        self.weights = np.array(weights, dtype=np.float64)
        self.bias = np.array(bias, dtype=np.float64)
        if self.weights.ndim != 2 or 0 in self.weights.shape:
            raise ValueError("weights must have shape (d, m) with d and m at least 1")
        if self.bias.shape != (self.weights.shape[1],):
            raise ValueError("bias must have shape (m,)")
        self._input: np.ndarray | None = None

    def forward(self, inputs: np.ndarray) -> np.ndarray:
        """Return the output for inputs of shape (..., d), as shape (..., m).

        Raise ValueError when inputs has fewer than two axes or its last axis is not d.
        """
        x = np.array(inputs, dtype=np.float64)  # a copy, so later edits by the caller are safe
        if x.ndim < 2 or x.shape[-1] != self.weights.shape[0]:
            raise ValueError("inputs must have shape (..., d) with at least two axes")
        self._input = x
        return x @ self.weights + self.bias

    def backward(self, grad_output: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return the loss gradients for the last inputs, the weights and the bias.

        grad_output is the loss gradient for the last output and must have its shape.
        Raise RuntimeError before any forward call, and ValueError for a wrong shape.
        """
        if self._input is None:
            raise RuntimeError("call forward before backward")
        d, m = self.weights.shape
        g = np.asarray(grad_output, dtype=np.float64)
        if g.shape != self._input.shape[:-1] + (m,):
            raise ValueError("grad_output must have the shape of the last output")

        grad_input = g @ self.weights.T
        # Every leading axis is a batch axis, because all positions share W and b.
        rows = math.prod(g.shape[:-1])
        flat_x = self._input.reshape(rows, d)
        flat_g = g.reshape(rows, m)
        grad_weights = flat_x.T @ flat_g
        grad_bias = flat_g.sum(axis=0)
        return grad_input, grad_weights, grad_bias


class ReluLayer:
    """A layer without parameters that computes max(x, 0) for each entry."""

    def __init__(self) -> None:
        self._mask: np.ndarray | None = None

    def forward(self, inputs: np.ndarray) -> np.ndarray:
        """Return an array of the same shape with every negative entry replaced by 0."""
        x = np.asarray(inputs, dtype=np.float64)
        self._mask = x > 0
        return np.maximum(x, 0.0)

    def backward(self, grad_output: np.ndarray) -> np.ndarray:
        """Return the loss gradient for the last inputs, using slope 0 at exactly 0.

        Raise RuntimeError before any forward call, and ValueError for a wrong shape.
        """
        if self._mask is None:
            raise RuntimeError("call forward before backward")
        g = np.asarray(grad_output, dtype=np.float64)
        if g.shape != self._mask.shape:
            raise ValueError("grad_output must have the shape of the last output")
        return g * self._mask


def softmax_cross_entropy(logits: np.ndarray, labels: np.ndarray) -> tuple[float, np.ndarray]:
    """Return the mean loss over the batch and its gradient for the logits.

    logits has shape (n, c) with n and c at least 1. labels has shape (n,) and holds
    integers from 0 to c - 1. Raise ValueError for any other shape, type or label.
    """
    z = np.asarray(logits, dtype=np.float64)
    y = np.asarray(labels)
    if z.ndim != 2 or 0 in z.shape:
        raise ValueError("logits must have shape (n, c) with n and c at least 1")
    n, classes = z.shape
    if y.shape != (n,):
        raise ValueError("labels must have shape (n,)")
    if not np.issubdtype(y.dtype, np.integer):  # this also rejects booleans
        raise ValueError("labels must be integers")
    if y.min() < 0 or y.max() >= classes:
        raise ValueError("labels must be from 0 to c - 1")

    # Subtracting the row maximum keeps exp from overflowing and changes no probability.
    shifted = z - z.max(axis=1, keepdims=True)
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
    rows = np.arange(n)
    loss = -float(log_probs[rows, y].mean())
    grad = np.exp(log_probs)
    grad[rows, y] -= 1.0
    return loss, grad / n


def numerical_gradient(
    function: Callable[[np.ndarray], float], point: np.ndarray, step: float = 1e-5
) -> np.ndarray:
    """Return an estimate of the gradient of a scalar function at point.

    The result has the shape of point, and point itself is not changed.
    Raise ValueError when step is not positive and finite.
    """
    if not (step > 0 and math.isfinite(step)):
        raise ValueError("step must be positive and finite")
    base = np.array(point, dtype=np.float64)
    grad = np.zeros_like(base)
    for index in np.ndindex(base.shape):
        # Fresh copies stay correct even if the function keeps or edits its argument.
        above, below = base.copy(), base.copy()
        above[index] += step
        below[index] -= step
        grad[index] = (function(above) - function(below)) / (2.0 * step)
    return grad


def dense_gradient_error(
    layer: DenseLayer, inputs: np.ndarray, grad_output: np.ndarray, step: float = 1e-5
) -> float:
    """Return the largest relative error over the three arrays that backward returns.

    For a returned value a and an estimate e the error is |a - e| / max(1, |a|, |e|).
    An empty array counts as error 0. The error is infinity when a returned value or
    an estimate is not finite. The given layer is not changed, and its last
    input is kept. When layer is a subclass of DenseLayer, its own methods are checked.
    Raise ValueError when backward returns an array of the wrong shape.
    """
    make = type(layer)  # keeps the methods of a subclass
    x = np.array(inputs, dtype=np.float64)
    g = np.array(grad_output, dtype=np.float64)
    w, b = layer.weights, layer.bias

    probe = make(w, b)
    probe.forward(x)
    returned = probe.backward(g)
    # The loss sum(G * Y) has exactly G as its gradient for Y.
    estimates = (
        numerical_gradient(lambda v: float(np.sum(g * make(w, b).forward(v))), x, step),
        numerical_gradient(lambda v: float(np.sum(g * make(v, b).forward(x))), w, step),
        numerical_gradient(lambda v: float(np.sum(g * make(w, v).forward(x))), b, step),
    )
    worst = 0.0
    for a, e in zip(returned, estimates):
        if a.shape != e.shape:
            raise ValueError("backward returned an array of the wrong shape")
        # max() skips NaN, so without this test a NaN gradient would pass the check.
        if not (np.isfinite(a).all() and np.isfinite(e).all()):
            return math.inf
        scale = np.maximum(1.0, np.maximum(np.abs(a), np.abs(e)))
        worst = max(worst, float(np.max(np.abs(a - e) / scale, initial=0.0)))
    return worst
