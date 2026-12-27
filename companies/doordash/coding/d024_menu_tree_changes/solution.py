"""Reference solution for d024: count changed nodes between two menu trees."""
from __future__ import annotations

from collections.abc import Callable, Hashable, Iterator
from dataclasses import dataclass, field


# eq=False keeps the default identity comparison. A generated __eq__ or
# __repr__ would recurse through the children and fail on a deep menu.
@dataclass(eq=False)
class MenuNode:
    """One menu node with a key, a value and a list of child nodes."""

    key: str
    value: object = None
    children: list[MenuNode] = field(default_factory=list, repr=False)


@dataclass(frozen=True)
class Change:
    """One changed node. The kind is "changed", "removed" or "added"."""

    kind: str
    path: tuple[str, ...]
    old_value: object = None
    new_value: object = None


# A labeler gives each child a label. Two children under a matched pair of
# parents correspond exactly when their labels are equal.
_Labeler = Callable[[list[MenuNode]], list[Hashable]]


def _label_by_key(children: list[MenuNode]) -> list[Hashable]:
    return [child.key for child in children]


def _label_by_index(children: list[MenuNode]) -> list[Hashable]:
    return [(index, child.key) for index, child in enumerate(children)]


def _label_by_occurrence(children: list[MenuNode]) -> list[Hashable]:
    seen: dict[str, int] = {}
    labels: list[Hashable] = []
    for child in children:
        occurrence = seen.get(child.key, 0)
        labels.append((child.key, occurrence))
        seen[child.key] = occurrence + 1
    return labels


def _check_tree(root: MenuNode | None, unique_siblings: bool) -> None:
    """Raise ValueError unless this is a real tree with usable keys."""
    if root is None:
        return
    visited: set[int] = set()
    stack: list[object] = [root]
    while stack:
        node = stack.pop()
        if not isinstance(node, MenuNode):
            raise ValueError(f"expected a MenuNode, got {type(node).__name__}")
        if id(node) in visited:
            # A shared node or a cycle. A cycle would otherwise never end.
            raise ValueError(f"node {node.key!r} is reached twice in one menu")
        visited.add(id(node))
        if not isinstance(node.key, str) or not node.key:
            raise ValueError(f"a key must be a non-empty string, got {node.key!r}")
        stack.extend(node.children)
        if unique_siblings:
            # Every child is checked again on its own visit, so only strings
            # matter here.
            keys = [c.key for c in node.children
                    if isinstance(c, MenuNode) and isinstance(c.key, str)]
            if len(keys) != len(set(keys)):
                raise ValueError(f"two children of {node.key!r} share a key")


def _walk_pairs(
    old: MenuNode | None, new: MenuNode | None, labeler: _Labeler
) -> Iterator[tuple[MenuNode | None, MenuNode | None, tuple | None]]:
    """Yield (old node, new node, parent link) for every node of both menus.

    One side is None for a removed or added node. A parent link is a pair
    (link of the parent, key of the parent), so making one takes O(1) time.
    """
    stack: list[tuple[MenuNode | None, MenuNode | None, tuple | None]] = []
    if old is not None and new is not None and old.key == new.key:
        stack.append((old, new, None))
    else:
        if new is not None:
            stack.append((None, new, None))
        if old is not None:  # Pushed last, so removals come out first.
            stack.append((old, None, None))

    while stack:
        before, after, link = stack.pop()
        yield before, after, link
        here = (link, (before or after).key)
        old_children = before.children if before is not None else []
        new_children = after.children if after is not None else []

        unmatched = dict(zip(labeler(new_children), new_children))
        pairs: list[tuple[MenuNode | None, MenuNode | None, tuple | None]] = []
        for label, child in zip(labeler(old_children), old_children):
            pairs.append((child, unmatched.pop(label, None), here))
        # A dict keeps insertion order, so additions stay in the new order.
        pairs.extend((None, child, here) for child in unmatched.values())
        stack.extend(reversed(pairs))


def _count(old: MenuNode | None, new: MenuNode | None, labeler: _Labeler) -> int:
    return sum(
        1
        for before, after, _ in _walk_pairs(old, new, labeler)
        if before is None or after is None or before.value != after.value
    )


def count_changed_nodes(old: MenuNode | None, new: MenuNode | None) -> int:
    """Return the number of changed, removed and added nodes."""
    _check_tree(old, unique_siblings=True)
    _check_tree(new, unique_siblings=True)
    return _count(old, new, _label_by_key)


def list_changes(old: MenuNode | None, new: MenuNode | None) -> list[Change]:
    """Return one Change for each node that count_changed_nodes counts."""
    _check_tree(old, unique_siblings=True)
    _check_tree(new, unique_siblings=True)
    changes: list[Change] = []
    for before, after, link in _walk_pairs(old, new, _label_by_key):
        if before is not None and after is not None:
            if before.value == after.value:
                continue
            kind = "changed"
        else:
            kind = "removed" if after is None else "added"
        # Build the full path only for a node that is reported.
        path = [(before or after).key]
        while link is not None:
            link, key = link
            path.append(key)
        changes.append(Change(
            kind,
            tuple(reversed(path)),
            before.value if before is not None else None,
            after.value if after is not None else None,
        ))
    return changes


def count_changed_nodes_by_index(old: MenuNode | None, new: MenuNode | None) -> int:
    """Return the count when a child's index in its list must also match."""
    _check_tree(old, unique_siblings=False)
    _check_tree(new, unique_siblings=False)
    return _count(old, new, _label_by_index)


def count_changed_nodes_repeated_keys(old: MenuNode | None, new: MenuNode | None) -> int:
    """Return the count when siblings may share a key."""
    _check_tree(old, unique_siblings=False)
    _check_tree(new, unique_siblings=False)
    return _count(old, new, _label_by_occurrence)


def _index_by_key(root: MenuNode | None) -> dict[str, tuple[str | None, object]]:
    """Map each key to (key of the parent, value)."""
    found: dict[str, tuple[str | None, object]] = {}
    stack: list[tuple[MenuNode, str | None]] = [] if root is None else [(root, None)]
    while stack:
        node, parent_key = stack.pop()
        if node.key in found:
            raise ValueError(f"key {node.key!r} appears twice in one menu")
        found[node.key] = (parent_key, node.value)
        stack.extend((child, node.key) for child in node.children)
    return found


def count_changed_nodes_with_moves(old: MenuNode | None, new: MenuNode | None) -> int:
    """Return the count when a node that only moved counts once."""
    _check_tree(old, unique_siblings=False)
    _check_tree(new, unique_siblings=False)
    before, after = _index_by_key(old), _index_by_key(new)
    total = sum(1 for key in after if key not in before)
    for key, (old_parent, old_value) in before.items():
        if key not in after:
            total += 1
            continue
        new_parent, new_value = after[key]
        if old_parent != new_parent or old_value != new_value:
            total += 1
    return total
