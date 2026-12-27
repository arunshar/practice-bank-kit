from __future__ import annotations

import pytest

from conftest import SOLUTION, TESTS, add_question, edit_meta
from practicebank.blank import blank_for, find_mentions, leaked_names, make_blank


def load(text: str) -> dict:
    # dont_inherit keeps the __future__ import of this test file out of the compiled blank.
    space: dict = {"__name__": "builtins"}
    exec(compile(text, "exercise.py", "exec", dont_inherit=True), space)
    return space


def test_keeps_the_signature_and_removes_the_approach():
    blank = make_blank(SOLUTION, TESTS, "# Equal pairs\n", "c001")
    assert "def count_equal_pairs(values: list[int]) -> int:" in blank
    for hint in ("Counter", "_pairs_in_group", "hash", "Group"):
        assert hint not in blank
    assert '"""Blank exercise: Equal pairs' in blank
    assert "practicebank test c001 --target exercise" in blank
    with pytest.raises(NotImplementedError):
        load(blank)["count_equal_pairs"]([1])


def test_title_cannot_break_out_of_the_header():
    blank = make_blank(SOLUTION, TESTS, '# A """ title \\\n', "c001")
    load(blank)


def test_drops_revealing_decorators_and_bases():
    source = """
from collections import OrderedDict
from functools import lru_cache
import abc

class Cache(OrderedDict, metaclass=abc.ABCMeta):
    __slots__ = ("_order",)
    kind = "lru"
    _secret = 1
    def __init__(self, size: int):
        self._order = []
    def get(self, key):
        return self._touch(key)
    def _touch(self, key):
        return key
    def rebalance(self):
        pass
    @property
    def size(self):
        return 1
    @size.setter
    def size(self, value):
        pass

@lru_cache(maxsize=None)
def climb(n):
    return climb(n - 1)
"""
    tests = "from solution import Cache, climb\nc = Cache(2)\nc.get(1)\nc.size = 2\nc.kind\n"
    blank = make_blank(source, tests)
    for hint in ("OrderedDict", "lru_cache", "ABCMeta", "_order", "_secret", "_touch", "rebalance"):
        assert hint not in blank
    for part in ("class Cache:", "@property", "@size.setter", "kind = 'lru'", "def climb(n):"):
        assert part in blank
    load(blank)


def test_input_types_stay_complete():
    source = '''
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

class Node:
    """A tree node."""
    def __init__(self, value, left=None):
        """Store."""
        self.value = value
        self.left = left
        self.color: str = "red"

@dataclass(frozen=True)
class Job:
    """Jobs are sorted by end."""
    start: int
    tags: list = field(default_factory=list)
    def __post_init__(self):
        """Check with a sweep."""
        if self.start < 0:
            raise ValueError("start")

class Mode(Enum):
    FAST = 1

class BadInput(ValueError):
    pass

class Clock(Protocol):
    def now(self) -> float: ...

class Marker:
    """Only a marker."""
'''
    names = "Node, Job, Mode, BadInput, Clock, Marker"
    blank = make_blank(source, f"from solution import {names}\n")
    for hint in ("sorted", "sweep", "A tree node", "Only a marker"):
        assert hint not in blank
    space = load(blank)
    assert space["Node"](3).color == "red"
    assert space["Job"](1).tags == []
    with pytest.raises(ValueError):
        space["Job"](-1)
    assert space["Mode"].FAST.value == 1
    assert issubclass(space["BadInput"], ValueError)
    space["Marker"]()


def test_classes_with_logic_are_stubbed():
    source = """
from dataclasses import dataclass
from collections import deque

class Queue:
    def __init__(self):
        self.items = deque()

class Loop:
    def __init__(self, n):
        for i in range(n):
            self.last = i

class Stack(list):
    pass

@dataclass
class Point:
    x: int
    y: int
    def norm(self):
        return abs(self.x) + abs(self.y)
"""
    blank = make_blank(source, "from solution import Queue, Loop, Stack, Point\nPoint(1, 2).norm()\n")
    assert "deque" not in blank
    assert "range" not in blank
    assert "class Stack:" in blank
    space = load(blank)
    assert space["Point"](1, 2).y == 2
    with pytest.raises(NotImplementedError):
        space["Point"](1, 2).norm()
    with pytest.raises(NotImplementedError):
        space["Queue"]()


def test_only_names_that_the_reader_knows_survive():
    source = """
from __future__ import annotations
import heapq
import os.path as osp
from typing import Union, List

LIMIT: int = 10
PRECEDENCE = {"+": 1}
A, B = 1, 2
Grid = List[List[int]]
__all__ = ["solve"]

class Cell:
    def __init__(self, row):
        self.row = row

def solve(grid: Grid, first: "Cell", cap=LIMIT) -> "Cell":
    return heapq.heappop([])

async def later(x: int):
    return osp.join("a")

def helper():
    pass

if __name__ == "__main__":
    solve([], None)
"""
    blank = make_blank(
        source, "import solution as s\ns.solve([], None)\ns.A\n", "Use `later`. The helper is free."
    )
    for part in ("LIMIT: int = 10", "Grid = List", "class Cell", "async def later"):
        assert part in blank
    for hint in ("heapq", "PRECEDENCE", "helper", "__main__", "__all__", "Union", "osp"):
        assert hint not in blank
    assert load(blank)["B"] == 2


def test_keep_shows_a_name_and_everything_it_uses():
    source = """
BASE = 1

def _shift(x: "Other", unused=None):
    total = x + BASE
    return total

class Tool:
    def move(self, x):
        return _shift(x)

def total(x):
    return x

def solve(tool):
    return tool.move(1)
"""
    blank = make_blank(source, "from solution import Tool, solve, total\n", keep={"Tool"})
    space = load(blank)
    assert space["Tool"]().move(1) == 2
    for name in ("solve", "total"):
        with pytest.raises(NotImplementedError):
            space[name](1)


def test_find_mentions_reads_code_spans_only():
    found = find_mentions(
        "import solution\nsolution.go().step()\n", "Use merge or `Heap`.\n```\nsift(x)\n```"
    )
    assert {"go", "Heap", "sift"} <= found.names
    assert "merge" not in found
    assert "step" in found.members
    assert "step" not in found


def test_type_alias_statement():
    source = "type Pair = tuple[int, int]\n\ndef solve(p: Pair):\n    return p\n"
    try:
        compile(source, "x", "exec")
    except SyntaxError:
        pytest.skip("this Python has no type statement")
    assert "type Pair" in make_blank(source, "from solution import solve\n")


def test_leaked_names_reports_a_helper_that_a_kept_part_needs(bank):
    source = """
from dataclasses import dataclass

def _check(x):
    pass

class _Heap:
    def __init__(self):
        self.a = []

@dataclass
class Item:
    x: int
    def __post_init__(self):
        _check(self.x)

def solve(item: Item, heap: "_Heap" = None):
    return item.x
"""
    question = add_question(bank, solution_py=source, test_solution_py="from solution import Item, solve\n")
    assert leaked_names(question) == ["_Heap", "_check"]
    edit_meta(question, keep=["_check", "_Heap"])
    assert leaked_names(question) == []
    assert "self.a = []" in blank_for(question)


def test_clean_question_leaks_nothing(bank):
    assert leaked_names(add_question(bank)) == []
