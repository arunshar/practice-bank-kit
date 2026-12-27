"""Longest run of neighboring houses after each build, with three variants."""

from __future__ import annotations

from collections.abc import Iterable, Sequence


def _check_int(value: object, name: str) -> None:
    """Raise ValueError unless value is a real integer (bool is rejected)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


def _add_house(run_length: dict[int, int], position: int) -> tuple[int, int]:
    """Add a house on an empty lot and return its run as (left, right) lengths.

    run_length maps every built position to a length. That length is only kept
    correct at the two ends of each run, which are the only places read here.
    """
    left = run_length.get(position - 1, 0)  # run that ends just before
    right = run_length.get(position + 1, 0)  # run that starts just after
    total = left + 1 + right
    run_length[position] = total  # marks the lot as built
    run_length[position - left] = total  # first house of the joined run
    run_length[position + right] = total  # last house of the joined run
    return left, right


def longest_run_after_each_build(positions: Iterable[int]) -> list[int]:
    """Return the length of the longest run of houses after each build.

    Entry i describes the street after positions[0..i] are built. Building on
    an occupied lot changes nothing but still produces an entry.
    Raise ValueError if any position is not an int.
    """
    run_length: dict[int, int] = {}
    longest = 0
    answer: list[int] = []
    for position in positions:
        _check_int(position, "position")
        if position not in run_length:
            left, right = _add_house(run_length, position)
            longest = max(longest, left + 1 + right)
        answer.append(longest)
    return answer


def longest_run_bounds_after_each_build(
    positions: Iterable[int],
) -> list[tuple[int, int]]:
    """Return (first, last) of the longest run of houses after each build.

    When several runs share the greatest length, return the one with the
    smallest first position. Raise ValueError if any position is not an int.
    """
    run_length: dict[int, int] = {}
    best_length = 0
    best_first = 0
    answer: list[tuple[int, int]] = []
    for position in positions:
        _check_int(position, "position")
        if position not in run_length:
            left, right = _add_house(run_length, position)
            length = left + 1 + right
            first = position - left
            # Runs never shrink, so only the run that just changed can win.
            if length > best_length or (
                length == best_length and first < best_first
            ):
                best_length, best_first = length, first
        answer.append((best_first, best_first + best_length - 1))
    return answer


def last_step_with_exact_run(order: Sequence[int], length: int) -> int:
    """Return the last step after which some run has exactly length houses.

    order lists each lot from 1 to len(order) exactly once, and steps count
    from 1. Return -1 if no step qualifies. Raise ValueError if order is not
    such a list, or if length is not an int from 1 to len(order).
    """
    _check_int(length, "length")
    lot_count = len(order)
    if not 1 <= length <= lot_count:
        raise ValueError("length must be from 1 to the number of lots")
    seen: set[int] = set()
    for position in order:
        _check_int(position, "position")
        if not 1 <= position <= lot_count or position in seen:
            raise ValueError("order must hold each lot from 1 to n once")
        seen.add(position)

    run_length: dict[int, int] = {}
    exact_runs = 0  # how many runs have exactly `length` houses now
    last_step = -1
    for step, position in enumerate(order, start=1):
        left, right = _add_house(run_length, position)
        # The two old runs disappear and one joined run replaces them.
        exact_runs -= (left == length) + (right == length)
        exact_runs += left + 1 + right == length
        if exact_runs > 0:
            last_step = step
    return last_step


class Street:
    """A street with lots 0 to lot_count - 1, all empty at the start.

    Raise ValueError if lot_count is not an int of at least 1.
    """

    def __init__(self, lot_count: int) -> None:
        _check_int(lot_count, "lot_count")
        if lot_count < 1:
            raise ValueError("lot_count must be at least 1")
        self._lot_count = lot_count
        self._leaves = 1
        while self._leaves < lot_count:
            self._leaves *= 2
        # Node 1 is the root and node i has children 2i and 2i + 1. Each node
        # covers a block of lots. The unused lots at the end stay empty.
        self._prefix = [0] * (2 * self._leaves)  # run touching the left edge
        self._suffix = [0] * (2 * self._leaves)  # run touching the right edge
        self._best = [0] * (2 * self._leaves)  # longest run in the block

    def build(self, position: int) -> int:
        """Build a house and return the length of the longest run.

        An occupied lot stays as it is. Raise ValueError for a position that
        is not an int or not on the street, and leave the street unchanged.
        """
        return self._set_lot(position, 1)

    def demolish(self, position: int) -> int:
        """Remove a house and return the length of the longest run.

        An empty lot stays as it is, and a street with no houses gives 0.
        Raise ValueError for a position that is not an int or not on the
        street, and leave the street unchanged.
        """
        return self._set_lot(position, 0)

    def _set_lot(self, position: int, houses: int) -> int:
        _check_int(position, "position")
        if not 0 <= position < self._lot_count:
            raise ValueError("position is not on the street")
        prefix, suffix, best = self._prefix, self._suffix, self._best
        node = self._leaves + position
        prefix[node] = suffix[node] = best[node] = houses
        half = 1  # number of lots under each child of the next node
        node //= 2
        while node:
            low, high = 2 * node, 2 * node + 1
            # An edge run crosses the middle only if it fills its whole child.
            prefix[node] = (
                half + prefix[high] if prefix[low] == half else prefix[low]
            )
            suffix[node] = (
                half + suffix[low] if suffix[high] == half else suffix[high]
            )
            best[node] = max(best[low], best[high], suffix[low] + prefix[high])
            half *= 2
            node //= 2
        return best[1]
