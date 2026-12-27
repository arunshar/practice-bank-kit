"""Attention in NumPy: the standard form, multiple heads, bounded memory, and a softmax replacement.

Shape letters: B batch, H heads, L tokens, D model width, d = D / H head width.
Vectors are rows, so a projection is x @ W.
"""

from __future__ import annotations

import numpy as np


def _as_real_array(name: str, value: np.ndarray, min_ndim: int = 2) -> np.ndarray:
    """Return value as float64, or raise ValueError if it is empty, too flat, complex or not finite."""
    if np.iscomplexobj(value):  # The cast below would drop the imaginary part.
        raise ValueError(f"{name} must hold real numbers")
    try:
        array = np.asarray(value, dtype=np.float64)
    except TypeError as error:
        raise ValueError(f"{name} must be a numeric array") from error
    if array.ndim < min_ndim:
        raise ValueError(f"{name} needs at least {min_ndim} axes, got {array.ndim}")
    if array.size == 0:
        raise ValueError(f"{name} must not have an empty axis")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must hold finite numbers")
    return array


def _check_qkv(
    q: np.ndarray, k: np.ndarray, v: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Validate q (..., Lq, d), k (..., Lk, d) and v (..., Lk, dv)."""
    q, k, v = _as_real_array("q", q), _as_real_array("k", k), _as_real_array("v", v)
    if not q.shape[:-2] == k.shape[:-2] == v.shape[:-2]:
        raise ValueError("q, k and v must have the same leading axes")
    if q.shape[-1] != k.shape[-1]:
        raise ValueError("q and k must have the same width")
    if k.shape[-2] != v.shape[-2]:
        raise ValueError("k and v must have the same number of positions")
    return q, k, v


def _check_mask(mask: np.ndarray | None, shape: tuple[int, ...]) -> np.ndarray | None:
    """Return the mask as a read-only boolean view of the given score shape."""
    if mask is None:
        return None
    mask = np.asarray(mask)
    # A 0/1 integer mask and an additive 0/-inf mask look alike, so only booleans pass.
    if mask.dtype != np.bool_:
        raise ValueError("mask must be boolean, with True where attention is allowed")
    return np.broadcast_to(mask, shape)  # Raises ValueError when the shapes do not fit.


def _check_positive_int(name: str, value: int) -> int:
    """Raise ValueError unless value is a positive integer. bool does not count."""
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def _finite_result(output: np.ndarray) -> np.ndarray:
    """Return output, or raise ValueError when finite inputs produced an overflow."""
    if not np.isfinite(output).all():
        raise ValueError("the result is too large for a float")
    return output


def _scores(q: np.ndarray, k: np.ndarray, mask: np.ndarray | None) -> np.ndarray:
    """Return q k^T / sqrt(d), with -inf at the blocked pairs."""
    with np.errstate(over="ignore", invalid="ignore"):
        scores = q @ np.swapaxes(k, -1, -2) / np.sqrt(q.shape[-1])
    if not np.isfinite(scores).all():
        raise ValueError("a score is too large for a float")
    if mask is not None:
        scores = np.where(mask, scores, -np.inf)
    return scores


def attention(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, mask: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Return (output, weights) with shapes (..., Lq, dv) and (..., Lq, Lk).

    mask is boolean, broadcasts to (..., Lq, Lk), and is True where a query may
    use a key. A query with no allowed key gets zero weights and a zero output.
    """
    q, k, v = _check_qkv(q, k, v)
    mask = _check_mask(mask, (*q.shape[:-1], k.shape[-2]))
    scores = _scores(q, k, mask)                              # (..., Lq, Lk)

    # Stable softmax over keys: after the shift the largest exponent is 0.
    row_max = scores.max(axis=-1, keepdims=True)              # (..., Lq, 1)
    row_max = np.where(np.isfinite(row_max), row_max, 0.0)    # A row with no keys is all -inf.
    with np.errstate(over="ignore"):
        weights = np.exp(scores - row_max)
    total = weights.sum(axis=-1, keepdims=True)
    weights /= np.where(total > 0.0, total, 1.0)
    with np.errstate(over="ignore", invalid="ignore"):
        output = weights @ v                                  # (..., Lq, dv)
    return _finite_result(output), weights


def _split_heads(x: np.ndarray, num_heads: int) -> np.ndarray:
    """(B, L, D) -> (B, H, L, d)."""
    batch, length, width = x.shape
    # Reshape first and swap second. Reshaping straight to (B, H, L, d) mixes tokens.
    return x.reshape(batch, length, num_heads, width // num_heads).transpose(0, 2, 1, 3)


def multi_head_attention(
    x: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    w_o: np.ndarray,
    num_heads: int,
    mask: np.ndarray | None = None,
    context: np.ndarray | None = None,
) -> np.ndarray:
    """Return the multi-head output with shape (B, L, D) for x with shape (B, L, D).

    Each weight has shape (D, D) and multiplies on the right. Keys and values come
    from context, with shape (B, Lk, D), or from x when context is None. mask is
    boolean with shape (L, Lk) or (B, L, Lk), and True means allowed.
    """
    x = _as_real_array("x", x, min_ndim=3)
    context = x if context is None else _as_real_array("context", context, min_ndim=3)
    if x.ndim != 3 or context.ndim != 3:
        raise ValueError("x and context must have shape (B, L, D)")
    batch, length, width = x.shape
    if context.shape[0] != batch or context.shape[2] != width:
        raise ValueError("context must share B and D with x")
    num_heads = _check_positive_int("num_heads", num_heads)
    if width % num_heads != 0:
        raise ValueError("num_heads must divide D")
    projections = []
    for name, weight in (("w_q", w_q), ("w_k", w_k), ("w_v", w_v), ("w_o", w_o)):
        weight = _as_real_array(name, weight)
        if weight.shape != (width, width):
            raise ValueError(f"{name} must have shape (D, D)")
        projections.append(weight)
    w_q, w_k, w_v, w_o = projections
    if mask is not None:
        mask = np.asarray(mask)
        if mask.ndim not in (2, 3):
            raise ValueError("mask must have shape (L, Lk) or (B, L, Lk)")
        if mask.ndim == 3:
            mask = mask[:, None, :, :]                        # (B, 1, L, Lk), shared by heads

    with np.errstate(over="ignore", invalid="ignore"):        # Overflow raises ValueError below.
        q = _split_heads(x @ w_q, num_heads)                  # (B, H, L, d)
        k = _split_heads(context @ w_k, num_heads)            # (B, H, Lk, d)
        v = _split_heads(context @ w_v, num_heads)            # (B, H, Lk, d)
        heads, _ = attention(q, k, v, mask)                   # (B, H, L, d)
        joined = heads.transpose(0, 2, 1, 3).reshape(batch, length, width)
        output = joined @ w_o                                 # (B, L, D)
    return _finite_result(output)


def attention_bounded(
    q: np.ndarray,
    k: np.ndarray,
    v: np.ndarray,
    query_rows: int,
    key_rows: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """Return the same output as attention, with shape (..., Lq, dv).

    At any moment, hold scores for at most query_rows queries and key_rows keys
    per leading index.
    """
    q, k, v = _check_qkv(q, k, v)
    query_rows = _check_positive_int("query_rows", query_rows)
    key_rows = _check_positive_int("key_rows", key_rows)
    query_count, key_count = q.shape[-2], k.shape[-2]
    mask = _check_mask(mask, (*q.shape[:-1], key_count))
    output = np.empty((*q.shape[:-1], v.shape[-1]))

    for q_start in range(0, query_count, query_rows):
        q_part = slice(q_start, q_start + query_rows)
        q_block = q[..., q_part, :]
        # Running state per query row: largest score, sum of exponentials relative to
        # exp(peak), and the average of the values seen so far. An average stays inside
        # the range of the values, while a plain weighted sum could overflow.
        peak = np.full((*q_block.shape[:-1], 1), -np.inf)
        total = np.zeros_like(peak)
        average = np.zeros((*q_block.shape[:-1], v.shape[-1]))
        for k_start in range(0, key_count, key_rows):
            k_part = slice(k_start, k_start + key_rows)
            block_mask = None if mask is None else mask[..., q_part, k_part]
            scores = _scores(q_block, k[..., k_part, :], block_mask)
            new_peak = np.maximum(peak, scores.max(axis=-1, keepdims=True))
            shift = np.where(np.isfinite(new_peak), new_peak, 0.0)
            with np.errstate(over="ignore", invalid="ignore"):
                old_total = total * np.exp(peak - shift)      # 0 before the first allowed key
                exps = np.exp(scores - shift)
                total = old_total + exps.sum(axis=-1, keepdims=True)
                divisor = np.where(total > 0.0, total, 1.0)
                average = average * (old_total / divisor) + (exps / divisor) @ v[..., k_part, :]
            peak = new_peak
        output[..., q_part, :] = average
    return _finite_result(output)


def _positive_features(x: np.ndarray) -> np.ndarray:
    """phi(x) = elu(x) + 1, which is exp(x) for x <= 0 and x + 1 for x > 0."""
    return np.where(x > 0.0, x + 1.0, np.exp(np.minimum(x, 0.0)))


def softmax_free_attention(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, causal: bool = False
) -> np.ndarray:
    """Return the output of the softmax-free rule in question.md, with shape (..., Lq, dv).

    With causal=True, query i uses only keys 0 to i, and Lq must equal Lk.
    """
    q, k, v = _check_qkv(q, k, v)
    query_count, key_count = q.shape[-2], k.shape[-2]
    if causal and query_count != key_count:
        raise ValueError("a causal call needs as many queries as keys")
    phi_q, phi_k = _positive_features(q), _positive_features(k)

    with np.errstate(over="ignore", invalid="ignore"):        # Overflow raises ValueError below.
        numerator, denominator = _grouped_sums(phi_q, phi_k, v, causal)
    if not (denominator > 0.0).all():
        raise ValueError("the weights of a query are too small for a float")
    _finite_result(denominator)
    return _finite_result(numerator / denominator)


def _grouped_sums(
    phi_q: np.ndarray, phi_k: np.ndarray, v: np.ndarray, causal: bool
) -> tuple[np.ndarray, np.ndarray]:
    """Return the raw weighted sum (..., Lq, dv) and the raw weight sum (..., Lq, 1)."""
    if not causal:
        # Group as phi(Q) (phi(K)^T V), so that no (Lq, Lk) array appears.
        summary = np.swapaxes(phi_k, -1, -2) @ v              # (..., d, dv)
        key_sum = phi_k.sum(axis=-2)[..., None]               # (..., d, 1)
        numerator = phi_q @ summary                           # (..., Lq, dv)
        denominator = phi_q @ key_sum                         # (..., Lq, 1)
    else:
        # The same two sums, updated one token at a time like a recurrent state.
        summary = np.zeros((*phi_q.shape[:-2], phi_q.shape[-1], v.shape[-1]))
        key_sum = np.zeros((*phi_q.shape[:-2], phi_q.shape[-1], 1))
        numerator = np.empty((*phi_q.shape[:-1], v.shape[-1]))
        denominator = np.empty((*phi_q.shape[:-1], 1))
        for i in range(phi_k.shape[-2]):
            key_column = phi_k[..., i, :, None]               # (..., d, 1)
            summary += key_column * v[..., i, None, :]
            key_sum += key_column
            query_row = phi_q[..., i, None, :]                # (..., 1, d)
            numerator[..., i, :] = (query_row @ summary)[..., 0, :]
            denominator[..., i, :] = (query_row @ key_sum)[..., 0, :]
    return numerator, denominator
