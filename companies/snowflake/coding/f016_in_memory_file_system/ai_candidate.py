"""In-memory file system built as a tree of directory and file nodes.

Each public method parses its path once and walks the tree one name at a time.
`ExtendedFileSystem` adds `delete` and `mv` on top of the four base methods.
"""

from __future__ import annotations

from typing import Union


class DirectoryNotEmptyError(OSError):
    """Raised when a non-recursive delete targets a directory with entries."""


class _FileNode:
    """A text file."""

    __slots__ = ("text",)

    def __init__(self) -> None:
        self.text: str = ""


class _DirNode:
    """A directory that maps each entry name to its node."""

    __slots__ = ("entries",)

    def __init__(self) -> None:
        self.entries: dict[str, _Node] = {}


_Node = Union[_FileNode, _DirNode]


def _parse(path: str) -> list[str]:
    """Split an absolute path into names. The root gives an empty list."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError(f"not an absolute path: {path!r}")
    if path == "/":
        return []
    names = path.split("/")[1:]
    if not all(names):
        raise ValueError(f"empty name in path: {path!r}")
    return names


class FileSystem:
    """Directories and text files under a single root directory."""

    def __init__(self) -> None:
        self._root = _DirNode()

    def ls(self, path: str) -> list[str]:
        """List a directory in lexicographic order, or return [name] for a file."""
        names = _parse(path)
        node = self._lookup(names, path)
        if isinstance(node, _FileNode):
            return [names[-1]]
        return sorted(node.entries)

    def mkdir(self, path: str) -> None:
        """Create a directory and any missing parents."""
        names = _parse(path)
        if not names:
            return
        parent = self._make_dirs(names[:-1], path)
        existing = parent.entries.get(names[-1])
        if existing is None:
            parent.entries[names[-1]] = _DirNode()
        elif isinstance(existing, _FileNode):
            raise FileExistsError(f"a file already exists at {path!r}")

    def addContentToFile(self, filePath: str, content: str) -> None:
        """Append content to a file, creating the file and its parents if needed."""
        names = _parse(filePath)
        parent = self._make_dirs(names[:-1], filePath)
        if not isinstance(content, str):
            raise TypeError(f"content must be a string, not {type(content).__name__}")
        if not names:
            raise IsADirectoryError("the root is a directory")
        node = parent.entries.get(names[-1])
        if node is None:
            node = parent.entries[names[-1]] = _FileNode()
        elif isinstance(node, _DirNode):
            raise IsADirectoryError(f"a directory exists at {filePath!r}")
        node.text += content

    def readContentFromFile(self, filePath: str) -> str:
        """Return the full text of a file."""
        node = self._lookup(_parse(filePath), filePath)
        if isinstance(node, _DirNode):
            raise IsADirectoryError(f"a directory exists at {filePath!r}")
        return node.text

    def _lookup(self, names: list[str], path: str) -> _Node:
        """Return the node at the end of names, starting from the root."""
        node: _Node = self._root
        for name in names:
            if isinstance(node, _FileNode):
                raise NotADirectoryError(f"a file is in the middle of {path!r}")
            if name not in node.entries:
                raise FileNotFoundError(f"no entry {name!r} on the path {path!r}")
            node = node.entries[name]
        return node

    def _lookup_dir(self, names: list[str], path: str) -> _DirNode:
        """Return the directory at the end of names."""
        node = self._lookup(names, path)
        if isinstance(node, _FileNode):
            raise NotADirectoryError(f"a file is in the middle of {path!r}")
        return node

    def _make_dirs(self, names: list[str], path: str) -> _DirNode:
        """Return the directory at the end of names, creating missing ones."""
        node = self._root
        for name in names:
            child = node.entries.get(name)
            if child is None:
                child = node.entries[name] = _DirNode()
            elif isinstance(child, _FileNode):
                raise NotADirectoryError(f"a file is in the middle of {path!r}")
            node = child
        return node


class ExtendedFileSystem(FileSystem):
    """A FileSystem with delete and mv."""

    def delete(self, path: str, recursive: bool = False) -> None:
        """Remove a file, an empty directory, or a whole tree when recursive."""
        names = _parse(path)
        if not names:
            raise ValueError("cannot delete the root")
        parent, node = self._lookup_entry(names, path)
        if isinstance(node, _DirNode) and node.entries and not recursive:
            raise DirectoryNotEmptyError(f"directory is not empty: {path!r}")
        del parent.entries[names[-1]]

    def mv(self, source: str, destination: str) -> None:
        """Move a file or a directory to the exact path destination."""
        source_names = _parse(source)
        target_names = _parse(destination)
        if not source_names:
            raise ValueError("cannot move the root")
        source_parent, node = self._lookup_entry(source_names, source)
        if destination != source and destination.startswith(source):
            raise ValueError(f"cannot move {source!r} into itself")
        if not target_names:
            raise FileExistsError("the root already exists")
        target_parent = self._lookup_dir(target_names[:-1], destination)
        if target_names[-1] in target_parent.entries:
            raise FileExistsError(f"destination already exists: {destination!r}")
        target_parent.entries[target_names[-1]] = node
        del source_parent.entries[source_names[-1]]

    def _lookup_entry(self, names: list[str], path: str) -> tuple[_DirNode, _Node]:
        """Return the parent directory and the node of an entry below the root."""
        parent = self._lookup_dir(names[:-1], path)
        if names[-1] not in parent.entries:
            raise FileNotFoundError(f"no entry {names[-1]!r} on the path {path!r}")
        return parent, parent.entries[names[-1]]
