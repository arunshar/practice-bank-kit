"""o019: entropy of a softmax distribution, from a whole array, in blocks, and from a stream."""

from __future__ import annotations

import math
from typing import Iterable, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np
from numpy.typing import ArrayLike


# ----------------------------------------------------------------------
# Shared checks
# ----------------------------------------------------------------------
def _vector(logits: ArrayLike) -> np.ndarray:
    """Return logits as a one-dimensional array, without changing its number type."""
    x = np.asarray(logits)
    if x.ndim != 1 or x.size == 0 or x.dtype.kind not in "iuf":
        raise ValueError("logits must be a non-empty 1D array of real numbers")
    return x


def _finite(values: np.ndarray) -> np.ndarray:
    """Return the values as float64, or raise ValueError when one is not finite."""
    block = values.astype(np.float64)
    if not np.isfinite(block).all():
        raise ValueError("logits must be finite")
    return block


def _block_size(block_size: int) -> int:
    if isinstance(block_size, bool) or not isinstance(block_size, int) or block_size < 1:
        raise ValueError("block_size must be a positive integer")
    return block_size


def _blocks(x: np.ndarray, block_size: int) -> Iterable[np.ndarray]:
    """Yield float64 copies of consecutive blocks. The last block may be shorter."""
    for start in range(0, x.size, block_size):
        yield _finite(x[start : start + block_size])


# ----------------------------------------------------------------------
# Parts 1 and 2: the whole array at once
# ----------------------------------------------------------------------
def softmax_entropy(logits: ArrayLike, *, standard_entropy: bool = True) -> float:
    """Part 1: return the entropy of softmax(logits) in nats, by the direct formula.

    With standard_entropy=False, return the sum of p * log(p), which is the negative
    entropy. The result may be NaN when a logit is large or when the logits are far apart.
    Raise ValueError unless logits is a non-empty 1D array of finite numbers.
    """
    x = _finite(_vector(logits))
    with np.errstate(all="ignore"):
        weights = np.exp(x)
        p = weights / np.sum(weights)
        raw = float(np.sum(p * np.log(p)))
    return 0.0 - raw if standard_entropy else raw


def log_softmax_safe(logits: ArrayLike) -> np.ndarray:
    """Return the natural log of softmax(logits) as a float64 array of the same length.

    An entry is finite unless its distance to the largest logit overflows a double.
    Raise ValueError unless logits is a non-empty 1D array of finite numbers.
    """
    x = _finite(_vector(logits))
    with np.errstate(over="ignore"):  # the distance of two finite doubles may overflow
        shifted = x - np.max(x)
    return shifted - np.log(np.sum(np.exp(shifted)))


def softmax_entropy_safe(logits: ArrayLike, *, standard_entropy: bool = True) -> float:
    """Part 2: return the entropy of softmax(logits) in nats, for any finite logits.

    With standard_entropy=False, return the sum of p * log(p). Raise ValueError unless
    logits is a non-empty 1D array of finite numbers.
    """
    log_p = log_softmax_safe(logits)
    p = np.exp(log_p)
    keep = p > 0.0  # a zero probability adds nothing, and its log may be -infinity
    raw = float(np.sum(p[keep] * log_p[keep]))
    return 0.0 - raw if standard_entropy else raw


# ----------------------------------------------------------------------
# Parts 3 and 4: one block at a time
# ----------------------------------------------------------------------
def compute_entropy_blockwise(
    logits: ArrayLike, *, block_size: int = 2, standard_entropy: bool = True
) -> float:
    """Part 3: return the same value as softmax_entropy, and hold one block at a time.

    The result may be NaN when a logit is large or when the logits are far apart. Raise
    ValueError for a bad array, a logit that is not finite, or a block_size below 1.
    """
    x = _vector(logits)
    size = _block_size(block_size)
    total = 0.0
    raw = 0.0
    with np.errstate(all="ignore"):
        for block in _blocks(x, size):
            total += float(np.sum(np.exp(block)))
        for block in _blocks(x, size):
            p = np.exp(block) / total
            raw += float(np.sum(p * np.log(p)))
    return 0.0 - raw if standard_entropy else raw


def _summarize(block: np.ndarray) -> Tuple[float, float, float]:
    """Return (m, s, u) of one block.

    m is the largest logit, s is the sum of exp(x - m), and u is the sum of
    exp(x - m) * (x - m). So s is at least 1 and u is at most 0.
    """
    m = float(np.max(block))
    with np.errstate(over="ignore"):
        shifted = block - m
    weights = np.exp(shifted)
    keep = weights > 0.0
    return m, float(np.sum(weights)), float(np.sum(weights[keep] * shifted[keep]))


def _rescale(m: float, s: float, u: float, new_m: float) -> Tuple[float, float]:
    """Return (s, u) measured from new_m, which is at least m."""
    shift = m - new_m  # zero or negative, and it may overflow to -infinity
    factor = math.exp(shift)
    if factor == 0.0:
        return 0.0, 0.0
    return s * factor, (u + s * shift) * factor


def compute_entropy_blockwise_safe(
    logits: ArrayLike, *, block_size: int = 2, standard_entropy: bool = True
) -> float:
    """Part 4: return the same value as softmax_entropy_safe, reading the array once.

    It holds one block at a time. Raise ValueError for a bad array, a logit that is not
    finite, or a block_size below 1.
    """
    x = _vector(logits)
    blocks = iter(_blocks(x, _block_size(block_size)))
    m, s, u = _summarize(next(blocks))
    for block in blocks:
        block_m, block_s, block_u = _summarize(block)
        new_m = max(m, block_m)
        old_s, old_u = _rescale(m, s, u, new_m)
        add_s, add_u = _rescale(block_m, block_s, block_u, new_m)
        m, s, u = new_m, old_s + add_s, old_u + add_u
    entropy = math.log(s) - u / s
    return entropy if standard_entropy else 0.0 - entropy


def compute_entropy_blockwise_three_reads(
    logits: ArrayLike, *, block_size: int = 2, standard_entropy: bool = True
) -> float:
    """Variant 1: return the same value as softmax_entropy_safe, reading the array three times.

    It holds one block at a time. Raise ValueError for a bad array, a logit that is not
    finite, or a block_size below 1.
    """
    x = _vector(logits)
    size = _block_size(block_size)
    m = max(float(np.max(block)) for block in _blocks(x, size))
    raw = 0.0
    with np.errstate(over="ignore"):
        s = sum(float(np.sum(np.exp(block - m))) for block in _blocks(x, size))
        log_s = math.log(s)
        for block in _blocks(x, size):
            log_p = (block - m) - log_s
            p = np.exp(log_p)
            keep = p > 0.0
            raw += float(np.sum(p[keep] * log_p[keep]))
    return 0.0 - raw if standard_entropy else raw


# ----------------------------------------------------------------------
# The bank's own variants: one logit at a time, and high relative accuracy
# ----------------------------------------------------------------------
class _Summary(NamedTuple):
    """What must be remembered about a non-empty set of finite logits.

    top:  the largest logit m.
    rest: sum of exp(z - m) over every logit except one copy of the largest.
    gap:  sum of exp(z - m) * (m - z) over every logit.
    """

    top: float
    rest: float
    gap: float


def _checked(logit: float) -> float:
    """Return the logit as a float, or raise ValueError for NaN and +infinity."""
    try:
        value = float(logit)
    except OverflowError as error:  # for example the int 10**400
        raise ValueError("logit is too large for a float") from error
    if math.isnan(value) or value == math.inf:
        raise ValueError("a logit must be finite or negative infinity")
    return value


def _combine(a: _Summary, b: _Summary) -> _Summary:
    """Summarize the union of two sets of logits."""
    if a.top < b.top:
        a, b = b, a
    shift = a.top - b.top  # never negative, and it may overflow to infinity
    scale = math.exp(-shift)
    if scale == 0.0:
        # b carries no weight in double precision. Leaving now also avoids
        # inf * 0, which would be NaN.
        return a
    b_total = 1.0 + b.rest
    return _Summary(
        a.top,
        a.rest + scale * b_total,
        a.gap + scale * (b.gap + shift * b_total),
    )


def _entropy_of(summary: _Summary) -> float:
    """Both terms are non-negative, so nothing cancels."""
    return math.log1p(summary.rest) + summary.gap / (1.0 + summary.rest)


def precise_softmax_entropy(logits: Sequence[float]) -> float:
    """Variant 4: return the entropy, in nats, of softmax(logits), also when it is tiny.

    A logit of negative infinity has probability zero and adds nothing.
    Raise ValueError when a logit is NaN or positive infinity, and when no
    finite logit is given.
    """
    values = [_checked(z) for z in logits]
    finite = [z for z in values if z != -math.inf]
    if not finite:
        raise ValueError("at least one finite logit is required")
    top_index = max(range(len(finite)), key=finite.__getitem__)
    top = finite[top_index]
    rest_terms: List[float] = []
    gap_terms: List[float] = []
    for index, z in enumerate(finite):
        if index == top_index:
            continue  # its weight is exactly 1 and its gap is exactly 0
        gap = top - z
        weight = math.exp(-gap)
        if weight > 0.0:  # avoids inf * 0 when the gap overflows
            rest_terms.append(weight)
            gap_terms.append(weight * gap)
    return _entropy_of(_Summary(top, math.fsum(rest_terms), math.fsum(gap_terms)))


class StreamingEntropy:
    """Variant 2: report the softmax entropy of all logits received so far."""

    def __init__(self) -> None:
        """Start with no logits."""
        self._summary: Optional[_Summary] = None
        self._count = 0

    @property
    def count(self) -> int:
        """Return how many logits were accepted, including negative infinity."""
        return self._count

    def update(self, logit: float) -> None:
        """Accept one logit.

        Raise ValueError for NaN or positive infinity, and then leave the
        object unchanged.
        """
        value = _checked(logit)
        self._count += 1
        if value == -math.inf:
            return
        single = _Summary(value, 0.0, 0.0)
        if self._summary is None:
            self._summary = single
        else:
            self._summary = _combine(self._summary, single)

    def entropy(self) -> float:
        """Return the entropy, in nats, of the softmax over all accepted logits.

        Raise ValueError when no finite logit was accepted yet.
        """
        if self._summary is None:
            raise ValueError("at least one finite logit is required")
        return _entropy_of(self._summary)

    def merge(self, other: "StreamingEntropy") -> "StreamingEntropy":
        """Return a new object that covers the logits of both objects.

        Neither input object changes.
        """
        result = StreamingEntropy()
        result._count = self._count + other._count
        if self._summary is None:
            result._summary = other._summary
        elif other._summary is None:
            result._summary = self._summary
        else:
            result._summary = _combine(self._summary, other._summary)
        return result


def running_entropies(logits: Iterable[float]) -> List[float]:
    """Return the entropy, in nats, after each logit in arrival order.

    Raise ValueError when a logit is NaN or positive infinity, and when the
    first logits are negative infinity so that no distribution exists yet.
    An empty input gives an empty list.
    """
    stream = StreamingEntropy()
    result: List[float] = []
    for z in logits:
        stream.update(z)
        result.append(stream.entropy())
    return result
