"""f012: Calculator driven by string commands, with user functions."""
from __future__ import annotations

import re
from collections.abc import Iterable
from fractions import Fraction

_ARITHMETIC = ("ADD", "SUB", "MULT", "DIV")
_RESERVED = frozenset(_ARITHMETIC) | {"CALL", "DEF"}

# [0-9] is deliberate: \d and str.isdigit also accept digits outside ASCII.
_NUMBER = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# A token is one of ( ) ; or a run of any other characters that are not blanks.
_TOKEN = re.compile(r"[();]|[^ \t\r\n();]+")


# ---------------------------------------------------------------- shared helpers

def _number(text: str) -> Fraction:
    if not _NUMBER.fullmatch(text):
        raise ValueError(f"not a number: {text!r}")
    return Fraction(text)


def _check_value(value: int | Fraction) -> Fraction:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise ValueError(f"expected an int or a Fraction, got {value!r}")
    return Fraction(value)


def _tokens(command: str) -> list[str]:
    if not isinstance(command, str):
        raise ValueError(f"a command must be a string, got {command!r}")
    return _TOKEN.findall(command)


def _apply(op: str, total: Fraction, operand: Fraction) -> Fraction:
    if op == "ADD":
        return total + operand
    if op == "SUB":
        return total - operand
    if op == "MULT":
        return total * operand
    if op == "DIV":
        return total / operand  # Fraction raises ZeroDivisionError by itself
    raise ValueError(f"unknown operator: {op!r}")


def _flat_command(command: str) -> tuple[str, Fraction]:
    parts = _tokens(command)
    if len(parts) != 2 or parts[0] not in _ARITHMETIC:
        raise ValueError(f"malformed command: {command!r}")
    return parts[0], _number(parts[1])


# ---------------------------------------------------------------- base problem

def running_totals(commands: Iterable[str], start: int | Fraction = 0) -> list[Fraction]:
    """Return the running total after each flat command, one entry per command."""
    total = _check_value(start)
    totals = []
    for command in commands:
        op, operand = _flat_command(command)
        total = _apply(op, total, operand)
        totals.append(total)
    return totals


# ---------------------------------------------------------------- precedence variant

def total_with_precedence(commands: Iterable[str], start: int | Fraction = 0) -> Fraction:
    """Return the final value when MULT and DIV bind tighter than ADD and SUB."""
    settled = Fraction(0)        # sum of the terms that can no longer change
    term = _check_value(start)   # the term that a later MULT or DIV still changes
    for command in commands:
        op, operand = _flat_command(command)
        if op in ("MULT", "DIV"):
            term = _apply(op, term, operand)
        else:
            settled += term
            term = _apply(op, Fraction(0), operand)
    return settled + term


# ---------------------------------------------------------------- nesting and functions

class _Step:
    """One executable command: arithmetic with a literal or a block, or a CALL."""

    __slots__ = ("op", "literal", "block", "name")

    def __init__(self, op: str, literal: Fraction | None = None,
                 block: _Block | None = None, name: str = "") -> None:
        self.op, self.literal, self.block, self.name = op, literal, block, name


class _Block:
    """A list of steps: a function body, a nested operand, or the top level.

    `functions` is None for a nested operand, because it cannot hold definitions.
    `scope` is the nearest block that can hold definitions, where name lookup starts.
    `outer` is the next scope to try, or None at the top level.
    `pair` is (a, b) once it is known that the block maps x to a*x + b.
    """

    __slots__ = ("steps", "functions", "scope", "outer", "pair")

    def __init__(self, enclosing: _Block | None, is_scope: bool) -> None:
        self.steps: list[_Step] = []
        self.functions: dict[str, _Block] | None = {} if is_scope else None
        self.scope: _Block = self if is_scope else enclosing.scope
        self.outer: _Block | None = enclosing.scope if is_scope and enclosing else None
        self.pair: tuple[Fraction, Fraction] | None = None


def _parse(command: str, top: _Block) -> tuple[str, _Block]:
    """Parse one command string. Return (name, body) for DEF and ("", block) otherwise.

    The open brackets live in a list, so deep nesting cannot hit the recursion limit.
    """
    tokens = _tokens(command)
    pos = 0

    def take() -> str:
        nonlocal pos
        if pos == len(tokens):
            raise ValueError("the command ends too early")
        pos += 1
        return tokens[pos - 1]

    root = _Block(top, is_scope=False)   # holds the single top-level step
    defined: tuple[str, _Block] | None = None
    open_blocks: list[_Block] = []

    while True:
        # Read one command and attach it to the innermost open block.
        here = open_blocks[-1] if open_blocks else root
        op = take()
        opened: _Block | None = None
        if op in _ARITHMETIC:
            operand = take()
            if operand == "(":
                opened = _Block(here, is_scope=False)
                here.steps.append(_Step(op, block=opened))
            else:
                here.steps.append(_Step(op, literal=_number(operand)))
        elif op == "CALL":
            here.steps.append(_Step(op, name=_function_name(take())))
        elif op == "DEF":
            name = _function_name(take())
            if take() != "(":
                raise ValueError("a function body must start with a bracket")
            opened = _Block(here, is_scope=True)
            if not open_blocks:
                defined = (name, opened)
            elif here.functions is None:
                raise ValueError("a nested operand cannot define a function")
            elif name in here.functions:
                raise ValueError(f"function defined twice: {name}")
            else:
                here.functions[name] = opened
        else:
            raise ValueError(f"unknown operator: {op!r}")

        if opened is not None:
            open_blocks.append(opened)
            if pos == len(tokens) or tokens[pos] != ")":
                continue                 # read the first command of the new block

        # A command just ended. Close blocks until a separator or the end.
        while open_blocks:
            token = take()
            if token == ";":
                break
            if token != ")":
                raise ValueError(f"expected ';' or ')', got {token!r}")
            open_blocks.pop()
        else:
            if pos != len(tokens):
                raise ValueError(f"unexpected text after the command: {tokens[pos]!r}")
            return defined or ("", root)


def _function_name(text: str) -> str:
    if not _NAME.fullmatch(text) or text in _RESERVED:
        raise ValueError(f"not a valid function name: {text!r}")
    return text


def _lookup(name: str, scope: _Block | None) -> _Block:
    while scope is not None:
        if name in scope.functions:
            return scope.functions[name]
        scope = scope.outer
    raise ValueError(f"undefined function: {name}")


def _reduce(target: _Block) -> tuple[Fraction, Fraction]:
    """Return (a, b) such that running `target` on a total x gives a*x + b.

    Each block is reduced once and keeps its pair. The list `frames` replaces recursion.
    """
    if target.pair is not None:
        return target.pair
    frames = [[target, 0, Fraction(1), Fraction(0)]]   # block, next step, a, b
    active = {target}                                  # blocks that are half done
    while frames:
        frame = frames[-1]
        block, index, a, b = frame
        if index == len(block.steps):
            block.pair = (a, b)
            active.discard(block)
            frames.pop()
            continue

        step = block.steps[index]
        needed = _lookup(step.name, block.scope) if step.op == "CALL" else step.block
        if needed is not None and needed.pair is None:
            if needed in active:
                raise ValueError(f"function calls itself: {step.name}")
            active.add(needed)
            frames.append([needed, 0, Fraction(1), Fraction(0)])
            continue                     # this step runs again once the pair is known

        if step.op == "CALL":
            c, d = needed.pair
            a, b = c * a, c * b + d
        else:
            # A nested operand starts from 0, so its value is a*0 + b = b.
            value = step.literal if needed is None else needed.pair[1]
            b = _apply(step.op, b, value)
            if step.op in ("MULT", "DIV"):
                a = _apply(step.op, a, value)
        frame[1:] = [index + 1, a, b]
    return target.pair


class Calculator:
    """A calculator with nested operands and named functions."""

    def __init__(self, start: int | Fraction = 0) -> None:
        self._total = _check_value(start)
        self._top = _Block(None, is_scope=True)

    @property
    def total(self) -> Fraction:
        """Return the current running total."""
        return self._total

    def execute(self, command: str) -> Fraction:
        """Return the running total after one command. A failed command changes nothing."""
        name, block = _parse(command, self._top)
        if name:
            if name in self._top.functions:
                raise ValueError(f"function defined twice: {name}")
            self._top.functions[name] = block
        else:
            a, b = _reduce(block)
            self._total = a * self._total + b
        return self._total

    def run(self, commands: Iterable[str]) -> Fraction:
        """Return the running total after all the commands."""
        for command in commands:
            self.execute(command)
        return self._total

    def evaluate(self, name: str, value: int | Fraction) -> Fraction:
        """Return the result of the named function on the value, and leave the total alone."""
        x = _check_value(value)
        a, b = _reduce(_lookup(name, self._top))
        return a * x + b
