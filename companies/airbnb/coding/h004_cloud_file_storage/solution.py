"""In-memory file storage in four levels, in the two versions that were reported."""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field

ADMIN = "admin"  # owns every file that was added without a user


def _check_int(label: str, value: int) -> None:
    """Reject bools, non-integers and negative numbers."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be an integer of at least 0, got {value!r}")


def _check_text(label: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


@dataclass
class _File:
    size: int                    # the stored size, which is what the owner pays for
    owner: str
    original: int | None = None  # the size before compression, None when not compressed


@dataclass
class _User:
    capacity: int | None         # None means no limit, which only the administrator has
    used: int = 0                # always equal to the sum of the stored sizes
    files: set[str] = field(default_factory=set)

    def fits(self, delta: int) -> bool:
        """Say whether the used space may change by delta."""
        return self.capacity is None or self.used + delta <= self.capacity


class FileStorage:
    """The base version: files, copies, search, user capacities and compression."""

    def __init__(self) -> None:
        self._files: dict[str, _File] = {}
        self._users: dict[str, _User] = {ADMIN: _User(capacity=None)}

    # ------------------------------------------------ all storage changes go here
    def _store(self, name: str, file: _File) -> bool:
        """Add a new file and charge its owner. Return False when it does not fit."""
        owner = self._users[file.owner]
        if not owner.fits(file.size):
            return False
        self._files[name] = file
        owner.files.add(name)
        owner.used += file.size
        return True

    def _resize(self, file: _File, new_size: int) -> bool:
        """Change a stored size and charge the difference. Return False when it does not fit."""
        owner = self._users[file.owner]
        delta = new_size - file.size
        if not owner.fits(delta):
            return False
        file.size = new_size
        owner.used += delta
        return True

    def _limited_user(self, user_id: str) -> _User | None:
        """Return the user, or None for a missing id and for the administrator."""
        _check_text("user_id", user_id)
        return None if user_id == ADMIN else self._users.get(user_id)

    # ------------------------------------------------ level 1
    def add_file(self, name: str, size: int) -> bool:
        """Store a new file that belongs to the administrator.

        Return True, or False when the name is already in use.
        """
        _check_text("name", name)
        _check_int("size", size)
        return name not in self._files and self._store(name, _File(size, ADMIN))

    def copy_file(self, source: str, target: str) -> bool:
        """Store a copy of source under the name target, for the owner of source.

        Return True. Return False and change nothing when source is missing, when
        target is in use, or when the copy does not fit in the owner's capacity.
        """
        _check_text("source", source)
        _check_text("target", target)
        file = self._files.get(source)
        if file is None or target in self._files:
            return False
        # A new record, so that a later change to one file does not reach the other.
        return self._store(target, _File(file.size, file.owner, file.original))

    def get_file_size(self, name: str) -> int | None:
        """Return the size the file takes up now, or None when it is missing."""
        _check_text("name", name)
        file = self._files.get(name)
        return None if file is None else file.size

    # ------------------------------------------------ level 2
    def search(self, prefix: str, suffix: str) -> list[str]:
        """Return the names that start with prefix and end with suffix, ascending."""
        for label, text in (("prefix", prefix), ("suffix", suffix)):
            if not isinstance(text, str):
                raise ValueError(f"{label} must be a string, got {text!r}")
        return sorted(n for n in self._files if n.startswith(prefix) and n.endswith(suffix))

    # ------------------------------------------------ level 3
    def add_user(self, user_id: str, capacity: int) -> bool:
        """Create a user with a total capacity.

        Return True, or False when the id is already in use. ADMIN is always in use.
        """
        _check_text("user_id", user_id)
        _check_int("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(capacity)
        return True

    def add_file_by(self, user_id: str, name: str, size: int) -> int | None:
        """Store a new file that belongs to the user.

        Return the capacity the user has left. Return None and change nothing when
        the user is missing or is ADMIN, the name is in use, or the file does not fit.
        """
        user = self._limited_user(user_id)
        _check_text("name", name)
        _check_int("size", size)
        if user is None or name in self._files or not self._store(name, _File(size, user_id)):
            return None
        return self.get_remaining(user_id)

    def get_creator(self, name: str) -> str | None:
        """Return the id of the file's owner, or None when the file is missing."""
        _check_text("name", name)
        file = self._files.get(name)
        return None if file is None else file.owner

    def get_remaining(self, user_id: str) -> int | None:
        """Return the capacity the user has left, or None for a missing user or ADMIN."""
        user = self._limited_user(user_id)
        if user is None:
            return None
        assert user.capacity is not None
        return user.capacity - user.used  # derived, so no third counter can go wrong

    def update_capacity(self, user_id: str, capacity: int) -> int | None:
        """Replace the user's total capacity and return what is left.

        Return None and change nothing when the user is missing or is ADMIN, or when
        the user's files already take up more than the new capacity.
        """
        user = self._limited_user(user_id)
        _check_int("capacity", capacity)
        if user is None or user.used > capacity:
            return None
        user.capacity = capacity
        return self.get_remaining(user_id)

    def update_capacity_evicting(self, user_id: str, capacity: int) -> list[str] | None:
        """Variant: replace the total capacity, and delete files when they no longer fit.

        Files are deleted one at a time until the rest fit. The one with the largest
        current size goes first, and equal sizes go by name, ascending. Return the
        deleted names in that order, or None when the user is missing or is ADMIN.
        """
        user = self._limited_user(user_id)
        _check_int("capacity", capacity)
        if user is None:
            return None
        user.capacity = capacity
        deleted: list[str] = []
        for name in sorted(user.files, key=lambda n: (-self._files[n].size, n)):
            if user.used <= capacity:
                break
            user.used -= self._files.pop(name).size
            user.files.remove(name)
            deleted.append(name)
        return deleted

    # ------------------------------------------------ level 4
    def compress_file(self, name: str) -> int | None:
        """Halve the size the file takes up, rounding up, and return the new size.

        Return None when the file is missing or is already compressed.
        """
        _check_text("name", name)
        file = self._files.get(name)
        if file is None or file.original is not None:
            return None
        original = file.size
        self._resize(file, (original + 1) // 2)  # never larger, so it cannot be refused
        file.original = original
        return file.size

    def decompress_file(self, name: str) -> int | None:
        """Give the file its original size back and return that size.

        Return None and change nothing when the file is missing or not compressed, or
        when the original size does not fit in the owner's capacity.
        """
        _check_text("name", name)
        file = self._files.get(name)
        if file is None or file.original is None or not self._resize(file, file.original):
            return None
        file.original = None
        return file.size


# ==================================================== the merge and backup version
@dataclass
class _Owner:
    """A user of CloudStorage, or its administrator."""

    capacity: int | None  # None means no limit
    used: int = 0         # always equal to sum(files.values())
    files: dict[str, int] = field(default_factory=dict)  # name -> size
    backup: dict[str, int] | None = None  # None means no backup was made

    def left(self) -> int:
        assert self.capacity is not None
        return self.capacity - self.used


class CloudStorage:
    """The other version: ranking, user merges and backups instead of copies and compression."""

    def __init__(self) -> None:
        self._users: dict[str, _Owner] = {ADMIN: _Owner(capacity=None)}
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
        """Store a file that belongs to the administrator.

        Return True, or False when the name is already in use.
        """
        _check_text("name", name)
        _check_int("size", size)
        if name in self._owner_of:
            return False
        self._attach(self._users[ADMIN], name, size)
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

        Return True, or False when the id is already in use. ADMIN is always in use.
        """
        _check_text("user_id", user_id)
        _check_int("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _Owner(capacity)
        return True

    def add_file_by(self, user_id: str, name: str, size: int) -> int | None:
        """Store a file that belongs to the user.

        Return the capacity the user has left. Return None when the user is missing
        or is ADMIN, the name is in use, or the file does not fit.
        """
        _check_text("user_id", user_id)
        _check_text("name", name)
        _check_int("size", size)
        user = self._users.get(user_id)
        if user_id == ADMIN or user is None or name in self._owner_of or size > user.left():
            return None
        self._attach(user, name, size)
        return user.left()

    def merge_user(self, user_id_1: str, user_id_2: str) -> int | None:
        """Give the capacity and files of the second user to the first one.

        The second user is deleted, together with its backup. Return the capacity
        the first user has left. Return None when the ids are equal, a user is
        missing, or one of them is ADMIN.
        """
        _check_text("user_id_1", user_id_1)
        _check_text("user_id_2", user_id_2)
        if user_id_1 == user_id_2 or ADMIN in (user_id_1, user_id_2):
            return None
        if user_id_1 not in self._users or user_id_2 not in self._users:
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
        """Save the user's current files and replace any earlier backup. ADMIN is allowed.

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

        A saved name that now belongs to somebody else is skipped. Without a backup,
        all current files are removed. The backup stays available. ADMIN is allowed.
        Return the number of restored files, or None when the user is missing.
        """
        _check_text("user_id", user_id)
        user = self._users.get(user_id)
        if user is None:
            return None
        for name in list(user.files):  # clear first, so the user cannot block itself
            self._detach(name)
        # No capacity check is needed. The saved files fitted when they were saved,
        # and a user's capacity never goes down.
        for name, size in (user.backup or {}).items():
            if name not in self._owner_of:
                self._attach(user, name, size)
        return len(user.files)
