"""w021: Grid drive with fuel and ten repeating commands."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

FREE = "."
OBSTACLE = "#"
STATION = "G"
UP, DOWN, LEFT, RIGHT, REFUEL = "up", "down", "left", "right", "refuel"
COMMANDS = (RIGHT, DOWN, UP, LEFT, REFUEL)

_STEP = {UP: (-1, 0), DOWN: (1, 0), LEFT: (0, -1), RIGHT: (0, 1)}


@dataclass(frozen=True)
class Rules:
    """The fuel rules of one drive.

    start_fuel: units in the tank at the start.
    refuel_amount: units that one refuel on a station cell adds.
    capacity: the most the tank can hold, or None for no cap.
    strict_refuel: if True, a refuel off a station cell ends the drive as a
        failure. If False, it does nothing and the drive goes on.

    Raise ValueError for a negative amount or a capacity below start_fuel.
    """

    start_fuel: int = 100
    refuel_amount: int = 50
    capacity: Optional[int] = None
    strict_refuel: bool = False

    def __post_init__(self) -> None:
        if self.start_fuel < 0 or self.refuel_amount < 0:
            raise ValueError("fuel amounts must not be negative")
        if self.capacity is not None and self.capacity < self.start_fuel:
            raise ValueError("capacity must be at least start_fuel")


def center(grid: Sequence[str]) -> tuple[int, int]:
    """Return the start cell (rows // 2, columns // 2).

    Raise ValueError if the grid is empty, is ragged, holds an unknown
    character, or has an obstacle on the start cell.
    """
    if not grid or not grid[0]:
        raise ValueError("the grid must have at least one cell")
    width = len(grid[0])
    for row in grid:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        if any(cell not in (FREE, OBSTACLE, STATION) for cell in row):
            raise ValueError("unknown grid character")
    start = (len(grid) // 2, width // 2)
    if grid[start[0]][start[1]] == OBSTACLE:
        raise ValueError("the start cell is an obstacle")
    return start


def _is_open(grid: Sequence[str], row: int, col: int) -> bool:
    """Check the bounds first, because a negative index would wrap around."""
    return (0 <= row < len(grid) and 0 <= col < len(grid[0])
            and grid[row][col] != OBSTACLE)


def _execute(grid: Sequence[str], command: str, row: int, col: int, fuel: int,
             rules: Rules) -> Optional[tuple[int, int, int]]:
    """Return the next (row, col, fuel), or None when the command fails."""
    if command == REFUEL:
        if grid[row][col] == STATION:
            fuel += rules.refuel_amount
            if rules.capacity is not None:
                fuel = min(fuel, rules.capacity)
        elif rules.strict_refuel:
            return None
        return row, col, fuel
    d_row, d_col = _STEP[command]
    row, col = row + d_row, col + d_col
    if fuel < 1 or not _is_open(grid, row, col):
        return None
    return row, col, fuel - 1


def drive(grid: Sequence[str], program: Sequence[str],
          rules: Rules = Rules()) -> Optional[int]:
    """Return how many commands run before the vehicle is in the last column.

    The vehicle starts at the center and repeats the program. The count
    includes every executed refuel command, and it is 0 when the start cell is
    already in the last column. Return None when the vehicle never gets there.
    Raise ValueError for an empty program, an unknown command or a bad grid.
    """
    row, col = center(grid)
    if not program or any(command not in COMMANDS for command in program):
        raise ValueError("the program must hold one or more known commands")
    last = len(grid[0]) - 1
    if col == last:
        return 0
    start_col, fuel, executed = col, rules.start_fuel, 0
    while True:
        for command in program:
            state = _execute(grid, command, row, col, fuel, rules)
            if state is None:
                return None
            row, col, fuel = state
            executed += 1
            if col == last:
                return executed
        # Later cycles copy the first one, shifted by its net movement. With no
        # net gain to the right, no later cycle gets further than the first.
        # With a gain, the loop ends within `last` cycles.
        if col <= start_col:
            return None


def find_program(grid: Sequence[str], memory: int = 10,
                 rules: Rules = Rules()) -> Optional[list[str]]:
    """Return a program of exactly `memory` commands that works, or None.

    A program works when repeating it from the center brings the vehicle to
    the last column under the given rules. Any working program is accepted.
    Raise ValueError if memory is below 1 or the grid is bad.
    """
    start_row, start_col = center(grid)
    if memory < 1:
        raise ValueError("memory must be at least 1")
    last = len(grid[0]) - 1
    program: list[str] = []

    def extend(row: int, col: int, fuel: int) -> bool:
        """Try to complete the program from this first-cycle state."""
        if col == last:
            return True
        slots_left = memory - len(program)
        # A useful program gains at least one column per cycle.
        if col + slots_left <= start_col:
            return False
        if slots_left == 0:
            return drive(grid, program, rules) is not None
        for command in COMMANDS:
            state = _execute(grid, command, row, col, fuel, rules)
            if state is None:
                continue  # every program with this prefix fails
            program.append(command)
            if extend(*state):
                return True
            program.pop()
        return False

    # The recursion depth is `memory`, which is 10 in the question.
    if not extend(start_row, start_col, rules.start_fuel):
        return None
    # Slots after the goal never run, so any command can fill them.
    return program + [REFUEL] * (memory - len(program))


def find_program_wide_map(grid: Sequence[str], memory: int = 10,
                          rules: Rules = Rules()) -> Optional[list[str]]:
    """Return a program of exactly `memory` commands that works, or None.

    The contract is the same as for find_program, and the returned program may
    differ. This version must also finish within seconds on a map that is 21
    rows by 203 columns with no working program.
    Raise ValueError if memory is below 1 or the grid is bad.
    """
    _, start_col = center(grid)
    if memory < 1:
        raise ValueError("memory must be at least 1")
    gap = len(grid[0]) - 1 - start_col
    if gap == 0:
        return [REFUEL] * memory

    # Case 1: the goal is reached inside the first cycle.
    if gap <= memory:
        program = _search_fixed_shift(grid, (0, 0), 0, memory, rules)
        if program is not None:
            return program
    # Case 2: the goal is reached after `full` complete cycles. Guess the net
    # movement (d_row, gain) of one cycle. Each slot can then be checked
    # against all cycles at once.
    for gain in range(memory, 0, -1):
        spare = memory - gain
        fewest = max(1, -(-(gap - memory) // gain))
        for full in range(fewest, (gap - 1) // gain + 1):
            for d_row in sorted(range(-spare, spare + 1), key=abs):
                program = _search_fixed_shift(grid, (d_row, gain), full,
                                              memory, rules)
                if program is not None:
                    return program
    return None


def _search_fixed_shift(grid: Sequence[str], shift: tuple[int, int], full: int,
                        memory: int, rules: Rules) -> Optional[list[str]]:
    """Find a program with net movement `shift` that wins in cycle `full`.

    Cycles count from 0. A state describes a prefix of the program:
        (row, col)   the first-cycle cell after the prefix,
        moves        the number of move commands in the prefix,
        goal_moves   `moves` when cycle `full` reached the goal, or -1,
        refuels      a tuple of (moves before it, bit mask of the cycles in
                     which it adds fuel), one entry per useful refuel.
    Two prefixes with equal states have the same fuel at every later moment
    and the same cell in every cycle, so one of them is enough.
    """
    start_row, start_col = center(grid)
    last = len(grid[0]) - 1
    d_row, d_col = shift
    end = (start_row + d_row, start_col + d_col)
    has_station = any(STATION in row for row in grid)
    all_full = (1 << full) - 1  # bits of cycles 0 .. full - 1
    info: dict[tuple[int, int], tuple[bool, int]] = {}

    def look(row: int, col: int) -> tuple[bool, int]:
        """Is the cell legal in all full cycles, and where is it a station?"""
        if (row, col) not in info:
            legal, mask = True, 0
            for cycle in range(full + 1):
                r, c = row + cycle * d_row, col + cycle * d_col
                is_open = _is_open(grid, r, c)
                if cycle < full and not (is_open and c < last):
                    legal = False
                    break
                if is_open and grid[r][c] == STATION:
                    mask |= 1 << cycle
            info[row, col] = (legal, mask)
        return info[row, col]

    if full and not look(*end)[0]:
        return None

    def enough_fuel_possible(state: tuple, distance: int) -> bool:
        """A necessary condition that ignores the timing of the refuels."""
        _, _, _, moves, refuels = state
        useful = sum(mask.bit_count() for _, mask in refuels)
        if has_station:
            free_slots = memory - moves - len(refuels) - distance
            useful += free_slots * (full + 1)
        supply = rules.start_fuel + rules.refuel_amount * useful
        # The last cycle needs at least one more move to reach the goal.
        return full * (moves + distance) < supply

    root = (start_row, start_col, -1, 0, ())
    parent: dict[tuple, Optional[tuple[tuple, str]]] = {root: None}
    stack = [root]
    while stack:
        state = stack.pop()
        row, col, goal_moves, moves, refuels = state
        used = moves + len(refuels)
        done = goal_moves >= 0
        if done and (full == 0 or (row, col) == end):
            # Extra refuels fill the spare slots, and the drive then checks
            # the fuel. Under the strict rule it also checks these refuels.
            program = _read_program(parent, state)
            program += [REFUEL] * (memory - len(program))
            if drive(grid, program, rules) is not None:
                return program
        if used == memory:
            continue

        children = []
        for command, (step_row, step_col) in _STEP.items():
            r, c = row + step_row, col + step_col
            if not look(r, c)[0]:
                continue
            reached = goal_moves
            if not done:
                real_row, real_col = r + full * d_row, c + full * d_col
                if not _is_open(grid, real_row, real_col):
                    continue
                if real_col == last:
                    reached = moves + 1
            children.append(((r, c, reached, moves + 1, refuels), command))
        mask = look(row, col)[1]
        if done:
            mask &= all_full  # cycle `full` ends before this refuel
        must_be_station = all_full if done else all_full | (1 << full)
        if mask and (not rules.strict_refuel or mask == must_be_station):
            children.append(((row, col, goal_moves, moves,
                              refuels + ((moves, mask),)), REFUEL))

        for child, command in children:
            if child in parent:
                continue
            distance = 0
            if full:
                distance = abs(end[0] - child[0]) + abs(end[1] - child[1])
                if child[3] + len(child[4]) + distance > memory:
                    continue  # the cycle could not close in time
            if enough_fuel_possible(child, distance):
                parent[child] = (state, command)
                stack.append(child)
    return None


def _read_program(parent: dict, state: tuple) -> list[str]:
    """Follow the parent links back to the start."""
    program = []
    while parent[state] is not None:
        state, command = parent[state]
        program.append(command)
    return program[::-1]


def smallest_memory(grid: Sequence[str], limit: int = 10,
                    rules: Rules = Rules()) -> Optional[int]:
    """Return the smallest memory from 1 to `limit` that has a working program.

    Return None if no size in that range works. Raise ValueError if limit is
    below 1 or the grid is bad.
    """
    center(grid)
    if limit < 1:
        raise ValueError("limit must be at least 1")
    for memory in range(1, limit + 1):
        if find_program_wide_map(grid, memory, rules) is not None:
            return memory
    return None
