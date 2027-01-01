"""p098: key-value map with point-in-time snapshots."""

from bisect import bisect_right
from typing import Dict, List

MAX_LENGTH = 100
ALLOWED_CHARACTERS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789-")
MISSING = ""


def _check_text(text: str, name: str) -> None:
    if not isinstance(text, str) or not 1 <= len(text) <= MAX_LENGTH:
        raise ValueError(f"{name} must be a string of 1 to {MAX_LENGTH} characters")
    if not ALLOWED_CHARACTERS.issuperset(text):
        raise ValueError(f"{name} may hold only lowercase letters, digits and dashes")


class SnapshotMap:
    """A map from string keys to string values that can remember past states."""

    def __init__(self) -> None:
        """Create an empty map. The first snapshot will get id 0."""
        # For each key, two parallel lists. _ids holds the id of the first
        # snapshot that can see a write, in increasing order. _values holds
        # what was written.
        self._ids: Dict[str, List[int]] = {}
        self._values: Dict[str, List[str]] = {}
        self._next_id = 0

    def put(self, key: str, value: str) -> None:
        """Set key to value in the live state.

        Raise ValueError for a key or value that breaks the constraints.
        """
        _check_text(key, "key")
        _check_text(value, "value")
        self._record(key, value)

    def get(self, key: str) -> str:
        """Return the live value of key, or "" if the key has no value."""
        _check_text(key, "key")
        values = self._values.get(key)
        return values[-1] if values else MISSING

    def snapshot(self) -> int:
        """Freeze the live state and return its snapshot id (0, 1, 2, ...)."""
        self._next_id += 1
        return self._next_id - 1

    def get_snapshot(self, snap_id: int, key: str) -> str:
        """Return the value key had when snapshot snap_id was taken.

        Return "" if the key had no value then. Raise ValueError if snap_id
        is not the id of a snapshot that has been taken.
        """
        self._check_snap_id(snap_id)
        _check_text(key, "key")
        # The answer is the last write whose id is not larger than snap_id.
        position = bisect_right(self._ids.get(key, []), snap_id)
        return self._values[key][position - 1] if position else MISSING

    def _check_snap_id(self, snap_id: int) -> None:
        # A negative id must be rejected here: it would silently read wrong data.
        if type(snap_id) is not int or not 0 <= snap_id < self._next_id:
            raise ValueError("unknown snapshot id")

    def _record(self, key: str, value: str) -> None:
        ids = self._ids.setdefault(key, [])
        values = self._values.setdefault(key, [])
        if ids and ids[-1] == self._next_id:
            values[-1] = value  # no snapshot has seen the previous value
        else:
            ids.append(self._next_id)
            values.append(value)


class DeletableSnapshotMap(SnapshotMap):
    """A SnapshotMap whose keys can also be removed."""

    def delete(self, key: str) -> bool:
        """Remove key from the live state. Return True if it had a value.

        Snapshots taken earlier keep the value they saw.
        """
        if self.get(key) == MISSING:
            return False
        # A legal value is never empty, so "" can safely mark a removal.
        self._record(key, MISSING)
        return True


class ReleasingSnapshotMap(SnapshotMap):
    """A SnapshotMap that can give up old snapshots to save memory."""

    def __init__(self) -> None:
        """Create an empty map with no released snapshots."""
        super().__init__()
        self._oldest_readable = 0

    def release_before(self, snap_id: int) -> int:
        """Give up every snapshot with an id smaller than snap_id.

        snap_id may be any integer from 0 to the number of snapshots taken,
        and a larger or negative one raises ValueError. A value smaller than
        an earlier call, or equal to it, changes nothing.
        Return how many stored versions were
        dropped. A version is a value that the live state or some snapshot
        could read, and writes to one key between two snapshots are one version.
        """
        if type(snap_id) is not int or not 0 <= snap_id <= self._next_id:
            raise ValueError("snap_id is out of range")
        if snap_id <= self._oldest_readable:
            return 0
        self._oldest_readable = snap_id
        dropped = 0
        for key, ids in self._ids.items():
            # Keep the version that snapshot snap_id reads, and all newer ones.
            extra = max(bisect_right(ids, snap_id) - 1, 0)
            del ids[:extra]
            del self._values[key][:extra]
            dropped += extra
        return dropped

    def version_count(self) -> int:
        """Return the number of versions stored over all keys."""
        return sum(len(ids) for ids in self._ids.values())

    def _check_snap_id(self, snap_id: int) -> None:
        super()._check_snap_id(snap_id)
        if snap_id < self._oldest_readable:
            raise ValueError("this snapshot was released")
