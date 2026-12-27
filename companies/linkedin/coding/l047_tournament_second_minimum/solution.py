"""l047: Second smallest value in a tournament tree."""

from __future__ import annotations

import heapq
from typing import List, Optional, Sequence, Tuple


class TreeNode:
    """One tree node with an integer `val` and optional `left` and `right` children."""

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


def _match(node: TreeNode) -> Optional[Tuple[TreeNode, TreeNode]]:
    """Return (winner, loser) for an inner node, or None for a leaf.

    On a tie the left child counts as the winner. Raise ValueError when the
    node breaks the tournament rule.
    """
    left, right = node.left, node.right
    if left is None and right is None:
        return None
    if left is None or right is None:
        raise ValueError("an inner node must have two children")
    winner, loser = (left, right) if left.val <= right.val else (right, left)
    if node.val != winner.val:
        raise ValueError("an inner node must hold the smaller child value")
    return winner, loser


def _check_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def second_minimum(root: Optional[TreeNode]) -> int:
    """Return the second smallest leaf value, counting equal leaves separately.

    Return -1 when the tree has fewer than two leaves. Raise ValueError when a
    node that is examined has one child or does not hold the smaller child value.
    """
    if root is None:
        return -1
    best: Optional[int] = None
    match = _match(root)
    while match is not None:
        winner, loser = match
        # Everything below the loser is at least loser.val, so one read covers
        # that whole subtree.
        if best is None or loser.val < best:
            best = loser.val
        match = _match(winner)
    return -1 if best is None else best


def second_distinct_minimum(root: Optional[TreeNode]) -> Optional[int]:
    """Return the smallest leaf value that is strictly larger than the minimum.

    Return None when no such value exists. Raise ValueError when a node that is
    examined has one child or does not hold the smaller child value.
    """
    if root is None:
        return None
    minimum = root.val
    best: Optional[int] = None
    stack = [root]
    while stack:
        node = stack.pop()
        if node.val > minimum:
            # node.val is the smallest value in this subtree, so stop here.
            if best is None or node.val < best:
                best = node.val
            continue
        match = _match(node)
        if match is not None:
            stack.extend(match)
    return best


def two_smallest(values: Sequence[int]) -> Tuple[int, int]:
    """Return (smallest, second smallest), counting equal values separately.

    Raise ValueError for fewer than two values or for an entry that is not an
    integer.
    """
    if len(values) < 2:
        raise ValueError("at least two values are needed")
    for value in values:
        _check_int(value, "each value")

    # Each player is (value, values it has beaten so far).
    players: List[Tuple[int, List[int]]] = [(value, []) for value in values]
    while len(players) > 1:
        next_round: List[Tuple[int, List[int]]] = []
        for i in range(0, len(players) - 1, 2):
            first, second = players[i], players[i + 1]
            if second[0] < first[0]:
                first, second = second, first
            first[1].append(second[0])
            next_round.append(first)
        if len(players) % 2 == 1:
            next_round.append(players[-1])  # the odd player skips this round
        players = next_round

    smallest, beaten = players[0]
    runner_up = beaten[0]
    for value in beaten[1:]:
        if value < runner_up:
            runner_up = value
    return smallest, runner_up


def k_smallest(root: Optional[TreeNode], k: int) -> List[int]:
    """Return the k smallest leaf values in ascending order, keeping repeats.

    Raise ValueError when k is not an integer from 1 to the number of leaves,
    or when a node that is examined breaks the rules of the tree.
    """
    _check_int(k, "k")
    if k < 1:
        raise ValueError("k must be at least 1")

    # The heap holds disjoint subtrees that contain every leaf not yet reported.
    # The unique ticket stops Python from comparing two nodes on a tie.
    heap: List[Tuple[int, int, TreeNode]] = []
    ticket = 0
    if root is not None:
        heap.append((root.val, ticket, root))
    result: List[int] = []
    while len(result) < k:
        if not heap:
            raise ValueError("k is larger than the number of leaves")
        value, _, node = heapq.heappop(heap)
        result.append(value)
        if len(result) == k:
            break
        # Remove the winning leaf and keep every subtree that lost to it.
        match = _match(node)
        while match is not None:
            winner, loser = match
            ticket += 1
            heapq.heappush(heap, (loser.val, ticket, loser))
            match = _match(winner)
    return result


class TournamentTree:
    """A list of integers that supports replacements and second-minimum queries.

    Raise ValueError when the list is empty or holds an entry that is not an
    integer.
    """

    def __init__(self, values: Sequence[int]) -> None:
        if len(values) == 0:
            raise ValueError("at least one value is needed")
        for value in values:
            _check_int(value, "each value")
        self._n = len(values)
        # Slot 0 is unused. Slots n to 2n - 1 hold the values. Slot i below n
        # holds the smaller of slots 2i and 2i + 1, and slot 1 is the root.
        self._slots: List[int] = [0] * self._n + list(values)
        for i in range(self._n - 1, 0, -1):
            self._slots[i] = min(self._slots[2 * i], self._slots[2 * i + 1])

    def replace(self, index: int, value: int) -> None:
        """Set the entry at `index` (0-based) to `value`.

        Raise ValueError when the index is not an integer from 0 to n - 1 or
        when the value is not an integer.
        """
        _check_int(index, "index")
        _check_int(value, "value")
        if not 0 <= index < self._n:
            raise ValueError(f"index must be from 0 to {self._n - 1}, got {index}")
        i = self._n + index
        self._slots[i] = value
        i //= 2
        while i >= 1:
            self._slots[i] = min(self._slots[2 * i], self._slots[2 * i + 1])
            i //= 2

    def second_minimum(self) -> int:
        """Return the second smallest current value, counting equal values separately.

        Return -1 when only one value is held.
        """
        slots = self._slots
        best: Optional[int] = None
        i = 1
        while i < self._n:
            winner, loser = 2 * i, 2 * i + 1
            if slots[loser] < slots[winner]:
                winner, loser = loser, winner
            if best is None or slots[loser] < best:
                best = slots[loser]
            i = winner
        return -1 if best is None else best
