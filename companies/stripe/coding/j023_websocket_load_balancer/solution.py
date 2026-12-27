"""Load balancer for long-lived notebook connections, driven by text commands."""
from __future__ import annotations

import heapq
from collections.abc import Iterable
from dataclasses import dataclass

FEWEST = "fewest"
POINTER = "pointer"

# Number of fields in each command, including the command word itself.
_FIELD_COUNT = {"CONNECT": 4, "DISCONNECT": 2, "SHUTDOWN": 2}
_ASCII_DIGITS = frozenset("0123456789")


def route_new_connections(num_servers: int, commands: Iterable[str]) -> list[str]:
    """Part 1: Return one line "connection,user,server" for each CONNECT command.

    Each connection goes to the server with the fewest connections, and the lowest
    number wins a tie. Raise ValueError for bad input and for any other command.
    """
    # With no departures, the least loaded server is simply the next one in turn.
    return route_round_robin(num_servers, commands)


def route_round_robin(num_servers: int, commands: Iterable[str]) -> list[str]:
    """Variant 1: Return one line "connection,user,server" for each CONNECT command.

    Servers 1 to num_servers take turns. Raise ValueError for bad input and for
    any command other than CONNECT.
    """
    _check_positive(num_servers, "num_servers")
    lines: list[str] = []
    for index, command in enumerate(commands):
        fields = _split(command)
        if fields[0] != "CONNECT":
            raise ValueError(f"Part 1 accepts only CONNECT: {command!r}")
        lines.append(f"{fields[1]},{fields[2]},{index % num_servers + 1}")
    return lines


def route_connections(
    num_servers: int,
    commands: Iterable[str],
    max_per_server: int | None = None,
    *,
    policy: str = FEWEST,
    restart: bool = True,
    reuse_target: bool = True,
    by_first_connect: bool = False,
) -> list[str]:
    """Return one line "connection,user,server" for each placement (Parts 2 to 5).

    max_per_server is the most active connections on one server, or None for no limit.
    policy says how a notebook without a server gets one: "fewest" or "pointer".
    restart=False means that a server never comes back after SHUTDOWN.
    reuse_target=False means that the closing server cannot take its own evicted
    connections. It has no effect when restart is False.
    by_first_connect=True places evicted connections again by the time of their
    CONNECT command. The default uses the time at which they reached the server.
    Raise ValueError for bad input.
    """
    _check_positive(num_servers, "num_servers")
    if max_per_server is not None:
        _check_positive(max_per_server, "max_per_server")
    if policy not in (FEWEST, POINTER):
        raise ValueError(f"unknown policy: {policy!r}")

    balancer = _Balancer(
        num_servers, max_per_server, policy, restart, reuse_target, by_first_connect
    )
    for command in commands:
        fields = _split(command)
        if fields[0] == "CONNECT":
            balancer.connect(fields[1], fields[2], fields[3])
        elif fields[0] == "DISCONNECT":
            balancer.disconnect(fields[1])
        else:
            balancer.shutdown(_server_number(fields[1], num_servers))
    return balancer.lines


@dataclass
class _Connection:
    name: str
    user: str
    notebook: str
    order: int  # position among accepted CONNECT commands, never changed by a move
    server: int = 0


class _Balancer:
    """All state of one simulation. Slot 0 of each per-server list is unused."""

    def __init__(
        self,
        num_servers: int,
        limit: int | None,
        policy: str,
        restart: bool,
        reuse_target: bool,
        by_first_connect: bool,
    ) -> None:
        self.lines: list[str] = []
        self._n = num_servers
        self._limit = limit
        self._policy = policy
        self._restart = restart
        self._reuse_target = reuse_target and restart
        self._by_first_connect = by_first_connect
        self._up = [False] + [True] * num_servers
        # The connections on each server, in the order in which they arrived there.
        # The size of the dict is the server's load.
        self._on_server: list[dict[str, _Connection]] = [{} for _ in range(num_servers + 1)]
        self._active: dict[str, _Connection] = {}
        # notebook -> [server, number of active connections]
        self._home: dict[str, list[int]] = {}
        self._next_order = 0
        self._pointer = 1
        # (load, server) pairs. A pair is stale when the load has changed since the push.
        # The list starts sorted, so it already is a valid heap.
        self._heap = [(0, server) for server in range(1, num_servers + 1)]

    # ---- commands ----

    def connect(self, name: str, user: str, notebook: str) -> None:
        if name in self._active:
            return
        if self._place(_Connection(name, user, notebook, self._next_order)):
            self._next_order += 1

    def disconnect(self, name: str) -> None:
        connection = self._active.get(name)
        if connection is not None:
            self._remove(connection)
            self._push(connection.server)

    def shutdown(self, server: int) -> None:
        # A server that was stopped for good is empty, so a repeat changes nothing.
        evicted = list(self._on_server[server].values())  # order of arrival here
        if self._by_first_connect:
            evicted.sort(key=lambda c: c.order)
        # Evict everyone first, so that no notebook still points at this server.
        for connection in evicted:
            self._remove(connection)
        if self._reuse_target:
            self._push(server)  # the server is empty and open again
        else:
            self._up[server] = False
        for connection in evicted:
            self._place(connection)
        if self._restart and not self._up[server]:
            self._up[server] = True
            self._push(server)

    # ---- helpers ----

    def _place(self, connection: _Connection) -> bool:
        """Put the connection on a server and log it. Return False when it does not fit."""
        home = self._home.get(connection.notebook)
        if home is not None:
            server = home[0]
            if not self._has_room(server):
                return False
            home[1] += 1
        else:
            chosen = self._fewest() if self._policy == FEWEST else self._from_pointer()
            if chosen is None:
                return False
            server = chosen
            self._home[connection.notebook] = [server, 1]
        connection.server = server
        self._active[connection.name] = connection
        self._on_server[server][connection.name] = connection
        self._push(server)
        self.lines.append(f"{connection.name},{connection.user},{server}")
        return True

    def _remove(self, connection: _Connection) -> None:
        del self._active[connection.name]
        del self._on_server[connection.server][connection.name]
        home = self._home[connection.notebook]
        home[1] -= 1
        if home[1] == 0:
            del self._home[connection.notebook]

    def _has_room(self, server: int) -> bool:
        return self._limit is None or len(self._on_server[server]) < self._limit

    def _push(self, server: int) -> None:
        """Record the current load. Call it after every change of a load."""
        if self._policy == FEWEST:
            heapq.heappush(self._heap, (len(self._on_server[server]), server))

    def _fewest(self) -> int | None:
        while self._heap:
            load, server = self._heap[0]
            if self._up[server] and load == len(self._on_server[server]):
                # If the least loaded server is full, then all of them are full.
                return server if self._has_room(server) else None
            heapq.heappop(self._heap)
        return None

    def _from_pointer(self) -> int | None:
        for step in range(self._n):
            server = (self._pointer - 1 + step) % self._n + 1
            if self._up[server] and self._has_room(server):
                self._pointer = server % self._n + 1
                return server
        return None


def _check_positive(value: int, label: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{label} must be a whole number of at least 1")


def _split(command: str) -> list[str]:
    fields = command.split(",")
    if _FIELD_COUNT.get(fields[0]) != len(fields):
        raise ValueError(f"bad command: {command!r}")
    if any(not field or field != field.strip() for field in fields):
        raise ValueError(f"empty field or extra space: {command!r}")
    return fields


def _server_number(text: str, num_servers: int) -> int:
    # The range check matters: 0 or -1 would silently read another list slot.
    if not set(text) <= _ASCII_DIGITS or text[0] == "0" or len(text) > len(str(num_servers)):
        raise ValueError(f"bad server number: {text!r}")
    server = int(text)
    if server > num_servers:
        raise ValueError(f"no such server: {text!r}")
    return server
