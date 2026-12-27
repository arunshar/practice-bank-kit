"""c042: a binary search tree with insert, search and delete, and a balanced version."""

from typing import Iterable, Optional


class _Node:
    __slots__ = ("value", "left", "right")

    def __init__(self, value: int) -> None:
        self.value = value
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None


def _check_value(value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("a value must be an int")


def _contains(root: Optional[_Node], value: int) -> bool:
    """Follow the order down from the root until the value or a missing link."""
    _check_value(value)
    node = root
    while node is not None and node.value != value:
        node = node.left if value < node.value else node.right
    return node is not None


def _values_in_order(root: Optional[_Node]) -> list[int]:
    """Return all values below root in increasing order, without recursion."""
    result: list[int] = []
    waiting: list[_Node] = []
    node = root
    while node is not None or waiting:
        while node is not None:
            waiting.append(node)
            node = node.left
        node = waiting.pop()
        result.append(node.value)
        node = node.right
    return result


def _values_by_depth(root: Optional[_Node]) -> list[list[int]]:
    """Return one list of values per depth, root first."""
    result: list[list[int]] = []
    level = [root] if root is not None else []
    while level:
        result.append([node.value for node in level])
        level = [
            child for node in level for child in (node.left, node.right) if child is not None
        ]
    return result


def _replace_child(
    tree: "BinarySearchTree | BalancedSearchTree",
    parent: Optional[_Node], old: Optional[_Node], new: Optional[_Node], value: int
) -> None:
    """Put new where old hangs under parent. The value picks the side when old is None."""
    if parent is None:
        tree._root = new
    elif old is not None:
        # Compare identities. After a copy, two nodes briefly hold the same value.
        if parent.left is old:
            parent.left = new
        else:
            parent.right = new
    elif value < parent.value:
        parent.left = new
    else:
        parent.right = new


class BinarySearchTree:
    """A set of distinct integers stored in a binary search tree.

    Every method that takes a value raises TypeError when it is not an int, or is a bool.
    """

    def __init__(self, values: Iterable[int] = ()) -> None:
        """Insert the given values one at a time, in the given order."""
        self._root: Optional[_Node] = None
        self._size = 0
        for value in values:
            self.insert(value)

    def __len__(self) -> int:
        """Return the number of values in the tree."""
        return self._size

    def insert(self, value: int) -> bool:
        """Return True after adding the value, or False when it was already present."""
        _check_value(value)
        parent: Optional[_Node] = None
        node = self._root
        while node is not None:
            if value == node.value:
                return False
            parent = node
            node = node.left if value < node.value else node.right
        # The search fell off the tree at the one place where the value belongs.
        _replace_child(self, parent, None, _Node(value), value)
        self._size += 1
        return True

    def search(self, value: int) -> bool:
        """Return True when the value is in the tree, and False when it is not."""
        return _contains(self._root, value)

    def delete(self, value: int) -> bool:
        """Return True after removing the value, or False when it was not present."""
        _check_value(value)
        parent: Optional[_Node] = None
        node = self._root
        while node is not None and node.value != value:
            parent = node
            node = node.left if value < node.value else node.right
        if node is None:
            return False
        if node.left is not None and node.right is not None:
            # Two children: the next larger value is the leftmost node on the right.
            # Copy it here, then remove its old node, which has no left child.
            successor_parent, successor = node, node.right
            while successor.left is not None:
                successor_parent, successor = successor, successor.left
            node.value = successor.value
            parent, node = successor_parent, successor
        # Now the node has at most one child, and that child can take its place.
        child = node.left if node.left is not None else node.right
        _replace_child(self, parent, node, child, node.value)
        self._size -= 1
        return True

    def to_list(self) -> list[int]:
        """Return all values in increasing order."""
        return _values_in_order(self._root)

    def levels(self) -> list[list[int]]:
        """Return one list of values per depth, root first, each from left to right."""
        return _values_by_depth(self._root)

    def height(self) -> int:
        """Return the number of nodes on the longest path down from the root, or 0 if empty."""
        return len(self.levels())


class _HeightNode(_Node):
    __slots__ = ("height",)

    def __init__(self, value: int) -> None:
        super().__init__(value)
        self.height = 1


def _height(node: Optional[_Node]) -> int:
    return node.height if node is not None else 0


def _update_height(node: _HeightNode) -> None:
    node.height = 1 + max(_height(node.left), _height(node.right))


def _rotate_right(top: _HeightNode) -> _HeightNode:
    """Lift the left child over top and return it as the new top."""
    pivot = top.left
    top.left = pivot.right  # these values lie between pivot and top
    pivot.right = top
    _update_height(top)  # top is now the lower node, so it goes first
    _update_height(pivot)
    return pivot


def _rotate_left(top: _HeightNode) -> _HeightNode:
    """Lift the right child over top and return it as the new top."""
    pivot = top.right
    top.right = pivot.left
    pivot.left = top
    _update_height(top)
    _update_height(pivot)
    return pivot


def _rebalance(node: _HeightNode) -> _HeightNode:
    """Fix the height and the AVL rule at node, and return the top of this subtree."""
    _update_height(node)
    balance = _height(node.left) - _height(node.right)
    if balance > 1:
        # A tie between the grandchildren happens only after a delete. It needs the
        # single rotation, so the test is a strict "less than".
        if _height(node.left.left) < _height(node.left.right):
            node.left = _rotate_left(node.left)
        return _rotate_right(node)
    if balance < -1:
        if _height(node.right.right) < _height(node.right.left):
            node.right = _rotate_right(node.right)
        return _rotate_left(node)
    return node


class BalancedSearchTree:
    """The same set of integers, with one extra promise about its shape.

    After every call, the heights of the two subtrees of any node differ by at most 1.
    """

    def __init__(self, values: Iterable[int] = ()) -> None:
        """Insert the given values one at a time, in the given order."""
        self._root: Optional[_Node] = None
        self._size = 0
        for value in values:
            self.insert(value)

    def __len__(self) -> int:
        """Return the number of values in the tree."""
        return self._size

    def insert(self, value: int) -> bool:
        """Return True after adding the value, or False when it was already present."""
        _check_value(value)
        path: list[_HeightNode] = []
        node = self._root
        while node is not None:
            if value == node.value:
                return False
            path.append(node)
            node = node.left if value < node.value else node.right
        parent = path[-1] if path else None
        _replace_child(self, parent, None, _HeightNode(value), value)
        self._size += 1
        self._repair(path)
        return True

    def search(self, value: int) -> bool:
        """Return True when the value is in the tree, and False when it is not."""
        return _contains(self._root, value)

    def delete(self, value: int) -> bool:
        """Return True after removing the value, or False when it was not present."""
        _check_value(value)
        path: list[_HeightNode] = []
        node = self._root
        while node is not None and node.value != value:
            path.append(node)
            node = node.left if value < node.value else node.right
        if node is None:
            return False
        if node.left is not None and node.right is not None:
            target = node
            path.append(node)
            node = node.right
            while node.left is not None:
                path.append(node)
                node = node.left
            target.value = node.value
        child = node.left if node.left is not None else node.right
        _replace_child(self, path[-1] if path else None, node, child, node.value)
        self._size -= 1
        self._repair(path)
        return True

    def to_list(self) -> list[int]:
        """Return all values in increasing order."""
        return _values_in_order(self._root)

    def levels(self) -> list[list[int]]:
        """Return one list of values per depth, root first, each from left to right."""
        return _values_by_depth(self._root)

    def height(self) -> int:
        """Return the number of nodes on the longest path down from the root, or 0 if empty."""
        return len(self.levels())

    def _repair(self, path: list[_HeightNode]) -> None:
        """Walk from the changed place back to the root and restore the shape promise."""
        while path:
            node = path.pop()
            old_height = node.height
            top = _rebalance(node)
            if top is not node:
                _replace_child(self, path[-1] if path else None, node, top, top.value)
            if top.height == old_height:
                return  # nothing above can see a difference
