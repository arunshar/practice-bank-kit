"""Tree and string conversion, the N-ary variant, and a small shared tree store."""

from __future__ import annotations

import threading
from collections import deque
from typing import NamedTuple, Optional

MISSING = "#"
SEPARATOR = ","
MIN_VALUE = -1000
MAX_VALUE = 1000

_ASCII_DIGITS = frozenset("0123456789")


class TreeNode:
    """A binary tree node with an integer value and two optional children."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


class NaryNode:
    """A tree node with an integer value and an ordered list of children."""

    __slots__ = ("val", "children")

    def __init__(self, val: int, children: Optional[list[NaryNode]] = None) -> None:
        self.val = val
        self.children = [] if children is None else children


def _format_value(value: int) -> str:
    """Check one node value and return its token."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"node value must be an integer, got {value!r}")
    if not MIN_VALUE <= value <= MAX_VALUE:
        raise ValueError(f"node value out of range: {value}")
    return str(value)


def _parse_integer(token: str) -> int:
    """Parse the one accepted spelling of an integer, such as 0, 7 or -12."""
    digits = token[1:] if token.startswith("-") else token
    # str.isdigit would also accept digits from other scripts.
    if not digits or any(ch not in _ASCII_DIGITS for ch in digits):
        raise ValueError(f"not an integer token: {token[:20]!r}")
    # Leading zeros and "-0" would give one tree several strings.
    if (digits[0] == "0" and len(digits) > 1) or token == "-0":
        raise ValueError(f"integer token is not in its shortest form: {token[:20]!r}")
    return int(token)


def _parse_value(token: str) -> int:
    """Parse one node value and check its range."""
    value = _parse_integer(token)
    if not MIN_VALUE <= value <= MAX_VALUE:
        raise ValueError(f"node value out of range: {value}")
    return value


class _TokenReader:
    """Hands out tokens in order and reports a missing or extra token."""

    def __init__(self, data: str) -> None:
        if not isinstance(data, str):
            raise ValueError("data must be a string")
        self._tokens = data.split(SEPARATOR)
        self._next = 0

    def take(self) -> str:
        if self._next == len(self._tokens):
            raise ValueError("data ends before the tree is complete")
        token = self._tokens[self._next]
        self._next += 1
        return token

    def finish(self) -> None:
        if self._next != len(self._tokens):
            raise ValueError("data continues after the tree is complete")


# ---------------------------------------------------------------- base problem


def serialize(root: Optional[TreeNode]) -> str:
    """Return the string for a binary tree.

    Tokens are joined by SEPARATOR. They list the levels from top to bottom, and
    each level from left to right. Every node contributes its value, and every
    missing child of a node contributes MISSING. An empty tree gives MISSING.
    Raise ValueError when a value is not an integer in [MIN_VALUE, MAX_VALUE].
    """
    tokens: list[str] = []
    queue: deque[Optional[TreeNode]] = deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            tokens.append(MISSING)
            continue
        tokens.append(_format_value(node.val))
        # Missing children go in too, because their position is the shape.
        queue.append(node.left)
        queue.append(node.right)
    return SEPARATOR.join(tokens)


def deserialize(data: str) -> Optional[TreeNode]:
    """Return the binary tree that serialize turned into data, or None if empty.

    Raise ValueError when data is not exactly a string that serialize can return.
    """
    reader = _TokenReader(data)

    def read_node() -> Optional[TreeNode]:
        token = reader.take()
        return None if token == MISSING else TreeNode(_parse_value(token))

    root = read_node()
    # The queue holds nodes whose two child tokens have not been read yet.
    waiting: deque[TreeNode] = deque()
    if root is not None:
        waiting.append(root)
    while waiting:
        parent = waiting.popleft()
        parent.left = read_node()
        if parent.left is not None:
            waiting.append(parent.left)
        parent.right = read_node()
        if parent.right is not None:
            waiting.append(parent.right)
    reader.finish()
    return root


# -------------------------------------------------------------- N-ary variant


def serialize_nary(root: Optional[NaryNode]) -> str:
    """Return the string for a tree whose nodes have any number of children.

    Every node contributes two tokens, its value and then its number of children.
    Nodes are listed level by level from the top, and left to right in a level.
    An empty tree gives MISSING. Raise ValueError when a value is not an integer
    in [MIN_VALUE, MAX_VALUE], or when a child in a children list is None.
    """
    if root is None:
        return MISSING
    tokens: list[str] = []
    queue: deque[NaryNode] = deque([root])
    while queue:
        node = queue.popleft()
        tokens.append(_format_value(node.val))
        tokens.append(str(len(node.children)))
        for child in node.children:
            if child is None:
                raise ValueError("a children list must not contain None")
            queue.append(child)
    return SEPARATOR.join(tokens)


def deserialize_nary(data: str) -> Optional[NaryNode]:
    """Return the tree that serialize_nary turned into data, or None if empty.

    Raise ValueError when data is not exactly a string that serialize_nary can
    return.
    """
    if data == MISSING:
        return None
    reader = _TokenReader(data)
    waiting: deque[tuple[NaryNode, int]] = deque()

    def read_node() -> NaryNode:
        node = NaryNode(_parse_value(reader.take()))
        count = _parse_integer(reader.take())
        if count < 0:
            raise ValueError(f"child count must not be negative: {count}")
        waiting.append((node, count))
        return node

    root = read_node()
    while waiting:
        parent, count = waiting.popleft()
        # A false, huge count fails as soon as the tokens run out.
        for _ in range(count):
            parent.children.append(read_node())
    reader.finish()
    return root


# -------------------------------------------------------- concurrency follow-up


class VersionConflict(Exception):
    """The stored version of a key differs from the version the writer expected."""


class StoredTree(NamedTuple):
    """One complete stored version of a tree."""

    version: int
    root: Optional[TreeNode]


class TreeStore:
    """An in-memory map from a key to a binary tree, safe for many threads.

    A reader sees one complete stored version and never a mix of two versions.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Each record is an immutable (version, text) pair, replaced as a whole.
        self._records: dict[str, tuple[int, str]] = {}

    def put(
        self,
        key: str,
        root: Optional[TreeNode],
        expected_version: Optional[int] = None,
    ) -> int:
        """Store a tree under key and return its version number.

        The first version of a key is 1, and each later write adds 1. When
        expected_version is given, write only if it equals the current version,
        where 0 means that the key has no tree yet. Otherwise raise
        VersionConflict. Raise ValueError for an invalid tree, for a key that is
        not a non-empty string, or for an expected_version that is not an integer
        of at least 0. A failed put changes nothing. Later changes to the caller's
        tree do not change the stored one.
        """
        self._check_key(key)
        if expected_version is not None and (
            isinstance(expected_version, bool)
            or not isinstance(expected_version, int)
            or expected_version < 0
        ):
            raise ValueError("expected_version must be an integer of at least 0")
        text = serialize(root)  # The slow part runs outside the lock.
        with self._lock:
            current = self._records.get(key, (0, ""))[0]
            if expected_version is not None and expected_version != current:
                raise VersionConflict(
                    f"expected version {expected_version}, found {current}"
                )
            self._records[key] = (current + 1, text)
            return current + 1

    def get(self, key: str) -> StoredTree:
        """Return the current version and a separate copy of the tree for key.

        Raise KeyError when the key has no tree, and ValueError when the key is
        not a non-empty string. A stored empty tree comes back with root None.
        """
        self._check_key(key)
        with self._lock:
            version, text = self._records[key]
        return StoredTree(version, deserialize(text))

    @staticmethod
    def _check_key(key: str) -> None:
        if not isinstance(key, str) or not key:
            raise ValueError("key must be a non-empty string")
