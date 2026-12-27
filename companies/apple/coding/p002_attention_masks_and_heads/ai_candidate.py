"""Multi-head attention with causal and padding masks, written on plain nested lists.

Shapes: B batch, H heads, Tq query length, Tk key length, M model width, D = M / H head width.
Masks are boolean, and True means that the query may read the key.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

Matrix = list[list[float]]
Tensor3 = list[Matrix]
Tensor4 = list[Tensor3]
BoolMatrix = list[list[bool]]
BoolTensor3 = list[BoolMatrix]

MASKED_SCORE = -1e9


def _is_count(value: object, minimum: int = 1) -> bool:
    """Return True for a real integer that is at least `minimum`."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def _is_finite_number(value: object) -> bool:
    """Return True for an int or float that fits in a finite float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _shape(tensor: Sequence, rank: int, name: str) -> tuple[int, ...]:
    """Validate a rectangular nested list of finite numbers and return its shape."""
    dims: list[int] = []
    level: list = [tensor]
    for _ in range(rank):
        if not all(isinstance(part, (list, tuple)) for part in level):
            raise ValueError(f"{name} must have {rank} dimensions")
        size = len(level[0])
        if size == 0 or any(len(part) != size for part in level):
            raise ValueError(f"{name} must be rectangular and non-empty")
        dims.append(size)
        level = [item for part in level for item in part]
    if not all(_is_finite_number(item) for item in level):
        raise ValueError(f"{name} must contain only finite numbers")
    return tuple(dims)


def _check_mask(mask: Sequence, expected: tuple[int, ...], name: str) -> None:
    """Validate that a mask has the expected shape and holds only booleans."""
    level: list = [mask]
    for size in expected:
        if not all(isinstance(part, (list, tuple)) and len(part) == size for part in level):
            raise ValueError(f"{name} must have shape {expected}")
        level = [item for part in level for item in part]
    if not all(isinstance(item, bool) for item in level):
        raise ValueError(f"{name} must contain only booleans")


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(float(x) * y for x, y in zip(a, b))


def _project(tokens: Matrix, weight: Matrix) -> Matrix:
    """Apply a linear projection: (T, M) @ (M, N) -> (T, N)."""
    columns = list(zip(*weight))
    return [[_dot(token, column) for column in columns] for token in tokens]


def softmax(scores: Sequence[float]) -> list[float]:
    """Return a numerically stable softmax. A score of -inf gets weight 0."""
    if len(scores) == 0:
        raise ValueError("scores must not be empty")
    if any(math.isnan(s) or s == math.inf for s in scores):
        raise ValueError("scores must be finite or -inf")
    peak = max(scores)
    if peak == -math.inf:
        return [0.0] * len(scores)
    exps = [math.exp(s - peak) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]


def split_heads(x: Tensor3, num_heads: int) -> Tensor4:
    """Rearrange (B, T, M) into (B, H, T, D)."""
    _, _, width = _shape(x, 3, "x")
    if not _is_count(num_heads):
        raise ValueError("num_heads must be a positive integer")
    if width % num_heads != 0:
        raise ValueError("model width must be divisible by num_heads")
    head_width = width // num_heads
    return [
        [[list(token[start:start + head_width]) for token in sequence]
         for start in range(0, width, head_width)]
        for sequence in x
    ]


def merge_heads(x: Tensor4) -> Tensor3:
    """Rearrange (B, H, T, D) into (B, T, H * D)."""
    _, num_heads, length, head_width = _shape(x, 4, "x")
    return [
        [[heads[h][t][c] for c in range(head_width) for h in range(num_heads)]
         for t in range(length)]
        for heads in x
    ]


def causal_mask(length: int) -> BoolMatrix:
    """Return a (T, T) lower-triangular mask that hides later positions."""
    if not _is_count(length):
        raise ValueError("length must be a positive integer")
    return [[key <= query for key in range(length)] for query in range(length)]


def padding_mask(lengths: Sequence[int], max_length: int) -> BoolMatrix:
    """Return a (B, T) mask that is True on real tokens and False on right padding."""
    if not _is_count(max_length):
        raise ValueError("max_length must be a positive integer")
    if len(lengths) == 0:
        raise ValueError("lengths must not be empty")
    if not all(_is_count(n, minimum=0) and n <= max_length for n in lengths):
        raise ValueError("each length must be an integer between 0 and max_length")
    return [[position < n for position in range(max_length)] for n in lengths]


def combine_masks(batch: int, query_length: int, key_length: int,
                  causal: BoolMatrix | None = None,
                  padding: BoolMatrix | None = None) -> BoolTensor3:
    """Combine the optional masks into one (B, Tq, Tk) mask with a logical AND."""
    if not all(_is_count(n) for n in (batch, query_length, key_length)):
        raise ValueError("batch, query_length and key_length must be positive integers")
    combined = [[[True] * key_length for _ in range(query_length)] for _ in range(batch)]
    if causal is not None:
        _check_mask(causal, (query_length, key_length), "causal")
    if padding is not None:
        _check_mask(padding, (batch, key_length), "padding")
    for b in range(batch):
        for i in range(query_length):
            for j in range(key_length):
                if causal is not None and not causal[i][j]:
                    combined[b][i][j] = False
                if padding is not None and not padding[b][j]:
                    combined[b][i][j] = False
    return combined


def _attend(queries: Matrix, keys: Matrix, values: Matrix,
            mask: BoolMatrix | None) -> tuple[Matrix, Matrix]:
    """Run attention for one head of one sequence and return (output, weights)."""
    scale = math.sqrt(len(keys[0]))
    output: Matrix = []
    weights: Matrix = []
    for i, q in enumerate(queries):
        scores = [_dot(q, k) / scale for k in keys]
        if mask is not None:
            scores = [s if visible else MASKED_SCORE for s, visible in zip(scores, mask[i])]
        row = softmax(scores)
        weights.append(row)
        output.append([_dot(row, column) for column in zip(*values)])
    return output, weights


def scaled_dot_product_attention(query: Tensor4, key: Tensor4, value: Tensor4,
                                 mask: BoolTensor3 | None = None) -> tuple[Tensor4, Tensor4]:
    """Return (output, weights) with shapes (B, H, Tq, Dv) and (B, H, Tq, Tk).

    The mask has shape (B, Tq, Tk) and is shared by all heads.
    """
    batch, heads, query_length, head_width = _shape(query, 4, "query")
    key_batch, key_heads, key_length, key_width = _shape(key, 4, "key")
    value_batch, value_heads, value_length, _ = _shape(value, 4, "value")
    if (key_batch, key_heads, key_width) != (batch, heads, head_width):
        raise ValueError("query and key must agree on batch, heads and head width")
    if (value_batch, value_heads, value_length) != (batch, heads, key_length):
        raise ValueError("key and value must agree on batch, heads and length")
    if mask is not None:
        _check_mask(mask, (batch, query_length, key_length), "mask")

    output: Tensor4 = []
    weights: Tensor4 = []
    for b in range(batch):
        sequence_mask = None if mask is None else mask[b]
        results = [_attend(query[b][h], key[b][h], value[b][h], sequence_mask)
                   for h in range(heads)]
        output.append([head_output for head_output, _ in results])
        weights.append([head_weights for _, head_weights in results])
    return output, weights


class MultiHeadAttention:
    """Multi-head attention with four (M, M) weight matrices and no bias."""

    def __init__(self, w_query: Matrix, w_key: Matrix, w_value: Matrix, w_output: Matrix,
                 num_heads: int) -> None:
        width = _shape(w_query, 2, "w_query")[0]
        for name, weight in (("w_query", w_query), ("w_key", w_key),
                             ("w_value", w_value), ("w_output", w_output)):
            if _shape(weight, 2, name) != (width, width):
                raise ValueError(f"{name} must have shape ({width}, {width})")
        if not _is_count(num_heads) or width % num_heads != 0:
            raise ValueError("num_heads must be a positive divisor of the model width")
        self.w_query = w_query
        self.w_key = w_key
        self.w_value = w_value
        self.w_output = w_output
        self.num_heads = num_heads
        self.model_width = width

    def forward(self, x: Tensor3, context: Tensor3 | None = None,
                mask: BoolTensor3 | None = None) -> tuple[Tensor3, Tensor4]:
        """Return (output, weights) with shapes (B, Tq, M) and (B, H, Tq, Tk).

        Queries come from x. Keys and values come from context, which defaults to x.
        """
        context = context or x
        batch, _, width = _shape(x, 3, "x")
        context_batch, _, context_width = _shape(context, 3, "context")
        if width != self.model_width or context_width != self.model_width:
            raise ValueError("the last dimension must equal the model width")
        if context_batch != batch:
            raise ValueError("x and context must have the same batch size")

        q = split_heads([_project(sequence, self.w_query) for sequence in x], self.num_heads)
        k = split_heads([_project(sequence, self.w_key) for sequence in context], self.num_heads)
        v = split_heads([_project(sequence, self.w_value) for sequence in context], self.num_heads)

        attended, weights = scaled_dot_product_attention(q, k, v, mask)
        merged = merge_heads(attended)
        return [_project(sequence, self.w_output) for sequence in merged], weights
