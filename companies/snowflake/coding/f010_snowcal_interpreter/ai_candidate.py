"""SnowCal interpreter.

Every sequence of ADD and MUL commands maps X to a * X + b for two fixed
integers. Each function body is compiled once into such a pair, so a call costs
one multiplication and one addition however long the body is.
"""

from __future__ import annotations

import re
from typing import Dict, Iterator, List, NamedTuple, Optional, Sequence, Tuple

OPERAND_LIMIT = 1_000_000_000

# Leading zeros are skipped, so the operand has at most ten significant digits.
_LINE = re.compile(
    r"(?:(?P<op>ADD|MUL) (?P<sign>-?)0*(?P<digits>[0-9]{1,10})"
    r"|(?P<keyword>FUN|INV) (?P<name>\S+)"
    r"|END)$"
)


class Command(NamedTuple):
    """One parsed line. ADD and MUL use operand, FUN and INV use name."""

    kind: str
    name: str = ""
    operand: int = 0


class Affine(NamedTuple):
    """The map x -> scale * x + shift."""

    scale: int = 1
    shift: int = 0

    def apply(self, x: int) -> int:
        return self.scale * x + self.shift

    def then(self, after: "Affine") -> "Affine":
        """Return the map that applies self first and after second."""
        return Affine(after.scale * self.scale, after.apply(self.shift))

    def reduced(self, modulus: Optional[int]) -> "Affine":
        if modulus is None:
            return self
        return Affine(self.scale % modulus, self.shift % modulus)


def _parse_line(line: str) -> Command:
    """Parse one line, or raise ValueError when it is not a valid command."""
    match = _LINE.match(line) if isinstance(line, str) else None
    if match is None:
        raise ValueError("invalid SnowCal line")
    if match["op"]:
        operand = int(match["sign"] + match["digits"])
        if abs(operand) > OPERAND_LIMIT:
            raise ValueError(f"operand is out of range: {operand}")
        return Command(match["op"], operand=operand)
    if match["keyword"]:
        return Command(match["keyword"], name=match["name"])
    return Command("END")


def _to_affine(command: Command) -> Affine:
    """Return the map of a single ADD or MUL command."""
    if command.kind == "ADD":
        return Affine(1, command.operand)
    return Affine(command.operand, 0)


def _split_program(
    program: Sequence[str],
) -> Tuple[List[Command], Dict[str, List[Command]]]:
    """Return the main commands and the function bodies, after validation."""
    main: List[Command] = []
    functions: Dict[str, List[Command]] = {}
    current: Optional[str] = None
    for line in program:
        command = _parse_line(line)
        if command.kind == "FUN":
            if current is not None:
                raise ValueError("nested function definition")
            if command.name in functions:
                raise ValueError(f"duplicate function: {command.name!r}")
            current = command.name
            functions[current] = []
        elif command.kind == "END":
            if current is None:
                raise ValueError("END without a matching FUN")
            current = None
        elif current is None:
            main.append(command)
        else:
            functions[current].append(command)
    if current is not None:
        raise ValueError(f"function is never closed: {current!r}")

    for block in (main, *functions.values()):
        for command in block:
            if command.kind == "INV" and command.name not in functions:
                raise ValueError(f"unknown function: {command.name!r}")
    return main, functions


def _compile_functions(
    functions: Dict[str, List[Command]], modulus: Optional[int]
) -> Dict[str, Affine]:
    """Compile every function body into one affine map.

    The walk over the call graph is an iterative depth-first search, so a long
    call chain cannot exceed the recursion limit.
    """
    compiled: Dict[str, Affine] = {}
    for root in functions:
        if root in compiled:
            continue
        in_progress = {root}
        stack: List[Tuple[str, Iterator[Command]]] = [(root, iter(functions[root]))]
        partial = {root: Affine()}
        while stack:
            name, remaining = stack[-1]
            command = next(remaining, None)
            if command is None:
                stack.pop()
                in_progress.discard(name)
                compiled[name] = partial.pop(name)
                if stack:
                    caller = stack[-1][0]
                    partial[caller] = (
                        partial[caller].then(compiled[name]).reduced(modulus)
                    )
                continue
            if command.kind != "INV":
                step = _to_affine(command)
            elif command.name in compiled:
                step = compiled[command.name]
            elif command.name in in_progress:
                raise ValueError(f"infinite recursion in {command.name!r}")
            else:
                in_progress.add(command.name)
                partial[command.name] = Affine()
                stack.append((command.name, iter(functions[command.name])))
                continue
            partial[name] = partial[name].then(step).reduced(modulus)
    return compiled


def _evaluate(program: Sequence[str], modulus: Optional[int] = None) -> int:
    main, functions = _split_program(program)
    compiled = _compile_functions(functions, modulus)
    x = 0
    for command in main:
        step = compiled[command.name] if command.kind == "INV" else _to_affine(command)
        x = step.apply(x)
        if modulus is not None:
            x %= modulus
    return x


def run_program(program: Sequence[str]) -> int:
    """Return the exact value of X after the whole program has run."""
    return _evaluate(program)


def run_program_modulo(program: Sequence[str], modulus: int) -> int:
    """Return the final X modulo modulus, in the range 0 to modulus - 1."""
    if type(modulus) is not int or modulus < 1:
        raise ValueError("modulus must be a positive integer")
    return _evaluate(program, modulus)


def run_program_int64(program: Sequence[str]) -> int:
    """Return the final X, stored as a signed 64-bit integer that wraps."""
    word = _evaluate(program, 2**64)
    # Words in the upper half of the range represent negative numbers.
    if word > 2**63:
        word -= 2**64
    return word


class SnowCalSession:
    """Interpret SnowCal lines one at a time."""

    def __init__(self) -> None:
        self._x = 0
        self._functions: Dict[str, Affine] = {}
        self._open: Optional[str] = None
        self._body = Affine()

    @property
    def value(self) -> int:
        """The current value of X."""
        return self._x

    def execute(self, line: str) -> None:
        """Run one line. An invalid line raises ValueError and changes nothing."""
        command = _parse_line(line)
        if command.kind == "FUN":
            if self._open is not None:
                raise ValueError("nested function definition")
            if command.name in self._functions:
                raise ValueError(f"duplicate function: {command.name!r}")
            self._open = command.name
            self._body = Affine()
        elif command.kind == "END":
            if self._open is None:
                raise ValueError("END without a matching FUN")
            self._functions[self._open] = self._body
            self._open = None
        else:
            if command.kind == "INV":
                if command.name not in self._functions:
                    raise ValueError(f"function is not defined yet: {command.name!r}")
                step = self._functions[command.name]
            else:
                step = _to_affine(command)
            if self._open is None:
                self._x = step.apply(self._x)
            else:
                self._body = self._body.then(step)
