"""p002: Transformer attention with masks and multiple heads, on plain nested lists.

Shape letters used in every comment:
  B batch, H heads, T sequence length (Tq for queries, Tk for keys), M model width, D = M / H.

Mask rule used everywhere: True means "this query may read this key", False means "blocked".
"""
from __future__ import annotations

import math
from collections.abc import Sequence

Matrix = list[list[float]]      # (rows, columns)
Tensor3 = list[Matrix]          # (B, T, M)
Tensor4 = list[Tensor3]         # (B, H, T, D)
BoolMatrix = list[list[bool]]   # (Tq, Tk) or (B, Tk)
BoolTensor3 = list[BoolMatrix]  # (B, Tq, Tk)


# ---------------------------------------------------------------- shape checks

def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it has to be refused by name."""
    return isinstance(value, int) and not isinstance(value, bool)


def _shape(tensor: Sequence, rank: int, name: str) -> tuple[int, ...]:
    """Return the shape of a nested list. Reject empty, ragged and non-finite input."""
    dims: list[int] = []
    level: list = [tensor]  # every sub-list at the current depth
    for _ in range(rank):
        if any(not isinstance(part, (list, tuple)) for part in level):
            raise ValueError(f"{name} must have {rank} dimensions")
        sizes = {len(part) for part in level}
        if len(sizes) != 1 or 0 in sizes:
            raise ValueError(f"{name} must be rectangular with no empty dimension")
        dims.append(sizes.pop())
        level = [item for part in level for item in part]
    for item in level:
        try:
            ok = (isinstance(item, (int, float)) and not isinstance(item, bool)
                  and math.isfinite(item))
        except OverflowError:  # an int too large for a float
            ok = False
        if not ok:
            raise ValueError(f"{name} must hold finite numbers")
    return tuple(dims)


def _check_mask(mask: Sequence, expected: tuple[int, ...], name: str) -> None:
    """Reject a mask with the wrong shape or with entries that are not bool.

    A 0 / -inf additive mask read as truth values would be exactly inverted, so only bool passes.
    """
    level: list = [mask]
    for size in expected:
        if any(not isinstance(part, (list, tuple)) or len(part) != size for part in level):
            raise ValueError(f"{name} must have shape {expected}")
        level = [item for part in level for item in part]
    if any(not isinstance(item, bool) for item in level):
        raise ValueError(f"{name} must hold only True and False")


# ---------------------------------------------------------------- building blocks

def _matmul(rows: Matrix, weight: Matrix) -> Matrix:
    """(T, M) @ (M, N) -> (T, N)."""
    columns = list(zip(*weight))
    return [[sum(a * b for a, b in zip(row, column)) for column in columns] for row in rows]


def softmax(scores: Sequence[float]) -> list[float]:
    """Return non-negative weights that sum to 1, or all zeros when every score is -inf."""
    if len(scores) == 0:
        raise ValueError("scores must not be empty")
    if any(math.isnan(s) or s == math.inf for s in scores):
        raise ValueError("scores must be finite or -inf")
    top = max(scores)
    if top == -math.inf:
        return [0.0] * len(scores)  # nothing is visible, so nothing gets weight
    # Subtracting the maximum keeps every exponent at or below 0, so exp never overflows.
    exps = [math.exp(s - top) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]


def split_heads(x: Tensor3, num_heads: int) -> Tensor4:
    """Return x of shape (B, T, M) rearranged to shape (B, num_heads, T, M / num_heads)."""
    _, _, width = _shape(x, 3, "x")
    if not _is_int(num_heads) or num_heads < 1:
        raise ValueError("num_heads must be a positive integer")
    if width % num_heads:
        raise ValueError("the model width must be divisible by num_heads")
    d = width // num_heads
    # Head h owns the feature columns h*d .. (h+1)*d - 1 of every token.
    return [[[list(token[h * d:(h + 1) * d]) for token in sequence] for h in range(num_heads)]
            for sequence in x]


def merge_heads(x: Tensor4) -> Tensor3:
    """Return x of shape (B, H, T, D) rearranged to shape (B, T, H * D)."""
    _, _, length, _ = _shape(x, 4, "x")
    return [[[value for head in heads for value in head[t]] for t in range(length)] for heads in x]


# ---------------------------------------------------------------- masks

def causal_mask(length: int) -> BoolMatrix:
    """Return a (length, length) mask where position i may read position j only when j <= i."""
    if not _is_int(length) or length < 1:
        raise ValueError("length must be a positive integer")
    return [[j <= i for j in range(length)] for i in range(length)]


def padding_mask(lengths: Sequence[int], max_length: int) -> BoolMatrix:
    """Return a (B, max_length) mask that is True on the first lengths[b] positions of row b."""
    if not _is_int(max_length) or max_length < 1:
        raise ValueError("max_length must be a positive integer")
    if len(lengths) == 0:
        raise ValueError("lengths must not be empty")
    if any(not _is_int(n) or not 0 <= n <= max_length for n in lengths):
        raise ValueError("each length must be an integer from 0 to max_length")
    return [[j < n for j in range(max_length)] for n in lengths]


def combine_masks(batch: int, query_length: int, key_length: int,
                  causal: BoolMatrix | None = None,
                  padding: BoolMatrix | None = None) -> BoolTensor3:
    """Return a (batch, query_length, key_length) mask that is True where every given mask allows it.

    causal has shape (query_length, key_length) and is shared by the batch.
    padding has shape (batch, key_length), covers keys, and is shared by the queries.
    """
    if any(not _is_int(n) or n < 1 for n in (batch, query_length, key_length)):
        raise ValueError("batch, query_length and key_length must be positive integers")
    if causal is not None:
        _check_mask(causal, (query_length, key_length), "causal")
    if padding is not None:
        _check_mask(padding, (batch, key_length), "padding")
    return [[[(causal is None or causal[i][j]) and (padding is None or padding[b][j])
              for j in range(key_length)]
             for i in range(query_length)]
            for b in range(batch)]


# ---------------------------------------------------------------- attention

def scaled_dot_product_attention(query: Tensor4, key: Tensor4, value: Tensor4,
                                 mask: BoolTensor3 | None = None) -> tuple[Tensor4, Tensor4]:
    """Return (output, weights) with shapes (B, H, Tq, Dv) and (B, H, Tq, Tk).

    query is (B, H, Tq, D), key is (B, H, Tk, D), value is (B, H, Tk, Dv).
    mask is (B, Tq, Tk) and every head shares it. True means the query may read the key.
    """
    batch, heads, tq, d = _shape(query, 4, "query")
    kb, kh, tk, kd = _shape(key, 4, "key")
    vb, vh, vt, dv = _shape(value, 4, "value")
    if (kb, kh, kd) != (batch, heads, d):
        raise ValueError("query and key must agree on batch, heads and head width")
    if (vb, vh, vt) != (batch, heads, tk):
        raise ValueError("key and value must agree on batch, heads and length")
    if mask is not None:
        _check_mask(mask, (batch, tq, tk), "mask")

    scale = math.sqrt(d)  # the width of one head, not the model width
    output: Tensor4 = []
    weights: Tensor4 = []
    for b in range(batch):
        out_heads: Tensor3 = []
        weight_heads: Tensor3 = []
        for h in range(heads):
            keys, values = key[b][h], value[b][h]
            out_rows: Matrix = []
            weight_rows: Matrix = []
            for i, q in enumerate(query[b][h]):
                # The mask goes in before the softmax, so the visible weights still sum to 1.
                scores = [
                    sum(float(x) * y for x, y in zip(q, keys[j])) / scale
                    if mask is None or mask[b][i][j] else -math.inf
                    for j in range(tk)
                ]
                row = softmax(scores)
                weight_rows.append(row)
                out_rows.append([sum(row[j] * values[j][c] for j in range(tk)) for c in range(dv)])
            out_heads.append(out_rows)
            weight_heads.append(weight_rows)
        output.append(out_heads)
        weights.append(weight_heads)
    return output, weights


class MultiHeadAttention:
    """Multi-head attention with four given (M, M) weight matrices and no bias.

    A token is a row vector, so a projection is token @ weight.
    """

    def __init__(self, w_query: Matrix, w_key: Matrix, w_value: Matrix, w_output: Matrix,
                 num_heads: int) -> None:
        width = _shape(w_query, 2, "w_query")[0]
        named = {"w_query": w_query, "w_key": w_key, "w_value": w_value, "w_output": w_output}
        for name, weight in named.items():
            if _shape(weight, 2, name) != (width, width):
                raise ValueError(f"{name} must have shape ({width}, {width})")
        if not _is_int(num_heads) or num_heads < 1 or width % num_heads:
            raise ValueError("num_heads must be a positive divisor of the model width")
        self.w_query, self.w_key, self.w_value, self.w_output = w_query, w_key, w_value, w_output
        self.num_heads = num_heads
        self.model_width = width

    def forward(self, x: Tensor3, context: Tensor3 | None = None,
                mask: BoolTensor3 | None = None) -> tuple[Tensor3, Tensor4]:
        """Return (output, weights) with shapes (B, Tq, M) and (B, H, Tq, Tk).

        Queries come from x. Keys and values come from context, or from x when context is None.
        """
        source = x if context is None else context
        batch, _, width = _shape(x, 3, "x")
        source_batch, _, source_width = _shape(source, 3, "context")
        if width != self.model_width or source_width != self.model_width:
            raise ValueError("the last dimension must equal the model width")
        if source_batch != batch:
            raise ValueError("x and context must have the same batch size")

        # (B, T, M) -> project -> (B, T, M) -> split -> (B, H, T, D)
        q = split_heads([_matmul(seq, self.w_query) for seq in x], self.num_heads)
        k = split_heads([_matmul(seq, self.w_key) for seq in source], self.num_heads)
        v = split_heads([_matmul(seq, self.w_value) for seq in source], self.num_heads)

        attended, weights = scaled_dot_product_attention(q, k, v, mask)
        # (B, H, Tq, D) -> merge -> (B, Tq, M) -> output projection, which mixes the heads
        merged = merge_heads(attended)
        return [_matmul(seq, self.w_output) for seq in merged], weights
