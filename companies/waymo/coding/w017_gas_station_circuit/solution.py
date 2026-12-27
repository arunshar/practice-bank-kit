"""Gas station circuit: reference solutions.

Station i offers gas[i] units, and the drive to station (i + 1) % n burns
cost[i] units. The car fills up before it leaves, and arriving with exactly
0 units is allowed.
"""

from __future__ import annotations

from collections.abc import Sequence

NO_START = -1  # Returned when no station allows a full loop.

_ASCII_DIGITS = frozenset("0123456789")


def _check_amount(value: int, name: str) -> None:
    """Raise ValueError unless value is a non-negative integer."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")


def _check_stations(gas: Sequence[int], cost: Sequence[int]) -> None:
    """Raise ValueError unless gas and cost describe the same n >= 1 stations."""
    if len(gas) != len(cost):
        raise ValueError("gas and cost must have the same length")
    if len(gas) == 0:
        raise ValueError("at least one station is required")
    for value in gas:
        _check_amount(value, "gas")
    for value in cost:
        _check_amount(value, "cost")


def find_start_station(gas: Sequence[int], cost: Sequence[int]) -> int:
    """Return the station that allows one full loop from an empty tank.

    Return NO_START if there is none, and the smallest index if there are
    several. Raise ValueError for invalid input.
    """
    _check_stations(gas, cost)
    total = 0  # Net fuel over the whole circle.
    tank = 0  # Net fuel since the current candidate.
    start = 0
    for i in range(len(gas)):
        net = gas[i] - cost[i]
        total += net
        tank += net
        if tank < 0:
            # The drive out of i fails, and it fails from every station in
            # start..i, so the next possible answer is i + 1.
            start = i + 1
            tank = 0
    # When total >= 0 the last tank cannot have been reset at i == n - 1,
    # so start is a real index here.
    return start if total >= 0 else NO_START


def solve_text(text: str) -> str:
    """Return the start station as text for the input "n, gas row, cost row".

    Raise ValueError unless the text holds exactly 2n + 1 whole numbers
    written with the digits 0 to 9.
    """
    tokens = text.split()
    for token in tokens:
        # int() would also accept "+3", "1_0" and non-ASCII digits.
        if not _ASCII_DIGITS.issuperset(token):
            raise ValueError(f"not a whole number: {token!r}")
    numbers = [int(token) for token in tokens]
    if not numbers or len(numbers) != 2 * numbers[0] + 1:
        raise ValueError("expected n, then n gas values, then n cost values")
    n = numbers[0]
    return str(find_start_station(numbers[1 : n + 1], numbers[n + 1 :]))


def all_start_stations(gas: Sequence[int], cost: Sequence[int]) -> list[int]:
    """Return every station that allows a full loop, in increasing order.

    Return an empty list if there is none. Raise ValueError for invalid input.
    """
    _check_stations(gas, cost)
    n = len(gas)
    # prefix[i] is the net fuel of stations 0..i-1.
    prefix = [0] * (n + 1)
    for i in range(n):
        prefix[i + 1] = prefix[i] + gas[i] - cost[i]
    total = prefix[n]
    if total < 0:
        return []

    # lowest_after[i] is the minimum of prefix[i..n].
    lowest_after = prefix[:]
    for i in range(n - 1, -1, -1):
        lowest_after[i] = min(prefix[i], lowest_after[i + 1])

    starts = []
    lowest_before = prefix[0]  # The minimum of prefix[0..start].
    for start in range(n):
        lowest_before = min(lowest_before, prefix[start])
        # Before the wrap, the tank at point j is prefix[j] - prefix[start].
        # After the wrap, the tank also gains one full total.
        before_wrap_ok = lowest_after[start] >= prefix[start]
        after_wrap_ok = total + lowest_before >= prefix[start]
        if before_wrap_ok and after_wrap_ok:
            starts.append(start)
    return starts


def find_start_station_with_capacity(
    gas: Sequence[int], cost: Sequence[int], capacity: int
) -> int:
    """Return the smallest station that allows a full loop with a limited tank.

    The tank never holds more than capacity units, and extra fuel is lost.
    Return NO_START if there is no such station. Raise ValueError for invalid
    input or a negative capacity.
    """
    _check_stations(gas, cost)
    _check_amount(capacity, "capacity")
    n = len(gas)
    start = 0
    while start < n:
        tank = 0
        for step in range(n):
            i = (start + step) % n
            tank = min(capacity, tank + gas[i]) - cost[i]
            if tank < 0:
                # Every station from start to this one fails too. If the
                # drive wrapped past n - 1, the loop condition ends the search.
                start = start + step + 1
                break
        else:
            return start
    return NO_START


def min_starting_fuel(gas: Sequence[int], cost: Sequence[int], start: int) -> int:
    """Return the least fuel needed in the tank before filling up at start.

    The amount must be enough for one full loop from start with an unlimited
    tank. Raise ValueError for invalid input or a start outside 0..n-1.
    """
    _check_stations(gas, cost)
    _check_amount(start, "start")
    n = len(gas)
    if start >= n:
        raise ValueError(f"start must be below {n}, got {start}")
    tank = 0
    lowest = 0
    for step in range(n):
        i = (start + step) % n
        tank += gas[i] - cost[i]
        lowest = min(lowest, tank)
    return -lowest
