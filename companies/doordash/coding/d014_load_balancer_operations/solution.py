"""d014: Load balancer driven by add, remove and route commands."""

from __future__ import annotations

import sys
from bisect import bisect_left, insort
from hashlib import blake2b
from heapq import heapify, heappop, heappush
from typing import Iterable, Optional

MAX_TOKEN_LENGTH = 100
NO_SERVER = "NONE"
_POINTS_PER_SERVER = 200


def _check_characters(text: str) -> None:
    """Raise ValueError unless text is non-empty, printable ASCII with no spaces."""
    if not isinstance(text, str) or not text:
        raise ValueError("expected a non-empty string")
    if any(not "!" <= ch <= "~" for ch in text):
        raise ValueError(f"only printable ASCII without spaces is allowed: {text!r}")


def _check_token(text: str) -> None:
    """Apply the character rule and the length rule to a server id or a key."""
    _check_characters(text)
    if len(text) > MAX_TOKEN_LENGTH:
        raise ValueError(f"at most {MAX_TOKEN_LENGTH} characters are allowed")


def ascii_sum(text: str) -> int:
    """Return the sum of the ASCII codes of text.

    Raise ValueError if text is empty or holds anything other than printable,
    non-space ASCII characters.
    """
    _check_characters(text)
    return sum(map(ord, text))


class LoadBalancer:
    """One set of servers that supports both routing rules."""

    def __init__(self, advance_when_empty: bool = False) -> None:
        """Start with no servers. See RoundRobinBalancer for the flag."""
        self._turns = RoundRobinBalancer(advance_when_empty)
        self._ring = HashRingBalancer()

    def __len__(self) -> int:
        """Return the number of servers."""
        return len(self._turns)

    def add(self, server: str) -> None:
        """Register server. Raise ValueError if it is invalid or present."""
        self._turns.add(server)
        self._ring.add(server)

    def remove(self, server: str) -> None:
        """Delete server. Raise ValueError if it is not registered."""
        self._turns.remove(server)
        self._ring.remove(server)

    def next_server(self) -> Optional[str]:
        """Return the next server in round-robin order, or None if empty."""
        return self._turns.next_server()

    def server_for(self, key: str) -> Optional[str]:
        """Return the server that owns key by the hash rule, or None if empty."""
        return self._ring.server_for(key)


def run_commands(lines: Iterable[str], advance_when_empty: bool = False) -> list[str]:
    """Run a command script and return its output lines.

    The first line is the number of commands, and each later line is one command:
    ADD server, REMOVE server, RR or GET key. RR and GET each produce one line,
    which is NO_SERVER when there are no servers. Blank lines after the last
    command are ignored. Raise ValueError for any malformed script.
    """
    rows = list(lines)
    header = rows[0].strip() if rows else ""
    if not header or any(ch not in "0123456789" for ch in header):
        raise ValueError("the first line must be the number of commands")
    count = int(header)
    if count < 1:
        raise ValueError("there must be at least one command")
    commands = rows[1 : count + 1]
    if len(commands) < count or any(row.strip() for row in rows[count + 1 :]):
        raise ValueError("the number of commands does not match the first line")

    balancer = LoadBalancer(advance_when_empty)
    output: list[str] = []
    for row in commands:
        # split() also cuts at control and non-ASCII spaces, so reject those first.
        if any(not (" " <= ch <= "~" or ch in "\t\r\n") for ch in row):
            raise ValueError(f"bad command: {row!r}")
        parts = row.split()
        if parts == ["RR"]:
            output.append(balancer.next_server() or NO_SERVER)
        elif len(parts) == 2 and parts[0] == "ADD":
            balancer.add(parts[1])
        elif len(parts) == 2 and parts[0] == "REMOVE":
            balancer.remove(parts[1])
        elif len(parts) == 2 and parts[0] == "GET":
            output.append(balancer.server_for(parts[1]) or NO_SERVER)
        else:
            raise ValueError(f"bad command: {row!r}")
    return output


class HashRingBalancer:
    """Variant 1: Map keys to servers on a ring where each server has one point.

    A server sits at ascii_sum(server), and servers are ordered by
    (ascii_sum(server), server). A key belongs to the first server whose point is
    at least ascii_sum(key), or to the first server of all if there is none.
    """

    def __init__(self) -> None:
        """Start with no servers."""
        self._live: set[str] = set()
        # Sorted distinct points that have at least one live server.
        self._points: list[int] = []
        # Per point: a min-heap of ids whose top is live, and its live count.
        self._heaps: dict[int, list[str]] = {}
        self._live_at: dict[int, int] = {}

    def __len__(self) -> int:
        """Return the number of servers."""
        return len(self._live)

    def add(self, server: str) -> None:
        """Register server.

        Raise ValueError if the id is invalid or already registered.
        """
        _check_token(server)
        if server in self._live:
            raise ValueError(f"server already present: {server!r}")
        point = ascii_sum(server)
        if point not in self._heaps:
            insort(self._points, point)
            self._heaps[point] = []
            self._live_at[point] = 0
        self._live.add(server)
        self._live_at[point] += 1
        heappush(self._heaps[point], server)

    def remove(self, server: str) -> None:
        """Delete server. Raise ValueError if it is not registered."""
        if server not in self._live:
            raise ValueError(f"server not present: {server!r}")
        self._live.remove(server)
        point = ascii_sum(server)
        self._live_at[point] -= 1
        if self._live_at[point] == 0:
            del self._heaps[point], self._live_at[point]
            del self._points[bisect_left(self._points, point)]
            return
        heap = self._heaps[point]
        # Lazy deletion: buried dead ids stay until they reach the top.
        while heap[0] not in self._live:
            heappop(heap)
        if len(heap) > 2 * self._live_at[point] + 16:
            heap[:] = {s for s in heap if s in self._live}
            heapify(heap)

    def server_for(self, key: str) -> Optional[str]:
        """Return the server that owns key, or None if there are no servers.

        Raise ValueError if the key is invalid.
        """
        _check_token(key)
        if not self._points:
            return None
        index = bisect_left(self._points, ascii_sum(key))
        if index == len(self._points):
            index = 0  # Past the last point, so wrap around.
        return self._heaps[self._points[index]][0]


class RoundRobinBalancer:
    """Variant 2: Hand out servers in turn, in the order in which they were added.

    A counter p starts at 0. Each request returns the server at position
    p % (number of servers) and then raises p by one. With no servers, p changes
    only when advance_when_empty is true.
    """

    def __init__(self, advance_when_empty: bool = False) -> None:
        """Start with no servers."""
        self._advance_when_empty = advance_when_empty
        self._counter = 0
        # Slot i (from 1) holds the i-th added server, or None after a removal.
        self._slots: list[Optional[str]] = [None]
        # Fenwick tree: _tree[i] counts live slots in (i - lowbit(i), i].
        self._tree: list[int] = [0]
        self._slot_of: dict[str, int] = {}

    def __len__(self) -> int:
        """Return the number of servers."""
        return len(self._slot_of)

    def add(self, server: str) -> None:
        """Register server after all current servers.

        Raise ValueError if the id is invalid or already registered.
        """
        _check_token(server)
        if server in self._slot_of:
            raise ValueError(f"server already present: {server!r}")
        slot = len(self._slots)
        # The new node covers itself plus the ranges of its children.
        total = 1
        child = slot - 1
        stop = slot - (slot & -slot)
        while child > stop:
            total += self._tree[child]
            child -= child & -child
        self._slots.append(server)
        self._tree.append(total)
        self._slot_of[server] = slot

    def remove(self, server: str) -> None:
        """Delete server and keep the relative order of the others.

        Raise ValueError if the server is not registered.
        """
        if server not in self._slot_of:
            raise ValueError(f"server not present: {server!r}")
        slot = self._slot_of.pop(server)
        self._slots[slot] = None
        while slot < len(self._tree):
            self._tree[slot] -= 1
            slot += slot & -slot
        # Compact once most slots are dead, so memory follows the live count.
        if len(self._slots) > 2 * len(self._slot_of) + 16:
            self._compact()

    def next_server(self) -> Optional[str]:
        """Return the server whose turn it is, or None if there are no servers."""
        live = len(self._slot_of)
        if live == 0:
            if self._advance_when_empty:
                self._counter += 1
            return None
        server = self._server_at(self._counter % live)
        self._counter += 1
        return server

    def _server_at(self, index: int) -> Optional[str]:
        """Return the live server that has exactly index live servers before it."""
        slot = 0
        step = 1 << (len(self._tree) - 1).bit_length()
        while step:
            probe = slot + step
            # Skip a whole block when it ends before the wanted server.
            if probe < len(self._tree) and self._tree[probe] <= index:
                slot = probe
                index -= self._tree[probe]
            step >>= 1
        return self._slots[slot + 1]

    def _compact(self) -> None:
        """Drop dead slots. The order of live servers does not change."""
        self._slots = [None] + [s for s in self._slots if s is not None]
        # When every slot is live, each node counts exactly lowbit(i) slots.
        self._tree = [i & -i for i in range(len(self._slots))]
        self._slot_of = {s: i for i, s in enumerate(self._slots) if s is not None}


def _stable_hash(text: str) -> int:
    """Return a 64-bit hash of text that is the same in every process."""
    return int.from_bytes(blake2b(text.encode("utf-8"), digest_size=8).digest(), "big")


class ProductionBalancer:
    """Follow-up 1: Map keys to servers on a ring where each server has several points.

    Point number i of a server (from 0) sits at _stable_hash(f"{server}#{i}"). Points
    are ordered by (hash, server). A key belongs to the first point at or after
    _stable_hash(key), or to the first point of all if there is none.
    """

    def __init__(self) -> None:
        """Start with no servers."""
        self._servers: set[str] = set()
        self._ring: list[tuple[int, str]] = []

    def add(self, server: str) -> None:
        """Register server. Raise ValueError if it is invalid or present."""
        _check_token(server)
        if server in self._servers:
            raise ValueError(f"server already present: {server!r}")
        self._servers.add(server)
        self._ring.extend(
            (_stable_hash(f"{server}#{i}"), server) for i in range(_POINTS_PER_SERVER)
        )
        self._ring.sort()  # Timsort is close to linear on one long sorted run.

    def remove(self, server: str) -> None:
        """Delete server. Raise ValueError if it is not registered."""
        if server not in self._servers:
            raise ValueError(f"server not present: {server!r}")
        self._servers.remove(server)
        self._ring = [entry for entry in self._ring if entry[1] != server]

    def server_for(self, key: str) -> Optional[str]:
        """Return the server that owns key, or None if there are no servers.

        Raise ValueError if the key is invalid.
        """
        _check_token(key)
        if not self._ring:
            return None
        # (h,) sorts before every (h, server), so an equal hash counts as a hit.
        index = bisect_left(self._ring, (_stable_hash(key),))
        return self._ring[index % len(self._ring)][1]


if __name__ == "__main__":
    print("\n".join(run_commands(sys.stdin)))
