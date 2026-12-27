"""SnowCal: run programs of a tiny language that stores one integer X."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple

MIN_OPERAND = -1_000_000_000
MAX_OPERAND = 1_000_000_000

_DIGITS = frozenset("0123456789")
_Instruction = Tuple[str, str, int]  # (command, function name or "", operand or 0)
_Effect = Tuple[int, int]  # (scale, shift) stands for x -> scale * x + shift
_IDENTITY: _Effect = (1, 0)


def _parse_line(line: str) -> _Instruction:
    """Split one line into (command, name, operand), or raise ValueError."""
    if not isinstance(line, str):
        raise ValueError(f"a line must be text, got {line!r}")
    if line == "END":
        return "END", "", 0
    command, space, argument = line.partition(" ")
    if not space or not argument or any(ch.isspace() for ch in argument):
        raise ValueError(f"malformed line: {line!r}")
    if command in ("FUN", "INV"):
        return command, argument, 0
    if command in ("ADD", "MUL"):
        digits = argument[1:] if argument[0] == "-" else argument
        if not digits or any(ch not in _DIGITS for ch in digits):
            raise ValueError(f"operand is not an integer: {line!r}")
        # Drop leading zeros first, because int() refuses very long digit strings.
        digits = digits.lstrip("0") or "0"
        operand = int(digits) if len(digits) <= 10 else MAX_OPERAND + 1
        if argument[0] == "-":
            operand = -operand
        if not MIN_OPERAND <= operand <= MAX_OPERAND:
            raise ValueError(f"operand is out of range: {line!r}")
        return command, "", operand
    raise ValueError(f"unknown command: {line!r}")


def _then(first: _Effect, second: _Effect, modulus: Optional[int] = None) -> _Effect:
    """Return the single effect of applying first and then second."""
    a, b = first
    c, d = second
    # c * (a*x + b) + d  ==  (c*a) * x + (c*b + d)
    scale, shift = c * a, c * b + d
    if modulus is not None:
        scale, shift = scale % modulus, shift % modulus
    return scale, shift


def _primitive(command: str, operand: int) -> _Effect:
    """Return the effect of one ADD or MUL line."""
    return (1, operand) if command == "ADD" else (operand, 0)


def _parse_program(
    program: Sequence[str],
) -> Tuple[List[_Instruction], Dict[str, List[_Instruction]]]:
    """Separate the main lines from the function bodies and check the structure."""
    main: List[_Instruction] = []
    bodies: Dict[str, List[_Instruction]] = {}
    invoked: Set[str] = set()
    target = main  # The list that receives ordinary lines right now.
    for line in program:
        instruction = _parse_line(line)
        command, name, _ = instruction
        if command == "FUN":
            if target is not main:
                raise ValueError("a definition cannot contain another definition")
            if name in bodies:
                raise ValueError(f"function defined twice: {name!r}")
            target = bodies[name] = []
        elif command == "END":
            if target is main:
                raise ValueError("END without an open definition")
            target = main
        else:
            if command == "INV":
                invoked.add(name)
            target.append(instruction)
    if target is not main:
        raise ValueError("the last definition is never closed")
    for name in invoked:
        if name not in bodies:
            raise ValueError(f"unknown function: {name!r}")
    return main, bodies


def _summarize(
    root: str,
    bodies: Dict[str, List[_Instruction]],
    effects: Dict[str, _Effect],
    modulus: Optional[int],
) -> None:
    """Fill effects for root and everything it calls, with an explicit stack."""
    # A started function that is not in effects yet is still unfinished.
    started = {root}
    # Each frame is [name, index of the next body line, effect so far].
    stack: List[list] = [[root, 0, _IDENTITY]]
    while stack:
        frame = stack[-1]
        name, index, effect = frame
        body = bodies[name]
        if index == len(body):
            effects[name] = effect
            stack.pop()
            continue
        command, callee, operand = body[index]
        if command != "INV":
            step = _primitive(command, operand)
        elif callee in effects:
            step = effects[callee]
        elif callee in started:
            raise ValueError(f"function never finishes: {callee!r}")
        else:
            # Summarize the callee first, then look at this same line again.
            started.add(callee)
            stack.append([callee, 0, _IDENTITY])
            continue
        frame[1] = index + 1
        frame[2] = _then(effect, step, modulus)


def _run(program: Sequence[str], modulus: Optional[int]) -> int:
    main, bodies = _parse_program(program)
    effects: Dict[str, _Effect] = {}
    x = 0
    for command, name, operand in main:
        if command == "INV":
            if name not in effects:
                _summarize(name, bodies, effects, modulus)
            scale, shift = effects[name]
        else:
            scale, shift = _primitive(command, operand)
        x = scale * x + shift
        if modulus is not None:
            x %= modulus
    return x


def run_program(program: Sequence[str]) -> int:
    """Return the exact final value of X, which starts at 0.

    Raise ValueError when the program breaks a rule of the language.
    """
    return _run(program, None)


def run_program_modulo(program: Sequence[str], modulus: int) -> int:
    """Return the final value of X modulo modulus, from 0 to modulus - 1.

    Raise ValueError when modulus is not an int of at least 1, or when the
    program breaks a rule of the language.
    """
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 1:
        raise ValueError("modulus must be an int of at least 1")
    return _run(program, modulus)


def run_program_int64(program: Sequence[str]) -> int:
    """Return the final value of X when X is a signed 64-bit integer that wraps.

    Raise ValueError when the program breaks a rule of the language.
    """
    unsigned = _run(program, 1 << 64)
    return unsigned - (1 << 64) if unsigned >= 1 << 63 else unsigned


class SnowCalSession:
    """Run SnowCal lines that arrive one at a time. X starts at 0."""

    def __init__(self) -> None:
        self._x = 0
        self._effects: Dict[str, _Effect] = {}  # Closed definitions only.
        self._open_name: Optional[str] = None
        self._open_effect: _Effect = _IDENTITY

    @property
    def value(self) -> int:
        """Return the current value of X."""
        return self._x

    def execute(self, line: str) -> None:
        """Process one line.

        Raise ValueError, and leave the session unchanged, when the line is
        invalid or calls a function whose definition is not closed yet.
        """
        command, name, operand = _parse_line(line)
        if command == "FUN":
            if self._open_name is not None:
                raise ValueError("a definition cannot contain another definition")
            if name in self._effects:
                raise ValueError(f"function defined twice: {name!r}")
            self._open_name, self._open_effect = name, _IDENTITY
            return
        if command == "END":
            if self._open_name is None:
                raise ValueError("END without an open definition")
            self._effects[self._open_name] = self._open_effect
            self._open_name = None
            return
        if command == "INV":
            if name not in self._effects:
                raise ValueError(f"function is not defined yet: {name!r}")
            step = self._effects[name]
        else:
            step = _primitive(command, operand)
        if self._open_name is not None:
            self._open_effect = _then(self._open_effect, step)
        else:
            self._x = step[0] * self._x + step[1]
