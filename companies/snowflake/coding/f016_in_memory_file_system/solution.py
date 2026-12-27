"""An in-memory file system with directories and text files."""

from __future__ import annotations


class DirectoryNotEmptyError(OSError):
    """The directory still holds entries, and a recursive delete was not asked for."""


class _File:
    """A text file. Appends are kept as pieces, so an append copies no old text."""

    __slots__ = ("pieces",)

    def __init__(self) -> None:
        self.pieces: list[str] = []


class _Directory:
    """A directory: its entries by name."""

    __slots__ = ("children",)

    def __init__(self) -> None:
        self.children: dict[str, _File | _Directory] = {}


def _split_path(path: str) -> list[str]:
    """Return the names in a valid absolute path. The root gives an empty list."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError(f"a path must be a string that starts with '/': {path!r}")
    if path == "/":
        return []
    names = path[1:].split("/")
    # An empty name means a double slash or a trailing slash.
    if "" in names:
        raise ValueError(f"a path must not hold an empty name: {path!r}")
    return names


class FileSystem:
    """A file system that starts with only the empty root directory "/".

    Every method raises ValueError for a malformed path. A call that raises an
    error leaves the file system unchanged.
    """

    def __init__(self) -> None:
        self._root = _Directory()

    def ls(self, path: str) -> list[str]:
        """Return the sorted entry names of a directory, or [name] for a file.

        Raise FileNotFoundError if a name on the path is missing, and
        NotADirectoryError if the path goes through a file.
        """
        names = _split_path(path)
        node = self._find(names, path)
        if isinstance(node, _File):
            return [names[-1]]
        return sorted(node.children)

    def mkdir(self, path: str) -> None:
        """Create a directory and every missing directory above it.

        Do nothing if the directory exists. Raise FileExistsError if the path
        is a file, and NotADirectoryError if the path goes through a file.
        """
        names = _split_path(path)
        if not names:
            return
        parent = self._ensure_directory(names[:-1], path)
        node = parent.children.setdefault(names[-1], _Directory())
        if isinstance(node, _File):
            raise FileExistsError(f"a file has this path: {path!r}")

    def addContentToFile(self, filePath: str, content: str) -> None:
        """Append content to a file, and create the file first if it is missing.

        Missing directories above the file are created too. Raise
        IsADirectoryError if the path is a directory, NotADirectoryError if it
        goes through a file, and TypeError if content is not a string.
        """
        names = _split_path(filePath)
        if not isinstance(content, str):
            raise TypeError("content must be a string")
        if not names:
            raise IsADirectoryError("the root is a directory")
        parent = self._ensure_directory(names[:-1], filePath)
        node = parent.children.setdefault(names[-1], _File())
        if isinstance(node, _Directory):
            raise IsADirectoryError(f"a directory has this path: {filePath!r}")
        if content:
            node.pieces.append(content)

    def readContentFromFile(self, filePath: str) -> str:
        """Return the whole content of a file.

        Raise FileNotFoundError if a name on the path is missing,
        NotADirectoryError if the path goes through a file, and
        IsADirectoryError if the path is a directory.
        """
        node = self._find(_split_path(filePath), filePath)
        if isinstance(node, _Directory):
            raise IsADirectoryError(f"a directory has this path: {filePath!r}")
        return "".join(node.pieces)

    def _find(self, names: list[str], path: str) -> _File | _Directory:
        """Walk down from the root. The full path is used only in messages."""
        node: _File | _Directory = self._root
        for name in names:
            if isinstance(node, _File):
                raise NotADirectoryError(f"the path goes through a file: {path!r}")
            if name not in node.children:
                raise FileNotFoundError(f"{name!r} is missing in {path!r}")
            node = node.children[name]
        return node

    def _find_directory(self, names: list[str], path: str) -> _Directory:
        """Like _find, but the names must lead to a directory."""
        node = self._find(names, path)
        if isinstance(node, _File):
            raise NotADirectoryError(f"the path goes through a file: {path!r}")
        return node

    def _ensure_directory(self, names: list[str], path: str) -> _Directory:
        """Walk down from the root and add the directories that are missing.

        A file can only be met before the first missing name, because every
        node after that is new. So an error here comes before any change.
        """
        node = self._root
        for name in names:
            child = node.children.get(name)
            if child is None:
                child = node.children[name] = _Directory()
            elif isinstance(child, _File):
                raise NotADirectoryError(f"the path goes through a file: {path!r}")
            node = child
        return node


class ExtendedFileSystem(FileSystem):
    """A FileSystem that can also delete and move entries."""

    def delete(self, path: str, recursive: bool = False) -> None:
        """Remove a file or a directory.

        A directory with entries is removed only when recursive is true, and
        otherwise DirectoryNotEmptyError is raised. Raise ValueError for the
        root, FileNotFoundError if a name on the path is missing, and
        NotADirectoryError if the path goes through a file.
        """
        names = _split_path(path)
        if not names:
            raise ValueError("the root cannot be deleted")
        parent, node = self._find_entry(names, path)
        if isinstance(node, _Directory) and node.children and not recursive:
            raise DirectoryNotEmptyError(f"the directory is not empty: {path!r}")
        del parent.children[names[-1]]

    def mv(self, source: str, destination: str) -> None:
        """Give a file or a whole directory the new path destination.

        The directory above destination must exist, and destination must not.
        These checks run in order: ValueError if source is the root,
        FileNotFoundError or NotADirectoryError if source does not lead to an
        entry, ValueError if destination is below source, the same two errors
        if the directory above destination cannot be reached, and
        FileExistsError if destination exists.
        """
        old_names = _split_path(source)
        new_names = _split_path(destination)
        if not old_names:
            raise ValueError("the root cannot be moved")
        old_parent, node = self._find_entry(old_names, source)
        # Compare lists of names. A text prefix would confuse "/a" with "/ab".
        if len(new_names) > len(old_names) and new_names[: len(old_names)] == old_names:
            raise ValueError("an entry cannot be moved below itself")
        if not new_names:
            raise FileExistsError("the root exists already")
        new_parent = self._find_directory(new_names[:-1], destination)
        if new_names[-1] in new_parent.children:
            raise FileExistsError(f"the destination exists already: {destination!r}")
        # Every check has passed, so the two changes below cannot fail halfway.
        new_parent.children[new_names[-1]] = node
        del old_parent.children[old_names[-1]]

    def _find_entry(
        self, names: list[str], path: str
    ) -> tuple[_Directory, _File | _Directory]:
        """Return an entry below the root together with its parent directory."""
        parent = self._find_directory(names[:-1], path)
        if names[-1] not in parent.children:
            raise FileNotFoundError(f"{names[-1]!r} is missing in {path!r}")
        return parent, parent.children[names[-1]]
