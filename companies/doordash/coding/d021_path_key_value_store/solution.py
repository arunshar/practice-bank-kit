"""A key-value store whose keys look like directory paths."""

from __future__ import annotations

ROOT_PATH = "/"
ROOT_VALUE = "root"
OK = "OK"


class PathStoreError(Exception):
    """Base class for every error that the store raises."""


class InvalidPathError(PathStoreError, ValueError):
    """The given text is not a valid path."""


class PathNotFoundError(PathStoreError):
    """The path, or the path directly above a new one, does not exist."""


class PathExistsError(PathStoreError):
    """The path that should be created exists already."""


class NotLeafError(PathStoreError):
    """The path cannot be deleted because other paths are below it."""


class RootDeletionError(PathStoreError):
    """The root cannot be deleted."""


class _Node:
    """One stored path: its value and its children by name."""

    __slots__ = ("value", "children")

    def __init__(self, value: str) -> None:
        self.value = value
        self.children: dict[str, _Node] = {}


def _split_path(path: str) -> list[str]:
    """Return the names in a valid path. The root gives an empty list."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise InvalidPathError(f"a path must be a string starting with '/': {path!r}")
    if path == ROOT_PATH:
        return []
    names = path[1:].split("/")
    # An empty name means a double slash or a trailing slash.
    if "" in names:
        raise InvalidPathError(f"a path must not hold an empty name: {path!r}")
    return names


class PathKeyValueStore:
    """Store one string value per path. A new store holds only "/" with value "root"."""

    def __init__(self) -> None:
        self._root = _Node(ROOT_VALUE)

    def create(self, path: str, value: str) -> str:
        """Return "OK" after adding a new path with a value.

        Raise PathExistsError if the path exists, and PathNotFoundError if the
        path directly above it does not exist.
        """
        names = _split_path(path)
        if not names:
            raise PathExistsError("the root exists already")
        parent = self._find(names[:-1], path)
        if names[-1] in parent.children:
            raise PathExistsError(f"path exists already: {path!r}")
        parent.children[names[-1]] = _Node(value)
        return OK

    def set(self, path: str, value: str) -> str:
        """Return "OK" after replacing the value of an existing path.

        Raise PathNotFoundError if the path does not exist.
        """
        self._find(_split_path(path), path).value = value
        return OK

    def get(self, path: str) -> str:
        """Return the value of an existing path, or raise PathNotFoundError."""
        return self._find(_split_path(path), path).value

    def remove(self, path: str) -> str:
        """Return "OK" after removing an existing path that has nothing below it.

        Raise RootDeletionError for the root, PathNotFoundError for a missing
        path, and NotLeafError if anything is below the path.
        """
        parent, name = self._find_parent_for_removal(path)
        if parent.children[name].children:
            raise NotLeafError(f"path has other paths below it: {path!r}")
        del parent.children[name]
        return OK

    # The problem text calls this operation delete, and the signature says remove.
    delete = remove

    def _find(self, names: list[str], path: str) -> _Node:
        """Walk down from the root. The full path is used only in the message."""
        node = self._root
        for name in names:
            child = node.children.get(name)
            if child is None:
                raise PathNotFoundError(f"missing name {name!r} while resolving {path!r}")
            node = child
        return node

    def _find_parent_for_removal(self, path: str) -> tuple[_Node, str]:
        """Return the parent node and the last name of a removable path."""
        names = _split_path(path)
        if not names:
            raise RootDeletionError("the root cannot be deleted")
        parent = self._find(names[:-1], path)
        if names[-1] not in parent.children:
            raise PathNotFoundError(f"path does not exist: {path!r}")
        return parent, names[-1]


class ExtendedPathStore(PathKeyValueStore):
    """A PathKeyValueStore that also supports the variants."""

    def upsert(self, path: str, value: str) -> str:
        """Return "OK" after giving the path this value, whether or not it existed.

        A missing path is added only if the path directly above it exists.
        Raise PathNotFoundError otherwise.
        """
        names = _split_path(path)
        if not names:
            self._root.value = value
            return OK
        parent = self._find(names[:-1], path)
        child = parent.children.get(names[-1])
        if child is None:
            parent.children[names[-1]] = _Node(value)
        else:
            child.value = value
        return OK

    def list_children(self, path: str) -> list[str]:
        """Return the names directly below an existing path, in sorted order.

        Raise PathNotFoundError if the path does not exist.
        """
        return sorted(self._find(_split_path(path), path).children)

    def create_with_parents(self, path: str, value: str, parent_value: str = "") -> str:
        """Return "OK" after adding a new path and every missing path above it.

        Each path added above the target gets parent_value. Paths that exist
        keep their values. Raise PathExistsError if the target exists.
        """
        names = _split_path(path)
        # Walk through the part that exists already, without changing anything.
        node = self._root
        depth = 0
        while depth < len(names) and names[depth] in node.children:
            node = node.children[names[depth]]
            depth += 1
        if depth == len(names):
            raise PathExistsError(f"path exists already: {path!r}")
        # The target is missing, so nothing below this line can fail.
        for name in names[depth:]:
            child = _Node(parent_value)
            node.children[name] = child
            node = child
        node.value = value
        return OK

    def delete_subtree(self, path: str) -> str:
        """Return "OK" after removing an existing path and everything below it.

        Raise RootDeletionError for the root and PathNotFoundError for a
        missing path.
        """
        parent, name = self._find_parent_for_removal(path)
        del parent.children[name]
        return OK
