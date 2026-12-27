"""w035: scaled dot-product attention and a small transformer block in NumPy."""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np

Array = np.ndarray


def _real_array(name: str, x: object, min_ndim: int) -> Array:
    """Return x as a float64 array, or raise ValueError when it is not usable."""
    a = np.asarray(x, dtype=np.float64)
    if a.ndim < min_ndim or a.size == 0:
        raise ValueError(f"{name} needs at least {min_ndim} axes and no empty axis")
    if not np.isfinite(a).all():
        raise ValueError(f"{name} holds NaN or infinity")
    return a


def _bool_mask(mask: object, shape: tuple[int, ...]) -> Array:
    """Return mask broadcast to shape. Integer and float masks are refused."""
    m = np.asarray(mask)
    if m.dtype != np.bool_:
        raise ValueError("mask must be boolean, with True meaning that the pair may attend")
    return np.broadcast_to(m, shape)  # raises ValueError when the shapes do not fit


def _count(name: str, n: object) -> int:
    """Return n as an int of at least 1. A bool is refused."""
    if isinstance(n, (bool, np.bool_)) or not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError(f"{name} must be an integer of at least 1")
    return int(n)


def softmax(scores: object, mask: object = None) -> Array:
    """Return weights over the last axis of scores, in an array of the same shape.

    Each row of weights sums to 1. Entries where the boolean mask is False get
    weight 0, and a row with no True entry is all zeros.
    """
    s = _real_array("scores", scores, 1)
    if mask is not None:
        s = np.where(_bool_mask(mask, s.shape), s, -np.inf)
    top = s.max(axis=-1, keepdims=True)
    # A fully masked row has top = -inf, and -inf - (-inf) would be NaN.
    top = np.where(np.isfinite(top), top, 0.0)
    with np.errstate(over="ignore", under="ignore"):
        e = np.exp(s - top)  # the largest exponent is 0, so exp cannot overflow
    total = e.sum(axis=-1, keepdims=True)
    return e / np.where(total > 0, total, 1.0)


def _check_qkv(query: object, key: object, value: object) -> tuple[Array, Array, Array]:
    q = _real_array("query", query, 2)
    k = _real_array("key", key, 2)
    v = _real_array("value", value, 2)
    if not q.shape[:-2] == k.shape[:-2] == v.shape[:-2]:
        raise ValueError("query, key and value need the same leading axes")
    if q.shape[-1] != k.shape[-1]:
        raise ValueError("query and key need the same number of features")
    if k.shape[-2] != v.shape[-2]:
        raise ValueError("key and value need the same number of rows")
    return q, k, v


def attention(query: object, key: object, value: object, mask: object = None) -> tuple[Array, Array]:
    """Return (output, weights) of scaled dot-product attention.

    query is (..., q, d), key is (..., k, d) and value is (..., k, v).
    output is (..., q, v) and weights is (..., q, k). mask is boolean and
    broadcastable to the shape of weights. True means that the pair may attend.
    """
    q, k, v = _check_qkv(query, key, value)
    scores = q @ np.swapaxes(k, -1, -2) / np.sqrt(q.shape[-1])
    weights = softmax(scores, mask)
    return weights @ v, weights


def attention_second_way(
    query: object, key: object, value: object, mask: object = None
) -> tuple[Array, Array]:
    """Return the same pair as attention, computed with different array operations."""
    q, k, v = _check_qkv(query, key, value)
    scores = np.einsum("...qd,...kd->...qk", q, k) / np.sqrt(q.shape[-1])
    weights = softmax(scores, mask)
    return np.einsum("...qk,...kv->...qv", weights, v), weights


def causal_mask(length: int) -> Array:
    """Return the (length, length) boolean mask that lets row i attend to columns 0 to i."""
    n = _count("length", length)
    return np.tril(np.ones((n, n), dtype=bool))


def padding_mask(lengths: object, max_length: int) -> Array:
    """Return a (batch, 1, max_length) boolean mask that is True on real tokens.

    lengths holds one integer from 0 to max_length per sequence. Real tokens
    come first in a sequence, and padding follows them.
    """
    n = _count("max_length", max_length)
    a = np.asarray(lengths)
    if a.ndim != 1 or a.size == 0 or not np.issubdtype(a.dtype, np.integer):
        raise ValueError("lengths must be a non-empty 1-D list of integers")
    if (a < 0).any() or (a > n).any():
        raise ValueError("each length must be from 0 to max_length")
    return (np.arange(n) < a[:, None])[:, None, :]


def _param(params: Mapping[str, object], name: str, shape: tuple[int, ...]) -> Array:
    """Fetch one parameter and check its shape."""
    if name not in params:
        raise ValueError(f"missing parameter {name}")
    p = _real_array(name, params[name], len(shape))
    if p.shape != shape:
        raise ValueError(f"{name} has shape {p.shape}, expected {shape}")
    return p


def _split_heads(x: Array, heads: int) -> Array:
    """(..., t, d) becomes (..., heads, t, d / heads)."""
    return np.swapaxes(x.reshape(*x.shape[:-1], heads, x.shape[-1] // heads), -2, -3)


def multi_head_attention(
    x: object,
    params: Mapping[str, object],
    num_heads: int,
    mask: object = None,
    context: object = None,
) -> tuple[Array, Array]:
    """Return (output, weights) of attention with num_heads heads.

    x is (..., t, d). Queries come from x. Keys and values come from context,
    which is (..., s, d), or from x when context is None. params holds the
    (d, d) matrices "w_q", "w_k", "w_v" and "w_o", each applied as rows @ matrix.
    output is (..., t, d) and weights is (..., num_heads, t, s). mask is boolean,
    broadcastable to (..., t, s), and every head uses it.
    """
    a = _real_array("x", x, 2)
    c = a if context is None else _real_array("context", context, 2)
    d = a.shape[-1]
    if c.shape[:-2] != a.shape[:-2] or c.shape[-1] != d:
        raise ValueError("context must match x on every axis except the token axis")
    heads = _count("num_heads", num_heads)
    if d % heads:
        raise ValueError("num_heads must divide the number of features")
    w_q, w_k, w_v, w_o = (_param(params, n, (d, d)) for n in ("w_q", "w_k", "w_v", "w_o"))

    if mask is not None:
        # Fit the mask to (..., t, s) first, then add the head axis. Broadcasting
        # a (batch, t, s) mask directly would line its batch axis up with heads.
        mask = _bool_mask(mask, (*a.shape[:-1], c.shape[-2]))[..., None, :, :]

    out, weights = attention(
        _split_heads(a @ w_q, heads), _split_heads(c @ w_k, heads), _split_heads(c @ w_v, heads), mask
    )
    # Move the head axis next to the features before the reshape joins them.
    joined = np.swapaxes(out, -2, -3).reshape(a.shape)
    return joined @ w_o, weights


def layer_norm(x: object, scale: object, shift: object, eps: float = 1e-5) -> Array:
    """Return x normalized over its last axis, then times scale, plus shift.

    The variance divides by d, and eps is added to it before the square root.
    scale and shift have shape (d,).
    """
    a = _real_array("x", x, 1)
    if not (np.isfinite(eps) and eps > 0):
        raise ValueError("eps must be a positive number")
    p = {"scale": scale, "shift": shift}
    g, b = _param(p, "scale", a.shape[-1:]), _param(p, "shift", a.shape[-1:])
    centered = a - a.mean(axis=-1, keepdims=True)
    var = (centered**2).mean(axis=-1, keepdims=True)
    return centered / np.sqrt(var + eps) * g + b


def feed_forward(x: object, params: Mapping[str, object]) -> Array:
    """Return max(0, x @ ff_in + ff_in_bias) @ ff_out + ff_out_bias.

    x is (..., d), "ff_in" is (d, f), "ff_in_bias" is (f,), "ff_out" is (f, d)
    and "ff_out_bias" is (d,). The hidden size f is read from "ff_in".
    """
    a = _real_array("x", x, 1)
    d = a.shape[-1]
    if "ff_in" not in params:
        raise ValueError("missing parameter ff_in")
    f = _real_array("ff_in", params["ff_in"], 2).shape[-1]
    hidden = a @ _param(params, "ff_in", (d, f)) + _param(params, "ff_in_bias", (f,))
    return np.maximum(hidden, 0.0) @ _param(params, "ff_out", (f, d)) + _param(params, "ff_out_bias", (d,))


def transformer_block(
    x: object,
    params: Mapping[str, object],
    num_heads: int,
    mask: object = None,
    norm_first: bool = True,
) -> Array:
    """Return the output of one self-attention block, in the shape of x.

    With norm_first, y = x + attend(norm1(x)) and the result is
    y + feed_forward(norm2(y)). Without it, y = norm1(x + attend(x)) and the
    result is norm2(y + feed_forward(y)). params holds the names that
    multi_head_attention and feed_forward use, plus "norm1_scale", "norm1_shift",
    "norm2_scale" and "norm2_shift", each of shape (d,).
    """
    a = _real_array("x", x, 2)
    d = a.shape[-1]
    s1, b1, s2, b2 = (
        _param(params, n, (d,)) for n in ("norm1_scale", "norm1_shift", "norm2_scale", "norm2_shift")
    )
    if norm_first:
        y = a + multi_head_attention(layer_norm(a, s1, b1), params, num_heads, mask)[0]
        return y + feed_forward(layer_norm(y, s2, b2), params)
    y = layer_norm(a + multi_head_attention(a, params, num_heads, mask)[0], s1, b1)
    return layer_norm(y + feed_forward(y, params), s2, b2)
