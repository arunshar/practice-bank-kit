"""n014: run a small instruction list, find its loop and repair it.

A program is a sequence of (op, operand) pairs. Lines are numbered from 0.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Optional, Sequence

OP_PLUS = "plus"
OP_NEXT = "next"
OP_JUMP = "jump"

HALTED = "halted"  # The run moved past the last line.
LOOPED = "looped"  # The run was about to execute some line a second time.
BAD_JUMP = "bad_jump"  # The run was about to move to a line before line 0.

_SIGNED_INT = re.compile(r"[+-]?[0-9]+")  # ASCII digits only


class Instruction(NamedTuple):
    """One line of a program."""

    op: str
    operand: int


class RunResult(NamedTuple):
    """How a run stopped.

    status is HALTED, LOOPED or BAD_JUMP.
    accumulator is the value held when the run stopped.
    repeat_line is the line that was about to run a second time, or None
    when status is not LOOPED.
    last_line is the last line that ran, or None for an empty program.
    """

    status: str
    accumulator: int
    repeat_line: Optional[int]
    last_line: Optional[int]


class LocalFixResult(NamedTuple):
    """The final run, and the one line that acted as its opposite (or None)."""

    run: RunResult
    flipped_line: Optional[int]


class Repair(NamedTuple):
    """One line to swap, and the accumulator when the swapped program halts."""

    line: int
    accumulator: int


Program = Sequence[tuple[str, int]]


def parse_program(text: str) -> list[Instruction]:
    """Return the instructions in text, one per line.

    Blank lines at the end are ignored. Raise ValueError for a blank line
    anywhere else, an unknown op, a missing or extra word, or an operand that
    is not an optional sign followed by the digits 0 to 9.
    """
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()

    program = []
    for index, line in enumerate(lines):
        words = line.split()
        if len(words) != 2:
            raise ValueError(f"line {index}: expected '<op> <signed int>', got {line!r}")
        op, number = words
        if op not in (OP_PLUS, OP_NEXT, OP_JUMP):
            raise ValueError(f"line {index}: unknown op {op!r}")
        if not _SIGNED_INT.fullmatch(number):
            raise ValueError(f"line {index}: bad operand {number!r}")
        program.append(Instruction(op, int(number)))
    return program


def run_program(program: Program) -> RunResult:
    """Run the program as written and return how it stopped.

    Raise ValueError if the program holds an unknown op or a non-int operand.
    """
    _check(program)
    result, _ = _walk(program, allow_flip=False)
    return result


def run_with_local_fix(program: Program) -> LocalFixResult:
    """Run the program and repair it on the spot, at most once.

    The first time a jump or next line is about to move to a line that has
    already run, that line acts as its opposite (jump as next, next as jump).
    The run then goes on. It stops with LOOPED if a plus line causes the
    repeat, or if a repeat is still about to happen after the one repair.
    Raise ValueError if the program holds an unknown op or a non-int operand.
    """
    _check(program)
    result, flipped = _walk(program, allow_flip=True)
    return LocalFixResult(result, flipped)


def find_repairs(program: Program) -> list[Repair]:
    """Return every single jump/next swap that makes the program halt.

    The list is sorted by line. It is empty when the program already halts,
    and also when no single swap helps.
    Raise ValueError if the program holds an unknown op or a non-int operand.
    """
    _check(program)
    size = len(program)

    # Run once and remember the accumulator on arrival at each executed line.
    arrival: dict[int, int] = {}
    line, total = 0, 0
    while 0 <= line < size and line not in arrival:
        arrival[line] = total
        total += _gain(program, line)
        line = _target(program, line)
    if line >= size:
        return []

    # tail[x] is what the unmodified program adds from x until it halts, or
    # None when it never halts from x. No executed line ever halts.
    tail: dict[int, Optional[int]] = {seen: None for seen in arrival}

    repairs = []
    for line, before in arrival.items():
        if program[line][0] == OP_PLUS:
            continue
        after = _tail_sum(program, _target(program, line, flipped=True), tail)
        if after is not None:
            repairs.append(Repair(line, before + after))
    return sorted(repairs)


# ---------------------------------------------------------------- helpers


def _check(program: Program) -> None:
    for index, (op, operand) in enumerate(program):
        if op not in (OP_PLUS, OP_NEXT, OP_JUMP):
            raise ValueError(f"line {index}: unknown op {op!r}")
        if type(operand) is not int:
            raise ValueError(f"line {index}: operand must be an int")


def _gain(program: Program, line: int) -> int:
    op, operand = program[line]
    return operand if op == OP_PLUS else 0


def _target(program: Program, line: int, flipped: bool = False) -> int:
    """Line that follows `line`. `flipped` swaps the meaning of jump and next."""
    op, operand = program[line]
    if op == OP_PLUS:
        return line + 1
    return line + operand if (op == OP_JUMP) != flipped else line + 1


def _walk(program: Program, allow_flip: bool) -> tuple[RunResult, Optional[int]]:
    visited: set[int] = set()
    line, total = 0, 0
    last: Optional[int] = None
    flipped: Optional[int] = None

    while 0 <= line < len(program):
        visited.add(line)
        last = line
        total += _gain(program, line)
        target = _target(program, line)
        if target in visited and allow_flip and flipped is None and program[line][0] != OP_PLUS:
            flipped = line
            target = _target(program, line, flipped=True)
        if target in visited:
            return RunResult(LOOPED, total, target, last), flipped
        line = target

    status = HALTED if line >= len(program) else BAD_JUMP
    return RunResult(status, total, None, last), flipped


def _tail_sum(
    program: Program, start: int, tail: dict[int, Optional[int]]
) -> Optional[int]:
    """Sum added from start until the halt, or None. Fills `tail` as it goes."""
    path = []
    line = start
    while 0 <= line < len(program) and line not in tail:
        tail[line] = None  # Meeting this line again on this walk is a loop.
        path.append(line)
        line = _target(program, line)

    if line >= len(program):
        total: Optional[int] = 0
    elif line < 0:
        total = None
    else:
        total = tail[line]

    if total is not None:
        for line in reversed(path):
            total += _gain(program, line)
            tail[line] = total
    return total
