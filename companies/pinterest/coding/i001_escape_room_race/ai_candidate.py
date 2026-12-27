"""Escape room race tracker.

Game keeps a doubly linked line of players per room and links the occupied
rooms together, so moves and headcounts take O(1) time and the leaderboard
takes O(k) time. GameSecondDesign keeps one ranking list for the whole race.
GameThirdDesign stores arrival stamps and ranks on demand. RaceTracker adds
named players, and RoomCounter supports headcounts only.
"""

from __future__ import annotations

import heapq
from typing import Dict, Hashable, List, Optional, Sequence


def _require_int(value: int, minimum: int, name: str) -> int:
    """Return value if it is an integer >= minimum, otherwise raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")
    return value


def _require_index(value: int, size: int, name: str) -> int:
    """Return value if 0 <= value < size, otherwise raise ValueError."""
    _require_int(value, 0, name)
    if value >= size:
        raise ValueError(f"{name} must be < {size}, got {value}")
    return value


class _PlayerNode:
    """A player's place in the line of one room."""

    __slots__ = ("player", "room", "prev", "next")

    def __init__(self, player: int) -> None:
        self.player = player
        self.room = 0
        self.prev: _PlayerNode = self
        self.next: _PlayerNode = self


class _RoomLine:
    """Players of one room in arrival order, linked to nearby occupied rooms."""

    __slots__ = ("count", "sentinel", "above", "below")

    def __init__(self) -> None:
        self.count = 0
        self.sentinel = _PlayerNode(-1)
        self.above: _RoomLine = self
        self.below: _RoomLine = self

    def append(self, node: _PlayerNode) -> None:
        """Add a player at the back of the line."""
        tail = self.sentinel.prev
        tail.next = node
        node.prev = tail
        node.next = self.sentinel
        self.sentinel.prev = node
        self.count += 1

    def remove(self, node: _PlayerNode) -> None:
        """Take a player out of the line."""
        node.prev.next = node.next
        node.next.prev = node.prev
        self.count -= 1

    def players(self) -> List[int]:
        """Return the player ids from first arrival to last arrival."""
        ids: List[int] = []
        node = self.sentinel.next
        while node is not self.sentinel:
            ids.append(node.player)
            node = node.next
        return ids


class Game:
    """Race through rooms 0 to n_rooms - 1 with an O(k) leaderboard."""

    def __init__(self, n_rooms: int, n_players: int) -> None:
        _require_int(n_rooms, 1, "n_rooms")
        _require_int(n_players, 0, "n_players")
        self._rooms = [_RoomLine() for _ in range(n_rooms)]
        self._nodes = [_PlayerNode(player) for player in range(n_players)]
        for node in self._nodes:
            self._rooms[0].append(node)
        # Sentinel of the occupied-room list; its `below` link is the leader.
        self._edge = _RoomLine()
        if n_players > 0:
            self._link_above(self._rooms[0], self._edge)

    @staticmethod
    def _link_above(room: _RoomLine, lower: _RoomLine) -> None:
        """Insert room into the occupied-room list directly above lower."""
        upper = lower.above
        room.below = lower
        room.above = upper
        lower.above = room
        upper.below = room

    @staticmethod
    def _unlink(room: _RoomLine) -> None:
        """Remove room from the occupied-room list."""
        room.above.below = room.below
        room.below.above = room.above

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player forward one room; the last room is final."""
        _require_index(playerId, len(self._nodes), "playerId")
        node = self._nodes[playerId]
        if node.room == len(self._rooms) - 1:
            return
        current = self._rooms[node.room]
        target = self._rooms[node.room + 1]
        if target.count == 0:
            self._link_above(target, current)
        current.remove(node)
        target.append(node)
        node.room += 1
        if current.count == 0:
            self._unlink(current)

    def getPeople(self, roomId: int) -> int:
        """Return the number of players currently in the room."""
        _require_index(roomId, len(self._rooms), "roomId")
        return self._rooms[roomId].count

    def getTop(self, k: int) -> List[int]:
        """Return the ids of the k best ranked players, best first."""
        _require_int(k, 0, "k")
        top: List[int] = []
        room = self._edge.below
        while room is not self._edge and len(top) < k:
            top.extend(room.players())
            room = room.below
        return top[:k]


class GameSecondDesign:
    """Race kept as one linked ranking list, where each room is one block."""

    def __init__(self, n_rooms: int, n_players: int) -> None:
        _require_int(n_rooms, 1, "n_rooms")
        _require_int(n_players, 0, "n_players")
        self._sentinel = n_players
        self._room = [0] * n_players
        self._count = [0] * n_rooms
        self._count[0] = n_players
        self._first: List[Optional[int]] = [None] * n_rooms
        if n_players > 0:
            self._first[0] = 0
        size = n_players + 1
        self._next = [(i + 1) % size for i in range(size)]
        self._prev = [(i - 1) % size for i in range(size)]

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player forward one room; the last room is final."""
        _require_index(playerId, len(self._room), "playerId")
        room = self._room[playerId]
        if room == len(self._count) - 1:
            return
        first = self._first[room]
        assert first is not None
        if first == playerId:
            has_others = self._count[room] > 1
            self._first[room] = self._next[playerId] if has_others else None
        else:
            self._move_before(playerId, first)
        if self._count[room + 1] == 0:
            self._first[room + 1] = playerId
        self._count[room] -= 1
        self._count[room + 1] += 1
        self._room[playerId] = room + 1

    def _move_before(self, player: int, other: int) -> None:
        """Relink player directly in front of other in the ranking."""
        before, after = self._prev[player], self._next[player]
        self._next[before] = after
        self._prev[after] = before
        before = self._prev[other]
        self._next[before] = player
        self._prev[player] = before
        self._next[player] = other
        self._prev[other] = player

    def getPeople(self, roomId: int) -> int:
        """Return the number of players currently in the room."""
        _require_index(roomId, len(self._count), "roomId")
        return self._count[roomId]

    def getTop(self, k: int) -> List[int]:
        """Return the ids of the k best ranked players, best first."""
        _require_int(k, 0, "k")
        top: List[int] = []
        player = self._next[self._sentinel]
        while player != self._sentinel and len(top) < k:
            top.append(player)
            player = self._next[player]
        return top


class GameThirdDesign:
    """Race with constant-time moves and a heap-based leaderboard."""

    def __init__(self, n_rooms: int, n_players: int) -> None:
        _require_int(n_rooms, 1, "n_rooms")
        _require_int(n_players, 0, "n_players")
        self._last_room = n_rooms - 1
        self._room = [0] * n_players
        self._arrival = list(range(n_players))
        self._clock = n_players
        self._count = [0] * n_rooms
        self._count[0] = n_players

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player forward one room; the last room is final."""
        _require_index(playerId, len(self._room), "playerId")
        current = self._room[playerId]
        target = min(current + 1, self._last_room)
        self._count[current] -= 1
        self._count[target] += 1
        self._room[playerId] = target
        self._arrival[playerId] = self._clock
        self._clock += 1

    def getPeople(self, roomId: int) -> int:
        """Return the number of players currently in the room."""
        _require_index(roomId, len(self._count), "roomId")
        return self._count[roomId]

    def getTop(self, k: int) -> List[int]:
        """Return the ids of the k best ranked players, best first."""
        _require_int(k, 0, "k")
        return heapq.nsmallest(
            k,
            range(len(self._room)),
            key=lambda player: (-self._room[player], self._arrival[player]),
        )


class RaceTracker:
    """Race with named players and positions 0 to last_room."""

    def __init__(self, players: Sequence[Hashable], last_room: int) -> None:
        _require_int(last_room, 0, "last_room")
        self._names: List[Hashable] = list(players)
        try:
            self._ids: Dict[Hashable, int] = {
                name: index for index, name in enumerate(self._names)
            }
        except TypeError as exc:
            raise ValueError("player names must be hashable") from exc
        if len(self._ids) != len(self._names):
            raise ValueError("player names must be distinct")
        self._last_room = last_room
        self._position = [0] * len(self._names)
        self._game = Game(last_room, len(self._names))

    def _lookup(self, player_id: Hashable) -> int:
        """Return the internal id of a player name."""
        try:
            return self._ids[player_id]
        except (KeyError, TypeError):
            raise ValueError(f"unknown player {player_id!r}") from None

    def advance(self, player_id: Hashable) -> None:
        """Move the player forward one room; last_room is final."""
        index = self._lookup(player_id)
        if self._position[index] < self._last_room:
            self._position[index] += 1
            self._game.proceedToNextRoom(index)

    def get_room(self, player_id: Hashable) -> int:
        """Return the player's current room."""
        return self._position[self._lookup(player_id)]

    def leaderboard(self, k: int) -> List[Hashable]:
        """Return the names of the k best ranked players, best first."""
        return [self._names[index] for index in self._game.getTop(k)]


class RoomCounter:
    """Moves and headcounts only."""

    def __init__(self, n_rooms: int, n_players: int) -> None:
        _require_int(n_rooms, 1, "n_rooms")
        _require_int(n_players, 0, "n_players")
        self._room = [0] * n_players
        self._count = [0] * n_rooms
        self._count[0] = n_players

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player forward one room; the last room is final."""
        _require_index(playerId, len(self._room), "playerId")
        room = self._room[playerId]
        if room + 1 < len(self._count):
            self._count[room] -= 1
            self._count[room + 1] += 1
            self._room[playerId] = room + 1

    def getPeople(self, roomId: int) -> int:
        """Return the number of players currently in the room."""
        _require_index(roomId, len(self._count), "roomId")
        return self._count[roomId]
