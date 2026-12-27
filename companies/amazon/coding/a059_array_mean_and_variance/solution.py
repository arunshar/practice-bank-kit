"""a059: mean and variance of an array, and the normal model behind them.

NumPy is used because the reported question asks for a NumPy function.
"""

from __future__ import annotations

import math
from numbers import Integral, Real

import numpy as np
from numpy.typing import ArrayLike

MAX_COUNT = 200_000


def _as_floats(values: ArrayLike) -> np.ndarray:
    """Return the values as a float64 array, or raise ValueError."""
    data = np.asarray(values)
    # Kinds: b = bool, u = unsigned, i = signed, f = float. This keeps out text such as "3".
    if data.dtype.kind not in "buif":
        raise ValueError("values must be real numbers in a regular array")
    if data.ndim == 0:
        raise ValueError("values must have at least one axis")
    data = data.astype(np.float64)
    if not np.isfinite(data).all():
        raise ValueError("values must not contain NaN or infinity")
    return data


def _is_finite_real(value: object) -> bool:
    if not isinstance(value, Real):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # An int such as 10**400 does not fit in a float.
        return False


def _check_ddof(ddof: int) -> None:
    if isinstance(ddof, bool) or not isinstance(ddof, Integral) or ddof not in (0, 1):
        raise ValueError("ddof must be 0 or 1")


def _check_axis(axis: int | None, ndim: int) -> None:
    if axis is None:
        return
    if isinstance(axis, bool) or not isinstance(axis, Integral) or not -ndim <= axis < ndim:
        raise ValueError(f"axis must be None or an integer from {-ndim} to {ndim - 1}")


def mean_and_variance(
    values: ArrayLike, axis: int | None = None, ddof: int = 0
) -> tuple[float | np.ndarray, float | np.ndarray]:
    """Return the pair (mean, variance) of `values`.

    With axis=None, use every element and return two floats. Otherwise return two
    results whose shape is the input shape without that axis. A 1-D input gives scalars.
    The variance divides by N - ddof, where N is the number of values in each group.
    Raise ValueError for an invalid axis or ddof, for non-finite or non-numeric values,
    for a 0-D input, and when N is 0 or N is not larger than ddof.
    """
    data = _as_floats(values)
    _check_axis(axis, data.ndim)
    _check_ddof(ddof)
    count = data.size if axis is None else data.shape[axis]
    if count == 0:
        raise ValueError("the mean of zero values is not defined")
    if count <= ddof:
        raise ValueError("the variance needs more than ddof values")

    # keepdims leaves the reduced axis with length 1, so the subtraction lines up with it.
    mean = data.sum(axis=axis, keepdims=True) / count
    centered = data - mean
    variance = np.square(centered).sum(axis=axis) / (count - ddof)
    if axis is None:
        return float(mean.item()), float(variance)
    return np.squeeze(mean, axis=axis)[()], variance


def solve(text: str) -> str:
    """Return the output line for one input text.

    The text holds a count n, then n numbers, separated by whitespace. Return the
    estimated mean and variance (divisor n) with six decimals and one space between them.
    Raise ValueError when n is not from 1 to MAX_COUNT, or when the numbers are
    malformed, not finite, or not exactly n in number.
    """
    # float() and int() also take "1_0" and non-ASCII digits, which the format does not allow.
    if not text.isascii() or "_" in text:
        raise ValueError("the input must hold plain ASCII numbers")
    tokens = text.split()
    if not tokens:
        raise ValueError("the input is empty")
    count = int(tokens[0])
    if not 1 <= count <= MAX_COUNT:
        raise ValueError(f"n must be from 1 to {MAX_COUNT}")
    if len(tokens) - 1 != count:
        raise ValueError("the input must hold exactly n numbers")
    mean, variance = mean_and_variance([float(token) for token in tokens[1:]])
    return f"{mean:.6f} {variance:.6f}"


def _check_model(values: ArrayLike, mean: float, variance: float) -> np.ndarray:
    data = _as_floats(values)
    if data.ndim != 1 or data.size == 0:
        raise ValueError("values must be a non-empty one-dimensional sample")
    if not _is_finite_real(mean):
        raise ValueError("mean must be a finite real number")
    if not _is_finite_real(variance) or variance <= 0:
        raise ValueError("variance must be a finite real number greater than zero")
    return data


def normal_log_likelihood(values: ArrayLike, mean: float, variance: float) -> float:
    """Return the natural log of the joint density of independent N(mean, variance) samples.

    Raise ValueError unless `values` is a non-empty 1-D sample of finite numbers, `mean`
    is finite and `variance` is finite and greater than zero.
    """
    data = _check_model(values, mean, variance)
    squares = float(np.square(data - mean).sum())
    return -0.5 * data.size * math.log(2 * math.pi * variance) - squares / (2 * variance)


def normal_log_likelihood_gradient(
    values: ArrayLike, mean: float, variance: float
) -> tuple[float, float]:
    """Return the partial derivatives of normal_log_likelihood.

    The first is with respect to `mean` and the second is with respect to `variance`
    (not the standard deviation). Raise ValueError as normal_log_likelihood does.
    """
    data = _check_model(values, mean, variance)
    centered = data - mean
    squares = float(np.square(centered).sum())
    by_mean = float(centered.sum()) / variance
    # Dividing twice avoids variance * variance, which can underflow to zero.
    by_variance = (squares / variance - data.size) / (2 * variance)
    return by_mean, by_variance


class RunningMoments:
    """The count, mean and variance of the values added so far."""

    def __init__(self) -> None:
        """Start with no values."""
        self._count = 0
        self._mean = 0.0
        self._squares = 0.0  # Sum of squared deviations from the current mean.

    def add(self, value: float) -> None:
        """Include one value. Raise ValueError if it is not a finite real number."""
        if not _is_finite_real(value):
            raise ValueError("value must be a finite real number")
        number = float(value)
        self._count += 1
        before = number - self._mean
        self._mean += before / self._count
        # One factor uses the old mean and the other uses the new mean.
        self._squares += before * (number - self._mean)

    def merge(self, other: RunningMoments) -> RunningMoments:
        """Return a new object that covers the values of both. Leave both inputs unchanged."""
        result = RunningMoments()
        result._count = self._count + other._count
        if result._count == 0:
            return result
        gap = other._mean - self._mean
        result._mean = self._mean + gap * other._count / result._count
        between = gap * gap * self._count * other._count / result._count
        result._squares = self._squares + other._squares + between
        return result

    def count(self) -> int:
        """Return how many values are included."""
        return self._count

    def mean(self) -> float:
        """Return the mean. Raise ValueError when there are no values."""
        if self._count == 0:
            raise ValueError("the mean of zero values is not defined")
        return self._mean

    def variance(self, ddof: int = 0) -> float:
        """Return the variance with divisor count - ddof, where ddof is 0 or 1.

        Raise ValueError for another ddof, or when the count is not larger than ddof.
        """
        _check_ddof(ddof)
        if self._count <= ddof:
            raise ValueError("the variance needs more than ddof values")
        return self._squares / (self._count - ddof)


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
