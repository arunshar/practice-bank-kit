"""g067: Spreadsheet set_cell and get_cell, with formula follow-ups.

Three classes cover the reconstructed question:

* BasicSheet: Part 1, a plain key-value store with a default of 0.
* LazySheet: Part 2, formulas evaluated on read with DFS and a memo.
* EagerSheet: Part 3, O(1) reads, cycle check on write, and topological
  propagation to dependents.

parse_formula also supports SUM(A1:B3) ranges (variant 4).
"""

from __future__ import annotations

import re
from collections import deque
from typing import Dict, List, Set, Tuple, Union

Value = Union[int, str]

_CELL_RE = re.compile(r"^([A-Z]+)([1-9][0-9]*)$")
_TOKEN_RE = re.compile(r"SUM\(([A-Z]+[0-9]+):([A-Z]+[0-9]+)\)|[A-Z]+[0-9]+|[0-9]+")


def normalize(cell: str) -> str:
    """Upper-case and validate a cell name such as 'a1' -> 'A1'."""
    name = cell.strip().upper()
    if not _CELL_RE.match(name):
        raise ValueError(f"bad cell name: {cell!r}")
    return name


def _col_to_num(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n


def _num_to_col(n: int) -> str:
    out: List[str] = []
    while n:
        n, r = divmod(n - 1, 26)
        out.append(chr(ord("A") + r))
    return "".join(reversed(out))


def expand_range(start: str, end: str) -> List[str]:
    """Return every cell in the rectangle spanned by start and end."""
    m1, m2 = _CELL_RE.match(normalize(start)), _CELL_RE.match(normalize(end))
    assert m1 and m2
    c1, c2 = sorted((_col_to_num(m1.group(1)), _col_to_num(m2.group(1))))
    r1, r2 = sorted((int(m1.group(2)), int(m2.group(2))))
    return [f"{_num_to_col(c)}{r}" for c in range(c1, c2 + 1) for r in range(r1, r2 + 1)]


def parse_formula(text: str) -> Tuple[int, List[Tuple[int, str]]]:
    """Parse '=A1+B2-3' into (constant, [(sign, cell), ...]).

    A SUM(X:Y) term contributes one (sign, cell) pair per cell in the range.
    A cell that appears twice appears twice in the list, so A1+A1 counts 2x.
    """
    body = text[1:].replace(" ", "").upper()
    if not body:
        raise ValueError("empty formula")
    const = 0
    refs: List[Tuple[int, str]] = []
    pos = 0
    sign = 1
    expect_term = True
    while pos < len(body):
        ch = body[pos]
        if not expect_term:
            if ch not in "+-":
                raise ValueError(f"bad formula: {text!r}")
            sign = 1 if ch == "+" else -1
            pos += 1
            expect_term = True
            continue
        m = _TOKEN_RE.match(body, pos)
        if not m:
            raise ValueError(f"bad formula: {text!r}")
        tok = m.group(0)
        if m.group(1):
            refs.extend((sign, c) for c in expand_range(m.group(1), m.group(2)))
        elif tok.isdigit():
            const += sign * int(tok)
        else:
            refs.append((sign, normalize(tok)))
        pos = m.end()
        expect_term = False
    if expect_term:
        raise ValueError(f"formula ends with an operator: {text!r}")
    return const, refs


# ---------------------------------------------------------------- Part 1
class BasicSheet:
    """Part 1: integer cells, default 0. Both methods are O(1)."""

    def __init__(self) -> None:
        self._cells: Dict[str, int] = {}

    def set_cell(self, cell: str, value: int) -> None:
        self._cells[normalize(cell)] = int(value)

    def get_cell(self, cell: str) -> int:
        return self._cells.get(normalize(cell), 0)


# ---------------------------------------------------------------- Part 2
class LazySheet:
    """Part 2: store raw values, evaluate formulas on read.

    set_cell is O(length of formula). get_cell is O(V + E) over the cells
    reachable from the target, because a fresh memo is built per read.
    """

    def __init__(self) -> None:
        self._raw: Dict[str, Tuple[int, List[Tuple[int, str]]]] = {}

    def set_cell(self, cell: str, value: Value) -> None:
        name = normalize(cell)
        if isinstance(value, str) and value.startswith("="):
            self._raw[name] = parse_formula(value)
        else:
            self._raw[name] = (int(value), [])

    def get_cell(self, cell: str) -> int:
        start = normalize(cell)
        memo: Dict[str, int] = {}
        state: Dict[str, int] = {}  # 1 = on the stack, 2 = done
        # Iterative post-order DFS so deep chains do not hit the recursion limit.
        stack: List[Tuple[str, bool]] = [(start, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                const, refs = self._raw.get(node, (0, []))
                memo[node] = const + sum(s * memo[r] for s, r in refs)
                state[node] = 2
                continue
            if state.get(node) == 2:
                continue
            if state.get(node) == 1:
                raise ValueError(f"cycle detected at {node}")
            state[node] = 1
            stack.append((node, True))
            for _, ref in self._raw.get(node, (0, []))[1]:
                st = state.get(ref)
                if st == 1:
                    raise ValueError(f"cycle detected: {node} -> {ref}")
                if st is None:
                    stack.append((ref, False))
        return memo[start]


# ---------------------------------------------------------------- Part 3
class EagerSheet:
    """Part 3: O(1) reads with eager propagation.

    Data:
      _formula[c]  = (const, refs) for every set cell
      _deps[c]     = set of cells c reads (forward edges)
      _users[c]    = set of cells that read c (reverse edges)
      _value[c]    = cached integer value

    set_cell costs O(F + R + A + E_A): F to parse, R for the cycle-check
    search over cells reachable from the new dependencies, then a topological
    recompute over the A affected cells and the E_A references they hold.
    """

    def __init__(self) -> None:
        self._formula: Dict[str, Tuple[int, List[Tuple[int, str]]]] = {}
        self._deps: Dict[str, Set[str]] = {}
        self._users: Dict[str, Set[str]] = {}
        self._value: Dict[str, int] = {}

    def get_cell(self, cell: str) -> int:
        return self._value.get(normalize(cell), 0)

    def _reaches(self, src: Set[str], target: str) -> bool:
        """True if target is reachable from any cell in src via forward edges."""
        seen: Set[str] = set()
        stack = list(src)
        while stack:
            node = stack.pop()
            if node == target:
                return True
            if node in seen:
                continue
            seen.add(node)
            stack.extend(self._deps.get(node, ()))
        return False

    def set_cell(self, cell: str, value: Value) -> None:
        name = normalize(cell)
        if isinstance(value, str) and value.startswith("="):
            parsed = parse_formula(value)
        else:
            parsed = (int(value), [])
        new_deps = {r for _, r in parsed[1]}
        # Cycle check before any mutation, so a rejected write changes nothing.
        if self._reaches(new_deps, name):
            raise ValueError(f"setting {name} would create a cycle")

        for old in self._deps.get(name, set()):
            self._users[old].discard(name)
        self._deps[name] = new_deps
        for d in new_deps:
            self._users.setdefault(d, set()).add(name)
        self._formula[name] = parsed
        self._propagate(name)

    def _propagate(self, root: str) -> None:
        # 1. Collect every cell downstream of root.
        affected: Set[str] = {root}
        stack = [root]
        while stack:
            node = stack.pop()
            for u in self._users.get(node, ()):
                if u not in affected:
                    affected.add(u)
                    stack.append(u)
        # 2. Kahn's algorithm restricted to the affected subgraph, so each
        #    cell is recomputed exactly once, after all of its inputs.
        indeg = {c: sum(1 for d in self._deps.get(c, ()) if d in affected) for c in affected}
        queue = deque(c for c in affected if indeg[c] == 0)
        while queue:
            node = queue.popleft()
            const, refs = self._formula.get(node, (0, []))
            self._value[node] = const + sum(s * self._value.get(r, 0) for s, r in refs)
            for u in self._users.get(node, ()):
                if u in affected:
                    indeg[u] -= 1
                    if indeg[u] == 0:
                        queue.append(u)
