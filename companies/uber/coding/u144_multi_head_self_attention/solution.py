"""u144: multi-head self-attention, written in NumPy with the interface of the PyTorch module.

Shape letters: B batch, T tokens, D model width, H heads, d = D / H head width.
solution.md holds the PyTorch module that the question asks for.
"""
from __future__ import annotations

import math
from typing import Optional

import numpy as np


class Linear:
    """Computes x @ weight.T + bias on the last axis, as nn.Linear does.

    weight has shape (size_out, size_in), and bias has shape (size_out,).
    """

    def __init__(self, size_in: int, size_out: int, rng: np.random.Generator) -> None:
        limit = 1.0 / math.sqrt(size_in)  # the default range of nn.Linear
        self.weight = rng.uniform(-limit, limit, (size_out, size_in))
        self.bias = rng.uniform(-limit, limit, size_out)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return x @ self.weight.T + self.bias


class MultiHeadSelfAttention:
    """A self-attention layer with the four projections q_proj, k_proj, v_proj and out_proj.

    Raise ValueError unless d_model and num_heads are positive integers and num_heads divides
    d_model. seed fixes the random start values of the projections.
    """

    def __init__(self, d_model: int, num_heads: int, seed: int = 0) -> None:
        for name, value in (("d_model", d_model), ("num_heads", num_heads)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer, got {value!r}")
        if d_model % num_heads != 0:
            raise ValueError(f"num_heads={num_heads} does not divide d_model={d_model}")
        self.d_model, self.num_heads = d_model, num_heads
        self.head_dim = d_model // num_heads
        rng = np.random.default_rng(seed)
        self.q_proj = Linear(d_model, d_model, rng)
        self.k_proj = Linear(d_model, d_model, rng)
        self.v_proj = Linear(d_model, d_model, rng)
        self.out_proj = Linear(d_model, d_model, rng)
        self.attention: Optional[np.ndarray] = None  # (B, H, T, T) after a forward pass

    def __call__(self, x: np.ndarray, mask: Optional[np.ndarray] = None) -> np.ndarray:
        """Return forward(x, mask)."""
        return self.forward(x, mask)

    def forward(self, x: np.ndarray, mask: Optional[np.ndarray] = None) -> np.ndarray:
        """Return an array of the same shape (B, T, D) as x.

        mask is boolean, and True means that the token may be read. Its shape is (B, T) to hide
        padding tokens, or (B, T, T) with one row for each reading token. A batch axis of size 1
        serves every sequence. After the call, attention holds the weights with shape
        (B, H, T, T). A row in which no token may be read has only zero weights. Raise ValueError
        for a wrong shape, a mask that is not boolean, or an x with NaN or infinity.
        """
        x = np.asarray(x, dtype=float)
        if x.ndim != 3 or x.shape[2] != self.d_model or x.size == 0:
            raise ValueError(f"x must have shape (B, T, {self.d_model}), got {x.shape}")
        if not np.isfinite(x).all():
            raise ValueError("x must not hold NaN or infinity")
        allowed = self._expand_mask(mask, *x.shape[:2])

        q = self._split(self.q_proj(x))  # (B, H, T, d)
        k = self._split(self.k_proj(x))
        v = self._split(self.v_proj(x))
        scores = q @ k.swapaxes(-2, -1) / math.sqrt(self.head_dim)  # (B, H, T, T)
        if allowed is not None:
            scores = np.where(allowed, scores, -np.inf)
        self.attention = _softmax(scores)
        context = self.attention @ v  # (B, H, T, d)
        return self.out_proj(self._merge(context))

    def _split(self, x: np.ndarray) -> np.ndarray:
        """(B, T, D) -> (B, H, T, d). The head axis is cut out of D first and moved after."""
        batch, length, _ = x.shape
        return x.reshape(batch, length, self.num_heads, self.head_dim).swapaxes(1, 2)

    def _merge(self, x: np.ndarray) -> np.ndarray:
        """(B, H, T, d) -> (B, T, D), the exact reverse of _split."""
        batch, _, length, _ = x.shape
        return x.swapaxes(1, 2).reshape(batch, length, self.d_model)

    @staticmethod
    def _expand_mask(
        mask: Optional[np.ndarray], batch: int, length: int
    ) -> Optional[np.ndarray]:
        """Return the mask with four axes, so that it broadcasts to (B, H, T, T)."""
        if mask is None:
            return None
        mask = np.asarray(mask)
        if mask.dtype != bool:
            raise ValueError("mask must be boolean, and True means that a token may be read")
        if mask.ndim not in (2, 3) or mask.shape[0] not in (1, batch):
            raise ValueError(f"mask has the wrong shape {mask.shape}")
        if any(size != length for size in mask.shape[1:]):
            raise ValueError(f"mask has the wrong length, got {mask.shape} for {length} tokens")
        if mask.ndim == 2:
            return mask[:, None, None, :]  # one row of readable tokens for every reader
        return mask[:, None, :, :]


def _softmax(scores: np.ndarray) -> np.ndarray:
    """Softmax over the last axis. A row of only -inf becomes a row of zeros."""
    top = scores.max(axis=-1, keepdims=True)
    # Subtracting the row maximum makes the largest exponent 0, so exp cannot overflow.
    weights = np.exp(scores - np.where(np.isfinite(top), top, 0.0))
    total = weights.sum(axis=-1, keepdims=True)
    return weights / np.where(total > 0, total, 1.0)


def causal_mask(length: int) -> np.ndarray:
    """Return a boolean mask of shape (1, length, length) in which token i may read 0 to i."""
    if isinstance(length, bool) or not isinstance(length, int) or length < 1:
        raise ValueError("length must be a positive integer")
    return np.tril(np.ones((1, length, length), dtype=bool))


if __name__ == "__main__":
    layer = MultiHeadSelfAttention(16, 4)
    result = layer(np.random.default_rng(1).normal(size=(2, 5, 16)))
    print(result.shape, layer.attention.shape, layer.attention.sum(axis=-1).round(6).min())
