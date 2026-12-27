"""Scaled dot-product attention, multi-head attention, a decoder block and cross-entropy in NumPy.

Everything is vectorized and numerically stable. Masks are boolean, and True marks a key that
the query may attend to. Losses are computed from raw logits and averaged over the batch.
Invalid shapes, labels, masks and non-finite values raise ValueError.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from numpy.typing import ArrayLike, NDArray

Array = NDArray[np.floating]
BoolArray = NDArray[np.bool_]


# ---------------------------------------------------------------- validation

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
    """Return the mask as an array, and reject every type except boolean."""
    array = np.asarray(mask)
    if array.dtype.kind != "b":
        raise ValueError("mask must be boolean, with True meaning 'may attend'")
    return array


# ---------------------------------------------------------------- attention

def softmax(scores: ArrayLike, mask: ArrayLike | None = None) -> Array:
    """Softmax over the last axis. Entries where mask is False are excluded."""
    scores = _as_real(scores, "scores")
    if mask is not None:
        allowed = np.broadcast_to(_as_mask(mask), scores.shape)
        scores = np.where(allowed, scores, -1e9)
    # Shift by the row maximum so that the largest exponent is 0.
    exp = np.exp(scores - scores.max(axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def attention_weights(Q: ArrayLike, K: ArrayLike, mask: ArrayLike | None = None) -> Array:
    """Return softmax(Q K^T / sqrt(d_k)) with shape [..., n, m]."""
    q, k = _as_real(Q, "Q"), _as_real(K, "K")
    if q.ndim < 2 or k.ndim < 2:
        raise ValueError("Q and K must have shape [..., seq_len, d_k]")
    if q.shape[:-2] != k.shape[:-2] or q.shape[-1] != k.shape[-1]:
        raise ValueError(f"Q {q.shape} and K {k.shape} must agree on the batch axes and on d_k")
    scores = np.matmul(q, k.swapaxes(-1, -2)) / math.sqrt(q.shape[-1])
    return softmax(scores, mask)


def self_attention(Q: ArrayLike, K: ArrayLike, V: ArrayLike, mask: ArrayLike | None = None) -> Array:
    """Scaled dot-product attention.

    Shapes: Q [..., n, d_k], K [..., m, d_k], V [..., m, d_v], result [..., n, d_v].
    The mask broadcasts to [..., n, m].
    """
    k, v = _as_real(K, "K"), _as_real(V, "V")
    if v.ndim < 2 or k.shape[:-1] != v.shape[:-1]:
        raise ValueError(f"K {k.shape} and V {v.shape} must agree on every axis except the last")
    return np.matmul(attention_weights(Q, k, mask), v)


# ---------------------------------------------------------------- binary cross-entropy

def sigmoid(logits: ArrayLike) -> Array:
    """Logistic function, evaluated with non-positive exponents only."""
    z = _as_real(logits, "logits")
    decay = np.exp(-np.abs(z))
    return np.where(z >= 0, 1.0, decay) / (1.0 + decay)


def _binary_inputs(logits: ArrayLike, labels: ArrayLike) -> tuple[Array, Array]:
    """Validate a [batch] pair of logits and 0/1 labels, and return both as float64."""
    z = _as_real(logits, "logits").astype(np.float64)
    y = np.asarray(labels)
    if z.ndim != 1 or y.shape != z.shape:
        raise ValueError("logits and labels must both have shape [batch]")
    if y.dtype.kind not in "biuf" or not np.isin(y, (0, 1)).all():
        raise ValueError("labels must contain only 0 and 1")
    return z, y.astype(np.float64)


def bce_per_sample(logits: ArrayLike, labels: ArrayLike) -> Array:
    """Per-sample loss max(z, 0) - z * y + log(1 + exp(-|z|))."""
    z, y = _binary_inputs(logits, labels)
    return np.maximum(z, 0.0) - z * y + np.log1p(np.exp(-np.abs(z)))


def binary_cross_entropy(logits: ArrayLike, labels: ArrayLike) -> float:
    """Mean binary cross-entropy over the batch."""
    return float(np.mean(bce_per_sample(logits, labels)))


def bce_gradient(logits: ArrayLike, labels: ArrayLike) -> Array:
    """Gradient of the mean loss with respect to the logits."""
    z, y = _binary_inputs(logits, labels)
    return (sigmoid(z) - y) / z.shape[0]


# ---------------------------------------------------------------- multi-class cross-entropy

def cross_entropy(logits: ArrayLike, labels: ArrayLike) -> float:
    """Mean of -log softmax(logits)[label] for logits [batch, classes] and integer labels [batch]."""
    z = _as_real(logits, "logits").astype(np.float64)
    y = np.asarray(labels)
    if z.ndim != 2 or y.shape != (z.shape[0],):
        raise ValueError("logits must be [batch, classes] and labels must be [batch]")
    if y.dtype.kind not in "iu" or y.min() < 0 or y.max() >= z.shape[1]:
        raise ValueError("labels must be integers in the range 0 to classes - 1")
    shifted = z - z.max(axis=1, keepdims=True)
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
    picked = np.take_along_axis(log_probs, y.astype(np.int64)[:, None], axis=1)
    return float(np.mean(0.0 - picked))


# ---------------------------------------------------------------- masks and multi-head attention

@lru_cache(maxsize=None)
def causal_mask(seq_len: int) -> BoolArray:
    """Lower-triangular [seq_len, seq_len] mask. Position i may attend to positions 0..i."""
    if seq_len < 1:
        raise ValueError("seq_len must be at least 1")
    return np.tril(np.ones((seq_len, seq_len), dtype=bool))


def padding_mask(lengths: ArrayLike, seq_len: int) -> BoolArray:
    """[batch, 1, seq_len] mask that is True for the first lengths[b] keys of sample b."""
    sizes = np.asarray(lengths)
    if sizes.ndim != 1 or sizes.dtype.kind not in "iu":
        raise ValueError("lengths must be a one-dimensional list of integers")
    if seq_len < 1 or np.any((sizes < 0) | (sizes > seq_len)):
        raise ValueError("lengths must be in the range 0 to seq_len")
    return np.arange(seq_len)[None, None, :] < sizes[:, None, None]


def split_heads(x: Array, num_heads: int) -> Array:
    """[batch, seq, d_model] -> [batch, heads, seq, d_head]."""
    batch, seq_len, d_model = x.shape
    if num_heads < 1 or d_model % num_heads:
        raise ValueError("num_heads must be positive and must divide d_model")
    return x.reshape(batch, seq_len, num_heads, d_model // num_heads).swapaxes(1, 2)


def merge_heads(x: Array) -> Array:
    """[batch, heads, seq, d_head] -> [batch, seq, d_model]."""
    batch, num_heads, seq_len, d_head = x.shape
    return x.swapaxes(1, 2).reshape(batch, seq_len, num_heads * d_head)


def multi_head_attention(
    x: ArrayLike,
    w_q: ArrayLike,
    w_k: ArrayLike,
    w_v: ArrayLike,
    w_o: ArrayLike,
    num_heads: int,
    mask: ArrayLike | None = None,
) -> Array:
    """Multi-head self-attention on x [batch, seq, d_model] with [d_model, d_model] projections.

    The mask broadcasts to [batch, seq, seq] and is shared by all heads.
    """
    x = _as_real(x, "x")
    if x.ndim != 3:
        raise ValueError("x must have shape [batch, seq, d_model]")
    d_model = x.shape[-1]
    w_q, w_k, w_v, w_o = (_as_real(w, "projection") for w in (w_q, w_k, w_v, w_o))
    if any(w.shape != (d_model, d_model) for w in (w_q, w_k, w_v, w_o)):
        raise ValueError("every projection must have shape [d_model, d_model]")
    if mask is not None:
        mask = _as_mask(mask)
        if mask.ndim > 3:
            raise ValueError("mask must broadcast to [batch, seq, seq]")
        if mask.ndim == 3:
            mask = mask[:, None]  # [batch, 1, seq, seq], so one mask serves every head
    q, k, v = (split_heads(x @ w, num_heads) for w in (w_q, w_k, w_v))
    return merge_heads(self_attention(q, k, v, mask)) @ w_o


# ---------------------------------------------------------------- decoder block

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
    """Seeded random weights, with LayerNorm at scale 1 and shift 0 and with zero biases."""
    if min(d_model, num_heads, d_ff) < 1 or d_model % num_heads:
        raise ValueError("sizes must be positive and num_heads must divide d_model")
    rng = np.random.default_rng(seed)

    def dense(rows: int, cols: int) -> Array:
        return rng.normal(0.0, 1.0 / math.sqrt(rows), size=(rows, cols))

    return DecoderParams(
        num_heads=num_heads,
        w_q=dense(d_model, d_model),
        w_k=dense(d_model, d_model),
        w_v=dense(d_model, d_model),
        w_o=dense(d_model, d_model),
        ffn_w1=dense(d_model, d_ff),
        ffn_b1=np.zeros(d_ff),
        ffn_w2=dense(d_ff, d_model),
        ffn_b2=np.zeros(d_model),
        norm1_scale=np.ones(d_model),
        norm1_shift=np.zeros(d_model),
        norm2_scale=np.ones(d_model),
        norm2_shift=np.zeros(d_model),
    )


def layer_norm(x: Array, scale: Array, shift: Array, eps: float = 1e-5) -> Array:
    """Normalize every token over its feature axis, then apply the learned scale and shift."""
    centered = x - x.mean(axis=-1, keepdims=True)
    variance = np.mean(centered**2, axis=-1, keepdims=True)
    return scale * centered / np.sqrt(variance + eps) + shift


def feed_forward(x: Array, p: DecoderParams) -> Array:
    """Position-wise two-layer network with ReLU."""
    hidden = np.maximum(x @ p.ffn_w1 + p.ffn_b1, 0.0)
    return hidden @ p.ffn_w2 + p.ffn_b2


def decoder_block(x: ArrayLike, p: DecoderParams, mask: ArrayLike | None = None) -> Array:
    """Pre-norm decoder block: x + attention(norm(x)), then x + feed_forward(norm(x)).

    The block is causal, so no output depends on a later token. An optional boolean mask, such
    as a padding mask, hides further keys.
    """
    x = _as_real(x, "x")
    if x.ndim != 3:
        raise ValueError("x must have shape [batch, seq, d_model]")
    allowed = causal_mask(x.shape[1]) if mask is None else _as_mask(mask)
    normed = layer_norm(x, p.norm1_scale, p.norm1_shift)
    x = x + multi_head_attention(normed, p.w_q, p.w_k, p.w_v, p.w_o, p.num_heads, allowed)
    return x + feed_forward(layer_norm(x, p.norm2_scale, p.norm2_shift), p)
