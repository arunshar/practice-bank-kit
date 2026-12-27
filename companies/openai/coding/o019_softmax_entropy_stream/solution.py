"""o019: entropy of a softmax distribution, from a full list and from a stream."""

from __future__ import annotations

import math
from typing import Iterable, List, NamedTuple, Optional, Sequence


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


def softmax_entropy(logits: Sequence[float]) -> float:
    """Return the entropy, in nats, of softmax(logits).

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
    """Report the softmax entropy of all logits received so far."""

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
