"""s070: most visited position on a numbered track."""

from collections import defaultdict
from collections.abc import Sequence

_ASCII_DIGITS = frozenset("0123456789")


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(n: int, sprints: Sequence[int]) -> None:
    """Raise ValueError for bad input. A zero or negative index would misplace visits."""
    if not _is_int(n) or n < 1:
        raise ValueError("n must be an integer that is at least 1")
    if len(sprints) == 0:
        raise ValueError("sprints must hold at least one position")
    for position in sprints:
        if not _is_int(position) or not 1 <= position <= n:
            raise ValueError(f"position {position!r} is not an integer from 1 to {n}")


def _run_changes(n: int, sprints: Sequence[int]) -> list[int]:
    """changes[p] is the total at p minus the total at p - 1. Slot n + 1 is a spare."""
    changes = [0] * (n + 2)
    for start, end in zip(sprints, sprints[1:]):
        low, high = (start, end) if start <= end else (end, start)
        changes[low] += 1
        changes[high + 1] -= 1
    return changes


def _first_peak(n: int, changes: list[int]) -> int:
    """Return the smallest position whose running total is the highest."""
    best_position = 1
    best_total = total = changes[1]
    for position in range(2, n + 1):
        total += changes[position]
        if total > best_total:  # Strict, so the smaller position keeps a tie.
            best_total = total
            best_position = position
    return best_position


def most_visited(n: int, sprints: Sequence[int]) -> int:
    """Return the smallest position from 1 to n that has the most visits.

    Each neighboring pair in sprints is one run, and a run visits every position
    between its two ends, both ends included. With one value the answer is 1.
    Raise ValueError when n < 1, sprints is empty, or a value is not in 1..n.
    """
    _validate(n, sprints)
    return _first_peak(n, _run_changes(n, sprints))


def most_visited_long_track(n: int, sprints: Sequence[int]) -> int:
    """Return the same answer as most_visited, for n as large as 10**18.

    Raise ValueError in the same cases as most_visited.
    """
    _validate(n, sprints)
    changes: defaultdict[int, int] = defaultdict(int)
    for start, end in zip(sprints, sprints[1:]):
        changes[min(start, end)] += 1
        changes[max(start, end) + 1] -= 1

    best_position, best_total, total = 1, 0, 0
    for position in sorted(changes):
        total += changes[position]
        if total > best_total:
            best_position, best_total = position, total
    return best_position


def most_visited_single_trip(n: int, sprints: Sequence[int]) -> int:
    """Return the most visited position when all runs form one unbroken trip.

    A stop shared by two neighboring runs counts as one visit, not two. The
    smallest position wins a tie. With one value there are no runs, so the
    answer is 1. Raise ValueError in the same cases as most_visited.
    """
    _validate(n, sprints)
    changes = _run_changes(n, sprints)
    # Every stop except the first and the last was counted by two runs.
    for index in range(1, len(sprints) - 1):
        stop = sprints[index]
        changes[stop] -= 1
        changes[stop + 1] += 1
    return _first_peak(n, changes)


def answer_from_text(text: str) -> int:
    """Return most_visited for input text that holds n, k and then k positions.

    Any whitespace separates the numbers. Raise ValueError when a token has a
    character other than 0 to 9, or when the number of positions is not k.
    """
    tokens = text.split()
    if any(not _ASCII_DIGITS.issuperset(token) for token in tokens):
        raise ValueError("every token must use only the digits 0 to 9")
    if len(tokens) < 2:
        raise ValueError("the input must begin with n and k")
    n, k, *sprints = map(int, tokens)
    if len(sprints) != k:
        raise ValueError(f"expected {k} positions but found {len(sprints)}")
    return most_visited(n, sprints)


if __name__ == "__main__":
    import sys

    print(answer_from_text(sys.stdin.read()))
