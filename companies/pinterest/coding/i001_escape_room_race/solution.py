"""Escape room race: room headcounts and a leaderboard."""

from heapq import nsmallest
from typing import Dict, Hashable, List, Optional, Sequence


def _check_count(value: int, low: int, name: str) -> int:
    """Return value when it is an integer of at least low, else raise ValueError."""
    if not isinstance(value, int) or isinstance(value, bool) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}, got {value!r}")
    return value


def _check_index(value: int, size: int, name: str) -> int:
    """Return value when 0 <= value < size, else raise ValueError.

    The check matters because a negative index would read from the list's end.
    """
    if _check_count(value, 0, name) >= size:
        raise ValueError(f"{name} must be below {size}, got {value}")
    return value


# ---------------------------------------------------------------------------
# Base problem, and the onsite variant where N counts occupied rooms
# ---------------------------------------------------------------------------

class _Node:
    """One player's place in the line of the room that the player is in."""

    __slots__ = ("player", "room", "prev", "next")

    def __init__(self, player: int) -> None:
        self.player = player
        self.room = 0
        # A fresh node points at itself. A sentinel stays this way when empty.
        self.prev: "_Node" = self
        self.next: "_Node" = self


class _Room:
    """A line of players in arrival order, plus links to nearby occupied rooms.

    All state is set in __init__, so two rooms never share a list.
    """

    __slots__ = ("count", "end", "above", "below")

    def __init__(self) -> None:
        self.count = 0
        self.end = _Node(-1)  # circular sentinel: end.next is first, end.prev is last
        self.above: "_Room" = self  # next occupied room with a higher number
        self.below: "_Room" = self  # next occupied room with a lower number

    def append(self, node: _Node) -> None:
        last = self.end.prev
        last.next = node
        node.prev = last
        node.next = self.end
        self.end.prev = node
        self.count += 1

    def remove(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev
        self.count -= 1


class Game:
    """Track a race through rooms 0 to n_rooms - 1. All players start in room 0."""

    def __init__(self, n_rooms: int, n_players: int) -> None:
        """Set up the race. Raise ValueError for no rooms or a negative player count."""
        _check_count(n_rooms, 1, "n_rooms")
        _check_count(n_players, 0, "n_players")
        self._rooms = [_Room() for _ in range(n_rooms)]
        self._nodes = [_Node(player) for player in range(n_players)]
        for node in self._nodes:
            self._rooms[0].append(node)
        # Circular list of occupied rooms. _edge.below is the leading room.
        self._edge = _Room()
        if n_players:
            self._link_above(self._rooms[0], self._edge)

    @staticmethod
    def _link_above(room: _Room, lower: _Room) -> None:
        """Insert room into the occupied list directly above lower."""
        higher = lower.above
        room.below, room.above = lower, higher
        lower.above = room
        higher.below = room

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player up one room. Change nothing in the last room.

        Raise ValueError for an unknown player.
        """
        node = self._nodes[_check_index(playerId, len(self._nodes), "playerId")]
        if node.room == len(self._rooms) - 1:
            return
        old, new = self._rooms[node.room], self._rooms[node.room + 1]
        if new.count == 0:
            # old is still occupied and no room number lies between the two,
            # so the new room belongs directly above old.
            self._link_above(new, old)
        old.remove(node)
        new.append(node)
        node.room += 1
        if old.count == 0:
            old.above.below = old.below
            old.below.above = old.above

    def getPeople(self, roomId: int) -> int:
        """Return the number of players in the room now.

        Raise ValueError for a room outside the game.
        """
        return self._rooms[_check_index(roomId, len(self._rooms), "roomId")].count

    def getTop(self, k: int) -> List[int]:
        """Return the ids of the k best players, best first.

        A higher room ranks first, then the earlier arrival in that room.
        Return every player when k is larger than the field.
        Raise ValueError for a negative k.
        """
        _check_count(k, 0, "k")
        top: List[int] = []
        room = self._edge.below
        while room is not self._edge and len(top) < k:
            node = room.end.next
            while node is not room.end and len(top) < k:
                top.append(node.player)
                node = node.next
            room = room.below
        return top


# ---------------------------------------------------------------------------
# Same task, one ranking line for the whole game
# ---------------------------------------------------------------------------

class GameSecondDesign:
    """Same public behavior as Game, kept as a second design to compare."""

    # The full ranking is one linked list, best player first. Each room is one
    # unbroken block of that list, so the end of room r + 1 touches the start
    # of room r. A move therefore puts the player directly before the first
    # player of the room being left.

    def __init__(self, n_rooms: int, n_players: int) -> None:
        """Set up the race. Raise ValueError for no rooms or a negative player count."""
        _check_count(n_rooms, 1, "n_rooms")
        _check_count(n_players, 0, "n_players")
        self._n = n_players
        self._room = [0] * n_players
        self._count = [0] * n_rooms
        self._count[0] = n_players
        self._first: List[Optional[int]] = [None] * n_rooms
        if n_players:
            self._first[0] = 0
        # Position n_players is the sentinel of a circular list.
        size = n_players + 1
        self._next = [(i + 1) % size for i in range(size)]
        self._prev = [(i - 1) % size for i in range(size)]

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player up one room. Change nothing in the last room.

        Raise ValueError for an unknown player.
        """
        p = _check_index(playerId, self._n, "playerId")
        room = self._room[p]
        if room == len(self._count) - 1:
            return
        first = self._first[room]
        assert first is not None  # p is in this room
        if first == p:
            # p already stands at the border, so only the border moves.
            self._first[room] = self._next[p] if self._count[room] > 1 else None
        else:
            before, after = self._prev[p], self._next[p]
            self._next[before], self._prev[after] = after, before
            before = self._prev[first]
            self._next[before], self._prev[p] = p, before
            self._next[p], self._prev[first] = first, p
        if self._count[room + 1] == 0:
            self._first[room + 1] = p
        self._count[room] -= 1
        self._count[room + 1] += 1
        self._room[p] = room + 1

    def getPeople(self, roomId: int) -> int:
        """Return the number of players in the room now.

        Raise ValueError for a room outside the game.
        """
        return self._count[_check_index(roomId, len(self._count), "roomId")]

    def getTop(self, k: int) -> List[int]:
        """Return the ids of the k best players, best first.

        Raise ValueError for a negative k.
        """
        _check_count(k, 0, "k")
        top: List[int] = []
        p = self._next[self._n]
        while p != self._n and len(top) < k:
            top.append(p)
            p = self._next[p]
        return top


# ---------------------------------------------------------------------------
# Same task, cheap write and expensive leaderboard
# ---------------------------------------------------------------------------

class GameThirdDesign:
    """Same public behavior as Game, kept as a third design to compare."""

    # A move only stores the room and an arrival stamp. getTop ranks everyone.

    def __init__(self, n_rooms: int, n_players: int) -> None:
        """Set up the race. Raise ValueError for no rooms or a negative player count."""
        _check_count(n_rooms, 1, "n_rooms")
        _check_count(n_players, 0, "n_players")
        self._room = [0] * n_players
        self._stamp = list(range(n_players))  # start order in room 0
        self._clock = n_players
        self._count = [0] * n_rooms
        self._count[0] = n_players

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player up one room. Change nothing in the last room.

        Raise ValueError for an unknown player.
        """
        p = _check_index(playerId, len(self._room), "playerId")
        room = self._room[p]
        if room == len(self._count) - 1:
            return
        self._count[room] -= 1
        self._count[room + 1] += 1
        self._room[p] = room + 1
        self._stamp[p] = self._clock
        self._clock += 1

    def getPeople(self, roomId: int) -> int:
        """Return the number of players in the room now.

        Raise ValueError for a room outside the game.
        """
        return self._count[_check_index(roomId, len(self._count), "roomId")]

    def getTop(self, k: int) -> List[int]:
        """Return the ids of the k best players, best first.

        Raise ValueError for a negative k.
        """
        _check_count(k, 0, "k")
        return nsmallest(
            k, range(len(self._room)), key=lambda p: (-self._room[p], self._stamp[p])
        )


# ---------------------------------------------------------------------------
# Variant 1: the new grad interface
# ---------------------------------------------------------------------------

class RaceTracker:
    """Track named players through rooms 0 to last_room inclusive."""

    def __init__(self, players: Sequence[Hashable], last_room: int) -> None:
        """Put all players in room 0, ranked in the given order.

        Raise ValueError for a repeated or unhashable name, or a negative last_room.
        """
        _check_count(last_room, 0, "last_room")
        self._names = list(players)
        try:
            self._ids: Dict[Hashable, int] = {n: i for i, n in enumerate(self._names)}
        except TypeError as exc:  # for example a list used as a name
            raise ValueError("player names must be hashable") from exc
        if len(self._ids) != len(self._names):
            raise ValueError("player names must be distinct")
        self._rooms = [0] * len(self._names)
        self._last_room = last_room
        self._game = Game(last_room + 1, len(self._names))

    def _id(self, player_id: Hashable) -> int:
        try:
            return self._ids[player_id]
        except (KeyError, TypeError):  # TypeError means an unhashable id
            raise ValueError(f"unknown player {player_id!r}") from None

    def advance(self, player_id: Hashable) -> None:
        """Move the player up one room. Change nothing in last_room.

        Raise ValueError for an unknown player.
        """
        p = self._id(player_id)
        if self._rooms[p] < self._last_room:
            self._rooms[p] += 1
            self._game.proceedToNextRoom(p)

    def get_room(self, player_id: Hashable) -> int:
        """Return the player's current room. Raise ValueError for an unknown player."""
        return self._rooms[self._id(player_id)]

    def leaderboard(self, k: int) -> List[Hashable]:
        """Return the names of the k best players, best first.

        Raise ValueError for a negative k.
        """
        return [self._names[p] for p in self._game.getTop(k)]


# ---------------------------------------------------------------------------
# Variant 3: moves and headcounts only
# ---------------------------------------------------------------------------

class RoomCounter:
    """Track headcounts only. All players start in room 0."""

    def __init__(self, n_rooms: int, n_players: int) -> None:
        """Set up the race. Raise ValueError for no rooms or a negative player count."""
        _check_count(n_rooms, 1, "n_rooms")
        _check_count(n_players, 0, "n_players")
        self._room = [0] * n_players
        self._count = [0] * n_rooms
        self._count[0] = n_players

    def proceedToNextRoom(self, playerId: int) -> None:
        """Move the player up one room. Change nothing in the last room.

        Raise ValueError for an unknown player.
        """
        p = _check_index(playerId, len(self._room), "playerId")
        room = self._room[p]
        if room < len(self._count) - 1:
            self._count[room] -= 1
            self._count[room + 1] += 1
            self._room[p] = room + 1

    def getPeople(self, roomId: int) -> int:
        """Return the number of players in the room now.

        Raise ValueError for a room outside the game.
        """
        return self._count[_check_index(roomId, len(self._count), "roomId")]
