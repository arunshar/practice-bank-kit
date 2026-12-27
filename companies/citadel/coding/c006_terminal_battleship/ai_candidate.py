"""Two-player Battleship for one shared terminal.

Board tracks the ships and shots on one side, Game applies the rules, and
play() connects a Game to typed input and printed output.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

WATER = "."
SHIP = "S"
HIT = "X"
MISS = "o"

STANDARD_FLEET: tuple[tuple[str, int], ...] = (
    ("Carrier", 5),
    ("Battleship", 4),
    ("Cruiser", 3),
    ("Submarine", 3),
    ("Destroyer", 2),
)

MAX_DIGITS = 18
SCREEN_BREAK = "\n" * 40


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


def _whole_number(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _non_blank(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


@dataclass(eq=False)
class Ship:
    """One placed ship and the cells still afloat."""

    name: str
    intact: set[Position] = field(default_factory=set)


class Board:
    """The ships and received shots on one player's side."""

    def __init__(self, rows: int, cols: int, allow_touching: bool) -> None:
        self.rows = rows
        self.cols = cols
        self.allow_touching = allow_touching
        self.reset()

    def reset(self) -> None:
        """Remove every ship and shot."""
        self.ships: dict[str, Ship] = {}
        self.ship_at: dict[Position, Ship] = {}
        self.shots: set[Position] = set()
        self.sunk: list[str] = []

    def contains(self, position: object) -> bool:
        """Return True when position is a valid cell of this board."""
        return (
            isinstance(position, Position)
            and _whole_number(position.row)
            and _whole_number(position.col)
            and 0 <= position.row < self.rows
            and 0 <= position.col < self.cols
        )

    def place(
        self, name: str, length: int, start: Position, orientation: Orientation
    ) -> None:
        """Place a ship that runs right or down from start."""
        if not isinstance(orientation, Orientation):
            raise GameError("The direction must be horizontal or vertical.")
        if not self.contains(start):
            raise GameError("The ship starts outside the board.")
        if orientation is Orientation.HORIZONTAL:
            cells = [Position(start.row, start.col + i) for i in range(length)]
        else:
            cells = [Position(start.row + i, start.col) for i in range(length)]
        if not self.contains(cells[-1]):
            raise GameError("The ship does not fit on the board.")

        ship = Ship(name)
        for cell in cells:
            if cell in self.ship_at:
                raise GameError("The ship overlaps another ship.")
            if not self.allow_touching and self._touches_other(cell, ship):
                raise GameError("The ship touches another ship.")
            self.ship_at[cell] = ship
            ship.intact.add(cell)
        self.ships[name] = ship

    def _touches_other(self, cell: Position, ship: Ship) -> bool:
        return any(
            self.ship_at.get(neighbor, ship) is not ship
            for neighbor in self._neighbors(cell)
        )

    @staticmethod
    def _neighbors(cell: Position) -> Iterator[Position]:
        for row in range(cell.row - 1, cell.row + 2):
            for col in range(cell.col - 1, cell.col + 2):
                if (row, col) != (cell.row, cell.col):
                    yield Position(row, col)

    def receive(self, position: Position) -> AttackResult:
        """Record one shot and report what it did."""
        if not self.contains(position):
            raise GameError("The target is outside the board.")
        if position in self.shots:
            raise GameError("That cell was already attacked.")
        self.shots.add(position)
        ship = self.ship_at.get(position)
        if ship is None:
            return AttackResult(position, Outcome.MISS)
        ship.intact.remove(position)
        if ship.intact:
            return AttackResult(position, Outcome.HIT)
        self.sunk.append(ship.name)
        if len(self.sunk) == len(self.ships):
            return AttackResult(position, Outcome.WIN, ship.name)
        return AttackResult(position, Outcome.SUNK, ship.name)

    def _mark(self, cell: Position, show_ships: bool) -> str:
        if cell in self.shots:
            return HIT if cell in self.ship_at else MISS
        if show_ships and cell in self.ship_at:
            return SHIP
        return WATER

    def grid(self, show_ships: bool) -> tuple[str, ...]:
        """Return one string of marks per row."""
        return tuple(
            "".join(self._mark(Position(r, c), show_ships) for c in range(self.cols))
            for r in range(self.rows)
        )


class Game:
    """One match between two players. Rejected actions raise GameError."""

    def __init__(
        self,
        rows: int,
        cols: int,
        fleet: Sequence[tuple[str, int]],
        players: Sequence[str] = ("Player 1", "Player 2"),
        extra_turn_on_hit: bool = False,
        allow_touching: bool = True,
    ) -> None:
        if not (_whole_number(rows) and _whole_number(cols)) or min(rows, cols) < 1:
            raise ValueError("The board needs at least one row and one column.")
        try:
            ships = tuple((name, length) for name, length in fleet)
            names = tuple(players)
        except TypeError as error:
            raise ValueError("The fleet and the players must be sequences.") from error
        self._check_fleet(ships, rows, cols)
        if len(names) != 2 or not all(_non_blank(name) for name in names):
            raise ValueError("The game needs exactly two named players.")
        if names[0] == names[1]:
            raise ValueError("The two players need different names.")

        self._players: tuple[str, str] = (names[0], names[1])
        self._fleet = ships
        self._lengths = dict(ships)
        self._extra_turn_on_hit = extra_turn_on_hit
        self._boards = {name: Board(rows, cols, allow_touching) for name in names}
        self._ready: set[str] = set()
        self._phase = Phase.SETUP
        self._current: Optional[str] = None
        self._winner: Optional[str] = None

    @staticmethod
    def _check_fleet(fleet: tuple[tuple[str, int], ...], rows: int, cols: int) -> None:
        if not fleet:
            raise ValueError("The fleet needs at least one ship.")
        if not all(_non_blank(name) for name, _ in fleet):
            raise ValueError("Every ship needs a name.")
        if len({name for name, _ in fleet}) < len(fleet):
            raise ValueError("Ship names must be unique.")
        longest = max(rows, cols)
        if not all(_whole_number(n) and 1 <= n <= longest for _, n in fleet):
            raise ValueError(f"Ship lengths must be from 1 to {longest}.")
        if sum(length for _, length in fleet) > rows * cols:
            raise ValueError("The fleet does not fit on the board.")

    @property
    def players(self) -> tuple[str, str]:
        """Both player names in their original order."""
        return self._players

    @property
    def fleet(self) -> tuple[tuple[str, int], ...]:
        """The (ship name, length) pairs in their original order."""
        return self._fleet

    @property
    def phase(self) -> Phase:
        """The current phase."""
        return self._phase

    @property
    def current_player(self) -> Optional[str]:
        """The player who attacks next, or None outside the active phase."""
        return self._current

    @property
    def winner(self) -> Optional[str]:
        """The winner, or None while there is no winner."""
        return self._winner

    def place_ship(
        self, player: str, ship_id: str, start: Position, orientation: Orientation
    ) -> None:
        """Place one ship of the fleet with its top or left cell at start."""
        board = self._editable_board(player)
        if not isinstance(ship_id, str) or ship_id not in self._lengths:
            raise GameError("That ship is not in the fleet.")
        if ship_id in board.ships:
            raise GameError("That ship is already placed.")
        board.place(ship_id, self._lengths[ship_id], start, orientation)

    def clear_ships(self, player: str) -> None:
        """Remove all ships of a player who is not ready."""
        self._editable_board(player).reset()

    def mark_ready(self, player: str) -> None:
        """Freeze a complete fleet."""
        board = self._editable_board(player)
        if len(board.ships) < len(self._fleet):
            raise GameError("Place the whole fleet first.")
        self._ready.add(player)

    def start(self, first_player: str) -> None:
        """Start the active phase when both players are ready."""
        self._check_player(first_player)
        self._check_phase(Phase.SETUP)
        if len(self._ready) < 2:
            raise GameError("Both players must be ready.")
        self._phase = Phase.ACTIVE
        self._current = first_player

    def attack(self, player: str, position: Position) -> AttackResult:
        """Attack one cell of the opponent's board."""
        self._check_player(player)
        self._check_phase(Phase.ACTIVE)
        if player != self._current:
            raise GameError("It is not your turn.")
        opponent = self._other(player)
        result = self._boards[opponent].receive(position)
        if result.outcome is Outcome.WIN:
            self._phase = Phase.FINISHED
            self._winner = player
            self._current = None
        elif not (self._extra_turn_on_hit and result.outcome is Outcome.HIT):
            self._current = opponent
        return result

    def get_view(self, player: str) -> PlayerView:
        """Return an immutable snapshot of what player may see."""
        self._check_player(player)
        own = self._boards[player]
        target = self._boards[self._other(player)]
        return PlayerView(
            player=player,
            phase=self._phase,
            current_player=self._current,
            winner=self._winner,
            own_grid=own.grid(show_ships=True),
            target_grid=target.grid(show_ships=False),
            sunk_opponent_ships=tuple(target.sunk),
        )

    def _other(self, player: str) -> str:
        first, second = self._players
        return second if player == first else first

    def _check_player(self, player: str) -> None:
        if player not in self._players:
            raise GameError("That player is not in this game.")

    def _check_phase(self, expected: Phase) -> None:
        if self._phase is not expected:
            raise GameError(f"The game is in the {self._phase.value} phase.")

    def _editable_board(self, player: str) -> Board:
        self._check_player(player)
        self._check_phase(Phase.SETUP)
        if player in self._ready:
            raise GameError("A ready player cannot change the fleet.")
        return self._boards[player]


def _parse_index(token: str) -> int:
    """Turn a typed number that counts from 1 into an index from 0."""
    if not (token.isascii() and token.isdigit()):
        raise ValueError("Rows and columns must be whole numbers.")
    digits = token.lstrip("0")
    if not digits:
        raise ValueError("Rows and columns start at 1.")
    if len(digits) > MAX_DIGITS:
        raise ValueError("That number is too large.")
    return int(digits) - 1


def parse_position(text: str) -> Position:
    """Parse "ROW COLUMN", or raise ValueError."""
    parts = text.split()
    if len(parts) != 2:
        raise ValueError("Type a row and a column, for example: 3 5")
    return Position(_parse_index(parts[0]), _parse_index(parts[1]))


def parse_placement(text: str) -> tuple[Position, Orientation]:
    """Parse "ROW COLUMN H" or "ROW COLUMN V", or raise ValueError."""
    parts = text.split()
    if len(parts) != 3:
        raise ValueError("Type a row, a column and H or V, for example: 3 5 H")
    directions = {"H": Orientation.HORIZONTAL, "V": Orientation.VERTICAL}
    orientation = directions.get(parts[2].upper())
    if orientation is None:
        raise ValueError("The direction must be H or V.")
    return Position(_parse_index(parts[0]), _parse_index(parts[1])), orientation


def _grid_lines(grid: Sequence[str]) -> list[str]:
    label = len(str(len(grid)))
    width = len(str(len(grid[0])))
    header = " ".join(f"{c:>{width}}" for c in range(1, len(grid[0]) + 1))
    lines = [f"{'':>{label}} {header}"]
    for number, row in enumerate(grid, start=1):
        lines.append(f"{number:>{label}} " + " ".join(f"{mark:>{width}}" for mark in row))
    return lines


def render_view(view: PlayerView) -> str:
    """Return printable text with both grids of a view."""
    return "\n".join(
        [
            f"{view.player}: opponent's waters",
            *_grid_lines(view.target_grid),
            f"Sunk: {', '.join(view.sunk_opponent_ships) or 'none'}",
            "",
            f"{view.player}: your fleet",
            *_grid_lines(view.own_grid),
        ]
    )


class _QuitGame(Exception):
    """A player typed quit."""


class _Terminal:
    """Runs one game over a pair of input and output functions."""

    def __init__(
        self,
        game: Game,
        read_line: Callable[[str], str],
        write: Callable[[str], None],
    ) -> None:
        self.game = game
        self.read_line = read_line
        self.write = write

    def ask(self, prompt: str) -> str:
        answer = self.read_line(prompt).strip()
        if answer.lower() == "quit":
            raise _QuitGame
        return answer

    def hand_over(self, message: str, player: str) -> None:
        self.write(SCREEN_BREAK)
        self.write(message)
        self.ask(f"Pass the screen to {player}, then press Enter: ")

    def place_fleet(self, player: str) -> None:
        placed = 0
        while placed < len(self.game.fleet):
            name, length = self.game.fleet[placed]
            self.write(render_view(self.game.get_view(player)))
            answer = self.ask(f"{player}, place {name} (length {length}), ROW COLUMN H|V: ")
            if answer.lower() == "reset":
                self.game.clear_ships(player)
                placed = 0
                continue
            try:
                start, orientation = parse_placement(answer)
                self.game.place_ship(player, name, start, orientation)
                placed += 1
            except ValueError as error:
                self.write(f"Try again: {error}")
        self.game.mark_ready(player)

    def take_turn(self, player: str) -> None:
        self.write(render_view(self.game.get_view(player)))
        while True:
            answer = self.ask(f"{player}, attack ROW COLUMN: ")
            try:
                result = self.game.attack(player, parse_position(answer))
                break
            except ValueError as error:
                self.write(f"Try again: {error}")
        message = f"{player}: {result.outcome.value.upper()}"
        if result.sunk_ship:
            message += f" ({result.sunk_ship})"
        upcoming = self.game.current_player
        if upcoming is None or upcoming == player:
            self.write(message)
        else:
            self.hand_over(message, upcoming)

    def run(self) -> Optional[str]:
        first, second = self.game.players
        self.place_fleet(first)
        self.hand_over(f"{first} is ready.", second)
        self.place_fleet(second)
        self.hand_over(f"{second} is ready.", first)
        self.game.start(first)
        while self.game.current_player is not None:
            self.take_turn(self.game.current_player)
        self.write(f"{self.game.winner} wins.")
        return self.game.winner


def play(
    game: Game,
    read_line: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> Optional[str]:
    """Play a new game to the end. Return the winner, or None if it stops early."""
    untouched = all(
        SHIP not in row for name in game.players for row in game.get_view(name).own_grid
    )
    if game.phase is not Phase.SETUP or not untouched:
        raise ValueError("play needs a new game with no ships placed.")
    try:
        return _Terminal(game, read_line, write).run()
    except (_QuitGame, EOFError):
        write("The game stopped before anyone won.")
        return None


def main() -> None:
    """Play the standard 10 by 10 game on the real terminal."""
    try:
        play(Game(10, 10, STANDARD_FLEET), input, print)
    except KeyboardInterrupt:
        print("\nThe game stopped before anyone won.")


if __name__ == "__main__":
    main()
