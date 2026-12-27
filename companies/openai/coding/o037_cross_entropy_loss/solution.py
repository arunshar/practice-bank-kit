"""o037: cross-entropy loss with masking and label smoothing, in NumPy."""
from __future__ import annotations

from typing import Optional, Tuple, Union

import numpy as np
from numpy.typing import ArrayLike

IGNORE_INDEX = -100


# ---------------------------------------------------------------- private parts

def _log_softmax(rows: np.ndarray) -> np.ndarray:
    """Log-probabilities for a finite (N, K) array, one distribution per row."""
    top = rows.argmax(axis=1)[:, None]
    # A spread wider than the float64 range becomes -inf, which is the right limit.
    with np.errstate(over="ignore", under="ignore"):
        shifted = rows - np.take_along_axis(rows, top, axis=1)  # the maximum is now 0
        others = np.exp(shifted)
        np.put_along_axis(others, top, 0.0, axis=1)
        # The top class contributes exactly 1. log1p adds it without losing a tiny rest.
        return shifted - np.log1p(others.sum(axis=1, keepdims=True))


def _weighted_nll(weights: np.ndarray, log_probs: np.ndarray) -> np.ndarray:
    """Row sums of -weights * log_probs, where a zero weight always gives zero."""
    terms = np.zeros_like(log_probs)
    # Skipping zero weights avoids 0 * inf, which would be nan.
    np.multiply(weights, -log_probs, out=terms, where=weights > 0)
    return terms.sum(axis=1)


def _check_logits(logits: ArrayLike) -> np.ndarray:
    scores = np.asarray(logits, dtype=np.float64)
    if scores.ndim == 0 or scores.shape[-1] == 0:
        raise ValueError("logits need a last axis with at least one class")
    return scores


def _check_mask(mask: Optional[ArrayLike], shape: Tuple[int, ...]) -> np.ndarray:
    if mask is None:
        return np.ones(shape, dtype=bool)
    raw = np.asarray(mask)
    if raw.shape != shape:
        raise ValueError("mask must have the same shape as targets")
    if not np.all((raw == 0) | (raw == 1)):
        raise ValueError("mask entries must be 0 or 1")
    return raw.astype(bool)


def _check_targets(targets: np.ndarray, num_classes: int) -> np.ndarray:
    """Return integer labels. A negative label must not index from the end."""
    if targets.size == 0:
        return targets.astype(np.int64)
    if not np.issubdtype(targets.dtype, np.integer):
        raise ValueError("targets must be integers")
    if targets.min() < 0 or targets.max() >= num_classes:
        raise ValueError("a target is outside 0 .. num_classes - 1")
    return targets.astype(np.int64)


def _check_distributions(probs: ArrayLike) -> np.ndarray:
    dist = np.asarray(probs, dtype=np.float64)
    if dist.ndim == 0 or dist.shape[-1] == 0:
        raise ValueError("a distribution needs at least one class")
    if not np.all(np.isfinite(dist)) or np.any(dist < 0):
        raise ValueError("probabilities must be finite and not negative")
    if np.any(np.abs(dist.sum(axis=-1) - 1.0) > 1e-6):
        raise ValueError("probabilities must sum to 1 on the last axis")
    return dist


def _prepare(
    logits: ArrayLike, targets: ArrayLike, mask: Optional[ArrayLike],
    label_smoothing: float, smoothing_mode: str,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Validate, drop masked positions, and return (keep, log_probs, target_dist)."""
    scores = _check_logits(logits)
    labels = np.asarray(targets)
    if labels.shape != scores.shape[:-1]:
        raise ValueError("targets must have the shape of logits without the last axis")
    keep = _check_mask(mask, labels.shape)
    # Select first, so a nan or a filler label at a masked position is never used.
    rows = scores[keep]
    if not np.all(np.isfinite(rows)):
        raise ValueError("logits at counted positions must be finite")
    dist = smoothed_targets(
        labels[keep], scores.shape[-1], label_smoothing, smoothing_mode)
    return keep, _log_softmax(rows), dist


# ------------------------------------------------------------------- public API


def cross_entropy(
    logits: ArrayLike, targets: ArrayLike, mask: Optional[ArrayLike] = None,
    label_smoothing: float = 0.0, smoothing_mode: str = "all",
    reduction: str = "mean",
) -> Union[float, np.ndarray]:
    """Return the cross-entropy, in nats, between targets and softmax(logits).

    logits has shape (..., K) and targets has shape (...). A mask entry of 1
    counts the position and 0 leaves it out.
    "mean" averages over the counted positions, or returns 0.0 if there are none.
    "sum" adds the counted positions. "none" returns an array shaped like
    targets, with 0.0 at the positions left out.
    Raise ValueError for invalid arguments.
    """
    if reduction not in ("mean", "sum", "none"):
        raise ValueError("reduction must be 'mean', 'sum' or 'none'")
    keep, log_probs, dist = _prepare(
        logits, targets, mask, label_smoothing, smoothing_mode)
    losses = _weighted_nll(dist, log_probs)
    if reduction == "none":
        full = np.zeros(keep.shape, dtype=np.float64)
        full[keep] = losses
        return full
    with np.errstate(over="ignore"):
        total = float(losses.sum())
    if reduction == "sum" or not losses.size:
        return total
    if np.isinf(total):
        # The sum can overflow although the mean fits, so divide before adding.
        return float((losses / losses.size).sum())
    return total / losses.size


def mask_from_ignore_index(
    targets: ArrayLike, ignore_index: int = IGNORE_INDEX
) -> np.ndarray:
    """Return a boolean array that is False where targets equals ignore_index."""
    return np.asarray(targets) != ignore_index


def smoothed_targets(
    targets: ArrayLike, num_classes: int,
    label_smoothing: float = 0.0, smoothing_mode: str = "all",
) -> np.ndarray:
    """Return the target distributions, with shape targets.shape + (num_classes,).

    Mode "all" shares label_smoothing equally among all classes.
    Mode "others" shares it equally among the classes that are not the target.
    Raise ValueError for invalid arguments.
    """
    if num_classes < 1:
        raise ValueError("num_classes must be at least 1")
    if not 0.0 <= label_smoothing <= 1.0:  # this also rejects nan
        raise ValueError("label_smoothing must be between 0 and 1")
    if smoothing_mode not in ("all", "others"):
        raise ValueError("smoothing_mode must be 'all' or 'others'")
    labels = _check_targets(np.asarray(targets), num_classes)

    if smoothing_mode == "all":
        off_value = label_smoothing / num_classes
        on_value = 1.0 - label_smoothing + off_value
    else:
        if num_classes == 1 and label_smoothing > 0:
            raise ValueError("mode 'others' needs at least two classes")
        off_value = label_smoothing / max(num_classes - 1, 1)
        on_value = 1.0 - label_smoothing
    dist = np.full(labels.shape + (num_classes,), off_value, dtype=np.float64)
    np.put_along_axis(dist, labels[..., None], on_value, axis=-1)
    return dist


def entropy(probs: ArrayLike) -> np.ndarray:
    """Return the entropy, in nats, of each distribution on the last axis."""
    dist = _check_distributions(probs)
    logs = np.zeros_like(dist)
    np.log(dist, out=logs, where=dist > 0)
    return 0.0 - (dist * logs).sum(axis=-1)  # 0.0 - x never gives -0.0 here


def kl_divergence(target_probs: ArrayLike, logits: ArrayLike) -> np.ndarray:
    """Return KL(target_probs || softmax(logits)), in nats, for each position."""
    dist = _check_distributions(target_probs)
    scores = _check_logits(logits)
    if dist.shape != scores.shape:
        raise ValueError("target_probs and logits must have the same shape")
    if not np.all(np.isfinite(scores)):
        raise ValueError("logits must be finite")
    num_classes = scores.shape[-1]
    q = dist.reshape(-1, num_classes)
    log_q = np.zeros_like(q)
    np.log(q, out=log_q, where=q > 0)
    log_p = _log_softmax(scores.reshape(-1, num_classes))
    return _weighted_nll(q, log_p - log_q).reshape(scores.shape[:-1])


def cross_entropy_gradient(
    logits: ArrayLike, targets: ArrayLike, mask: Optional[ArrayLike] = None,
    label_smoothing: float = 0.0, smoothing_mode: str = "all",
) -> np.ndarray:
    """Return the gradient of the "mean" loss, with the same shape as logits.

    Positions left out by the mask have a gradient of zero.
    """
    keep, log_probs, dist = _prepare(
        logits, targets, mask, label_smoothing, smoothing_mode)
    grad = np.zeros(keep.shape + (dist.shape[-1],), dtype=np.float64)
    if len(dist):
        grad[keep] = (np.exp(log_probs) - dist) / len(dist)
    return grad
