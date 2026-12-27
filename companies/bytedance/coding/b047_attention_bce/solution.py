"""b047: self-attention and cross-entropy from scratch, in NumPy.

This entry uses NumPy because the reported question accepts it. Conventions used by every function:

* A mask is boolean, and True means "this query may attend to this key".
* A hidden score becomes minus infinity, so its weight is exactly zero after the softmax.
* A query that may attend to nothing gets all-zero weights and an all-zero output row.
* Bad shapes, bad labels and non-finite inputs raise ValueError.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

Array = NDArray[np.floating]
BoolArray = NDArray[np.bool_]


# ---------------------------------------------------------------- input checks

def _as_real(values: ArrayLike, name: str) -> Array:
    """Return a finite, non-empty float array. Integers become float64, and float types are kept."""
    array = np.asarray(values)
    if array.dtype.kind in "iu":
        array = array.astype(np.float64)
    if array.dtype.kind != "f":
        raise ValueError(f"{name} must hold real numbers, not {array.dtype}")
    if array.size == 0:
        raise ValueError(f"{name} must not be empty")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite")
    return array


def _as_mask(mask: ArrayLike) -> BoolArray:
    """Accept only a boolean mask, because a 0 / -inf additive mask would silently flip its meaning."""
    array = np.asarray(mask)
    if array.dtype.kind != "b":
        raise ValueError("mask must be boolean, with True meaning 'may attend'")
    return array


# ---------------------------------------------------------------- base task 1: attention

def softmax(scores: ArrayLike, mask: ArrayLike | None = None) -> Array:
    """Softmax over the last axis. Entries where mask is False get weight zero."""
    scores = _as_real(scores, "scores")
    if mask is not None:
        allowed = np.broadcast_to(_as_mask(mask), scores.shape)
        scores = np.where(allowed, scores, -np.inf)

    # Subtracting the row maximum makes the largest exponent 0, so np.exp cannot overflow.
    top = scores.max(axis=-1, keepdims=True)
    # A fully hidden row has top = -inf, and (-inf) - (-inf) is NaN. Subtract 0 there instead.
    top = np.where(np.isfinite(top), top, 0.0)
    exp = np.exp(scores - top)
    total = exp.sum(axis=-1, keepdims=True)
    # total is at least 1 for a normal row and exactly 0 for a fully hidden row.
    return exp / np.where(total > 0, total, 1.0)


def attention_weights(Q: ArrayLike, K: ArrayLike, mask: ArrayLike | None = None) -> Array:
    """Return softmax(Q K^T / sqrt(d_k)) with shape [..., n, m]."""
    q, k = _as_real(Q, "Q"), _as_real(K, "K")
    if q.ndim < 2 or k.ndim < 2:
        raise ValueError("Q and K need at least two axes, [seq_len, d_k]")
    if q.shape[:-2] != k.shape[:-2]:
        raise ValueError("Q and K must have the same batch axes")
    if q.shape[-1] != k.shape[-1]:
        raise ValueError("Q and K must have the same d_k")
    d_k = q.shape[-1]
    # swapaxes touches only the last two axes. K.T would also reverse the batch axis.
    scores = q @ np.swapaxes(k, -1, -2) / math.sqrt(d_k)
    return softmax(scores, mask)


def self_attention(Q: ArrayLike, K: ArrayLike, V: ArrayLike, mask: ArrayLike | None = None) -> Array:
    """Scaled dot-product attention.

    Q is [..., n, d_k], K is [..., m, d_k] and V is [..., m, d_v]. The result is [..., n, d_v].
    The mask must broadcast to [..., n, m]. True means the query may attend to the key.
    """
    k, v = _as_real(K, "K"), _as_real(V, "V")
    if v.ndim < 2 or k.shape[:-1] != v.shape[:-1]:
        raise ValueError("K and V must have the same batch axes and the same number of rows")
    return attention_weights(Q, k, mask) @ v


# ---------------------------------------------------------------- base task 2: binary cross-entropy

def sigmoid(logits: ArrayLike) -> Array:
    """1 / (1 + exp(-z)), written so that no exponent is ever positive."""
    z = _as_real(logits, "logits")
    small = np.exp(-np.abs(z))  # always in [0, 1]
    # z >= 0 uses 1 / (1 + e^-z). z < 0 uses the equal form e^z / (1 + e^z).
    return np.where(z >= 0, 1.0, small) / (1.0 + small)


def _check_binary(logits: ArrayLike, labels: ArrayLike) -> tuple[Array, Array]:
    z = _as_real(logits, "logits").astype(np.float64)
    y = np.asarray(labels)
    if z.ndim != 1 or y.shape != z.shape:
        # [batch, 1] against [batch] would broadcast to [batch, batch] without this check.
        raise ValueError("logits and labels must both have shape [batch]")
    if y.dtype.kind not in "biuf" or not ((y == 0) | (y == 1)).all():
        raise ValueError("every label must be 0 or 1")
    return z, y.astype(np.float64)


def bce_per_sample(logits: ArrayLike, labels: ArrayLike) -> Array:
    """Loss of each sample: -[y log p + (1 - y) log(1 - p)] with p = sigmoid(z), in a stable form."""
    z, y = _check_binary(logits, labels)
    return np.maximum(z, 0.0) - z * y + np.log1p(np.exp(-np.abs(z)))


def binary_cross_entropy(logits: ArrayLike, labels: ArrayLike) -> float:
    """Mean binary cross-entropy over the batch, computed straight from the logits."""
    return float(bce_per_sample(logits, labels).mean())


def bce_gradient(logits: ArrayLike, labels: ArrayLike) -> Array:
    """Gradient of the batch mean with respect to each logit: (sigmoid(z) - y) / batch."""
    z, y = _check_binary(logits, labels)
    return (sigmoid(z) - y) / z.size


# ---------------------------------------------------------------- variant: multi-class cross-entropy

def cross_entropy(logits: ArrayLike, labels: ArrayLike) -> float:
    """Mean of -log softmax(logits)[label]. logits is [batch, classes] and labels holds class indices."""
    z = _as_real(logits, "logits").astype(np.float64)
    y = np.asarray(labels)
    if z.ndim != 2 or y.shape != z.shape[:1]:
        raise ValueError("logits must be [batch, classes] and labels must be [batch]")
    if y.dtype.kind not in "iu":
        raise ValueError("labels must be integer class indices")
    # A label of -1 would silently read the last class, so check both ends of the range.
    if (y < 0).any() or (y >= z.shape[1]).any():
        raise ValueError("every label must be in the range 0 to classes - 1")
    shifted = z - z.max(axis=1, keepdims=True)
    log_normalizer = np.log(np.exp(shifted).sum(axis=1))
    return float((log_normalizer - shifted[np.arange(y.size), y]).mean())


# ---------------------------------------------------------------- variant: masks and multi-head attention

def causal_mask(seq_len: int) -> BoolArray:
    """[seq_len, seq_len] mask in which position i may attend to positions 0..i, itself included."""
    if seq_len < 1:
        raise ValueError("seq_len must be at least 1")
    return np.tril(np.ones((seq_len, seq_len), dtype=bool))


def padding_mask(lengths: ArrayLike, seq_len: int) -> BoolArray:
    """[batch, 1, seq_len] mask that hides the keys at or after each sequence's real length."""
    sizes = np.asarray(lengths)
    if sizes.ndim != 1 or sizes.dtype.kind not in "iu":
        raise ValueError("lengths must be a list of integers")
    if seq_len < 1 or (sizes < 0).any() or (sizes > seq_len).any():
        raise ValueError("every length must be in the range 0 to seq_len")
    return (np.arange(seq_len) < sizes[:, None])[:, None, :]


def split_heads(x: Array, num_heads: int) -> Array:
    """[batch, seq, d_model] -> [batch, heads, seq, d_head]."""
    batch, seq_len, d_model = x.shape
    if num_heads < 1 or d_model % num_heads != 0:
        raise ValueError("num_heads must be positive and must divide d_model")
    # First cut the feature axis into heads. Then move the head axis in front of the sequence axis.
    return x.reshape(batch, seq_len, num_heads, d_model // num_heads).transpose(0, 2, 1, 3)


def merge_heads(x: Array) -> Array:
    """[batch, heads, seq, d_head] -> [batch, seq, d_model]. This is the inverse of split_heads."""
    batch, num_heads, seq_len, d_head = x.shape
    return x.transpose(0, 2, 1, 3).reshape(batch, seq_len, num_heads * d_head)


def multi_head_attention(
    x: ArrayLike,
    w_q: ArrayLike,
    w_k: ArrayLike,
    w_v: ArrayLike,
    w_o: ArrayLike,
    num_heads: int,
    mask: ArrayLike | None = None,
) -> Array:
    """Multi-head self-attention on x with shape [batch, seq, d_model].

    Each weight matrix is [d_model, d_model] and multiplies from the right (x @ W), with no bias.
    The mask broadcasts to [batch, seq, seq], and every head uses the same mask.
    """
    x = _as_real(x, "x")
    if x.ndim != 3:
        raise ValueError("x must have shape [batch, seq, d_model]")
    d_model = x.shape[-1]
    weights = [_as_real(w, "projection") for w in (w_q, w_k, w_v, w_o)]
    if any(w.shape != (d_model, d_model) for w in weights):
        raise ValueError("every projection must have shape [d_model, d_model]")
    if mask is not None:
        mask = _as_mask(mask)
        if mask.ndim > 3:
            raise ValueError("mask must broadcast to [batch, seq, seq]")
        if mask.ndim == 3:
            mask = mask[:, None, :, :]  # add the head axis, so the batch axis lines up
    q, k, v = (split_heads(x @ w, num_heads) for w in weights[:3])
    return merge_heads(self_attention(q, k, v, mask)) @ weights[3]


# ---------------------------------------------------------------- variant: Transformer decoder block

@dataclass(frozen=True)
class DecoderParams:
    """Weights of one decoder-only block with d_model features and d_ff hidden units."""

    num_heads: int
    w_q: Array  # the four projections are [d_model, d_model]
    w_k: Array
    w_v: Array
    w_o: Array
    ffn_w1: Array  # [d_model, d_ff]
    ffn_b1: Array  # [d_ff]
    ffn_w2: Array  # [d_ff, d_model]
    ffn_b2: Array  # [d_model]
    norm1_scale: Array  # the four LayerNorm vectors are [d_model]
    norm1_shift: Array
    norm2_scale: Array
    norm2_shift: Array


def init_decoder(d_model: int, num_heads: int, d_ff: int, seed: int = 0) -> DecoderParams:
    """Seeded random weights. LayerNorm starts as scale 1 and shift 0, and biases start at 0."""
    if min(d_model, num_heads, d_ff) < 1 or d_model % num_heads != 0:
        raise ValueError("sizes must be positive and num_heads must divide d_model")
    rng = np.random.default_rng(seed)

    def dense(rows: int, cols: int) -> Array:
        return rng.normal(0.0, 1.0 / math.sqrt(rows), size=(rows, cols))

    return DecoderParams(
        num_heads,
        dense(d_model, d_model), dense(d_model, d_model), dense(d_model, d_model), dense(d_model, d_model),
        dense(d_model, d_ff), np.zeros(d_ff), dense(d_ff, d_model), np.zeros(d_model),
        np.ones(d_model), np.zeros(d_model), np.ones(d_model), np.zeros(d_model),
    )


def layer_norm(x: Array, scale: Array, shift: Array, eps: float = 1e-5) -> Array:
    """Normalize each token over its own features. No statistic crosses tokens or samples."""
    mean = x.mean(axis=-1, keepdims=True)
    variance = x.var(axis=-1, keepdims=True)
    return scale * (x - mean) / np.sqrt(variance + eps) + shift


def feed_forward(x: Array, p: DecoderParams) -> Array:
    """Position-wise two-layer network with ReLU. It treats every token on its own."""
    return np.maximum(x @ p.ffn_w1 + p.ffn_b1, 0.0) @ p.ffn_w2 + p.ffn_b2


def decoder_block(x: ArrayLike, p: DecoderParams, mask: ArrayLike | None = None) -> Array:
    """Pre-norm decoder-only block: masked self-attention, then the feed-forward network.

    The causal mask is built in. An extra mask, such as a padding mask, is combined with it.
    """
    x = _as_real(x, "x")
    if x.ndim != 3:
        raise ValueError("x must have shape [batch, seq, d_model]")
    allowed = causal_mask(x.shape[1])
    if mask is not None:
        allowed = allowed & _as_mask(mask)  # both rules must allow the pair
    normed = layer_norm(x, p.norm1_scale, p.norm1_shift)
    x = x + multi_head_attention(normed, p.w_q, p.w_k, p.w_v, p.w_o, p.num_heads, allowed)
    return x + feed_forward(layer_norm(x, p.norm2_scale, p.norm2_shift), p)
