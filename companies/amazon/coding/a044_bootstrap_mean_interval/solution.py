"""a044: bootstrap distribution of a sample mean and a confidence interval.

NumPy is used because the reported question asks for a NumPy version.
"""

from __future__ import annotations

import math
from numbers import Integral
from typing import Callable, NamedTuple, Sequence

import numpy as np

INTERVAL_METHODS = ("percentile", "basic")


class BootstrapInterval(NamedTuple):
    """The mean of the original sample, its standard error, and the two interval ends."""

    mean: float
    standard_error: float
    low: float
    high: float


def _as_sample(sample: Sequence[float]) -> np.ndarray:
    """Return the sample as a 1-D float array, or raise ValueError."""
    data = np.asarray(sample, dtype=float)
    if data.ndim != 1 or data.size == 0:
        raise ValueError("sample must be a non-empty one-dimensional sequence")
    if not np.isfinite(data).all():
        raise ValueError("sample must not contain NaN or infinity")
    return data


def _check_count(value: int, name: str, minimum: int = 1) -> None:
    # bool is a subclass of int, so True would otherwise pass as the count 1.
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def bootstrap_means_loop(
    sample: Sequence[float], draws: int, seed: int | None = None
) -> np.ndarray:
    """Return an array of `draws` bootstrap means of `sample`.

    This version may use an explicit Python loop. The same integer seed returns
    the same array. Raise ValueError for an invalid sample or draw count.
    """
    data = _as_sample(sample)
    _check_count(draws, "draws")
    rng = np.random.default_rng(seed)  # one generator for the whole run
    n = data.size
    means = np.empty(draws)
    for b in range(draws):
        total = 0.0
        # The upper end of integers() is exclusive, so indices are 0 to n - 1.
        for index in rng.integers(0, n, size=n):
            total += data[index]
        means[b] = total / n
    return means


def bootstrap_means_vectorized(
    sample: Sequence[float], draws: int, seed: int | None = None
) -> np.ndarray:
    """Return an array of `draws` bootstrap means without a Python loop.

    The same integer seed returns the same array. Raise ValueError for an
    invalid sample or draw count.
    """
    return bootstrap_statistic(sample, np.mean, draws, seed)


def bootstrap_means_limited_memory(
    sample: Sequence[float],
    draws: int,
    seed: int | None = None,
    max_cells: int = 1_000_000,
) -> np.ndarray:
    """Return an array of `draws` bootstrap means under a memory limit.

    At most `max_cells` resampled values may be held at one time. The returned
    array does not count toward the limit. Raise ValueError for invalid input,
    or when `max_cells` is smaller than the sample size.
    """
    data = _as_sample(sample)
    _check_count(draws, "draws")
    _check_count(max_cells, "max_cells", minimum=data.size)
    rng = np.random.default_rng(seed)  # created once, never once per block
    n = data.size
    rows_per_block = max_cells // n
    means = np.empty(draws)
    for start in range(0, draws, rows_per_block):
        stop = min(start + rows_per_block, draws)  # the last block may be short
        indices = rng.integers(0, n, size=(stop - start, n))
        means[start:stop] = data[indices].mean(axis=1)
    return means


def bootstrap_statistic(
    sample: Sequence[float],
    statistic: Callable[..., np.ndarray],
    draws: int,
    seed: int | None = None,
) -> np.ndarray:
    """Return an array of `draws` bootstrap values of any statistic.

    `statistic` accepts a 2-D array and the keyword `axis`, as np.mean,
    np.median and np.max do. Raise ValueError for an invalid sample or draw
    count, or when `statistic` does not return one value per resample.
    """
    data = _as_sample(sample)
    _check_count(draws, "draws")
    rng = np.random.default_rng(seed)
    # Step 1 draws every index. Row b holds the n indices of resample b.
    indices = rng.integers(0, data.size, size=(draws, data.size))
    # Step 2 looks the values up and reduces each row to one number.
    values = np.asarray(statistic(data[indices], axis=1))
    if values.shape != (draws,):
        raise ValueError("statistic must return one value per resample")
    return values


def percentile_interval(
    values: Sequence[float], confidence: float = 0.95
) -> tuple[float, float]:
    """Return the (low, high) central interval of `values`.

    The probability left outside is split equally between the two tails. A
    quantile q sits at position q * (len(values) - 1) in sorted order, with
    linear interpolation between neighbors. Raise ValueError for invalid
    values or when `confidence` is not strictly between 0 and 1.
    """
    data = _as_sample(values)
    if not 0.0 < confidence < 1.0:  # this test is also False for NaN
        raise ValueError("confidence must be strictly between 0 and 1")
    tail = (1.0 - confidence) / 2.0
    low, high = np.quantile(data, [tail, 1.0 - tail])
    return float(low), float(high)


def bootstrap_mean_interval(
    sample: Sequence[float],
    draws: int = 10_000,
    confidence: float = 0.95,
    seed: int | None = None,
    method: str = "percentile",
) -> BootstrapInterval:
    """Return the sample mean, its bootstrap standard error and an interval.

    `method` is "percentile" or "basic". The basic interval reflects the
    percentile interval around the sample mean. The standard error divides by
    draws - 1. Raise ValueError for invalid input, for fewer than two sample
    values, or for fewer than two draws.
    """
    data = _as_sample(sample)
    if data.size < 2:
        raise ValueError("an interval needs at least two sample values")
    _check_count(draws, "draws", minimum=2)
    if method not in INTERVAL_METHODS:
        raise ValueError(f"method must be one of {INTERVAL_METHODS}")

    # Work in blocks. One full matrix for n = draws = 10,000 needs about 1.6 GB.
    means = bootstrap_means_limited_memory(
        data, draws, seed, max_cells=max(1_000_000, data.size)
    )
    center = math.fsum(data) / data.size
    low, high = percentile_interval(means, confidence)
    if method == "basic":
        low, high = 2.0 * center - high, 2.0 * center - low
    return BootstrapInterval(center, float(means.std(ddof=1)), low, high)
