"""g025: Binary tree level-order traversal, its variants, and a trie follow-up.

All code uses the Python 3 standard library only.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Sequence


class TreeNode:
    """A binary tree node."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int = 0,
        left: Optional["TreeNode"] = None,
        right: Optional["TreeNode"] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Build a tree from a level-order array where None marks a missing child.

    Trailing None entries may be omitted. Children of missing nodes are not
    listed, which matches the usual practice-site format.
    """
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue: deque[TreeNode] = deque([root])
    i = 1
    while queue and i < len(values):
        node = queue.popleft()
        # Left child.
        if i < len(values) and values[i] is not None:
            node.left = TreeNode(values[i])  # type: ignore[arg-type]
            queue.append(node.left)
        i += 1
        # Right child.
        if i < len(values) and values[i] is not None:
            node.right = TreeNode(values[i])  # type: ignore[arg-type]
            queue.append(node.right)
        i += 1
    return root


def level_order(root: Optional[TreeNode]) -> List[List[int]]:
    """Base problem: values grouped by depth, left to right. O(n) time."""
    if root is None:
        return []
    result: List[List[int]] = []
    queue: deque[TreeNode] = deque([root])
    while queue:
        # The queue holds exactly one full level at the top of each loop.
        level_size = len(queue)
        level: List[int] = []
        for _ in range(level_size):
            node = queue.popleft()
            level.append(node.val)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        result.append(level)
    return result


def level_order_recursive(root: Optional[TreeNode]) -> List[List[int]]:
    """Variant 5: depth-first version that passes the current depth.

    A preorder walk (node, left, right) visits nodes of one depth from left
    to right, so appending keeps the correct order. An explicit stack avoids
    Python's recursion limit on a 2000-node chain.
    """
    result: List[List[int]] = []
    if root is None:
        return result
    stack: List[tuple[TreeNode, int]] = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if depth == len(result):
            result.append([])
        result[depth].append(node.val)
        # Push right first so the left subtree is processed first.
        if node.right is not None:
            stack.append((node.right, depth + 1))
        if node.left is not None:
            stack.append((node.left, depth + 1))
    return result


def level_order_bottom(root: Optional[TreeNode]) -> List[List[int]]:
    """Variant 1: levels from the deepest up to the root."""
    return level_order(root)[::-1]


def zigzag_level_order(root: Optional[TreeNode]) -> List[List[int]]:
    """Variant 2: alternate direction per level, left to right at the root."""
    levels = level_order(root)
    for depth in range(1, len(levels), 2):
        levels[depth].reverse()
    return levels


def right_side_view(root: Optional[TreeNode]) -> List[int]:
    """Variant 3: the last value of each level."""
    return [level[-1] for level in level_order(root)]


def level_averages(root: Optional[TreeNode]) -> List[float]:
    """Variant 4: the mean of each level."""
    return [sum(level) / len(level) for level in level_order(root)]


class TrieNode:
    """One trie node: a child map plus an end-of-word flag."""

    __slots__ = ("children", "is_word")

    def __init__(self) -> None:
        self.children: Dict[str, "TrieNode"] = {}
        self.is_word = False


class Trie:
    """Prefix tree for the follow-ups. Each operation costs O(L) for length L."""

    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.is_word = True

    def _walk(self, prefix: str) -> Optional[TrieNode]:
        """Return the node reached by following prefix, or None."""
        node = self.root
        for ch in prefix:
            nxt = node.children.get(ch)
            if nxt is None:
                return None
            node = nxt
        return node

    def search(self, word: str) -> bool:
        node = self._walk(word)
        return node is not None and node.is_word

    def starts_with(self, prefix: str) -> bool:
        return self._walk(prefix) is not None

    def words_with_prefix(self, prefix: str) -> List[str]:
        """Follow-up 3: all stored words starting with prefix, sorted."""
        start = self._walk(prefix)
        if start is None:
            return []
        out: List[str] = []
        # Iterative DFS with sorted children gives alphabetical order.
        stack: List[tuple[TrieNode, str]] = [(start, prefix)]
        while stack:
            node, path = stack.pop()
            if node.is_word:
                out.append(path)
            for ch in sorted(node.children, reverse=True):
                stack.append((node.children[ch], path + ch))
        return out

    def words_by_level(self) -> List[List[str]]:
        """Follow-up 2: level-order traversal of the trie.

        Depth d in the trie equals word length d, so BFS yields words grouped
        by length. Inside one length, sorting children keeps them alphabetical.
        Each inner list holds the words of one length, shortest first, and
        lengths with no word are skipped. The empty string, if stored, appears as a level of its own.
        """
        result: List[List[str]] = []
        queue: deque[tuple[TrieNode, str]] = deque([(self.root, "")])
        while queue:
            level: List[str] = []
            for _ in range(len(queue)):
                node, path = queue.popleft()
                if node.is_word:
                    level.append(path)
                for ch in sorted(node.children):
                    queue.append((node.children[ch], path + ch))
            if level:
                result.append(level)
        return result
