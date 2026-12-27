"""b035: delete a block of k elements so that even and odd sums match.

Notation used in every function:
  B[t] is the alternating prefix sum, which is the sum at even indices minus
  the sum at odd indices over nums[0..t-1]. So B[0] = 0 and B[n] covers it all.

A block [l, r) with r = l + k is valid when
  B[l] + s * (B[n] - B[r]) == 0,   where s = +1 for even k and -1 for odd k.
"""

from collections import deque
from typing import Deque, Dict, List, Optional, Sequence, Tuple

NO_BLOCK = -1


def _check_k(k: int, n: int) -> None:
    """Raise ValueError unless k is an integer with 1 <= k <= n."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    if not 1 <= k <= n:
        raise ValueError(f"k must satisfy 1 <= k <= {n}, got {k}")


def alternating_prefix(nums: Sequence[int]) -> List[int]:
    """Return B, a list of length len(nums) + 1."""
    balance = [0]
    for index, value in enumerate(nums):
        signed = value if index % 2 == 0 else -value
        balance.append(balance[-1] + signed)
    return balance


def balanced_block_starts(nums: Sequence[int], k: int) -> List[int]:
    """Return every valid start in increasing order. O(n) time and space."""
    n = len(nums)
    _check_k(k, n)
    balance = alternating_prefix(nums)
    # A left shift by k keeps each suffix parity for even k and flips it for odd k.
    shift_sign = 1 if k % 2 == 0 else -1
    return [
        start
        for start in range(n - k + 1)
        if balance[start] + shift_sign * (balance[n] - balance[start + k]) == 0
    ]


def smallest_balanced_block(
    nums: Sequence[int], k: int, allow_full_deletion: bool = True
) -> int:
    """Base problem: return the smallest valid start, or -1 when none exists.

    An empty remainder has sums 0 and 0, so k == n gives start 0 by default.
    With allow_full_deletion=False, k == n gives -1.
    O(n) time and O(n) space.
    """
    n = len(nums)
    _check_k(k, n)
    if k == n and not allow_full_deletion:
        return NO_BLOCK
    balance = alternating_prefix(nums)
    shift_sign = 1 if k % 2 == 0 else -1
    for start in range(n - k + 1):  # n - k is the last start that fits
        suffix = balance[n] - balance[start + k]
        if balance[start] + shift_sign * suffix == 0:
            return start
    return NO_BLOCK


def smallest_balanced_block_constant_space(nums: Sequence[int], k: int) -> int:
    """Same answer with O(1) extra space and O(n - k + 1) time.

    Only the kept elements are read. The elements that lie inside every
    possible block (indices n-k .. k-1, when that range exists) are not read.
    """
    n = len(nums)
    _check_k(k, n)
    shift_sign = 1 if k % 2 == 0 else -1

    prefix = 0  # B[start]
    suffix = 0  # B[n] - B[start + k]
    for index in range(k, n):
        suffix += nums[index] if index % 2 == 0 else -nums[index]

    for start in range(n - k + 1):
        if prefix + shift_sign * suffix == 0:
            return start
        if start == n - k:
            break  # the block already touches the right end
        # Slide by one: nums[start] joins the prefix, nums[start+k] leaves the suffix.
        entering, leaving = nums[start], nums[start + k]
        prefix += entering if start % 2 == 0 else -entering
        suffix -= leaving if (start + k) % 2 == 0 else -leaving
    return NO_BLOCK


def count_balanced_blocks(nums: Sequence[int], k: int = 1) -> int:
    """Counting variant. The default k = 1 is the single-deletion problem."""
    return len(balanced_block_starts(nums, k))


def shortest_balanced_block(nums: Sequence[int]) -> Optional[Tuple[int, int]]:
    """Extension: k is free. Return (start, length) of a shortest valid block.

    The length is at least 1. Ties go to the smallest start. Deleting the whole
    array is allowed, so every nonempty array has an answer. An empty array has
    no block, so the result is None. Expected O(n) time and O(n) space.
    """
    n = len(nums)
    balance = alternating_prefix(nums)
    total = balance[n]
    # nearest[p][v] is the smallest end r > start with r % 2 == p and B[r] == v.
    nearest: Tuple[Dict[int, int], Dict[int, int]] = ({}, {})
    best: Optional[Tuple[int, int]] = None

    for start in range(n - 1, -1, -1):
        end = start + 1
        nearest[end % 2][balance[end]] = end
        parity = start % 2
        candidates = (
            nearest[parity].get(balance[start] + total),  # even length
            nearest[1 - parity].get(total - balance[start]),  # odd length
        )
        for block_end in candidates:
            if block_end is None:
                continue
            length = block_end - start
            # "<=" lets a smaller start replace an equal length.
            if best is None or length <= best[1]:
                best = (start, length)
    return best


class BalancedBlockStream:
    """Extension: values arrive one at a time and k is fixed.

    After any append, answer() gives the smallest valid start for the values
    seen so far. Rewriting the condition puts the unknown total on one side:
        B[l] - s * B[l + k] == -s * B[n]
    The left side is known once element l + k - 1 arrives, so the first start
    for each left-side value goes into a hash map.
    append and answer take expected O(1) time. The memory is O(n) at worst.
    """

    def __init__(self, k: int) -> None:
        if isinstance(k, bool) or not isinstance(k, int) or k < 1:
            raise ValueError("k must be a positive integer")
        self._k = k
        self._shift_sign = 1 if k % 2 == 0 else -1
        self._count = 0
        self._balance = 0
        # The last k + 1 prefix values, so the oldest is B[count - k].
        self._window: Deque[int] = deque([0], maxlen=k + 1)
        self._first_start: Dict[int, int] = {}

    def append(self, value: int) -> None:
        self._balance += value if self._count % 2 == 0 else -value
        self._count += 1
        self._window.append(self._balance)
        if self._count >= self._k:
            key = self._window[0] - self._shift_sign * self._balance
            self._first_start.setdefault(key, self._count - self._k)

    def answer(self) -> int:
        """Return the smallest valid start or -1. Needs at least k values."""
        if self._count < self._k:
            raise ValueError("fewer than k values have arrived")
        return self._first_start.get(-self._shift_sign * self._balance, NO_BLOCK)
