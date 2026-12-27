"""o005 drill file 2: a small GPT with four planted bugs in Part 2.

Copy this file over exercise.py, then run the tests and repair Part 2.
The file mirrors PyTorch code, and Part 1 stands in for torch itself.

Shapes: B sequences, T tokens, H heads, D numbers per head, E = H * D numbers per
token, V tokens in the vocabulary.
"""

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]
BoolArray = NDArray[np.bool_]


# ======================================================================
# Part 1: the stand-in for torch. No bug is planted in this part.
# ======================================================================
def _unbroadcast(grad: FloatArray, shape: tuple[int, ...]) -> FloatArray:
    """Sum a gradient over the axes that NumPy broadcast, so that it fits shape."""
    extra = grad.ndim - len(shape)
    if extra:
        grad = grad.sum(axis=tuple(range(extra)))
    stretched = tuple(i for i, size in enumerate(shape) if size == 1 and grad.shape[i] != 1)
    return grad.sum(axis=stretched, keepdims=True) if stretched else grad


class Tensor:
    """A float64 array that records its operations, like a torch tensor."""

    def __init__(
        self,
        data: ArrayLike,
        requires_grad: bool = False,
    ) -> None:
        self.data: FloatArray = np.asarray(data, dtype=np.float64)
        self.grad: FloatArray | None = None
        self.requires_grad = requires_grad
        # _result fills these two in when an operation makes the tensor.
        self._parents: tuple[Tensor, ...] = ()
        self._pull: Callable[[FloatArray], tuple[FloatArray, ...]] | None = None

    @property
    def shape(self) -> tuple[int, ...]:
        """Return the shape of the array."""
        return self.data.shape

    def item(self) -> float:
        """Return the single number that the tensor holds."""
        return float(self.data.item())

    def __add__(self, other: "Tensor") -> "Tensor":
        def pull(g: FloatArray) -> tuple[FloatArray, ...]:
            return _unbroadcast(g, self.shape), _unbroadcast(g, other.shape)

        return _result(self.data + other.data, (self, other), pull)

    def __mul__(self, other: "Tensor") -> "Tensor":
        def pull(g: FloatArray) -> tuple[FloatArray, ...]:
            return (
                _unbroadcast(g * other.data, self.shape),
                _unbroadcast(g * self.data, other.shape),
            )

        return _result(self.data * other.data, (self, other), pull)

    def __matmul__(self, other: "Tensor") -> "Tensor":
        def pull(g: FloatArray) -> tuple[FloatArray, ...]:
            return (
                _unbroadcast(g @ np.swapaxes(other.data, -1, -2), self.shape),
                _unbroadcast(np.swapaxes(self.data, -1, -2) @ g, other.shape),
            )

        return _result(self.data @ other.data, (self, other), pull)

    def scale(self, factor: float) -> "Tensor":
        """Return the tensor times a constant."""
        return _result(self.data * factor, (self,), lambda g: (g * factor,))

    def reshape(self, *shape: int) -> "Tensor":
        """Return the same numbers in a new shape."""
        return _result(
            self.data.reshape(shape), (self,), lambda g: (g.reshape(self.shape),)
        )

    def swap(self, a: int, b: int) -> "Tensor":
        """Return the tensor with two axes exchanged."""
        return _result(
            np.swapaxes(self.data, a, b), (self,), lambda g: (np.swapaxes(g, a, b),)
        )

    def rows(self, index: IntArray) -> "Tensor":
        """Return the rows that the integer array names, as an embedding does."""

        def pull(g: FloatArray) -> tuple[FloatArray, ...]:
            full = np.zeros_like(self.data)
            np.add.at(full, index, g)  # A row that is used twice gets both gradients.
            return (full,)

        return _result(self.data[index], (self,), pull)

    def relu(self) -> "Tensor":
        """Return the tensor with every negative entry set to 0."""
        keep = self.data > 0
        return _result(self.data * keep, (self,), lambda g: (g * keep,))

    def masked_fill(self, hide: BoolArray, value: float) -> "Tensor":
        """Return the tensor with value written wherever hide is True."""
        hide = np.broadcast_to(hide, self.shape)
        return _result(
            np.where(hide, value, self.data),
            (self,),
            lambda g: (np.where(hide, 0.0, g),),
        )

    def softmax(self, axis: int) -> "Tensor":
        """Return weights that are positive and sum to 1 along the axis."""
        # The largest exponent becomes 0, so exp cannot overflow.
        raised = np.exp(self.data - self.data.max(axis=axis, keepdims=True))
        p = raised / raised.sum(axis=axis, keepdims=True)
        return _result(
            p, (self,), lambda g: (p * (g - (g * p).sum(axis=axis, keepdims=True)),)
        )

    def layer_norm(self, eps: float = 1e-5) -> "Tensor":
        """Return the tensor with mean 0 and variance 1 on the last axis."""
        centered = self.data - self.data.mean(axis=-1, keepdims=True)
        std = np.sqrt((centered**2).mean(axis=-1, keepdims=True) + eps)
        out = centered / std

        def pull(g: FloatArray) -> tuple[FloatArray, ...]:
            inner = g - g.mean(axis=-1, keepdims=True)
            inner = inner - out * (g * out).mean(axis=-1, keepdims=True)
            return (inner / std,)

        return _result(out, (self,), pull)

    def backward(self) -> None:
        """Add the gradient of this single number to the grad of every parameter."""
        if self.data.size != 1:
            raise ValueError("backward needs a tensor that holds one number")
        if not self.requires_grad:
            raise ValueError("no parameter leads to this tensor")
        # An explicit stack orders the nodes, so a deep model cannot hit the recursion limit.
        order: list[Tensor] = []
        seen: set[int] = set()
        stack: list[tuple[Tensor, bool]] = [(self, False)]
        while stack:
            node, parents_done = stack.pop()
            if parents_done:
                order.append(node)
            elif id(node) not in seen:
                seen.add(id(node))
                stack.append((node, True))
                stack.extend((p, False) for p in node._parents if p.requires_grad)
        grads = {id(self): np.ones_like(self.data)}
        for node in reversed(order):
            grad = grads.pop(id(node))
            if node._pull is None:
                node.grad = grad.copy() if node.grad is None else node.grad + grad
                continue
            for parent, part in zip(node._parents, node._pull(grad)):
                if parent.requires_grad:
                    old = grads.get(id(parent))
                    grads[id(parent)] = part if old is None else old + part


def _result(
    data: ArrayLike,
    parents: tuple[Tensor, ...],
    pull: Callable[[FloatArray], tuple[FloatArray, ...]],
) -> Tensor:
    """Return the output of an operation. pull maps its gradient to one gradient per parent."""
    out = Tensor(data, any(p.requires_grad for p in parents))
    out._parents = parents
    out._pull = pull
    return out


class Module:
    """A part of a model. It finds its parameters in its attributes, as nn.Module does."""

    training = True

    def _children(self) -> "Iterator[tuple[str, Module]]":
        for name, value in vars(self).items():
            if isinstance(value, Module):
                yield name, value
            elif isinstance(value, list):
                for i, part in enumerate(value):
                    if isinstance(part, Module):
                        yield f"{name}.{i}", part

    def named_parameters(self) -> dict[str, Tensor]:
        """Return every trainable tensor, keyed by its dotted attribute path."""
        found = {
            name: value
            for name, value in vars(self).items()
            if isinstance(value, Tensor) and value.requires_grad
        }
        for name, child in self._children():
            for inner, value in child.named_parameters().items():
                found[f"{name}.{inner}"] = value
        return found

    def parameters(self) -> list[Tensor]:
        """Return every trainable tensor."""
        return list(self.named_parameters().values())

    def train(self, mode: bool = True) -> None:
        """Switch training mode on or off for this part and all parts inside it."""
        self.training = mode
        for _, child in self._children():
            child.train(mode)

    def eval(self) -> None:
        """Switch training mode off."""
        self.train(False)


class Linear(Module):
    """Computes x @ weight + bias. The weight has shape [n_in, n_out]."""

    def __init__(self, n_in: int, n_out: int, rng: np.random.Generator) -> None:
        self.weight = Tensor(rng.normal(0.0, 0.02, (n_in, n_out)), requires_grad=True)
        self.bias = Tensor(np.zeros(n_out), requires_grad=True)

    def forward(self, x: Tensor) -> Tensor:
        """Return the layer's output."""
        return x @ self.weight + self.bias


class LayerNorm(Module):
    """Normalizes the last axis, then applies a learned gain and shift."""

    def __init__(self, width: int) -> None:
        self.weight = Tensor(np.ones(width), requires_grad=True)
        self.bias = Tensor(np.zeros(width), requires_grad=True)

    def forward(self, x: Tensor) -> Tensor:
        """Return the layer's output."""
        return x.layer_norm() * self.weight + self.bias


class Adam:
    """The Adam optimizer with the usual default settings."""

    def __init__(self, parameters: list[Tensor], lr: float = 1e-2) -> None:
        self.parameters = parameters
        self.lr = lr
        self._steps = 0
        self._mean = [np.zeros_like(p.data) for p in parameters]
        self._square = [np.zeros_like(p.data) for p in parameters]

    def zero_grad(self) -> None:
        """Forget the gradients of the last step."""
        for p in self.parameters:
            p.grad = None

    def step(self) -> None:
        """Move every parameter that has a gradient."""
        self._steps += 1
        for i, p in enumerate(self.parameters):
            if p.grad is None:
                continue
            self._mean[i] = 0.9 * self._mean[i] + 0.1 * p.grad
            self._square[i] = 0.999 * self._square[i] + 0.001 * p.grad**2
            mean = self._mean[i] / (1 - 0.9**self._steps)
            square = self._square[i] / (1 - 0.999**self._steps)
            p.data = p.data - self.lr * mean / (np.sqrt(square) + 1e-8)


# ======================================================================
# Part 2: the model, the loss and the training step. The bugs are in this part.
# ======================================================================
@dataclass(frozen=True)
class Config:
    """The sizes of the model. n_embd must be a multiple of n_head."""

    vocab_size: int
    block_size: int
    n_layer: int = 2
    n_head: int = 2
    n_embd: int = 16
    dropout: float = 0.0
    seed: int = 0

    def __post_init__(self) -> None:
        for name in ("vocab_size", "block_size", "n_layer", "n_head", "n_embd"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer, got {value!r}")
        if self.n_embd % self.n_head != 0:
            raise ValueError("n_embd must be a multiple of n_head")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be at least 0 and below 1")


def _as_ids(values: ArrayLike, limit: int, name: str) -> IntArray:
    """Return an int64 array whose entries lie in 0 .. limit - 1, or raise ValueError."""
    array = np.asarray(values)
    if array.dtype.kind not in "iu" or array.size == 0:
        raise ValueError(f"{name} must be a nonempty array of integers")
    # A negative id would silently read a row from the end of the table.
    if array.min() < 0 or array.max() >= limit:
        raise ValueError(f"{name} must lie in 0 .. {limit - 1}")
    return array.astype(np.int64)


def _check_whole(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 0:
        raise ValueError(f"{name} must be an integer that is at least 0, got {value!r}")


def causal_mask(new_tokens: int, past_length: int = 0) -> BoolArray:
    """Return a [new_tokens, past_length + new_tokens] array, True where a query may look."""
    if past_length != 0:
        raise NotImplementedError("follow-up B")
    _check_whole(new_tokens, "new_tokens")
    position = np.arange(new_tokens)
    return position[None, :] <= position[:, None]


def cross_entropy(logits: Tensor, targets: ArrayLike) -> Tensor:
    """Return the mean negative log probability of the targets, as one number.

    logits has shape [..., C]. targets holds class ids and has the leading shape.
    """
    classes = logits.shape[-1]
    ids = _as_ids(targets, classes, "targets")
    if ids.shape != logits.shape[:-1]:
        raise ValueError("targets must have the shape of logits without its last axis")
    flat = logits.data.reshape(-1, classes)
    row = np.arange(len(flat))
    shifted = flat - flat.max(axis=1, keepdims=True)
    log_total = np.log(np.exp(shifted).sum(axis=1, keepdims=True))
    log_p = shifted - log_total
    loss = -log_p[row, ids.reshape(-1)].mean()

    def pull(g: FloatArray) -> tuple[FloatArray, ...]:
        grad = np.exp(log_p)
        grad[row, ids.reshape(-1)] -= 1.0
        return ((g * grad / len(flat)).reshape(logits.shape),)

    return _result(loss, (logits,), pull)


class CausalSelfAttention(Module):
    """Multi-head attention in which a token sees itself and the tokens before it."""

    def __init__(self, config: Config, rng: np.random.Generator) -> None:
        self.n_head = config.n_head
        self.head_dim = config.n_embd // config.n_head
        self.dropout = config.dropout
        self.query = Linear(config.n_embd, config.n_embd, rng)
        self.key = Linear(config.n_embd, config.n_embd, rng)
        self.value = Linear(config.n_embd, config.n_embd, rng)
        self.proj = Linear(config.n_embd, config.n_embd, rng)
        self._dropout_rng = np.random.default_rng(config.seed + 1)

    def _split(self, x: Tensor) -> Tensor:
        """Turn [B, T, E] into [B, H, T, D]."""
        batch, tokens, _ = x.shape
        return x.reshape(batch, tokens, self.n_head, self.head_dim).swap(1, 2)

    def forward(self, x: Tensor) -> Tensor:
        """Return the mixed tokens, with the shape of x."""
        batch, tokens, width = x.shape
        q = self._split(self.query.forward(x))
        k = self._split(self.key.forward(x))
        v = self._split(self.value.forward(x))
        scores = q @ k.swap(-1, -2)
        scores = scores.masked_fill(~causal_mask(tokens), -math.inf)
        weights = scores.softmax(axis=-2)
        if self.training and self.dropout > 0:
            keep = self._dropout_rng.random(weights.shape) >= self.dropout
            weights = weights * Tensor(keep / (1.0 - self.dropout))
        y = weights @ v
        y = v.swap(1, 2).reshape(batch, tokens, width)
        return self.proj.forward(y)


class Block(Module):
    """One Transformer layer: attention, then a two-layer network, each with a residual."""

    def __init__(self, config: Config, rng: np.random.Generator) -> None:
        self.ln1 = LayerNorm(config.n_embd)
        self.attn = CausalSelfAttention(config, rng)
        self.ln2 = LayerNorm(config.n_embd)
        self.up = Linear(config.n_embd, 4 * config.n_embd, rng)
        self.down = Linear(4 * config.n_embd, config.n_embd, rng)

    def forward(self, x: Tensor) -> Tensor:
        """Return the updated tokens, with the shape of x."""
        x = x + self.attn.forward(self.ln1.forward(x))
        return x + self.down.forward(self.up.forward(self.ln2.forward(x)).relu())


class GPT(Module):
    """A decoder-only Transformer that scores the next token at every position."""

    def __init__(self, config: Config) -> None:
        rng = np.random.default_rng(config.seed)
        self.config = config
        self.tok_emb = Tensor(
            rng.normal(0.0, 0.02, (config.vocab_size, config.n_embd)), requires_grad=True
        )
        self.pos_emb = Tensor(
            rng.normal(0.0, 0.02, (config.block_size, config.n_embd)), requires_grad=True
        )
        self.blocks = [Block(config, rng) for _ in range(config.n_layer)]
        self.ln_f = LayerNorm(config.n_embd)
        self.head = Linear(config.n_embd, config.vocab_size, rng)

    def _hidden(self, tokens: ArrayLike) -> Tensor:
        """Return the final vector of every new token, with shape [B, T, E]."""
        ids = _as_ids(tokens, self.config.vocab_size, "tokens")
        if ids.ndim != 2:
            raise ValueError("tokens must have shape [B, T]")
        if ids.shape[1] > self.config.block_size:
            raise ValueError(f"the model has only {self.config.block_size} positions")
        positions = np.arange(ids.shape[1])
        x = self.tok_emb.rows(ids) + self.pos_emb.rows(positions)
        for block in self.blocks:
            x = block.forward(x)
        return self.ln_f.forward(x)

    def forward(self, tokens: ArrayLike) -> Tensor:
        """Return next-token scores with shape [B, T, V] for the T given tokens."""
        return self.head.forward(self._hidden(tokens))


def train_step(model: Module, optimizer: Adam, x: ArrayLike, y: ArrayLike) -> float:
    """Update the model once on inputs x and targets y. Return the loss before the update."""
    loss = cross_entropy(model.forward(x), y)
    loss.backward()
    optimizer.step()
    return loss.item()


# ======================================================================
# Part 3: the follow-ups. Write these after the base tests pass.
# ======================================================================
class KVCache:
    """Follow-up B. Keys and values of every layer, each [B, H, cached_length, D]."""

    def __init__(self, n_layer: int) -> None:
        raise NotImplementedError("follow-up B")


def generate(
    model: GPT, prompt: ArrayLike, new_tokens: int, use_cache: bool = True
) -> IntArray:
    """Follow-up B. Return the prompt followed by new_tokens tokens."""
    raise NotImplementedError("follow-up B")


def encode_number(number: int, width: int) -> list[int]:
    """Follow-up A. Return the decimal digits of number, padded in front with zeros."""
    raise NotImplementedError("follow-up A")


class GPTClassifier(Module):
    """Follow-up A. The same Transformer with one label per sequence."""

    def __init__(self, config: Config, n_classes: int = 2, pool: str = "mean") -> None:
        raise NotImplementedError("follow-up A")
