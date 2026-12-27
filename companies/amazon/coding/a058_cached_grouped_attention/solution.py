"""a058: multi-head and grouped-query attention with a KV cache, in NumPy.

Shapes: B sequences, T new tokens, P cached tokens, S = P + T tokens in all,
Hq query heads, Hkv key/value heads, D numbers per head, E numbers per token.
"""

import math

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]


# ---------------------------------------------------------------- input checks
def _as_floats(values: ArrayLike, ndim: int, name: str) -> FloatArray:
    """Return a finite float64 array with ndim axes, or raise ValueError."""
    array = np.asarray(values)
    # Kinds: b = bool, u = unsigned, i = signed, f = float. A direct cast would
    # accept text such as "3" and drop the imaginary part of a complex number.
    if array.dtype.kind not in "buif":
        raise ValueError(f"{name} must hold real numbers in a regular array")
    array = array.astype(np.float64, copy=False)
    if array.ndim != ndim:
        raise ValueError(f"{name} must have {ndim} axes, got {array.ndim}")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must hold only finite numbers")
    return array


def _check_count(value: int, name: str) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _check_new(
    q: ArrayLike, k_new: ArrayLike, v_new: ArrayLike
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Check the arrays of the new tokens and return them as float64."""
    q = _as_floats(q, 4, "q")
    k_new = _as_floats(k_new, 4, "k_new")
    v_new = _as_floats(v_new, 4, "v_new")
    if 0 in q.shape or 0 in k_new.shape:
        raise ValueError("B, T, Hq, Hkv and D must all be at least 1")
    if v_new.shape != k_new.shape:
        raise ValueError("k_new and v_new must have the same shape")
    if k_new.shape[:2] != q.shape[:2] or k_new.shape[3] != q.shape[3]:
        raise ValueError("q and k_new must agree on B, T and D")
    if q.shape[2] % k_new.shape[2] != 0:
        raise ValueError("the number of query heads must be a multiple of the KV heads")
    return q, k_new, v_new


def _join_past(
    k_new: FloatArray,
    v_new: FloatArray,
    past_k: ArrayLike | None,
    past_v: ArrayLike | None,
) -> tuple[FloatArray, FloatArray]:
    """Return fresh arrays that hold the past tokens followed by the new ones."""
    if (past_k is None) != (past_v is None):
        raise ValueError("past_k and past_v must both be given or both be None")
    if past_k is None:
        # Copy, so that a caller who edits k_new later does not edit the cache.
        return k_new.copy(), v_new.copy()
    past_k = _as_floats(past_k, 4, "past_k")
    past_v = _as_floats(past_v, 4, "past_v")
    batch, _, kv_heads, dim = k_new.shape
    if past_k.shape != past_v.shape:
        raise ValueError("past_k and past_v must have the same shape")
    if past_k.shape[0] != batch or past_k.shape[2:] != (kv_heads, dim):
        raise ValueError("the cache must agree with k_new on B, Hkv and D")
    return (
        np.concatenate([past_k, k_new], axis=1),
        np.concatenate([past_v, v_new], axis=1),
    )


# --------------------------------------------------------------- shared math
def _masked_softmax(scores: FloatArray, visible: BoolArray) -> FloatArray:
    """Softmax over the last axis, using only the visible entries.

    A row with no visible entry gets all-zero weights.
    """
    hidden_out = np.where(visible, scores, -np.inf)
    peak = hidden_out.max(axis=-1, keepdims=True)
    # A fully hidden row has peak -inf, and -inf - (-inf) would be NaN.
    peak = np.where(np.isfinite(peak), peak, 0.0)
    # The largest exponent is now 0, so exp cannot overflow.
    weights = np.exp(hidden_out - peak)
    total = weights.sum(axis=-1, keepdims=True)
    return weights / np.where(total == 0.0, 1.0, total)


def _attend(
    q: FloatArray,
    all_k: FloatArray,
    all_v: FloatArray,
    key_valid: BoolArray | None = None,
) -> FloatArray:
    """Attend from the last T positions to all S positions. Return [B, T, Hq, D]."""
    batch, new_tokens, query_heads, dim = q.shape
    total_tokens, kv_heads = all_k.shape[1], all_k.shape[2]
    past = total_tokens - new_tokens
    group = query_heads // kv_heads

    # Split the head axis into (KV head, member). Head h lands in row h // group.
    # The axes become [B, Hkv, group, T, D].
    grouped_q = q.reshape(batch, new_tokens, kv_heads, group, dim)
    grouped_q = grouped_q.transpose(0, 2, 3, 1, 4)

    # The axis of length 1 broadcasts over the group, so no key is copied per query head.
    keys_t = all_k.transpose(0, 2, 3, 1)[:, :, None]  # [B, Hkv, 1, D, S]
    values = all_v.transpose(0, 2, 1, 3)[:, :, None]  # [B, Hkv, 1, S, D]
    scores = grouped_q @ keys_t / math.sqrt(dim)  # [B, Hkv, group, T, S]

    # New token t sits at absolute position past + t.
    positions = past + np.arange(new_tokens)
    visible = np.arange(total_tokens)[None, :] <= positions[:, None]  # [T, S]
    if key_valid is not None:
        visible = visible & key_valid[:, None, None, None, :]

    mixed = _masked_softmax(scores, visible) @ values  # [B, Hkv, group, T, D]
    return mixed.transpose(0, 3, 1, 2, 4).reshape(batch, new_tokens, query_heads, dim)


# ------------------------------------------------------------ the main function
def gqa_attention_forward(
    q: ArrayLike,
    k_new: ArrayLike,
    v_new: ArrayLike,
    past_k: ArrayLike | None = None,
    past_v: ArrayLike | None = None,
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Return (output, new_k_cache, new_v_cache) for T new tokens.

    q is [B, T, Hq, D]. k_new and v_new are [B, T, Hkv, D]. The past arrays are
    [B, P, Hkv, D], or both None. The output is [B, T, Hq, D], and each new cache is
    [B, P + T, Hkv, D]. Inputs are not changed. Bad shapes raise ValueError.
    """
    q, k_new, v_new = _check_new(q, k_new, v_new)
    all_k, all_v = _join_past(k_new, v_new, past_k, past_v)
    return _attend(q, all_k, all_v), all_k, all_v


# ------------------------------------------------ full layers, with projections
def mha_forward(
    x: ArrayLike,
    w_q: ArrayLike,
    w_k: ArrayLike,
    w_v: ArrayLike,
    w_o: ArrayLike,
    num_heads: int,
    past_k: ArrayLike | None = None,
    past_v: ArrayLike | None = None,
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Return (output, new_k_cache, new_v_cache) of a multi-head layer.

    x is [B, T, E]. w_q, w_k and w_v are [E, H * D], and w_o is [H * D, E].
    The output is [B, T, E], and each cache is [B, P + T, H, D].
    """
    return gqa_layer_forward(
        x, w_q, w_k, w_v, w_o, num_heads, num_heads, past_k, past_v
    )


def gqa_layer_forward(
    x: ArrayLike,
    w_q: ArrayLike,
    w_k: ArrayLike,
    w_v: ArrayLike,
    w_o: ArrayLike,
    num_query_heads: int,
    num_kv_heads: int,
    past_k: ArrayLike | None = None,
    past_v: ArrayLike | None = None,
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Return (output, new_k_cache, new_v_cache) of a grouped-query layer.

    x is [B, T, E]. w_q is [E, Hq * D], w_k and w_v are [E, Hkv * D], and w_o is
    [Hq * D, E]. The output is [B, T, E]. Bad shapes or counts raise ValueError.
    """
    _check_count(num_query_heads, "num_query_heads")
    _check_count(num_kv_heads, "num_kv_heads")
    x = _as_floats(x, 3, "x")
    w_q = _as_floats(w_q, 2, "w_q")
    w_k = _as_floats(w_k, 2, "w_k")
    w_v = _as_floats(w_v, 2, "w_v")
    w_o = _as_floats(w_o, 2, "w_o")
    batch, tokens, width = x.shape
    if w_q.shape[1] % num_query_heads != 0:
        raise ValueError("the columns of w_q must split evenly over the query heads")
    dim = w_q.shape[1] // num_query_heads
    if w_q.shape[0] != width:
        raise ValueError("w_q must have E rows")
    if w_k.shape != (width, num_kv_heads * dim) or w_v.shape != w_k.shape:
        raise ValueError("w_k and w_v must have shape [E, Hkv * D]")
    if w_o.shape != (num_query_heads * dim, width):
        raise ValueError("w_o must have shape [Hq * D, E]")

    q = (x @ w_q).reshape(batch, tokens, num_query_heads, dim)
    k_new = (x @ w_k).reshape(batch, tokens, num_kv_heads, dim)
    v_new = (x @ w_v).reshape(batch, tokens, num_kv_heads, dim)
    heads, all_k, all_v = gqa_attention_forward(q, k_new, v_new, past_k, past_v)
    joined = heads.reshape(batch, tokens, num_query_heads * dim)
    return joined @ w_o, all_k, all_v


# -------------------------------------------------------------------- padding
def gqa_attention_forward_with_padding(
    q: ArrayLike,
    k_new: ArrayLike,
    v_new: ArrayLike,
    key_valid: ArrayLike,
    past_k: ArrayLike | None = None,
    past_v: ArrayLike | None = None,
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Do the work of gqa_attention_forward for a batch that contains padding.

    key_valid is [B, P + T] and holds only 0/1 or False/True. A 0 marks a padding
    token, which no query may see. A query that sees no key returns zeros.
    """
    q, k_new, v_new = _check_new(q, k_new, v_new)
    all_k, all_v = _join_past(k_new, v_new, past_k, past_v)
    valid = np.asarray(key_valid)
    if valid.shape != all_k.shape[:2]:
        raise ValueError("key_valid must have shape [B, P + T]")
    # A value such as 2 or -1 would silently count as True after a cast.
    if valid.dtype != np.bool_ and not np.isin(valid, (0, 1)).all():
        raise ValueError("key_valid may hold only 0 and 1")
    return _attend(q, all_k, all_v, valid.astype(bool)), all_k, all_v


# --------------------------------------------------------- fixed-capacity cache
class KVCache:
    """Keys and values of one layer, with room for max_tokens tokens."""

    def __init__(self, batch: int, max_tokens: int, kv_heads: int, head_dim: int) -> None:
        for value, name in (
            (batch, "batch"),
            (max_tokens, "max_tokens"),
            (kv_heads, "kv_heads"),
            (head_dim, "head_dim"),
        ):
            _check_count(value, name)
        self._k = np.zeros((batch, max_tokens, kv_heads, head_dim))
        self._v = np.zeros_like(self._k)
        self._length = 0

    @property
    def length(self) -> int:
        """Return the number of tokens stored now."""
        return self._length

    @property
    def keys(self) -> FloatArray:
        """Return the stored keys as a read-only array [B, length, Hkv, D]."""
        return self._filled(self._k)

    @property
    def values(self) -> FloatArray:
        """Return the stored values as a read-only array [B, length, Hkv, D]."""
        return self._filled(self._v)

    def append(self, k_new: ArrayLike, v_new: ArrayLike) -> None:
        """Store T new tokens after the old ones.

        Raise ValueError and change nothing if a shape is wrong or room runs out.
        """
        k_new = _as_floats(k_new, 4, "k_new")
        v_new = _as_floats(v_new, 4, "v_new")
        batch, max_tokens, kv_heads, dim = self._k.shape
        tokens = k_new.shape[1]
        if k_new.shape != v_new.shape or k_new.shape != (batch, tokens, kv_heads, dim):
            raise ValueError("k_new and v_new must both have shape [B, T, Hkv, D]")
        if tokens == 0:
            raise ValueError("append needs at least one token")
        end = self._length + tokens
        if end > max_tokens:
            raise ValueError(f"the cache holds {max_tokens} tokens, and {end} are needed")
        self._k[:, self._length : end] = k_new
        self._v[:, self._length : end] = v_new
        self._length = end

    def _filled(self, buffer: FloatArray) -> FloatArray:
        view = buffer[:, : self._length]
        view.flags.writeable = False  # This locks the view and not the buffer.
        return view


def gqa_step(q: ArrayLike, k_new: ArrayLike, v_new: ArrayLike, cache: KVCache) -> FloatArray:
    """Add T new tokens to the cache and return their output [B, T, Hq, D].

    Raise ValueError and leave the cache unchanged if any input is wrong.
    """
    # Every check on q runs before append, so a failure cannot half-update the cache.
    q, k_new, v_new = _check_new(q, k_new, v_new)
    cache.append(k_new, v_new)
    return _attend(q, cache.keys, cache.values)
