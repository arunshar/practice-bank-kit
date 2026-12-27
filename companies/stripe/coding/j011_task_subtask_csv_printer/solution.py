"""j011: Task and subtask CSV hierarchy printer."""
from __future__ import annotations

import csv
import io
import sys
from dataclasses import dataclass
from typing import Optional, TextIO

SUBTASK_FIRST = "subtask_first"  # date,subtask,subtask-id,parent-id,name,...
PARENT_FIRST = "parent_first"    # date,subtask,parent-id,subtask-id,name,...


@dataclass(frozen=True)
class TaskRow:
    """One input row. parent_id is None for a task."""

    date: str
    row_id: str
    parent_id: Optional[str]
    name: str


# The four strings that draw a tree, in this order: before a child that is not last,
# before the last child, below a child that is not last, below the last child.
TreeStyle = tuple[str, str, str, str]
BOX_STYLE: TreeStyle = ("├─ ", "└─ ", "│  ", "   ")
SPACE_STYLE: TreeStyle = ("  ", "  ", "  ", "  ")


# ---------------------------------------------------------------- reading

def _read_cells(text: str) -> list[tuple[int, list[str]]]:
    """Split the text into (line number, stripped cells) and check each row's shape."""
    # newline=None turns \r\n into \n. strict=True reports broken quotes.
    source = io.StringIO(text.removeprefix("\ufeff"), newline=None)
    reader = csv.reader(source, skipinitialspace=True, strict=True)
    rows: list[tuple[int, list[str]]] = []
    try:
        for raw in reader:
            cells = [cell.strip() for cell in raw]
            if cells in ([], [""]):
                continue  # a blank line
            line = reader.line_num
            kind = cells[1] if len(cells) > 1 else ""
            if kind not in ("task", "subtask"):
                raise ValueError(f"line {line}: unknown row type {kind!r}")
            needed = 4 if kind == "task" else 5
            if len(cells) < needed:
                raise ValueError(f"line {line}: a {kind} row needs {needed} columns")
            if "" in cells[2:needed]:
                raise ValueError(f"line {line}: an ID or a name is empty")
            if any("\n" in cell for cell in cells[2:needed]):
                raise ValueError(f"line {line}: a line break inside an ID or a name")
            rows.append((line, cells))
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    return rows


def _check_layout(layout: str) -> None:
    if layout not in (SUBTASK_FIRST, PARENT_FIRST):
        raise ValueError(f"unknown layout {layout!r}")


def parse_rows(text: str, layout: str = SUBTASK_FIRST) -> list[TaskRow]:
    """Return one TaskRow per non-blank line, in input order.

    Raise ValueError for a malformed row or an unknown layout.
    """
    _check_layout(layout)
    result: list[TaskRow] = []
    for _, cells in _read_cells(text):
        if cells[1] == "task":
            result.append(TaskRow(cells[0], cells[2], None, cells[3]))
        else:
            first, second = cells[2], cells[3]
            row_id, parent_id = (first, second) if layout == SUBTASK_FIRST else (second, first)
            result.append(TaskRow(cells[0], row_id, parent_id, cells[4]))
    return result


def _index(rows: list[TaskRow]) -> dict[str, TaskRow]:
    """Map each ID to its row, and refuse an ID that appears twice."""
    by_id: dict[str, TaskRow] = {}
    for row in rows:
        if row.row_id in by_id:
            raise ValueError(f"duplicate ID {row.row_id!r}")
        by_id[row.row_id] = row
    return by_id


def _label(row: TaskRow) -> str:
    """The one place that decides how an ID and a name are joined."""
    return f"{row.row_id} - {row.name}"


# ---------------------------------------------------------------- the four parts

def task_lines(text: str) -> list[str]:
    """Part 1: Return one "ID - name" string per task, in input order."""
    # The layout does not matter here, because it only moves subtask columns.
    tasks = [row for row in parse_rows(text) if row.parent_id is None]
    _index(tasks)
    return [_label(row) for row in tasks]


def grouped_lines(text: str, layout: str = SUBTASK_FIRST) -> list[str]:
    """Part 2: Return an "ID:" line per task, each followed by its subtask lines.

    Raise ValueError when the parent of a subtask is not a task in the input.
    """
    rows = parse_rows(text, layout)
    _index(rows)
    # First pass: open a group for every task. Second pass: fill the groups.
    # A subtask may therefore come before its task in the file.
    groups: dict[str, list[TaskRow]] = {r.row_id: [] for r in rows if r.parent_id is None}
    for row in rows:
        if row.parent_id is not None:
            if row.parent_id not in groups:
                raise ValueError(f"{row.row_id!r}: parent {row.parent_id!r} is not a task")
            groups[row.parent_id].append(row)
    lines: list[str] = []
    for task_id, subtasks in groups.items():
        lines.append(f"{task_id}:")
        lines.extend(f"  {_label(row)}" for row in subtasks)
    return lines


def tree_lines(
    text: str,
    layout: str = SUBTASK_FIRST,
    style: TreeStyle = BOX_STYLE,
    orphans: str = "error",
) -> list[str]:
    """Part 4: Return one string per row, drawn as a tree of any depth.

    One level of subtasks is Part 3.

    Raise ValueError for a duplicate ID, a loop, a missing parent under
    orphans="error", or an unknown layout or orphans value.
    """
    if orphans not in ("error", "root"):
        raise ValueError(f"orphans must be 'error' or 'root', got {orphans!r}")
    middle, last, open_, closed = style
    by_id = _index(parse_rows(text, layout))

    roots: list[TaskRow] = []
    children: dict[str, list[TaskRow]] = {}
    for row in by_id.values():
        if row.parent_id is None:
            roots.append(row)
        elif row.parent_id in by_id:
            children.setdefault(row.parent_id, []).append(row)
        elif orphans == "root":
            roots.append(row)
        else:
            raise ValueError(f"{row.row_id!r}: parent {row.parent_id!r} is missing")

    # Preorder walk with an explicit stack, so depth is not limited by recursion.
    # An entry holds the row, the text before its label, and the text that
    # every line below it starts with.
    lines: list[str] = []
    stack = [(row, "", "") for row in reversed(roots)]
    while stack:
        row, lead, below = stack.pop()
        lines.append(lead + _label(row))
        is_last = True
        # Reversed, so that the first child is popped first.
        for child in reversed(children.get(row.row_id, ())):
            mark, extend = (last, closed) if is_last else (middle, open_)
            stack.append((child, below + mark, below + extend))
            is_last = False

    # Every row has at most one parent, so an unreached row is on or below a loop.
    if len(lines) != len(by_id):
        raise ValueError("the parent links form a loop")
    return lines


# ---------------------------------------------------------------- column order and stdin

def detect_layout(text: str) -> str:
    """Return the layout that fits the rows, or SUBTASK_FIRST when there are no subtasks.

    The input must be a valid hierarchy. Raise ValueError when the rows point to
    both layouts or to neither.
    """
    rows = [cells for _, cells in _read_cells(text)]
    task_ids = {cells[2] for cells in rows if cells[1] == "task"}
    subtasks = [cells for cells in rows if cells[1] == "subtask"]
    if not subtasks:
        return SUBTASK_FIRST
    # A subtask never reuses a task's ID, so a task ID can only sit in the parent column.
    parent_first = any(cells[2] in task_ids for cells in subtasks)
    subtask_first = any(cells[3] in task_ids for cells in subtasks)
    if parent_first == subtask_first:
        raise ValueError("cannot tell which column holds the parent ID")
    return PARENT_FIRST if parent_first else SUBTASK_FIRST


def print_tree(source: TextIO, target: TextIO, layout: str = SUBTASK_FIRST) -> None:
    """Read rows from source and write the tree_lines strings to target, one per line.

    Write nothing when the input is empty or invalid. Invalid input raises ValueError.
    """
    for line in tree_lines(source.read(), layout):
        target.write(line + "\n")


if __name__ == "__main__":
    # Usage: python3 solution.py [subtask_first|parent_first] < tasks.csv
    print_tree(sys.stdin, sys.stdout, sys.argv[1] if len(sys.argv) > 1 else SUBTASK_FIRST)
