"""Load balancer with round-robin and consistent-hash routing.

LoadBalancer combines two independent structures over the same servers:

* RoundRobinBalancer finds the k-th live server with a Fenwick tree in O(log n).
* HashRingBalancer finds the owner of a key with one binary search.

ProductionBalancer is a separate ring with virtual nodes and a 64-bit hash.
"""

from __future__ import annotations

import sys
from bisect import bisect_left, insort
from hashlib import blake2b
from heapq import heapify, heappop, heappush
from typing import Iterable, Optional

MAX_TOKEN_LENGTH = 100
NO_SERVER = "NONE"
VIRTUAL_NODES = 200


def _validate_characters(text: str) -> None:
    """Raise ValueError unless text is non-empty printable ASCII without spaces."""
    if not isinstance(text, str) or not text:
        raise ValueError("expected a non-empty string")
    if any(not "!" <= ch <= "~" for ch in text):
        raise ValueError(f"only printable ASCII without spaces is allowed: {text!r}")


def _validate_token(text: str) -> None:
    """Check a server id or a key: legal characters and at most 100 of them."""
    _validate_characters(text)
    if len(text) > MAX_TOKEN_LENGTH:
        raise ValueError(f"at most {MAX_TOKEN_LENGTH} characters are allowed")


def ascii_sum(text: str) -> int:
    """Return the sum of the ASCII codes of text."""
    _validate_characters(text)
    return sum(map(ord, text))


class RoundRobinBalancer:
    """Hands out servers in turn, in the order in which they were added."""

    def __init__(self, advance_when_empty: bool = False) -> None:
        self._advance_when_empty = advance_when_empty
        self._counter = 0
        self._slots: list[Optional[str]] = [None]  # 1-based; None marks a removed slot
        self._tree: list[int] = [0]  # Fenwick tree over live slots
        self._slot_of: dict[str, int] = {}

    def __len__(self) -> int:
        return len(self._slot_of)

    def add(self, server: str) -> None:
        """Register server after all current servers."""
        _validate_token(server)
        if server in self._slot_of:
            raise ValueError(f"server already present: {server!r}")
        slot = len(self._slots)
        count = 1
        child = slot - 1
        lower = slot - (slot & -slot)
        while child > lower:
            count += self._tree[child]
            child -= child & -child
        self._slots.append(server)
        self._tree.append(count)
        self._slot_of[server] = slot

    def remove(self, server: str) -> None:
        """Delete server and keep the relative order of the others."""
        if server not in self._slot_of:
            raise ValueError(f"server not present: {server!r}")
        slot = self._slot_of.pop(server)
        self._slots[slot] = None
        while slot < len(self._tree):
            self._tree[slot] -= 1
            slot += slot & -slot
        if self._slot_of:
            self._counter %= len(self._slot_of)
        if len(self._slots) > 2 * len(self._slot_of) + 16:
            self._rebuild()

    def next_server(self) -> Optional[str]:
        """Return the server whose turn it is, or None if there are no servers."""
        live = len(self._slot_of)
        if live == 0:
            if self._advance_when_empty:
                self._counter += 1
            return None
        server = self._kth_live(self._counter % live)
        self._counter += 1
        return server

    def _kth_live(self, k: int) -> Optional[str]:
        """Return the live server that has exactly k live servers before it."""
        slot = 0
        step = 1 << len(self._tree).bit_length()
        while step:
            probe = slot + step
            if probe < len(self._tree) and self._tree[probe] <= k:
                slot = probe
                k -= self._tree[probe]
            step >>= 1
        return self._slots[slot + 1]

    def _rebuild(self) -> None:
        """Drop removed slots so that memory follows the live count."""
        self._slots = [None] + [s for s in self._slots if s is not None]
        self._tree = [i & -i for i in range(len(self._slots))]
        self._slot_of = {s: i for i, s in enumerate(self._slots) if s is not None}


class HashRingBalancer:
    """Maps keys to servers on a ring with one point per server.

    Servers that share a point are kept in a min-heap with lazy deletion, so the
    smallest id at a point is always at the top of its heap.
    """

    def __init__(self) -> None:
        self._servers: set[str] = set()
        self._points: list[int] = []  # sorted distinct points in use
        self._heaps: dict[int, list[str]] = {}
        self._live_at: dict[int, int] = {}

    def __len__(self) -> int:
        return len(self._servers)

    def add(self, server: str) -> None:
        """Register server on the ring."""
        _validate_token(server)
        if server in self._servers:
            raise ValueError(f"server already present: {server!r}")
        point = ascii_sum(server)
        if point not in self._heaps:
            insort(self._points, point)
            self._heaps[point] = []
            self._live_at[point] = 0
        self._servers.add(server)
        self._live_at[point] += 1
        heappush(self._heaps[point], server)

    def remove(self, server: str) -> None:
        """Delete server from the ring."""
        if server not in self._servers:
            raise ValueError(f"server not present: {server!r}")
        self._servers.remove(server)
        point = ascii_sum(server)
        self._live_at[point] -= 1
        if self._live_at[point] == 0:
            del self._heaps[point], self._live_at[point]
            del self._points[bisect_left(self._points, point)]
            return
        heap = self._heaps[point]
        if heap[0] not in self._servers:
            heappop(heap)
        if len(heap) > 2 * self._live_at[point] + 16:
            heap[:] = {s for s in heap if s in self._servers}
            heapify(heap)

    def server_for(self, key: str) -> Optional[str]:
        """Return the server that owns key, or None if there are no servers."""
        _validate_token(key)
        if not self._points:
            return None
        index = bisect_left(self._points, ascii_sum(key)) % len(self._points)
        return self._heaps[self._points[index]][0]


class LoadBalancer:
    """One set of servers that supports both routing rules."""

    def __init__(self, advance_when_empty: bool = False) -> None:
        self._round_robin = RoundRobinBalancer(advance_when_empty)
        self._ring = HashRingBalancer()

    def __len__(self) -> int:
        return len(self._round_robin)

    def add(self, server: str) -> None:
        """Register server. Raise ValueError if it is invalid or present."""
        self._round_robin.add(server)
        self._ring.add(server)

    def remove(self, server: str) -> None:
        """Delete server. Raise ValueError if it is not registered."""
        self._round_robin.remove(server)
        self._ring.remove(server)

    def next_server(self) -> Optional[str]:
        """Return the next server in round-robin order, or None if empty."""
        return self._round_robin.next_server()

    def server_for(self, key: str) -> Optional[str]:
        """Return the server that owns key by the hash rule, or None if empty."""
        return self._ring.server_for(key)


def run_commands(lines: Iterable[str], advance_when_empty: bool = False) -> list[str]:
    """Run a command script and return the lines that RR and GET print.

    Raise ValueError for any malformed script.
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
        if any(not (" " <= ch <= "~" or ch in "\t\r\n") for ch in row):
            raise ValueError(f"bad command: {row!r}")
        parts = row.split()
        command = parts[0] if parts else ""
        if command == "RR" and len(parts) == 1:
            output.append(balancer.next_server() or NO_SERVER)
        elif command == "GET" and len(parts) == 2:
            output.append(balancer.server_for(parts[1]) or NO_SERVER)
        elif command == "ADD" and len(parts) == 2:
            balancer.add(parts[1])
        elif command == "REMOVE" and len(parts) == 2:
            balancer.remove(parts[1])
        else:
            raise ValueError(f"bad command: {row!r}")
    return output


def _hash64(text: str) -> int:
    """Return a 64-bit hash of text that is the same in every process."""
    return int.from_bytes(blake2b(text.encode("utf-8"), digest_size=8).digest(), "big")


class ProductionBalancer:
    """Consistent hashing with virtual nodes.

    Each server owns VIRTUAL_NODES points on a 64-bit ring, which evens out the
    share of keys per server. A membership change moves only the affected keys.
    """

    def __init__(self) -> None:
        self._servers: set[str] = set()
        self._ring: list[tuple[int, str]] = []

    def add(self, server: str) -> None:
        """Register server and place its virtual nodes on the ring."""
        _validate_token(server)
        if server in self._servers:
            raise ValueError(f"server already present: {server!r}")
        self._servers.add(server)
        self._ring.extend((_hash64(f"{server}{i}"), server) for i in range(VIRTUAL_NODES))
        self._ring.sort()

    def remove(self, server: str) -> None:
        """Delete server and all of its virtual nodes."""
        if server not in self._servers:
            raise ValueError(f"server not present: {server!r}")
        self._servers.remove(server)
        self._ring = [entry for entry in self._ring if entry[1] != server]

    def server_for(self, key: str) -> Optional[str]:
        """Return the server that owns key, or None if there are no servers."""
        _validate_token(key)
        if not self._ring:
            return None
        index = bisect_left(self._ring, (_hash64(key),)) % len(self._ring)
        return self._ring[index][1]


if __name__ == "__main__":
    print("\n".join(run_commands(sys.stdin)))
