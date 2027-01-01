"""o027: matrix multiplication split over simulated devices, with its backward pass.

A device is an index 0 .. world - 1. A value that lives on every device is a list
with one NumPy array per device. Devices exchange numbers only through Comm.

Shapes: N rows in the batch, D input features, M output features, H hidden features.
"""

from collections.abc import Callable, Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]


# ======================================================================
# Checks
# ======================================================================
def _array(value: ArrayLike, ndim: int, name: str) -> FloatArray:
    """Return a private float64 copy, or raise ValueError for a wrong type or shape."""
    raw = np.asarray(value)
    if raw.dtype.kind not in "iuf" or raw.ndim != ndim or raw.size == 0:
        raise ValueError(f"{name} must be a non-empty {ndim}-dimensional array of real numbers")
    return raw.astype(np.float64)


def _check_world(world: int) -> int:
    if isinstance(world, bool) or not isinstance(world, int) or world < 1:
        raise ValueError("world must be a positive integer")
    return world


def _per_device(parts: Sequence[ArrayLike], widths: Sequence[int], name: str) -> list[FloatArray]:
    """Check one matrix per device: device r has widths[r] columns, and all share N."""
    if len(parts) != len(widths):
        raise ValueError(f"{name} needs exactly one array per device")
    arrays = [_array(part, 2, name) for part in parts]
    rows = arrays[0].shape[0]
    for array, width in zip(arrays, widths):
        if array.shape != (rows, width):
            raise ValueError(f"{name} has shape {array.shape}, expected {(rows, width)}")
    return arrays


# ======================================================================
# Part 1: one device
# ======================================================================
def dense_grads(x: ArrayLike, weight: ArrayLike, dy: ArrayLike) -> tuple[FloatArray, FloatArray]:
    """Return (dL/dx, dL/dweight) for y = x @ weight, where dy is dL/dy."""
    x_arr, w_arr, dy_arr = _array(x, 2, "x"), _array(weight, 2, "weight"), _array(dy, 2, "dy")
    if x_arr.shape[1] != w_arr.shape[0] or dy_arr.shape != (x_arr.shape[0], w_arr.shape[1]):
        raise ValueError("the shapes of x, weight and dy do not fit together")
    return dy_arr @ w_arr.T, x_arr.T @ dy_arr


# ======================================================================
# Part 2: shards and messages
# ======================================================================
def shard_bounds(size: int, world: int) -> list[tuple[int, int]]:
    """Return one half-open range (start, stop) per device, in device order.

    The ranges are consecutive and cover 0 .. size - 1. Their lengths differ by at
    most one, and the longer ranges come first. Raise ValueError unless
    1 <= world <= size.
    """
    _check_world(world)
    if isinstance(size, bool) or not isinstance(size, int) or size < world:
        raise ValueError("size must be an integer that is at least world")
    base, extra = divmod(size, world)
    bounds = []
    start = 0
    for rank in range(world):
        stop = start + base + (1 if rank < extra else 0)
        bounds.append((start, stop))
        start = stop
    return bounds


class Comm:
    """The only channel between the simulated devices.

    calls lists the name of every operation so far, in order.
    """

    def __init__(self, world: int) -> None:
        self.world = _check_world(world)
        self.calls: list[str] = []

    def all_reduce_sum(self, parts: Sequence[FloatArray]) -> list[FloatArray]:
        """Return, for every device, its own copy of the elementwise sum of all parts.

        Raise ValueError when the number of parts or their shapes do not fit.
        """
        if len(parts) != self.world or any(p.shape != parts[0].shape for p in parts):
            raise ValueError("all_reduce_sum needs one array per device, all of one shape")
        self.calls.append("all_reduce_sum")
        total = np.sum(np.stack(parts), axis=0)
        return [total.copy() for _ in range(self.world)]

    def all_gather_columns(self, parts: Sequence[FloatArray]) -> list[FloatArray]:
        """Return, for every device, its own copy of the parts joined along the columns.

        The parts are joined in device order. Raise ValueError when the number of
        parts or their row counts do not fit.
        """
        if len(parts) != self.world or any(
            p.ndim != 2 or p.shape[0] != parts[0].shape[0] for p in parts
        ):
            raise ValueError("all_gather_columns needs one matrix per device, all with N rows")
        self.calls.append("all_gather_columns")
        whole = np.concatenate(parts, axis=1)
        return [whole.copy() for _ in range(self.world)]


# ======================================================================
# Part 3: the two sharded layers
# ======================================================================
class ColumnShardedLinear:
    """y = x @ weight + bias, where each device stores consecutive columns of weight.

    weights[r] and biases[r] belong to device r, and biases is None without a bias.
    weight_grads[r] and bias_grads[r] have the same shapes and start at zero.
    With gather_output=False the output stays split by columns over the devices.
    """

    def __init__(
        self,
        weight: ArrayLike,
        world: int,
        bias: ArrayLike | None = None,
        gather_output: bool = True,
        comm: Comm | None = None,
    ) -> None:
        w = _array(weight, 2, "weight")
        self.in_features, self.out_features = w.shape
        self.bounds = shard_bounds(self.out_features, world)
        self.world = world
        self.gather_output = gather_output
        self.comm = _pick_comm(comm, world)
        self.weights = [w[:, a:b].copy() for a, b in self.bounds]
        self.biases: list[FloatArray] | None = None
        if bias is not None:
            full = _bias(bias, self.out_features)
            self.biases = [full[a:b].copy() for a, b in self.bounds]
        self._saved_x: list[FloatArray] | None = None
        self.zero_grad()

    def zero_grad(self) -> None:
        """Set every stored gradient to zero."""
        self.weight_grads = [np.zeros_like(w) for w in self.weights]
        self.bias_grads = None if self.biases is None else [np.zeros_like(b) for b in self.biases]

    def forward(self, x_copies: Sequence[ArrayLike]) -> list[FloatArray]:
        """Take the full x on every device and return y on every device.

        Each entry is the full y, or only the columns of that device when
        gather_output is False.
        """
        xs = _per_device(x_copies, [self.in_features] * self.world, "x")
        self._saved_x = xs
        local = [xs[r] @ self.weights[r] for r in range(self.world)]
        if self.biases is not None:
            local = [y + b for y, b in zip(local, self.biases)]
        return self.comm.all_gather_columns(local) if self.gather_output else local

    def backward(self, dy: Sequence[ArrayLike]) -> list[FloatArray]:
        """Take dL/dy in the layout of the forward output and return dL/dx.

        Every device gets the full dL/dx. The parameter gradients are added to the
        stored ones. Raise RuntimeError without a new forward call before it.
        """
        if self._saved_x is None:
            raise RuntimeError("call forward before backward")
        full = [self.out_features] * self.world
        widths = full if self.gather_output else [b - a for a, b in self.bounds]
        grads = _per_device(dy, widths, "dy")
        if grads[0].shape[0] != self._saved_x[0].shape[0]:
            raise ValueError("dy and x have different numbers of rows")
        if self.gather_output:
            # Every device already holds the same full gradient, so it only slices.
            grads = [g[:, a:b] for g, (a, b) in zip(grads, self.bounds)]
        partial = []
        for r in range(self.world):
            self.weight_grads[r] += self._saved_x[r].T @ grads[r]
            if self.bias_grads is not None:
                self.bias_grads[r] += grads[r].sum(axis=0)
            partial.append(grads[r] @ self.weights[r].T)
        self._saved_x = None
        # x was used by every device, so its gradient is the sum over the devices.
        return self.comm.all_reduce_sum(partial)

    def full_grads(self) -> tuple[FloatArray, FloatArray | None]:
        """Return (weight gradient, bias gradient) of the unsplit layer."""
        bias = None if self.bias_grads is None else np.concatenate(self.bias_grads)
        return np.concatenate(self.weight_grads, axis=1), bias


class RowShardedLinear:
    """y = x @ weight + bias, where each device stores consecutive rows of weight.

    weights[r] belongs to device r. biases[r] is a full copy of the bias on device r,
    and biases is None without a bias. weight_grads[r] and bias_grads[r] have the same
    shapes and start at zero. With input_is_sharded=True device r receives only the
    columns of x that match its rows of weight.
    """

    def __init__(
        self,
        weight: ArrayLike,
        world: int,
        bias: ArrayLike | None = None,
        input_is_sharded: bool = False,
        comm: Comm | None = None,
    ) -> None:
        w = _array(weight, 2, "weight")
        self.in_features, self.out_features = w.shape
        self.bounds = shard_bounds(self.in_features, world)
        self.world = world
        self.input_is_sharded = input_is_sharded
        self.comm = _pick_comm(comm, world)
        self.weights = [w[a:b].copy() for a, b in self.bounds]
        self.biases: list[FloatArray] | None = None
        if bias is not None:
            full = _bias(bias, self.out_features)
            self.biases = [full.copy() for _ in range(world)]
        self._saved_x: list[FloatArray] | None = None
        self.zero_grad()

    def zero_grad(self) -> None:
        """Set every stored gradient to zero."""
        self.weight_grads = [np.zeros_like(w) for w in self.weights]
        self.bias_grads = None if self.biases is None else [np.zeros_like(b) for b in self.biases]

    def forward(self, x: Sequence[ArrayLike]) -> list[FloatArray]:
        """Take x on every device and return the full y on every device.

        Each entry of x is the full x, or only the columns of that device when
        input_is_sharded is True.
        """
        full = [self.in_features] * self.world
        widths = [b - a for a, b in self.bounds] if self.input_is_sharded else full
        xs = _per_device(x, widths, "x")
        if not self.input_is_sharded:
            xs = [v[:, a:b] for v, (a, b) in zip(xs, self.bounds)]
        self._saved_x = xs
        ys = self.comm.all_reduce_sum([xs[r] @ self.weights[r] for r in range(self.world)])
        if self.biases is not None:
            # The bias comes after the sum. Before it, the bias would count world times.
            ys = [y + b for y, b in zip(ys, self.biases)]
        return ys

    def backward(self, dy_copies: Sequence[ArrayLike]) -> list[FloatArray]:
        """Take the full dL/dy on every device and return dL/dx in the layout of x.

        The parameter gradients are added to the stored ones. Raise RuntimeError
        without a new forward call before it.
        """
        if self._saved_x is None:
            raise RuntimeError("call forward before backward")
        grads = _per_device(dy_copies, [self.out_features] * self.world, "dy")
        if grads[0].shape[0] != self._saved_x[0].shape[0]:
            raise ValueError("dy and x have different numbers of rows")
        local = []
        for r in range(self.world):
            # dy is already the full gradient on every device, so no message is needed.
            self.weight_grads[r] += self._saved_x[r].T @ grads[r]
            if self.bias_grads is not None:
                self.bias_grads[r] += grads[r].sum(axis=0)
            local.append(grads[r] @ self.weights[r].T)
        self._saved_x = None
        return local if self.input_is_sharded else self.comm.all_gather_columns(local)

    def full_grads(self) -> tuple[FloatArray, FloatArray | None]:
        """Return (weight gradient, bias gradient) of the unsplit layer."""
        bias = None if self.bias_grads is None else self.bias_grads[0].copy()
        return np.concatenate(self.weight_grads, axis=0), bias


def _pick_comm(comm: Comm | None, world: int) -> Comm:
    if comm is None:
        return Comm(world)
    if comm.world != world:
        raise ValueError("comm and the layer have different numbers of devices")
    return comm


def _bias(bias: ArrayLike, size: int) -> FloatArray:
    full = _array(bias, 1, "bias")
    if full.shape != (size,):
        raise ValueError(f"bias must have {size} entries")
    return full


# ======================================================================
# Part 4: two layers together, a shape table, and a gradient check
# ======================================================================
class ShardedMLP:
    """y = max(x @ w1 + b1, 0) @ w2 + b2, with w1 split by columns and w2 by rows.

    first and second are the two sharded layers, and comm is the channel they share.
    """

    def __init__(
        self, w1: ArrayLike, b1: ArrayLike, w2: ArrayLike, b2: ArrayLike, world: int
    ) -> None:
        self.comm = Comm(world)
        self.first = ColumnShardedLinear(w1, world, b1, gather_output=False, comm=self.comm)
        self.second = RowShardedLinear(w2, world, b2, input_is_sharded=True, comm=self.comm)
        if self.first.out_features != self.second.in_features:
            raise ValueError("w1 and w2 do not fit together")
        self._active: list[NDArray[np.bool_]] | None = None

    def zero_grad(self) -> None:
        """Set every stored gradient to zero."""
        self.first.zero_grad()
        self.second.zero_grad()

    def forward(self, x_copies: Sequence[ArrayLike]) -> list[FloatArray]:
        """Take the full x on every device and return the full y on every device."""
        hidden = self.first.forward(x_copies)
        self._active = [h > 0 for h in hidden]
        return self.second.forward([np.maximum(h, 0.0) for h in hidden])

    def backward(self, dy_copies: Sequence[ArrayLike]) -> list[FloatArray]:
        """Take the full dL/dy on every device and return the full dL/dx on every device.

        The slope of max(h, 0) at h = 0 counts as 0. Raise RuntimeError without a new
        forward call before it.
        """
        if self._active is None:
            raise RuntimeError("call forward before backward")
        d_hidden = self.second.backward(dy_copies)
        d_hidden = [g * active for g, active in zip(d_hidden, self._active)]
        self._active = None
        return self.first.backward(d_hidden)


def mlp_shapes(n: int, d: int, h: int, m: int, world: int) -> dict[str, list[tuple[int, ...]]]:
    """Return the shapes that one forward and backward pass of ShardedMLP has per device.

    Each entry maps a name to one shape per device. The sizes are N = n, D = d, H = h and
    M = m. Names that start with d_ are gradients. Raise ValueError unless n, d and m are
    positive integers and 1 <= world <= h.
    """
    for size in (n, d, m):
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            raise ValueError("n, d and m must be positive integers")
    widths = [stop - start for start, stop in shard_bounds(h, world)]
    weights = {
        "w1": [(d, k) for k in widths],
        "b1": [(k,) for k in widths],
        "w2": [(k, m) for k in widths],
        "b2": [(m,)] * world,
    }
    values = {"x": [(n, d)] * world, "hidden": [(n, k) for k in widths], "y": [(n, m)] * world}
    table = {**values, **weights}
    table.update({f"d_{name}": list(shapes) for name, shapes in table.items()})
    return table


def numerical_gradient(
    loss: Callable[[FloatArray], float], point: ArrayLike, eps: float = 1e-5
) -> FloatArray:
    """Return an estimate of the gradient of loss at point, with the shape of point.

    The estimate calls only loss, and it does not change point.
    """
    if not eps > 0:
        raise ValueError("eps must be positive")
    base = np.array(point, dtype=np.float64)
    grad = np.zeros_like(base)
    for index in np.ndindex(base.shape):
        above, below = base.copy(), base.copy()
        above[index] += eps
        below[index] -= eps
        grad[index] = (loss(above) - loss(below)) / (2 * eps)
    return grad
