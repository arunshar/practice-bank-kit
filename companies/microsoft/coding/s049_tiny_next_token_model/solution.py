"""s049: a tiny next-token prediction model, with every part of the training code written out.

The interview uses PyTorch. This file mirrors that repository in NumPy, so the tests run
without torch and the backward pass is visible. The PyTorch code is in tiny_lm_torch.py.
Shapes: B is the batch size, T the window length, V the vocabulary size, D the model width.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Iterator, Sequence

import numpy as np

IGNORE_INDEX = -100
"""A target with this value adds nothing to the loss, its average or the gradient."""


def _check_int(name: str, value: int, low: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < low:
        raise ValueError(f"{name} must be an integer that is at least {low}")
    return int(value)


def _int_array(name: str, values, ndim: int) -> np.ndarray:
    """Copy values into an int64 array, and reject floats, booleans and wrong shapes."""
    array = np.array(values)
    if array.ndim != ndim or array.size == 0 or array.dtype.kind not in "iu":
        raise ValueError(f"{name} must be a non-empty {ndim}-D array of integers")
    return array.astype(np.int64)


class TokenDataset:
    """Every training pair of length block_size that can be cut from one list of token ids."""

    def __init__(self, tokens: Sequence[int], block_size: int, stride: int = 1) -> None:
        """Windows start at 0, stride, 2 * stride and so on. Raise ValueError on bad input."""
        self.block_size = _check_int("block_size", block_size, 1)
        self.stride = _check_int("stride", stride, 1)
        self._tokens = _int_array("tokens", tokens, 1)
        if self._tokens.min() < 0:
            raise ValueError("token ids cannot be negative")
        if len(self._tokens) < self.block_size + 1:
            raise ValueError("the text needs at least block_size + 1 tokens")

    def __len__(self) -> int:
        """Return the number of pairs."""
        # A window needs block_size inputs and one more token for its last target.
        last_start = len(self._tokens) - self.block_size - 1
        return last_start // self.stride + 1

    def __getitem__(self, index: int) -> tuple[np.ndarray, np.ndarray]:
        """Return (inputs, targets) for pair `index`, two integer arrays of length block_size.

        Raise IndexError when index is not in 0 .. len(self) - 1.
        """
        if not 0 <= index < len(self):
            raise IndexError(index)
        start = index * self.stride
        chunk = self._tokens[start : start + self.block_size + 1]
        return chunk[:-1].copy(), chunk[1:].copy()


class BatchLoader:
    """Group the pairs of a dataset into batches. Each pass over the loader is one epoch."""

    def __init__(self, dataset, batch_size: int, *, shuffle: bool = False,
                 drop_last: bool = False, seed: int = 0) -> None:
        """With drop_last, leave out a final batch that has fewer than batch_size pairs."""
        self.dataset = dataset
        self.batch_size = _check_int("batch_size", batch_size, 1)
        self.shuffle = shuffle
        self.drop_last = drop_last
        self._rng = np.random.default_rng(seed)

    def __len__(self) -> int:
        """Return the number of batches in one epoch."""
        full, rest = divmod(len(self.dataset), self.batch_size)
        return full + (1 if rest and not self.drop_last else 0)

    def _epoch_order(self) -> np.ndarray:
        n = len(self.dataset)
        return self._rng.permutation(n) if self.shuffle else np.arange(n)

    def __iter__(self) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """Yield (inputs, targets), two integer arrays of shape (B, block_size).

        With shuffle, every epoch visits each pair once in a new random order.
        """
        order = self._epoch_order()
        for b in range(len(self)):
            chosen = order[b * self.batch_size : (b + 1) * self.batch_size]
            pairs = [self.dataset[int(i)] for i in chosen]
            yield np.stack([x for x, _ in pairs]), np.stack([y for _, y in pairs])


def pad_documents(documents: Sequence[Sequence[int]], pad_id: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Turn documents of different lengths into one (inputs, targets) batch.

    Row i holds the pairs of document i, starting at column 0. The width is the longest
    document length minus 1. Unused input cells hold pad_id, and unused target cells hold
    IGNORE_INDEX. Raise ValueError when a document has fewer than 2 tokens.
    """
    pad_id = _check_int("pad_id", pad_id, 0)
    docs = [_int_array("each document", d, 1) for d in documents]
    if not docs or any(len(d) < 2 or d.min() < 0 for d in docs):
        raise ValueError("every document needs at least 2 non-negative token ids")
    width = max(len(d) for d in docs) - 1
    inputs = np.full((len(docs), width), pad_id, dtype=np.int64)
    targets = np.full((len(docs), width), IGNORE_INDEX, dtype=np.int64)
    for row, doc in enumerate(docs):
        inputs[row, : len(doc) - 1] = doc[:-1]
        targets[row, : len(doc) - 1] = doc[1:]
    return inputs, targets


def _loss_and_logit_grad(logits: np.ndarray, targets) -> tuple[float, np.ndarray]:
    """Mean negative log-likelihood over kept targets, and its gradient for the logits."""
    logits = np.asarray(logits, dtype=np.float64)
    if logits.ndim != 3 or logits.size == 0 or not np.isfinite(logits).all():
        raise ValueError("logits must be a finite array of shape (B, T, V)")
    targets = _int_array("targets", targets, 2)
    if targets.shape != logits.shape[:2]:
        raise ValueError("targets must have shape (B, T)")
    kept = targets != IGNORE_INDEX
    # Without this check, a label of -1 would silently pick the last class.
    if (targets[kept] < 0).any() or (targets[kept] >= logits.shape[2]).any():
        raise ValueError("a target is outside the vocabulary")
    count = int(kept.sum())
    if count == 0:
        raise ValueError("every target is ignored, so the mean is undefined")

    # Subtracting the largest logit keeps exp() from overflowing.
    shifted = logits - logits.max(axis=-1, keepdims=True)
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
    rows, cols = np.nonzero(kept)
    picked = targets[kept]
    loss = -log_probs[rows, cols, picked].sum() / count

    # d loss / d logits = (softmax - one_hot) / count, and 0 where the target is ignored.
    grad = np.exp(log_probs) * kept[:, :, None]
    grad[rows, cols, picked] -= 1.0
    return float(loss), grad / count


def cross_entropy(logits: np.ndarray, targets: np.ndarray) -> float:
    """Return the mean of -log(probability of the target), in nats, as a float.

    logits has shape (B, T, V) and holds unnormalized scores. targets has shape (B, T).
    The mean covers only targets that differ from IGNORE_INDEX. Raise ValueError when a
    shape is wrong, a logit is not finite, a target is outside 0 .. V - 1, or every target
    is ignored.
    """
    return _loss_and_logit_grad(logits, targets)[0]


def _layer_norm(x: np.ndarray, gain: np.ndarray, bias: np.ndarray):
    centered = x - x.mean(axis=-1, keepdims=True)
    scale = np.sqrt((centered ** 2).mean(axis=-1, keepdims=True) + 1e-5)
    normed = centered / scale
    return normed * gain + bias, (normed, scale)


def _layer_norm_backward(grad: np.ndarray, gain: np.ndarray, cache):
    """Return the gradients for (input, gain, bias)."""
    normed, scale = cache
    g = grad * gain
    dx = (g - g.mean(axis=-1, keepdims=True)
          - normed * (g * normed).mean(axis=-1, keepdims=True)) / scale
    return dx, (grad * normed).sum(axis=(0, 1)), grad.sum(axis=(0, 1))


def _weight_grad(inputs: np.ndarray, grad_out: np.ndarray) -> np.ndarray:
    """Gradient of W in out = inputs @ W, summed over the batch and the positions."""
    return inputs.reshape(-1, inputs.shape[-1]).T @ grad_out.reshape(-1, grad_out.shape[-1])


class TinyLM:
    """A small language model that scores the next token at every position.

    Public attributes: vocab_size, block_size, and params, a dict from a name to a float64
    array. The model reads params on every call, so an in-place change takes effect.
    """

    def __init__(self, vocab_size: int, block_size: int, d_model: int = 32,
                 n_heads: int = 2, seed: int = 0) -> None:
        """Create the parameters. Raise ValueError on a bad size or if n_heads does not divide d_model."""
        self.vocab_size = _check_int("vocab_size", vocab_size, 1)
        self.block_size = _check_int("block_size", block_size, 1)
        self.d_model = d = _check_int("d_model", d_model, 1)
        self.n_heads = _check_int("n_heads", n_heads, 1)
        if d % self.n_heads:
            raise ValueError("n_heads must divide d_model")
        rng = np.random.default_rng(seed)

        def normal(*shape: int) -> np.ndarray:
            return rng.normal(0.0, 0.02, size=shape)

        self.params: dict[str, np.ndarray] = {
            "tok_emb": normal(self.vocab_size, d),
            "pos_emb": normal(self.block_size, d),
            "ln1_gain": np.ones(d), "ln1_bias": np.zeros(d),
            "qkv": normal(d, 3 * d),
            "attn_out": normal(d, d),
            "ln2_gain": np.ones(d), "ln2_bias": np.zeros(d),
            "mlp_in": normal(d, 4 * d), "mlp_in_bias": np.zeros(4 * d),
            "mlp_out": normal(4 * d, d), "mlp_out_bias": np.zeros(d),
            "ln3_gain": np.ones(d), "ln3_bias": np.zeros(d),
            "head": normal(d, self.vocab_size),
        }

    def _run(self, token_ids) -> tuple[np.ndarray, dict]:
        """Forward pass that also keeps what the backward pass needs."""
        ids = _int_array("token_ids", token_ids, 2)
        if ids.shape[1] > self.block_size:
            raise ValueError("the window is longer than block_size")
        if ids.min() < 0 or ids.max() >= self.vocab_size:
            raise ValueError("a token id is outside the vocabulary")
        p, d = self.params, self.d_model
        batch, steps = ids.shape
        cache: dict = {"ids": ids}

        x = p["tok_emb"][ids] + p["pos_emb"][:steps]                       # (B, T, D)

        # Block part 1: masked multi-head self-attention with a residual connection.
        h, cache["ln1"] = _layer_norm(x, p["ln1_gain"], p["ln1_bias"])
        size = d // self.n_heads
        q, k, v = (h @ p["qkv"]).reshape(batch, steps, 3, self.n_heads, size).transpose(2, 0, 3, 1, 4)
        scores = q @ k.swapaxes(-1, -2) / math.sqrt(size)                  # (B, H, T, T)
        future = np.triu(np.ones((steps, steps), dtype=bool), k=1)
        scores = np.where(future, -np.inf, scores)                         # row t sees columns <= t
        weights = np.exp(scores - scores.max(axis=-1, keepdims=True))
        weights /= weights.sum(axis=-1, keepdims=True)
        mixed = (weights @ v).transpose(0, 2, 1, 3).reshape(batch, steps, d)
        cache.update(h1=h, q=q, k=k, v=v, weights=weights, mixed=mixed)
        x = x + mixed @ p["attn_out"]

        # Block part 2: a two-layer network at each position, again with a residual connection.
        h, cache["ln2"] = _layer_norm(x, p["ln2_gain"], p["ln2_bias"])
        hidden = np.maximum(h @ p["mlp_in"] + p["mlp_in_bias"], 0.0)
        cache.update(h2=h, hidden=hidden)
        x = x + hidden @ p["mlp_out"] + p["mlp_out_bias"]

        h, cache["ln3"] = _layer_norm(x, p["ln3_gain"], p["ln3_bias"])
        cache["h3"] = h
        return h @ p["head"], cache                                        # (B, T, V)

    def forward(self, token_ids: np.ndarray) -> np.ndarray:
        """Return logits of shape (B, T, V) for integer token_ids of shape (B, T).

        logits[b, t] scores the token that follows token_ids[b, t]. It depends only on
        token_ids[b, 0 .. t]. T can be anything from 1 to block_size. Raise ValueError when
        the shape is wrong or an id is outside 0 .. vocab_size - 1.
        """
        return self._run(token_ids)[0]

    def loss_and_grads(self, token_ids: np.ndarray, targets: np.ndarray) -> tuple[float, dict[str, np.ndarray]]:
        """Return the mean loss of the batch and the gradient of that loss.

        The gradient is a dict with the same keys and array shapes as params. This call does
        not change params.
        """
        logits, c = self._run(token_ids)
        loss, grad = _loss_and_logit_grad(logits, targets)
        p, g = self.params, {}
        batch, steps = c["ids"].shape

        g["head"] = _weight_grad(c["h3"], grad)
        dx, g["ln3_gain"], g["ln3_bias"] = _layer_norm_backward(grad @ p["head"].T, p["ln3_gain"], c["ln3"])

        # Block part 2. The residual path passes dx through unchanged.
        g["mlp_out"] = _weight_grad(c["hidden"], dx)
        g["mlp_out_bias"] = dx.sum(axis=(0, 1))
        d_hidden = (dx @ p["mlp_out"].T) * (c["hidden"] > 0)
        g["mlp_in"] = _weight_grad(c["h2"], d_hidden)
        g["mlp_in_bias"] = d_hidden.sum(axis=(0, 1))
        d_h, g["ln2_gain"], g["ln2_bias"] = _layer_norm_backward(d_hidden @ p["mlp_in"].T, p["ln2_gain"], c["ln2"])
        dx = dx + d_h

        # Block part 1.
        g["attn_out"] = _weight_grad(c["mixed"], dx)
        size = self.d_model // self.n_heads
        d_mixed = (dx @ p["attn_out"].T).reshape(batch, steps, self.n_heads, size).transpose(0, 2, 1, 3)
        weights = c["weights"]
        d_weights = d_mixed @ c["v"].swapaxes(-1, -2)
        # Softmax backward. Masked cells have weight 0, so no gradient reaches the future.
        d_scores = weights * (d_weights - (d_weights * weights).sum(axis=-1, keepdims=True))
        d_scores /= math.sqrt(size)
        d_qkv = np.stack([d_scores @ c["k"],
                          d_scores.swapaxes(-1, -2) @ c["q"],
                          weights.swapaxes(-1, -2) @ d_mixed])             # (3, B, H, T, size)
        d_qkv = d_qkv.transpose(1, 3, 0, 2, 4).reshape(batch, steps, 3 * self.d_model)
        g["qkv"] = _weight_grad(c["h1"], d_qkv)
        d_h, g["ln1_gain"], g["ln1_bias"] = _layer_norm_backward(d_qkv @ p["qkv"].T, p["ln1_gain"], c["ln1"])
        dx = dx + d_h

        # np.add.at adds up repeated ids, which plain fancy indexing would overwrite.
        g["tok_emb"] = np.zeros_like(p["tok_emb"])
        np.add.at(g["tok_emb"], c["ids"], dx)
        g["pos_emb"] = np.zeros_like(p["pos_emb"])
        g["pos_emb"][:steps] = dx.sum(axis=0)
        return loss, g


class _Adam:
    """Adam with the usual defaults. It updates the arrays in place."""

    def __init__(self, params: dict[str, np.ndarray], lr: float) -> None:
        self.params, self.lr, self.step_count = params, lr, 0
        self.mean = {k: np.zeros_like(v) for k, v in params.items()}
        self.square = {k: np.zeros_like(v) for k, v in params.items()}

    def step(self, grads: dict[str, np.ndarray]) -> None:
        self.step_count += 1
        for name, grad in grads.items():
            self.mean[name] += 0.1 * (grad - self.mean[name])
            self.square[name] += 0.001 * (grad ** 2 - self.square[name])
            mean_hat = self.mean[name] / (1 - 0.9 ** self.step_count)
            square_hat = self.square[name] / (1 - 0.999 ** self.step_count)
            self.params[name] -= self.lr * mean_hat / (np.sqrt(square_hat) + 1e-8)


def _kept_count(targets: np.ndarray) -> int:
    return int((np.asarray(targets) != IGNORE_INDEX).sum())


def train(model: TinyLM, batches: Iterable[tuple[np.ndarray, np.ndarray]], *,
          epochs: int, lr: float = 1e-2) -> list[float]:
    """Update model.params in place, once per batch, and return one mean loss per epoch.

    batches is a BatchLoader or a list of (inputs, targets), and it is read once per epoch.
    Each batch loss is measured before its own update. An epoch mean gives every target that
    is not ignored the same weight. Raise ValueError when epochs is below 1, lr is not a
    positive finite number, or an epoch has no batches.
    """
    epochs = _check_int("epochs", epochs, 1)
    if not (math.isfinite(lr) and lr > 0):
        raise ValueError("lr must be positive and finite")
    optimizer = _Adam(model.params, lr)
    history = []
    for _ in range(epochs):
        total, count = 0.0, 0
        for inputs, targets in batches:
            loss, grads = model.loss_and_grads(inputs, targets)
            optimizer.step(grads)
            kept = _kept_count(targets)
            total += loss * kept
            count += kept
        if count == 0:
            raise ValueError("an epoch had no batches")
        history.append(total / count)
    return history


def evaluate(model, batches: Iterable[tuple[np.ndarray, np.ndarray]]) -> float:
    """Return the mean loss over every target that is not ignored, without changing the model.

    The result does not depend on how the pairs are split into batches. The function needs
    only model.forward. Raise ValueError when there are no batches.
    """
    total, count = 0.0, 0
    for inputs, targets in batches:
        kept = _kept_count(targets)
        total += cross_entropy(model.forward(inputs), targets) * kept
        count += kept
    if count == 0:
        raise ValueError("there are no batches")
    return total / count


def generate(model, prompt: Sequence[int], max_new_tokens: int, *,
             temperature: float = 0.0, seed: int = 0) -> list[int]:
    """Return the prompt followed by max_new_tokens new token ids, as a list of ints.

    With temperature 0, each new token is the one with the highest score, and the lowest id
    wins a tie. With a positive temperature, sample from the probabilities that the scores
    divided by the temperature give. Each step uses at most the last model.block_size tokens.
    The function needs only model.forward and model.block_size. Raise ValueError when the
    prompt is empty, max_new_tokens is negative, or temperature is negative or not finite.
    """
    tokens = _int_array("prompt", prompt, 1).tolist()
    max_new_tokens = _check_int("max_new_tokens", max_new_tokens, 0)
    if not (math.isfinite(temperature) and temperature >= 0):
        raise ValueError("temperature must be finite and not negative")
    rng = np.random.default_rng(seed)
    for _ in range(max_new_tokens):
        window = np.array([tokens[-model.block_size:]], dtype=np.int64)
        scores = np.asarray(model.forward(window))[0, -1]
        if temperature == 0:
            tokens.append(int(scores.argmax()))
            continue
        # Shift before dividing, so a tiny temperature gives -inf and never +inf.
        with np.errstate(over="ignore"):
            probs = np.exp((scores - scores.max()) / temperature)
        tokens.append(int(rng.choice(len(probs), p=probs / probs.sum())))
    return tokens
