"""s053: key-value store with snapshots, versioned reads and branches."""

from bisect import bisect_right
from typing import Dict, List, Mapping, Optional, Tuple

MAIN_BRANCH = 0

# A tree node is an immutable tuple (value, child for bit 0, child for bit 1).
# None as a node means an empty subtree. None as a value means "key absent".
_BLANK = (None, None, None)


def _check_key(key: str) -> None:
    if not isinstance(key, str) or key == "":
        raise ValueError("key must be a non-empty string")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("value must be a string")


def _read(root: Optional[tuple], slot: int) -> Optional[str]:
    """Follow the bits of slot, lowest first, down to its node."""
    node = root
    while node is not None and slot > 1:
        node = node[1 + (slot & 1)]
        slot >>= 1
    return None if node is None else node[0]


def _write(root: Optional[tuple], slot: int, value: Optional[str]) -> tuple:
    """Return a new root with one slot changed. The old root stays valid."""
    path = []  # pairs (old node, bit taken) from the root downward
    node = root or _BLANK
    while slot > 1:
        bit = slot & 1
        path.append((node, bit))
        node = node[1 + bit] or _BLANK
        slot >>= 1
    fresh = (value, node[1], node[2])
    # Rebuild only the nodes on the path. Every other subtree is shared.
    for parent, bit in reversed(path):
        if bit:
            fresh = (parent[0], parent[1], fresh)
        else:
            fresh = (parent[0], fresh, parent[2])
    return fresh


class SnapshotStore:
    """In-memory key-value store with snapshots and branches."""

    def __init__(self) -> None:
        """Create a store with one empty branch, MAIN_BRANCH."""
        # Every key gets one permanent slot number, starting at 1.
        self._slot_of: Dict[str, int] = {}
        self._key_of: List[str] = [""]  # index 0 is unused
        self._branches: List[Optional[tuple]] = [None]  # branch id -> root
        self._snapshots: Dict[int, Optional[tuple]] = {}  # snapshot id -> root
        self._next_snapshot = 0

    # ----- base problem -----

    def put(self, key: str, value: str, branch_id: int = MAIN_BRANCH) -> None:
        """Set key to value in the current state of the branch."""
        _check_key(key)
        _check_value(value)
        root = self._branch_root(branch_id)
        self._branches[branch_id] = self._with_value(root, key, value)

    def delete(self, key: str, branch_id: int = MAIN_BRANCH) -> bool:
        """Remove key from the branch. Return True if it was present."""
        _check_key(key)
        root = self._branch_root(branch_id)
        if self._lookup(root, key) is None:
            return False
        self._branches[branch_id] = _write(root, self._slot_of[key], None)
        return True

    def get(self, key: str, branch_id: int = MAIN_BRANCH) -> Optional[str]:
        """Return the current value on the branch, or None if absent."""
        _check_key(key)
        return self._lookup(self._branch_root(branch_id), key)

    def snapshot(self, branch_id: int = MAIN_BRANCH) -> int:
        """Remember the branch's current state and return a new snapshot id."""
        return self._remember(self._branch_root(branch_id))

    def get_at(self, key: str, snapshot_id: int) -> Optional[str]:
        """Return the value of key in the snapshot, or None if absent."""
        _check_key(key)
        return self._lookup(self._snapshot_root(snapshot_id), key)

    def branch_from(self, snapshot_id: int) -> int:
        """Create a branch that starts at the snapshot and return its id."""
        self._branches.append(self._snapshot_root(snapshot_id))
        return len(self._branches) - 1

    # ----- variants -----

    def write_from(
        self, snapshot_id: int, changes: Mapping[str, Optional[str]]
    ) -> int:
        """Apply changes on top of a snapshot and return a new snapshot id.

        A value of None deletes the key. No branch changes. Invalid input
        raises ValueError and leaves the store as it was.
        """
        root = self._snapshot_root(snapshot_id)
        for key, value in changes.items():  # check everything before writing
            _check_key(key)
            if value is not None:
                _check_value(value)
        for key, value in changes.items():
            if value is not None:
                root = self._with_value(root, key, value)
            elif self._lookup(root, key) is not None:
                root = _write(root, self._slot_of[key], None)
        return self._remember(root)

    def items_at(self, snapshot_id: int) -> Dict[str, str]:
        """Return every key present in the snapshot with its value."""
        root = self._snapshot_root(snapshot_id)
        return {key: new for key, (_, new) in self._compare(None, root).items()}

    def diff(
        self, old_id: int, new_id: int
    ) -> Dict[str, Tuple[Optional[str], Optional[str]]]:
        """Return {key: (old value, new value)} for keys whose values differ.

        None marks a key that is absent on that side.
        """
        return self._compare(
            self._snapshot_root(old_id), self._snapshot_root(new_id)
        )

    def release_snapshot(self, snapshot_id: int) -> None:
        """Forget the snapshot. Its id becomes invalid and is not reused."""
        self._snapshot_root(snapshot_id)  # raises for an unknown id
        del self._snapshots[snapshot_id]

    # ----- helpers -----

    def _branch_root(self, branch_id: int) -> Optional[tuple]:
        if type(branch_id) is not int or not 0 <= branch_id < len(self._branches):
            raise ValueError("unknown branch id")
        return self._branches[branch_id]

    def _snapshot_root(self, snapshot_id: int) -> Optional[tuple]:
        if type(snapshot_id) is not int or snapshot_id not in self._snapshots:
            raise ValueError("unknown snapshot id")
        return self._snapshots[snapshot_id]

    def _remember(self, root: Optional[tuple]) -> int:
        snapshot_id = self._next_snapshot
        self._snapshots[snapshot_id] = root
        self._next_snapshot += 1
        return snapshot_id

    def _lookup(self, root: Optional[tuple], key: str) -> Optional[str]:
        slot = self._slot_of.get(key)
        return None if slot is None else _read(root, slot)

    def _with_value(self, root: Optional[tuple], key: str, value: str) -> tuple:
        slot = self._slot_of.get(key)
        if slot is None:
            slot = len(self._key_of)
            self._slot_of[key] = slot
            self._key_of.append(key)
        return _write(root, slot, value)

    def _compare(
        self, old_root: Optional[tuple], new_root: Optional[tuple]
    ) -> Dict[str, Tuple[Optional[str], Optional[str]]]:
        changed = {}
        # low holds the slot bits read so far, and top is the next bit's weight.
        stack = [(old_root, new_root, 0, 1)]
        while stack:
            old, new, low, top = stack.pop()
            if old is new:  # a shared subtree cannot hold a difference
                continue
            old, new = old or _BLANK, new or _BLANK
            if old[0] != new[0]:
                changed[self._key_of[low | top]] = (old[0], new[0])
            stack.append((old[1], new[1], low, top << 1))
            stack.append((old[2], new[2], low | top, top << 1))
        return changed


class LinearSnapshotStore:
    """Key-value store with snapshots and a single line of history."""

    def __init__(self) -> None:
        """Create an empty store."""
        # For each key: the snapshot ids that first saw a value, and the values.
        self._ids: Dict[str, List[int]] = {}
        self._values: Dict[str, List[Optional[str]]] = {}
        self._next_snapshot = 0

    def put(self, key: str, value: str) -> None:
        """Set key to value in the current state."""
        _check_key(key)
        _check_value(value)
        self._record(key, value)

    def delete(self, key: str) -> bool:
        """Remove key from the current state. Return True if it was present."""
        if self.get(key) is None:
            return False
        self._record(key, None)
        return True

    def get(self, key: str) -> Optional[str]:
        """Return the current value, or None if the key is absent."""
        _check_key(key)
        values = self._values.get(key)
        return values[-1] if values else None

    def snapshot(self) -> int:
        """Remember the current state and return a new snapshot id."""
        self._next_snapshot += 1
        return self._next_snapshot - 1

    def get_at(self, key: str, snapshot_id: int) -> Optional[str]:
        """Return the value of key in the snapshot, or None if absent."""
        _check_key(key)
        if type(snapshot_id) is not int or not 0 <= snapshot_id < self._next_snapshot:
            raise ValueError("unknown snapshot id")
        position = bisect_right(self._ids.get(key, []), snapshot_id)
        return self._values[key][position - 1] if position else None

    def _record(self, key: str, value: Optional[str]) -> None:
        ids = self._ids.setdefault(key, [])
        values = self._values.setdefault(key, [])
        if ids and ids[-1] == self._next_snapshot:
            values[-1] = value  # no snapshot has seen the previous value
        else:
            ids.append(self._next_snapshot)
            values.append(value)
