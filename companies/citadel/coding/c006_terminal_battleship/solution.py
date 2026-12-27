"""c006: Two-player Battleship game that runs in a terminal.

The file has three layers, and each layer knows only the one below it:

1. _Ship and _Board hold the state of one player's side.
2. Game holds the rules: phases, turns, fleet and winner.
3. The parsers, render_view, play and main form the terminal program.

Run it with: python3 solution.py
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Optional

# Marks used in the grids of a PlayerView.
EMPTY_MARK = "."
SHIP_MARK = "S"
HIT_MARK = "X"
MISS_MARK = "o"

# The board and fleet that main() uses.
DEFAULT_ROWS = 10
DEFAULT_COLS = 10
DEFAULT_FLEET: tuple[tuple[str, int], ...] = (
    ("Carrier", 5),
    ("Battleship", 4),
    ("Cruiser", 3),
    ("Submarine", 3),
    ("Destroyer", 2),
)

_ASCII_DIGITS = frozenset("0123456789")
_MAX_DIGITS = 18
_BLANK_LINES = 40


class GameError(ValueError):
    """An action that the rules reject."""


class Phase(Enum):
    SETUP = "setup"
    ACTIVE = "active"
    FINISHED = "finished"


class Orientation(Enum):
    HORIZONTAL = "H"
    VERTICAL = "V"


class Outcome(Enum):
    MISS = "miss"
    HIT = "hit"
    SUNK = "sunk"
    WIN = "win"


@dataclass(frozen=True)
class Position:
    """A cell. Row 0 is the top row and column 0 is the left column."""

    row: int
    col: int


@dataclass(frozen=True)
class AttackResult:
    """What an accepted attack did. sunk_ship is None unless a ship sank."""

    position: Position
    outcome: Outcome
    sunk_ship: Optional[str] = None


@dataclass(frozen=True)
class PlayerView:
    """What one player may see. Each grid holds one string per row."""

    player: str
    phase: Phase
    current_player: Optional[str]
    winner: Optional[str]
    own_grid: tuple[str, ...]
    target_grid: tuple[str, ...]
    sunk_opponent_ships: tuple[str, ...]


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so True would pass a plain isinstance test."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_name(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


# ---------------------------------------------------------------------------
# Layer 1: one side of the game
# ---------------------------------------------------------------------------


class _Ship:
    def __init__(self, ship_id: str, cells: Sequence[Position]) -> None:
        self.ship_id = ship_id
        self.cells = tuple(cells)
        self.hit_cells: set[Position] = set()

    def is_sunk(self) -> bool:
        # Comparing two sizes keeps an attack at expected O(1).
        return len(self.hit_cells) == len(self.cells)


class _Board:
    """Ships, occupied cells and received attacks. It knows nothing of turns."""

    def __init__(self, rows: int, cols: int, allow_touching: bool) -> None:
        self.rows = rows
        self.cols = cols
        self.allow_touching = allow_touching
        self.clear()

    def clear(self) -> None:
        self.ships: dict[str, _Ship] = {}
        self.occupancy: dict[Position, _Ship] = {}
        self.received_attacks: dict[Position, Outcome] = {}
        self.remaining_ships = 0

    def contains(self, position: object) -> bool:
        return (
            isinstance(position, Position)
            and _is_int(position.row)
            and _is_int(position.col)
            and 0 <= position.row < self.rows
            and 0 <= position.col < self.cols
        )

    def place_ship(
        self, ship_id: str, length: int, start: Position, orientation: Orientation
    ) -> None:
        if not isinstance(orientation, Orientation):
            raise GameError("The orientation must be horizontal or vertical.")
        if not self.contains(start):
            raise GameError("The ship starts outside the board.")
        d_row, d_col = (0, 1) if orientation is Orientation.HORIZONTAL else (1, 0)
        cells = [
            Position(start.row + d_row * i, start.col + d_col * i)
            for i in range(length)
        ]
        # The start is inside, so the last cell decides whether the ship fits.
        if not self.contains(cells[-1]):
            raise GameError("The ship leaves the board.")
        if any(cell in self.occupancy for cell in cells):
            raise GameError("The ship overlaps another ship.")
        if not self.allow_touching and any(
            Position(cell.row + dr, cell.col + dc) in self.occupancy
            for cell in cells
            for dr in (-1, 0, 1)
            for dc in (-1, 0, 1)
        ):
            raise GameError("The ship touches another ship.")
        # Every check passed, so the state changes only from here on.
        ship = _Ship(ship_id, cells)
        self.ships[ship_id] = ship
        for cell in cells:
            self.occupancy[cell] = ship
        self.remaining_ships += 1

    def receive_attack(self, position: Position) -> AttackResult:
        if not self.contains(position):
            raise GameError("The target is outside the board.")
        if position in self.received_attacks:
            raise GameError("That cell was already attacked.")
        ship = self.occupancy.get(position)
        if ship is None:
            result = AttackResult(position, Outcome.MISS)
        else:
            ship.hit_cells.add(position)
            if not ship.is_sunk():
                result = AttackResult(position, Outcome.HIT)
            else:
                # Repeats are rejected above, so each ship gets here once.
                self.remaining_ships -= 1
                outcome = Outcome.SUNK if self.remaining_ships else Outcome.WIN
                result = AttackResult(position, outcome, ship.ship_id)
        self.received_attacks[position] = result.outcome
        return result

    def grid(self, reveal_ships: bool) -> tuple[str, ...]:
        rows = []
        for r in range(self.rows):
            marks = []
            for c in range(self.cols):
                cell = Position(r, c)
                attack = self.received_attacks.get(cell)
                if attack is Outcome.MISS:
                    marks.append(MISS_MARK)
                elif attack is not None:
                    marks.append(HIT_MARK)
                elif reveal_ships and cell in self.occupancy:
                    marks.append(SHIP_MARK)
                else:
                    marks.append(EMPTY_MARK)
            rows.append("".join(marks))
        return tuple(rows)


# ---------------------------------------------------------------------------
# Layer 2: the rules
# ---------------------------------------------------------------------------


class Game:
    """One match between two players. Every rejected action raises GameError."""

    def __init__(
        self,
        rows: int,
        cols: int,
        fleet: Sequence[tuple[str, int]],
        players: Sequence[str] = ("Player 1", "Player 2"),
        extra_turn_on_hit: bool = False,
        allow_touching: bool = True,
    ) -> None:
        if not (_is_int(rows) and _is_int(cols) and rows >= 1 and cols >= 1):
            raise ValueError("The board needs at least one row and one column.")
        try:
            fleet = tuple((ship_id, length) for ship_id, length in fleet)
            players = tuple(players)
        except TypeError as error:
            raise ValueError("The fleet or the players have the wrong form.") from error
        if not fleet:
            raise ValueError("The fleet needs at least one ship.")
        if not all(_is_name(ship_id) for ship_id, _ in fleet):
            raise ValueError("Every ship needs a name.")
        if len({ship_id for ship_id, _ in fleet}) != len(fleet):
            raise ValueError("Ship names must be different.")
        if not all(_is_int(n) and 1 <= n <= max(rows, cols) for _, n in fleet):
            raise ValueError("Every ship length must be from 1 to the longer side.")
        if sum(length for _, length in fleet) > rows * cols:
            raise ValueError("The fleet has more cells than the board.")
        if len(players) != 2 or not all(_is_name(p) for p in players):
            raise ValueError("The game needs two named players.")
        if players[0] == players[1]:
            raise ValueError("Player names must be different.")

        self._players: tuple[str, str] = (players[0], players[1])
        self._fleet = fleet
        self._lengths = dict(fleet)
        self._extra_turn_on_hit = extra_turn_on_hit
        self._boards = {p: _Board(rows, cols, allow_touching) for p in players}
        self._ready: set[str] = set()
        self._phase = Phase.SETUP
        self._current: Optional[str] = None
        self._winner: Optional[str] = None

    # Read-only state -------------------------------------------------------

    @property
    def players(self) -> tuple[str, str]:
        """Return both player names in their original order."""
        return self._players

    @property
    def fleet(self) -> tuple[tuple[str, int], ...]:
        """Return the (ship name, length) pairs in their original order."""
        return self._fleet

    @property
    def phase(self) -> Phase:
        """Return the current phase."""
        return self._phase

    @property
    def current_player(self) -> Optional[str]:
        """Return the player who must attack next, or None outside the active phase."""
        return self._current

    @property
    def winner(self) -> Optional[str]:
        """Return the winner, or None while the game has no winner."""
        return self._winner

    # Setup -----------------------------------------------------------------

    def place_ship(
        self, player: str, ship_id: str, start: Position, orientation: Orientation
    ) -> None:
        """Place one ship of the fleet. The start is its top or left cell."""
        board = self._board_in_setup(player)
        # A name check first, because an unhashable value would break the lookup.
        if not _is_name(ship_id) or ship_id not in self._lengths:
            raise GameError("That ship is not in the fleet.")
        if ship_id in board.ships:
            raise GameError("That ship is already placed.")
        # The length comes from the fleet, so a player cannot choose it.
        board.place_ship(ship_id, self._lengths[ship_id], start, orientation)

    def clear_ships(self, player: str) -> None:
        """Remove every ship that a player who is not ready has placed."""
        self._board_in_setup(player).clear()

    def mark_ready(self, player: str) -> None:
        """Freeze the placement of a player whose whole fleet is placed."""
        board = self._board_in_setup(player)
        if len(board.ships) != len(self._fleet):
            raise GameError("The whole fleet must be placed first.")
        self._ready.add(player)

    def start(self, first_player: str) -> None:
        """Begin the active phase once both players are ready."""
        self._require_player(first_player)
        self._require_phase(Phase.SETUP)
        if len(self._ready) != 2:
            raise GameError("Both players must be ready first.")
        self._phase = Phase.ACTIVE
        self._current = first_player

    # Battle ----------------------------------------------------------------

    def attack(self, player: str, position: Position) -> AttackResult:
        """Return the result of one attack on the opponent's board."""
        self._require_player(player)
        self._require_phase(Phase.ACTIVE)
        if player != self._current:
            raise GameError("It is the other player's turn.")
        opponent = self._opponent(player)
        # The board raises before it changes anything, so the turn stays too.
        result = self._boards[opponent].receive_attack(position)
        if result.outcome is Outcome.WIN:
            self._phase = Phase.FINISHED
            self._winner = player
            self._current = None
        elif result.outcome is Outcome.MISS or not self._extra_turn_on_hit:
            self._current = opponent
        return result

    def get_view(self, player: str) -> PlayerView:
        """Return what this player may see now, as a separate immutable value."""
        self._require_player(player)
        target = self._boards[self._opponent(player)]
        sunk = tuple(
            ship_id
            for ship_id, _ in self._fleet
            if ship_id in target.ships and target.ships[ship_id].is_sunk()
        )
        return PlayerView(
            player=player,
            phase=self._phase,
            current_player=self._current,
            winner=self._winner,
            own_grid=self._boards[player].grid(reveal_ships=True),
            target_grid=target.grid(reveal_ships=False),
            sunk_opponent_ships=sunk,
        )

    # Checks ----------------------------------------------------------------

    def _opponent(self, player: str) -> str:
        first, second = self._players
        return second if player == first else first

    def _require_player(self, player: str) -> None:
        if player not in self._players:
            raise GameError("That player is not in this game.")

    def _require_phase(self, phase: Phase) -> None:
        if self._phase is not phase:
            raise GameError(f"That action is not allowed in the {self._phase.value} phase.")

    def _board_in_setup(self, player: str) -> _Board:
        self._require_player(player)
        self._require_phase(Phase.SETUP)
        if player in self._ready:
            raise GameError("The fleet is frozen because the player is ready.")
        return self._boards[player]


# ---------------------------------------------------------------------------
# Layer 3: the terminal program
# ---------------------------------------------------------------------------


def _parse_label(token: str) -> int:
    """Turn a label that counts from 1 into an index that counts from 0."""
    # str.isdigit accepts other scripts, and int accepts "+3" and "1_0".
    if not token or not set(token) <= _ASCII_DIGITS:
        raise ValueError("Rows and columns must be whole numbers.")
    # Leading zeros do not count. The cap keeps int() below its digit limit.
    digits = token.lstrip("0") or "0"
    if len(digits) > _MAX_DIGITS:
        raise ValueError("That number is too large.")
    value = int(digits)
    if value < 1:
        raise ValueError("Rows and columns start at 1.")
    return value - 1


def parse_position(text: str) -> Position:
    """Return the cell typed as "ROW COLUMN", or raise ValueError."""
    tokens = text.split()
    if len(tokens) != 2:
        raise ValueError("Type a row and a column, for example: 3 5")
    return Position(_parse_label(tokens[0]), _parse_label(tokens[1]))


def parse_placement(text: str) -> tuple[Position, Orientation]:
    """Return the start and direction typed as "ROW COLUMN H" or "ROW COLUMN V", or raise ValueError."""
    tokens = text.split()
    if len(tokens) != 3:
        raise ValueError("Type a row, a column and H or V, for example: 3 5 H")
    if tokens[2] in ("H", "h"):
        orientation = Orientation.HORIZONTAL
    elif tokens[2] in ("V", "v"):
        orientation = Orientation.VERTICAL
    else:
        raise ValueError("The direction must be H or V.")
    return Position(_parse_label(tokens[0]), _parse_label(tokens[1])), orientation


def _render_grid(grid: Sequence[str]) -> list[str]:
    cols = len(grid[0])
    row_width = len(str(len(grid)))
    col_width = len(str(cols))
    header = " ".join(str(c + 1).rjust(col_width) for c in range(cols))
    lines = [" " * row_width + " " + header]
    for r, row in enumerate(grid):
        marks = " ".join(mark.rjust(col_width) for mark in row)
        lines.append(str(r + 1).rjust(row_width) + " " + marks)
    return lines


def render_view(view: PlayerView) -> str:
    """Return printable text that shows both grids with row and column numbers from 1."""
    sunk = ", ".join(view.sunk_opponent_ships) or "none"
    lines = [f"{view.player}: your attacks"]
    lines += _render_grid(view.target_grid)
    lines += [f"Ships you sank: {sunk}", "", f"{view.player}: your fleet"]
    lines += _render_grid(view.own_grid)
    return "\n".join(lines)


class _Quit(Exception):
    """A player typed quit."""


def _ask(read_line: Callable[[str], str], prompt: str) -> str:
    text = read_line(prompt).strip()
    if text.lower() == "quit":
        raise _Quit
    return text


def _hand_over(
    read_line: Callable[[str], str],
    write: Callable[[str], None],
    news: str,
    next_player: str,
) -> None:
    # The old screen scrolls away before the other player takes the seat.
    write("\n" * _BLANK_LINES)
    write(news)
    _ask(read_line, f"Pass the screen to {next_player}, then press Enter: ")


def _set_up_fleet(
    game: Game,
    player: str,
    read_line: Callable[[str], str],
    write: Callable[[str], None],
) -> None:
    index = 0
    while index < len(game.fleet):
        ship_id, length = game.fleet[index]
        write(render_view(game.get_view(player)))
        text = _ask(
            read_line,
            f"{player}, place {ship_id} (length {length}) as ROW COLUMN H or V, "
            "or type reset or quit: ",
        )
        if text.lower() == "reset":
            game.clear_ships(player)
            index = 0
            continue
        try:
            start, orientation = parse_placement(text)
            game.place_ship(player, ship_id, start, orientation)
        except ValueError as error:  # GameError is a ValueError too
            write(f"Not accepted: {error}")
        else:
            index += 1
    game.mark_ready(player)


def _battle(
    game: Game, read_line: Callable[[str], str], write: Callable[[str], None]
) -> None:
    while game.phase is Phase.ACTIVE:
        player = game.current_player
        assert player is not None  # the active phase has a current player
        write(render_view(game.get_view(player)))
        while True:
            text = _ask(read_line, f"{player}, attack ROW COLUMN, or type quit: ")
            try:
                result = game.attack(player, parse_position(text))
                break
            except ValueError as error:
                write(f"Not accepted: {error}")
        cell = f"row {result.position.row + 1}, column {result.position.col + 1}"
        news = f"{player} attacked {cell}: {result.outcome.value.upper()}."
        if result.sunk_ship is not None:
            news += f" {result.sunk_ship} sank."
        if game.current_player in (player, None):
            write(news)
        else:
            _hand_over(read_line, write, news, game.current_player)


def play(
    game: Game,
    read_line: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> Optional[str]:
    """Return the winner after a full terminal session, or None when a player quits or the input ends."""
    if game.phase is not Phase.SETUP or any(
        SHIP_MARK in row for p in game.players for row in game.get_view(p).own_grid
    ):
        raise ValueError("play needs a new game with no ships placed.")
    first, second = game.players
    try:
        _set_up_fleet(game, first, read_line, write)
        _hand_over(read_line, write, f"{first} is ready.", second)
        _set_up_fleet(game, second, read_line, write)
        _hand_over(read_line, write, f"{second} is ready.", first)
        game.start(first)
        _battle(game, read_line, write)
    except (_Quit, EOFError):
        write("The game ended early, so nobody won.")
        return None
    write(f"{game.winner} wins.")
    return game.winner


def main() -> None:
    """Run one game with the default board and fleet on the real terminal."""
    try:
        play(Game(DEFAULT_ROWS, DEFAULT_COLS, DEFAULT_FLEET), input, print)
    except KeyboardInterrupt:
        print("\nThe game ended early, so nobody won.")


if __name__ == "__main__":
    main()
