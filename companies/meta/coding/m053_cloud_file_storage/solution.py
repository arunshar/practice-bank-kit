"""Cloud file storage in four levels: files, ranking, users with limits, backups."""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field


def _check_int(label: str, value: int) -> None:
    """Reject bools, non-integers and negative numbers."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be an integer of at least 0, got {value!r}")


def _check_text(label: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


@dataclass
class _Owner:
    """A user, or the unlimited owner of files that no user added."""

    capacity: int | None  # None means no limit
    used: int = 0         # always equal to sum(files.values())
    files: dict[str, int] = field(default_factory=dict)  # name -> size
    backup: dict[str, int] | None = None  # None means no backup was made

    def left(self) -> int:
        assert self.capacity is not None
        return self.capacity - self.used


class CloudStorage:
    """An in-memory file store. File names are unique across the whole store."""

    def __init__(self) -> None:
        # The unowned files live outside _users, so no user id can collide with them.
        self._unowned = _Owner(capacity=None)
        self._users: dict[str, _Owner] = {}
        # Every stored name points back to its owner. The size lives only there.
        self._owner_of: dict[str, _Owner] = {}

    # ------------------------------------------------ the only two file mutations
    def _attach(self, owner: _Owner, name: str, size: int) -> None:
        owner.files[name] = size
        owner.used += size
        self._owner_of[name] = owner

    def _detach(self, name: str) -> int:
        owner = self._owner_of.pop(name)
        size = owner.files.pop(name)
        owner.used -= size
        return size

    # ------------------------------------------------ level 1
    def add_file(self, name: str, size: int) -> bool:
        """Store a file that belongs to no user.

        Return True, or False when the name is already in use.
        """
        _check_text("name", name)
        _check_int("size", size)
        if name in self._owner_of:
            return False
        self._attach(self._unowned, name, size)
        return True

    def get_file_size(self, name: str) -> int | None:
        """Return the size of the file, or None when it is missing."""
        _check_text("name", name)
        owner = self._owner_of.get(name)
        return None if owner is None else owner.files[name]

    def delete_file(self, name: str) -> int | None:
        """Remove the file, whoever owns it.

        Return its size, or None when it is missing.
        """
        _check_text("name", name)
        return self._detach(name) if name in self._owner_of else None

    # ------------------------------------------------ level 2
    def get_n_largest(self, prefix: str, n: int) -> list[str]:
        """Return up to n files whose names start with prefix, as "name(size)".

        Larger files come first, and equal sizes are ordered by name, ascending.
        """
        if not isinstance(prefix, str):
            raise ValueError(f"prefix must be a string, got {prefix!r}")
        _check_int("n", n)
        # The negative size sorts large files first and leaves names ascending.
        keys = (
            (-owner.files[name], name)
            for name, owner in self._owner_of.items()
            if name.startswith(prefix)
        )
        return [f"{name}({-minus_size})" for minus_size, name in heapq.nsmallest(n, keys)]

    # ------------------------------------------------ level 3
    def add_user(self, user_id: str, capacity: int) -> bool:
        """Create a user with a total capacity.

        Return True, or False when the id is already in use.
        """
        _check_text("user_id", user_id)
        _check_int("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _Owner(capacity)
        return True

    def add_file_by(self, user_id: str, name: str, size: int) -> int | None:
        """Store a file that belongs to the user.

        Return the capacity the user has left. Return None when the user is
        missing, the name is in use, or the file does not fit.
        """
        _check_text("user_id", user_id)
        _check_text("name", name)
        _check_int("size", size)
        user = self._users.get(user_id)
        if user is None or name in self._owner_of or size > user.left():
            return None
        self._attach(user, name, size)
        return user.left()

    def merge_user(self, user_id_1: str, user_id_2: str) -> int | None:
        """Give the capacity and files of the second user to the first one.

        The second user is deleted, together with its backup. Return the capacity
        the first user has left. Return None when the ids are equal or a user is
        missing.
        """
        _check_text("user_id_1", user_id_1)
        _check_text("user_id_2", user_id_2)
        if user_id_1 == user_id_2 or user_id_1 not in self._users or user_id_2 not in self._users:
            return None
        kept = self._users[user_id_1]
        gone = self._users.pop(user_id_2)
        assert kept.capacity is not None and gone.capacity is not None
        kept.capacity += gone.capacity
        for name, size in gone.files.items():  # names are unique, so none collide
            self._attach(kept, name, size)     # this also redirects the owner link
        return kept.left()

    # ------------------------------------------------ level 4
    def backup_user(self, user_id: str) -> int | None:
        """Save the user's current files and replace any earlier backup.

        Return the number of saved files, or None when the user is missing.
        """
        _check_text("user_id", user_id)
        user = self._users.get(user_id)
        if user is None:
            return None
        user.backup = dict(user.files)  # a copy, so later changes do not reach it
        return len(user.backup)

    def restore_user(self, user_id: str) -> int | None:
        """Replace the user's current files with the saved ones.

        A saved name that now belongs to somebody else is skipped. The backup stays
        available. Return the number of restored files, or None when the user or the
        backup is missing.
        """
        _check_text("user_id", user_id)
        user = self._users.get(user_id)
        if user is None or user.backup is None:
            return None
        for name in list(user.files):  # clear first, so the user cannot block itself
            self._detach(name)
        # No capacity check is needed. The saved files fitted when they were saved,
        # and a user's capacity never goes down.
        for name, size in user.backup.items():
            if name not in self._owner_of:
                self._attach(user, name, size)
        return len(user.files)
