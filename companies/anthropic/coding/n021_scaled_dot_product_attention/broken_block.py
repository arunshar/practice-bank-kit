"""A one-layer transformer block that predicts the next token, with hand-written gradients.

It runs without an error, but the loss does not go down. Three bugs are planted in it.
Shapes: b sequence, t position, h head, q query position, k key position, d and e head widths,
m model width, f network width, c token class.
"""
from __future__ import annotations

import numpy as np

Params = dict[str, np.ndarray]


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
    if tokens.min() < 0 or tokens.max() >= len(params["tok"]):
        raise ValueError("a token is outside the vocabulary")
    if tokens.shape[1] > longest:
        raise ValueError("the sequence is longer than the position table")
    return tokens


def _attend(q: np.ndarray, k: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Causal attention. Return the mixed values (b, h, q, e) and the weights (b, h, q, k)."""
    length = q.shape[2]
    scores = np.einsum("bhqd,bhkd->bhqk", q, k) / np.sqrt(q.shape[-1])
    allowed = np.triu(np.ones((length, length), dtype=bool))
    scores = np.where(allowed, scores, -np.inf)
    raised = np.exp(scores - scores.max(axis=-2, keepdims=True))
    weights = raised / raised.sum(axis=-2, keepdims=True)
    return np.einsum("bhqk,bhke->bhqe", weights, v), weights


def _forward(p: Params, inputs: np.ndarray) -> tuple[np.ndarray, ...]:
    x0 = p["tok"][inputs] + p["pos"][: inputs.shape[1]]
    q = np.einsum("bqm,hmd->bhqd", x0, p["w_q"])
    k = np.einsum("bkm,hmd->bhkd", x0, p["w_k"])
    v = np.einsum("bkm,hme->bhke", x0, p["w_v"])
    y, weights = _attend(q, k, v)
    x1 = x0 + np.einsum("bhqe,hen->bqn", y, p["w_o"])
    hidden = x1 @ p["up"]
    x2 = x1 + np.maximum(hidden, 0.0) @ p["down"]
    return x0, q, k, v, weights, y, x1, hidden, x2, x2 @ p["head"]


def block_logits(params: Params, inputs: np.ndarray) -> np.ndarray:
    """Return next-token scores with shape (B, T, vocab) for token ids with shape (B, T)."""
    return _forward(params, _check_tokens(params, inputs, len(params["pos"])))[-1]


def block_loss_and_grads(params: Params, tokens: np.ndarray) -> tuple[float, Params]:
    """Return the mean next-token loss of tokens (B, T + 1), and its gradient for each weight."""
    tokens = _check_tokens(params, tokens, len(params["pos"]) + 1)
    if tokens.shape[1] < 2:
        raise ValueError("a sequence needs at least two tokens")
    inputs, targets = tokens[:, :-1], tokens[:, 1:]
    p = params
    batch, length = inputs.shape
    x0, q, k, v, weights, y, x1, hidden, x2, logits = _forward(p, inputs)

    shifted = logits - logits.max(axis=-1, keepdims=True)
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
    at = (np.arange(batch)[:, None], np.arange(length), targets)
    loss = -float(log_probs[at].mean())

    grads: Params = {}
    g_logits = np.exp(log_probs)
    g_logits[at] -= 1.0
    g_logits /= batch * length
    grads["head"] = np.einsum("btm,btc->mc", x2, g_logits)
    g_x2 = g_logits @ p["head"].T
    grads["down"] = np.einsum("btf,btm->fm", np.maximum(hidden, 0.0), g_x2)
    g_hidden = (g_x2 @ p["down"].T) * (hidden > 0.0)
    grads["up"] = np.einsum("btm,btf->mf", x1, g_hidden)
    g_x1 = g_x2 + g_hidden @ p["up"].T
    grads["w_o"] = np.einsum("bhqe,bqn->hen", y, g_x1)
    g_y = np.einsum("bqn,hen->bhqe", g_x1, p["w_o"])
    g_v = np.einsum("bhqk,bhqe->bhke", weights, g_y)
    g_weights = np.einsum("bhqe,bhke->bhqk", g_y, v)
    row_mean = np.einsum("bhqk,bhqk->bhq", weights, g_weights)[..., None]
    g_scores = weights * (g_weights - row_mean) / np.sqrt(q.shape[-1])
    g_q = np.einsum("bhqk,bhkd->bhqd", g_scores, k)
    g_k = np.einsum("bhqk,bhqd->bhkd", g_scores, q)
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
    np.add.at(grads["tok"], inputs, g_x0)
    grads["pos"] = np.zeros_like(p["pos"])
    grads["pos"][:length] = g_x0.sum(axis=0)
    return loss, grads


def train_block(params: Params, tokens: np.ndarray, steps: int, learning_rate: float) -> list[float]:
    """Return the loss before each step, after changing params in place."""
    losses = []
    for _ in range(steps):
        loss, grads = block_loss_and_grads(params, tokens)
        losses.append(loss)
        for name, value in params.items():
            value = value - learning_rate * grads[name]
    return losses


if __name__ == "__main__":
    weights = init_block(vocab=4, size=8, width=16, heads=2, seed=0)
    curve = train_block(weights, np.array([[1, 1, 1, 2, 2, 2, 3, 3, 3]]), steps=200, learning_rate=0.1)
    print([round(x, 4) for x in curve[::50] + curve[-1:]])
