"""Calculator driven by string commands, with nested operands and named functions.

Every command maps the running total x to a*x + b. A list of commands is therefore a
single (a, b) pair, and each function body is reduced to its pair once and then reused.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from fractions import Fraction

Pair = tuple[Fraction, Fraction]

ARITHMETIC = frozenset({"ADD", "SUB", "MULT", "DIV"})
RESERVED = ARITHMETIC | {"CALL", "DEF"}

NUMBER_RE = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")
NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
TOKEN_RE = re.compile(r"[();]|[^ \t\r\n();]+")


def _tokenize(command: str) -> list[str]:
    if not isinstance(command, str):
        raise ValueError(f"a command must be a string, got {command!r}")
    return TOKEN_RE.findall(command)


def _parse_number(text: str) -> Fraction:
    if not NUMBER_RE.fullmatch(text):
        raise ValueError(f"invalid number: {text!r}")
    return Fraction(text)


def _parse_name(text: str) -> str:
    if text in RESERVED or not NAME_RE.fullmatch(text):
        raise ValueError(f"invalid function name: {text!r}")
    return text


def _to_fraction(value: int | Fraction) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise ValueError(f"expected an int or a Fraction, got {value!r}")
    return Fraction(value)


def _apply(op: str, left: Fraction, right: Fraction) -> Fraction:
    if op == "ADD":
        return left + right
    if op == "SUB":
        return left - right
    if op == "MULT":
        return left * right
    return left / right


def _parse_flat(command: str) -> tuple[str, Fraction]:
    tokens = _tokenize(command)
    if len(tokens) != 2 or tokens[0] not in ARITHMETIC:
        raise ValueError(f"malformed command: {command!r}")
    return tokens[0], _parse_number(tokens[1])


def running_totals(commands: Iterable[str], start: int | Fraction = 0) -> list[Fraction]:
    """Return the running total after each command, applied strictly left to right."""
    total = _to_fraction(start)
    totals: list[Fraction] = []
    for command in commands:
        op, operand = _parse_flat(command)
        total = _apply(op, total, operand)
        totals.append(total)
    return totals


def total_with_precedence(commands: Iterable[str], start: int | Fraction = 0) -> Fraction:
    """Return the final total when MULT and DIV bind tighter than ADD and SUB."""
    total = _to_fraction(start)
    term = Fraction(0)
    for command in commands:
        op, operand = _parse_flat(command)
        if op in ("MULT", "DIV"):
            term = _apply(op, term, operand)
        else:
            total += term
            term = operand if op == "ADD" else -operand
    return total + term


class _Scope:
    """A table of function names, linked to the scope that encloses it."""

    __slots__ = ("functions", "parent")

    def __init__(self, parent: _Scope | None = None) -> None:
        self.functions: dict[str, _Block] = {}
        self.parent = parent

    def define(self, name: str, body: _Block) -> None:
        if name in self.functions:
            raise ValueError(f"function already defined: {name}")
        self.functions[name] = body

    def resolve(self, name: str) -> _Block:
        scope: _Scope | None = self
        while scope is not None:
            if name in scope.functions:
                return scope.functions[name]
            scope = scope.parent
        raise ValueError(f"undefined function: {name}")


class _Block:
    """A sequence of steps: a function body, a nested operand or a whole command.

    Each step is (op, argument). The argument is a function name for CALL, and a
    Fraction or a nested _Block for the arithmetic operators.
    """

    __slots__ = ("scope", "steps", "pair", "in_progress")

    def __init__(self, scope: _Scope) -> None:
        self.scope = scope
        self.steps: list[tuple[str, str | Fraction | _Block]] = []
        self.pair: Pair | None = None
        self.in_progress = False


def _parse(command: str, top: _Scope) -> tuple[str | None, _Block]:
    """Parse one command into (name, body) for DEF, or (None, block) for anything else."""
    tokens = _tokenize(command)
    position = 0

    def advance() -> str:
        nonlocal position
        if position >= len(tokens):
            raise ValueError(f"unexpected end of command: {command[:60]!r}")
        position += 1
        return tokens[position - 1]

    root = _Block(top)
    defined_name: str | None = None
    result = root
    stack: list[_Block] = []

    while True:
        current = stack[-1] if stack else root
        opened: _Block | None = None
        op = advance()

        if op in ARITHMETIC:
            operand = advance()
            if operand == "(":
                opened = _Block(current.scope)
                current.steps.append((op, opened))
            else:
                current.steps.append((op, _parse_number(operand)))
        elif op == "CALL":
            current.steps.append((op, _parse_name(advance())))
        elif op == "DEF":
            name = _parse_name(advance())
            if advance() != "(":
                raise ValueError(f"expected '(' after DEF {name}")
            opened = _Block(_Scope(current.scope))
            if not stack:
                defined_name, result = name, opened
            elif current.scope is top:
                raise ValueError("DEF is not allowed inside an operand")
            else:
                current.scope.define(name, opened)
        else:
            raise ValueError(f"unknown operator: {op!r}")

        if opened is not None:
            stack.append(opened)
            if position < len(tokens) and tokens[position] == ")":
                position += 1
                stack.pop()
            else:
                continue

        while stack:
            separator = advance()
            if separator == ";":
                break
            if separator != ")":
                raise ValueError(f"expected ';' or ')', got {separator!r}")
            stack.pop()
        if not stack:
            if position != len(tokens):
                raise ValueError(f"unexpected trailing text: {tokens[position]!r}")
            return defined_name, result


def _reduce(target: _Block) -> Pair:
    """Return the (a, b) pair of a block, reducing the blocks it depends on first.

    An explicit stack replaces recursion, so deep nesting and long call chains are safe.
    """
    if target.pair is not None:
        return target.pair

    target.in_progress = True
    stack: list[tuple[_Block, int, Fraction, Fraction]] = [
        (target, 0, Fraction(1), Fraction(0))
    ]
    while stack:
        block, index, a, b = stack.pop()
        while index < len(block.steps):
            op, argument = block.steps[index]
            if op == "CALL":
                dependency = block.scope.resolve(argument)
            elif isinstance(argument, _Block):
                dependency = argument
            else:
                dependency = None

            if dependency is not None and dependency.pair is None:
                if dependency.in_progress:
                    raise ValueError(f"recursive function call: {argument}")
                dependency.in_progress = True
                stack.append((block, index, a, b))
                stack.append((dependency, 0, Fraction(1), Fraction(0)))
                break

            if op == "CALL":
                c, d = dependency.pair
                a, b = c * a, c * b + d
            else:
                value = argument if dependency is None else dependency.pair[1]
                b = _apply(op, b, value)
                if op in ("MULT", "DIV"):
                    a = _apply(op, a, value)
            index += 1
        else:
            block.pair = (a, b)
            block.in_progress = False
    return target.pair


class Calculator:
    """A running total with nested operands and named functions."""

    def __init__(self, start: int | Fraction = 0) -> None:
        self._total = _to_fraction(start)
        self._globals = _Scope()

    @property
    def total(self) -> Fraction:
        """Return the current running total."""
        return self._total

    def execute(self, command: str) -> Fraction:
        """Run one command and return the running total after it."""
        name, block = _parse(command, self._globals)
        if name is not None:
            self._globals.define(name, block)
        else:
            a, b = _reduce(block)
            self._total = a * self._total + b
        return self._total

    def run(self, commands: Iterable[str]) -> Fraction:
        """Run every command in order and return the final running total."""
        for command in commands:
            self.execute(command)
        return self._total

    def evaluate(self, name: str, value: int | Fraction) -> Fraction:
        """Apply a named function to a value without touching the running total."""
        x = _to_fraction(value)
        a, b = _reduce(self._globals.resolve(name))
        return a * x + b
