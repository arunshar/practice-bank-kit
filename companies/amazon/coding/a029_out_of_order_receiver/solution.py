"""Reference solution for a029: a receiver for package ids that arrive in any order."""

from __future__ import annotations

from bisect import bisect_right


def _check_id(package_id: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as id 1.
    if isinstance(package_id, bool) or not isinstance(package_id, int):
        raise ValueError("package_id must be an integer")
    if package_id < 0:
        raise ValueError("package_id must be 0 or larger")


class PackageReceiver:
    """Record package ids that arrive in any order and report what is missing."""

    def __init__(self) -> None:
        self._prefix_end = -1  # Every id from 0 to here has arrived.
        self._largest = -1  # The largest id that has arrived.
        # Only the ids that arrived ahead of the first gap are stored. The
        # prefix is fully described by its end, so its ids can be dropped.
        self._ahead: set[int] = set()

    def receive_package(self, package_id: int) -> None:
        """Record one arrival. A repeated id has no effect.

        Raise ValueError if package_id is not an integer that is 0 or larger.
        """
        _check_id(package_id)
        if package_id <= self._prefix_end:
            return  # A duplicate of an id that was already dropped.
        self._ahead.add(package_id)
        self._largest = max(self._largest, package_id)
        # Usually this loop does nothing. It runs when the first gap closes.
        while self._prefix_end + 1 in self._ahead:
            self._prefix_end += 1
            self._ahead.remove(self._prefix_end)

    def query(self) -> tuple[int, list[int]]:
        """Return (last id of the unbroken run from 0, missing ids below the largest id)."""
        return self._prefix_end, self._missing()

    def query_with_largest(self) -> tuple[int, list[int]]:
        """Return (largest received id, missing ids below that id)."""
        return self._largest, self._missing()

    def _missing(self) -> list[int]:
        candidates = range(self._prefix_end + 1, self._largest)
        return [i for i in candidates if i not in self._ahead]


class SparsePackageReceiver:
    """Record package ids from a huge range in which most ids may never arrive."""

    def __init__(self) -> None:
        # Run number i covers the ids _starts[i] to _ends[i], both included.
        # Runs are sorted, and at least one missing id separates two neighbors.
        self._starts: list[int] = []
        self._ends: list[int] = []

    def receive_package(self, package_id: int) -> None:
        """Record one arrival. A repeated id has no effect.

        Raise ValueError if package_id is not an integer that is 0 or larger.
        """
        _check_id(package_id)
        starts, ends = self._starts, self._ends
        # right is the first run that starts after package_id.
        right = bisect_right(starts, package_id)
        left = right - 1
        if left >= 0 and package_id <= ends[left]:
            return  # The id is inside a run, so it is a duplicate.

        touches_left = left >= 0 and ends[left] + 1 == package_id
        touches_right = right < len(starts) and package_id + 1 == starts[right]
        if touches_left and touches_right:
            # The id fills a gap of size one, so two runs become one.
            ends[left] = ends[right]
            del starts[right], ends[right]
        elif touches_left:
            ends[left] = package_id
        elif touches_right:
            starts[right] = package_id
        else:
            starts.insert(right, package_id)
            ends.insert(right, package_id)

    def query(self) -> tuple[int, list[int]]:
        """Return (last id of the unbroken run from 0, missing ids below the largest id)."""
        has_prefix = bool(self._starts) and self._starts[0] == 0
        prefix_end = self._ends[0] if has_prefix else -1
        missing: list[int] = []
        for first, last in self.missing_ranges():
            missing.extend(range(first, last + 1))
        return prefix_end, missing

    def missing_ranges(self) -> list[tuple[int, int]]:
        """Return the missing ids below the largest id as sorted inclusive (first, last) pairs."""
        ranges: list[tuple[int, int]] = []
        next_expected = 0  # Every smaller id is already accounted for.
        for start, end in zip(self._starts, self._ends):
            if next_expected < start:  # False only for a run that starts at 0.
                ranges.append((next_expected, start - 1))
            next_expected = end + 1
        return ranges
