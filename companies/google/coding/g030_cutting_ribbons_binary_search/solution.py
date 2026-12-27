"""g030: Cutting Ribbons, the largest equal piece length.

Base problem: given board lengths and a target count k, return the largest
integer length L such that sum(w // L for w in boards) >= k, or 0 if no
positive L works.

Variants implemented here:
  * max_piece_length            integer lengths, binary search on the answer
  * max_piece_length_real       real lengths, fixed-iteration bisection
  * max_piece_length_real_eps   real lengths, epsilon-stopped bisection
  * max_piece_length_exact      real lengths, exact answer as a Fraction
"""

from __future__ import annotations

import heapq
import math
from fractions import Fraction
from typing import Sequence


def _check_k(k: int) -> None:
    """Reject a non-positive target, since 'at least 0 pieces' is meaningless."""
    if k < 1:
        raise ValueError("k must be a positive integer")


def count_pieces(boards: Sequence[int], length: int) -> int:
    """Number of whole pieces of the given integer length (length >= 1)."""
    return sum(w // length for w in boards)


def max_piece_length(boards: Sequence[int], k: int) -> int:
    """Largest integer L with count_pieces(boards, L) >= k, else 0.

    The feasibility test is monotone: if L works, every smaller length works.
    So we binary search for the last feasible value in [1, max(boards)].
    Time O(n log M) with M = max(boards). Space O(1) extra.
    """
    _check_k(k)
    if not boards:
        return 0
    lo, hi = 1, max(boards)  # a piece can never be longer than the longest board
    best = 0  # stays 0 if even L = 1 fails
    while lo <= hi:
        mid = (lo + hi) // 2
        if count_pieces(boards, mid) >= k:
            best = mid  # mid is feasible, so try something longer
            lo = mid + 1
        else:
            hi = mid - 1  # mid is too long, so every longer length fails too
    return best


def _count_real(boards: Sequence[float], length: float) -> int:
    """Number of whole pieces of a real length (length > 0)."""
    return sum(int(w // length) for w in boards)


def _feasible_start(boards: Sequence[float], k: int) -> float:
    """Return a positive length that surely gives at least k pieces.

    Call it only when the total board length is positive. The longest board
    alone gives k pieces of length max(boards) / k, so the answer is never
    below that value. Float division can round it up by half a unit in the
    last place, so the loop steps down one float at a time until the count
    really reaches k. It needs at most a step or two.
    """
    lo = max(boards) / k
    while lo > 0.0 and _count_real(boards, lo) < k:
        lo = math.nextafter(lo, 0.0)
    return lo


def max_piece_length_real(
    boards: Sequence[float], k: int, iterations: int = 100
) -> float:
    """Real-valued variant, ended by a fixed number of bisection steps.

    Invariant: lo is always a feasible positive length, and hi is always
    infeasible. Each step halves the gap, so 100 steps shrink it by 2**-100,
    which is far below double precision for any realistic input.
    Time O(n * iterations). Returns lo, which never overshoots the answer.
    """
    _check_k(k)
    total = sum(boards)
    if total <= 0:
        return 0.0
    lo = _feasible_start(boards, k)
    # The answer is at most max(boards) and at most total / k, so this is a
    # safe infeasible upper end once we nudge it up.
    hi = min(max(boards), total / k) * 2.0 + 1.0
    for _ in range(iterations):
        mid = (lo + hi) / 2.0
        if mid <= lo or mid >= hi:
            break  # floating point cannot split the interval any further
        if _count_real(boards, mid) >= k:
            lo = mid
        else:
            hi = mid
    return lo


def max_piece_length_real_eps(
    boards: Sequence[float], k: int, eps: float = 1e-9
) -> float:
    """Real-valued variant, ended when the interval is shorter than eps.

    Steps needed: about log2(range / eps). The result is within eps below
    the exact answer, because lo stays feasible and hi stays infeasible.
    lo starts at a feasible positive length, so the result stays positive
    even when the exact answer is smaller than eps.
    """
    _check_k(k)
    if eps <= 0:
        raise ValueError("eps must be positive")
    total = sum(boards)
    if total <= 0:
        return 0.0
    lo = _feasible_start(boards, k)
    hi = min(max(boards), total / k) * 2.0 + 1.0
    while hi - lo > eps:
        mid = (lo + hi) / 2.0
        if mid <= lo or mid >= hi:
            break  # guard against an eps smaller than float spacing
        if _count_real(boards, mid) >= k:
            lo = mid
        else:
            hi = mid
    return lo


def max_piece_length_exact(boards: Sequence[int], k: int) -> Fraction:
    """Exact real answer as a Fraction, by a k-way merge.

    Key fact: count(L) = #{(i, j) : boards[i] / j >= L}. So the answer is the
    k-th largest value in the multiset {boards[i] / j : j >= 1}. A max-heap
    holding the next candidate per board pops them in descending order.
    Time O((n + k) log n). Use it only when k is modest.
    """
    _check_k(k)
    heap: list[tuple[Fraction, int, int]] = []
    for i, w in enumerate(boards):
        if w > 0:
            heap.append((-Fraction(w, 1), i, 1))
    if not heap:
        return Fraction(0)
    heapq.heapify(heap)
    value = Fraction(0)
    for _ in range(k):
        neg, i, j = heapq.heappop(heap)
        value = -neg
        # Next candidate from the same board: cut it into j + 1 pieces.
        heapq.heappush(heap, (-Fraction(boards[i], j + 1), i, j + 1))
    return value


if __name__ == "__main__":
    print(max_piece_length([9, 7, 5], 3))  # 5
    print(max_piece_length([9, 7, 5], 4))  # 4
    print(max_piece_length_real([9, 7, 5], 4))  # 4.5
    print(max_piece_length_exact([9, 7, 5], 4))  # 9/2
