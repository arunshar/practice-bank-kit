"""An in-memory file system with Unix-style operations, and a small command runner."""

from __future__ import annotations

import shlex
from collections.abc import Callable, Iterable


class _Directory:
    """A directory node. The root is its own parent, so ".." at the root stays there."""

    __slots__ = ("name", "parent", "children")

    def __init__(self, name: str, parent: _Directory | None) -> None:
        self.name = name
        self.parent: _Directory = self if parent is None else parent
        self.children: dict[str, _Node] = {}


class _File:
    """A file node with its text."""

    __slots__ = ("name", "parent", "content")

    def __init__(self, name: str, parent: _Directory) -> None:
        self.name = name
        self.parent = parent
        self.content = ""


_Node = _Directory | _File


class InMemoryUnixFileSystem:
    """A file system that starts with an empty root "/", which is also the current directory.

    A path that starts with "/" begins at the root. Any other path begins at the
    current directory. Repeated and trailing slashes do not matter. "." is the
    same directory and ".." is the directory above, and the root is above itself.

    If mkdir_parents is true, mkdir also makes the missing directories on the way.
    If it is false, mkdir makes only the last one.

    Every method raises ValueError for a path that is empty or not a string.
    A call that raises an error or returns False changes nothing.
    """

    def __init__(self, mkdir_parents: bool = True) -> None:
        self._mkdir_parents = mkdir_parents
        self._root = _Directory("", None)
        self._cwd = self._root

    # Part 1: create and list.

    def touch(self, path: str) -> None:
        """Make an empty file, or do nothing if the file exists.

        Raise FileNotFoundError if the directory above is missing,
        NotADirectoryError if the path goes through a file, and
        IsADirectoryError if the path is a directory.
        """
        self._open_for_write(path)

    def mkdir(self, path: str) -> None:
        """Make a directory.

        With mkdir_parents, make missing directories on the way too, and do
        nothing if the directory exists. Without it, raise FileNotFoundError if
        a directory on the way is missing, and FileExistsError if the directory
        exists. In both modes, raise FileExistsError if the path is a file and
        NotADirectoryError if the path goes through a file. In both modes, raise
        FileNotFoundError if ".." comes after a missing directory.
        """
        if self._mkdir_parents:
            self._make_all(path)
            return
        parent, name, node = self._locate(path)
        if node is not None:
            raise FileExistsError(f"already exists: {path!r}")
        parent.children[name] = _Directory(name, parent)

    def ls(self, path: str = ".") -> list[str]:
        """Return the sorted names in a directory, or [name] for a file.

        Raise FileNotFoundError if the path is missing, and NotADirectoryError
        if it goes through a file.
        """
        node = self._find(path)
        if isinstance(node, _File):
            return [node.name]
        return sorted(node.children)

    # Part 2: remove.

    def rm(self, path: str) -> bool:
        """Remove a file. Return True if a file was removed, and False otherwise."""
        node = self._find_or_none(path)
        if not isinstance(node, _File):
            return False
        del node.parent.children[node.name]
        return True

    def rmdir(self, path: str) -> bool:
        """Remove an empty directory. Return True if one was removed.

        Return False for a missing path, a file, a directory with entries, the
        root and the current directory.
        """
        node = self._find_or_none(path)
        if not isinstance(node, _Directory) or node.children:
            return False
        # An empty root is also the current directory, but the rule is clearer when stated.
        if node is self._root or node is self._cwd:
            return False
        del node.parent.children[node.name]
        return True

    # Part 3: the current directory.

    def cd(self, path: str) -> None:
        """Change the current directory.

        Raise FileNotFoundError if the path is missing, and NotADirectoryError
        if the path is a file or goes through one.
        """
        node = self._find(path)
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

    # Extension: file text.

    def write_file(self, path: str, content: str) -> None:
        """Replace the text of a file, and make the file first if it is missing.

        Raise TypeError if content is not a string. The path errors are the
        same as for touch.
        """
        if not isinstance(content, str):
            raise TypeError("content must be a string")
        self._open_for_write(path).content = content

    def read_file(self, path: str) -> str:
        """Return the text of a file.

        Raise FileNotFoundError if the path is missing, NotADirectoryError if it
        goes through a file, and IsADirectoryError if it is a directory.
        """
        node = self._find(path)
        if isinstance(node, _Directory):
            raise IsADirectoryError(f"is a directory: {path!r}")
        return node.content

    # Path helpers. Every public method reaches the tree through these.

    def _parse(self, path: str) -> tuple[_Directory, list[str]]:
        """Return the start node and the components. This is the only use of the cwd in lookup."""
        if not isinstance(path, str) or not path:
            raise ValueError(f"a path must be a nonempty string: {path!r}")
        start = self._root if path.startswith("/") else self._cwd
        # Dropping empty pieces normalizes repeated and trailing slashes.
        return start, [name for name in path.split("/") if name]

    @staticmethod
    def _step(node: _Node, name: str, path: str) -> _Node | None:
        """Take one step from a node. Return None if the name is missing."""
        if isinstance(node, _File):
            raise NotADirectoryError(f"the path goes through a file: {path!r}")
        if name == ".":
            return node
        if name == "..":
            return node.parent
        return node.children.get(name)

    def _locate(self, path: str) -> tuple[_Directory, str, _Node | None]:
        """Return the directory above, the last component, and the target or None."""
        start, names = self._parse(path)
        if not names:  # The path holds only slashes.
            return self._root, ".", self._root
        node: _Node = start
        for name in names[:-1]:
            child = self._step(node, name, path)
            if child is None:
                raise FileNotFoundError(f"{name!r} is missing in {path!r}")
            node = child
        target = self._step(node, names[-1], path)
        # _step raised already if node were a file.
        assert isinstance(node, _Directory)
        return node, names[-1], target

    def _find(self, path: str) -> _Node:
        node = self._locate(path)[2]
        if node is None:
            raise FileNotFoundError(f"no such file or directory: {path!r}")
        return node

    def _find_or_none(self, path: str) -> _Node | None:
        try:
            return self._locate(path)[2]
        except (FileNotFoundError, NotADirectoryError):
            return None

    def _open_for_write(self, path: str) -> _File:
        """Return the file at the path, and make it if only the last name is missing."""
        parent, name, node = self._locate(path)
        if isinstance(node, _Directory):
            raise IsADirectoryError(f"is a directory: {path!r}")
        if node is None:
            node = parent.children[name] = _File(name, parent)
        return node

    def _make_all(self, path: str) -> None:
        """Walk the part that exists, check the rest, and only then change the tree."""
        start, names = self._parse(path)
        node: _Node = start
        missing: list[str] = []
        for index, name in enumerate(names):
            child = self._step(node, name, path)
            if child is None:
                missing = names[index:]
                break
            node = child
        if isinstance(node, _File):  # Only the last name can lead to a file here.
            raise FileExistsError(f"a file has this path: {path!r}")
        if ".." in missing:
            raise FileNotFoundError(f"'..' follows a missing directory: {path!r}")
        for name in missing:
            if name != ".":
                child_directory = _Directory(name, node)
                node.children[name] = child_directory
                node = child_directory


class CommandShell:
    """Runs text commands on one file system, which is new unless one is given."""

    def __init__(self, file_system: InMemoryUnixFileSystem | None = None) -> None:
        self.file_system = InMemoryUnixFileSystem() if file_system is None else file_system
        fs = self.file_system
        # Command name -> fewest arguments, most arguments, action.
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
        """Run one command line and return the text it prints.

        A command with nothing to print returns "". A failure returns one line
        that starts with the command name, and it never raises for a bad command.
        """
        try:
            tokens = shlex.split(line)
        except ValueError:
            return "syntax error"
        if not tokens:
            return ""
        name, *arguments = tokens
        if name not in self._commands:
            return f"{name}: command not found"
        fewest, most, action = self._commands[name]
        if not fewest <= len(arguments) <= most:
            return f"{name}: wrong number of arguments"
        try:
            result = action(*arguments)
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
