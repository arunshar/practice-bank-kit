"""s144: minimum cost to process tasks, some of them priority tasks."""

from bisect import bisect_left


def _check(n: int, priority_tasks: list[int], normal_time: int,
           priority_time: int) -> list[int]:
    """Validate the arguments and return the positions in increasing order."""
    for value in (n, normal_time, priority_time, *priority_tasks):
        if not isinstance(value, int):
            raise ValueError("all values must be integers")
    if n < 1:
        raise ValueError("n must be at least 1")
    if normal_time < 0 or priority_time < 0:
        raise ValueError("times must not be negative")
    positions = sorted(priority_tasks)
    if positions and (positions[0] < 1 or positions[-1] > n):
        raise ValueError("a position is outside 1..n")
    if any(a == b for a, b in zip(positions, positions[1:])):
        raise ValueError("positions must be distinct")
    return positions


def _require_power_of_two(n: int) -> None:
    if n & (n - 1):
        raise ValueError("n must be a power of two")


def _best_cost(positions: list[int], normal_time: int, priority_time: int,
               first: int, last: int, lo: int, hi: int) -> int:
    """Cheapest cost of tasks first..last, which hold positions[lo:hi].

    The recursion depth is about log2(n), so it stays small for n <= 10^18.
    """
    count = hi - lo
    if count == 0:
        return normal_time
    length = last - first + 1
    whole = priority_time * count * length
    if length == 1:
        return whole
    middle = first + (length + 1) // 2 - 1  # last task of the first half
    cut = bisect_left(positions, middle + 1, lo, hi)
    halves = (
        _best_cost(positions, normal_time, priority_time, first, middle, lo, cut)
        + _best_cost(positions, normal_time, priority_time,
                     middle + 1, last, cut, hi)
    )
    return min(whole, halves)


def min_processing_cost(n: int, priority_tasks: list[int], normal_time: int,
                        priority_time: int) -> int:
    """Return the minimum total cost. n must be a power of two."""
    positions = _check(n, priority_tasks, normal_time, priority_time)
    _require_power_of_two(n)
    return _best_cost(positions, normal_time, priority_time,
                      1, n, 0, len(positions))


def min_cost_any_length(n: int, priority_tasks: list[int], normal_time: int,
                        priority_time: int) -> int:
    """Return the minimum total cost for any n >= 1.

    When a group of odd length is cut, the first half gets the extra task.
    """
    positions = _check(n, priority_tasks, normal_time, priority_time)
    return _best_cost(positions, normal_time, priority_time,
                      1, n, 0, len(positions))


def processing_groups(n: int, priority_tasks: list[int], normal_time: int,
                      priority_time: int) -> list[tuple[int, int]]:
    """Return the processed groups of a cheapest plan as (first, last) pairs.

    The pairs go from left to right. n may be any positive integer, and the
    first half gets the extra task. On a tie the group stays whole.
    """
    positions = _check(n, priority_tasks, normal_time, priority_time)

    groups: list[tuple[int, int]] = []  # one shared list, so nothing is copied

    def walk(first: int, last: int, lo: int, hi: int) -> int:
        """Append the plan for first..last to groups and return its cost."""
        count = hi - lo
        if count == 0:
            groups.append((first, last))
            return normal_time
        length = last - first + 1
        whole = priority_time * count * length
        if length == 1:
            groups.append((first, last))
            return whole
        middle = first + (length + 1) // 2 - 1
        cut = bisect_left(positions, middle + 1, lo, hi)
        mark = len(groups)
        halves = walk(first, middle, lo, cut) + walk(middle + 1, last, cut, hi)
        if whole <= halves:
            del groups[mark:]  # drop the plan for the halves
            groups.append((first, last))
            return whole
        return halves

    walk(1, n, 0, len(positions))
    return groups


def _numbers(line: str) -> list[int]:
    """Read the non-negative integers on one line, ASCII digits only."""
    tokens = line.split()
    if any(ch not in "0123456789" for token in tokens for ch in token):
        raise ValueError("expected non-negative integers")
    return [int(token) for token in tokens]


def solve(text: str) -> str:
    """Take the whole input text and return the minimum cost as a string."""
    lines = text.split("\n")
    header = _numbers(lines[0])
    if len(header) != 4:
        raise ValueError("line 1 needs n k normalTime priorityTime")
    n, k, normal_time, priority_time = header
    positions = _numbers(lines[1]) if len(lines) > 1 else []
    if len(positions) != k:
        raise ValueError("line 2 must hold exactly k positions")
    if any(line.strip() for line in lines[2:]):
        raise ValueError("unexpected extra lines")
    return str(min_processing_cost(n, positions, normal_time, priority_time))
