"""Count connected groups: base problem, variants and the online follow-up."""

from __future__ import annotations

from typing import Iterable, Mapping

Link = tuple[int, int]


def _check_count(n: int) -> None:
    if type(n) is not int or n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n!r}")


def _check_label(label: int, n: int) -> None:
    # A negative label would silently index from the end of a Python list.
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"label must be an integer in [0, {n}), got {label!r}")


def count_groups(n: int, links: Iterable[Link]) -> int:
    """Return the number of groups among items 0 to n - 1.

    Raise ValueError for a negative n or an invalid label.
    """
    tracker = GroupTracker(n)
    for a, b in links:
        tracker.add_link(a, b)
    return tracker.group_count()


def group_sizes(n: int, links: Iterable[Link]) -> list[int]:
    """Return the size of every group, from largest to smallest.

    Raise ValueError for a negative n or an invalid label.
    """
    tracker = GroupTracker(n)
    for a, b in links:
        tracker.add_link(a, b)
    # Each group has exactly one root, so reading only the roots
    # reports each group once.
    sizes = [tracker._size[i] for i in range(n) if tracker._parent[i] == i]
    return sorted(sizes, reverse=True)


def closes_cycle(n: int, links: Iterable[Link]) -> list[bool]:
    """Return one flag per link, in input order.

    A flag is True when the link closes a cycle with the links before it.
    A self link and a repeated link both give True.
    Raise ValueError for a negative n or an invalid label.
    """
    tracker = GroupTracker(n)
    return [not tracker.add_link(a, b) for a, b in links]


def count_groups_second_way(n: int, links: Iterable[Link]) -> int:
    """Return the same answer as count_groups, computed by a different method.

    Raise ValueError for a negative n or an invalid label.
    """
    _check_count(n)
    neighbors: list[list[int]] = [[] for _ in range(n)]
    for a, b in links:
        _check_label(a, n)
        _check_label(b, n)
        neighbors[a].append(b)
        neighbors[b].append(a)

    seen = [False] * n
    groups = 0
    for start in range(n):
        if seen[start]:
            continue
        # Nothing visited so far reaches start, so it opens a new group.
        groups += 1
        seen[start] = True
        stack = [start]  # An explicit stack is safe on a very long chain.
        while stack:
            for other in neighbors[stack.pop()]:
                if not seen[other]:
                    seen[other] = True
                    stack.append(other)
    return groups


def link_accounts(accounts: Mapping[str, Iterable[str]]) -> list[list[str]]:
    """Return the groups of accounts that are linked through shared attributes.

    Names are sorted inside each group, and groups are ordered by first name.
    Raise ValueError if an account's attributes are given as one bare string.
    """
    names = sorted(accounts)
    tracker = GroupTracker(len(names))
    first_owner: dict[str, int] = {}
    for index, name in enumerate(names):
        attributes = accounts[name]
        if isinstance(attributes, str):
            raise ValueError(f"attributes of {name!r} must be a list of strings")
        for attribute in attributes:
            # One link to the first owner is enough. Linking every pair of
            # owners would cost quadratic time for a popular attribute.
            tracker.add_link(first_owner.setdefault(attribute, index), index)

    groups: dict[int, list[str]] = {}
    for index, name in enumerate(names):  # Sorted order gives sorted output.
        groups.setdefault(tracker._find(index), []).append(name)
    return list(groups.values())


class GroupTracker:
    """Keep the groups of items 0 to n - 1 while links arrive one at a time.

    Raise ValueError for a negative n or for any invalid label.
    """

    def __init__(self, n: int) -> None:
        _check_count(n)
        self._parent = list(range(n))
        self._size = [1] * n  # Correct only at roots.
        self._groups = n

    def _find(self, item: int) -> int:
        """Return the root of item, and shorten the path on the way (halving)."""
        parent = self._parent
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def add_link(self, a: int, b: int) -> bool:
        """Record the link and return True if it joined two separate groups."""
        n = len(self._parent)
        _check_label(a, n)
        _check_label(b, n)
        root_a, root_b = self._find(a), self._find(b)
        if root_a == root_b:
            return False
        # Hang the smaller tree under the larger one, so depth stays O(log n).
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        self._size[root_a] += self._size[root_b]
        self._groups -= 1
        return True

    def group_count(self) -> int:
        """Return the current number of groups."""
        return self._groups

    def group_size(self, item: int) -> int:
        """Return the number of items in the group that holds item."""
        _check_label(item, len(self._parent))
        return self._size[self._find(item)]

    def same_group(self, a: int, b: int) -> bool:
        """Return True if a and b are in the same group now."""
        n = len(self._parent)
        _check_label(a, n)
        _check_label(b, n)
        return self._find(a) == self._find(b)
