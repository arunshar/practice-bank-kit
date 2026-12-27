"""u027: Earliest time all riders become connected.

Rules shared by every function here:

* A ride entry is [timestamp, rider_a, rider_b]. All fields are strings.
* A block entry is [timestamp, rider_a, rider_b, "blocked"].
* A timestamp is a non-negative whole number written with the digits 0 to 9.
  Timestamps strictly increase as numbers, so "9" comes before "10".
* Every rider named anywhere in the log counts, even one named only in a block.
* Malformed input raises ValueError.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple

NEVER = "-1"
BLOCKED = "blocked"

_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------


def _checked_time(timestamp: str, previous: int) -> int:
    """Return the timestamp as a number, or raise ValueError."""
    if not isinstance(timestamp, str) or not timestamp or not set(timestamp) <= _DIGITS:
        raise ValueError(f"timestamp must be a string of digits 0 to 9, got {timestamp!r}")
    value = int(timestamp)
    if value <= previous:
        raise ValueError(f"timestamps must strictly increase, but {timestamp!r} does not")
    return value


def _check_riders(rider_a: str, rider_b: str) -> None:
    for rider in (rider_a, rider_b):
        if not isinstance(rider, str) or not rider:
            raise ValueError(f"a rider must be a non-empty string, got {rider!r}")
    if rider_a == rider_b:
        raise ValueError(f"an entry must name two different riders, got {rider_a!r} twice")


def _checked_log(logs: Sequence[Sequence[str]], allow_blocks: bool) -> List[Tuple[str, str, str, bool]]:
    """Return (timestamp, rider_a, rider_b, is_block) for every entry."""
    checked: List[Tuple[str, str, str, bool]] = []
    previous = -1
    for entry in logs:
        # A plain string of length 3 would unpack into characters, so refuse it.
        if not isinstance(entry, (list, tuple)):
            raise ValueError(f"an entry must be a list or a tuple, got {entry!r}")
        is_block = allow_blocks and len(entry) == 4 and entry[3] == BLOCKED
        if len(entry) != 3 and not is_block:
            raise ValueError(f"malformed entry {entry!r}")
        timestamp, rider_a, rider_b = entry[:3]
        previous = _checked_time(timestamp, previous)
        _check_riders(rider_a, rider_b)
        checked.append((timestamp, rider_a, rider_b, is_block))
    return checked


# ---------------------------------------------------------------------------
# Base problem: rides only
# ---------------------------------------------------------------------------


class _RiderGroups:
    """Union-find keyed by rider name, with union by size and path compression."""

    def __init__(self) -> None:
        self.parent: Dict[str, str] = {}
        self.size: Dict[str, int] = {}
        self.count = 0  # number of groups among the riders added so far

    def add(self, rider: str) -> None:
        if rider not in self.parent:
            self.parent[rider] = rider
            self.size[rider] = 1
            self.count += 1

    def find(self, rider: str) -> str:
        root = rider
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[rider] != root:  # point the whole path at the root
            self.parent[rider], rider = root, self.parent[rider]
        return root

    def union(self, rider_a: str, rider_b: str) -> bool:
        """Join two groups. Return True when they were separate before."""
        a, b = self.find(rider_a), self.find(rider_b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        self.count -= 1
        return True


def earliest_full_connection(logs: Sequence[Sequence[str]]) -> str:
    """Return the first timestamp at which all riders in the log are connected.

    The timestamp comes back exactly as it was written in the log. Return
    NEVER when the riders do not all become connected, or when the log is empty.
    """
    rides = _checked_log(logs, allow_blocks=False)
    groups = _RiderGroups()
    # First pass: riders who only appear later still count from the start.
    for _, rider_a, rider_b, _ in rides:
        groups.add(rider_a)
        groups.add(rider_b)
    # Second pass: merge in time order and stop at the first single group.
    for timestamp, rider_a, rider_b, _ in rides:
        groups.union(rider_a, rider_b)
        if groups.count == 1:
            return timestamp
    return NEVER


class RideStream:
    """Accept rides one at a time and answer for the rides received so far."""

    def __init__(self) -> None:
        self._groups = _RiderGroups()
        self._previous = -1
        self._last_merge = NEVER

    def add_ride(self, timestamp: str, rider_a: str, rider_b: str) -> None:
        """Record one ride. A ride that raises ValueError changes nothing."""
        value = _checked_time(timestamp, self._previous)
        _check_riders(rider_a, rider_b)
        self._previous = value
        self._groups.add(rider_a)
        self._groups.add(rider_b)
        if self._groups.union(rider_a, rider_b):
            self._last_merge = timestamp

    def answer(self) -> str:
        """Return what earliest_full_connection returns for the rides so far."""
        # Before the last merge at least two groups existed, and no later ride
        # changed the groups. So one group now means the last merge finished it.
        return self._last_merge if self._groups.count == 1 else NEVER


# ---------------------------------------------------------------------------
# Follow-up: rides and blocks in one log
# ---------------------------------------------------------------------------


class _UndoableGroups:
    """Union-find over 0..n-1 with union by size and undo.

    It has no path compression, because undo must restore the exact old state.
    Union by size alone keeps every path at O(log n) steps.
    """

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.count = n
        self.merges: List[Tuple[int, int]] = []  # (kept root, attached root)

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, x: int, y: int) -> None:
        a, b = self.find(x), self.find(y)
        if a == b:
            return
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        self.count -= 1
        self.merges.append((a, b))

    def undo_to(self, mark: int) -> None:
        """Undo merges, newest first, until only the first `mark` remain."""
        while len(self.merges) > mark:
            a, b = self.merges.pop()
            self.parent[b] = b
            self.size[a] -= self.size[b]
            self.count += 1


Link = Tuple[int, int]


def _link_lifetimes(
    log: List[Tuple[str, str, str, bool]], ids: Dict[str, int], block_is_permanent: bool
) -> List[Tuple[int, int, Link]]:
    """Return (start, end, link): the link exists after entries start..end-1."""
    open_since: Dict[Link, int] = {}
    banned: Set[Link] = set()
    lifetimes: List[Tuple[int, int, Link]] = []
    for i, (_, rider_a, rider_b, is_block) in enumerate(log):
        a, b = ids[rider_a], ids[rider_b]
        link = (a, b) if a < b else (b, a)
        if is_block:
            if block_is_permanent:
                banned.add(link)
            start = open_since.pop(link, None)
            if start is not None:
                lifetimes.append((start, i, link))
        elif link not in banned:
            open_since.setdefault(link, i)  # a repeated ride adds nothing
    lifetimes.extend((start, len(log), link) for link, start in open_since.items())
    return lifetimes


def _connected_after_each_entry(
    log: List[Tuple[str, str, str, bool]], block_is_permanent: bool
) -> List[bool]:
    """For each entry, tell whether all riders are connected right after it."""
    ids: Dict[str, int] = {}
    for _, rider_a, rider_b, _ in log:
        ids.setdefault(rider_a, len(ids))
        ids.setdefault(rider_b, len(ids))

    # Segment tree over entry positions. Leaf i is node width + i. Each lifetime
    # goes on the O(log width) nodes that exactly cover it.
    width = 1
    while width < len(log):
        width *= 2
    stored: List[List[Link]] = [[] for _ in range(2 * width)]
    for start, end, link in _link_lifetimes(log, ids, block_is_permanent):
        lo, hi = start + width, end + width
        while lo < hi:
            if lo & 1:
                stored[lo].append(link)
                lo += 1
            if hi & 1:
                hi -= 1
                stored[hi].append(link)
            lo //= 2
            hi //= 2

    # Depth-first walk: join links on the way down and undo them on the way up.
    # Each stack item is (node, first leaf, leaf count, undo mark or None).
    connected = [False] * len(log)
    groups = _UndoableGroups(len(ids))
    stack: List[Tuple[int, int, int, Optional[int]]] = [(1, 0, width, None)]
    while stack:
        node, first, leaves, mark = stack.pop()
        if mark is not None:
            groups.undo_to(mark)
            continue
        if first >= len(log):
            continue  # padding leaves past the end of the log
        stack.append((node, first, leaves, len(groups.merges)))
        for a, b in stored[node]:
            groups.union(a, b)
        if groups.count == 1:
            # Deeper nodes only add links, so every entry below is connected.
            for i in range(first, min(first + leaves, len(log))):
                connected[i] = True
        elif leaves > 1:
            half = leaves // 2
            stack.append((2 * node + 1, first + half, half, None))
            stack.append((2 * node, first, half, None))
    return connected


def earliest_full_connection_with_blocks(
    logs: Sequence[Sequence[str]], block_is_permanent: bool = False
) -> str:
    """Return the first timestamp at which all riders in the log are connected.

    A block entry removes the direct link between its two riders, if there is
    one. By default a later ride between them makes a new link. With
    block_is_permanent=True, later rides between them make no link.
    Return NEVER when no such timestamp exists. A later block does not matter.
    """
    log = _checked_log(logs, allow_blocks=True)
    for entry, connected in zip(log, _connected_after_each_entry(log, block_is_permanent)):
        if connected:
            return entry[0]
    return NEVER


def start_of_lasting_connection(
    logs: Sequence[Sequence[str]], block_is_permanent: bool = False
) -> str:
    """Return the first timestamp from which all riders stay connected.

    They must be connected after that entry and after every later entry.
    Blocks work as in earliest_full_connection_with_blocks. Return NEVER when
    the riders are not all connected at the end of the log.
    """
    log = _checked_log(logs, allow_blocks=True)
    answer = NEVER
    for entry, connected in zip(log, _connected_after_each_entry(log, block_is_permanent)):
        if not connected:
            answer = NEVER
        elif answer == NEVER:
            answer = entry[0]
    return answer
