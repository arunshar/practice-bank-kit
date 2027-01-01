"""b079: count photo groups in a symmetric 0/1 similarity matrix.

Two photos are in the same group when a chain of directly similar photos joins
them, so a group is a connected component of an undirected graph. Every search
here is iterative, so a long chain of photos cannot hit the recursion limit.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import deque
from typing import Iterable, List, Sequence, Tuple


# ---- input checks

def _check_matrix(is_similar: Sequence[Sequence[int]]) -> int:
    """Return the number of photos, or raise ValueError for a bad matrix.

    The diagonal may hold 0 or 1. It never changes the answer.
    """
    n = len(is_similar)
    for row in is_similar:
        if len(row) != n:
            raise ValueError("the matrix must be square")
    for i, row in enumerate(is_similar):
        for j, value in enumerate(row):
            if type(value) is not int or value not in (0, 1):
                raise ValueError(f"cell ({i}, {j}) must be the integer 0 or 1")
            # The cell (j, i) of an earlier row was already checked.
            if j < i and value != is_similar[j][i]:
                raise ValueError(f"cells ({i}, {j}) and ({j}, {i}) differ")
    return n


def _check_count(n: int) -> int:
    if type(n) is not int or n < 0:
        raise ValueError("the number of photos must be an integer of at least 0")
    return n


# ---- base problem

def find_groups(is_similar: Sequence[Sequence[int]]) -> int:
    """Return the number of groups."""
    # One search per group: O(n^2) time and O(n) extra space.
    n = _check_matrix(is_similar)
    seen = [False] * n
    groups = 0
    for start in range(n):
        if seen[start]:
            continue
        groups += 1  # No earlier search reached this photo, so its group is new.
        seen[start] = True
        queue = deque([start])
        while queue:
            photo = queue.popleft()  # pop() gives the depth-first version
            for other, linked in enumerate(is_similar[photo]):
                if linked and not seen[other]:
                    seen[other] = True  # Mark on entry, so it is queued once.
                    queue.append(other)
    return groups


# ---- variant 1: union-find, also used for photos and links that arrive online

class PhotoGroups:
    """Keep the number of groups up to date while photos and links are added."""

    def __init__(self, photo_count: int = 0) -> None:
        _check_count(photo_count)
        self._parent = list(range(photo_count))
        self._size = [1] * photo_count
        self._groups = photo_count

    @property
    def count(self) -> int:
        """The current number of groups."""
        return self._groups

    def add_photo(self) -> int:
        """Add a photo that is similar to nothing yet, and return its index."""
        index = len(self._parent)
        self._parent.append(index)
        self._size.append(1)
        self._groups += 1
        return index

    def _find(self, photo: int) -> int:
        # A negative index would silently read from the end of the list.
        if type(photo) is not int or not 0 <= photo < len(self._parent):
            raise ValueError(f"unknown photo {photo!r}")
        parent = self._parent
        while parent[photo] != photo:
            parent[photo] = parent[parent[photo]]  # path halving
            photo = parent[photo]
        return photo

    def mark_similar(self, a: int, b: int) -> bool:
        """Record a direct link. Return True when it joins two groups."""
        root_a, root_b = self._find(a), self._find(b)
        if root_a == root_b:
            return False
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        self._size[root_a] += self._size[root_b]
        self._groups -= 1
        return True

    def same_group(self, a: int, b: int) -> bool:
        return self._find(a) == self._find(b)

    def group_size(self, photo: int) -> int:
        return self._size[self._find(photo)]


def find_groups_union_find(is_similar: Sequence[Sequence[int]]) -> int:
    """Same answer as the BFS. Only the cells above the diagonal are used."""
    n = _check_matrix(is_similar)
    groups = PhotoGroups(n)
    for i in range(n):
        row = is_similar[i]
        for j in range(i + 1, n):
            if row[j]:
                groups.mark_similar(i, j)
    return groups.count


# ---- variant 2: return the groups

def list_photo_groups(is_similar: Sequence[Sequence[int]]) -> List[List[int]]:
    """Return each group as a sorted list. Groups are ordered by smallest photo."""
    n = _check_matrix(is_similar)
    label = [-1] * n
    groups: List[List[int]] = []
    for start in range(n):
        if label[start] == -1:
            label[start] = len(groups)
            stack = [start]
            while stack:
                photo = stack.pop()
                for other, linked in enumerate(is_similar[photo]):
                    if linked and label[other] == -1:
                        label[other] = label[start]
                        stack.append(other)
            groups.append([])
        # Photos are visited in increasing order, so each list stays sorted.
        groups[label[start]].append(start)
    return groups


# ---- variant 3: a list of similar pairs

def count_groups_from_pairs(photo_count: int, pairs: Iterable[Tuple[int, int]]) -> int:
    """Count the groups from a stream of similar pairs, without a matrix."""
    groups = PhotoGroups(photo_count)
    for a, b in pairs:
        groups.mark_similar(a, b)
    return groups.count


# ---- variant 4: similarity scores and many thresholds

def _is_number(value: object) -> bool:
    # NaN is the only number that differs from itself. math.isnan would raise OverflowError
    # for an int that is too large for a float.
    return type(value) in (int, float) and value == value


def _check_scores(scores: Sequence[Sequence[float]]) -> int:
    n = len(scores)
    for row in scores:
        if len(row) != n:
            raise ValueError("the matrix must be square")
    for i in range(n):
        for j in range(i):
            low, high = scores[i][j], scores[j][i]
            if not (_is_number(low) and _is_number(high)):
                raise ValueError(f"the score of photos {j} and {i} must be a number")
            if low != high:
                raise ValueError(f"cells ({i}, {j}) and ({j}, {i}) differ")
    return n


def group_counts_at_thresholds(
    scores: Sequence[Sequence[float]], thresholds: Sequence[float]
) -> List[int]:
    """For each threshold t, count the groups when a score >= t means similar.

    Prim's algorithm builds a maximum spanning tree in O(n^2). At threshold t,
    the tree edges with a score of at least t join the same photos as all the
    pairs with a score of at least t, so the answer is n minus their number.
    """
    n = _check_scores(scores)
    for t in thresholds:
        if not _is_number(t):
            raise ValueError("a threshold must be a number")
    if n == 0:
        return [0] * len(thresholds)

    # best[p] is the top score between photo p and any photo already in the tree.
    best = list(scores[0])
    outside = list(range(1, n))
    tree_scores: List[float] = []
    while outside:
        position = max(range(len(outside)), key=lambda k: best[outside[k]])
        outside[position], outside[-1] = outside[-1], outside[position]
        photo = outside.pop()
        tree_scores.append(best[photo])
        row = scores[photo]
        for other in outside:
            if row[other] > best[other]:
                best[other] = row[other]

    tree_scores.sort()
    # bisect_left gives the number of tree scores strictly below t.
    return [1 + bisect_left(tree_scores, t) for t in thresholds]
