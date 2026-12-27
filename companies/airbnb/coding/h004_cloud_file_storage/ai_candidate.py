"""In-memory file storage.

FileStorage covers files, copies, search, user capacities and compression.
CloudStorage covers ranking, user merges, and backups.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

ADMIN = "admin"


def _require_name(label: str, value: str) -> None:
    """Raise ValueError unless value is a non-empty string."""
    if not isinstance(value, str) or value == "":
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _require_text(label: str, value: str) -> None:
    """Raise ValueError unless value is a string. The empty string is allowed."""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a string, got {value!r}")


def _require_amount(label: str, value: int) -> None:
    """Raise ValueError unless value is an integer of at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer, got {value!r}")


@dataclass
class _FileRecord:
    owner_id: str
    original_size: int
    stored_size: int
    compressed: bool = False


@dataclass
class _Account:
    capacity: int | None  # None means unlimited
    used: int = 0
    names: set[str] = field(default_factory=set)

    def can_grow(self, amount: int) -> bool:
        """Return whether the account has room for amount more."""
        return self.capacity is None or self.used + amount <= self.capacity


class FileStorage:
    """File storage with owners, capacity limits, search and compression."""

    def __init__(self) -> None:
        self._files: dict[str, _FileRecord] = {}
        self._accounts: dict[str, _Account] = {ADMIN: _Account(capacity=None)}

    def _insert(self, name: str, record: _FileRecord) -> bool:
        """Store the record and charge its owner, if the name is free and it fits."""
        account = self._accounts[record.owner_id]
        if name in self._files or not account.can_grow(record.stored_size):
            return False
        self._files[name] = record
        account.names.add(name)
        account.used += record.stored_size
        return True

    def _remove(self, name: str) -> None:
        """Delete the file and release its space."""
        record = self._files.pop(name)
        account = self._accounts[record.owner_id]
        account.names.remove(name)
        account.used -= record.stored_size

    def _regular_account(self, user_id: str) -> _Account | None:
        """Return the account of a regular user, or None."""
        _require_name("user_id", user_id)
        if user_id == ADMIN:
            return None
        return self._accounts.get(user_id)

    def add_file(self, name: str, size: int) -> bool:
        """Store a new file owned by the administrator."""
        _require_name("name", name)
        _require_amount("size", size)
        return self._insert(name, _FileRecord(ADMIN, size, size))

    def copy_file(self, source: str, target: str) -> bool:
        """Copy source to target on behalf of the owner of source."""
        _require_name("source", source)
        _require_name("target", target)
        record = self._files.get(source)
        if record is None:
            return False
        copy = _FileRecord(
            record.owner_id, record.original_size, record.stored_size, record.compressed
        )
        return self._insert(target, copy)

    def get_file_size(self, name: str) -> int | None:
        """Return the size the file takes up now, or None when it is missing."""
        _require_name("name", name)
        record = self._files.get(name)
        return record.stored_size if record is not None else None

    def search(self, prefix: str, suffix: str) -> list[str]:
        """Return the names that match both ends, in ascending order."""
        _require_text("prefix", prefix)
        _require_text("suffix", suffix)
        return sorted(
            name for name in self._files
            if name.startswith(prefix) and name.endswith(suffix)
        )

    def add_user(self, user_id: str, capacity: int) -> bool:
        """Create a user, or return False when the id is in use."""
        _require_name("user_id", user_id)
        _require_amount("capacity", capacity)
        if user_id in self._accounts:
            return False
        self._accounts[user_id] = _Account(capacity)
        return True

    def add_file_by(self, user_id: str, name: str, size: int) -> int | None:
        """Store a file for the user and return the capacity left, or None if refused."""
        account = self._regular_account(user_id)
        _require_name("name", name)
        _require_amount("size", size)
        if account is None or not self._insert(name, _FileRecord(user_id, size, size)):
            return None
        return self.get_remaining(user_id)

    def get_creator(self, name: str) -> str | None:
        """Return the owner of the file, or None when it is missing."""
        _require_name("name", name)
        record = self._files.get(name)
        return record.owner_id if record is not None else None

    def get_remaining(self, user_id: str) -> int | None:
        """Return the capacity left, or None for a missing user or the administrator."""
        account = self._regular_account(user_id)
        if account is None or account.capacity is None:
            return None
        return account.capacity - account.used

    def update_capacity(self, user_id: str, capacity: int) -> int | None:
        """Set a new capacity and return what is left, or None if refused."""
        account = self._regular_account(user_id)
        _require_amount("capacity", capacity)
        if account is None or capacity < account.used:
            return None
        account.capacity = capacity
        return self.get_remaining(user_id)

    def update_capacity_evicting(self, user_id: str, capacity: int) -> list[str] | None:
        """Set a new capacity and delete the largest files until the rest fit.

        Return the deleted names in deletion order, or None when there is no such user.
        """
        account = self._regular_account(user_id)
        _require_amount("capacity", capacity)
        if account is None:
            return None
        account.capacity = capacity
        candidates = sorted(
            account.names,
            key=lambda name: (self._files[name].stored_size, name),
            reverse=True,
        )
        evicted: list[str] = []
        for name in candidates:
            if account.used <= capacity:
                break
            self._remove(name)
            evicted.append(name)
        return evicted

    def compress_file(self, name: str) -> int | None:
        """Halve the stored size, rounding up, and return it, or None if refused."""
        _require_name("name", name)
        record = self._files.get(name)
        if record is None or record.compressed:
            return None
        new_size = math.ceil(record.original_size / 2)
        self._accounts[record.owner_id].used -= record.stored_size - new_size
        record.stored_size = new_size
        record.compressed = True
        return new_size

    def decompress_file(self, name: str) -> int | None:
        """Restore the original size and return it, or None if refused."""
        _require_name("name", name)
        record = self._files.get(name)
        if record is None or not record.compressed:
            return None
        account = self._accounts[record.owner_id]
        growth = record.original_size - record.stored_size
        if not account.can_grow(growth):
            return None
        account.used += growth
        record.stored_size = record.original_size
        record.compressed = False
        return record.stored_size


@dataclass
class _CloudUser:
    capacity: int | None  # None means unlimited
    used: int = 0
    files: dict[str, int] = field(default_factory=dict)  # name -> size
    backup: dict[str, int] | None = None


class CloudStorage:
    """File storage with ranking, user merges and backups."""

    def __init__(self) -> None:
        self._users: dict[str, _CloudUser] = {ADMIN: _CloudUser(capacity=None)}
        self._owner_id: dict[str, str] = {}  # file name -> user id

    def _put(self, user_id: str, name: str, size: int) -> None:
        user = self._users[user_id]
        user.files[name] = size
        user.used += size
        self._owner_id[name] = user_id

    def _drop(self, name: str) -> int:
        user = self._users[self._owner_id.pop(name)]
        size = user.files.pop(name)
        user.used -= size
        return size

    def add_file(self, name: str, size: int) -> bool:
        """Store a file owned by the administrator, unless the name is in use."""
        _require_name("name", name)
        _require_amount("size", size)
        if name in self._owner_id:
            return False
        self._put(ADMIN, name, size)
        return True

    def get_file_size(self, name: str) -> int | None:
        """Return the size of the file, or None when it is missing."""
        _require_name("name", name)
        if name not in self._owner_id:
            return None
        return self._users[self._owner_id[name]].files[name]

    def delete_file(self, name: str) -> int | None:
        """Delete the file and return its size, or None when it is missing."""
        _require_name("name", name)
        if name not in self._owner_id:
            return None
        return self._drop(name)

    def get_n_largest(self, prefix: str, n: int) -> list[str]:
        """Return up to n matching files as "name(size)", largest first, then by name."""
        _require_text("prefix", prefix)
        _require_amount("n", n)
        matches = (
            (name, size)
            for user in self._users.values()
            for name, size in user.files.items()
            if name.startswith(prefix)
        )
        top = heapq.nsmallest(n, matches, key=lambda item: (-item[1], item[0]))
        return [f"{name}({size})" for name, size in top]

    def add_user(self, user_id: str, capacity: int) -> bool:
        """Create a user, or return False when the id is in use."""
        _require_name("user_id", user_id)
        _require_amount("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _CloudUser(capacity)
        return True

    def add_file_by(self, user_id: str, name: str, size: int) -> int | None:
        """Store a file for the user and return the capacity left, or None if refused."""
        _require_name("user_id", user_id)
        _require_name("name", name)
        _require_amount("size", size)
        user = self._users.get(user_id)
        if user is None or user.capacity is None or name in self._owner_id:
            return None
        if user.used + size > user.capacity:
            return None
        self._put(user_id, name, size)
        return user.capacity - user.used

    def merge_user(self, user_id_1: str, user_id_2: str) -> int | None:
        """Move the files and capacity of the second user to the first.

        The second user and its backup are deleted. Return the capacity left for the
        first user, or None if refused.
        """
        _require_name("user_id_1", user_id_1)
        _require_name("user_id_2", user_id_2)
        if user_id_1 == user_id_2 or ADMIN in (user_id_1, user_id_2):
            return None
        first = self._users.get(user_id_1)
        second = self._users.get(user_id_2)
        if first is None or second is None:
            return None
        assert first.capacity is not None and second.capacity is not None
        first.capacity += second.capacity
        for name, size in second.files.items():
            self._put(user_id_1, name, size)
        del self._users[user_id_2]
        return first.capacity - first.used

    def backup_user(self, user_id: str) -> int | None:
        """Save the user's files, replacing any earlier backup, and return the count."""
        _require_name("user_id", user_id)
        user = self._users.get(user_id)
        if user is None:
            return None
        user.backup = user.files
        return len(user.backup)

    def restore_user(self, user_id: str) -> int | None:
        """Replace the user's files with the backup and return the restored count.

        Names that another user holds now are skipped. Without a backup, the user
        ends up with no files.
        """
        _require_name("user_id", user_id)
        user = self._users.get(user_id)
        if user is None:
            return None
        saved = user.backup or {}
        for name in list(user.files):
            self._drop(name)
        restored = 0
        for name, size in saved.items():
            if name not in self._owner_id:
                self._put(user_id, name, size)
                restored += 1
        return restored
