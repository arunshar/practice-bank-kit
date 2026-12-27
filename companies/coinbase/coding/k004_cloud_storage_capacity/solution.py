"""Cloud storage with user capacity and compression, plus the wider four-level version."""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field

ADMIN = "admin"          # owns every file that LeveledCloudStorage.add_file stores
SUFFIX = ".compressed"   # the ending of every compressed file name


def _check_int(label: str, value: int) -> None:
    """Reject bools, non-integers and negative numbers."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be an integer of at least 0, got {value!r}")


def _check_text(label: str, value: str, allow_empty: bool = False) -> None:
    if not isinstance(value, str) or not (value or allow_empty):
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


@dataclass
class _File:
    size: int    # the current size, which is what the owner pays for
    owner: str


@dataclass
class _User:
    capacity: int | None  # None means no limit, which only the administrator has
    used: int = 0         # always equal to the sum of the sizes of the owned files
    files: set[str] = field(default_factory=set)

    def fits(self, delta: int) -> bool:
        """Say whether the used space may grow by delta."""
        return self.capacity is None or self.used + delta <= self.capacity


class CloudStorage:
    """Users, their files and their capacity limits. A result of None means failure."""

    def __init__(self) -> None:
        self._files: dict[str, _File] = {}
        self._users: dict[str, _User] = {}

    # ------------------------------------------------ every file change goes through these two
    def _store(self, name: str, size: int, owner: str) -> bool:
        """Add a file and charge its owner. Refuse a taken name or a file that does not fit."""
        user = self._users[owner]
        if name in self._files or not user.fits(size):
            return False
        self._files[name] = _File(size, owner)
        user.files.add(name)
        user.used += size
        return True

    def _drop(self, name: str) -> None:
        """Remove a file and give its space back to the owner."""
        file = self._files.pop(name)
        user = self._users[file.owner]
        user.files.remove(name)
        user.used -= file.size

    # ------------------------------------------------ lookups
    def _limited_user(self, user_id: str) -> _User | None:
        """Return the user, or None for an unknown id and for a user without a limit."""
        _check_text("user_id", user_id)
        user = self._users.get(user_id)
        return None if user is None or user.capacity is None else user

    def _owned_file(self, user_id: str, name: str) -> _File | None:
        """Return the file when this user owns it, and None otherwise."""
        user = self._limited_user(user_id)
        _check_text("file_name", name)
        return self._files[name] if user is not None and name in user.files else None

    def _left(self, user_id: str) -> int:
        user = self._users[user_id]
        assert user.capacity is not None
        return user.capacity - user.used  # derived, so no third counter can go wrong

    # ------------------------------------------------ public methods
    def add_user(self, user_id: str, capacity: int) -> bool:
        """Return True after creating the user, or False when the id is already in use."""
        _check_text("user_id", user_id)
        _check_int("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(capacity)
        return True

    def add_file_by(self, user_id: str, file_name: str, size: int) -> int | None:
        """Return the capacity left after storing a new file for the user, or None on failure.

        It fails when the user is unknown, the name is in use, or the file does not fit.
        A failed call changes nothing.
        """
        user = self._limited_user(user_id)
        _check_text("file_name", file_name)
        _check_int("size", size)
        if user is None or not self._store(file_name, size, user_id):
            return None
        return self._left(user_id)

    def get_file_size(self, file_name: str) -> int | None:
        """Return the current size of the file, or None when it is missing."""
        _check_text("file_name", file_name)
        file = self._files.get(file_name)
        return None if file is None else file.size

    def update_capacity(self, user_id: str, new_capacity: int) -> int | None:
        """Return the number of files deleted so that the rest fit in the new capacity.

        The largest current size is deleted first, and equal sizes go by name, ascending.
        Return None when the user is unknown.
        """
        user = self._limited_user(user_id)
        _check_int("new_capacity", new_capacity)
        if user is None:
            return None
        user.capacity = new_capacity
        if user.used <= new_capacity:
            return 0
        # The negative size puts the largest file on top and leaves names ascending.
        heap = [(-self._files[name].size, name) for name in user.files]
        heapq.heapify(heap)
        deleted = 0
        while user.used > new_capacity:  # ends at the latest when nothing is stored
            self._drop(heapq.heappop(heap)[1])
            deleted += 1
        return deleted

    def compress_file(self, user_id: str, file_name: str) -> int | None:
        """Return the capacity left after the file is compressed, or None on failure.

        The new name is file_name + SUFFIX, and the halved size rounds down.
        Return None and change nothing when the user does not own such a file, the name
        already ends in SUFFIX, or the new name is in use.
        """
        file = self._owned_file(user_id, file_name)
        if file is None or file_name.endswith(SUFFIX) or file_name + SUFFIX in self._files:
            return None
        self._drop(file_name)
        self._store(file_name + SUFFIX, file.size // 2, user_id)  # never larger, so it fits
        return self._left(user_id)

    def decompress_file(self, user_id: str, file_name: str) -> int | None:
        """Return the capacity left after the file is decompressed, or None on failure.

        The new name is file_name without SUFFIX, and the size doubles.
        Return None and change nothing when the user does not own such a file, the name
        does not end in SUFFIX or has nothing before it, the new name is in use, or the
        doubled size does not fit.
        """
        file = self._owned_file(user_id, file_name)
        if file is None or not file_name.endswith(SUFFIX):
            return None
        plain = file_name[:-len(SUFFIX)]  # cuts one ending only, unlike str.replace
        # The compressed file goes away, so only the growth needs room. The growth is
        # 2 * size - size, which is size. Check it all before the first change.
        if not plain or plain in self._files or not self._users[user_id].fits(file.size):
            return None
        self._drop(file_name)
        self._store(plain, 2 * file.size, user_id)
        return self._left(user_id)


class LeveledCloudStorage(CloudStorage):
    """The wider version, with files that belong to ADMIN, copies and a search.

    ADMIN always exists and has no limit. For ADMIN, add_user returns False, and the
    other inherited methods that take a user id return None.
    """

    def __init__(self) -> None:
        super().__init__()
        self._users[ADMIN] = _User(capacity=None)

    def add_file(self, file_name: str, size: int) -> bool:
        """Return True after storing a new file for ADMIN, or False when the name is in use."""
        _check_text("file_name", file_name)
        _check_int("size", size)
        return self._store(file_name, size, ADMIN)

    def copy_file(self, name_from: str, name_to: str) -> bool:
        """Return True after storing a copy that belongs to the owner of name_from.

        Return False and change nothing when name_from is missing, when name_to is in
        use, or when the copy does not fit in the owner's capacity.
        """
        _check_text("name_from", name_from)
        _check_text("name_to", name_to)
        file = self._files.get(name_from)
        return file is not None and self._store(name_to, file.size, file.owner)

    def find_file(self, prefix: str, suffix: str) -> list[str]:
        """Return the matching files as strings such as "a.txt(30)".

        A name matches when it starts with prefix and ends with suffix. Larger files
        come first, and equal sizes go by name, ascending.
        """
        _check_text("prefix", prefix, allow_empty=True)
        _check_text("suffix", suffix, allow_empty=True)
        found = [(-file.size, name) for name, file in self._files.items()
                 if name.startswith(prefix) and name.endswith(suffix)]
        return [f"{name}({-minus_size})" for minus_size, name in sorted(found)]
