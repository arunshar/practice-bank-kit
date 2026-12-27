"""Prefix matrix products: forward, hand-written backward, and a parallel scan.

W, P, dP and dW all have shape (N, D, D), and P[i] = W[0] @ W[1] @ ... @ W[i].
dP[i] is dL/dP[i] and dW[i] is dL/dW[i] for some scalar loss L.
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

import numpy as np

Level = Tuple[int, np.ndarray]


# ---------------------------------------------------------------- validation

def _as_stack(name: str, value: Any) -> np.ndarray:
    """Return value as a floating (N, D, D) array, or raise ValueError."""
    array = np.asarray(value)
    if array.ndim != 3 or array.shape[1] != array.shape[2]:
        raise ValueError(f"{name} must have shape (N, D, D), got {array.shape}")
    if array.dtype.kind in "biu":
        return array.astype(np.float64)
    if array.dtype.kind != "f":
        raise ValueError(f"{name} must hold real numbers, got {array.dtype}")
    return array


def _is_same_buffer(a: np.ndarray, b: np.ndarray) -> bool:
    """True when a[idx] and b[idx] are the same memory cell for every idx."""
    # The stride of an axis of length 1 is never used, so it may differ.
    return (
        a.shape == b.shape
        and all(x == y for n, x, y in zip(a.shape, a.strides, b.strides) if n > 1)
        and a.dtype == b.dtype
        and a.__array_interface__["data"][0] == b.__array_interface__["data"][0]
    )


def _transpose(stack: np.ndarray) -> np.ndarray:
    """Transpose every matrix in a stack (a view, no copy)."""
    return np.swapaxes(stack, -1, -2)


# ------------------------------------------------- parts 1 and 2: the forward

def prefix_products_out(W: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Fill the caller's array P with P[i] = W[0] @ ... @ W[i] and return P.

    P may be W itself, and then W ends up holding the prefix products.
    Raise ValueError when W is not (N, D, D), when P is not a floating NumPy
    array of the same shape that can hold W's values without loss, or when P
    overlaps W in any way other than being the same array.
    When N is 0, return P unchanged.
    """
    W = _as_stack("W", W)
    if not isinstance(P, np.ndarray) or P.shape != W.shape:
        raise ValueError("P must be a NumPy array with the same shape as W")
    if P.dtype.kind != "f" or not np.can_cast(W.dtype, P.dtype, "safe"):
        raise ValueError(f"P with dtype {P.dtype} cannot hold {W.dtype} products")
    # A shifted view such as P = buf[1:], W = buf[:-1] would destroy W[i + 1]
    # while slot i is written, so only a full alias is allowed.
    if np.shares_memory(W, P) and not _is_same_buffer(W, P):
        raise ValueError("P must be W itself or must not overlap W")

    if len(W) == 0:
        return P
    P[0] = W[0]
    for i in range(1, len(W)):
        # W[i] is read before slot i is written. When P is W, the output is
        # also an operand, and NumPy then buffers this one matrix for us.
        np.matmul(P[i - 1], W[i], out=P[i])
    return P


def prefix_products(W: np.ndarray) -> np.ndarray:
    """Return a new array P and leave W unchanged.

    P[i] is W[0] @ ... @ W[i]. P keeps W's floating dtype, and integer input gives float64.
    Raise ValueError when W is not (N, D, D).
    """
    W = _as_stack("W", W)
    return prefix_products_out(W, np.empty_like(W))


# -------------------------------------------------------- part 3: the backward

def prefix_products_backward(
    W: np.ndarray, dP: np.ndarray, P: Optional[np.ndarray] = None
) -> np.ndarray:
    """Return dW, where dW[i] = dL/dW[i], given dP[i] = dL/dP[i].

    W is the original input of the forward pass. P is the forward output if
    the caller kept it, and it is computed again when it is None.
    No argument is changed. Raise ValueError when the shapes are not all the
    same (N, D, D).
    """
    W = _as_stack("W", W)
    dP = _as_stack("dP", dP)
    if dP.shape != W.shape:
        raise ValueError("W and dP must have the same shape")
    if P is None:
        P = prefix_products(W)
    else:
        P = _as_stack("P", P)
        if P.shape != W.shape:
            raise ValueError("W and P must have the same shape")

    n, d, _ = W.shape
    dW = np.empty(W.shape, dtype=np.result_type(W, dP))
    # adjoint is the full gradient of L with respect to P[i]: the direct part
    # dP[i] plus everything that reaches L through P[i + 1], P[i + 2], ...
    adjoint = np.zeros((d, d), dtype=dW.dtype)
    for i in range(n - 1, -1, -1):
        adjoint = adjoint + dP[i]
        if i == 0:
            dW[0] = adjoint  # P[0] = W[0], so the left factor is I
        else:
            dW[i] = P[i - 1].T @ adjoint
            adjoint = adjoint @ W[i].T
    return dW


# --------------------------------------------- part 4: the Hillis-Steele scan

def hillis_steele_scan_forward(W: np.ndarray) -> Tuple[np.ndarray, List[Level]]:
    """Return (P, levels) and leave W unchanged.

    P[i] is W[0] @ ... @ W[i].
    levels has one (step, old) pair per parallel round, in the order in which
    the rounds ran. old is the whole (N, D, D) array as it was before that
    round. Later changes to W or to P must not change levels.
    Raise ValueError when W is not (N, D, D).
    """
    current = _as_stack("W", W).copy()  # the cache must not alias W
    levels: List[Level] = []
    step = 1
    while step < len(current):
        new = np.empty_like(current)
        new[:step] = current[:step]  # these prefixes are already complete
        # Lower index on the left. Every product reads only `current`, so all
        # of them could run at the same time.
        np.matmul(current[:-step], current[step:], out=new[step:])
        levels.append((step, current))
        current = new
        step *= 2
    return current, levels


def _check_levels(levels: List[Level], dP: np.ndarray) -> np.ndarray:
    """Return dP as an array after checking that levels belong to its shape."""
    dP = _as_stack("dP", dP)
    expected = []
    step = 1
    while step < len(dP):
        expected.append(step)
        step *= 2
    if [s for s, _ in levels] != expected:
        raise ValueError("levels do not match the length of dP")
    if any(old.shape != dP.shape for _, old in levels):
        raise ValueError("levels and dP must have the same shape")
    return dP


def hillis_steele_scan_backward(levels: List[Level], dP: np.ndarray) -> np.ndarray:
    """Return dW given the levels from hillis_steele_scan_forward and dP.

    No argument is changed. Raise ValueError when levels cannot belong to an
    input with the shape of dP.
    """
    dP = _check_levels(levels, dP)
    grad = dP.copy()
    for step, old in reversed(levels):
        grad_old = np.zeros(grad.shape, dtype=np.result_type(grad, old))
        for i in range(len(grad)):
            if i < step:  # new[i] = old[i]
                grad_old[i] += grad[i]
            else:  # new[i] = old[i - step] @ old[i]
                grad_old[i - step] += grad[i] @ old[i].T
                grad_old[i] += old[i - step].T @ grad[i]
        grad = grad_old
    return grad


# ------------------------------------------------------------------- variants

def matmul_into_right(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Overwrite the (D, D) array B with A @ B and return B.

    The function must not allocate a second D x D matrix.
    The result is rounded to the dtype of B. Raise ValueError when the shapes
    differ or are not square, when A is not real, when B is not a floating
    NumPy array, or when A and B overlap in memory.
    """
    A = np.asarray(A)
    if A.dtype.kind not in "biuf":
        raise ValueError(f"A must hold real numbers, got {A.dtype}")
    if not isinstance(B, np.ndarray) or B.dtype.kind != "f":
        raise ValueError("B must be a floating NumPy array")
    if A.ndim != 2 or A.shape[0] != A.shape[1] or A.shape != B.shape:
        raise ValueError("A and B must both have shape (D, D)")
    if np.shares_memory(A, B):
        raise ValueError("A and B must not overlap")
    for col in range(B.shape[1]):
        # Column col of the result needs only column col of B. The right-hand
        # side is a fresh vector, so B is fully read before it is written.
        B[:, col] = A @ B[:, col]
    return B


def hillis_steele_scan_backward_batched(
    levels: List[Level], dP: np.ndarray
) -> np.ndarray:
    """Return the same dW as hillis_steele_scan_backward.

    There must be no Python loop over the N matrices.
    """
    dP = _check_levels(levels, dP)
    grad = dP.copy()
    for step, old in reversed(levels):
        left, right, upstream = old[:-step], old[step:], grad[step:]
        grad_old = np.zeros(grad.shape, dtype=np.result_type(grad, old))
        grad_old[:step] = grad[:step]
        # The two slices overlap each other, so these must be additions.
        grad_old[:-step] += upstream @ _transpose(right)
        grad_old[step:] += _transpose(left) @ upstream
        grad = grad_old
    return grad
