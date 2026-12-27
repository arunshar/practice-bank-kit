"""w031: one move sequence that brings the robot to the exit from every start cell."""

from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]

WALL = "#"
EMPTY = "."
EXIT = "E"
COMMANDS = "UDLR"

_DELTAS: Dict[str, Cell] = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


class _Maze:
    """A checked maze. Open cells get the numbers 0 to n - 1 in reading order."""

    def __init__(self, rows: Sequence[str]) -> None:
        if not rows or not rows[0]:
            raise ValueError("the maze must have at least one cell")
        width = len(rows[0])
        self.cells: List[Cell] = []
        exits: List[Cell] = []
        for r, row in enumerate(rows):
            if len(row) != width:
                raise ValueError("all rows must have the same length")
            for c, char in enumerate(row):
                if char not in (WALL, EMPTY, EXIT):
                    raise ValueError(f"unknown maze character {char!r}")
                if char != WALL:
                    self.cells.append((r, c))
                if char == EXIT:
                    exits.append((r, c))
        if len(exits) != 1:
            raise ValueError("the maze must have exactly one exit")
        self.number: Dict[Cell, int] = {cell: i for i, cell in enumerate(self.cells)}
        self.exit = self.number[exits[0]]
        # step[command][i] is the cell reached from i, or i itself when blocked.
        # A dictionary lookup rejects walls and outside cells, so a negative
        # coordinate can never wrap around to the far side of the maze.
        self.step: Dict[str, List[int]] = {
            name: [self.number.get((r + dr, c + dc), i)
                   for i, (r, c) in enumerate(self.cells)]
            for name, (dr, dc) in _DELTAS.items()
        }
        self._check_every_cell_reaches_exit()

    def _check_every_cell_reaches_exit(self) -> None:
        # Moves between open cells work in both directions, so search from the exit.
        seen = {self.exit}
        stack = [self.exit]
        while stack:
            here = stack.pop()
            for name in COMMANDS:
                there = self.step[name][here]
                if there not in seen:
                    seen.add(there)
                    stack.append(there)
        if len(seen) != len(self.cells):
            raise ValueError("every empty cell must be able to reach the exit")

    def stop_at_exit(self) -> None:
        for name in COMMANDS:
            self.step[name][self.exit] = self.exit

    def start_numbers(self, starts: Optional[Iterable[Cell]]) -> List[int]:
        if starts is None:
            return [i for i in range(len(self.cells)) if i != self.exit]
        numbers = set()
        for cell in starts:
            if cell not in self.number:
                raise ValueError(f"start {cell!r} is not an open cell of the maze")
            numbers.add(self.number[cell])
        return sorted(numbers)


def _run(maze: _Maze, position: int, commands: str) -> int:
    for name in commands:
        if name not in maze.step:
            raise ValueError(f"unknown command {name!r}")
        position = maze.step[name][position]
    return position


def final_cell(maze: Sequence[str], start: Cell, commands: str,
               stop_at_exit: bool = False) -> Cell:
    """Return the (row, column) of the robot after it runs all the commands from start.

    With stop_at_exit=True the robot stays on the exit once it gets there.
    Raise ValueError for a bad maze, a start that is not an open cell, or a
    command outside "UDLR".
    """
    checked = _Maze(maze)
    if stop_at_exit:
        checked.stop_at_exit()
    return checked.cells[_run(checked, checked.start_numbers([start])[0], commands)]


def is_universal_sequence(maze: Sequence[str], commands: str,
                          starts: Optional[Iterable[Cell]] = None,
                          stop_at_exit: bool = False) -> bool:
    """Return True when the commands end on the exit from every start cell.

    starts=None means every "." cell. The input rules are those of final_cell.
    """
    checked = _Maze(maze)
    if stop_at_exit:
        checked.stop_at_exit()
    _run(checked, checked.exit, commands)  # Rejects bad commands even with no starts.
    return all(_run(checked, i, commands) == checked.exit
               for i in checked.start_numbers(starts))


def shortest_universal_sequence(maze: Sequence[str],
                                starts: Optional[Iterable[Cell]] = None,
                                stop_at_exit: bool = False) -> str:
    """Return a shortest string over "UDLR" that ends on the exit from every start cell.

    starts=None means every "." cell. Otherwise it lists (row, column) cells.
    With stop_at_exit=True a robot stays on the exit once it gets there.
    Return "" when no move is needed. Any shortest string is accepted.
    Raise ValueError for a bad maze or a start that is not an open cell.
    """
    checked = _Maze(maze)
    if stop_at_exit:
        checked.stop_at_exit()
    first = frozenset(checked.start_numbers(starts))
    goal = frozenset([checked.exit])
    if first <= goal:  # No starts at all, or the exit is the only one.
        return ""

    # BFS where one state is the set of all cells the robot could be in now.
    parent: Dict[frozenset, Tuple[frozenset, str]] = {}
    seen = {first}
    queue = deque([first])
    while queue:
        state = queue.popleft()
        for name in COMMANDS:
            table = checked.step[name]
            after = frozenset(table[i] for i in state)
            if after in seen:
                continue
            seen.add(after)
            parent[after] = (state, name)
            if after == goal:
                path = []
                while after != first:
                    after, name = parent[after]
                    path.append(name)
                return "".join(reversed(path))
            queue.append(after)
    raise RuntimeError("unreachable: solution.md proves that a sequence exists")


def _merge_pair(maze: _Maze, a: int, b: int) -> str:
    """Shortest commands that bring two robots at a and b onto one cell."""
    first = (min(a, b), max(a, b))
    parent: Dict[Tuple[int, int], Tuple[Tuple[int, int], str]] = {}
    seen = {first}
    queue = deque([first])
    while queue:
        pair = queue.popleft()
        for name in COMMANDS:
            x, y = maze.step[name][pair[0]], maze.step[name][pair[1]]
            after = (x, y) if x <= y else (y, x)
            if after in seen:
                continue
            seen.add(after)
            parent[after] = (pair, name)
            if x == y:
                path = []
                while after != first:
                    after, name = parent[after]
                    path.append(name)
                return "".join(reversed(path))
            queue.append(after)
    raise RuntimeError("unreachable: solution.md proves that every pair can merge")


def _walk_to_exit(maze: _Maze, start: int) -> str:
    """Shortest commands for one robot whose cell is known."""
    parent: Dict[int, Tuple[int, str]] = {}
    seen = {start}
    queue = deque([start])
    while maze.exit not in seen:
        here = queue.popleft()
        for name in COMMANDS:
            there = maze.step[name][here]
            if there not in seen:
                seen.add(there)
                parent[there] = (here, name)
                queue.append(there)
    path = []
    here = maze.exit
    while here != start:
        here, name = parent[here]
        path.append(name)
    return "".join(reversed(path))


def universal_sequence_for_large_maze(maze: Sequence[str],
                                      starts: Optional[Iterable[Cell]] = None) -> str:
    """Return a string over "UDLR" that ends on the exit from every start cell.

    The string need not be shortest, but it has at most n ** 3 commands, where n
    is the number of open cells with the exit included.
    The robot can pass over the exit and leave it again. The meaning of starts
    and the input errors are those of shortest_universal_sequence.
    """
    checked = _Maze(maze)
    current = set(checked.start_numbers(starts))
    if not current:
        return ""
    parts: List[str] = []
    while len(current) > 1:
        a, b = sorted(current)[:2]
        word = _merge_pair(checked, a, b)
        parts.append(word)
        # Robots on one cell stay together, so the set never grows.
        for name in word:
            table = checked.step[name]
            current = {table[i] for i in current}
    parts.append(_walk_to_exit(checked, current.pop()))
    return "".join(parts)
