"""g135: the Babylon tile game, with undo, a full play-out and best play."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Sequence
from functools import cache
from typing import TypeVar

COLORS = "YWGB"
START = ("Y", "Y", "Y", "W", "W", "W", "G", "G", "G", "B", "B", "B")

# A stack is a string with one letter per tile, from the bottom to the top.
# Its height is the length of the string, and its top color is the last letter.
Stack = str
Move = tuple[int, int]  # (source, target): put the source stack on the target stack
Player = Callable[[tuple[Stack, ...], list[Move]], Move]
State = TypeVar("State", bound=Hashable)


def can_place(source: Stack, target: Stack) -> bool:
    """Return whether the rules allow one stack to go on top of the other."""
    return len(source) == len(target) or source[-1] == target[-1]


def _checked(stacks: Iterable[Stack]) -> tuple[Stack, ...]:
    """Return the stacks as a tuple, or raise ValueError."""
    board = tuple(stacks)
    if not board:
        raise ValueError("the board needs at least one stack")
    for stack in board:
        if not isinstance(stack, str) or not stack or not set(stack) <= set(COLORS):
            raise ValueError(f"a stack must be a non-empty string over {COLORS}, got {stack!r}")
    return board


class BabylonGame:
    """One game between player 0, who moves first, and player 1."""

    def __init__(self, stacks: Iterable[Stack] = START) -> None:
        """Set up the board. Each stack is a string of colors, bottom tile first.

        Raise ValueError for an empty board, an empty stack or an unknown color.
        """
        self._stacks = list(_checked(stacks))
        # Each record holds (source, target, source stack, target stack).
        self._history: list[tuple[int, int, Stack, Stack]] = []

    @property
    def stacks(self) -> tuple[Stack, ...]:
        """The stacks on the board, in board order."""
        return tuple(self._stacks)

    @property
    def player(self) -> int:
        """The player whose turn it is, 0 or 1."""
        return len(self._history) % 2

    def legal_moves(self) -> list[Move]:
        """Return every legal (source, target) pair of positions, in sorted order."""
        return _moves(self._stacks)

    def is_over(self) -> bool:
        """Return whether the player whose turn it is has no legal move."""
        # A move exists exactly when two stacks share a height or a top color.
        count = len(self._stacks)
        heights = {len(stack) for stack in self._stacks}
        tops = {stack[-1] for stack in self._stacks}
        return len(heights) == count and len(tops) == count

    def winner(self) -> int | None:
        """Return the player who has won, or None while the game goes on."""
        return 1 - self.player if self.is_over() else None

    def play(self, source: int, target: int) -> None:
        """Put the stack at position source on top of the stack at position target.

        The new stack stays at the place of the target. The source position
        disappears, so the stacks after it move one position to the left.
        Raise ValueError for a move that the rules do not allow, and change
        nothing in that case.
        """
        for position in (source, target):
            if isinstance(position, bool) or not isinstance(position, int):
                raise ValueError(f"a position must be an integer, got {position!r}")
            if not 0 <= position < len(self._stacks):
                raise ValueError(f"there is no stack at position {position}")
        if source == target:
            raise ValueError("a stack cannot go on top of itself")
        above, below = self._stacks[source], self._stacks[target]
        if not can_place(above, below):
            raise ValueError("the stacks differ in height and in top color")
        self._history.append((source, target, above, below))
        self._stacks[target] = below + above
        del self._stacks[source]

    def undo(self) -> None:
        """Take back the last move. Raise ValueError when there is none."""
        if not self._history:
            raise ValueError("there is no move to take back")
        source, target, above, below = self._history.pop()
        self._stacks.insert(source, above)
        self._stacks[target] = below


def _moves(stacks: Sequence[Stack]) -> list[Move]:
    places = range(len(stacks))
    return [(i, j) for i in places for j in places
            if i != j and can_place(stacks[i], stacks[j])]


def play_out(first: Player, second: Player, stacks: Iterable[Stack] = START) -> BabylonGame:
    """Return the finished game between two players.

    Each player is a function that gets the stacks and the legal moves, and
    returns one of those moves. Raise ValueError for an illegal choice.
    """
    game = BabylonGame(stacks)
    players = (first, second)
    while not game.is_over():
        source, target = players[game.player](game.stacks, game.legal_moves())
        game.play(source, target)
    return game


def mover_wins(state: State, options: Callable[[State], Iterable[State]]) -> bool:
    """Return whether the player who moves next can force a win.

    options(state) gives every state that one move can reach. A player who has
    no option loses. Every game must end, and no game may last more than 500
    moves.
    """
    known: dict[State, bool] = {}

    def wins(current: State) -> bool:
        if current not in known:
            known[current] = False
            # A plain loop uses one stack frame per move, and any(...) would use two.
            for after in options(current):
                if not wins(after):
                    known[current] = True
                    break
        return known[current]

    return wins(state)


# The rules look only at heights and top colors, and they ignore the board order.
# So a sorted tuple of (height, top) pairs is all that the search needs.
_Key = tuple[tuple[int, str], ...]


def _key(stacks: Iterable[Stack]) -> _Key:
    return tuple(sorted((len(stack), stack[-1]) for stack in stacks))


def _options(key: _Key) -> set[_Key]:
    """Return the different keys that one move can reach."""
    found = set()
    for i, (height, top) in enumerate(key):
        for j, (other_height, other_top) in enumerate(key):
            if i != j and (height == other_height or top == other_top):
                rest = [pair for k, pair in enumerate(key) if k != i and k != j]
                found.add(tuple(sorted([*rest, (height + other_height, top)])))
    return found


@cache
def _can_win(key: _Key) -> bool:
    return any(not _can_win(after) for after in _options(key))


def can_win(stacks: Iterable[Stack]) -> bool:
    """Return whether the player who moves next wins when both play perfectly.

    Raise ValueError for an invalid board.
    """
    return _can_win(_key(_checked(stacks)))


def best_move(stacks: Iterable[Stack]) -> Move | None:
    """Return the first legal move that forces a win, or None when there is none.

    Raise ValueError for an invalid board.
    """
    board = _checked(stacks)
    for source, target in _moves(board):
        game = BabylonGame(board)
        game.play(source, target)
        if not _can_win(_key(game.stacks)):
            return source, target
    return None
