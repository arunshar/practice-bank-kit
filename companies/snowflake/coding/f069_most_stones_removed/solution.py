"""f069: Most stones removed with same row or column."""

from collections import defaultdict
from typing import Dict, List, Sequence, Tuple

Stone = Tuple[int, int]


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it is excluded on purpose."""
    return isinstance(value, int) and not isinstance(value, bool)


def _checked(stones: Sequence[Sequence[int]]) -> List[Stone]:
    """Copy the stones to tuples, or raise ValueError on a malformed list."""
    result: List[Stone] = []
    seen = set()
    for stone in stones:
        if not isinstance(stone, (list, tuple)) or len(stone) != 2:
            raise ValueError(f"a stone must be a pair, got {stone!r}")
        x, y = stone
        if not (_is_int(x) and _is_int(y)):
            raise ValueError(f"coordinates must be integers, got {stone!r}")
        if (x, y) in seen:
            raise ValueError(f"two stones share the point {(x, y)}")
        seen.add((x, y))
        result.append((x, y))
    return result


class _DisjointSets:
    """Union-find over 0..n-1 with union by size and path halving."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, item: int) -> int:
        parent = self.parent
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(self, a: int, b: int) -> bool:
        """Join two sets. Return True when they were separate before."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        return True


def _join_all(points: List[Stone]) -> Tuple[_DisjointSets, List[int]]:
    """Join stones that share a line, and record the merge count per prefix.

    Linking a stone to the FIRST stone of its row and of its column is enough,
    because every earlier stone of that line is already linked to the first.
    """
    sets = _DisjointSets(len(points))
    first_with_x: Dict[int, int] = {}
    first_with_y: Dict[int, int] = {}
    merges = 0
    merges_so_far: List[int] = []
    for i, (x, y) in enumerate(points):
        # setdefault returns i itself for a new line, and then union is a no-op.
        merges += sets.union(i, first_with_x.setdefault(x, i))
        merges += sets.union(i, first_with_y.setdefault(y, i))
        merges_so_far.append(merges)
    return sets, merges_so_far


def most_stones_removed(stones: Sequence[Sequence[int]]) -> int:
    """Return the largest number of stones that can be taken away.

    A stone may go only while another remaining stone has the same x or the
    same y. Raise ValueError for a malformed or repeated stone.
    """
    _, merges_so_far = _join_all(_checked(stones))
    # stones - groups == number of merges that really joined two groups
    return merges_so_far[-1] if merges_so_far else 0


def removal_order(stones: Sequence[Sequence[int]]) -> List[Stone]:
    """Return one legal removal sequence of the largest possible length.

    Each entry is an (x, y) tuple, in the order of removal. Raise ValueError
    for a malformed or repeated stone.
    """
    points = _checked(stones)
    with_x: Dict[int, List[int]] = defaultdict(list)
    with_y: Dict[int, List[int]] = defaultdict(list)
    for i, (x, y) in enumerate(points):
        with_x[x].append(i)
        with_y[y].append(i)

    visited = [False] * len(points)
    found: List[Stone] = []  # every stone except the first of its group
    for start in range(len(points)):
        if visited[start]:
            continue
        visited[start] = True
        stack = [start]
        while stack:
            x, y = points[stack.pop()]
            # pop() removes the line, so each line is scanned only once.
            for neighbor in with_x.pop(x, []) + with_y.pop(y, []):
                if not visited[neighbor]:
                    visited[neighbor] = True
                    found.append(points[neighbor])
                    stack.append(neighbor)
    # A stone is found from a partner that was found earlier. In reverse order
    # that partner is still on the grid when the stone goes.
    found.reverse()
    return found


def removals_after_each_arrival(stones: Sequence[Sequence[int]]) -> List[int]:
    """Return a list whose entry i is the answer for the first i + 1 stones.

    Raise ValueError for a malformed or repeated stone.
    """
    return _join_all(_checked(stones))[1]


def most_value_removed(
    stones: Sequence[Sequence[int]], values: Sequence[int]
) -> int:
    """Return the largest total value of stones that can be taken away.

    values[i] is the nonnegative integer value of stones[i]. Raise ValueError
    for a bad stone, a bad value or lists of different lengths.
    """
    points = _checked(stones)
    if len(values) != len(points):
        raise ValueError("stones and values must have the same length")
    for value in values:
        if not _is_int(value) or value < 0:
            raise ValueError(f"values must be nonnegative integers, got {value!r}")
    sets, _ = _join_all(points)
    cheapest: Dict[int, int] = {}
    for i, value in enumerate(values):
        root = sets.find(i)
        cheapest[root] = min(value, cheapest.get(root, value))
    return sum(values) - sum(cheapest.values())
