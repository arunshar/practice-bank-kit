"""a048: GRPO reward exercise in NumPy.

Shapes: B prompts, G completions per prompt, T token positions.
Every mask holds only 0/1 or False/True, and 1 marks a real position.
"""

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]


# ---------------------------------------------------------------- input checks
def _as_mask(mask: ArrayLike, shape: tuple[int, ...], name: str) -> BoolArray:
    """Return the mask as booleans, or raise ValueError."""
    array = np.asarray(mask)
    if array.shape != shape:
        raise ValueError(f"{name} must have shape {shape}, got {array.shape}")
    # A value such as 2 or -1 would silently count as True after a cast.
    if array.dtype != np.bool_ and not np.isin(array, (0, 1)).all():
        raise ValueError(f"{name} may hold only 0 and 1")
    return array.astype(bool)


def _as_floats(values: ArrayLike, ndim: int, name: str) -> FloatArray:
    """Return a float64 array with the given number of axes, or raise ValueError."""
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != ndim:
        raise ValueError(f"{name} must have {ndim} axes, got {array.ndim}")
    return array


def _masked(values: FloatArray, mask: BoolArray, name: str) -> FloatArray:
    """Copy values, write 0 where the mask is off, and reject NaN or inf elsewhere.

    np.where matters here. values * mask would keep NaN, because NaN * 0 is NaN.
    """
    kept = np.where(mask, values, 0.0)
    if not np.isfinite(kept).all():
        raise ValueError(f"{name} must be finite at every used position")
    return kept


def _check_epsilon(epsilon: float) -> None:
    if not (np.isfinite(epsilon) and epsilon > 0):
        raise ValueError("epsilon must be a positive finite number")


def _check_group_axis(shape: tuple[int, ...]) -> None:
    if shape[1] == 0:
        raise ValueError("each prompt needs at least one completion")


# --------------------------------------------------------------- shared math
def _standardize(
    values: FloatArray, mask: BoolArray, axes: tuple[int, ...], epsilon: float
) -> FloatArray:
    """Subtract the mean and divide by (population std + epsilon) over axes.

    Only positions with mask on count, and all others come back as 0.
    """
    count = np.maximum(mask.sum(axis=axes, keepdims=True), 1)  # 1 avoids 0/0
    mean = np.where(mask, values, 0.0).sum(axis=axes, keepdims=True) / count
    centered = np.where(mask, values - mean, 0.0)
    std = np.sqrt((centered**2).sum(axis=axes, keepdims=True) / count)
    # Rounding can leave a tiny nonzero std in a constant group of large
    # values, and that would turn noise into an advantage near 1.
    low = np.where(mask, values, np.inf).min(axis=axes, keepdims=True, initial=np.inf)
    high = np.where(mask, values, -np.inf).max(axis=axes, keepdims=True, initial=-np.inf)
    return np.where(low < high, centered / (std + epsilon), 0.0)


def _masked_mean(values: FloatArray, mask: BoolArray, empty_value: float) -> FloatArray:
    """Mean over the last axis. A row with no valid position gets empty_value."""
    count = mask.sum(axis=-1)
    mean = values.sum(axis=-1) / np.maximum(count, 1)
    return np.where(count > 0, mean, empty_value)


# ------------------------------------------------------------- base problem
def aggregate_scores(
    scores: ArrayLike,
    mask: ArrayLike,
    reduction: str = "sum",
    empty_value: float = 0.0,
) -> FloatArray:
    """Return one reward per completion, with shape [B, G].

    scores and mask have shape [B, G, T]. reduction is "sum" or "mean" over the
    valid positions. A completion with no valid position gets empty_value.
    Raise ValueError on a bad shape, mask, reduction or non-finite valid score.
    """
    values = _as_floats(scores, 3, "scores")
    valid = _as_mask(mask, values.shape, "mask")
    values = _masked(values, valid, "scores")
    if not np.isfinite(empty_value):
        raise ValueError("empty_value must be finite")
    if reduction == "sum":
        return np.where(valid.any(axis=-1), values.sum(axis=-1), empty_value)
    if reduction == "mean":
        return _masked_mean(values, valid, empty_value)
    raise ValueError('reduction must be "sum" or "mean"')


def group_advantages(rewards: ArrayLike, epsilon: float = 1e-8) -> FloatArray:
    """Return (r - mean) / (std + epsilon) per prompt, with shape [B, G].

    rewards has shape [B, G]. The mean and the population standard deviation
    belong to one prompt. A prompt whose rewards are all equal gets exact zeros.
    Raise ValueError on a bad shape, G = 0, a non-finite reward or epsilon <= 0.
    """
    values = _as_floats(rewards, 2, "rewards")
    _check_epsilon(epsilon)
    _check_group_axis(values.shape)
    everything = np.ones(values.shape, dtype=bool)
    values = _masked(values, everything, "rewards")
    return _standardize(values, everything, (1,), epsilon)


def process_advantages(
    step_rewards: ArrayLike,
    step_end: ArrayLike,
    mask: ArrayLike,
    epsilon: float = 1e-8,
) -> FloatArray:
    """Return one advantage per token, with shape [B, G, T].

    All inputs have shape [B, G, T]. step_rewards is read only where step_end
    is on. Those rewards are normalized with the mean and the population
    standard deviation of every step of the same prompt. A valid token gets the
    total of the normalized rewards at its own position and later ones in its
    completion. Padding gets 0. Raise ValueError on a bad shape or mask, G = 0,
    a step end on padding, a non-finite step reward or epsilon <= 0.
    """
    values = _as_floats(step_rewards, 3, "step_rewards")
    _check_epsilon(epsilon)
    _check_group_axis(values.shape)
    ends = _as_mask(step_end, values.shape, "step_end")
    valid = _as_mask(mask, values.shape, "mask")
    if (ends & ~valid).any():
        raise ValueError("a step cannot end on a padded position")
    values = _masked(values, ends, "step_rewards")
    normalized = _standardize(values, ends, (1, 2), epsilon)
    # Suffix sum: reverse, take the running sum, reverse back.
    to_go = np.cumsum(normalized[..., ::-1], axis=-1)[..., ::-1]
    return np.where(valid, to_go, 0.0)


def shape_rewards(
    rewards: ArrayLike,
    potentials: ArrayLike,
    mask: ArrayLike,
    gamma: float = 1.0,
) -> FloatArray:
    """Return r + gamma * next_potential - potential per token, shape [B, G, T].

    All inputs have shape [B, G, T]. potentials[b, g, t] scores the text before
    token t. next_potential belongs to the next valid token of the completion,
    and it is 0 after the last one. Padding gets 0. Raise ValueError on a bad
    shape or mask, a non-finite used value, or gamma outside [0, 1].
    """
    values = _as_floats(rewards, 3, "rewards")
    phi = _as_floats(potentials, 3, "potentials")
    if phi.shape != values.shape:
        raise ValueError("rewards and potentials must have the same shape")
    if not 0 <= gamma <= 1:
        raise ValueError("gamma must be between 0 and 1")
    valid = _as_mask(mask, values.shape, "mask")
    values = _masked(values, valid, "rewards")
    phi = _masked(phi, valid, "potentials")

    shaped = np.zeros_like(values)
    next_phi = np.zeros(values.shape[:2])  # the final state has potential 0
    for t in range(values.shape[2] - 1, -1, -1):
        now = valid[..., t]
        step = values[..., t] + gamma * next_phi - phi[..., t]
        shaped[..., t] = np.where(now, step, 0.0)
        next_phi = np.where(now, phi[..., t], next_phi)  # skip masked gaps
    return shaped


# ------------------------------------------------------------------ variants
def group_advantages_flat(
    rewards: ArrayLike, prompt_ids: ArrayLike, epsilon: float = 1e-8
) -> FloatArray:
    """Return the per-prompt advantage of each completion, with shape [N].

    rewards and prompt_ids have shape [N]. Completions with equal ids share a
    prompt. The ids are integers in any order, and group sizes may differ.
    Raise ValueError on a bad shape, a non-integer id, a non-finite reward or
    epsilon <= 0.
    """
    values = _as_floats(rewards, 1, "rewards")
    ids = np.asarray(prompt_ids)
    _check_epsilon(epsilon)
    if ids.shape != values.shape:
        raise ValueError("rewards and prompt_ids must have the same length")
    if ids.size and not np.issubdtype(ids.dtype, np.integer):
        raise ValueError("prompt_ids must be integers")
    if not np.isfinite(values).all():
        raise ValueError("rewards must be finite")
    if values.size == 0:
        return np.zeros(0)

    # Ids become 0..K-1, so a negative or huge id never acts as an index.
    _, group = np.unique(ids, return_inverse=True)
    count = np.bincount(group)
    mean = np.bincount(group, weights=values) / count
    centered = values - mean[group]
    std = np.sqrt(np.bincount(group, weights=centered**2) / count)
    low = np.full(count.size, np.inf)
    high = np.full(count.size, -np.inf)
    np.minimum.at(low, group, values)
    np.maximum.at(high, group, values)
    return np.where((low < high)[group], centered / (std[group] + epsilon), 0.0)


def combine_rewards(components: ArrayLike, weights: ArrayLike) -> FloatArray:
    """Return the weighted sum of K reward terms, with shape [B, G].

    components has shape [K, B, G] and weights has shape [K]. A weight may be
    negative. Raise ValueError on a bad shape, K = 0 or a non-finite value.
    """
    parts = _as_floats(components, 3, "components")
    scale = _as_floats(weights, 1, "weights")
    if parts.shape[0] == 0 or scale.shape[0] != parts.shape[0]:
        raise ValueError("weights needs one entry per component, and at least one")
    if not (np.isfinite(parts).all() and np.isfinite(scale).all()):
        raise ValueError("components and weights must be finite")
    return np.einsum("k,kbg->bg", scale, parts)


def spread_to_tokens(advantages: ArrayLike, mask: ArrayLike) -> FloatArray:
    """Return shape [B, G, T] with each completion's value on its valid tokens.

    advantages has shape [B, G] and mask has shape [B, G, T]. Padding gets 0.
    Raise ValueError on a bad shape or mask, or on a non-finite advantage.
    """
    values = _as_floats(advantages, 2, "advantages")
    raw = np.asarray(mask)
    if raw.ndim != 3:
        raise ValueError("mask must have 3 axes")
    valid = _as_mask(raw, values.shape + raw.shape[-1:], "mask")
    if not np.isfinite(values).all():
        raise ValueError("advantages must be finite")
    return np.where(valid, values[..., None], 0.0)


def grpo_loss(
    logp_new: ArrayLike,
    logp_old: ArrayLike,
    advantages: ArrayLike,
    mask: ArrayLike,
    clip: float = 0.2,
    logp_ref: ArrayLike | None = None,
    kl_weight: float = 0.0,
) -> float:
    """Return the scalar GRPO loss to minimize.

    The log-probabilities and mask have shape [B, G, T]. advantages has shape
    [B, G] or [B, G, T]. With ratio = exp(new - old), a valid token scores
    min(ratio * A, clipped_ratio * A) - kl_weight * kl, where clipped_ratio is
    held in [1 - clip, 1 + clip] and kl = exp(ref - new) - (ref - new) - 1.
    Average over the valid tokens of a completion, then over all completions,
    and negate. A completion with no valid token scores 0 and still counts.
    Raise ValueError on bad shapes, an empty batch, a non-finite used value,
    clip outside (0, 1), kl_weight < 0, or kl_weight > 0 without logp_ref.
    """
    new = _as_floats(logp_new, 3, "logp_new")
    old = _as_floats(logp_old, 3, "logp_old")
    if old.shape != new.shape:
        raise ValueError("logp_new and logp_old must have the same shape")
    if new.shape[0] == 0 or new.shape[1] == 0:
        raise ValueError("the batch needs at least one completion")
    if not 0 < clip < 1:
        raise ValueError("clip must be strictly between 0 and 1")
    if not (np.isfinite(kl_weight) and kl_weight >= 0):
        raise ValueError("kl_weight must be 0 or more")
    valid = _as_mask(mask, new.shape, "mask")
    new = _masked(new, valid, "logp_new")
    old = _masked(old, valid, "logp_old")

    signal = np.asarray(advantages, dtype=np.float64)
    if signal.ndim == 2:
        signal = spread_to_tokens(signal, valid)
    if signal.shape != new.shape:
        raise ValueError("advantages must have shape [B, G] or [B, G, T]")
    signal = _masked(signal, valid, "advantages")

    with np.errstate(over="ignore"):  # a huge ratio may become inf
        ratio = np.exp(new - old)
    # This equals min(ratio * A, clipped_ratio * A). A >= 0 needs only the upper
    # limit and A < 0 only the lower one, so inf * 0 = NaN cannot occur.
    score = signal * np.where(
        signal >= 0, np.minimum(ratio, 1 + clip), np.maximum(ratio, 1 - clip)
    )
    if kl_weight > 0:
        if logp_ref is None:
            raise ValueError("kl_weight > 0 needs logp_ref")
        ref = _as_floats(logp_ref, 3, "logp_ref")
        if ref.shape != new.shape:
            raise ValueError("logp_ref must have the same shape as logp_new")
        gap = _masked(ref, valid, "logp_ref") - new
        score = score - kl_weight * (np.exp(gap) - gap - 1.0)
    return float(-_masked_mean(np.where(valid, score, 0.0), valid, 0.0).mean())
