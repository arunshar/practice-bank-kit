"""a035: Longest uptime run after one fixed-length repair."""

from collections import deque
from typing import Iterable, List, Optional, Tuple


def _check_count(name: str, value: int) -> None:
    """Reject anything that is not a non-negative integer (bool included)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")


def _check_log(log: str) -> None:
    """Reject a log that is not a string of ASCII '0' and '1'."""
    if not isinstance(log, str) or log.count("0") + log.count("1") != len(log):
        raise ValueError("log must be a string of '0' and '1'")


def _longest_plain_run(log: str) -> int:
    """Longest run of '1' in the untouched log."""
    return max(map(len, log.split("0")))


def _best_block(log: str, k: int) -> Tuple[int, int]:
    """Best (length, smallest start) over all blocks. Needs 1 <= k <= len(log)."""
    n = len(log)
    best_length, best_start = 0, 0
    left_run = 0     # number of ones that end just before the block
    right_end = k    # first slot at or after the block that is not a joined '1'
    for start in range(n - k + 1):
        if start > 0:
            left_run = left_run + 1 if log[start - 1] == "1" else 0
        # right_end never moves back, so this inner loop is linear in total.
        right_end = max(right_end, start + k)
        while right_end < n and log[right_end] == "1":
            right_end += 1
        # left ones + the k repaired slots + right ones
        length = left_run + (right_end - start)
        if length > best_length:  # strict, so the smallest start wins a tie
            best_length, best_start = length, start
    return best_length, best_start


def longest_run_after_repair(log: str, k: int) -> int:
    """Return the longest run of '1' after at most one repair of exactly k slots.

    The repaired block must fit inside the log. Raise ValueError on bad input.
    """
    _check_log(log)
    _check_count("k", k)
    if k == 0 or k > len(log):
        return _longest_plain_run(log)
    # A repair never shortens a run, so skipping it cannot do better here.
    return _best_block(log, k)[0]


def longest_run_after_flips(log: str, k: int) -> int:
    """Return the longest run of '1' after turning any k or fewer zeros into ones.

    The chosen zeros do not need to be neighbors. Raise ValueError on bad input.
    """
    _check_log(log)
    _check_count("k", k)
    best = left = zeros = 0
    for right, slot in enumerate(log):
        zeros += slot == "0"
        while zeros > k:
            zeros -= log[left] == "0"
            left += 1
        best = max(best, right - left + 1)
    return best


def best_repair(log: str, k: int) -> Tuple[int, Optional[int]]:
    """Return (best length, start slot of the repaired block).

    The smallest start wins a tie. The start is None when no repair gives a
    longer run than the untouched log. Raise ValueError on bad input.
    """
    _check_log(log)
    _check_count("k", k)
    plain = _longest_plain_run(log)
    if k == 0 or k > len(log):
        return plain, None
    length, start = _best_block(log, k)
    return (length, start) if length > plain else (plain, None)


def longest_run_after_repairs(log: str, k: int, repairs: int) -> int:
    """Return the longest run of '1' after at most `repairs` repairs of k slots.

    Blocks may overlap, and each one must fit inside the log. Raise ValueError
    on bad input.
    """
    _check_log(log)
    _check_count("k", k)
    _check_count("repairs", repairs)
    n = len(log)
    if k == 0 or k > n or repairs == 0:
        return _longest_plain_run(log)

    # next_zero[i] is the first zero at or after i, or n when there is none.
    next_zero = [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        next_zero[i] = i if log[i] == "0" else next_zero[i + 1]

    # jump[p]: a repair at blocking zero p moves the blocker to this zero.
    jump: List[int] = [next_zero[min(n, p + k)] for p in range(n + 1)]
    # blocker[i]: the zero that ends a run started at i. Apply jump `repairs`
    # times by repeated squaring. More than n repairs can never help.
    blocker = next_zero[:]
    remaining = min(repairs, n)
    while remaining:
        if remaining & 1:
            blocker = [jump[p] for p in blocker]
        remaining >>= 1
        if remaining:
            jump = [jump[p] for p in jump]
    return max(end - start for start, end in enumerate(blocker))


def longest_run_from_stream(slots: Iterable[str], k: int) -> int:
    """Return the same value as longest_run_after_repair, reading slots once.

    `slots` yields '0' or '1' and may be a generator. Raise ValueError on bad
    input.
    """
    _check_count("k", k)
    # recent holds the plain run length after each of the last k+1 prefixes,
    # so recent[0] is the run that ends just before a block ending now.
    recent = deque([0])
    plain = 0         # run ending now, with no repair
    repaired = 0      # run ending now, with a finished repair inside or at its end
    best = 0
    seen = 0
    for slot in slots:
        if slot != "0" and slot != "1":
            raise ValueError("each slot must be '0' or '1'")
        seen += 1
        plain = plain + 1 if slot == "1" else 0
        recent.append(plain)
        if len(recent) > k + 1:
            recent.popleft()
        # An old repair survives only if this slot is up.
        repaired = repaired + 1 if slot == "1" and repaired else 0
        if 0 < k <= seen:
            repaired = max(repaired, recent[0] + k)
        best = max(best, plain, repaired)
    return best
