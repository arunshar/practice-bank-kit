"""In-memory Unix-style file system with a small command shell on top.

The tree is made of directory nodes, which map names to children, and file nodes,
which hold text. All path handling goes through a few private helpers, so absolute
and relative paths behave the same way in every public method.
"""

from __future__ import annotations

import shlex
from collections.abc import Callable, Iterable


class _Directory:
    """A directory. The root directory is its own parent."""

    __slots__ = ("name", "parent", "children")

    def __init__(self, name: str, parent: _Directory | None = None) -> None:
        self.name = name
        self.parent: _Directory = parent if parent is not None else self
        self.children: dict[str, _Node] = {}


class _File:
    """A text file."""

    __slots__ = ("name", "parent", "content")

    def __init__(self, name: str, parent: _Directory, content: str = "") -> None:
        self.name = name
        self.parent = parent
        self.content = content


_Node = _Directory | _File


class InMemoryUnixFileSystem:
    """A file system that keeps directories and files in memory.

    Paths may be absolute or relative to the current directory. "." and ".." are
    supported, and repeated or trailing slashes are ignored. With mkdir_parents
    set, mkdir behaves like "mkdir -p".
    """

    def __init__(self, mkdir_parents: bool = True) -> None:
        self._mkdir_parents = mkdir_parents
        self._root = _Directory("")
        self._cwd = self._root

    # Creating and listing

    def touch(self, path: str) -> None:
        """Create an empty file if it does not exist yet."""
        self._put_file(path)

    def mkdir(self, path: str) -> None:
        """Create a directory, including missing parents if mkdir_parents is set."""
        if self._mkdir_parents:
            self._make_directories(path)
            return
        parent, name, existing = self._resolve(path)
        if existing is not None:
            raise FileExistsError(f"already exists: {path!r}")
        parent.children[name] = _Directory(name, parent)

    def ls(self, path: str = ".") -> list[str]:
        """Return the sorted names in a directory, or the file's own name."""
        node = self._get(path)
        if isinstance(node, _File):
            return [node.name]
        return sorted(node.children)

    # Removing

    def rm(self, path: str) -> bool:
        """Remove a file. Return whether a file was removed."""
        node = self._get_or_none(path)
        if not isinstance(node, _File):
            return False
        del node.parent.children[node.name]
        return True

    def rmdir(self, path: str) -> bool:
        """Remove an empty directory. Return whether a directory was removed."""
        node = self._get_or_none(path)
        if not isinstance(node, _Directory) or node.children:
            return False
        if node is self._root or path == self.pwd():
            return False
        del node.parent.children[node.name]
        return True

    # Current directory

    def cd(self, path: str) -> None:
        """Change the current directory."""
        node = self._get(path)
        if isinstance(node, _File):
            raise NotADirectoryError(f"not a directory: {path!r}")
        self._cwd = node

    def pwd(self) -> str:
        """Return the absolute path of the current directory."""
        names: list[str] = []
        node = self._cwd
        while node is not self._root:
            names.append(node.name)
            node = node.parent
        return "/" + "/".join(reversed(names))

    # File text

    def write_file(self, path: str, content: str) -> None:
        """Replace the text of a file, creating the file if needed."""
        if not isinstance(content, str):
            raise TypeError("content must be a string")
        self._put_file(path, content)

    def read_file(self, path: str) -> str:
        """Return the text of a file."""
        node = self._get(path)
        if isinstance(node, _Directory):
            raise IsADirectoryError(f"is a directory: {path!r}")
        return node.content

    # Helpers

    def _split(self, path: str) -> tuple[_Directory, list[str]]:
        """Return the directory where the path starts and its components."""
        if not isinstance(path, str) or not path:
            raise ValueError(f"path must be a non-empty string: {path!r}")
        start = self._root if path.startswith("/") else self._cwd
        return start, [part for part in path.split("/") if part]

    @staticmethod
    def _child(node: _Node, name: str, path: str) -> _Node | None:
        """Follow one path component from a node."""
        if isinstance(node, _File):
            raise NotADirectoryError(f"not a directory: {node.name!r} in {path!r}")
        if name == ".":
            return node
        if name == "..":
            return node.parent
        return node.children.get(name)

    def _resolve(self, path: str) -> tuple[_Directory, str, _Node | None]:
        """Return the containing directory, the last component and its node, if any."""
        node, parts = self._split(path)
        if not parts:
            return self._root, ".", self._root
        for part in parts[:-1]:
            child = self._child(node, part, path)
            if child is None:
                raise FileNotFoundError(f"no such directory: {part!r} in {path!r}")
            node = child
        return node, parts[-1], self._child(node, parts[-1], path)

    def _get(self, path: str) -> _Node:
        """Return the node at the path, which must exist."""
        node = self._resolve(path)[2]
        if node is None:
            raise FileNotFoundError(f"no such file or directory: {path!r}")
        return node

    def _get_or_none(self, path: str) -> _Node | None:
        """Return the node at the path, or None if the path leads nowhere."""
        try:
            return self._get(path)
        except (FileNotFoundError, NotADirectoryError):
            return None

    def _put_file(self, path: str, content: str | None = None) -> None:
        """Create the file if needed, and set its text if content is given."""
        parent, name, node = self._resolve(path)
        if isinstance(node, _Directory):
            raise IsADirectoryError(f"is a directory: {path!r}")
        if node is None:
            node = _File(name, parent)
            parent.children[name] = node
        if content:
            node.content = content

    def _make_directories(self, path: str) -> None:
        """Walk the path from its start and create each missing directory."""
        node, parts = self._split(path)
        for part in parts:
            child = self._child(node, part, path)
            if child is None:
                child = _Directory(part, node)
                node.children[part] = child
            node = child
        if isinstance(node, _File):
            raise FileExistsError(f"a file already exists: {path!r}")


class CommandShell:
    """Parses text commands and runs them on a file system."""

    def __init__(self, file_system: InMemoryUnixFileSystem | None = None) -> None:
        self.file_system = file_system if file_system is not None else InMemoryUnixFileSystem()
        fs = self.file_system
        # Each command maps to its minimum and maximum argument count and its handler.
        self._commands: dict[str, tuple[int, int, Callable[..., object]]] = {
            "touch": (1, 1, fs.touch),
            "mkdir": (1, 1, fs.mkdir),
            "ls": (0, 1, fs.ls),
            "rm": (1, 1, fs.rm),
            "rmdir": (1, 1, fs.rmdir),
            "cd": (0, 1, lambda path="/": fs.cd(path)),
            "pwd": (0, 0, fs.pwd),
            "cat": (1, 1, fs.read_file),
            "write": (2, 2, fs.write_file),
        }

    def execute(self, line: str) -> str:
        """Run one command line and return its output or its error text."""
        try:
            tokens = shlex.split(line)
        except ValueError:
            return "syntax error"
        if not tokens:
            return ""
        name, *args = tokens
        if name not in self._commands:
            return f"{name}: command not found"
        minimum, maximum, handler = self._commands[name]
        if not minimum <= len(args) <= maximum:
            return f"{name}: wrong number of arguments"
        try:
            result = handler(*args)
        except FileNotFoundError:
            return f"{name}: no such file or directory"
        except NotADirectoryError:
            return f"{name}: not a directory"
        except IsADirectoryError:
            return f"{name}: is a directory"
        except FileExistsError:
            return f"{name}: already exists"
        except ValueError:
            return f"{name}: invalid path"
        if result is False:
            return f"{name}: cannot remove"
        if isinstance(result, list):
            return "\n".join(result)
        return result if isinstance(result, str) else ""

    def run(self, lines: Iterable[str]) -> list[str]:
        """Run the lines in order and return one output per line."""
        return [self.execute(line) for line in lines]
