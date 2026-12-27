"""Package receivers that track the unbroken run from id 0 and the ids still missing.

PackageReceiver keeps the prefix end and a set of the ids waiting beyond it.
SparsePackageReceiver keeps sorted runs of received ids, so it handles ids up to 10**18.
"""

from __future__ import annotations

from bisect import bisect_right


def _validate(package_id: int) -> None:
    """Raise ValueError unless package_id is an integer that is 0 or larger."""
    if not isinstance(package_id, int) or package_id < 0:
        raise ValueError(f"invalid package id: {package_id!r}")


class PackageReceiver:
    """Track arrivals with constant expected amortized work per package."""

    def __init__(self) -> None:
        self._prefix_end = -1
        self._largest = -1
        self._pending: set[int] = set()

    def receive_package(self, package_id: int) -> None:
        """Record one arrival. A repeated id has no effect."""
        _validate(package_id)
        if package_id in self._pending:
            return
        self._pending.add(package_id)
        self._largest = max(self._largest, package_id)
        while self._prefix_end + 1 in self._pending:
            self._prefix_end += 1
            self._pending.remove(self._prefix_end)

    def query(self) -> tuple[int, list[int]]:
        """Return (end of the unbroken run from 0, missing ids in increasing order)."""
        return self._prefix_end, self._missing_ids()

    def query_with_largest(self) -> tuple[int, list[int]]:
        """Return (largest received id, missing ids in increasing order)."""
        return self._largest, self._missing_ids()

    def _missing_ids(self) -> list[int]:
        return [
            package_id
            for package_id in range(self._prefix_end + 1, self._largest)
            if package_id not in self._pending
        ]


class SparsePackageReceiver:
    """Track arrivals from a huge id range as sorted, inclusive runs."""

    def __init__(self) -> None:
        self._starts: list[int] = []
        self._ends: list[int] = []

    def receive_package(self, package_id: int) -> None:
        """Record one arrival. A repeated id has no effect."""
        _validate(package_id)
        index = bisect_right(self._starts, package_id)

        # Covered by the run on the left, or directly after it.
        if index > 0 and package_id <= self._ends[index - 1] + 1:
            self._ends[index - 1] = max(self._ends[index - 1], package_id)
            return

        # Directly before the run on the right.
        if index < len(self._starts) and package_id + 1 == self._starts[index]:
            self._starts[index] = package_id
            return

        self._starts.insert(index, package_id)
        self._ends.insert(index, package_id)

    def query(self) -> tuple[int, list[int]]:
        """Return (end of the unbroken run from 0, missing ids in increasing order)."""
        prefix_end = self._ends[0] if self._starts and self._starts[0] == 0 else -1
        missing: list[int] = []
        for first, last in self.missing_ranges():
            missing.extend(range(first, last + 1))
        return prefix_end, missing

    def missing_ranges(self) -> list[tuple[int, int]]:
        """Return the missing ids as sorted, inclusive (first, last) pairs."""
        ranges: list[tuple[int, int]] = []
        expected = 0
        for start, end in zip(self._starts, self._ends):
            if expected < start:
                ranges.append((expected, start - 1))
            expected = end + 1
        return ranges
