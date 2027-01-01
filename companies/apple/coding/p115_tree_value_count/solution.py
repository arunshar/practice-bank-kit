"""p115: count the tree nodes that hold a value, also faster and with writers."""

from __future__ import annotations

import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from typing import Iterable, Iterator, Optional, Sequence


class TreeNode:
    """One node of a binary tree. A missing child is None."""

    def __init__(
        self,
        val: int,
        left: Optional["TreeNode"] = None,
        right: Optional["TreeNode"] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


Change = tuple[str, int]  # (path from the root in "L" and "R", new value)


def count_value(root: Optional[TreeNode], x: int) -> int:
    """Return the number of nodes whose value equals x."""
    total = 0
    stack = [] if root is None else [root]
    while stack:
        node = stack.pop()
        if node.val == x:
            total += 1
        if node.left is not None:
            stack.append(node.left)
        if node.right is not None:
            stack.append(node.right)
    return total


def count_value_parallel(root: Optional[TreeNode], x: int, workers: int = 4) -> int:
    """Return the same count, and let several workers share the work.

    Raise ValueError when workers is not an integer of at least 1.
    """
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError(f"workers must be an integer of at least 1, got {workers!r}")
    total = 0
    level = [] if root is None else [root]
    # Peel off whole levels here until there are enough separate subtrees.
    # More subtrees than workers evens out subtrees of different sizes.
    while level and len(level) < 4 * workers:
        total += sum(node.val == x for node in level)
        level = [child for node in level for child in (node.left, node.right)
                 if child is not None]
    if level:
        # No task waits for another task, so the pool cannot block itself.
        with ThreadPoolExecutor(max_workers=workers) as pool:
            total += sum(pool.map(count_value, level, [x] * len(level)))
    return total


def count_value_constant_memory(root: Optional[TreeNode], x: int) -> int:
    """Return the same count with a constant amount of extra memory.

    The links of the tree change during the call and are restored at the end,
    so no other thread may use the tree at the same time.
    """
    total = 0
    node = root
    while node is not None:
        if node.left is None:
            total += node.val == x
            node = node.right
            continue
        # The last node of the left subtree has a free right link. It serves
        # as the way back to this node.
        last = node.left
        while last.right is not None and last.right is not node:
            last = last.right
        if last.right is None:
            last.right = node
            node = node.left
        else:
            last.right = None
            total += node.val == x
            node = node.right
    return total


def flatten_values(root: Optional[TreeNode]) -> list[int]:
    """Return the values of all nodes as one flat list, in any order."""
    values: list[int] = []
    stack = [] if root is None else [root]
    while stack:
        node = stack.pop()
        values.append(node.val)
        if node.right is not None:
            stack.append(node.right)
        if node.left is not None:
            stack.append(node.left)
    return values


def count_in_values(values: Sequence[int], x: int) -> int:
    """Return how often x occurs in the flat list."""
    return values.count(x)


class ValueIndex:
    """Answer many counts for one tree, and follow single changes to it."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        self._counts = Counter(flatten_values(root))

    def count(self, x: int) -> int:
        """Return the number of nodes whose value equals x."""
        return self._counts[x]

    def added(self, val: int) -> None:
        """Record that the tree gained one node with this value."""
        self._counts[val] += 1

    def removed(self, val: int) -> None:
        """Record that the tree lost one node with this value.

        Raise ValueError when the tree holds no such node.
        """
        if self._counts[val] == 0:
            raise ValueError(f"no node holds {val!r}")
        self._counts[val] -= 1
        if self._counts[val] == 0:
            del self._counts[val]


def _copy_tree(root: Optional[TreeNode]) -> Optional[TreeNode]:
    if root is None:
        return None
    top = TreeNode(root.val)
    todo = [(root, top)]
    while todo:
        old, new = todo.pop()
        if old.left is not None:
            new.left = TreeNode(old.left.val)
            todo.append((old.left, new.left))
        if old.right is not None:
            new.right = TreeNode(old.right.val)
            todo.append((old.right, new.right))
    return top


def _checked_changes(changes: Iterable[Change]) -> list[Change]:
    checked = list(changes)
    for path, _ in checked:
        if not isinstance(path, str) or set(path) - {"L", "R"}:
            raise ValueError(f"a path may hold only L and R, got {path!r}")
    return checked


class _ReadWriteLock:
    """Let many readers in together, or one writer alone.

    A waiting writer stops new readers, so a steady flow of readers cannot
    keep it out.
    """

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._readers = 0
        self._writing = False
        self._waiting_writers = 0

    @contextmanager
    def reading(self) -> Iterator[None]:
        with self._changed:
            self._changed.wait_for(lambda: not self._writing and not self._waiting_writers)
            self._readers += 1
        try:
            yield
        finally:
            with self._changed:
                self._readers -= 1
                self._changed.notify_all()

    @contextmanager
    def writing(self) -> Iterator[None]:
        with self._changed:
            self._waiting_writers += 1
            try:
                self._changed.wait_for(lambda: not self._writing and not self._readers)
                self._writing = True
            finally:
                self._waiting_writers -= 1
        try:
            yield
        finally:
            with self._changed:
                self._writing = False
                self._changed.notify_all()


class SharedTree:
    """A shared tree in which counts and updates exclude each other.

    The constructor copies the given tree.
    """

    def __init__(self, root: Optional[TreeNode] = None) -> None:
        self._root = _copy_tree(root)
        self._lock = _ReadWriteLock()

    def count(self, x: int) -> int:
        """Return the number of nodes whose value equals x at one moment."""
        with self._lock.reading():
            return count_value(self._root, x)

    def update(self, changes: Iterable[Change]) -> None:
        """Apply all changes as one step.

        A change sets the value at a path, or adds a leaf there when only the
        parent exists. Raise ValueError and change nothing when a path is bad.
        """
        checked = _checked_changes(changes)
        with self._lock.writing():
            undo: list[tuple[object, str, object]] = []
            try:
                for path, val in checked:
                    undo.append(self._put(path, val))
            except ValueError:
                for owner, name, old in reversed(undo):
                    setattr(owner, name, old)
                raise

    def _put(self, path: str, val: int) -> tuple[object, str, object]:
        """Make one change, and return (object, attribute, old value)."""
        owner: object = self
        name = "_root"
        for step in path:
            owner = getattr(owner, name)
            if owner is None:
                raise ValueError(f"no parent exists for the path {path!r}")
            name = "left" if step == "L" else "right"
        node = getattr(owner, name)
        if node is None:
            setattr(owner, name, TreeNode(val))
            return owner, name, None
        old = node.val
        node.val = val
        return node, "val", old


class NonBlockingTree:
    """A shared tree in which a count never waits for an update.

    The constructor copies the given tree. No node changes after other threads
    can see it.
    """

    def __init__(self, root: Optional[TreeNode] = None) -> None:
        self._root = _copy_tree(root)
        self._one_writer = threading.Lock()

    def count(self, x: int) -> int:
        """Return the number of nodes whose value equals x at one moment."""
        root = self._root  # one read, so later updates do not matter
        return count_value(root, x)

    def update(self, changes: Iterable[Change]) -> None:
        """Apply all changes as one step, with the rules of SharedTree.update."""
        checked = _checked_changes(changes)
        with self._one_writer:
            root = self._root
            for path, val in checked:
                root = self._with_change(root, path, val)
            self._root = root  # one write shows all changes together

    @staticmethod
    def _with_change(root: Optional[TreeNode], path: str, val: int) -> TreeNode:
        """Return a new root. Only the nodes on the path are copied."""
        parents: list[TreeNode] = []
        node = root
        for step in path:
            if node is None:
                raise ValueError(f"no parent exists for the path {path!r}")
            parents.append(node)
            node = node.left if step == "L" else node.right
        new = TreeNode(val) if node is None else TreeNode(val, node.left, node.right)
        for parent, step in zip(reversed(parents), reversed(path)):
            if step == "L":
                new = TreeNode(parent.val, new, parent.right)
            else:
                new = TreeNode(parent.val, parent.left, new)
        return new
