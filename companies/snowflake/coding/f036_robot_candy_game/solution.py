"""Robot candy game: the game state, a text view of it, and two planning variants."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Optional, Sequence

Cell = tuple[int, int]

ROBOT = "R"
CANDY = "C"
WALL = "#"
EMPTY = "."

# The order of the keys is the order that breaks ties between equal routes.
DIRECTIONS: dict[str, Cell] = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

MAX_EXACT_CANDIES = 12


class CandyGame:
    """One game on a rows x cols grid.

    Cells are (row, column) pairs counted from 0 at the top left.
    Raise ValueError when a size is below 1, when a cell is outside the grid,
    or when two things (robot, candy, wall) share a cell at the start.
    """

    def __init__(
        self,
        rows: int,
        cols: int,
        robot: Cell,
        candies: Iterable[Cell],
        walls: Iterable[Cell] = (),
    ) -> None:
        if rows < 1 or cols < 1:
            raise ValueError("the grid needs at least one row and one column")
        self._rows = rows
        self._cols = cols
        candy_list = list(candies)
        wall_list = list(walls)
        used: set[Cell] = set()
        for cell in [robot, *candy_list, *wall_list]:
            # A negative index must fail here, before it can wrap around a list.
            if not self._inside(cell):
                raise ValueError(f"cell {cell} is outside the grid")
            if cell in used:
                raise ValueError(f"cell {cell} is used twice")
            used.add(cell)
        self._robot = robot
        self._candies = set(candy_list)
        self._walls = frozenset(wall_list)
        self._score = 0
        self._moves = 0

    def _inside(self, cell: Cell) -> bool:
        row, col = cell
        return 0 <= row < self._rows and 0 <= col < self._cols

    def _neighbor(self, cell: Cell, direction: str) -> Optional[Cell]:
        """Return the cell one step away, or None when the edge or a wall blocks it."""
        d_row, d_col = DIRECTIONS[direction]
        target = (cell[0] + d_row, cell[1] + d_col)
        if not self._inside(target) or target in self._walls:
            return None
        return target

    @property
    def robot(self) -> Cell:
        """Return the cell where the robot stands."""
        return self._robot

    @property
    def candies(self) -> frozenset[Cell]:
        """Return the cells that still hold a candy."""
        return frozenset(self._candies)

    @property
    def score(self) -> int:
        """Return the number of candies eaten so far."""
        return self._score

    @property
    def moves(self) -> int:
        """Return the number of moves that changed the robot's cell."""
        return self._moves

    @property
    def is_over(self) -> bool:
        """Return True when no candy is left."""
        return not self._candies

    def move(self, direction: str) -> bool:
        """Try to move one cell "U", "D", "L" or "R" and eat a candy found there.

        Return True when the robot moved. Return False, and change nothing, when
        the edge or a wall blocks the move or when the game is over.
        Raise ValueError for any other direction, even after the game is over.
        """
        if direction not in DIRECTIONS:
            raise ValueError(f"unknown direction {direction!r}")
        if self.is_over:
            return False
        target = self._neighbor(self._robot, direction)
        if target is None:
            return False
        self._robot = target
        self._moves += 1
        if target in self._candies:
            self._candies.remove(target)
            self._score += 1
        return True

    def render(self) -> list[str]:
        """Return one string per row, using the characters R, C, # and a dot."""
        grid = [[EMPTY] * self._cols for _ in range(self._rows)]
        for row, col in self._walls:
            grid[row][col] = WALL
        for row, col in self._candies:
            grid[row][col] = CANDY
        grid[self._robot[0]][self._robot[1]] = ROBOT
        return ["".join(line) for line in grid]

    # Search helpers for the two planning variants. They never change the game.

    def _nearest_route(self) -> Optional[str]:
        # Breadth-first search. Each reached cell remembers how it was entered.
        came_from: dict[Cell, Optional[tuple[Cell, str]]] = {self._robot: None}
        level = [self._robot]
        while level:
            # Check a whole distance level at once, so that the tie rule applies.
            hits = [cell for cell in level if cell in self._candies]
            if hits:
                steps: list[str] = []
                entry = came_from[min(hits)]
                while entry is not None:
                    previous, direction = entry
                    steps.append(direction)
                    entry = came_from[previous]
                return "".join(reversed(steps))
            next_level: list[Cell] = []
            for cell in level:
                for direction in DIRECTIONS:
                    target = self._neighbor(cell, direction)
                    if target is not None and target not in came_from:
                        came_from[target] = (cell, direction)
                        next_level.append(target)
            level = next_level
        return None

    def _distances_from(self, start: Cell) -> dict[Cell, int]:
        distance = {start: 0}
        queue = deque([start])
        while queue:
            cell = queue.popleft()
            for direction in DIRECTIONS:
                target = self._neighbor(cell, direction)
                if target is not None and target not in distance:
                    distance[target] = distance[cell] + 1
                    queue.append(target)
        return distance


def parse_game(lines: Sequence[str]) -> CandyGame:
    """Return the game drawn by lines, in the same characters that render uses.

    Raise ValueError when the drawing is empty, when its rows differ in length,
    when it holds another character, or when it does not hold exactly one robot.
    """
    if not lines or not lines[0]:
        raise ValueError("the drawing is empty")
    cols = len(lines[0])
    found: dict[str, list[Cell]] = {ROBOT: [], CANDY: [], WALL: [], EMPTY: []}
    for row, line in enumerate(lines):
        if len(line) != cols:
            raise ValueError("all rows must have the same length")
        for col, char in enumerate(line):
            if char not in found:
                raise ValueError(f"unknown character {char!r}")
            found[char].append((row, col))
    if len(found[ROBOT]) != 1:
        raise ValueError("the drawing needs exactly one robot")
    return CandyGame(len(lines), cols, found[ROBOT][0], found[CANDY], found[WALL])


def play_commands(lines: Sequence[str], commands: str) -> tuple[int, int, list[str]]:
    """Play the commands in order on the drawn game.

    Return (score, moves, final drawing).
    """
    game = parse_game(lines)
    for direction in commands:
        game.move(direction)
    return game.score, game.moves, game.render()


def nearest_candy_route(game: CandyGame) -> Optional[str]:
    """Return a shortest string of moves from the robot to its nearest candy.

    Equally near candies: choose the smallest (row, column).
    Equally short routes to it: choose U before D before L before R at the first
    move where the routes differ. Return None when no candy can be reached.
    The game is not changed.
    """
    return game._nearest_route()


def autoplay(game: CandyGame) -> str:
    """Move the robot to its nearest candy again and again, and return all moves made.

    Stop when no candy is left or when no remaining candy can be reached.
    """
    made: list[str] = []
    while (route := nearest_candy_route(game)) is not None:
        for direction in route:
            game.move(direction)
        made.append(route)
    return "".join(made)


def fewest_moves_to_finish(game: CandyGame) -> Optional[int]:
    """Return the smallest number of moves that eats every remaining candy.

    Return 0 when no candy is left and None when some candy cannot be reached.
    Raise ValueError when more than MAX_EXACT_CANDIES candies remain.
    The game is not changed.
    """
    candies = sorted(game.candies)
    count = len(candies)
    if count > MAX_EXACT_CANDIES:
        raise ValueError(f"at most {MAX_EXACT_CANDIES} candies are supported")
    if count == 0:
        return 0
    from_robot = game._distances_from(game.robot)
    if any(candy not in from_robot for candy in candies):
        return None
    # All candies are reachable from the robot, so they also reach each other.
    between = []
    for candy in candies:
        reached = game._distances_from(candy)
        between.append([reached[other] for other in candies])

    # best[mask][last]: fewest moves to visit the candies in mask, ending at last.
    infinity = float("inf")
    best = [[infinity] * count for _ in range(1 << count)]
    for i, candy in enumerate(candies):
        best[1 << i][i] = from_robot[candy]
    for mask in range(1, 1 << count):
        for last in range(count):
            so_far = best[mask][last]
            if so_far == infinity:
                continue
            for new in range(count):
                if mask & (1 << new):
                    continue
                total = so_far + between[last][new]
                if total < best[mask | (1 << new)][new]:
                    best[mask | (1 << new)][new] = total
    return int(min(best[-1]))
