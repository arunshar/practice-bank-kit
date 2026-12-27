"""u044: Build a directory tree and find a file by name."""

from __future__ import annotations

import sys
from typing import Iterable


class _Node:
    """One path component. It knows its own name, its parent and its children."""

    __slots__ = ("name", "parent", "children", "listed")

    def __init__(self, name: str, parent: _Node | None) -> None:
        self.name = name
        self.parent = parent
        self.children: dict[str, _Node] = {}
        self.listed = False  # True when the input named this exact path


def _split(path: str) -> list[str]:
    """Return the components of an absolute path, ignoring empty ones."""
    if not path.startswith("/"):
        raise ValueError(f"path must start with '/': {path!r}")
    return [part for part in path.split("/") if part]


def _check_target(target: str) -> None:
    if not target or "/" in target:
        raise ValueError(f"target must be one non-empty name without '/': {target!r}")


def _insert(root: _Node, path: str) -> list[_Node]:
    """Add a path below root and return the nodes that had to be created."""
    created = []
    node = root
    for part in _split(path):
        child = node.children.get(part)
        if child is None:
            child = _Node(part, node)
            node.children[part] = child
            created.append(child)
        node = child
    node.listed = True
    return created


def _full_path(node: _Node) -> str:
    """Rebuild the absolute path by walking up to the root."""
    parts = []
    while node.parent is not None:
        parts.append(node.name)
        node = node.parent
    return "/" + "/".join(reversed(parts))


class DirectoryTree:
    """A tree of path components that starts with only the root."""

    def __init__(self) -> None:
        self._root = _Node("", None)

    def add_path(self, path: str) -> None:
        """Add an absolute path and any missing directories above it.

        Extra slashes are ignored. Adding a known path changes nothing.
        Raise ValueError when the path does not start with '/'.
        """
        _insert(self._root, path)

    def find(self, target: str) -> list[str]:
        """Return the full path of every node named exactly target, sorted as strings.

        Raise ValueError when target is empty or contains '/'.
        """
        _check_target(target)
        matches = []
        stack = [self._root]
        while stack:
            node = stack.pop()
            if node.name == target:
                matches.append(_full_path(node))
            # A match can still have matching descendants, so always go on.
            stack.extend(node.children.values())
        matches.sort()
        return matches

    def outline(self) -> list[str]:
        """Return one line for each path that was added, parents before children.

        A line is the full path, indented by two spaces for each added path
        above it. Siblings are in order of their names.
        """
        lines = []
        stack = [(self._root, 0)]
        while stack:
            node, level = stack.pop()
            if node.listed:
                lines.append("  " * level + _full_path(node))
                level += 1
            # The last item pushed is visited first, so push in reverse order.
            for name in sorted(node.children, reverse=True):
                stack.append((node.children[name], level))
        return lines


class NameLookup:
    """Accepts paths and name lookups in any order."""

    def __init__(self) -> None:
        self._root = _Node("", None)
        self._by_name: dict[str, list[_Node]] = {}

    def add_path(self, path: str) -> None:
        """Add an absolute path, with the same rules as DirectoryTree.add_path."""
        for node in _insert(self._root, path):
            self._by_name.setdefault(node.name, []).append(node)

    def find(self, target: str) -> list[str]:
        """Return the same answer as DirectoryTree.find for the paths added so far."""
        _check_target(target)
        return sorted(_full_path(node) for node in self._by_name.get(target, ()))


def find_file_paths(paths: Iterable[str], target: str) -> list[str]:
    """Return the sorted full paths of all components of paths named exactly target.

    Raise ValueError for a path without a leading '/', or for a target that is
    empty or contains '/'.
    """
    tree = DirectoryTree()
    for path in paths:
        tree.add_path(path)
    return tree.find(target)


def solve_text(text: str) -> str:
    """Read N, then N paths, then the target, one per line, and return the answer lines.

    The result joins the matching paths with line breaks and is empty when
    nothing matches. Raise ValueError when the text does not fit the format.
    """
    # splitlines() would also cut at unusual characters that a name may contain.
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    if lines[-1] == "":
        lines.pop()
    if not lines or not lines[0] or any(ch not in "0123456789" for ch in lines[0]):
        raise ValueError("the first line must be a count")
    count = int(lines[0])
    if count < 1:
        raise ValueError("the count must be at least 1")
    if len(lines) != count + 2:
        raise ValueError(f"expected {count} paths and one target")
    return "\n".join(find_file_paths(lines[1:-1], lines[-1]))


if __name__ == "__main__":
    answer = solve_text(sys.stdin.read())
    if answer:
        print(answer)
