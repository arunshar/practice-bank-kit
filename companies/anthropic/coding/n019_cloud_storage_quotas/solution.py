"""Cloud storage in four levels with a string command interface, plus two practice variants."""
from __future__ import annotations

from dataclasses import dataclass, field

ADMIN = "admin"          # owns every file that ADD_FILE stores
SUFFIX = ".COMPRESSED"   # the ending of every compressed file name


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
        """Say whether the used space may change by delta."""
        return self.capacity is None or self.used + delta <= self.capacity


class CloudStorage:
    """The four levels as methods that return Python values. None means failure."""

    def __init__(self) -> None:
        self._files: dict[str, _File] = {}
        self._users: dict[str, _User] = {ADMIN: _User(capacity=None)}

    # ------------------------------------------------ every change goes through these two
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

    def _limited_user(self, user_id: str) -> _User | None:
        """Return the user, or None for an unknown id and for the administrator."""
        _check_text("user_id", user_id)
        return None if user_id == ADMIN else self._users.get(user_id)

    def _owned_file(self, user_id: str, name: str) -> _File | None:
        """Return the file when this user owns it, and None otherwise."""
        user = self._limited_user(user_id)
        _check_text("name", name)
        return self._files[name] if user is not None and name in user.files else None

    def _left(self, user_id: str) -> int:
        user = self._users[user_id]
        assert user.capacity is not None
        return user.capacity - user.used  # derived, so no third counter can go wrong

    # ------------------------------------------------ level 1
    def add_file(self, name: str, size: int) -> bool:
        """Return True after storing a new file for ADMIN, or False when the name is in use."""
        _check_text("name", name)
        _check_int("size", size)
        return self._store(name, size, ADMIN)

    def copy_file(self, name_from: str, name_to: str) -> bool:
        """Return True after storing a copy that belongs to the owner of name_from.

        Return False and change nothing when name_from is not a file, when name_to is
        in use, or when the copy does not fit in the owner's capacity.
        """
        _check_text("name_from", name_from)
        _check_text("name_to", name_to)
        file = self._files.get(name_from)
        return file is not None and self._store(name_to, file.size, file.owner)

    def get_file_size(self, name: str) -> int | None:
        """Return the current size of the file, or None when it is missing."""
        _check_text("name", name)
        file = self._files.get(name)
        return None if file is None else file.size

    # ------------------------------------------------ level 2
    def find_file(self, prefix: str, suffix: str) -> str:
        """Return the matching files as "n1(s1), n2(s2)", or "" when nothing matches.

        A name matches when it starts with prefix and ends with suffix. Larger files
        come first, and equal sizes go by name, ascending.
        """
        _check_text("prefix", prefix, allow_empty=True)
        _check_text("suffix", suffix, allow_empty=True)
        found = [(-file.size, name) for name, file in self._files.items()
                 if name.startswith(prefix) and name.endswith(suffix)]
        return ", ".join(f"{name}({-minus_size})" for minus_size, name in sorted(found))

    # ------------------------------------------------ level 3
    def add_user(self, user_id: str, capacity: int) -> bool:
        """Return True after creating the user, or False when the id is in use, as ADMIN is."""
        _check_text("user_id", user_id)
        _check_int("capacity", capacity)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(capacity)
        return True

    def add_file_by(self, user_id: str, name: str, size: int) -> int | None:
        """Return the capacity left after storing a file for the user, or None on failure.

        It fails when the user is unknown or is ADMIN, the name is in use, or the file
        does not fit. A failed call changes nothing.
        """
        user = self._limited_user(user_id)
        _check_text("name", name)
        _check_int("size", size)
        if user is None or not self._store(name, size, user_id):
            return None
        return self._left(user_id)

    def update_capacity(self, user_id: str, capacity: int) -> int | None:
        """Return the number of files deleted so that the rest fit in the new capacity.

        The largest current size is deleted first, and equal sizes go by name, ascending.
        Return None when the user is unknown or is ADMIN.
        """
        user = self._limited_user(user_id)
        _check_int("capacity", capacity)
        if user is None:
            return None
        user.capacity = capacity
        if user.used <= capacity:
            return 0
        doomed = plan_evictions({name: self._files[name].size for name in user.files}, capacity)
        for name in doomed:
            self._drop(name)
        return len(doomed)

    # ------------------------------------------------ level 4
    def compress_file(self, user_id: str, name: str) -> int | None:
        """Return the capacity left after replacing name by name + SUFFIX at half the size.

        The half rounds down. Return None and change nothing when the user does not own
        such a file, the name already ends in SUFFIX, or the new name is in use.
        """
        file = self._owned_file(user_id, name)
        if file is None or name.endswith(SUFFIX) or name + SUFFIX in self._files:
            return None
        self._drop(name)
        self._store(name + SUFFIX, file.size // 2, user_id)  # smaller, so it fits
        return self._left(user_id)

    def decompress_file(self, user_id: str, name: str) -> int | None:
        """Return the capacity left after removing SUFFIX from the name and doubling the size.

        Return None and change nothing when the user does not own such a file, the name
        does not end in SUFFIX or has nothing before it, the new name is in use, or the
        doubled size does not fit.
        """
        file = self._owned_file(user_id, name)
        if file is None or not name.endswith(SUFFIX):
            return None
        plain = name[:-len(SUFFIX)]
        # The compressed file goes away, so only the growth needs room. The growth is
        # 2 * size - size, which is size. Check it all before the first change.
        if not plain or plain in self._files or not self._users[user_id].fits(file.size):
            return None
        self._drop(name)
        self._store(plain, 2 * file.size, user_id)
        return self._left(user_id)


# ==================================================== the string interface
# verb -> (method name, argument kinds), where "t" is text and "n" is a number
_COMMANDS: dict[str, tuple[str, str]] = {
    "ADD_FILE": ("add_file", "tn"),
    "COPY_FILE": ("copy_file", "tt"),
    "GET_FILE_SIZE": ("get_file_size", "t"),
    "FIND_FILE": ("find_file", "tt"),
    "ADD_USER": ("add_user", "tn"),
    "ADD_FILE_BY": ("add_file_by", "ttn"),
    "UPDATE_CAPACITY": ("update_capacity", "tn"),
    "COMPRESS_FILE": ("compress_file", "tt"),
    "DECOMPRESS_FILE": ("decompress_file", "tt"),
}


def _parse_number(text: str) -> int:
    # str.isdigit also accepts digits of other scripts, so compare with the ASCII ten.
    if not isinstance(text, str) or not text or any(c not in "0123456789" for c in text):
        raise ValueError(f"expected a decimal number, got {text!r}")
    return int(text)


def _encode(value: bool | int | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):  # before the number case, because a bool is an int
        return "true" if value else "false"
    return str(value)


def run_commands(commands: list[list[str]]) -> list[str]:
    """Return one result string per command, for commands that run in turn on a new storage.

    True and False become "true" and "false", None becomes "", and a number becomes
    decimal text. An unknown verb, a wrong argument count or a malformed number raises
    ValueError.
    """
    storage = CloudStorage()
    results: list[str] = []
    for command in commands:
        if not command or command[0] not in _COMMANDS:
            raise ValueError(f"unknown command {command!r}")
        method, kinds = _COMMANDS[command[0]]
        raw = command[1:]
        if len(raw) != len(kinds):
            raise ValueError(f"wrong number of arguments in {command!r}")
        args = [_parse_number(a) if kind == "n" else a for a, kind in zip(raw, kinds)]
        results.append(_encode(getattr(storage, method)(*args)))
    return results


# ==================================================== variant: a tree of directories
def parse_path(path: str) -> list[str]:
    """Return the names along an absolute path, and [] for the root.

    Empty parts and "." are skipped, so a trailing slash has no effect. A ".." removes
    the name before it and does nothing at the root. A path that does not start with
    "/" raises ValueError.
    """
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError(f"an absolute path must start with '/', got {path!r}")
    parts: list[str] = []
    for part in path.split("/"):
        if part == "..":
            del parts[-1:]  # does nothing on an empty list
        elif part and part != ".":
            parts.append(part)
    return parts


class PathFileSystem:
    """Variant 1. Directories are real here. A refused call changes nothing."""

    def __init__(self) -> None:
        # A directory is a dict from name to entry. A file is a str with its text.
        self._root: dict = {}

    def _find(self, parts: list[str]) -> dict | str | None:
        node: dict | str | None = self._root
        for part in parts:
            if not isinstance(node, dict):
                return None  # the path goes through a file or a missing name
            node = node.get(part)
        return node

    def _parent(self, parts: list[str]) -> dict | None:
        """Return the directory that holds the last name. The root has no parent."""
        parent = self._find(parts[:-1]) if parts else None
        return parent if isinstance(parent, dict) else None

    def _create(self, path: str, node: dict | str) -> bool:
        parts = parse_path(path)
        parent = self._parent(parts)
        if parent is None or parts[-1] in parent:
            return False
        parent[parts[-1]] = node
        return True

    def mkdir(self, path: str) -> bool:
        """Return True after making one directory, or False.

        It is False when path exists or when the directory above it does not.
        """
        return self._create(path, {})

    def touch(self, path: str) -> bool:
        """Return True after making an empty file, or False under the rules of mkdir."""
        return self._create(path, "")

    def write(self, path: str, text: str) -> bool:
        """Return True after replacing the text of a file, which is created when missing.

        It is False when path is a directory or when the directory above it is missing.
        """
        _check_text("text", text, allow_empty=True)
        parts = parse_path(path)
        parent = self._parent(parts)
        if parent is None or isinstance(parent.get(parts[-1]), dict):
            return False
        parent[parts[-1]] = text
        return True

    def read(self, path: str) -> str | None:
        """Return the text of the file, or None when path is not a file."""
        node = self._find(parse_path(path))
        return node if isinstance(node, str) else None

    def ls(self, path: str) -> list[str] | None:
        """Return the names in the directory, ascending, or None when path is missing.

        For a file, the result holds only the name of that file.
        """
        parts = parse_path(path)
        node = self._find(parts)
        if node is None:
            return None
        return sorted(node) if isinstance(node, dict) else [parts[-1]]

    def rm(self, path: str) -> bool:
        """Return True after removing a file, or a directory with all of its contents.

        It is False when path is missing or is the root.
        """
        parts = parse_path(path)
        parent = self._parent(parts)
        if parent is None or parts[-1] not in parent:
            return False
        del parent[parts[-1]]
        return True

    def mv(self, source: str, target: str) -> bool:
        """Return True after source has moved to exactly the path target, or False.

        It is False when source is missing or is the root, when target exists, when the
        directory above target is missing, or when target lies inside source.
        """
        old, new = parse_path(source), parse_path(target)
        old_parent, new_parent = self._parent(old), self._parent(new)
        if old_parent is None or old[-1] not in old_parent:
            return False
        if new_parent is None or new[-1] in new_parent or new[:len(old)] == old:
            return False
        new_parent[new[-1]] = old_parent.pop(old[-1])
        return True


# ==================================================== variant: the corrected helper
def plan_evictions(sizes: dict[str, int], capacity: int) -> list[str]:
    """Return the names to delete, in deletion order, so that the rest fit in capacity.

    The largest file goes first, and equal sizes go by name, ascending. The function
    stops as soon as the remaining sizes add up to at most capacity. It does not
    change its input.
    """
    _check_int("capacity", capacity)
    used = sum(sizes.values())
    doomed: list[str] = []
    for name in sorted(sizes, key=lambda n: (-sizes[n], n)):
        if used <= capacity:
            break
        used -= sizes[name]
        doomed.append(name)
    return doomed
