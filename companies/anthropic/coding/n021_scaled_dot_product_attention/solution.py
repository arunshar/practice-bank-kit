"""Attention written as einsum contractions: forward, multi-head, cached step, backward.

Axis letters used in the subscripts:
b batch, h head, q query position, k key position, d key width, e value width,
m model width (n is the output model width), f feature, t position in both roles, c token class.
"..." stands for any leading axes. Vectors are rows, so a projection is x @ W.
"""

from __future__ import annotations

import itertools
import string

import numpy as np

Cache = tuple[np.ndarray, np.ndarray]
Params = dict[str, np.ndarray]


# ---------------------------------------------------------------- validation

def _as_real_array(name: str, value: np.ndarray, min_ndim: int = 2) -> np.ndarray:
    """Return value as float64, or raise ValueError if it is empty, too flat, complex or not finite."""
    if np.iscomplexobj(value):  # The cast below would drop the imaginary part.
        raise ValueError(f"{name} must hold real numbers")
    try:
        array = np.asarray(value, dtype=np.float64)
    except (TypeError, OverflowError) as error:  # OverflowError: an int above the float range
        raise ValueError(f"{name} must hold numbers that fit in a float") from error
    if array.ndim < min_ndim:
        raise ValueError(f"{name} needs at least {min_ndim} axes, got {array.ndim}")
    if array.size == 0:
        raise ValueError(f"{name} must not have an empty axis")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must hold finite numbers")
    return array


def _with_ndim(name: str, value: np.ndarray, ndim: int) -> np.ndarray:
    """Like _as_real_array, for an array with exactly ndim axes."""
    array = _as_real_array(name, value, min_ndim=ndim)
    if array.ndim != ndim:
        raise ValueError(f"{name} must have exactly {ndim} axes, got {array.ndim}")
    return array


def _check_qkv(
    q: np.ndarray, k: np.ndarray, v: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Validate q (..., Lq, d), k (..., Lk, d) and v (..., Lk, e)."""
    q, k, v = _as_real_array("q", q), _as_real_array("k", k), _as_real_array("v", v)
    # np.einsum would silently broadcast axes of size 1, so compare the shapes here.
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


def _check_weights(
    w_q: np.ndarray, w_k: np.ndarray, w_v: np.ndarray, w_o: np.ndarray,
    query_width: int, key_width: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Validate w_q (H, D, d), w_k (H, Dc, d), w_v (H, Dc, e) and w_o (H, e, M)."""
    w_q, w_k = _with_ndim("w_q", w_q, 3), _with_ndim("w_k", w_k, 3)
    w_v, w_o = _with_ndim("w_v", w_v, 3), _with_ndim("w_o", w_o, 3)
    if not w_q.shape[0] == w_k.shape[0] == w_v.shape[0] == w_o.shape[0]:
        raise ValueError("all weights must have the same number of heads")
    if w_q.shape[1] != query_width:
        raise ValueError("w_q does not fit the width of x")
    if w_k.shape[1] != key_width or w_v.shape[1] != key_width:
        raise ValueError("w_k and w_v do not fit the width of the key source")
    if w_q.shape[2] != w_k.shape[2]:
        raise ValueError("w_q and w_k must have the same head width")
    if w_v.shape[2] != w_o.shape[1]:
        raise ValueError("w_v and w_o must share the value width")
    return w_q, w_k, w_v, w_o


def _finite_result(array: np.ndarray) -> np.ndarray:
    """Return array, or raise ValueError when finite inputs produced an overflow."""
    if not np.isfinite(array).all():
        raise ValueError("the result is too large for a float")
    return array


# ---------------------------------------------------------------- base problem

def attention(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, mask: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Return (output, weights) with shapes (..., Lq, e) and (..., Lq, Lk).

    q is (..., Lq, d), k is (..., Lk, d) and v is (..., Lk, e). mask is boolean,
    broadcasts to (..., Lq, Lk), and is True where a query may use a key. A query
    with no allowed key gets zero weights and a zero output.
    """
    q, k, v = _check_qkv(q, k, v)
    mask = _check_mask(mask, (*q.shape[:-1], k.shape[-2]))
    scores = _scores(q, k)
    if mask is not None:
        scores = np.where(mask, scores, -np.inf)
    weights = _softmax(scores)
    # Now k is the shared letter, so the sum runs over keys.
    with np.errstate(over="ignore", invalid="ignore"):
        output = np.einsum("...qk,...ke->...qe", weights, v)
    return _finite_result(output), weights


def _scores(q: np.ndarray, k: np.ndarray) -> np.ndarray:
    """Return q . k / sqrt(d) for every pair, with shape (..., Lq, Lk)."""
    # d appears in both inputs and not in the output, so it is summed away.
    with np.errstate(over="ignore", invalid="ignore"):
        scores = np.einsum("...qd,...kd->...qk", q, k) / np.sqrt(q.shape[-1])
    if not np.isfinite(scores).all():
        raise ValueError("a score is too large for a float")
    return scores


def _softmax(scores: np.ndarray) -> np.ndarray:
    """Return weights over the last axis. A row that holds only -inf gives zeros."""
    row_max = scores.max(axis=-1, keepdims=True)              # (..., Lq, 1)
    row_max = np.where(np.isfinite(row_max), row_max, 0.0)    # A row with no keys is all -inf.
    with np.errstate(over="ignore"):
        weights = np.exp(scores - row_max)                    # The largest exponent is 0.
    total = weights.sum(axis=-1, keepdims=True)
    weights /= np.where(total > 0.0, total, 1.0)
    return weights


def multi_head_attention(
    x: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    w_o: np.ndarray,
    mask: np.ndarray | None = None,
    context: np.ndarray | None = None,
) -> np.ndarray:
    """Return the multi-head output with shape (B, L, M) for x with shape (B, L, D).

    The weights are w_q (H, D, d), w_k (H, Dc, d), w_v (H, Dc, e) and w_o (H, e, M).
    Keys and values come from context, with shape (B, Lk, Dc), or from x when context
    is None. mask is boolean with shape (L, Lk) or (B, L, Lk), and True means allowed.
    """
    x = _with_ndim("x", x, 3)
    context = x if context is None else _with_ndim("context", context, 3)
    if context.shape[0] != x.shape[0]:
        raise ValueError("context must have the same batch size as x")
    w_q, w_k, w_v, w_o = _check_weights(w_q, w_k, w_v, w_o, x.shape[2], context.shape[2])
    mask = _add_head_axis(mask)

    with np.errstate(over="ignore", invalid="ignore"):        # Overflow raises ValueError below.
        q = np.einsum("bqm,hmd->bhqd", x, w_q)
        k = np.einsum("bkm,hmd->bhkd", context, w_k)
        v = np.einsum("bkm,hme->bhke", context, w_v)
        heads, _ = attention(q, k, v, mask)                   # (B, H, L, e)
        # Summing over h and e joins the heads and applies the output projection.
        output = np.einsum("bhqe,hen->bqn", heads, w_o)
    return _finite_result(output)


def _add_head_axis(mask: np.ndarray | None) -> np.ndarray | None:
    """Return a (L, Lk) mask unchanged, and a (B, L, Lk) mask as (B, 1, L, Lk)."""
    if mask is None:
        return None
    mask = np.asarray(mask)
    if mask.ndim not in (2, 3):
        raise ValueError("mask must have shape (L, Lk) or (B, L, Lk)")
    return mask[:, None, :, :] if mask.ndim == 3 else mask    # All heads share the mask.


# ---------------------------------------------------------------- variants

def attention_mask(lengths: np.ndarray, size: int, causal: bool = False) -> np.ndarray:
    """Return a boolean mask of shape (B, size, size) for sequences padded at the end.

    Entry [b, i, j] is True when j < lengths[b], and also j <= i when causal is True.
    """
    if isinstance(size, bool) or not isinstance(size, (int, np.integer)) or size < 1:
        raise ValueError("size must be a positive integer")
    lengths = np.asarray(lengths)
    if lengths.ndim != 1 or lengths.size == 0 or lengths.dtype.kind not in "iu":
        raise ValueError("lengths must be a non-empty list of integers")
    if lengths.min() < 0 or lengths.max() > size:
        raise ValueError("every length must lie in 0 .. size")
    position = np.arange(size)
    mask = np.broadcast_to(position < lengths[:, None, None], (len(lengths), size, size))
    return mask & (position <= position[:, None]) if causal else mask.copy()


def attention_with_bias(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, bias: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return (output, weights) like attention, after adding bias to the scaled scores.

    bias holds real numbers or -inf and broadcasts to (..., Lq, Lk). A query whose bias
    is -inf for every key gets zero weights and a zero output.
    """
    q, k, v = _check_qkv(q, k, v)
    bias = np.asarray(bias)
    if bias.dtype.kind not in "fiu":                          # A boolean mask belongs in attention.
        raise ValueError("bias must hold real numbers")
    bias = np.broadcast_to(bias.astype(np.float64), (*q.shape[:-1], k.shape[-2]))
    with np.errstate(over="ignore", invalid="ignore"):
        scores = _scores(q, k) + bias
    if not (np.isfinite(scores) | (bias == -np.inf)).all():
        raise ValueError("bias must be finite or -inf, and the sums must fit in a float")
    weights = _softmax(scores)
    with np.errstate(over="ignore", invalid="ignore"):
        output = np.einsum("...qk,...ke->...qe", weights, v)
    return _finite_result(output), weights


def multi_head_attention_matmul(
    x: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    w_o: np.ndarray,
    heads: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """Return the multi-head output with shape (B, L, M), from one matrix per projection.

    The weights are w_q (D, H * d), w_k (D, H * d), w_v (D, H * e) and w_o (H * e, M).
    """
    x = _with_ndim("x", x, 3)
    w_q, w_k = _with_ndim("w_q", w_q, 2), _with_ndim("w_k", w_k, 2)
    w_v, w_o = _with_ndim("w_v", w_v, 2), _with_ndim("w_o", w_o, 2)
    if isinstance(heads, bool) or not isinstance(heads, (int, np.integer)) or heads < 1:
        raise ValueError("heads must be a positive integer")
    batch, length, width = x.shape
    if not width == w_q.shape[0] == w_k.shape[0] == w_v.shape[0]:
        raise ValueError("w_q, w_k and w_v must fit the width of x")
    if w_q.shape[1] != w_k.shape[1] or w_v.shape[1] != w_o.shape[0]:
        raise ValueError("w_q must match w_k, and w_v must match w_o")
    if w_q.shape[1] % heads or w_v.shape[1] % heads:
        raise ValueError("the projection widths must be multiples of heads")

    def split(t: np.ndarray) -> np.ndarray:
        # (B, L, H * d) -> (B, L, H, d) -> (B, H, L, d). Reshaping straight to the
        # last shape would mix positions with heads.
        return t.reshape(batch, length, heads, -1).transpose(0, 2, 1, 3)

    mask = _check_mask(_add_head_axis(mask), (batch, heads, length, length))
    with np.errstate(over="ignore", invalid="ignore"):        # Overflow raises ValueError below.
        q, k, v = split(x @ w_q), split(x @ w_k), split(x @ w_v)
        scores = q @ k.transpose(0, 1, 3, 2) / np.sqrt(q.shape[-1])   # (B, H, L, L)
        _finite_result(scores)
        if mask is not None:
            scores = np.where(mask, scores, -np.inf)
        joined = (_softmax(scores) @ v).transpose(0, 2, 1, 3).reshape(batch, length, -1)
        output = joined @ w_o
    return _finite_result(output)


def attention_half(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, mask: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Return (output, weights) like attention, for float16 inputs.

    output has type float16 and weights have type float32. A score above the float16
    range raises ValueError.
    """
    q, k, v = np.asarray(q), np.asarray(k), np.asarray(v)
    if not q.dtype == k.dtype == v.dtype == np.float16:
        raise ValueError("q, k and v must have type float16")
    _check_qkv(q, k, v)
    mask = _check_mask(mask, (*q.shape[:-1], k.shape[-2]))
    with np.errstate(over="ignore", invalid="ignore"):
        # Scaling q first keeps the sums smaller than scaling the finished product.
        scores = np.einsum("...qd,...kd->...qk", q / np.float16(np.sqrt(q.shape[-1])), k)
    if not np.isfinite(scores).all():
        raise ValueError("a score is too large for float16")
    scores = scores.astype(np.float32)                        # The softmax runs in float32.
    if mask is not None:
        scores = np.where(mask, scores, np.float32(-np.inf))
    weights = _softmax(scores)
    output = np.einsum("...qk,...ke->...qe", weights, v.astype(np.float32))
    return output.astype(np.float16), weights


def attention_step(
    token: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    w_o: np.ndarray,
    cache: Cache | None = None,
) -> tuple[np.ndarray, Cache]:
    """Process one new token per sequence and return (output, new_cache).

    token has shape (B, D) and output has shape (B, M). cache is None for the first
    token. After that it is the pair returned by the previous call: keys (B, H, t, d)
    and values (B, H, t, e). The input cache is not changed.
    """
    token = _with_ndim("token", token, 2)
    w_q, w_k, w_v, w_o = _check_weights(w_q, w_k, w_v, w_o, token.shape[1], token.shape[1])
    with np.errstate(over="ignore", invalid="ignore"):
        q = np.einsum("bm,hmd->bhd", token, w_q)[:, :, None, :]   # (B, H, 1, d)
        k = np.einsum("bm,hmd->bhd", token, w_k)[:, :, None, :]
        v = np.einsum("bm,hme->bhe", token, w_v)[:, :, None, :]
        if cache is not None:
            old_k, old_v = _check_cache(cache, k, v)
            k = np.concatenate([old_k, k], axis=2)                # (B, H, t + 1, d)
            v = np.concatenate([old_v, v], axis=2)
        # No mask is needed: the cache holds only this token and earlier ones.
        heads, _ = attention(q, k, v)                             # (B, H, 1, e)
        output = np.einsum("bhqe,hen->bqn", heads, w_o)[:, 0]
    return _finite_result(output), (k, v)


def _check_cache(cache: Cache, k: np.ndarray, v: np.ndarray) -> Cache:
    """Validate the cached keys and values against the rows of the new token."""
    if not isinstance(cache, tuple) or len(cache) != 2:
        raise ValueError("cache must be a (keys, values) pair")
    old_k, old_v = _with_ndim("cached keys", cache[0], 4), _with_ndim("cached values", cache[1], 4)
    for old, new in ((old_k, k), (old_v, v)):
        if old.shape[:2] != new.shape[:2] or old.shape[3] != new.shape[3]:
            raise ValueError("cache does not fit the token and the weights")
    if old_k.shape[2] != old_v.shape[2]:
        raise ValueError("cached keys and values must have the same length")
    return old_k, old_v


def attention_backward(
    q: np.ndarray,
    k: np.ndarray,
    v: np.ndarray,
    grad_output: np.ndarray,
    mask: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the loss gradients (grad_q, grad_k, grad_v), shaped like q, k and v.

    grad_output is the gradient of a scalar loss with respect to the output of
    attention(q, k, v, mask), and it has the shape of that output.
    """
    output, weights = attention(q, k, v, mask)
    q, k, v = _check_qkv(q, k, v)
    grad_output = _as_real_array("grad_output", grad_output)
    if grad_output.shape != output.shape:
        raise ValueError("grad_output must have the shape of the output")
    with np.errstate(over="ignore", invalid="ignore"):
        grad_v = np.einsum("...qk,...qe->...ke", weights, grad_output)
        grad_weights = np.einsum("...qe,...ke->...qk", grad_output, v)
        # Softmax Jacobian times a vector: a * (g - sum(a * g)), one row per query.
        row_mean = np.einsum("...qk,...qk->...q", weights, grad_weights)[..., None]
        grad_scores = weights * (grad_weights - row_mean) / np.sqrt(q.shape[-1])
        grad_q = np.einsum("...qk,...kd->...qd", grad_scores, k)
        grad_k = np.einsum("...qk,...qd->...kd", grad_scores, q)
    return _finite_result(grad_q), _finite_result(grad_k), _finite_result(grad_v)


def _positive_features(x: np.ndarray) -> np.ndarray:
    """phi(x) = elu(x) + 1, which is exp(x) for x <= 0 and x + 1 for x > 0."""
    return np.where(x > 0.0, x + 1.0, np.exp(np.minimum(x, 0.0)))


def softmax_free_attention(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, causal: bool = False
) -> np.ndarray:
    """Return the output of the softmax-free rule in question.md, with shape (..., Lq, e).

    With causal=True, query i uses only keys 0 to i, and Lq must equal Lk.
    """
    q, k, v = _check_qkv(q, k, v)
    if causal and q.shape[-2] != k.shape[-2]:
        raise ValueError("a causal call needs as many queries as keys")
    phi_q, phi_k = _positive_features(q), _positive_features(k)

    with np.errstate(over="ignore", invalid="ignore"):        # Overflow raises ValueError below.
        if causal:
            numerator, denominator = _running_sums(phi_q, phi_k, v)
        else:
            # Contract over keys first, so that no (Lq, Lk) array appears.
            summary = np.einsum("...kf,...ke->...fe", phi_k, v)
            numerator = np.einsum("...qf,...fe->...qe", phi_q, summary)
            denominator = np.einsum("...qf,...f->...q", phi_q, phi_k.sum(axis=-2))
    if not (denominator > 0.0).all():
        raise ValueError("the weights of a query are too small for a float")
    _finite_result(denominator)
    return _finite_result(numerator / denominator[..., None])


def _running_sums(
    phi_q: np.ndarray, phi_k: np.ndarray, v: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The same two sums, updated one token at a time like a recurrent state."""
    summary = np.zeros((*phi_k.shape[:-2], phi_k.shape[-1], v.shape[-1]))   # (..., f, e)
    key_sum = np.zeros((*phi_k.shape[:-2], phi_k.shape[-1]))                # (..., f)
    numerator = np.empty((*phi_q.shape[:-1], v.shape[-1]))
    denominator = np.empty(phi_q.shape[:-1])
    for i in range(phi_k.shape[-2]):
        summary += np.einsum("...f,...e->...fe", phi_k[..., i, :], v[..., i, :])
        key_sum += phi_k[..., i, :]
        numerator[..., i, :] = np.einsum("...f,...fe->...e", phi_q[..., i, :], summary)
        denominator[..., i] = np.einsum("...f,...f->...", phi_q[..., i, :], key_sum)
    return numerator, denominator


def small_einsum(equation: str, *arrays: np.ndarray) -> np.ndarray:
    """Return the float64 array that the explicit equation, such as "ij,jk->ik", describes.

    Labels are single ASCII letters, spaces are ignored, and the arrow is required.
    Raise ValueError for a malformed equation or for shapes that do not fit it.
    """
    if not isinstance(equation, str) or equation.count("->") != 1:
        raise ValueError("the equation must be a string with exactly one ->")
    left, out_labels = equation.replace(" ", "").split("->")
    terms = left.split(",")
    if len(terms) != len(arrays):
        raise ValueError("the equation and the call have different operand counts")
    if any(label not in string.ascii_letters for label in "".join(terms) + out_labels):
        raise ValueError("labels must be ASCII letters")
    if len(set(out_labels)) != len(out_labels):
        raise ValueError("an output label may appear only once")

    operands = [_as_real_array("operand", array, min_ndim=0) for array in arrays]
    sizes: dict[str, int] = {}
    for term, operand in zip(terms, operands):
        if len(term) != operand.ndim:
            raise ValueError(f"{term!r} does not match an operand with {operand.ndim} axes")
        for label, size in zip(term, operand.shape):
            if sizes.setdefault(label, size) != size:
                raise ValueError(f"label {label!r} has two different sizes")
    if any(label not in sizes for label in out_labels):
        raise ValueError("every output label must appear in an input")

    # Each assignment of values to all the labels adds one product to one output cell.
    labels = list(sizes)
    result = np.zeros([sizes[label] for label in out_labels])
    for values in itertools.product(*(range(sizes[label]) for label in labels)):
        at = dict(zip(labels, values))
        product = 1.0
        for term, operand in zip(terms, operands):
            product *= float(operand[tuple(at[label] for label in term)])
        with np.errstate(over="ignore", invalid="ignore"):
            result[tuple(at[label] for label in out_labels)] += product
    return _finite_result(result)


# ---------------------------------------------------------------- a block that learns

def init_block(vocab: int, size: int, width: int, heads: int, seed: int) -> Params:
    """Return random weights for a one-layer block with at most size input positions."""
    for value in (vocab, size, width, heads):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError("vocab, size, width and heads must be positive integers")
    if width % heads:
        raise ValueError("width must be a multiple of heads")
    rng = np.random.default_rng(seed)
    d = width // heads
    shapes = {
        "tok": (vocab, width), "pos": (size, width),
        "w_q": (heads, width, d), "w_k": (heads, width, d), "w_v": (heads, width, d), "w_o": (heads, d, width),
        "up": (width, 4 * width), "down": (4 * width, width), "head": (width, vocab),
    }
    return {name: rng.normal(0.0, 0.2, shape) for name, shape in shapes.items()}


def _check_tokens(params: Params, tokens: np.ndarray, longest: int) -> np.ndarray:
    tokens = np.asarray(tokens)
    if tokens.ndim != 2 or tokens.size == 0 or tokens.dtype.kind not in "iu":
        raise ValueError("tokens must be a non-empty (B, T) array of integers")
    # A negative id would silently read a row from the end of the table.
    if tokens.min() < 0 or tokens.max() >= len(params["tok"]):
        raise ValueError("a token is outside the vocabulary")
    if tokens.shape[1] > longest:
        raise ValueError("the sequence is longer than the position table")
    return tokens


def _block_forward(p: Params, inputs: np.ndarray) -> tuple[np.ndarray, ...]:
    """Return every intermediate array that the backward pass needs, and the logits last."""
    length = inputs.shape[1]
    x0 = p["tok"][inputs] + p["pos"][:length]                 # (B, T, D)
    q = np.einsum("bqm,hmd->bhqd", x0, p["w_q"])
    k = np.einsum("bkm,hmd->bhkd", x0, p["w_k"])
    v = np.einsum("bkm,hme->bhke", x0, p["w_v"])
    y, _ = attention(q, k, v, np.tri(length, dtype=bool))     # (B, H, T, e)
    x1 = x0 + np.einsum("bhqe,hen->bqn", y, p["w_o"])
    hidden = x1 @ p["up"]
    x2 = x1 + np.maximum(hidden, 0.0) @ p["down"]
    return x0, q, k, v, y, x1, hidden, x2, x2 @ p["head"]


def block_logits(params: Params, inputs: np.ndarray) -> np.ndarray:
    """Return next-token scores with shape (B, T, vocab) for token ids with shape (B, T)."""
    return _block_forward(params, _check_tokens(params, inputs, len(params["pos"])))[-1]


def block_loss_and_grads(params: Params, tokens: np.ndarray) -> tuple[float, Params]:
    """Return the mean next-token loss of tokens (B, T + 1), and its gradient for each weight."""
    tokens = _check_tokens(params, tokens, len(params["pos"]) + 1)
    if tokens.shape[1] < 2:
        raise ValueError("a sequence needs at least two tokens")
    inputs, targets = tokens[:, :-1], tokens[:, 1:]
    p = params
    batch, length = inputs.shape
    x0, q, k, v, y, x1, hidden, x2, logits = _block_forward(p, inputs)

    shifted = logits - logits.max(axis=-1, keepdims=True)     # log-sum-exp with the maximum removed
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
    at = (np.arange(batch)[:, None], np.arange(length), targets)
    loss = -float(log_probs[at].mean())

    grads: Params = {}
    g_logits = np.exp(log_probs)                              # softmax minus one-hot, then the mean
    g_logits[at] -= 1.0
    g_logits /= batch * length
    grads["head"] = np.einsum("btm,btc->mc", x2, g_logits)
    g_x2 = g_logits @ p["head"].T
    grads["down"] = np.einsum("btf,btm->fm", np.maximum(hidden, 0.0), g_x2)
    g_hidden = (g_x2 @ p["down"].T) * (hidden > 0.0)
    grads["up"] = np.einsum("btm,btf->mf", x1, g_hidden)
    g_x1 = g_x2 + g_hidden @ p["up"].T                        # the residual path adds g_x2
    grads["w_o"] = np.einsum("bhqe,bqn->hen", y, g_x1)
    g_y = np.einsum("bqn,hen->bhqe", g_x1, p["w_o"])
    g_q, g_k, g_v = attention_backward(q, k, v, g_y, np.tri(length, dtype=bool))
    grads["w_q"] = np.einsum("bqm,bhqd->hmd", x0, g_q)
    grads["w_k"] = np.einsum("bkm,bhkd->hmd", x0, g_k)
    grads["w_v"] = np.einsum("bkm,bhke->hme", x0, g_v)
    g_x0 = (
        g_x1
        + np.einsum("bhqd,hmd->bqm", g_q, p["w_q"])
        + np.einsum("bhkd,hmd->bkm", g_k, p["w_k"])
        + np.einsum("bhke,hme->bkm", g_v, p["w_v"])
    )
    grads["tok"] = np.zeros_like(p["tok"])
    np.add.at(grads["tok"], inputs, g_x0)                     # A repeated token adds every time.
    grads["pos"] = np.zeros_like(p["pos"])
    grads["pos"][:length] = g_x0.sum(axis=0)
    return loss, grads


def train_block(params: Params, tokens: np.ndarray, steps: int, learning_rate: float) -> list[float]:
    """Return the loss before each step, after changing params in place."""
    losses = []
    for _ in range(steps):
        loss, grads = block_loss_and_grads(params, tokens)
        losses.append(loss)
        for name, grad in grads.items():
            params[name] = params[name] - learning_rate * grad
    return losses
