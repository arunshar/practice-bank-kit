"""a075: Minimum cable moves to connect a network."""

from __future__ import annotations

import re
from typing import List, Optional, Sequence, Tuple

Cable = Tuple[int, int]
Move = Tuple[int, Cable]

_INTEGER = re.compile(r"-?[0-9]+")


class _DisjointSets:
    """Union-find with union by size and path halving. Nothing recurses."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.count = n  # number of separate groups

    def find(self, x: int) -> int:
        parent = self.parent
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # point x at its grandparent
            x = parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """Merge two groups. Return False when they were already one group."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        self.count -= 1
        return True


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(n: int, connections: Sequence[Cable]) -> None:
    if not _is_int(n) or n < 1:
        raise ValueError("n must be an integer of at least 1")
    for u, v in connections:
        if not _is_int(u) or not _is_int(v):
            raise ValueError("computer labels must be integers")
        # A negative label would silently index from the end of a list.
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("computer labels must be from 0 to n - 1")
        if u == v:
            raise ValueError("a cable must join two different computers")


def min_cable_moves(n: int, connections: Sequence[Cable]) -> int:
    """Return the fewest cable moves that connect all n computers.

    Return -1 when it cannot be done. Raise ValueError on invalid input.
    """
    _validate(n, connections)
    if len(connections) < n - 1:
        return -1
    groups = _DisjointSets(n)
    for u, v in connections:
        groups.union(u, v)
    return groups.count - 1


def min_cable_moves_from_text(text: str) -> int:
    """Return the answer for input written as "n m" and then m pairs "u v".

    Raise ValueError when the text does not match that format.
    """
    tokens = text.split()
    # int() alone would also accept "1_0" and non-ASCII digits.
    if not all(_INTEGER.fullmatch(token) for token in tokens):
        raise ValueError("every token must be an integer in ASCII digits")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2:
        raise ValueError("the first line must hold n and m")
    n, m = numbers[0], numbers[1]
    if m < 0 or len(numbers) != 2 + 2 * m:
        raise ValueError("the input must hold exactly m cables")
    return min_cable_moves(n, list(zip(numbers[2::2], numbers[3::2])))


def plan_cable_moves(
    n: int, connections: Sequence[Cable]
) -> Optional[List[Move]]:
    """Return a shortest list of moves that connects all n computers.

    Each move is (cable_index, (a, b)): the cable at that position in the
    input is unplugged and then joins computers a and b. Return [] when no
    move is needed and None when it cannot be done. Raise ValueError on
    invalid input.
    """
    _validate(n, connections)
    if len(connections) < n - 1:
        return None
    groups = _DisjointSets(n)
    # A cable whose ends are already linked by earlier cables is spare.
    spare = [i for i, (u, v) in enumerate(connections) if not groups.union(u, v)]
    # One representative per group. Computer 0 always lies in the first group.
    leaders = [x for x in range(n) if groups.find(x) == x]
    hub = groups.find(0)
    others = [x for x in leaders if x != hub]
    # m >= n - 1 guarantees len(spare) >= len(others), so zip drops no group.
    return [(cable, (hub, other)) for cable, other in zip(spare, others)]


def running_cable_moves(n: int, connections: Sequence[Cable]) -> List[int]:
    """Return the answer for every prefix of the cable list.

    Entry i is the fewest moves when only the first i cables exist, or -1
    when it cannot be done, so the result has len(connections) + 1 entries.
    Raise ValueError on invalid input.
    """
    _validate(n, connections)
    groups = _DisjointSets(n)
    answers = [0 if n == 1 else -1]
    for installed, (u, v) in enumerate(connections, start=1):
        groups.union(u, v)
        answers.append(groups.count - 1 if installed >= n - 1 else -1)
    return answers


if __name__ == "__main__":
    import sys

    print(min_cable_moves_from_text(sys.stdin.read()))
