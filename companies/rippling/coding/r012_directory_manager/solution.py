"""r012: File system directory manager."""

from bisect import bisect_left, insort
from typing import Dict, Iterator, List, Optional, Set


class DirectoryNotEmptyError(OSError):
    """The directory still has entries, and a recursive delete was not asked for."""


class _Entry:
    """A file or a directory. children is None for a file."""

    __slots__ = ("name", "parent", "children")

    def __init__(
        self, name: str, parent: Optional["_Entry"], is_directory: bool
    ) -> None:
        self.name = name
        # The root is its own parent, so ".." at the root needs no special case.
        self.parent: "_Entry" = self if parent is None else parent
        self.children: Optional[Dict[str, "_Entry"]] = {} if is_directory else None


def _check_name(name: str) -> None:
    """Raise ValueError unless name can be the name of one entry."""
    if not isinstance(name, str) or name in ("", ".", "..") or "/" in name:
        raise ValueError(f"not a valid name: {name!r}")


def _check_prefix(prefix: str) -> None:
    """Raise ValueError unless a name could start with prefix."""
    if not isinstance(prefix, str) or "/" in prefix:
        raise ValueError(f"not a valid prefix: {prefix!r}")


def _path_of(entry: _Entry) -> str:
    """Climb to the root and join the names on the way."""
    names = []
    while entry.parent is not entry:
        names.append(entry.name)
        entry = entry.parent
    return "/" + "/".join(reversed(names))


def _descendants(top: _Entry) -> Iterator[_Entry]:
    """Yield every entry below top. The explicit stack has no depth limit."""
    stack = [top]
    while stack:
        children = stack.pop().children
        if children:
            yield from children.values()
            stack.extend(children.values())


class DirectoryManager:
    """A tree of files and directories together with a current directory.

    A new object holds only the root "/", which is the current directory. A
    call that raises an error changes nothing.
    """

    def __init__(self) -> None:
        self._root = _Entry("", None, True)
        self._current = self._root

    def create_file(self, name: str) -> None:
        """Add an empty file to the current directory.

        Raise ValueError for a bad name and FileExistsError if it is taken.
        """
        self._create(name, is_directory=False)

    def create_directory(self, name: str) -> None:
        """Add an empty directory to the current directory.

        Raise ValueError for a bad name and FileExistsError if it is taken.
        """
        self._create(name, is_directory=True)

    def delete(self, name: str, recursive: bool = False) -> None:
        """Remove one entry of the current directory, with everything inside it.

        Raise ValueError for a bad name, FileNotFoundError if there is no such
        entry, and DirectoryNotEmptyError for a directory that has entries
        when recursive is false.
        """
        _check_name(name)
        entry = self._current.children.get(name)
        if entry is None:
            raise FileNotFoundError(name)
        if entry.children and not recursive:
            raise DirectoryNotEmptyError(name)
        del self._current.children[name]
        self._on_delete(entry)

    def list_contents(self) -> List[str]:
        """Return the names in the current directory, sorted by name.

        A directory name gets a "/" at the end, which does not affect the order.
        """
        children = self._current.children
        # Sort the bare names first: "a!" < "a/", although "a" < "a!".
        return [
            name if children[name].children is None else name + "/"
            for name in sorted(children)
        ]

    def change_directory(self, path: str) -> None:
        """Move to the directory that an absolute or relative path names.

        Raise ValueError for an empty path or one that is not a string,
        FileNotFoundError if a name is missing, and NotADirectoryError if the
        path reaches a file.
        """
        if not isinstance(path, str) or path == "":
            raise ValueError(f"not a valid path: {path!r}")
        entry = self._root if path.startswith("/") else self._current
        for part in path.split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                entry = entry.parent
                continue
            if part not in entry.children:
                raise FileNotFoundError(f"{part!r} is missing in {path!r}")
            entry = entry.children[part]
            if entry.children is None:
                raise NotADirectoryError(f"{part!r} is a file in {path!r}")
        self._current = entry  # Only a path that worked moves us.

    def working_directory(self) -> str:
        """Return the absolute path of the current directory."""
        return _path_of(self._current)

    def find(self, name: str) -> List[str]:
        """Return the sorted absolute paths of all entries called name.

        Only entries below the current directory count, at any depth. Raise
        ValueError for a bad name.
        """
        _check_name(name)
        return sorted(
            _path_of(entry)
            for entry in _descendants(self._current)
            if entry.name == name
        )

    def find_prefix(self, prefix: str) -> List[str]:
        """Return the sorted absolute paths of all entries whose name starts so.

        Only entries below the current directory count, at any depth. The
        empty prefix fits every entry. Raise ValueError for a prefix that is
        not a string or contains "/".
        """
        _check_prefix(prefix)
        return sorted(
            _path_of(entry)
            for entry in _descendants(self._current)
            if entry.name.startswith(prefix)
        )

    def _create(self, name: str, is_directory: bool) -> None:
        _check_name(name)
        if name in self._current.children:
            raise FileExistsError(name)
        entry = _Entry(name, self._current, is_directory)
        self._current.children[name] = entry
        self._on_create(entry)

    # A subclass can keep extra data in step with the tree through these two.

    def _on_create(self, entry: _Entry) -> None:
        """Called after entry was added to the tree."""

    def _on_delete(self, entry: _Entry) -> None:
        """Called after entry, with everything below it, was cut off."""


class FastSearchDirectoryManager(DirectoryManager):
    """A DirectoryManager with the same answers, for trees searched very often."""

    def __init__(self) -> None:
        super().__init__()
        # Invariant: _by_name maps each name in the tree to the nonempty set of
        # entries that have it, and _sorted_names holds its keys in order.
        self._by_name: Dict[str, Set[_Entry]] = {}
        self._sorted_names: List[str] = []

    def find(self, name: str) -> List[str]:
        """Return what DirectoryManager.find returns."""
        _check_name(name)
        return self._paths_below_current([name])

    def find_prefix(self, prefix: str) -> List[str]:
        """Return what DirectoryManager.find_prefix returns."""
        _check_prefix(prefix)
        # In sorted order, all names with one prefix stand next to each other.
        start = end = bisect_left(self._sorted_names, prefix)
        while end < len(self._sorted_names) and self._sorted_names[end].startswith(
            prefix
        ):
            end += 1
        return self._paths_below_current(self._sorted_names[start:end])

    def _paths_below_current(self, names: List[str]) -> List[str]:
        return sorted(
            _path_of(entry)
            for name in names
            for entry in self._by_name.get(name, ())
            if self._is_below_current(entry)
        )

    def _is_below_current(self, entry: _Entry) -> bool:
        if self._current is self._root:
            return True  # The root itself is never in the index.
        while entry.parent is not entry:
            entry = entry.parent
            if entry is self._current:
                return True
        return False

    def _on_create(self, entry: _Entry) -> None:
        if entry.name not in self._by_name:
            self._by_name[entry.name] = set()
            insort(self._sorted_names, entry.name)
        self._by_name[entry.name].add(entry)

    def _on_delete(self, entry: _Entry) -> None:
        self._forget(entry)
        for descendant in _descendants(entry):
            self._forget(descendant)
        if len(self._by_name) < len(self._sorted_names):
            # One pass removes all the names that are gone.
            self._sorted_names = [
                name for name in self._sorted_names if name in self._by_name
            ]

    def _forget(self, entry: _Entry) -> None:
        same_name = self._by_name[entry.name]
        same_name.remove(entry)
        if not same_name:
            del self._by_name[entry.name]
