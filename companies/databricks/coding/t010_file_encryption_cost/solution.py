"""Count the files in a directory tree, then encrypt the unencrypted ones at the lowest cost.

Every function is iterative, so a very deep tree does not hit Python's recursion limit.
"""
from __future__ import annotations

import math
from typing import Iterable, Union


class FileNode:
    """A file. is_encrypted says whether it is already encrypted."""

    def __init__(self, is_encrypted: bool):
        self.is_encrypted = is_encrypted


class DirectoryNode:
    """A directory. children mixes DirectoryNode and FileNode objects."""

    def __init__(self, children: list):
        self.children = children


Node = Union[FileNode, DirectoryNode]


# --------------------------------------------------------------------------- shared helpers

def _flatten(root: Node) -> tuple[list[Node], list[int]]:
    """List every node before its descendants, left to right, with the index of its parent.

    A parent has a smaller index than its children, so a reversed loop over the list
    sees every child before its parent. The root has parent -1.
    """
    nodes: list[Node] = []
    parents: list[int] = []
    seen: set[int] = set()
    stack: list[tuple[Node, int]] = [(root, -1)]
    while stack:
        node, parent = stack.pop()
        if not isinstance(node, (FileNode, DirectoryNode)):
            raise TypeError(f"expected a FileNode or a DirectoryNode, got {type(node).__name__}")
        if id(node) in seen:  # a cycle or a shared node would make the counts meaningless
            raise ValueError("a node appears more than once, so the input is not a tree")
        seen.add(id(node))
        index = len(nodes)
        nodes.append(node)
        parents.append(parent)
        if isinstance(node, DirectoryNode):
            for child in reversed(node.children):
                stack.append((child, index))
    return nodes, parents


def _check_costs(t_req: float, t_file: float) -> None:
    for name, value in (("t_req", t_req), ("t_file", t_file)):
        if not 0 <= value < math.inf:  # this is also False for NaN
            raise ValueError(f"{name} must be a finite number that is at least 0")


def _solve(root: Node, t_req: float, t_file: float) -> tuple[float, list[Node]]:
    """Run the tree DP once, then read the chosen calls from the top down."""
    _check_costs(t_req, t_file)
    nodes, parents = _flatten(root)
    size = len(nodes)
    total = [0] * size         # files in the subtree, encrypted or not
    unencrypted = [0] * size   # unencrypted files in the subtree
    best = [0] * size          # cheapest cost of the subtree; holds the child sum until i is visited
    call_here = [False] * size

    for i in range(size - 1, -1, -1):  # children come before their parent
        node = nodes[i]
        if isinstance(node, FileNode):
            total[i] = 1
            if not node.is_encrypted:
                unencrypted[i] = 1
                best[i] = t_req + t_file
                call_here[i] = True
        elif unencrypted[i] > 0:       # a fully encrypted directory keeps cost 0
            whole = t_req + total[i] * t_file
            if whole <= best[i]:       # a tie goes to the single directory call
                best[i] = whole
                call_here[i] = True
        parent = parents[i]
        if parent >= 0:
            total[parent] += total[i]
            unencrypted[parent] += unencrypted[i]
            best[parent] += best[i]

    # A node is covered when a directory call was already made above it.
    plan: list[Node] = []
    covered = [False] * size
    for i in range(size):
        parent = parents[i]
        covered[i] = parent >= 0 and (covered[parent] or call_here[parent])
        if call_here[i] and not covered[i]:
            plan.append(nodes[i])
    return best[0], plan


# --------------------------------------------------------------------------- base problem

def count_files(root: Node) -> tuple[int, int]:
    """Part 1: Return (encrypted_count, unencrypted_count) over every file at or below root."""
    encrypted = unencrypted = 0
    for node in _flatten(root)[0]:
        if isinstance(node, FileNode):
            if node.is_encrypted:
                encrypted += 1
            else:
                unencrypted += 1
    return encrypted, unencrypted


def min_encryption_time(root: Node, t_req: float, t_file: float) -> float:
    """Part 2: Return the smallest total that encrypts every unencrypted file at or below root."""
    return _solve(root, t_req, t_file)[0]


# --------------------------------------------------------------------------- variants

def min_encryption_plan(root: Node, t_req: float, t_file: float) -> tuple[float, list[Node]]:
    """Variant 1: Return (smallest total, the nodes to call, left to right)."""
    return _solve(root, t_req, t_file)


def _split_path(path: str) -> list[str]:
    """Split "/a/b" into ["a", "b"] and reject every malformed path."""
    if not path.startswith("/"):
        raise ValueError(f"path must start with '/': {path!r}")
    parts = path[1:].split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"path has an empty, '.' or '..' part: {path!r}")
    return parts


def _tree_from_paths(files: Iterable[tuple[str, bool]]) -> DirectoryNode:
    """Build the directory tree below "/" that a list of file paths implies."""
    root = DirectoryNode([])
    # The key is (id of the parent directory, child name), so each lookup hashes one name
    # and not a whole path prefix. The tree keeps every node alive, so ids stay unique.
    entries: dict[tuple[int, str], Node] = {}
    for path, is_encrypted in files:
        parts = _split_path(path)
        directory = root
        for name in parts[:-1]:
            key = (id(directory), name)
            child = entries.get(key)
            if child is None:
                child = DirectoryNode([])
                entries[key] = child
                directory.children.append(child)
            elif isinstance(child, FileNode):
                raise ValueError(f"a file is also used as a directory in {path!r}")
            directory = child
        key = (id(directory), parts[-1])
        if key in entries:
            raise ValueError(f"path is repeated or is also a directory: {path!r}")
        leaf = FileNode(is_encrypted)
        entries[key] = leaf
        directory.children.append(leaf)
    return root


def count_encrypted_in_directory(files: Iterable[tuple[str, bool]], directory: str) -> int:
    """Variant 2: Return how many encrypted files lie below directory, at any depth."""
    if directory != "/":
        trimmed = directory[:-1] if directory.endswith("/") else directory
        directory = "/" + "/".join(_split_path(trimmed)) + "/"
    # The prefix ends with "/", so "/ab/x" does not count as a file of "/a".
    count = 0
    for path, is_encrypted in files:
        _split_path(path)
        if is_encrypted and path.startswith(directory):
            count += 1
    return count


def min_encryption_time_from_paths(
    files: Iterable[tuple[str, bool]], t_req: float, t_file: float
) -> float:
    """Variant 2: Return the smallest total that encrypts every listed file."""
    return _solve(_tree_from_paths(files), t_req, t_file)[0]


def min_encryption_time_skipping_encrypted(root: Node, t_req: float, t_file: float) -> float:
    """Variant 3: Return the smallest total when a directory call charges only for unencrypted files."""
    _check_costs(t_req, t_file)
    unencrypted = count_files(root)[1]
    return t_req + unencrypted * t_file if unencrypted else 0


if __name__ == "__main__":
    busy = DirectoryNode([FileNode(False) for _ in range(5)])
    clean = DirectoryNode([FileNode(True) for _ in range(10)] + [FileNode(False)])
    print(min_encryption_time(DirectoryNode([busy, clean]), 5, 1))  # 16
