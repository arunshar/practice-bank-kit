"""In-memory cloud storage with per-user capacity, compression, copies and search.

CloudStorage manages users, their files and their limits. LeveledCloudStorage adds an
administrator without a limit, file copies and a search by prefix and suffix.
"""
from __future__ import annotations

from dataclasses import dataclass, field

ADMIN = "admin"
SUFFIX = ".compressed"


def _require_name(label: str, value: str) -> None:
    """Raise ValueError unless value is a non-empty string."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _require_amount(label: str, value: int) -> None:
    """Raise ValueError unless value is an integer of at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer, got {value!r}")


@dataclass
class _File:
    size: int
    owner: str


@dataclass
class _User:
    capacity: int | None  # None means unlimited
    used: int = 0
    files: set[str] = field(default_factory=set)

    def has_room(self, extra: int) -> bool:
        """Return whether the user can store `extra` more units."""
        return self.capacity is None or self.used + extra <= self.capacity


class CloudStorage:
    """Users, their files and a storage limit for each user."""

    def __init__(self) -> None:
        self._files: dict[str, _File] = {}
        self._users: dict[str, _User] = {}

    # ---- internal helpers ----

    def _get_user(self, user_id: str) -> _User | None:
        """Return a user with a limit, or None."""
        _require_name("user_id", user_id)
        user = self._users.get(user_id)
        if user is None or user.capacity is None:
            return None
        return user

    def _insert(self, file_name: str, size: int, owner: str) -> None:
        self._files[file_name] = _File(size, owner)
        user = self._users[owner]
        user.files.add(file_name)
        user.used += size

    def _remove(self, file_name: str) -> _File:
        file = self._files.pop(file_name)
        user = self._users[file.owner]
        user.files.discard(file_name)
        user.used -= file.size
        return file

    def _try_insert(self, file_name: str, size: int, owner: str) -> bool:
        """Insert a new file if its name is free and it fits in the owner's space."""
        if file_name in self._files or not self._users[owner].has_room(size):
            return False
        self._insert(file_name, size, owner)
        return True

    # ---- public API ----

    def add_user(self, user_id: str, capacity: int) -> bool:
        """Create a user. Return False if the id is already in use."""
        _require_name("user_id", user_id)
        _require_amount("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(capacity)
        return True

    def add_file_by(self, user_id: str, file_name: str, size: int) -> int | None:
        """Store a new file for the user and return the remaining capacity, or None."""
        user = self._get_user(user_id)
        _require_name("file_name", file_name)
        _require_amount("size", size)
        if user is None or not self._try_insert(file_name, size, user_id):
            return None
        return user.capacity - user.used

    def get_file_size(self, file_name: str) -> int | None:
        """Return the current size of the file, or None if it does not exist."""
        _require_name("file_name", file_name)
        file = self._files.get(file_name)
        return file.size if file is not None else None

    def update_capacity(self, user_id: str, new_capacity: int) -> int | None:
        """Set a new limit and delete the largest files until the rest fit.

        Files of equal size are deleted in ascending order of name. Return the number
        of deleted files, or None if the user is unknown.
        """
        user = self._get_user(user_id)
        _require_amount("new_capacity", new_capacity)
        if user is None:
            return None
        user.capacity = new_capacity
        deleted = 0
        while user.used > new_capacity:
            largest = min(user.files, key=lambda name: (-self._files[name].size, name))
            self._remove(largest)
            deleted += 1
        return deleted

    def compress_file(self, user_id: str, file_name: str) -> int | None:
        """Rename the file to `<file_name>.compressed` and halve its size, rounding down.

        Return the remaining capacity, or None if the call is refused.
        """
        user = self._get_user(user_id)
        _require_name("file_name", file_name)
        if user is None or file_name not in user.files:
            return None
        compressed_name = file_name + SUFFIX
        if file_name.endswith(SUFFIX) or compressed_name in self._files:
            return None
        file = self._remove(file_name)
        self._insert(compressed_name, file.size // 2, user_id)
        return user.capacity - user.used

    def decompress_file(self, user_id: str, file_name: str) -> int | None:
        """Restore the original name of a compressed file and double its size.

        Return the remaining capacity, or None if the call is refused.
        """
        user = self._get_user(user_id)
        _require_name("file_name", file_name)
        if user is None or file_name not in user.files:
            return None
        if not file_name.endswith(SUFFIX):
            return None
        original_name = file_name.replace(SUFFIX, "")
        if not original_name or original_name in self._files:
            return None
        size = self._files[file_name].size
        if not user.has_room(size):  # the file grows from size to 2 * size
            return None
        self._remove(file_name)
        self._insert(original_name, size * 2, user_id)
        return user.capacity - user.used


class LeveledCloudStorage(CloudStorage):
    """CloudStorage with an unlimited administrator, file copies and a search."""

    def __init__(self) -> None:
        super().__init__()
        self._users[ADMIN] = _User(capacity=None)

    def add_file(self, file_name: str, size: int) -> bool:
        """Store a new file for the administrator. Return False if the name is in use."""
        _require_name("file_name", file_name)
        _require_amount("size", size)
        return self._try_insert(file_name, size, ADMIN)

    def copy_file(self, name_from: str, name_to: str) -> bool:
        """Copy a file within its owner's space. Return False if the call is refused."""
        _require_name("name_from", name_from)
        _require_name("name_to", name_to)
        source = self._files.get(name_from)
        if source is None:
            return False
        return self._try_insert(name_to, source.size, source.owner)

    def find_file(self, prefix: str, suffix: str) -> list[str]:
        """Return matching files as "name(size)", ordered by size and then by name."""
        if not isinstance(prefix, str) or not isinstance(suffix, str):
            raise ValueError("prefix and suffix must be strings")
        matches = [
            (file.size, name)
            for name, file in self._files.items()
            if name.startswith(prefix) and name.endswith(suffix)
        ]
        matches.sort(reverse=True)
        return [f"{name}({size})" for size, name in matches]
