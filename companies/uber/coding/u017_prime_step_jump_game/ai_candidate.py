"""Maximum jump score with moves of length 1 or a prime ending in 3.

The score of an index depends only on earlier indices, so one left-to-right pass
is enough. Earlier indices are grouped by last digit and kept sorted by score,
which lets each step look at its most promising sources first.

Public functions:
    max_jump_score           best total from index 0 to the last index
    best_jump_path           the same total together with the visited indices
    allowed_steps            the legal move lengths up to a limit
    can_reach_end_by_primes  reachability with capped prime jumps
"""

from bisect import insort
from itertools import islice
from math import isqrt
from typing import List, Sequence, Tuple

# About one in four numbers ending in 3 is prime, so scans end after a few probes.
_MAX_PROBES = 512


def _prime_flags(limit: int) -> bytearray:
    """Return flags where flags[x] is 1 when x is prime, for 0 <= x <= limit."""
    flags = bytearray([1]) * (limit + 1)
    flags[:2] = bytes(min(2, limit + 1))
    for p in range(2, isqrt(limit)):
        if flags[p]:
            flags[p * p :: p] = bytes(len(range(p * p, limit + 1, p)))
    return flags


def allowed_steps(longest: int) -> List[int]:
    """Return every legal move length up to longest, in increasing order.

    Raise ValueError when longest is negative.
    """
    if longest < 0:
        raise ValueError("longest must be non-negative")
    if longest == 0:
        return []
    flags = _prime_flags(longest)
    return [1] + [p for p in range(3, longest + 1, 10) if flags[p]]


def _best_scores(arr: Sequence[int]) -> List[int]:
    """Return best, where best[i] is the top score of a walk that ends on i."""
    n = len(arr)
    if n == 0:
        raise ValueError("arr must not be empty")
    is_prime = _prime_flags(n - 1)
    best = [arr[0]] * n

    # ranked[r] holds (best[j], j) for every processed j with j % 10 == r, ascending.
    ranked: List[List[Tuple[int, int]]] = [[] for _ in range(10)]
    ranked[0].append((arr[0], 0))

    for i in range(1, n):
        top = best[i - 1]
        # A prime move ends in 3, so its source has last digit (i - 3) % 10.
        for value, j in islice(reversed(ranked[(i - 3) % 10]), _MAX_PROBES):
            if value <= top:
                break
            if is_prime[i - j]:
                top = value
                break
        best[i] = top + arr[i]
        insort(ranked[i % 10], (best[i], i))
    return best


def max_jump_score(arr: Sequence[int]) -> int:
    """Return the largest total of a walk from index 0 to the last index.

    Both ends count towards the total. Raise ValueError when arr is empty.
    """
    return _best_scores(arr)[-1]


def best_jump_path(arr: Sequence[int]) -> Tuple[int, List[int]]:
    """Return (score, indices) for one best walk, with indices in visiting order.

    The walk is rebuilt from the score table in O(n) time, so no parent array is
    needed. Raise ValueError when arr is empty.
    """
    best = _best_scores(arr)
    path = [len(arr) - 1]
    while path[-1] != 0:
        i = path[-1]
        needed = best[i] - arr[i]
        j = i - 1
        while best[j] != needed:
            j -= 1
        path.append(j)
    path.reverse()
    return best[-1], path


def can_reach_end_by_primes(nums: Sequence[int]) -> bool:
    """Return True when the last index can be reached from index 0.

    From index i a jump of length d is legal when d is prime and d <= nums[i].
    Raise ValueError when nums is empty or holds a negative value.
    """
    n = len(nums)
    if n == 0:
        raise ValueError("nums must not be empty")
    if min(nums) < 0:
        raise ValueError("nums must not hold negative values")
    if n == 1:
        return True

    # Bit d of prime_bits is set when d is prime.
    digits = "".join(map(str, _prime_flags(n - 1)))
    prime_bits = int(digits[::-1], 2)

    # While index i is handled, bit d of good is set when i + d can reach the end.
    good = 1
    reaches = True
    for i in range(n - 2, -1, -1):
        good <<= 1
        hits = good & prime_bits
        shortest = (hits & -hits).bit_length() - 1
        reaches = hits != 0 and shortest <= nums[i]
        if reaches:
            good |= 1
    return reaches
