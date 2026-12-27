"""u017: maximum jump score with steps of 1 or a prime ending in 3.

max_jump_score           the reported problem, fast enough for n = 10^5 in Python
max_jump_score_direct    the same answer from a simpler and slower method
best_jump_path           the score together with the visited indices
allowed_steps            the legal step lengths up to a limit
can_reach_end_by_primes  the second reported form (reachability, capped prime jumps)
"""

from bisect import bisect_right, insort
from typing import List, Sequence, Tuple


def _prime_flags(limit: int) -> bytearray:
    """Sieve of Eratosthenes: flags[x] is 1 exactly when x is prime, 0 <= x <= limit."""
    flags = bytearray([1]) * (limit + 1)
    flags[:2] = bytes(min(2, limit + 1))  # 0 and 1 are not prime
    p = 2
    while p * p <= limit:
        if flags[p]:
            flags[p * p :: p] = bytes(len(range(p * p, limit + 1, p)))
        p += 1
    return flags


def allowed_steps(longest: int) -> List[int]:
    """Return, in increasing order, every legal step length that is at most longest.

    The legal lengths are 1 and each prime whose last decimal digit is 3.
    Raise ValueError when longest is negative.
    """
    if longest < 0:
        raise ValueError("longest must be non-negative")
    if longest == 0:
        return []
    flags = _prime_flags(longest)
    return [1] + [p for p in range(3, longest + 1, 10) if flags[p]]


def max_jump_score_direct(arr: Sequence[int]) -> int:
    """Return the same value as max_jump_score. Intended for small inputs.

    Raise ValueError when arr is empty.
    """
    n = len(arr)
    if n == 0:
        raise ValueError("arr must not be empty")
    steps = allowed_steps(n - 1)
    best = [arr[0]] * n  # best[i] = best score of a path that ends on i
    usable = 0  # steps[:usable] are the lengths that fit before index i
    for i in range(1, n):
        if usable < len(steps) and steps[usable] == i:
            usable += 1
        best[i] = arr[i] + max(best[i - step] for step in steps[:usable])
    return best[-1]


def _solve(arr: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Return (best, came_from) for every index."""
    n = len(arr)
    if n == 0:
        raise ValueError("arr must not be empty")
    is_prime = _prime_flags(n)
    prime_steps = allowed_steps(n - 1)[1:]
    best = [arr[0]] * n
    came_from = [-1] * n

    # A prime step ends in 3, so its source has last digit (i - 3) mod 10.
    # ranked[r] holds (best[j], j) for processed j with j % 10 == r, ascending.
    ranked: List[List[Tuple[int, int]]] = [[] for _ in range(10)]
    ranked[0].append((arr[0], 0))

    for i in range(1, n):
        top, source = best[i - 1], i - 1  # the step of length 1 always exists
        fitting = bisect_right(prime_steps, i)
        probes_left = fitting
        for value, j in reversed(ranked[(i - 3) % 10]):
            if value <= top:
                break  # everything after this entry is no better either
            if probes_left == 0:
                # Unlucky input: check the legal steps one by one instead.
                for step in prime_steps[:fitting]:
                    if best[i - step] > top:
                        top, source = best[i - step], i - step
                break
            probes_left -= 1
            if is_prime[i - j]:
                top, source = value, j  # first legal source is the best one
                break
        best[i] = top + arr[i]
        came_from[i] = source
        insort(ranked[i % 10], (best[i], i))
    return best, came_from


def max_jump_score(arr: Sequence[int]) -> int:
    """Return the largest total score of a walk from index 0 to the last index.

    Each move goes right by 1 or by a prime whose last digit is 3. The score is
    the sum of arr over every visited index, both ends included.
    Raise ValueError when arr is empty.
    """
    return _solve(arr)[0][-1]


def best_jump_path(arr: Sequence[int]) -> Tuple[int, List[int]]:
    """Return (score, indices) for one best walk, with indices in visiting order.

    Any walk that reaches the maximum score is acceptable.
    Raise ValueError when arr is empty.
    """
    best, came_from = _solve(arr)
    path = []
    i = len(arr) - 1
    while i != -1:
        path.append(i)
        i = came_from[i]
    path.reverse()
    return best[-1], path


def can_reach_end_by_primes(nums: Sequence[int]) -> bool:
    """Return True when the last index can be reached from index 0.

    From index i you may move right by d only when d is prime and d <= nums[i].
    A single-element list is already at the end.
    Raise ValueError when nums is empty or holds a negative value.
    """
    n = len(nums)
    if n == 0:
        raise ValueError("nums must not be empty")
    if min(nums) < 0:
        raise ValueError("nums must not hold negative values")
    if n == 1:
        return True

    # Bit d of prime_bits is 1 exactly when d is prime. The text form reads from
    # the highest bit down, so the flags are reversed first.
    digits = _prime_flags(n - 1).translate(bytes([48, 49]) + bytes(254))
    prime_bits = int(digits[::-1], 2)

    # While index i is handled, bit d of good_bits is 1 when i + d can reach the end.
    good_bits = 1
    reaches = True
    for i in range(n - 2, -1, -1):
        good_bits <<= 1
        hits = good_bits & prime_bits
        # The lowest set bit is the shortest prime jump onto a good index.
        reaches = hits != 0 and (hits & -hits).bit_length() - 1 <= nums[i]
        if reaches:
            good_bits |= 1
    return reaches
