"""u042: In-memory file system with wildcard cd."""

from typing import Dict, List, Optional, Set, Tuple


class FileSystemError(Exception):
    """Base class of every error that FileSystem reports."""


class InvalidPathError(FileSystemError, ValueError):
    """The text is not a valid directory name or path."""


class DirectoryExistsError(FileSystemError):
    """The current directory already has a child with this name."""


class DirectoryNotFoundError(FileSystemError):
    """No directory fits the path."""


class AmbiguousPathError(FileSystemError):
    """More than one directory fits the path."""


class _Directory:
    """One directory. The parent of the root is the root itself."""

    __slots__ = ("name", "parent", "children")

    def __init__(self, name: str, parent: Optional["_Directory"]) -> None:
        self.name = name
        self.parent: "_Directory" = self if parent is None else parent
        self.children: Dict[str, "_Directory"] = {}


def _parse(path: str) -> Tuple[bool, List[str]]:
    """Split path into (is_absolute, components). Text only, no tree access."""
    if not isinstance(path, str) or path == "":
        raise InvalidPathError(f"not a path: {path!r}")
    components = []
    for component in path.split("/"):
        if component == "" or component == ".":
            continue  # Repeated slashes and "." do not move us.
        if "*" in component and component != "*":
            raise InvalidPathError(f"'*' must be a whole component: {path!r}")
        components.append(component)
    return path.startswith("/"), components


def _names(directory: _Directory) -> Tuple[str, ...]:
    """Names from the root down to directory. The root gives ()."""
    names = []
    while directory.parent is not directory:
        names.append(directory.name)
        directory = directory.parent
    return tuple(reversed(names))


def _comes_before(left: _Directory, right: _Directory) -> bool:
    """Order by depth, then name by name from the root."""
    # Climb together until the two branches join. The last pair of names seen is
    # the pair closest to the root, so it decides. The shallower directory gets
    # to the root first and waits there with the name "", which is smaller than
    # any real name, so fewer levels win.
    left_name = right_name = ""
    while left is not right:
        left_name, right_name = left.name, right.name
        left, right = left.parent, right.parent
    return left_name < right_name


class FileSystem:
    """A tree of directories together with a current directory.

    star_min_levels is the smallest number of levels that "*" may stand for,
    0 or 1. on_many says what cd does when several directories fit: "error"
    raises AmbiguousPathError, and "first" moves to the match with the fewest
    levels, then the smallest names from the root. Raise ValueError for any
    other setting.
    """

    def __init__(self, star_min_levels: int = 1, on_many: str = "error") -> None:
        if type(star_min_levels) is not int or star_min_levels not in (0, 1):
            raise ValueError("star_min_levels must be 0 or 1")
        if on_many not in ("error", "first"):
            raise ValueError('on_many must be "error" or "first"')
        self._star_min_levels = star_min_levels
        self._on_many = on_many
        self._root = _Directory("", None)
        self._current = self._root

    def mkdir(self, name: str) -> None:
        """Create a directory called name inside the current directory.

        Raise InvalidPathError for a bad name and DirectoryExistsError if the
        name is taken.
        """
        if not isinstance(name, str) or name in ("", ".", ".."):
            raise InvalidPathError(f"not a directory name: {name!r}")
        if "/" in name or "*" in name:
            raise InvalidPathError(f"a name may not contain '/' or '*': {name!r}")
        if name in self._current.children:
            raise DirectoryExistsError(name)
        self._current.children[name] = _Directory(name, self._current)

    def pwd(self) -> str:
        """Return the absolute path of the current directory."""
        return "/" + "/".join(_names(self._current))

    def cd(self, path: str) -> None:
        """Move to the directory that path refers to.

        Raise InvalidPathError for bad text, DirectoryNotFoundError if nothing
        fits, and AmbiguousPathError if several directories fit and the
        setting is "error". The current directory changes only on success.
        """
        found = self._resolve(path)
        if not found:
            raise DirectoryNotFoundError(path)
        if len(found) > 1 and self._on_many == "error":
            raise AmbiguousPathError(f"{len(found)} directories fit {path!r}")
        candidates = iter(found)
        best = next(candidates)
        for directory in candidates:
            if _comes_before(directory, best):
                best = directory
        self._current = best  # The only line that moves us.

    def matches(self, path: str) -> List[str]:
        """Return the absolute path of every directory that fits path.

        Order them by number of levels, then name by name from the root.
        Raise InvalidPathError for bad text. Do not move.
        """
        all_names = [_names(directory) for directory in self._resolve(path)]
        all_names.sort(key=lambda names: (len(names), names))
        return ["/" + "/".join(names) for names in all_names]

    def _resolve(self, path: str) -> Set[_Directory]:
        """Return every directory that fits path, each one once."""
        is_absolute, components = _parse(path)
        candidates = {self._root if is_absolute else self._current}
        for component in components:
            if component == "..":
                candidates = {directory.parent for directory in candidates}
            elif component == "*":
                candidates = self._expand_star(candidates)
            else:
                candidates = {
                    directory.children[component]
                    for directory in candidates
                    if component in directory.children
                }
            if not candidates:
                break  # Nothing can match any more.
        return candidates

    def _expand_star(self, starts: Set[_Directory]) -> Set[_Directory]:
        """Return all directories that "*" can reach from any of starts."""
        reached: Set[_Directory] = set()
        stack = list(starts)
        expanded = set(starts)  # Each directory is expanded at most once.
        while stack:
            for child in stack.pop().children.values():
                # A start below another start is reached but not expanded again.
                reached.add(child)
                if child not in expanded:
                    expanded.add(child)
                    stack.append(child)
        if self._star_min_levels == 0:
            reached |= starts
        return reached
